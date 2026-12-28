"""Bi-temporal assertion store, read-your-writes override overlay, epistemic & staleness helpers."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone

from .contracts import BiTemporalAssertion, CamelModel, EpistemicKind, Stakeholder


class ContradictionGroup(CamelModel):
    subject_id: str
    predicate: str
    assertions: list[BiTemporalAssertion]


def partition_by_epistemic_tier(
    assertions: list[BiTemporalAssertion],
) -> tuple[list[BiTemporalAssertion], list[BiTemporalAssertion]]:
    """Strictly separate OBSERVED_FACT assertions from AI_INFERENCE assertions."""
    observed: list[BiTemporalAssertion] = []
    inferred: list[BiTemporalAssertion] = []
    for item in assertions:
        if item.epistemic == EpistemicKind.OBSERVED_FACT:
            observed.append(item)
        else:
            inferred.append(item)
    return observed, inferred


def detect_contradictions(assertions: list[BiTemporalAssertion]) -> list[ContradictionGroup]:
    """Flag conflicting active values for the same (subject_id, predicate) pair."""
    grouped: dict[tuple[str, str], list[BiTemporalAssertion]] = defaultdict(list)
    for item in assertions:
        if item.invalidated_at is not None:
            continue
        grouped[(item.subject_id, item.predicate)].append(item)

    conflicts: list[ContradictionGroup] = []
    for (subject_id, predicate), items in sorted(grouped.items()):
        distinct_values = {a.value.strip().lower() for a in items}
        if len(distinct_values) > 1:
            conflicts.append(
                ContradictionGroup(
                    subject_id=subject_id,
                    predicate=predicate,
                    assertions=items,
                )
            )
    return conflicts


def tag_contact_staleness(
    stakeholders: list[Stakeholder],
    *,
    reference_date: str | None = None,
    stale_after_days: int = 90,
) -> list[Stakeholder]:
    """Tag contacts unverified for strictly more than stale_after_days (>90d) as stale."""
    ref = parse_iso_date(reference_date) if reference_date else datetime.now(timezone.utc).date()
    result: list[Stakeholder] = []
    for person in stakeholders:
        age_days = (ref - parse_iso_date(person.last_verified_at)).days
        result.append(person.model_copy(update={"stale_over_90d": age_days > stale_after_days}))
    return result


def parse_iso_date(value: str) -> date:
    """Parse an ISO-8601 date or timestamp prefix (YYYY-MM-DD...) to a UTC date."""
    if "T" in value:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc)
        return dt.date()
    return date.fromisoformat(value[:10])


def is_active_at(
    assertion: BiTemporalAssertion,
    *,
    as_of: str | None = None,
    system_as_of: str | None = None,
) -> bool:
    """Check whether an assertion is active in both valid time and transaction time."""
    if system_as_of is None:
        if assertion.invalidated_at is not None:
            return False
    else:
        sys_date = parse_iso_date(system_as_of)
        if parse_iso_date(assertion.ingested_at) > sys_date:
            return False
        if assertion.invalidated_at is not None and parse_iso_date(assertion.invalidated_at) <= sys_date:
            return False

    if as_of is None:
        return assertion.valid_until is None
    target = parse_iso_date(as_of)
    if parse_iso_date(assertion.valid_from) > target:
        return False
    if assertion.valid_until is not None and parse_iso_date(assertion.valid_until) < target:
        return False
    return True


class BiTemporalGraphStore:
    """In-memory bi-temporal assertion store with async consolidation and read-your-writes overlay."""

    def __init__(self) -> None:
        self._consolidated: list[BiTemporalAssertion] = []
        self._pending: list[BiTemporalAssertion] = []
        self._overrides: dict[tuple[str, str], list[BiTemporalAssertion]] = {}
        self._resolution_versions: dict[str, int] = {}

    def enqueue_for_consolidation(self, assertion: BiTemporalAssertion) -> None:
        self._pending.append(assertion)
        self._resolution_versions.setdefault(assertion.subject_id, assertion.resolution_version)

    def pending_consolidation_count(self) -> int:
        return len(self._pending)

    def consolidate_pending(self) -> int:
        count = len(self._pending)
        if count == 0:
            return 0
        self._consolidated.extend(self._pending)
        self._pending.clear()
        return count

    def apply_override(self, assertion: BiTemporalAssertion) -> BiTemporalAssertion:
        """Apply a human override immediately visible via read-your-writes without mutating history."""
        flagged = assertion.model_copy(update={"is_human_override": True})
        key = (flagged.subject_id, flagged.predicate)
        self._overrides.setdefault(key, []).append(flagged)
        self._pending.append(flagged)
        self._resolution_versions.setdefault(flagged.subject_id, flagged.resolution_version)
        return flagged

    def bump_resolution_version(self, subject_id: str) -> int:
        next_ver = self._resolution_versions.get(subject_id, 1) + 1
        self._resolution_versions[subject_id] = next_ver
        return next_ver

    def get_resolution_version(self, subject_id: str) -> int:
        return self._resolution_versions.get(subject_id, 1)

    def is_artifact_stale(self, subject_id: str, source_resolution_version: int) -> bool:
        return source_resolution_version < self.get_resolution_version(subject_id)

    def query(
        self,
        subject_id: str,
        *,
        predicate: str | None = None,
        as_of: str | None = None,
        system_as_of: str | None = None,
    ) -> list[BiTemporalAssertion]:
        """Return active assertions for subject_id, preferring active human overrides per predicate."""
        base = [
            a
            for a in self._consolidated
            if a.subject_id == subject_id
            and (predicate is None or a.predicate == predicate)
            and is_active_at(a, as_of=as_of, system_as_of=system_as_of)
        ]

        active_overrides: dict[str, BiTemporalAssertion] = {}
        for (subj, pred), items in self._overrides.items():
            if subj != subject_id or (predicate is not None and pred != predicate):
                continue
            matching = [a for a in items if is_active_at(a, as_of=as_of, system_as_of=system_as_of)]
            if matching:
                matching.sort(key=lambda a: (a.ingested_at, a.assertion_id))
                active_overrides[pred] = matching[-1]

        if not active_overrides:
            return base

        merged = [a for a in base if a.predicate not in active_overrides]
        merged.extend(active_overrides.values())
        return merged
