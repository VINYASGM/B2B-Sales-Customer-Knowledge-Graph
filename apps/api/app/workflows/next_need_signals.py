"""Workflow 4: Next-Need Signals with owner routing, deduplication, burn budgets, and fire/DPDP suppression."""

from __future__ import annotations

from collections import defaultdict

from app.graph.contracts import AccountRecord, SignalItem

_TIER_PRIORITY: dict[str, int] = {
    "critical_push": 0,
    "daily_digest": 1,
    "weekly_review": 2,
}


def _apply_suppression(signal: SignalItem, account: AccountRecord | None) -> SignalItem:
    if signal.suppressed_by_dpdp:
        return signal.model_copy(
            update={
                "actionable": False,
                "suppression_reason": signal.suppression_reason or "DPDP global suppression active",
            }
        )
    if account is not None and account.active_fire.has_fire:
        ticket = account.active_fire.ticket_id or "OPEN-ESCALATION"
        return signal.model_copy(
            update={
                "suppressed_by_fire": True,
                "actionable": False,
                "suppression_reason": f"Suppressed by active operational fire ({ticket})",
            }
        )
    return signal


class NextNeedSignalWorkflow:
    """Deduplicates, gates, and budgets signals per owner."""

    def __init__(self, *, per_owner_daily_budget: int = 5) -> None:
        self.per_owner_daily_budget = per_owner_daily_budget

    def evaluate(
        self,
        signals: list[SignalItem],
        *,
        accounts: dict[str, AccountRecord],
    ) -> list[SignalItem]:
        # 1. Deduplicate by (account_id, owner, bucket, normalized title), preferring highest severity tier
        deduped: dict[tuple[str, str, str, str], SignalItem] = {}
        for sig in signals:
            owner = sig.owner or (accounts[sig.account_id].owner if sig.account_id in accounts else "Unassigned")
            routed = sig.model_copy(update={"owner": owner})
            key = (routed.account_id, routed.owner.lower(), routed.bucket, routed.title.strip().lower())
            existing = deduped.get(key)
            if existing is None or _TIER_PRIORITY[routed.severity_tier] < _TIER_PRIORITY[existing.severity_tier]:
                deduped[key] = routed

        # 2. Apply DPDP and Active Operational Fire suppression
        gated = [_apply_suppression(sig, accounts.get(sig.account_id)) for sig in deduped.values()]

        # 3. Sort stably by severity tier then apply per-owner burn budget (demote overflow to weekly_review)
        gated.sort(key=lambda s: (_TIER_PRIORITY[s.severity_tier], s.id))
        owner_used: dict[str, int] = defaultdict(int)
        final: list[SignalItem] = []
        for sig in gated:
            if sig.actionable and sig.severity_tier in {"critical_push", "daily_digest"}:
                if owner_used[sig.owner] < self.per_owner_daily_budget:
                    owner_used[sig.owner] += 1
                    final.append(sig)
                else:
                    final.append(sig.model_copy(update={"severity_tier": "weekly_review"}))
            else:
                final.append(sig)
        return final
