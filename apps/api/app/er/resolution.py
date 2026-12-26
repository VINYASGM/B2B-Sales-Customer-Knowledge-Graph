"""Reversible entity resolution, survivorship precedence, possible_match queue, and versioned invalidation."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from app.er.blocking import EntityRecord, SharedEmailBlacklist
from app.er.matcher import MatchScore

CONTESTED_BANNER_TEXT = "Under Resolution Review — Unverified Rollup"

# Higher rank wins field survivorship before recency & epistemic tie-breakers.
DEFAULT_SOURCE_PRECEDENCE: dict[str, int] = {
    "gstn": 100,
    "probe42": 95,
    "tofler": 90,
    "tally_prime": 80,
    "gem": 75,
    "hubspot": 60,
    "zoho_crm": 58,
    "zendesk": 50,
    "manual": 40,
}

EPISTEMIC_PRECEDENCE: dict[str, int] = {
    "OBSERVED_FACT": 30,
    "SUBJECTIVE_ASSERTION": 20,
    "AI_INFERENCE": 10,
}

SURVIVORSHIP_FIELDS: tuple[str, ...] = (
    "name",
    "pan",
    "gstin",
    "cin",
    "email",
    "domain",
    "phone",
    "city",
    "state_code",
    "payment_terms",
)


class SegregationOfDutiesError(PermissionError):
    """Raised when an unauthorized role attempts a high-impact parent split."""


@dataclass(frozen=True, slots=True)
class FieldConflict:
    field_name: str
    winning_value: str
    winning_source: str
    losing_value: str
    losing_source: str


@dataclass(frozen=True, slots=True)
class PossibleMatchItem:
    match_id: str
    tenant_id: str
    left_cluster_id: str
    right_cluster_id: str
    score: MatchScore
    status: Literal["pending", "merged", "rejected"] = "pending"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    adjudicated_by: str | None = None
    adjudicated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ClusterSnapshot:
    cluster_id: str
    member_xrefs: tuple[EntityRecord, ...]
    resolution_version: int
    merge_history: tuple[MergeRecord, ...] = ()


@dataclass(frozen=True, slots=True)
class MergeRecord:
    merge_id: str
    target_cluster_id: str
    left_snapshot: ClusterSnapshot
    right_snapshot: ClusterSnapshot
    merged_version: int
    trigger_email: str | None
    merged_by: str
    merged_at: datetime


@dataclass(frozen=True, slots=True)
class InvalidationEvent:
    """Version-bound invalidation event emitted on merge/split (FR-M3, EC-5)."""

    event_id: str
    tenant_id: str
    affected_cluster_ids: tuple[str, ...]
    old_resolution_version: int
    new_resolution_version: int
    reason: str
    blacklisted_shared_emails: tuple[str, ...] = ()
    artifact_types: tuple[str, ...] = ("account_brief", "rollup", "signal")
    emitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class EntityCluster:
    """Resolved canonical cluster preserving immutable xref lineage and resolution versioning."""

    cluster_id: str
    tenant_id: str
    member_xrefs: list[EntityRecord]
    resolution_version: int = 1
    contested_review: bool = False
    contested_reason: str | None = None
    canonical_fields: dict[str, Any] = field(default_factory=dict)
    field_sources: dict[str, str] = field(default_factory=dict)
    field_conflicts: list[FieldConflict] = field(default_factory=list)
    merge_history: list[MergeRecord] = field(default_factory=list)

    @property
    def contested_banner(self) -> str | None:
        return CONTESTED_BANNER_TEXT if self.contested_review else None


def resolve_survivorship(
    xrefs: Sequence[EntityRecord],
    *,
    source_precedence: dict[str, int] | None = None,
) -> tuple[dict[str, Any], dict[str, str], list[FieldConflict]]:
    """Select winning canonical values by source authority, epistemic rank, and recency."""
    precedence = source_precedence or DEFAULT_SOURCE_PRECEDENCE
    canonical: dict[str, Any] = {}
    sources: dict[str, str] = {}
    conflicts: list[FieldConflict] = []

    for field_name in SURVIVORSHIP_FIELDS:
        candidates: list[tuple[tuple[int, int, str], str, Any]] = []
        for xr in xrefs:
            raw_val = getattr(xr, field_name, None)
            if raw_val is None or (isinstance(raw_val, str) and not raw_val.strip()):
                continue
            rank = (
                precedence.get(xr.source_system.lower(), 10),
                EPISTEMIC_PRECEDENCE.get(xr.epistemic_tier, 0),
                xr.recorded_at or "",
            )
            candidates.append((rank, xr.source_system, raw_val))

        if not candidates:
            continue

        candidates.sort(key=lambda item: item[0], reverse=True)
        _, win_source, win_value = candidates[0]
        canonical[field_name] = win_value
        sources[field_name] = win_source

        seen_losers: set[tuple[str, str]] = set()
        for _, lose_source, lose_value in candidates[1:]:
            if str(lose_value).strip().lower() == str(win_value).strip().lower():
                continue
            key = (lose_source, str(lose_value))
            if key in seen_losers:
                continue
            seen_losers.add(key)
            conflicts.append(
                FieldConflict(
                    field_name=field_name,
                    winning_value=str(win_value),
                    winning_source=win_source,
                    losing_value=str(lose_value),
                    losing_source=lose_source,
                )
            )

    return canonical, sources, conflicts


class ResolutionRegistry:
    """Manages clusters, possible_match queue, contested banners, and reversible merge/split."""

    ALLOWED_SPLIT_ROLES: frozenset[str] = frozenset({"steward", "revops", "admin"})

    def __init__(
        self,
        *,
        blacklist: SharedEmailBlacklist | None = None,
        source_precedence: dict[str, int] | None = None,
    ) -> None:
        self.blacklist = blacklist or SharedEmailBlacklist()
        self.source_precedence = source_precedence or DEFAULT_SOURCE_PRECEDENCE
        self.clusters: dict[str, EntityCluster] = {}
        self.xref_to_cluster: dict[str, str] = {}
        self.possible_matches: dict[str, PossibleMatchItem] = {}
        self.invalidation_events: list[InvalidationEvent] = []

    def register_record(self, record: EntityRecord) -> EntityCluster:
        existing_id = self.xref_to_cluster.get(record.xref_id)
        if existing_id is not None:
            return self.clusters[existing_id]
        cluster_id = f"cls-{uuid4()}"
        canonical, sources, conflicts = resolve_survivorship(
            (record,), source_precedence=self.source_precedence
        )
        cluster = EntityCluster(
            cluster_id=cluster_id,
            tenant_id=record.tenant_id,
            member_xrefs=[record],
            canonical_fields=canonical,
            field_sources=sources,
            field_conflicts=conflicts,
        )
        self.clusters[cluster_id] = cluster
        self.xref_to_cluster[record.xref_id] = cluster_id
        return cluster

    def _resolve_live_cluster_pair(self, item: PossibleMatchItem) -> tuple[str, str]:
        """Resolve current live cluster IDs through immutable xref lineage (survives prior merges)."""
        left_cid = self.xref_to_cluster.get(item.score.left_xref_id, item.left_cluster_id)
        right_cid = self.xref_to_cluster.get(item.score.right_xref_id, item.right_cluster_id)
        return left_cid, right_cid

    def _has_pending_match(self, cluster_id: str) -> bool:
        for item in self.possible_matches.values():
            if item.status != "pending":
                continue
            l_cid, r_cid = self._resolve_live_cluster_pair(item)
            if l_cid == cluster_id or r_cid == cluster_id:
                return True
        return False

    def _refresh_contested_flag(self, cluster_id: str) -> None:
        cluster = self.clusters.get(cluster_id)
        if cluster is None:
            return
        if not self._has_pending_match(cluster_id):
            cluster.contested_review = False
            cluster.contested_reason = None

    def enqueue_possible_match(
        self,
        score: MatchScore,
        *,
        mark_contested: bool = True,
    ) -> PossibleMatchItem:
        left_cid = self.xref_to_cluster[score.left_xref_id]
        right_cid = self.xref_to_cluster[score.right_xref_id]
        canonical_pair = tuple(sorted((left_cid, right_cid)))

        # Deduplicate pending review items targeting the same live cluster pair
        for existing in self.possible_matches.values():
            if existing.status != "pending":
                continue
            ex_l, ex_r = self._resolve_live_cluster_pair(existing)
            if tuple(sorted((ex_l, ex_r))) == canonical_pair:
                if mark_contested:
                    self.flag_contested(left_cid, reason=f"Pending possible_match review ({existing.match_id})")
                    self.flag_contested(right_cid, reason=f"Pending possible_match review ({existing.match_id})")
                return existing

        item = PossibleMatchItem(
            match_id=f"pm-{uuid4()}",
            tenant_id=self.clusters[left_cid].tenant_id,
            left_cluster_id=left_cid,
            right_cluster_id=right_cid,
            score=score,
        )
        self.possible_matches[item.match_id] = item
        if mark_contested:
            self.flag_contested(
                left_cid,
                reason=f"Pending possible_match review ({item.match_id})",
            )
            self.flag_contested(
                right_cid,
                reason=f"Pending possible_match review ({item.match_id})",
            )
        return item

    def list_pending_matches(self, *, tenant_id: str | None = None) -> list[PossibleMatchItem]:
        return [
            item
            for item in self.possible_matches.values()
            if item.status == "pending" and (tenant_id is None or item.tenant_id == tenant_id)
        ]

    def flag_contested(self, cluster_id: str, *, reason: str) -> EntityCluster:
        cluster = self.clusters[cluster_id]
        cluster.contested_review = True
        cluster.contested_reason = reason
        return cluster

    def merge_clusters(
        self,
        left_cluster_id: str,
        right_cluster_id: str,
        *,
        actor_id: str,
        trigger_email: str | None = None,
    ) -> tuple[EntityCluster, InvalidationEvent]:
        if left_cluster_id == right_cluster_id:
            raise ValueError("Cannot merge a cluster with itself.")
        left = self.clusters[left_cluster_id]
        right = self.clusters[right_cluster_id]
        if left.tenant_id != right.tenant_id:
            raise ValueError("Cross-tenant cluster merge is strictly forbidden.")

        left_snap = ClusterSnapshot(
            cluster_id=left.cluster_id,
            member_xrefs=tuple(left.member_xrefs),
            resolution_version=left.resolution_version,
            merge_history=tuple(left.merge_history),
        )
        right_snap = ClusterSnapshot(
            cluster_id=right.cluster_id,
            member_xrefs=tuple(right.member_xrefs),
            resolution_version=right.resolution_version,
            merge_history=tuple(right.merge_history),
        )

        old_version = max(left.resolution_version, right.resolution_version)
        new_version = old_version + 1
        combined_xrefs = list(left.member_xrefs) + list(right.member_xrefs)
        canonical, sources, conflicts = resolve_survivorship(
            combined_xrefs, source_precedence=self.source_precedence
        )

        merge_record = MergeRecord(
            merge_id=f"mrg-{uuid4()}",
            target_cluster_id=left.cluster_id,
            left_snapshot=left_snap,
            right_snapshot=right_snap,
            merged_version=new_version,
            trigger_email=trigger_email,
            merged_by=actor_id,
            merged_at=datetime.now(timezone.utc),
        )

        left.member_xrefs = combined_xrefs
        left.resolution_version = new_version
        left.canonical_fields = canonical
        left.field_sources = sources
        left.field_conflicts = conflicts
        left.merge_history.append(merge_record)

        for xr in right.member_xrefs:
            self.xref_to_cluster[xr.xref_id] = left.cluster_id
        del self.clusters[right_cluster_id]
        self._refresh_contested_flag(left.cluster_id)

        event = InvalidationEvent(
            event_id=f"inv-{uuid4()}",
            tenant_id=left.tenant_id,
            affected_cluster_ids=(left.cluster_id, right_cluster_id),
            old_resolution_version=old_version,
            new_resolution_version=new_version,
            reason=f"merge:{merge_record.merge_id}",
        )
        self.invalidation_events.append(event)
        return left, event

    def split_last_merge(
        self,
        cluster_id: str,
        *,
        actor_id: str,
        actor_role: str,
        blacklist_shared_emails: bool = True,
        reason: str = "steward_unmerge",
    ) -> tuple[EntityCluster, EntityCluster, InvalidationEvent]:
        """Reverse the most recent merge, bump resolution_version, and blacklist shared emails (EC-5)."""
        if actor_role.strip().lower() not in self.ALLOWED_SPLIT_ROLES:
            raise SegregationOfDutiesError(
                f"Role '{actor_role}' is not permitted to execute parent cluster splits "
                f"(allowed: {sorted(self.ALLOWED_SPLIT_ROLES)})."
            )

        cluster = self.clusters[cluster_id]
        if not cluster.merge_history:
            raise ValueError(f"Cluster '{cluster_id}' has no merge history to reverse.")

        last_merge = cluster.merge_history.pop()
        old_version = cluster.resolution_version
        new_version = old_version + 1

        blacklisted: list[str] = []
        if blacklist_shared_emails:
            left_emails = {xr.email.strip().lower() for xr in last_merge.left_snapshot.member_xrefs if xr.email}
            right_emails = {xr.email.strip().lower() for xr in last_merge.right_snapshot.member_xrefs if xr.email}
            shared = left_emails & right_emails
            if last_merge.trigger_email:
                shared.add(last_merge.trigger_email.strip().lower())
            for em in sorted(shared):
                self.blacklist.add_email(em)
                blacklisted.append(em)

        l_canon, l_src, l_conf = resolve_survivorship(
            last_merge.left_snapshot.member_xrefs, source_precedence=self.source_precedence
        )
        r_canon, r_src, r_conf = resolve_survivorship(
            last_merge.right_snapshot.member_xrefs, source_precedence=self.source_precedence
        )

        # Restore left cluster in place with incremented resolution_version (never regress version!)
        cluster.member_xrefs = list(last_merge.left_snapshot.member_xrefs)
        cluster.resolution_version = new_version
        cluster.canonical_fields = l_canon
        cluster.field_sources = l_src
        cluster.field_conflicts = l_conf
        cluster.merge_history = list(last_merge.left_snapshot.merge_history)

        # Restore right cluster with preserved nested merge_history and incremented resolution_version
        restored_right = EntityCluster(
            cluster_id=last_merge.right_snapshot.cluster_id,
            tenant_id=cluster.tenant_id,
            member_xrefs=list(last_merge.right_snapshot.member_xrefs),
            resolution_version=new_version,
            canonical_fields=r_canon,
            field_sources=r_src,
            field_conflicts=r_conf,
            merge_history=list(last_merge.right_snapshot.merge_history),
        )
        self.clusters[restored_right.cluster_id] = restored_right
        for xr in restored_right.member_xrefs:
            self.xref_to_cluster[xr.xref_id] = restored_right.cluster_id
        self._refresh_contested_flag(cluster.cluster_id)
        self._refresh_contested_flag(restored_right.cluster_id)

        event = InvalidationEvent(
            event_id=f"inv-{uuid4()}",
            tenant_id=cluster.tenant_id,
            affected_cluster_ids=(cluster.cluster_id, restored_right.cluster_id),
            old_resolution_version=old_version,
            new_resolution_version=new_version,
            reason=f"split:{last_merge.merge_id}:{reason}:by:{actor_id}",
            blacklisted_shared_emails=tuple(blacklisted),
        )
        self.invalidation_events.append(event)
        return cluster, restored_right, event

    def adjudicate_match(
        self,
        match_id: str,
        *,
        decision: Literal["merged", "rejected"],
        actor_id: str,
    ) -> tuple[PossibleMatchItem, InvalidationEvent | None]:
        item = self.possible_matches[match_id]
        if item.status != "pending":
            raise ValueError(f"Match '{match_id}' is already adjudicated ({item.status}).")

        now = datetime.now(timezone.utc)
        live_left_cid, live_right_cid = self._resolve_live_cluster_pair(item)
        event: InvalidationEvent | None = None

        # Mark resolved BEFORE refreshing contested flags so remaining pending items are evaluated accurately
        updated = PossibleMatchItem(
            match_id=item.match_id,
            tenant_id=item.tenant_id,
            left_cluster_id=live_left_cid,
            right_cluster_id=live_right_cid,
            score=item.score,
            status=decision,
            created_at=item.created_at,
            adjudicated_by=actor_id,
            adjudicated_at=now,
        )
        self.possible_matches[match_id] = updated

        if decision == "merged":
            if live_left_cid != live_right_cid:
                _, event = self.merge_clusters(
                    live_left_cid,
                    live_right_cid,
                    actor_id=actor_id,
                    trigger_email=item.score.shared_email_blocked,
                )
            else:
                self._refresh_contested_flag(live_left_cid)
        else:
            self._refresh_contested_flag(live_left_cid)
            self._refresh_contested_flag(live_right_cid)

        return updated, event
