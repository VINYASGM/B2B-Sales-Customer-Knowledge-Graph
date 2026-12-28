"""Shadow-mode preview and live customer ingestion endpoints."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from pydantic import Field

from app.graph.contracts import AuthContext, CamelModel
from app.ingestion.bom_rfq import ChannelKind, parse_channel_message
from app.ingestion.customer_service import ingest_customer_content
from app.ingestion.models import EpisodeFormat, thaw_json
from app.routers import DRAFT_APPROVER_ROLES, STEWARD_ROLES, record_audit_event, require_rest_auth

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])
_WEBHOOK_MAX_SKEW_SECONDS = 300


class OnboardingPreviewRequest(CamelModel):
    sources: list[str] = Field(default_factory=list)
    content: str | None = None
    format: EpisodeFormat = "json"
    source_system: str = "shadow_upload"


class OnboardingIngestRequest(CamelModel):
    content: str
    format: EpisodeFormat = "json"
    source_system: str = "shadow_upload"


class ChannelMessageRequest(CamelModel):
    channel: ChannelKind
    message_id: str
    body: str
    sender: str | None = None
    received_at: str | None = None


class FieldCaptureRequest(CamelModel):
    capture_id: str
    body: str
    location: str | None = None
    sender: str | None = None
    captured_at: str | None = None


_THIS_PARENTS = Path(__file__).resolve().parents
_PKG_SAMPLES_DIR = _THIS_PARENTS[1] / "ingestion" / "samples"
_SCRIPTS_DIR = (_THIS_PARENTS[4] / "scripts") if len(_THIS_PARENTS) > 4 else _PKG_SAMPLES_DIR


def _resolve_sample_path(filename: str) -> Path:
    packaged = _PKG_SAMPLES_DIR / filename
    if packaged.exists():
        return packaged
    return _SCRIPTS_DIR / filename


@router.get("/samples/{kind}")
async def download_onboarding_sample(
    kind: str,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
):
    """Serve downloadable showcase import sample packs (rich JSON bundle or flat CSV)."""
    if kind == "bundle-json":
        sample_path = _resolve_sample_path("showcase_bundle.json")
        if not sample_path.exists():
            raise HTTPException(status_code=404, detail="Sample bundle file not found.")
        return json.loads(sample_path.read_text(encoding="utf-8"))
    if kind == "flat-csv":
        sample_path = _resolve_sample_path("showcase_import.csv")
        if not sample_path.exists():
            raise HTTPException(status_code=404, detail="Sample CSV file not found.")
        return PlainTextResponse(
            content=sample_path.read_text(encoding="utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="showcase_import.csv"'},
        )
    raise HTTPException(status_code=404, detail=f"Unknown sample kind '{kind}'. Use bundle-json or flat-csv.")


@router.post("/preview")
async def preview_onboarding(
    body: OnboardingPreviewRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth("ckg:read")),
) -> dict[str, object]:
    repo = request.app.state.repo
    if body.content is not None:
        summary = ingest_customer_content(
            repo=repo,
            auth=auth,
            content=body.content,
            fmt=body.format,
            source_system=body.source_system,
            dry_run=True,
        )
        accounts = repo.list_accounts(auth)
        valid_pan_gstin = sum(1 for p in summary.previews if p.pan or p.gstin)
        pct = round((valid_pan_gstin / len(summary.previews)) * 100) if summary.previews else 0
        return {
            **summary.model_dump(by_alias=True),
            "sourcesAnalyzed": body.sources or [body.source_system],
            "resolvedClusters": summary.new_accounts_created + summary.accounts_merged,
            "panGstinLinkedPct": pct,
            "contestedQueued": summary.possible_matches_queued,
            "flagshipAccountId": accounts[0].id if accounts else None,
        }

    accounts = repo.list_accounts(auth)
    matches = repo.list_matches(auth)
    flagship = accounts[0].id if accounts else None
    linked = sum(1 for a in accounts if a.hierarchy.pan and a.hierarchy.pan != "PENDING")
    return {
        "zeroMutations": True,
        "sourcesAnalyzed": body.sources,
        "resolvedClusters": len(accounts),
        "panGstinLinkedPct": round((linked / len(accounts)) * 100) if accounts else 0,
        "contestedQueued": sum(1 for m in matches if m.status == "pending"),
        "flagshipAccountId": flagship,
    }


@router.post("/ingest")
async def ingest_onboarding(
    body: OnboardingIngestRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    if not body.content.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ingestion content cannot be empty.",
        )
    repo = request.app.state.repo
    summary = ingest_customer_content(
        repo=repo,
        auth=auth,
        content=body.content,
        fmt=body.format,
        source_system=body.source_system,
        dry_run=False,
    )
    record_audit_event(
        request,
        action="onboarding.ingest",
        resource=f"source:{body.source_system}",
        outcome="allowed" if summary.records_accepted > 0 else "error",
        metadata={
            "format": body.format,
            "accepted": summary.records_accepted,
            "rejected": summary.records_rejected,
            "newAccounts": summary.new_accounts_created,
            "merged": summary.accounts_merged,
            "possibleMatches": summary.possible_matches_queued,
        },
    )
    if summary.records_accepted == 0 and summary.records_rejected > 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "All records failed validation.",
                "errors": [e.model_dump(by_alias=True) for e in summary.errors],
            },
        )
    return summary.model_dump(by_alias=True)


@router.post("/channel-message", status_code=status.HTTP_201_CREATED)
async def ingest_channel_message(
    body: ChannelMessageRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=STEWARD_ROLES)),
) -> dict[str, object]:
    try:
        episode = parse_channel_message(
            tenant_id=auth.tenant_id,
            channel=body.channel,
            message_id=body.message_id,
            body=body.body,
            sender=body.sender,
            received_at=body.received_at,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    parsed = thaw_json(episode.raw_payload)
    record_audit_event(
        request,
        action="onboarding.channel_message",
        resource=f"channel:{body.channel}:{episode.source_record_id}",
        outcome="allowed",
        metadata={
            "message_kind": parsed["message_kind"],
            "active_fire": parsed["active_fire"],
            "bom_item_count": len(parsed["bom_items"]),
        },
    )
    return {
        "episodeId": episode.episode_id,
        "sourceSystem": episode.source_system,
        "sourceRecordId": episode.source_record_id,
        "payloadHash": episode.payload_hash,
        "messageKind": parsed["message_kind"],
        "activeFire": parsed["active_fire"],
        "gstins": parsed["gstins"],
        "emails": parsed["emails"],
        "phones": parsed["phones"],
        "bomItems": parsed["bom_items"],
    }


@router.post("/field-capture", status_code=status.HTTP_201_CREATED)
async def ingest_field_capture(
    body: FieldCaptureRequest,
    request: Request,
    auth: AuthContext = Depends(require_rest_auth(required_roles=DRAFT_APPROVER_ROLES)),
) -> dict[str, object]:
    """Ingest mobile/offline trade-show notes or badge transcripts into an idempotent RawEpisode."""
    try:
        episode = parse_channel_message(
            tenant_id=auth.tenant_id,
            channel="field_capture",
            message_id=body.capture_id,
            body=body.body,
            sender=body.sender or auth.subject_id,
            received_at=body.captured_at,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    parsed = thaw_json(episode.raw_payload)
    record_audit_event(
        request,
        action="onboarding.field_capture",
        resource=f"field:{episode.source_record_id}",
        metadata={
            "location": body.location,
            "message_kind": parsed["message_kind"],
            "bom_item_count": len(parsed["bom_items"]),
        },
    )
    return {
        "episodeId": episode.episode_id,
        "sourceSystem": episode.source_system,
        "sourceRecordId": episode.source_record_id,
        "payloadHash": episode.payload_hash,
        "location": body.location,
        "messageKind": parsed["message_kind"],
        "activeFire": parsed["active_fire"],
        "gstins": parsed["gstins"],
        "emails": parsed["emails"],
        "phones": parsed["phones"],
        "bomItems": parsed["bom_items"],
    }


def _verify_webhook_hmac(secret: str, timestamp_raw: str, signature_raw: str, body: bytes) -> None:
    if not timestamp_raw or not signature_raw:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing webhook signature or timestamp headers.",
        )
    try:
        ts_val = int(timestamp_raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook timestamp header.",
        ) from exc
    if abs(int(time.time()) - ts_val) > _WEBHOOK_MAX_SKEW_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Webhook timestamp outside replay tolerance window.",
        )
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"),
        f"{timestamp_raw}.".encode("ascii") + body,
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(expected, signature_raw.strip()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook HMAC signature.",
        )


@router.post("/webhooks/{channel}", status_code=status.HTTP_201_CREATED)
async def ingest_signed_webhook(channel: ChannelKind, request: Request) -> dict[str, object]:
    """Receive signed channel webhooks (HMAC-SHA256 + replay window, fail-closed)."""
    secret = os.getenv("CKG_WEBHOOK_SECRET", "").strip()
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Webhook ingestion is disabled (CKG_WEBHOOK_SECRET not configured).",
        )
    raw_body = await request.body()
    _verify_webhook_hmac(
        secret,
        request.headers.get("x-ckg-timestamp", ""),
        request.headers.get("x-ckg-signature", ""),
        raw_body,
    )
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid JSON webhook payload.",
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Webhook payload must be a JSON object.",
        )
    tenant_id = str(payload.get("tenantId") or payload.get("tenant_id") or "").strip()
    message_id = str(payload.get("messageId") or payload.get("message_id") or "").strip()
    body_text = str(payload.get("body") or "")
    sender = payload.get("sender")
    received_at = payload.get("receivedAt") or payload.get("received_at")
    try:
        episode = parse_channel_message(
            tenant_id=tenant_id,
            channel=channel,
            message_id=message_id,
            body=body_text,
            sender=str(sender) if sender is not None else None,
            received_at=str(received_at) if received_at is not None else None,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    parsed = thaw_json(episode.raw_payload)
    logger = getattr(request.app.state, "audit_logger", None)
    if logger is not None:
        from datetime import UTC, datetime
        from uuid import uuid4

        from app.graph.contracts import AuditEvent

        logger.record(
            AuditEvent(
                event_id=f"aud-{uuid4().hex[:10]}",
                tenant_id=tenant_id,
                actor_subject_id=f"webhook:{channel}",
                action="onboarding.webhook.ingest",
                resource=f"channel:{channel}:{episode.source_record_id}",
                outcome="allowed",
                timestamp=datetime.now(UTC).isoformat(),
                metadata={
                    "message_kind": parsed["message_kind"],
                    "active_fire": parsed["active_fire"],
                    "bom_item_count": len(parsed["bom_items"]),
                },
            )
        )
    return {
        "episodeId": episode.episode_id,
        "sourceSystem": episode.source_system,
        "sourceRecordId": episode.source_record_id,
        "payloadHash": episode.payload_hash,
        "messageKind": parsed["message_kind"],
        "activeFire": parsed["active_fire"],
        "gstins": parsed["gstins"],
        "emails": parsed["emails"],
        "phones": parsed["phones"],
        "bomItems": parsed["bom_items"],
    }
