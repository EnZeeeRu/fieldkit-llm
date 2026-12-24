"""
fieldkit/routers/media_kiln_routes.py — Modular FastAPI Router #14 for Full Embedded KilnStudio (`/kiln`)
& Unified PersonaCore / Modpack / MediaKiln Catalog Bundler (`/api/bundle/*`).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from fieldkit import project_meta as avs_meta
from fieldkit import unified_bundle as avs_unified_bundle
from fieldkit.routers import make_router

try:
    from fieldkit.kiln import kiln_dispatch as avs_kd
except Exception:  # pragma: no cover — optional MediaKiln cartridge stripped
    avs_kd = None  # type: ignore[assignment]

try:
    from fastapi import File, Form, Request, Response, UploadFile
    from fastapi.responses import HTMLResponse, JSONResponse
except Exception:  # pragma: no cover — stdlib headless stub fallback
    File = Form = lambda default=None, **_k: default  # type: ignore[assignment]
    Request = UploadFile = Any  # type: ignore[assignment,misc]
    Response = HTMLResponse = JSONResponse = None  # type: ignore[assignment]


def _resp_bytes(data: bytes, media_type: str, filename: str = "") -> Any:
    hdrs = {"Cache-Control": "no-store, no-cache, must-revalidate"}
    if filename:
        hdrs["Content-Disposition"] = f'attachment; filename="{filename}"'
    if Response is not None:
        return Response(content=data, media_type=media_type, headers=hdrs)
    return {"ok": True, "filename": filename, "bytes": data}


_KILN_HTML_CACHE: Dict[str, Any] = {"key": None, "html": ""}


def _read_kiln_html_cached() -> str:
    fp = avs_kd.UI_KILN_FILE
    if not fp.is_file():
        return "<h1>KilnStudio UI missing</h1>"
    st = fp.stat()
    key = (str(fp), int(st.st_mtime_ns), int(st.st_size))
    if _KILN_HTML_CACHE.get("key") != key:
        _KILN_HTML_CACHE["html"] = fp.read_text(encoding="utf-8")
        _KILN_HTML_CACHE["key"] = key
    return str(_KILN_HTML_CACHE["html"])


def _mount_kiln_get_routes(router: Any, ctx: Dict[str, Any]) -> None:
    @router.get("/kiln")
    def api_kiln_studio_page() -> Any:
        html_s = _read_kiln_html_cached()
        hdrs = {"Cache-Control": "no-store, no-cache, must-revalidate"}
        return HTMLResponse(content=html_s, status_code=200, headers=hdrs) if HTMLResponse is not None else html_s

    @router.get("/api/kiln/status")
    def api_kiln_status() -> Dict[str, Any]:
        st = avs_kd.get_kiln_status_payload()
        cfg = ctx["get_cfg"]()
        st["settings"]["kiln_hires_fix"] = bool(cfg.get("kiln_hires_fix", False))
        st["settings"]["kiln_url"] = str(cfg.get("kiln_url") or "http://127.0.0.1:7865")
        return st

    @router.get("/api/kiln/gallery")
    def api_kiln_gallery() -> Dict[str, Any]:
        return {"ok": True, "items": avs_kd.list_kiln_gallery()}

    @router.get("/api/kiln/catalog")
    def api_kiln_catalog_list() -> Dict[str, Any]:
        st = avs_kd.get_kiln_status_payload()
        return {"ok": True, "schema": "kilnstudio_catalog_v1", "count": st["catalog_count"], "catalog": st["catalog"]}

    @router.get("/api/kiln/catalog/export")
    def api_kiln_catalog_export() -> Any:
        orch = avs_kd.get_embedded_kiln()["orch"]
        raw = (json.dumps(orch.registry.export_catalog(), indent=2) + "\n").encode("utf-8")
        return _resp_bytes(raw, "application/json", "kilnstudio_catalog.json")

    @router.get("/api/kiln/export/prompt")
    def api_kiln_export_prompt(file: str = "") -> Any:
        txt, fname = avs_kd.export_kiln_prompt_txt(file)
        return _resp_bytes(txt.encode("utf-8"), "text/plain; charset=utf-8", fname)

    @router.get("/api/kiln/export/zip")
    def api_kiln_export_zip(files: str = "") -> Any:
        return _resp_bytes(avs_kd.export_kiln_zip_bytes(files), "application/zip", "kilnstudio_export.zip")

    @router.get("/api/kiln/outputs/{filename}")
    def api_kiln_output_img(filename: str) -> Any:
        raw, ctype = avs_kd.read_kiln_output_file(filename)
        if raw is None:
            return JSONResponse(status_code=404, content={"ok": False, "message": "File not found."}) if JSONResponse is not None else {"ok": False}
        return _resp_bytes(raw, ctype)


def _mount_kiln_post_routes(router: Any) -> None:
    @router.post("/api/kiln/hf/scan")
    def api_k_hf_scan(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("hf/scan", payload or {})

    @router.post("/api/kiln/hf/pull")
    def api_k_hf_pull(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("hf/pull", payload or {})

    @router.post("/api/kiln/hf/pull-tags")
    def api_k_hf_pull_tags(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("hf/pull-tags", payload or {})

    @router.post("/api/kiln/catalog/save")
    def api_k_cat_save(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("catalog/save", payload or {})

    @router.post("/api/kiln/catalog/remove")
    def api_k_cat_rm(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("catalog/remove", payload or {})

    @router.post("/api/kiln/catalog/import")
    def api_k_cat_imp(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_hf_catalog("catalog/import", payload or {})

    @router.post("/api/kiln/models/local")
    def api_k_mod_local(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/local", payload or {})

    @router.post("/api/kiln/models/select")
    def api_k_mod_sel(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/select", payload or {})

    @router.post("/api/kiln/models/preset")
    def api_k_mod_pre(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/preset", payload or {})

    @router.post("/api/kiln/models/spoiler")
    def api_k_mod_sp(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/spoiler", payload or {})

    @router.post("/api/kiln/models/uninstall")
    def api_k_mod_un(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/uninstall", payload or {})

    @router.post("/api/kiln/models/quantize")
    def api_k_mod_q(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("models/quantize", payload or {})

    @router.post("/api/kiln/forger/forge")
    def api_k_forge(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("forger/forge", payload or {})

    @router.post("/api/kiln/forger/pull-llm")
    def api_k_pull_llm(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_models_forger("forger/pull-llm", payload or {})


def _mount_kiln_sys_routes(router: Any, ctx: Dict[str, Any]) -> None:
    @router.post("/api/kiln/install-sd")
    def api_k_inst_sd() -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("install-sd", {})

    @router.post("/api/kiln/install_sd")
    def api_k_inst_sd_alias() -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("install-sd", {})

    @router.post("/api/kiln/install-llama")
    def api_k_inst_llama() -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("install-llama", {})

    @router.post("/api/kiln/transfer/cancel")
    def api_k_dl_cancel() -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("transfer/cancel", {})

    @router.post("/api/kiln/generate")
    def api_k_gen(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("generate", payload or {})

    @router.post("/api/kiln/cancel")
    def api_k_cancel() -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("cancel", {})

    @router.post("/api/kiln/gallery/delete")
    def api_k_del(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("gallery/delete", payload or {})

    @router.post("/api/kiln/settings/save")
    def api_k_save_set(payload: dict) -> Dict[str, Any]:
        return avs_kd.dispatch_render_sys("settings/save", payload or {})

    @router.post("/api/kiln/settings")
    def api_k_save_set_alias(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        res = avs_kd.dispatch_render_sys("settings/save", p)
        if ctx is not None:
            cfg = ctx["get_cfg"]()
            for ck in ("kiln_vae_on_cpu", "kiln_hires_fix", "kiln_url"):
                if ck in p:
                    cfg[ck] = p[ck]
            ctx["save_cfg"](cfg)
        return res


def _parse_content_length(request: Any) -> Optional[int]:
    try:
        hdrs = getattr(request, "headers", None)
        raw_cl = hdrs.get("content-length") if hdrs is not None else None
        return int(raw_cl) if raw_cl is not None and str(raw_cl).strip().isdigit() else None
    except Exception:
        return None


def _json_status(payload: Dict[str, Any], default_status: int = 200) -> Any:
    code = int(payload.get("status_code") or default_status)
    if JSONResponse is not None and code != 200:
        return JSONResponse(status_code=code, content=payload)
    return payload


def _after_bundle_install(res: Dict[str, Any], cfg: Dict[str, Any], ctx: Dict[str, Any]) -> None:
    if res.get("persona_applied"):
        ctx["save_cfg"](cfg)
        try:
            ref_fn = ctx.get("refresh_persona_runtime")
            if callable(ref_fn):
                ref_fn()
            ctx["sync_priority_files"](force=True)
        except TypeError:
            try:
                ctx["sync_priority_files"]()
            except Exception:
                pass
        except Exception:
            pass
    try:
        ctx["reload_custom_tools"]()
        ctx["get_theme_manager"]().reload()
        ctx["get_mode_manager"]().reload()
    except Exception:
        pass


def _log_blocked_bundle(res: Dict[str, Any], ctx: Dict[str, Any]) -> None:
    rec = ctx.get("record_unified_error")
    if callable(rec):
        try:
            rec(
                "unified_bundle",
                str(res.get("error") or "Blocked CRITICAL bundle install"),
                code="ERR-SHIELD",
                title="Blocked CRITICAL Bundle Install",
                detail=", ".join(res.get("critical_files") or []),
            )
        except Exception:
            pass


def _parse_skip_files(raw: Any) -> list:
    try:
        parsed = json.loads(str(raw or "[]"))
        return [str(x) for x in parsed] if isinstance(parsed, list) else []
    except Exception:
        return []


def _mount_bundle_routes(router: Any, ctx: Dict[str, Any]) -> None:
    base_dir: Path = ctx["base_dir"]
    get_cfg = ctx["get_cfg"]

    @router.get("/api/bundle/character_card")
    def api_bundle_character_card() -> Dict[str, Any]:
        return avs_unified_bundle.build_sillytavern_card_v2(base_dir, get_cfg())

    @router.post("/api/bundle/export")
    def api_bundle_export(payload: dict) -> Any:
        p = payload or {}
        cfg = get_cfg()
        res = avs_unified_bundle.export_unified_bundle_bytes(
            base_dir, cfg, name=str(p.get("name") or f"{cfg.get('ai_name', 'Aether')}_Unified_Pack"),
            author=str(p.get("author") or cfg.get("user_name") or "Local Creator"),
            description=str(p.get("description") or ""), mod_spec=p,
            include_persona=bool(p.get("include_persona", True)), include_user_card=bool(p.get("include_user_card", False)),
            include_catalog=bool(p.get("include_catalog", True)), include_tag_lists=bool(p.get("include_tag_lists", True)),
        )
        if not res.get("ok"):
            return JSONResponse(status_code=400, content=res) if JSONResponse is not None else res
        return _resp_bytes(res["bytes"], "application/zip", res["filename"])

    @router.post("/api/bundle/inspect")
    async def api_bundle_inspect(request: Request, file: UploadFile = File(...)) -> Any:
        tmp_p, err = await avs_unified_bundle.stream_upload_to_tempfile(file, content_length=_parse_content_length(request))
        if err is not None:
            return _json_status(err, 413)
        try:
            res = avs_unified_bundle.inspect_unified_bundle_file(tmp_p, base_dir)
            return _json_status(res)
        finally:
            if tmp_p is not None:
                tmp_p.unlink(missing_ok=True)

    @router.post("/api/bundle/install")
    async def api_bundle_install(
        request: Request,
        file: UploadFile = File(...),
        apply_persona: str = Form(default="1"),
        apply_mods: str = Form(default="1"),
        apply_catalog: str = Form(default="1"),
        allow_critical: str = Form(default="0"),
        skip_files: str = Form(default="[]"),
    ) -> Any:
        tmp_p, err = await avs_unified_bundle.stream_upload_to_tempfile(file, content_length=_parse_content_length(request))
        if err is not None:
            return _json_status(err, 413)
        try:
            cfg = get_cfg()
            skip_list = _parse_skip_files(skip_files)
            res = avs_unified_bundle.install_unified_bundle_file(
                tmp_p, base_dir, cfg,
                apply_persona=str(apply_persona).lower() in ("1", "true", "yes", "on"),
                apply_mods=str(apply_mods).lower() in ("1", "true", "yes", "on"),
                apply_catalog=str(apply_catalog).lower() in ("1", "true", "yes", "on"),
                allow_critical=str(allow_critical).lower() in ("1", "true", "yes", "on"),
                skip_files=skip_list,
            )
            if res.get("ok"):
                _after_bundle_install(res, cfg, ctx)
            elif res.get("blocked_critical"):
                _log_blocked_bundle(res, ctx)
            return _json_status(res)
        finally:
            if tmp_p is not None:
                tmp_p.unlink(missing_ok=True)


def is_media_kiln_active(base_dir: Path) -> bool:
    """Returns True only when CARTRIDGES['media_kiln'] is enabled and fieldkit/kiln/ is present."""
    if not bool(getattr(avs_meta, "CARTRIDGES", {}).get("media_kiln", True)):
        return False
    return avs_kd is not None and (Path(base_dir).resolve() / "fieldkit" / "kiln" / "ui_kiln.html").is_file()


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["media_kiln_bundle"])
    if is_media_kiln_active(ctx["base_dir"]):
        _mount_kiln_get_routes(router, ctx)
        _mount_kiln_post_routes(router)
        _mount_kiln_sys_routes(router, ctx)
    _mount_bundle_routes(router, ctx)
    return router
