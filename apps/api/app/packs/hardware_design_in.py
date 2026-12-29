"""FR-A1: Modular Hardware Design-In Pack (prototype-to-production + NRND/EOL alerts)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Literal

from app.graph.contracts import AccountRecord, CamelModel, EpistemicKind

DesignInStage = Literal[
    "none",
    "datasheet_sample",
    "dev_kit",
    "custom_pcb_3d",
    "dfm_review",
    "volume_bom",
]

_STAGE_ORDER: tuple[DesignInStage, ...] = (
    "datasheet_sample",
    "dev_kit",
    "custom_pcb_3d",
    "dfm_review",
    "volume_bom",
)

_STAGE_KEYWORDS: dict[DesignInStage, tuple[str, ...]] = {
    "datasheet_sample": ("datasheet", "sample", "evaluation chip"),
    "dev_kit": ("dev-kit", "dev kit", "devkit", "jetson", "eval board"),
    "custom_pcb_3d": ("custom pcb", "gerber", "3d print", "enclosure", "prototype pcb"),
    "dfm_review": ("dfm", "pilot bom", "design for manufacturing"),
    "volume_bom": ("volume bom", "mass production", "kitting", "production run", "1000-unit"),
}

# Reference NRND / EOL cross-reference table (offline-safe, air-gapped baseline).
_OBSOLESCENCE_CATALOG: dict[str, tuple[Literal["NRND", "EOL"], str, str, str]] = {
    "JETSON-AGX-XAVIER": (
        "EOL",
        "JETSON-AGX-ORIN-64",
        "2026-06-30",
        "NVIDIA Jetson lifecycle notice (reference catalog)",
    ),
    "JETSON-NANO-B01": (
        "EOL",
        "JETSON-ORIN-NANO-8",
        "2025-12-31",
        "NVIDIA Jetson lifecycle notice (reference catalog)",
    ),
    "STM32F407VG": (
        "NRND",
        "STM32H743VIT6",
        "2027-09-30",
        "ST product longevity review (reference catalog)",
    ),
    "TI-LM2596": (
        "NRND",
        "TI-TPS54331",
        "2027-12-31",
        "TI power regulator migration bulletin (reference catalog)",
    ),
}


class ObsolescenceAlert(CamelModel):
    part_number: str
    quantity: int
    lifecycle_status: Literal["NRND", "EOL"]
    replacement_part: str
    last_time_buy_date: str
    provenance_source: str


class HardwareDesignInReport(CamelModel):
    account_id: str
    current_stage: DesignInStage
    detected_stages: list[DesignInStage]
    next_stage: DesignInStage | None
    obsolescence_alerts: list[ObsolescenceAlert]
    upsell_paused_by_fire: bool
    recommended_action: str
    epistemic: EpistemicKind = EpistemicKind.OBSERVED_FACT


def assess_hardware_design_in(
    account: AccountRecord,
    *,
    bom_parts: Sequence[Mapping[str, object]] | None = None,
) -> HardwareDesignInReport:
    """Detect prototype-to-production progression and cross-reference NRND/EOL BOM risks."""
    corpus_parts = [
        *(f"{c.label} {c.value}" for c in account.claims),
        *(f"{e.title} {e.summary}" for e in account.timeline),
    ]
    corpus = " ".join(corpus_parts).lower()

    detected: list[DesignInStage] = []
    for stage in _STAGE_ORDER:
        if any(kw in corpus for kw in _STAGE_KEYWORDS[stage]):
            detected.append(stage)

    current_stage: DesignInStage = detected[-1] if detected else "none"
    if current_stage == "none":
        next_stage: DesignInStage | None = "datasheet_sample"
    else:
        idx = _STAGE_ORDER.index(current_stage)
        next_stage = _STAGE_ORDER[idx + 1] if idx + 1 < len(_STAGE_ORDER) else None

    alerts: list[ObsolescenceAlert] = []
    for item in bom_parts or ():
        raw_part = str(item.get("part_number") or item.get("partNumber") or "").strip().upper()
        if not raw_part or raw_part not in _OBSOLESCENCE_CATALOG:
            continue
        raw_qty = item.get("quantity", 1)
        qty = int(raw_qty) if isinstance(raw_qty, (int, float, str)) and str(raw_qty).isdigit() else 1
        status, replacement, ltb, source = _OBSOLESCENCE_CATALOG[raw_part]
        alerts.append(
            ObsolescenceAlert(
                part_number=raw_part,
                quantity=qty,
                lifecycle_status=status,
                replacement_part=replacement,
                last_time_buy_date=ltb,
                provenance_source=source,
            )
        )

    upsell_paused = account.active_fire.has_fire
    if upsell_paused:
        ticket = account.active_fire.ticket_id or "open P1"
        recommended = f"Pause hardware expansion; resolve operational fire ({ticket}) first."
    elif alerts:
        first = alerts[0]
        recommended = (
            f"Schedule FAE migration review: replace {first.part_number} ({first.lifecycle_status}) "
            f"with {first.replacement_part} before {first.last_time_buy_date}."
        )
    elif current_stage == "none":
        recommended = "Insufficient Evidence: no prototype or BOM milestones observed yet."
    elif next_stage is not None:
        recommended = f"Prepare technical handoff to advance from {current_stage} to {next_stage}."
    else:
        recommended = "Monitor recurring volume BOM reorder cadence and EOL notices."

    return HardwareDesignInReport(
        account_id=account.id,
        current_stage=current_stage,
        detected_stages=detected,
        next_stage=next_stage,
        obsolescence_alerts=alerts,
        upsell_paused_by_fire=upsell_paused,
        recommended_action=recommended,
    )
