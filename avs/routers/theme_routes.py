"""
avs/routers/theme_routes.py — Standalone Modular FastAPI Router for Theme Studio 2.0 & Custom Modes (Router #12).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from avs import manual_assets as avs_manual
from avs import persona_core as avs_persona_core
from avs.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["themes_modes"])
    code_dir: Path = ctx["code_dir"]
    get_cfg = ctx["get_cfg"]
    state: Dict[str, Any] = ctx["state"]
    theme_presets: Dict[str, Any] = ctx["theme_presets_backend"]
    get_tm = ctx["get_theme_manager"]
    get_mm = ctx["get_mode_manager"]
    save_ws_cfg = ctx["save_cfg"]

    @router.get("/api/themes")
    def api_list_themes(reload: int = 1) -> Dict[str, Any]:
        tm = get_tm()
        if reload:
            tm.reload()
        else:
            tm.sync_if_changed()
        return {"ok": True, "themes": tm.list_public(), "errors": dict(tm.errors), "custom_dir": str(tm.custom_dir)}

    @router.post("/api/themes/export")
    def api_export_custom_theme(payload: dict) -> Dict[str, Any]:
        tm = get_tm()
        p = payload or {}
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Please enter a theme name."}
        cfg = get_cfg()
        colors = p.get("colors") if isinstance(p.get("colors"), dict) else dict(cfg.get("theme_colors") or theme_presets["aether_violet"])
        try:
            return tm.export_custom_theme(
                name=name,
                colors=colors,
                tagline=str(p.get("tagline") or "Custom theme exported from AetherVault Studio"),
                author=str(p.get("author") or cfg.get("user_name") or "Local Creator"),
                icon=str(p.get("icon") or "🎨"),
                custom_css=str(p.get("custom_css") or ""),
                theme_id=str(p.get("id") or ""),
                preview_gradient=str(p.get("preview_gradient") or ""),
                preview_text_color=str(p.get("preview_text_color") or ""),
                preview_border=str(p.get("preview_border") or ""),
                window_shape=str(p.get("window_shape") or "editorial_pill"),
                chat_layout=str(p.get("chat_layout") or "editorial"),
                svg_backdrop_markup=str(p.get("svg_backdrop_markup") or ""),
            )
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @router.delete("/api/themes/{theme_id}")
    def api_delete_custom_theme(theme_id: str) -> Dict[str, Any]:
        return get_tm().delete_custom_theme(theme_id)

    @router.get("/api/aocc")
    def api_get_aocc_guide() -> Dict[str, Any]:
        aocc_p = code_dir / "AOCC.md"
        txt = aocc_p.read_text(encoding="utf-8", errors="replace") if aocc_p.exists() else ""
        return {"ok": bool(txt), "license": "MIT", "path": "AOCC.md", "content": txt}

    @router.get("/api/modes")
    def api_list_modes(reload: int = 1) -> Dict[str, Any]:
        mm = get_mm()
        if reload:
            mm.reload()
        else:
            mm.sync_if_changed()
        return {"ok": True, "active": get_cfg().get("workspace_mode", "assistant"), "modes": mm.list_public(), "errors": dict(mm.errors), "custom_dir": str(mm.custom_dir)}

    @router.post("/api/modes/save")
    def api_save_custom_mode(payload: dict) -> Dict[str, Any]:
        try:
            return get_mm().save_custom_mode(payload or {})
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @router.delete("/api/modes/{mode_id}")
    def api_delete_custom_mode(mode_id: str) -> Dict[str, Any]:
        res = get_mm().delete_custom_mode(mode_id)
        cfg = get_cfg()
        if res.get("ok") and cfg.get("workspace_mode") == res.get("deleted"):
            cfg["workspace_mode"] = "assistant"
            state["workspace_mode"] = "assistant"
            save_ws_cfg(cfg)
        return res

    @router.get("/api/persona/status")
    def api_persona_core_status() -> Dict[str, Any]:
        cfg = get_cfg()
        return avs_persona_core.build_persona_status(
            code_dir,
            active_mode=str(cfg.get("workspace_mode") or "assistant"),
            vibe_enabled=bool(cfg.get("vibe_state_enabled", False)),
        )

    @router.post("/api/manual/wiki/save")
    def api_save_custom_wiki(payload: dict) -> Dict[str, Any]:
        return avs_manual.save_custom_wiki_entry(ctx["base_dir"], payload or {})

    return router
