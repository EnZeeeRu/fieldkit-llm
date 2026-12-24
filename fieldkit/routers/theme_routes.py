"""
fieldkit/routers/theme_routes.py — Standalone Modular FastAPI Router for Theme Studio 2.0,
Custom Modes & PersonaCore v2.0 (Character Cards V2/V3, World Info Lorebook, Author's Note).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import base64
import time
import zlib
from pathlib import Path
from typing import Any, Dict, Optional

from fieldkit import manual_assets as avs_manual
from fieldkit import persona_core as avs_persona_core
from fieldkit.routers import make_router


def _sync_active_persona_to_cfg(ctx: Dict[str, Any], card: Dict[str, Any]) -> Dict[str, Any]:
    cfg = ctx["get_cfg"]()
    user_name = str(cfg.get("user_name") or "Creator")
    directive = avs_persona_core.compose_core_persona_directive(card, user_name=user_name)
    greeting = avs_persona_core.expand_persona_macros(card.get("first_mes") or "", char_name=card["name"], user_name=user_name)
    cfg["active_persona_id"] = card["id"]
    cfg["ai_name"] = card["name"]
    if directive:
        cfg["persona_prompt"] = directive
    if greeting:
        cfg["greeting_message"] = greeting
    if card.get("avatar_url"):
        cfg["avatar_url"] = card["avatar_url"]
    if card.get("default_mode"):
        cfg["workspace_mode"] = card["default_mode"]
        ctx["state"]["workspace_mode"] = card["default_mode"]
    if card.get("voice_profile"):
        cfg["voice_profile"] = card["voice_profile"]
    cfg["vibe_state_enabled"] = bool(card.get("vibe_enabled", False))
    ctx["save_cfg"](cfg)
    pdf_dir: Path = ctx["pdf_dir"]
    if directive and pdf_dir.is_dir():
        (pdf_dir / "CORE_PERSONA.txt").write_text(directive, encoding="utf-8")
    ctx["state"]["ui_sync_needed"] = True
    return cfg


def _save_imported_avatar_png(base_dir: Path, persona_id: str, raw_png: bytes) -> str:
    assets_dir = Path(base_dir).resolve() / "custom_assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    ts_ms = int(time.time() * 1000)
    fname = f"persona_{persona_id}_{ts_ms}.png"
    (assets_dir / fname).write_bytes(raw_png)
    return f"/custom_asset/{fname}?t={ts_ms}"


def _read_persona_avatar_png(base_dir: Path, avatar_url: str) -> Optional[bytes]:
    clean = str(avatar_url or "").split("?", 1)[0].strip()
    if not clean.startswith(("/custom_asset/", "/custom_assets/")):
        return None
    fname = Path(clean).name
    cand = (Path(base_dir).resolve() / "custom_assets" / fname).resolve()
    if cand.is_file() and cand.suffix.lower() == ".png":
        return cand.read_bytes()
    return None


def _binary_or_json_export(card: Dict[str, Any], base_dir: Path, fmt: str) -> Any:
    if fmt == "json":
        return avs_persona_core.export_sillytavern_card_json(card)
    av_bytes = _read_persona_avatar_png(base_dir, card.get("avatar_url") or "")
    png_bytes = avs_persona_core.export_sillytavern_card_png(card, avatar_png_bytes=av_bytes)
    try:
        from fastapi.responses import Response
        return Response(
            content=png_bytes,
            media_type="image/png",
            headers={"Content-Disposition": f'attachment; filename="{card["id"]}_ccv3.png"'},
        )
    except Exception:
        return {"ok": True, "format": "png_base64", "filename": f"{card['id']}_ccv3.png", "data_base64": base64.b64encode(png_bytes).decode("ascii")}


def _load_lut_sprite_response(code_dir: Path) -> Any:
    lut_p = (Path(code_dir).resolve() / "fieldkit" / "ui" / "telemetry_lut.bin").resolve()
    if not lut_p.is_file():
        return {"ok": False, "error": "LUT asset unavailable."}
    raw = lut_p.read_bytes()
    if not raw.startswith(b"FKLUT01\x00"):
        return {"ok": False, "error": "Invalid LUT header."}
    img_bytes = zlib.decompress(raw[8:])
    try:
        from fastapi.responses import Response
        return Response(content=img_bytes, media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})
    except Exception:
        return {"ok": True, "bytes": len(img_bytes)}


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["themes_modes"])
    base_dir: Path = ctx["base_dir"]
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
        colors = p.get("colors") if isinstance(p.get("colors"), dict) else dict(cfg.get("theme_colors") or theme_presets.get("obsidian_violet") or theme_presets.get("fieldkit_slate") or {})
        try:
            return tm.export_custom_theme(
                name=name,
                colors=colors,
                tagline=str(p.get("tagline") or "Custom theme exported from Fieldkit LLM"),
                author=str(p.get("author") or cfg.get("user_name") or "Local Creator"),
                icon=str(p.get("icon") or "palette"),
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
            base_dir,
            active_mode=str(cfg.get("workspace_mode") or "assistant"),
            vibe_enabled=bool(cfg.get("vibe_state_enabled", False)),
            active_persona_id=str(cfg.get("active_persona_id") or ""),
        )

    @router.get("/api/persona/cards")
    def api_persona_list_cards() -> Dict[str, Any]:
        cfg = get_cfg()
        cards = avs_persona_core.list_persona_cards(base_dir)
        return {
            "ok": True,
            "version": avs_persona_core.PERSONA_CORE_VERSION,
            "active_persona_id": str(cfg.get("active_persona_id") or ""),
            "author_note": str(cfg.get("session_author_note") or ""),
            "author_note_depth": int(cfg.get("session_author_note_depth") or 2),
            "cards": cards,
        }

    @router.post("/api/persona/cards/save")
    def api_persona_save_card(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        saved = avs_persona_core.save_persona_card(base_dir, p)
        cfg = get_cfg()
        if bool(p.get("activate")) or cfg.get("active_persona_id") == saved["id"]:
            cfg = _sync_active_persona_to_cfg(ctx, saved)
        return {"ok": True, "card": saved, "config": dict(cfg)}

    @router.post("/api/persona/cards/activate")
    def api_persona_activate_card(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        pid = str(p.get("id") or p.get("persona_id") or "").strip()
        card = avs_persona_core.get_persona_card(base_dir, pid)
        if card is None:
            return {"ok": False, "error": f"Persona '{pid}' not found."}
        cfg = _sync_active_persona_to_cfg(ctx, card)
        return {"ok": True, "card": card, "config": dict(cfg)}

    @router.delete("/api/persona/cards/{persona_id}")
    def api_persona_delete_card(persona_id: str) -> Dict[str, Any]:
        res = avs_persona_core.delete_persona_card(base_dir, persona_id)
        cfg = get_cfg()
        if res.get("ok") and cfg.get("active_persona_id") == res.get("deleted"):
            cfg["active_persona_id"] = ""
            save_ws_cfg(cfg)
        return res

    @router.post("/api/persona/cards/import_st")
    def api_persona_import_sillytavern(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        b64 = str(p.get("data_base64") or "").strip()
        if "," in b64:
            b64 = b64.split(",", 1)[1]
        if not b64:
            return {"ok": False, "error": "Missing SillyTavern card file data."}
        try:
            raw_bytes = base64.b64decode(b64)
        except Exception as exc:
            return {"ok": False, "error": f"Invalid base64 payload: {exc}"}
        card, is_png, err = avs_persona_core.parse_sillytavern_card(raw_bytes, filename=str(p.get("filename") or ""))
        if err or card is None:
            return {"ok": False, "error": err or "Could not parse SillyTavern card."}
        if is_png:
            card["avatar_url"] = _save_imported_avatar_png(base_dir, card["id"], raw_bytes)
        saved = avs_persona_core.save_persona_card(base_dir, card)
        cfg = _sync_active_persona_to_cfg(ctx, saved) if bool(p.get("activate", True)) else get_cfg()
        return {"ok": True, "card": saved, "imported_lore_count": len(saved["lorebook_entries"]), "config": dict(cfg)}

    @router.get("/api/persona/cards/{persona_id}/export_st")
    def api_persona_export_sillytavern(persona_id: str, fmt: str = "png") -> Any:
        card = avs_persona_core.get_persona_card(base_dir, persona_id)
        if card is None:
            return {"ok": False, "error": f"Persona '{persona_id}' not found."}
        return _binary_or_json_export(card, base_dir, str(fmt or "png").strip().lower())

    @router.post("/api/persona/lorebook/evaluate")
    def api_persona_eval_lorebook(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        cfg = get_cfg()
        pid = str(p.get("persona_id") or cfg.get("active_persona_id") or "").strip()
        card = avs_persona_core.get_persona_card(base_dir, pid) if pid else None
        entries = p.get("entries") if isinstance(p.get("entries"), list) else (card.get("lorebook_entries", []) if card else [])
        texts = p.get("messages") if isinstance(p.get("messages"), list) else [str(p.get("text") or "")]
        return avs_persona_core.evaluate_lorebook(
            entries, texts,
            n_ctx=int(p.get("n_ctx") or cfg.get("local_ctx_size") or 4096),
            budget_pct=int(p.get("budget_pct") or (card.get("lore_budget_pct") if card else 20) or 20),
            char_name=str((card.get("name") if card else None) or cfg.get("ai_name") or "Fieldkit"),
            user_name=str(cfg.get("user_name") or "Creator"),
        )

    @router.post("/api/persona/author_note")
    def api_persona_author_note(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        cfg = get_cfg()
        note = str(p.get("author_note") or "").strip()[:2000]
        depth = max(1, min(6, int(p.get("depth") or cfg.get("session_author_note_depth") or 2)))
        cfg["session_author_note"] = note
        cfg["session_author_note_depth"] = depth
        save_ws_cfg(cfg)
        pid = str(p.get("persona_id") or cfg.get("active_persona_id") or "").strip()
        if pid and bool(p.get("save_to_persona", False)):
            card = avs_persona_core.get_persona_card(base_dir, pid)
            if card is not None:
                card["author_note"] = note
                card["author_note_depth"] = depth
                avs_persona_core.save_persona_card(base_dir, card)
        return {"ok": True, "author_note": note, "depth": depth}

    @router.get("/api/ui/lut_sprite")
    def api_ui_lut_sprite() -> Any:
        return _load_lut_sprite_response(code_dir)

    @router.post("/api/manual/wiki/save")
    def api_save_custom_wiki(payload: dict) -> Dict[str, Any]:
        return avs_manual.save_custom_wiki_entry(base_dir, payload or {})

    return router
