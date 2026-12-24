"""Modular FastAPI routes for Encrypted Local Strongbox (/api/strongbox/*)."""
from __future__ import annotations

from typing import Any, Dict

try:
    from fastapi import File, Request, UploadFile
    from fastapi.responses import JSONResponse
except ImportError:  # pragma: no cover
    def File(default=None, **_kw):  # type: ignore[misc]
        return default
    Request = Any  # type: ignore[misc,assignment]
    UploadFile = Any  # type: ignore[misc,assignment]
    JSONResponse = Any  # type: ignore[misc,assignment]

from fieldkit import strongbox as avs_strongbox
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["strongbox"])

    @router.get("/api/strongbox/status")
    def api_strongbox_status(request: Request):
        sb = ctx["strongbox"]
        st = sb.get_public_status()
        tok = request.cookies.get("avs_strongbox_session") or request.headers.get("x-avs-strongbox") or ""
        st["session_authenticated"] = bool(sb.verify_session_token(tok)) if st.get("enabled") else True
        return st

    @router.post("/api/strongbox/setup")
    def api_strongbox_setup(payload: dict):
        p = payload or {}
        res = ctx["strongbox"].setup_strongbox(
            username=str(p.get("username") or ""),
            password=str(p.get("password") or ""),
            seal_extended_dirs=bool(p.get("seal_extended_dirs", False)),
            telegram_remote_unlock=bool(p.get("telegram_remote_unlock", False)),
            idle_lock_minutes=int(p.get("idle_lock_minutes") or 30),
        )
        if not res.get("ok"):
            return res
        tok = res.pop("session_token", "")
        resp = JSONResponse(content=res)
        if tok:
            resp.set_cookie("avs_strongbox_session", tok, httponly=True, samesite="strict", path="/")
        return resp

    @router.post("/api/strongbox/login")
    def api_strongbox_login(payload: dict):
        p = payload or {}
        res = ctx["strongbox"].unlock_with_password(
            username=str(p.get("username") or ""),
            password=str(p.get("password") or ""),
            totp_code=str(p.get("totp_code") or ""),
            device="web",
        )
        if not res.get("ok"):
            ctx["record_unified_error"](
                "strongbox",
                str(res.get("error") or "Login rejected"),
                code="ERR-22",
                title="Strongbox Unlock Rejected",
                fix="Verify username, password, and 2FA code.",
            )
            return JSONResponse(status_code=401, content=res)
        if res.get("unsealed"):
            ctx["after_strongbox_unseal_refresh"]()
        tok = res.pop("session_token", "")
        resp = JSONResponse(content=res)
        if tok:
            resp.set_cookie("avs_strongbox_session", tok, httponly=True, samesite="strict", path="/")
        return resp

    @router.post("/api/strongbox/recover")
    def api_strongbox_recover(payload: dict):
        p = payload or {}
        res = ctx["strongbox"].recover_with_code(
            username=str(p.get("username") or ""),
            recovery_code=str(p.get("recovery_code") or ""),
            new_password=str(p.get("new_password") or ""),
            reset_2fa=bool(p.get("reset_2fa", True)),
        )
        if not res.get("ok"):
            ctx["record_unified_error"](
                "strongbox",
                str(res.get("error") or "Recovery rejected"),
                code="ERR-22",
                title="Strongbox Recovery Rejected",
                fix="Verify username and an unused offline recovery code.",
            )
            return JSONResponse(status_code=401, content=res)
        ctx["after_strongbox_unseal_refresh"]()
        tok = res.pop("session_token", "")
        resp = JSONResponse(content=res)
        if tok:
            resp.set_cookie("avs_strongbox_session", tok, httponly=True, samesite="strict", path="/")
        return resp

    @router.post("/api/strongbox/lock")
    def api_strongbox_lock():
        res = ctx["strongbox"].lock_vault()
        resp = JSONResponse(content=res)
        resp.delete_cookie("avs_strongbox_session", path="/")
        return resp

    @router.post("/api/strongbox/panic")
    def api_strongbox_panic():
        res = ctx["strongbox"].panic_lock(reason="api_panic")
        resp = JSONResponse(content=res)
        resp.delete_cookie("avs_strongbox_session", path="/")
        return resp

    @router.post("/api/strongbox/totp/begin")
    def api_strongbox_totp_begin():
        return ctx["strongbox"].begin_totp_enrollment()

    @router.post("/api/strongbox/totp/confirm")
    def api_strongbox_totp_confirm(payload: dict):
        return ctx["strongbox"].confirm_totp_enrollment(str((payload or {}).get("code") or ""))

    @router.post("/api/strongbox/totp/disable")
    def api_strongbox_totp_disable(payload: dict):
        p = payload or {}
        return ctx["strongbox"].disable_totp(str(p.get("password") or ""), str(p.get("code") or ""))

    @router.post("/api/strongbox/password")
    def api_strongbox_change_password(payload: dict):
        p = payload or {}
        return ctx["strongbox"].change_password(str(p.get("current_password") or ""), str(p.get("new_password") or ""))

    @router.post("/api/strongbox/recovery/regenerate")
    def api_strongbox_regen_recovery(payload: dict):
        return ctx["strongbox"].regenerate_recovery_codes(str((payload or {}).get("password") or ""))

    @router.post("/api/strongbox/options")
    def api_strongbox_options(payload: dict):
        p = payload or {}
        return ctx["strongbox"].update_options(
            seal_extended_dirs=(bool(p["seal_extended_dirs"]) if "seal_extended_dirs" in p else None),
            telegram_remote_unlock=(bool(p["telegram_remote_unlock"]) if "telegram_remote_unlock" in p else None),
            idle_lock_minutes=(int(p["idle_lock_minutes"]) if "idle_lock_minutes" in p else None),
        )

    @router.post("/api/strongbox/disable")
    def api_strongbox_disable(payload: dict):
        p = payload or {}
        res = ctx["strongbox"].disable_strongbox(str(p.get("password") or ""), str(p.get("totp_code") or ""))
        resp = JSONResponse(content=res)
        if res.get("ok"):
            resp.delete_cookie("avs_strongbox_session", path="/")
        return resp

    @router.post("/api/strongbox/inspect_vault")
    async def api_strongbox_inspect_vault(file: UploadFile = File(...)):
        raw = await file.read()
        if avs_strongbox.is_avsvault_bytes(raw):
            return {"ok": True, "encrypted": True, **avs_strongbox.inspect_avsvault_header(raw)}
        return {"ok": True, "encrypted": False}

    return router
