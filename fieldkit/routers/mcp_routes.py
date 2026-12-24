"""Modular FastAPI routes for Hardened MCP 2026-07-28 Client Bridge (/api/mcp/*)."""
from __future__ import annotations

from typing import Any, Dict, Optional

try:
    from fastapi import Body
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw):  # type: ignore[misc]
        return default

from fieldkit import error_hub as avs_error_hub
from fieldkit import mcp_bridge as avs_mcp_bridge
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["mcp"])

    @router.get("/api/mcp/status")
    def api_mcp_bridge_status():
        return ctx["mcp_bridge"].list_status()

    @router.get("/api/mcp/audit")
    def api_mcp_bridge_audit(limit: int = 30):
        return {"ok": True, "frames": avs_mcp_bridge.get_recent_mcp_audit_frames(limit=limit)}

    @router.post("/api/mcp/servers/http")
    def api_mcp_register_http(payload: dict):
        p = payload or {}
        try:
            return ctx["mcp_bridge"].register_http_server(
                str(p.get("server_id") or ""),
                str(p.get("endpoint_url") or ""),
                oauth_resource=str(p.get("oauth_resource") or ""),
                access_token=str(p.get("access_token") or ""),
                explicit_audience=str(p.get("explicit_audience") or ""),
                allow_private_lan=bool(p.get("allow_private_lan", False)),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/mcp/servers/stdio/inspect")
    def api_mcp_inspect_stdio(payload: dict):
        p = payload or {}
        gate = avs_mcp_bridge.inspect_stdio_launch_gate(
            str(p.get("command") or ""),
            list(p.get("args") or []),
            env_overrides=dict(p.get("env_overrides") or {}),
            base_dir=ctx["base_dir"],
            strongbox=ctx["strongbox"],
            extra_forbidden_secrets=ctx["iter_active_vault_secrets"](),
        )
        return {k: v for k, v in gate.items() if not k.startswith("_")}

    @router.post("/api/mcp/servers/stdio")
    def api_mcp_register_stdio(payload: dict):
        p = payload or {}
        try:
            return ctx["mcp_bridge"].register_stdio_server(
                str(p.get("server_id") or ""),
                str(p.get("command") or ""),
                list(p.get("args") or []),
                env_overrides=dict(p.get("env_overrides") or {}),
                approved_launch=bool(p.get("approved_launch", False)),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/mcp/servers/{server_id}/discover")
    def api_mcp_discover_tools(server_id: str, payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        try:
            return ctx["mcp_bridge"].discover_tools(
                server_id,
                access_token=str(p.get("access_token") or ""),
                explicit_audience=str(p.get("explicit_audience") or ""),
                auto_approve_clean=bool(p.get("auto_approve_clean", False)),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/mcp/tools/approve")
    def api_mcp_approve_tool(payload: dict):
        p = payload or {}
        try:
            return ctx["mcp_bridge"].approve_tool_pin(str(p.get("server_id") or ""), p.get("tool_def") or {})
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/mcp/tools/call")
    def api_mcp_call_tool(payload: dict):
        p = payload or {}
        try:
            return ctx["mcp_bridge"].call_tool(
                str(p.get("namespaced_tool") or ""),
                p.get("arguments") if isinstance(p.get("arguments"), dict) else {},
                access_token=str(p.get("access_token") or ""),
                explicit_audience=str(p.get("explicit_audience") or ""),
                verify_live_pin=bool(p.get("verify_live_pin", True)),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/mcp/oauth/pkce")
    def api_mcp_oauth_pkce(payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        pkce = avs_mcp_bridge.generate_pkce_pair()
        if p.get("authorization_endpoint") and p.get("client_id") and p.get("redirect_uri") and p.get("resource_uri"):
            try:
                auth = avs_mcp_bridge.build_oauth21_authorize_url(
                    str(p["authorization_endpoint"]),
                    client_id=str(p["client_id"]),
                    redirect_uri=str(p["redirect_uri"]),
                    resource_uri=str(p["resource_uri"]),
                    pkce_challenge=pkce["code_challenge"],
                    scope=str(p.get("scope") or "mcp:tools"),
                )
                return {"ok": True, **pkce, **auth}
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
        return {"ok": True, **pkce}

    @router.post("/api/mcp/oauth/cimd")
    def api_mcp_oauth_cimd(payload: dict):
        p = payload or {}
        try:
            doc = avs_mcp_bridge.build_cimd_document(
                str(p.get("client_id_url") or ""),
                list(p.get("redirect_uris") or [f"http://127.0.0.1:{ctx['get_server_port']()}/api/mcp/oauth/callback"]),
                client_name=str(p.get("client_name") or "AetherVault Studio MCP Client"),
                scope=str(p.get("scope") or "mcp:tools"),
            )
            return {"ok": True, "cimd": doc}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @router.get("/.well-known/oauth-protected-resource")
    def mcp_oauth_protected_resource():
        from fieldkit import mcp_inbound
        base = f"http://127.0.0.1:{ctx['get_server_port']()}"
        return mcp_inbound.build_protected_resource_metadata(base)

    @router.get("/.well-known/oauth-authorization-server")
    def mcp_oauth_auth_server():
        from fieldkit import mcp_inbound
        base = f"http://127.0.0.1:{ctx['get_server_port']()}"
        return mcp_inbound.build_auth_server_metadata(base)

    @router.post("/mcp/authorize")
    def mcp_oauth_authorize(payload: dict):
        from fieldkit import mcp_inbound
        p = payload or {}
        return mcp_inbound.issue_pkce_auth_code(
            str(p.get("client_id") or ""),
            str(p.get("redirect_uri") or ""),
            str(p.get("code_challenge") or ""),
            scope=str(p.get("scope") or "read_only"),
        )

    @router.post("/mcp/token")
    def mcp_oauth_token(payload: dict):
        from fieldkit import mcp_inbound
        p = payload or {}
        return mcp_inbound.exchange_pkce_code(
            str(p.get("code") or ""),
            str(p.get("code_verifier") or ""),
            redirect_uri=str(p.get("redirect_uri") or ""),
        )

    @router.get("/api/mcp/oauth/callback")
    def api_mcp_oauth_callback(code: str = "", state: str = "", error: str = ""):
        if error:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(error), "state": state}
        return {"ok": bool(code), "has_code": bool(code), "state": state, "message": "OAuth callback received. Complete PKCE exchange in Connections Hub."}

    @router.get("/api/mcp/catalog")
    def api_mcp_catalog():
        from pathlib import Path
        from fieldkit import mcp_inbound
        code_dir = Path(ctx.get("code_dir") or ctx["base_dir"])
        return mcp_inbound.load_mcp_catalog(code_dir)

    @router.get("/api/mcp/inbound/status")
    def api_mcp_inbound_status():
        from fieldkit import mcp_inbound
        cfg = ctx["get_cfg"]() if callable(ctx.get("get_cfg")) else {}
        tier = str(cfg.get("mcp_inbound_scope") or "read_only")
        relay = bool(cfg.get("mcp_inbound_relay", False))
        paused = bool(cfg.get("mcp_inbound_paused", False))
        return {
            "ok": True,
            "scope_tier": tier,
            "paused": paused,
            "relay_enabled": relay,
            "tools": mcp_inbound.list_tools_for_scope(tier, include_mcp_relay=relay),
            "port": int(ctx["get_server_port"]()),
            "endpoint": f"http://127.0.0.1:{ctx['get_server_port']()}/mcp",
        }

    @router.post("/api/mcp/inbound/scope")
    def api_mcp_inbound_scope(payload: dict):
        from fieldkit import mcp_inbound
        p = payload or {}
        cfg = ctx["get_cfg"]() if callable(ctx.get("get_cfg")) else {}
        if "scope_tier" in p:
            t = str(p["scope_tier"] or "read_only").strip().lower()
            cfg["mcp_inbound_scope"] = t if t in mcp_inbound.MCP_SCOPE_TIERS else "read_only"
        if "paused" in p:
            cfg["mcp_inbound_paused"] = bool(p["paused"])
        if "relay_enabled" in p:
            cfg["mcp_inbound_relay"] = bool(p["relay_enabled"])
        if callable(ctx.get("save_cfg")):
            ctx["save_cfg"](cfg)
        tier = str(cfg.get("mcp_inbound_scope") or "read_only")
        relay = bool(cfg.get("mcp_inbound_relay", False))
        return {
            "ok": True,
            "scope_tier": tier,
            "paused": bool(cfg.get("mcp_inbound_paused", False)),
            "relay_enabled": relay,
            "tools": mcp_inbound.list_tools_for_scope(tier, include_mcp_relay=relay),
        }

    @router.get("/api/mcp/circuit_breaker")
    def api_mcp_circuit_breaker():
        from fieldkit import mcp_inbound
        return {"ok": True, "servers": mcp_inbound.get_circuit_breaker_status()}

    return router
