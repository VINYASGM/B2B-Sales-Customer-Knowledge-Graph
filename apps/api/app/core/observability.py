"""Structured JSON logging with PII/secret redaction and lightweight Prometheus metrics."""
from __future__ import annotations

import logging
import threading
from collections import defaultdict
from collections.abc import MutableMapping
from typing import Any

import structlog

_SENSITIVE_KEY_MARKERS = (
    "authorization",
    "cookie",
    "password",
    "secret",
    "token",
    "api_key",
    "email",
    "phone",
    "mobile",
    "pan",
    "gstin",
)
_HISTOGRAM_BUCKETS: tuple[float, ...] = (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


def redact_sensitive_fields(
    _logger: Any,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Structlog processor redacting secret and PII fields before JSON serialization."""
    cleaned: dict[str, Any] = {}
    for key, value in event_dict.items():
        lowered = str(key).lower()
        if any(marker in lowered for marker in _SENSITIVE_KEY_MARKERS):
            cleaned[key] = "[REDACTED]"
        else:
            cleaned[key] = value
    return cleaned


def configure_observability(level: int = logging.INFO) -> None:
    """Configure structlog JSON output with contextvars request IDs and secret/PII redaction."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive_fields,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class MetricsRegistry:
    """Dependency-free Prometheus exposition registry for HTTP, LLM spend, and bounce-gate metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._http_requests: dict[tuple[str, str, int], int] = defaultdict(int)
        self._http_duration_buckets: dict[tuple[str, str, float], int] = defaultdict(int)
        self._http_duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._http_duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._llm_spend_inr: dict[tuple[str, str, str], float] = defaultdict(float)
        self._bounce_gate_blocks: dict[str, int] = defaultdict(int)

    def record_http_request(self, method: str, path: str, status_code: int, duration_seconds: float) -> None:
        with self._lock:
            self._http_requests[(method, path, status_code)] += 1
            self._http_duration_sum[(method, path)] += duration_seconds
            self._http_duration_count[(method, path)] += 1
            for bound in _HISTOGRAM_BUCKETS:
                if duration_seconds <= bound:
                    self._http_duration_buckets[(method, path, bound)] += 1
            self._http_duration_buckets[(method, path, float("inf"))] += 1

    def record_llm_spend(self, tenant_id: str, provider: str, tier: str, cost_inr: float) -> None:
        with self._lock:
            self._llm_spend_inr[(tenant_id, provider, tier)] += cost_inr

    def record_bounce_gate_block(self, tenant_id: str) -> None:
        with self._lock:
            self._bounce_gate_blocks[tenant_id] += 1

    def render_prometheus(self) -> str:
        lines: list[str] = [
            "# HELP ckg_http_requests_total Total HTTP requests handled.",
            "# TYPE ckg_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status_code), count in sorted(self._http_requests.items()):
                lines.append(
                    f'ckg_http_requests_total{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}",status="{status_code}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP ckg_http_request_duration_seconds HTTP request latency histogram.",
                    "# TYPE ckg_http_request_duration_seconds histogram",
                ]
            )
            for (method, path), total_count in sorted(self._http_duration_count.items()):
                for bound in _HISTOGRAM_BUCKETS:
                    le_val = str(bound)
                    b_count = self._http_duration_buckets[(method, path, bound)]
                    lines.append(
                        f'ckg_http_request_duration_seconds_bucket{{method="{_escape_label(method)}",'
                        f'path="{_escape_label(path)}",le="{le_val}"}} {b_count}'
                    )
                inf_count = self._http_duration_buckets[(method, path, float("inf"))]
                lines.append(
                    f'ckg_http_request_duration_seconds_bucket{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}",le="+Inf"}} {inf_count}'
                )
                lines.append(
                    f'ckg_http_request_duration_seconds_sum{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}"}} {self._http_duration_sum[(method, path)]:.6f}'
                )
                lines.append(
                    f'ckg_http_request_duration_seconds_count{{method="{_escape_label(method)}",'
                    f'path="{_escape_label(path)}"}} {total_count}'
                )
            lines.extend(
                [
                    "# HELP ckg_llm_spend_inr_total Cumulative tenant LLM spend in INR.",
                    "# TYPE ckg_llm_spend_inr_total counter",
                ]
            )
            for (tenant_id, provider, tier), spend in sorted(self._llm_spend_inr.items()):
                lines.append(
                    f'ckg_llm_spend_inr_total{{tenant_id="{_escape_label(tenant_id)}",'
                    f'provider="{_escape_label(provider)}",tier="{_escape_label(tier)}"}} {spend:.4f}'
                )
            lines.extend(
                [
                    "# HELP ckg_bounce_gate_blocks_total Pre-send <2% hard-bounce gate blocks.",
                    "# TYPE ckg_bounce_gate_blocks_total counter",
                ]
            )
            for tenant_id, blocks in sorted(self._bounce_gate_blocks.items()):
                lines.append(
                    f'ckg_bounce_gate_blocks_total{{tenant_id="{_escape_label(tenant_id)}"}} {blocks}'
                )
        return "\n".join(lines) + "\n"
