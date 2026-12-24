"""
fieldkit/routers/lang_skills_routes.py — Modular FastAPI Router #15: Language Proofreader/Locales,
Custom /Skills & Health Probes (14 routes extracted cleanly out of assistant_server.py).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import re
import time
from typing import Any, Dict

from fieldkit import language_tools as avs_lang, rack_ops as avs_rack
from fieldkit.routers import make_router

try:
    from fastapi.responses import JSONResponse
except Exception:  # pragma: no cover
    JSONResponse = None  # type: ignore[assignment]


def _mount_lang_routes(router: Any, ctx: Dict[str, Any]) -> None:
    base_dir = ctx["base_dir"]
    get_cfg = ctx["get_cfg"]
    state = ctx["state"]

    @router.get("/api/lang/status")
    def api_lang_status() -> Dict[str, Any]:
        cfg = get_cfg()
        caps = avs_lang.get_language_capabilities(
            model_dir=ctx["model_dir"],
            locales_dir=ctx["locales_dir"],
            custom_locales_dir=ctx["custom_locales_dir"],
        )
        caps.update({
            "ui_language": cfg.get("ui_language", "en"),
            "speech_locale": cfg.get("speech_locale", "en-US"),
            "spellcheck_enabled": bool(cfg.get("spellcheck_enabled", True)),
            "translate_bridge_mode": cfg.get("translate_bridge_mode", "native"),
            "languagetool_url": str(cfg.get("languagetool_url") or ""),
            "custom_dictionary_count": len(avs_lang.load_custom_dictionary(base_dir)),
            "lore_whitelist_size": len(ctx["collect_lore_whitelist_words"]()),
        })
        return caps

    @router.get("/api/lang/locales")
    def api_list_locales() -> Dict[str, Any]:
        return {
            "ok": True,
            "active": str(get_cfg().get("ui_language") or "en"),
            "locales": avs_lang.list_available_locales(ctx["locales_dir"], ctx["custom_locales_dir"]),
        }

    @router.get("/api/lang/template")
    def api_export_locale_template(code: str = "pt") -> Dict[str, Any]:
        return avs_lang.export_locale_template(ctx["locales_dir"], target_code=code)

    @router.get("/api/lang/locale/{lang_code}")
    def api_get_locale_pack(lang_code: str) -> Dict[str, Any]:
        return avs_lang.load_locale_pack(ctx["locales_dir"], lang_code, custom_locales_dir=ctx["custom_locales_dir"])

    @router.post("/api/lang/spellcheck")
    def api_lang_spellcheck(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        return avs_lang.spellcheck_text(
            str(p.get("text") or ""),
            lang=str(p.get("lang") or "auto"),
            custom_words=ctx["collect_lore_whitelist_words"](),
        )

    @router.post("/api/lang/proofread")
    def api_lang_proofread(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        cfg = get_cfg()
        lt_url = str(p.get("languagetool_url") if p.get("languagetool_url") is not None else (cfg.get("languagetool_url") or "")).strip()
        return avs_lang.proofread_text(
            str(p.get("text") or ""),
            lang=str(p.get("lang") or cfg.get("ui_language") or "auto"),
            custom_words=ctx["collect_lore_whitelist_words"](),
            base_dir=base_dir,
            languagetool_url=lt_url,
            offline_mode=bool(state.get("offline_mode", False)),
        )


def _mount_lang_extra_and_skills(router: Any, ctx: Dict[str, Any]) -> None:
    base_dir = ctx["base_dir"]
    get_cfg = ctx["get_cfg"]
    state = ctx["state"]

    @router.post("/api/lang/dictionary/add")
    def api_lang_dictionary_add(payload: dict) -> Dict[str, Any]:
        return avs_lang.add_custom_dictionary_word(base_dir, str((payload or {}).get("word") or "").strip())

    @router.post("/api/lang/translate")
    def api_lang_translate(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        return avs_lang.translate_text(
            str(p.get("text") or ""),
            to_lang=str(p.get("to") or get_cfg().get("ui_language") or "en"),
            from_lang=str(p.get("from") or "auto"),
            model_dir=ctx["model_dir"],
        )

    @router.post("/api/lang/install_pack")
    def api_lang_install_pack(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        return avs_lang.install_argos_language_pair(
            str(p.get("from_code") or "en"),
            str(p.get("to_code") or "es"),
            model_dir=ctx["model_dir"],
            offline_mode=bool(state.get("offline_mode")),
        )

    @router.get("/api/skills")
    def api_get_skills() -> Dict[str, Any]:
        return {"ok": True, "skills": ctx["load_custom_skills"]()}

    @router.post("/api/skills/save")
    def api_save_skill(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        label = str(p.get("label") or "").strip()[:60]
        category = str(p.get("category") or "Custom").strip()[:40]
        prompt = str(p.get("prompt") or "").strip()
        if not label or not prompt:
            return {"ok": False, "error": "Both label and prompt are required."}
        sid = str(p.get("id") or re.sub(r"[^a-zA-Z0-9_-]", "_", label.lower()) + "_" + str(int(time.time()))[-4:])
        skills = list(ctx["load_custom_skills"]())
        replaced = False
        for i, s in enumerate(skills):
            if s.get("id") == sid:
                skills[i] = {"id": sid, "category": category, "label": label, "prompt": prompt}
                replaced = True
                break
        if not replaced:
            skills.append({"id": sid, "category": category, "label": label, "prompt": prompt})
        ctx["save_custom_skills"](skills)
        return {"ok": True, "skills": skills}

    @router.post("/api/skills/delete")
    def api_delete_skill(payload: dict) -> Dict[str, Any]:
        sid = str((payload or {}).get("id") or "").strip()
        skills = [s for s in ctx["load_custom_skills"]() if s.get("id") != sid]
        ctx["save_custom_skills"](skills)
        return {"ok": True, "skills": skills}


def _mount_health_routes(router: Any, ctx: Dict[str, Any]) -> None:
    state = ctx["state"]
    get_cfg = ctx["get_cfg"]

    @router.get("/health/live")
    def api_health_live() -> Dict[str, Any]:
        return {
            "ok": True,
            "status": "draining" if avs_rack.is_draining() else "alive",
            "version": ctx["app_version"],
            "codename": ctx["app_codename"],
            "headless": ctx["headless_mode"],
            "uptime_sec": round(max(0.0, time.time() - float(state.get("boot_time") or time.time())), 1),
        }

    @router.get("/health/ready")
    def api_health_ready() -> Any:
        if avs_rack.is_draining():
            payload = {"ok": False, "ready": False, "reason": "Server is draining for graceful shutdown."}
            return JSONResponse(status_code=503, content=payload) if JSONResponse is not None else payload
        try:
            with ctx["get_db"]() as conn:
                conn.execute("SELECT 1").fetchone()
        except Exception:
            payload = {"ok": False, "ready": False, "reason": "SQLite memory database not ready."}
            return JSONResponse(status_code=503, content=payload) if JSONResponse is not None else payload
        return {
            "ok": True,
            "ready": True,
            "version": ctx["app_version"],
            "headless": ctx["headless_mode"],
            "active_model": state.get("current_model") or "",
            "brain_mode": get_cfg().get("brain_mode", "local_only"),
            "inference_guard": ctx["local_inference_guard"].stats(),
        }


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["lang_skills_health"])
    _mount_lang_routes(router, ctx)
    _mount_lang_extra_and_skills(router, ctx)
    _mount_health_routes(router, ctx)
    return router
