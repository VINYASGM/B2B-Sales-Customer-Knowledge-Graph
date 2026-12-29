"""Stateless Streamable-HTTP MCP server mounted at /mcp (read-only default tools)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.graph.contracts import AuditEvent, AuditLogger, AuthContext, TokenVerifier
from app.workflows.account_brief import AccountBriefWorkflow, match_accounts_by_lookup
from app.workflows.lead_discovery import LeadDiscoveryWorkflow, discover_public_lookalikes
from app.workflows.next_need_signals import infer_account_next_needs
from app.workflows.territory_query import TerritoryQueryWorkflow

from .auth import InsufficientScopeError, InvalidTokenError

MCP_AUDIENCE = "https://ckg.local/mcp"
MCP_READ_SCOPE = "ckg:read"
RFC9728_CHALLENGE = 'Bearer resource_metadata="/.well-known/oauth-protected-resource"'

READ_ONLY_TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_account_brief",
        "description": "Retrieve a cited, fire-circuit-breaker-aware account brief (read-only).",
        "inputSchema": {
            "type": "object",
            "properties": {"account_id": {"type": "string"}, "max_hops": {"type": "integer", "enum": [1, 2]}},
            "required": ["account_id"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "query_territory",
        "description": "Compile a natural-language territory query into filter chips and deterministic counts.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}, "hops": {"type": "integer", "enum": [1, 2]}},
            "required": ["query"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "list_signals",
        "description": "List authorized Next-Need Signals with active-fire and DPDP suppression flags.",
        "inputSchema": {"type": "object", "properties": {}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "discover_leads",
        "description": "Discover DPDP-eligible buying-committee candidates across authorized accounts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "icp_keywords": {"type": "array", "items": {"type": "string"}},
                "technographic_keywords": {"type": "array", "items": {"type": "string"}},
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "lookup_account",
        "description": "Look up an account by company name, GSTIN, PAN, CIN, email domain, or phone (read-only).",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "discover_public_leads",
        "description": "Rank public-record companies that have never ordered (order_count=0) resembling existing customers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "top_k": {"type": "integer"},
                "industry": {"type": "string"},
                "pin_prefix": {"type": "string"},
            },
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
    {
        "name": "get_next_need_inference",
        "description": "Infer buying stage, project activity, and likely next product needs with evidence citations.",
        "inputSchema": {
            "type": "object",
            "properties": {"account_id": {"type": "string"}},
            "required": ["account_id"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False},
    },
]

router = APIRouter(tags=["mcp"])


def _jsonrpc_result(req_id: Any, result: dict[str, Any]) -> JSONResponse:
    return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": result})


def _jsonrpc_error(req_id: Any, code: int, message: str) -> JSONResponse:
    return JSONResponse({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}})


def _emit_audit(
    audit_logger: AuditLogger,
    auth: AuthContext,
    *,
    action: str,
    resource: str,
    outcome: str,
    metadata: dict[str, str | int | bool | None] | None = None,
) -> None:
    """Record pseudonymous metadata only (never raw tokens, emails, or PII)."""
    audit_logger.record(
        AuditEvent(
            event_id=f"aud-{uuid4().hex[:12]}",
            tenant_id=auth.tenant_id,
            actor_subject_id=auth.subject_id,
            action=action,
            resource=resource,
            outcome=outcome,  # type: ignore[arg-type]
            timestamp=datetime.now(UTC).isoformat(),
            metadata=metadata or {},
        )
    )


def _extract_bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    token = header[7:].strip()
    return token or None


@router.get("/mcp")
async def mcp_get_not_allowed() -> Response:
    return Response(status_code=405, headers={"Allow": "POST"})


@router.post("/mcp")
async def mcp_endpoint(request: Request) -> JSONResponse:
    verifier: TokenVerifier = request.app.state.token_verifier
    audit_logger: AuditLogger = request.app.state.audit_logger

    token = _extract_bearer(request)
    if not token:
        return JSONResponse(
            status_code=401,
            headers={"WWW-Authenticate": RFC9728_CHALLENGE},
            content={"error": "unauthorized", "detail": "Missing bearer token"},
        )

    try:
        auth = verifier.verify_bearer(token, MCP_AUDIENCE, MCP_READ_SCOPE)
    except InvalidTokenError:
        return JSONResponse(
            status_code=401,
            headers={"WWW-Authenticate": RFC9728_CHALLENGE},
            content={"error": "invalid_token", "detail": "Bearer token rejected"},
        )
    except InsufficientScopeError as exc:
        return JSONResponse(
            status_code=403,
            content={"error": "insufficient_scope", "detail": str(exc)},
        )

    body = await request.json()
    req_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    if method == "initialize":
        _emit_audit(audit_logger, auth, action="mcp.initialize", resource="/mcp", outcome="allowed")
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": "2025-11-25",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "customer-knowledge-graph-mcp", "version": "0.1.0"},
            },
        )

    if method == "tools/list":
        _emit_audit(audit_logger, auth, action="mcp.tools_list", resource="/mcp", outcome="allowed")
        return _jsonrpc_result(req_id, {"tools": READ_ONLY_TOOLS})

    if method == "tools/call":
        return await _handle_tool_call(request, auth, audit_logger, req_id, params)

    return _jsonrpc_error(req_id, -32601, f"Unsupported MCP method: {method}")


async def _handle_tool_call(
    request: Request,
    auth: AuthContext,
    audit_logger: AuditLogger,
    req_id: Any,
    params: dict[str, Any],
) -> JSONResponse:
    tool_name = str(params.get("name", ""))
    arguments = params.get("arguments") or {}
    repo = request.app.state.repo

    if tool_name == "get_account_brief":
        account_id = str(arguments.get("account_id", ""))
        account = repo.get_account(account_id, auth)
        if account is None:
            _emit_audit(
                audit_logger,
                auth,
                action="mcp.tools_call",
                resource=tool_name,
                outcome="denied",
                metadata={"account_id": account_id},
            )
            return _jsonrpc_error(req_id, -32004, "Account not found or unauthorized")

        brief_wf: AccountBriefWorkflow = request.app.state.brief_workflow
        brief = await brief_wf.build_brief(
            account=account,
            auth=auth,
            raw_text_hits=[ev.summary for ev in account.timeline[:3]],
            max_hops=2 if arguments.get("max_hops") != 1 else 1,
        )
        payload = brief.model_dump(by_alias=True)
        _emit_audit(
            audit_logger,
            auth,
            action="mcp.tools_call",
            resource=tool_name,
            outcome="allowed",
            metadata={"account_id": account_id},
        )
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                "structuredContent": payload,
            },
        )

    if tool_name == "query_territory":
        query_text = str(arguments.get("query", ""))
        hops = 1 if arguments.get("hops") == 1 else 2
        tq_wf: TerritoryQueryWorkflow = request.app.state.territory_workflow
        res = await tq_wf.execute(accounts=repo.list_accounts(auth), query=query_text, hops=hops)
        payload = res.model_dump(by_alias=True)
        _emit_audit(
            audit_logger,
            auth,
            action="mcp.tools_call",
            resource=tool_name,
            outcome="allowed",
            metadata={"hops": hops, "result_count": res.total_count},
        )
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                "structuredContent": payload,
            },
        )

    if tool_name == "list_signals":
        signals = [s.model_dump(by_alias=True) for s in repo.list_signals(auth)]
        _emit_audit(
            audit_logger,
            auth,
            action="mcp.tools_call",
            resource=tool_name,
            outcome="allowed",
            metadata={"signal_count": len(signals)},
        )
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(signals, ensure_ascii=False)}],
                "structuredContent": {"signals": signals},
            },
        )

    if tool_name == "discover_leads":
        ld_wf: LeadDiscoveryWorkflow = request.app.state.lead_discovery_workflow
        res = ld_wf.discover(
            accounts=repo.list_accounts(auth),
            icp_keywords=arguments.get("icp_keywords"),
            technographic_keywords=arguments.get("technographic_keywords"),
        )
        payload = res.model_dump(by_alias=True)
        _emit_audit(
            audit_logger,
            auth,
            action="mcp.tools_call",
            resource=tool_name,
            outcome="allowed",
            metadata={"candidate_count": len(res.candidates), "suppressed_count": res.suppressed_count},
        )
        return _jsonrpc_result(
            req_id,
            {
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                "structuredContent": payload,
            },
        )

    if tool_name == "lookup_account":
        q_text = str(arguments.get("query", ""))
        hits = match_accounts_by_lookup(repo.list_accounts(auth), q_text)
        payload = {"hits": [h.model_dump(by_alias=True) for h in hits]}
        _emit_audit(audit_logger, auth, action="mcp.tools_call", resource=tool_name, outcome="allowed", metadata={"hits": len(hits)})
        return _jsonrpc_result(
            req_id,
            {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "structuredContent": payload},
        )

    if tool_name == "discover_public_leads":
        res = discover_public_lookalikes(
            repo.list_accounts(auth),
            repo.list_prospects(auth),
            top_k=int(arguments.get("top_k", 10)),
            industry=arguments.get("industry"),
            pin_prefix=arguments.get("pin_prefix"),
        )
        payload = res.model_dump(by_alias=True)
        _emit_audit(audit_logger, auth, action="mcp.tools_call", resource=tool_name, outcome="allowed", metadata={"leads": len(res.leads)})
        return _jsonrpc_result(
            req_id,
            {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "structuredContent": payload},
        )

    if tool_name == "get_next_need_inference":
        account_id = str(arguments.get("account_id", ""))
        account = repo.get_account(account_id, auth)
        if account is None:
            _emit_audit(audit_logger, auth, action="mcp.tools_call", resource=tool_name, outcome="denied", metadata={"account_id": account_id})
            return _jsonrpc_error(req_id, -32004, "Account not found or unauthorized")
        peers = repo.list_accounts(auth)
        inf = infer_account_next_needs(account, peers)
        payload = inf.model_dump(by_alias=True)
        _emit_audit(audit_logger, auth, action="mcp.tools_call", resource=tool_name, outcome="allowed", metadata={"account_id": account_id})
        return _jsonrpc_result(
            req_id,
            {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}], "structuredContent": payload},
        )

    _emit_audit(audit_logger, auth, action="mcp.tools_call", resource=tool_name, outcome="denied")
    return _jsonrpc_error(req_id, -32601, f"Unknown or disallowed tool: {tool_name}")
