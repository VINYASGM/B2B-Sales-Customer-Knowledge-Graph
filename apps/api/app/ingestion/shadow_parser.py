"""Shadow-Mode CSV / JSON / NDJSON parser emitting immutable SHA-256 RawEpisode payloads."""
from __future__ import annotations

import csv
import io
import json
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from app.ingestion.models import (
    EpisodeFormat,
    IngestionValidationError,
    ParseError,
    ParsedBatch,
    RawEpisode,
    canonical_payload_hash,
    ensure_utc,
)

DEFAULT_ID_CANDIDATES: tuple[str, ...] = (
    "source_record_id",
    "record_id",
    "id",
    "invoice_no",
    "voucher_number",
    "ticket_id",
    "tender_id",
    "cin",
    "gstin",
)
DEFAULT_MAX_RECORDS = 50_000
DEFAULT_MAX_RECORD_BYTES = 1_048_576  # 1 MiB per record


def infer_format(path: Path) -> EpisodeFormat:
    """Infer episode file format from extension."""
    ext = path.suffix.lower()
    if ext == ".csv":
        return "csv"
    if ext in {".ndjson", ".jsonl"}:
        return "ndjson"
    if ext == ".json":
        return "json"
    raise IngestionValidationError(f"Unsupported Shadow-Mode file extension: '{ext}'.")


def _extract_source_id(
    record: dict[str, Any],
    id_field_candidates: Sequence[str],
) -> str:
    for candidate in id_field_candidates:
        val = record.get(candidate)
        if val is not None and str(val).strip():
            return str(val).strip()
    return f"hash:{canonical_payload_hash(record)[:24]}"


def _normalize_csv_row(row: dict[Any, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for k, v in row.items():
        if k is None:
            continue
        key = str(k).strip()
        if not key:
            continue
        if isinstance(v, str):
            trimmed = v.strip()
            cleaned[key] = trimmed if trimmed != "" else None
        else:
            cleaned[key] = v
    return cleaned


def _reject_non_standard_json_constant(token: str) -> Any:
    """Reject NaN/Infinity/-Infinity because PostgreSQL JSONB strictly forbids them."""
    raise ValueError(f"Non-standard JSON constant '{token}' is not valid JSONB.")


def _decode_json_records(content: str) -> tuple[list[tuple[int, dict[str, Any]]], list[ParseError]]:
    errors: list[ParseError] = []
    stripped = content.lstrip("\ufeff").strip()
    if not stripped:
        return [], errors
    try:
        parsed = json.loads(stripped, parse_constant=_reject_non_standard_json_constant)
    except (json.JSONDecodeError, ValueError) as exc:
        msg = exc.msg if isinstance(exc, json.JSONDecodeError) else str(exc)
        lineno = exc.lineno if isinstance(exc, json.JSONDecodeError) else 1
        errors.append(
            ParseError(
                line_number=lineno,
                reason=f"Invalid JSON document: {msg}",
                raw_excerpt=stripped[:160],
            )
        )
        return [], errors

    raw_items: list[Any]
    if isinstance(parsed, list):
        raw_items = parsed
    elif isinstance(parsed, dict):
        if isinstance(parsed.get("records"), list):
            raw_items = parsed["records"]
        else:
            raw_items = [parsed]
    else:
        errors.append(
            ParseError(
                line_number=1,
                reason=f"Expected JSON object, list, or {{'records': [...]}}; got {type(parsed).__name__}.",
                raw_excerpt=stripped[:160],
            )
        )
        return [], errors

    records: list[tuple[int, dict[str, Any]]] = []
    for idx, item in enumerate(raw_items, start=1):
        if isinstance(item, dict):
            records.append((idx, item))
        else:
            errors.append(
                ParseError(
                    line_number=idx,
                    reason=f"Expected object record, got {type(item).__name__}.",
                    raw_excerpt=str(item)[:160],
                )
            )
    return records, errors


def _decode_ndjson_records(content: str) -> tuple[list[tuple[int, dict[str, Any]]], list[ParseError]]:
    records: list[tuple[int, dict[str, Any]]] = []
    errors: list[ParseError] = []
    cleaned = content.lstrip("\ufeff")
    for line_no, raw_line in enumerate(cleaned.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            item = json.loads(line, parse_constant=_reject_non_standard_json_constant)
        except (json.JSONDecodeError, ValueError) as exc:
            msg = exc.msg if isinstance(exc, json.JSONDecodeError) else str(exc)
            errors.append(
                ParseError(
                    line_number=line_no,
                    reason=f"Invalid NDJSON line: {msg}",
                    raw_excerpt=line[:160],
                )
            )
            continue
        if not isinstance(item, dict):
            errors.append(
                ParseError(
                    line_number=line_no,
                    reason=f"Expected JSON object per line, got {type(item).__name__}.",
                    raw_excerpt=line[:160],
                )
            )
            continue
        records.append((line_no, item))
    return records, errors


def _decode_csv_records(content: str) -> tuple[list[tuple[int, dict[str, Any]]], list[ParseError]]:
    records: list[tuple[int, dict[str, Any]]] = []
    errors: list[ParseError] = []
    cleaned = content.lstrip("\ufeff")
    if not cleaned.strip():
        return records, errors
    reader = csv.DictReader(io.StringIO(cleaned))
    if not reader.fieldnames:
        errors.append(ParseError(line_number=1, reason="CSV header row is missing.", raw_excerpt=""))
        return records, errors
    for line_no, row in enumerate(reader, start=2):
        # Skip completely blank rows
        if all((v is None or str(v).strip() == "") for k, v in row.items() if k is not None):
            if not row.get(None):
                continue
        if None in row and row[None]:
            errors.append(
                ParseError(
                    line_number=line_no,
                    reason=f"CSV row has {len(row[None])} extra unheadered column(s).",
                    raw_excerpt=str(row[None])[:160],
                )
            )
            continue
        records.append((line_no, _normalize_csv_row(row)))
    return records, errors


def parse_shadow_content(
    content: str,
    *,
    fmt: EpisodeFormat,
    tenant_id: str,
    source_system: str,
    id_field_candidates: Sequence[str] = DEFAULT_ID_CANDIDATES,
    connector_metadata: dict[str, Any] | None = None,
    ingested_at: datetime | None = None,
    max_records: int = DEFAULT_MAX_RECORDS,
    max_record_bytes: int = DEFAULT_MAX_RECORD_BYTES,
) -> ParsedBatch:
    """Parse CSV/JSON/NDJSON text into deduplicated, immutable, SHA-256 RawEpisode objects."""
    if fmt == "csv":
        decoded, errors = _decode_csv_records(content)
    elif fmt == "json":
        decoded, errors = _decode_json_records(content)
    elif fmt == "ndjson":
        decoded, errors = _decode_ndjson_records(content)
    else:
        raise IngestionValidationError(f"Unsupported format: '{fmt}'.")

    if len(decoded) > max_records:
        raise IngestionValidationError(
            f"Batch size {len(decoded)} exceeds max_records={max_records}."
        )

    now = ensure_utc(ingested_at)
    base_meta = dict(connector_metadata or {})
    base_meta.setdefault("format", fmt)
    base_meta.setdefault("ingestion_mode", "shadow")

    episodes: list[RawEpisode] = []
    seen_keys: set[tuple[str, str, str, str]] = set()
    duplicates = 0

    for line_no, record in decoded:
        serialized_size = len(
            json.dumps(record, ensure_ascii=False, separators=(",", ":"), default=str).encode("utf-8")
        )
        if serialized_size > max_record_bytes:
            errors.append(
                ParseError(
                    line_number=line_no,
                    reason=f"Record size {serialized_size}B exceeds max_record_bytes={max_record_bytes}B.",
                    raw_excerpt=str(record)[:160],
                )
            )
            continue

        source_id = _extract_source_id(record, id_field_candidates)
        episode = RawEpisode.create(
            tenant_id=tenant_id,
            source_system=source_system,
            source_record_id=source_id,
            raw_payload=record,
            ingested_at=now,
            connector_metadata={**base_meta, "source_line": line_no},
        )
        if episode.idempotency_key in seen_keys:
            duplicates += 1
            continue
        seen_keys.add(episode.idempotency_key)
        episodes.append(episode)

    return ParsedBatch(
        episodes=tuple(episodes),
        duplicate_count=duplicates,
        parse_errors=tuple(errors),
    )


def parse_shadow_file(
    file_path: str | Path,
    *,
    tenant_id: str,
    source_system: str,
    fmt: EpisodeFormat | None = None,
    id_field_candidates: Sequence[str] = DEFAULT_ID_CANDIDATES,
    connector_metadata: dict[str, Any] | None = None,
    ingested_at: datetime | None = None,
) -> ParsedBatch:
    """Read and parse a local Shadow-Mode CSV, JSON, or NDJSON file."""
    path = Path(file_path)
    effective_fmt = fmt or infer_format(path)
    content = path.read_text(encoding="utf-8-sig")
    meta = {**(connector_metadata or {}), "source_file": path.name}
    return parse_shadow_content(
        content,
        fmt=effective_fmt,
        tenant_id=tenant_id,
        source_system=source_system,
        id_field_candidates=id_field_candidates,
        connector_metadata=meta,
        ingested_at=ingested_at,
    )
