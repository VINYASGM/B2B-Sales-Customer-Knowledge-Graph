"""FR-A2: DPDP-safe champion movement & multi-hop warm-intro graph."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from app.graph.contracts import AccountRecord, CamelModel, EpistemicKind


class WarmIntroPath(CamelModel):
    contact_name: str
    relation_type: Literal["champion_move", "commercial_group_peer"]
    hop_count: Literal[1, 2]
    source_account_id: str
    source_account_name: str
    target_account_id: str
    stale_over_90d: bool
    provenance_id: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


class WarmIntroResponse(CamelModel):
    account_id: str
    paths: list[WarmIntroPath]
    excluded_suppressed_count: int
    excluded_minor_count: int
    compliance_note: str = (
        "Authorized tenant records and opted-in partner sources only; zero unauthorized scraping."
    )


def find_warm_intro_paths(
    target: AccountRecord,
    authorized_accounts: Sequence[AccountRecord],
) -> WarmIntroResponse:
    """Compute DPDP-compliant 1–2 hop warm-intro paths strictly across authorized accounts."""
    excluded_suppressed = 0
    excluded_minor = 0

    blocked_emails: set[str] = set()
    blocked_names: set[str] = set()
    eligible_target_emails: dict[str, tuple[str, bool, str]] = {}
    eligible_target_names: dict[str, tuple[str, bool, str]] = {}

    for stk in target.stakeholders:
        email = stk.email.strip().lower()
        name = stk.name.strip().lower()
        if stk.suppressed:
            excluded_suppressed += 1
            if email:
                blocked_emails.add(email)
            if name:
                blocked_names.add(name)
            continue
        if stk.is_minor_or_b2c_student:
            excluded_minor += 1
            if email:
                blocked_emails.add(email)
            if name:
                blocked_names.add(name)
            continue
        if email:
            eligible_target_emails[email] = (stk.name, stk.stale_over_90d, stk.provenance_id)
        if name:
            eligible_target_names[name] = (stk.name, stk.stale_over_90d, stk.provenance_id)

    paths: list[WarmIntroPath] = []
    seen: set[tuple[str, str, str]] = set()

    for other in authorized_accounts:
        if other.id == target.id:
            continue
        same_group = bool(
            other.hierarchy.commercial_group
            and other.hierarchy.commercial_group == target.hierarchy.commercial_group
        )
        for stk in other.stakeholders:
            email = stk.email.strip().lower()
            name = stk.name.strip().lower()
            if stk.suppressed:
                excluded_suppressed += 1
                continue
            if stk.is_minor_or_b2c_student:
                excluded_minor += 1
                continue
            if email in blocked_emails or name in blocked_names:
                continue

            if email in eligible_target_emails or name in eligible_target_names:
                key = (other.id, name, "champion_move")
                if key not in seen:
                    seen.add(key)
                    paths.append(
                        WarmIntroPath(
                            contact_name=stk.name,
                            relation_type="champion_move",
                            hop_count=1,
                            source_account_id=other.id,
                            source_account_name=other.name,
                            target_account_id=target.id,
                            stale_over_90d=stk.stale_over_90d
                            or eligible_target_emails.get(email, ("", False, ""))[1]
                            or eligible_target_names.get(name, ("", False, ""))[1],
                            provenance_id=stk.provenance_id,
                        )
                    )
            elif same_group:
                key = (other.id, name, "commercial_group_peer")
                if key not in seen:
                    seen.add(key)
                    paths.append(
                        WarmIntroPath(
                            contact_name=stk.name,
                            relation_type="commercial_group_peer",
                            hop_count=2,
                            source_account_id=other.id,
                            source_account_name=other.name,
                            target_account_id=target.id,
                            stale_over_90d=stk.stale_over_90d,
                            provenance_id=stk.provenance_id,
                        )
                    )

    paths.sort(key=lambda p: (p.hop_count, p.stale_over_90d, p.contact_name))
    return WarmIntroResponse(
        account_id=target.id,
        paths=paths,
        excluded_suppressed_count=excluded_suppressed,
        excluded_minor_count=excluded_minor,
    )
