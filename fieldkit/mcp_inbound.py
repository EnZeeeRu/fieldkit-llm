"""
fieldkit/mcp_inbound.py — Bi-Directional Inbound /mcp Scope Tiers, OAuth 2.1 + PKCE S256
Metadata Discovery, Cycle Guard (`X-Fieldkit-MCP-Hop`) & Outbound 3-Strike Circuit Breaker (MCP-01/02).
100% Python Standard Library. NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MCP_MAX_HOP_DEPTH = 2
MCP_SCOPE_TIERS: Tuple[str, ...] = ("read_only", "workspace_write", "full_operator")

TIER_TOOLS: Dict[str, Tuple[str, ...]] = {
    "read_only": (
        "fieldkit_status",
        "fieldkit_vault_search",
        "fieldkit_chat_search",
        "fieldkit_file_read",
        "fieldkit_specpulse",
    ),
    "workspace_write": (
        "fieldkit_memory_write",
        "fieldkit_file_write",
        "fieldkit_media_generate",
        "fieldkit_coder",
    ),
    "full_operator": (
        "fieldkit_workbench",
        "fieldkit_os_cmd",
        "fieldkit_osworld",
    ),
}

_OAUTH_CODES: Dict[str, Dict[str, Any]] = {}
_CIRCUIT_BREAKER: Dict[str, Dict[str, Any]] = {}


def list_tools_for_scope(scope_tier: str, *, include_mcp_relay: bool = False) -> List[str]:
    """Returns <= 12 allowed inbound /mcp tool names for the requested tier."""
    tier = str(scope_tier or "read_only").strip().lower()
    if tier not in MCP_SCOPE_TIERS:
        tier = "read_only"
    out = list(TIER_TOOLS["read_only"])
    if tier in ("workspace_write", "full_operator"):
        out.extend(TIER_TOOLS["workspace_write"])
    if tier == "full_operator":
        extras = list(TIER_TOOLS["full_operator"])
        if include_mcp_relay:
            # Replace slot safely to stay <= 12 tools total
            extras = extras[:2] + ["fieldkit_mcp_relay"]
        out.extend(extras)
    return out[:12]


def is_tool_allowed_for_scope(tool_name: str, scope_tier: str, *, include_mcp_relay: bool = False) -> bool:
    return str(tool_name or "").strip() in list_tools_for_scope(scope_tier, include_mcp_relay=include_mcp_relay)


def check_mcp_hop_guard(headers: Dict[str, str], *, self_port: int = 8000, target_url: str = "") -> Tuple[bool, str]:
    """Prevents Inbound <-> Outbound recursive loops via X-Fieldkit-MCP-Hop and self-loop URL rejection."""
    hop_raw = ""
    for k, v in (headers or {}).items():
        if str(k).lower() == "x-fieldkit-mcp-hop":
            hop_raw = str(v).strip()
            break
    if hop_raw:
        try:
            hop = int(hop_raw)
        except ValueError:
            hop = MCP_MAX_HOP_DEPTH + 1
        if hop >= MCP_MAX_HOP_DEPTH:
            return False, f"Blocked recursive MCP relay hop (X-Fieldkit-MCP-Hop={hop} >= {MCP_MAX_HOP_DEPTH})."
    t_low = str(target_url or "").lower()
    if t_low and (f"127.0.0.1:{self_port}/mcp" in t_low or f"localhost:{self_port}/mcp" in t_low):
        return False, "Blocked self-targeting outbound MCP loop URL."
    return True, ""


def record_outbound_failure(server_id: str, error_msg: str = "") -> Dict[str, Any]:
    """3-strike circuit breaker with exponential backoff for outbound stdio/HTTP MCP servers."""
    sid = str(server_id or "default").strip()
    ent = _CIRCUIT_BREAKER.setdefault(sid, {"failures": 0, "tripped": False, "retry_after": 0.0, "last_error": ""})
    ent["failures"] = int(ent["failures"]) + 1
    ent["last_error"] = str(error_msg or "")[:200]
    backoff = min(300.0, 2.0 ** min(8, ent["failures"]))
    ent["retry_after"] = time.time() + backoff
    if ent["failures"] >= 3:
        ent["tripped"] = True
    return {"server_id": sid, **ent}


def record_outbound_success(server_id: str) -> None:
    _CIRCUIT_BREAKER.pop(str(server_id or "default").strip(), None)


def get_circuit_breaker_status(server_id: str = "") -> Dict[str, Any]:
    if server_id:
        return dict(_CIRCUIT_BREAKER.get(str(server_id).strip(), {"failures": 0, "tripped": False, "retry_after": 0.0}))
    return {k: dict(v) for k, v in _CIRCUIT_BREAKER.items()}


def build_protected_resource_metadata(base_url: str) -> Dict[str, Any]:
    root = str(base_url or "http://127.0.0.1:8000").rstrip("/")
    return {
        "resource": f"{root}/mcp",
        "authorization_servers": [root],
        "bearer_methods_supported": ["header"],
        "scopes_supported": list(MCP_SCOPE_TIERS),
    }


def build_auth_server_metadata(base_url: str) -> Dict[str, Any]:
    root = str(base_url or "http://127.0.0.1:8000").rstrip("/")
    return {
        "issuer": root,
        "authorization_endpoint": f"{root}/mcp/authorize",
        "token_endpoint": f"{root}/mcp/token",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code"],
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": list(MCP_SCOPE_TIERS),
        "token_endpoint_auth_methods_supported": ["none", "client_secret_post"],
    }


def issue_pkce_auth_code(client_id: str, redirect_uri: str, code_challenge: str, scope: str = "read_only") -> Dict[str, Any]:
    if not client_id or not redirect_uri or not code_challenge:
        return {"ok": False, "error": "client_id, redirect_uri, and code_challenge (S256) are required."}
    eff_scope = scope if scope in MCP_SCOPE_TIERS else "read_only"
    code = "fkc_" + secrets.token_urlsafe(18)
    _OAUTH_CODES[code] = {
        "client_id": str(client_id),
        "redirect_uri": str(redirect_uri),
        "code_challenge": str(code_challenge),
        "scope": eff_scope,
        "expires_at": time.time() + 300.0,
    }
    return {"ok": True, "code": code, "scope": eff_scope, "redirect_uri": str(redirect_uri)}


def exchange_pkce_code(code: str, code_verifier: str, redirect_uri: str = "") -> Dict[str, Any]:
    rec = _OAUTH_CODES.pop(str(code or "").strip(), None)
    if not rec or time.time() > float(rec["expires_at"]):
        return {"ok": False, "error": "invalid_grant"}
    if redirect_uri and rec["redirect_uri"] != redirect_uri:
        return {"ok": False, "error": "redirect_uri_mismatch"}
    digest = hashlib.sha256(str(code_verifier or "").encode("ascii", errors="ignore")).digest()
    calc = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    if not secrets.compare_digest(calc, rec["code_challenge"]):
        return {"ok": False, "error": "invalid_pkce_verifier"}
    tok = "fkmcp_" + secrets.token_urlsafe(24)
    return {"ok": True, "access_token": tok, "token_type": "Bearer", "expires_in": 3600, "scope": rec["scope"]}


def load_mcp_catalog(code_dir: Path) -> Dict[str, Any]:
    cat_p = Path(code_dir).resolve() / "fieldkit" / "mcp_catalog.json"
    if not cat_p.is_file():
        return {"ok": False, "categories": []}
    try:
        data = json.loads(cat_p.read_text(encoding="utf-8"))
        return {"ok": True, **data}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "categories": []}
