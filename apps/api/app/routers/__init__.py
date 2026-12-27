"""FastAPI REST and SSE routers matching the apps/web contract."""

from __future__ import annotations

import json
from typing import Any

from fastapi import Request

from app.graph.contracts import AuthContext

SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}


def get_request_auth(request: Request) -> AuthContext:
    """Return middleware-attached AuthContext or default demo context for standalone dev."""
    return getattr(
        request.state,
        "auth",
        AuthContext(subject_id="demo-user", tenant_id="tenant-demo", scopes=["ckg:read"], is_admin=True),
    )


def format_sse_event(event: str, data: dict[str, Any]) -> str:
    """Format a single Server-Sent Event frame."""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
