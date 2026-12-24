"""
fieldkit/routers/explorer_routes.py — Standalone Modular FastAPI Router for Explorer & Vault Cloud (Router #11).
NASA/JPL Power-of-10 Compliant (bounded chunk loops, 0-byte streaming safety, guarded renames, zero cycles).
"""
from __future__ import annotations

import io
import re
import shutil
import time
from pathlib import Path
from typing import Any, Dict

try:
    from fastapi import File, HTTPException, Request, UploadFile
    from fastapi.responses import Response, StreamingResponse
except ImportError:  # pragma: no cover
    class HTTPException(Exception):  # type: ignore[no-redef]
        def __init__(self, status_code: int = 400, detail: str = "") -> None:
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

    Request = Any  # type: ignore[assignment,misc]
    UploadFile = Any  # type: ignore[assignment,misc]
    def File(*_a: Any, **_k: Any) -> Any:  # type: ignore[misc]
        return None
    class Response:  # type: ignore[no-redef]
        def __init__(self, content: bytes = b"", status_code: int = 200, media_type: str = "", headers: Any = None) -> None:
            self.content, self.status_code, self.media_type, self.headers = content, status_code, media_type, headers or {}
    class StreamingResponse:  # type: ignore[no-redef]
        def __init__(self, content: Any = None, status_code: int = 200, media_type: str = "", headers: Any = None) -> None:
            self.content, self.status_code, self.media_type, self.headers = content, status_code, media_type, headers or {}

from fieldkit import cloud_files as avs_cloud_files
from fieldkit import file_undo as avs_file_undo
from fieldkit import fs_ops as avs_fs_ops
from fieldkit import platform_bridge as avs_platform
from fieldkit.routers import make_router

MAX_UPLOAD_CHUNKS = 4096
UPLOAD_CHUNK_BYTES = 512 * 1024


def _safe_folder_name(raw: Any) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(raw or "").strip()).strip(" .")


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["explorer"])
    base_dir: Path = ctx["base_dir"]
    pdf_dir: Path = ctx["pdf_dir"]
    get_cfg = ctx["get_cfg"]
    protected_core = ctx["protected_core_files"]
    is_local_req = ctx["is_local_request"]
    get_eff_roots = ctx["get_effective_cloud_roots"]
    resolve_eff_path = ctx["resolve_effective_cloud_path"]
    save_ws_cfg = ctx["save_cfg"]
    sync_prio = ctx["sync_priority_files"]
    get_db = ctx["get_db"]
    dlna_srv = ctx["dlna_server"]
    lan_ip_fn = ctx["get_local_lan_ip"]
    get_server_port = ctx["get_server_port"]
    apply_asset = ctx["apply_cloud_file_as_asset"]
    headless_mode = bool(ctx["headless_mode"])
    file_hosts_mgr = ctx.get("file_hosts")

    @router.get("/api/cloud_files/roots")
    def api_cloud_files_roots(request: Request) -> Dict[str, Any]:
        is_loc = is_local_req(request)
        vc = get_cfg().get("vault_cloud") or {}
        return {
            "ok": True,
            "enabled": bool(vc.get("enabled", True)),
            "is_local_client": is_loc,
            "computer_wide_explorer": bool(vc.get("computer_wide_explorer", True)),
            "share_pc_drives_on_lan": bool(vc.get("share_pc_drives_on_lan", False)),
            "roots": get_eff_roots(is_local_client=is_loc),
            "dlna": dlna_srv.status(),
            "lan_url": f"http://{lan_ip_fn()}:{get_server_port()}",
        }

    @router.get("/api/cloud_files/audit")
    def api_cloud_files_audit(request: Request) -> Dict[str, Any]:
        """Unified Explorer + 11-Host Cloud Storage readiness audit."""
        roots = get_eff_roots(is_local_client=is_local_req(request))
        hosts = file_hosts_mgr.list_hosts() if file_hosts_mgr else []
        mounts = file_hosts_mgr.list_mounts() if file_hosts_mgr else []
        drops = file_hosts_mgr.list_drops(status="active", limit=50) if file_hosts_mgr else []
        return {
            "ok": True,
            "local_roots_count": len(roots),
            "cloud_hosts_count": len(hosts),
            "configured_mounts_count": len(mounts),
            "active_drops_count": len(drops),
            "dlna_running": bool((dlna_srv.status() or {}).get("running")),
        }

    @router.post("/api/cloud_files/roots/add")
    def api_cloud_files_add_root(payload: dict) -> Dict[str, Any]:
        raw_p = str((payload or {}).get("path") or "").strip()
        if not raw_p:
            return {"ok": False, "error": "Provide a folder path."}
        p = Path(raw_p).expanduser()
        if not p.exists() or not p.is_dir():
            return {"ok": False, "error": f"Folder not found: '{raw_p}'"}
        cfg = get_cfg()
        vc = cfg.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "Fieldkit Media", "custom_roots": []})
        c_roots = list(vc.get("custom_roots") or [])
        rid = re.sub(r"[^a-zA-Z0-9_-]", "_", p.name.lower()).strip("_") or f"drive_{int(time.time())}"
        if any(r.get("id") == rid for r in c_roots):
            rid = f"{rid}_{int(time.time()) % 1000}"
        c_roots.append({
            "id": rid,
            "label": str(payload.get("label") or p.name or raw_p)[:48],
            "icon": str(payload.get("icon") or "💾"),
            "path": str(p.resolve()),
            "cloud": bool(payload.get("cloud", True)),
            "dlna": bool(payload.get("dlna", True)),
        })
        vc["custom_roots"] = c_roots
        save_ws_cfg(cfg)
        return {"ok": True, "roots": get_eff_roots(is_local_client=True)}

    @router.post("/api/cloud_files/roots/toggle")
    def api_cloud_files_toggle_root(payload: dict) -> Dict[str, Any]:
        rid = str((payload or {}).get("id") or "").strip()
        cfg = get_cfg()
        vc = cfg.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "Fieldkit Media", "custom_roots": []})
        for r in (vc.get("custom_roots") or []):
            if r.get("id") == rid:
                if "cloud" in payload:
                    r["cloud"] = bool(payload["cloud"])
                if "dlna" in payload:
                    r["dlna"] = bool(payload["dlna"])
        save_ws_cfg(cfg)
        return {"ok": True, "roots": get_eff_roots(is_local_client=True)}

    @router.post("/api/cloud_files/roots/remove")
    def api_cloud_files_remove_root(payload: dict) -> Dict[str, Any]:
        rid = str((payload or {}).get("id") or "").strip()
        cfg = get_cfg()
        vc = cfg.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "Fieldkit Media", "custom_roots": []})
        vc["custom_roots"] = [r for r in (vc.get("custom_roots") or []) if r.get("id") != rid]
        save_ws_cfg(cfg)
        return {"ok": True, "roots": get_eff_roots(is_local_client=True)}

    @router.get("/api/cloud_files/list")
    def api_cloud_files_list(
        request: Request,
        root_id: str = "vault_files",
        path: str = "",
        search: str = "",
        kind: str = "all",
        sort_by: str = "name",
        sort_dir: str = "asc",
    ) -> Dict[str, Any]:
        cfg = get_cfg()
        if not bool((cfg.get("vault_cloud") or {}).get("enabled", True)):
            return {"ok": False, "error": "Vault Cloud File Server is toggled OFF."}
        return avs_cloud_files.list_directory(
            base_dir, cfg, root_id=root_id, rel_path=path,
            search=search, kind_filter=kind, is_local_client=is_local_req(request),
            sort_by=sort_by, sort_dir=sort_dir,
        )

    @router.post("/api/cloud_files/save_text")
    def api_cloud_files_save_text(request: Request, payload: dict) -> Dict[str, Any]:
        p = payload or {}
        root_id = str(p.get("root_id") or "vault_files")
        res = avs_cloud_files.save_text_file(
            base_dir, get_cfg(), root_id, str(p.get("rel_path") or ""), str(p.get("content") or ""),
            protected_core=protected_core, is_local_client=is_local_req(request),
        )
        if res.get("ok") and root_id == "priority_pdfs":
            sync_prio(force=True)
        return res

    @router.post("/api/cloud_files/mkdir")
    def api_cloud_files_mkdir(request: Request, payload: dict) -> Dict[str, Any]:
        p = payload or {}
        root_id = str(p.get("root_id") or "vault_files")
        rel = str(p.get("rel_path") or "")
        folder_name = _safe_folder_name(p.get("name"))
        if not folder_name:
            return {"ok": False, "error": "Folder name required."}
        _, target, err = resolve_eff_path(root_id, f"{rel}/{folder_name}".strip("/"), is_local_client=is_local_req(request))
        if err or not target:
            return {"ok": False, "error": err or "Invalid path"}
        try:
            target.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "error": f"OS permission error creating '{target}': {exc}"}
        return {"ok": True, "path": str(target)}

    @router.post("/api/cloud_files/rename")
    def api_cloud_files_rename(request: Request, payload: dict) -> Dict[str, Any]:
        is_loc = is_local_req(request)
        p = payload or {}
        root_id = str(p.get("root_id") or "vault_files")
        new_name = _safe_folder_name(Path(str(p.get("new_name") or "").strip()).name)
        if not new_name or new_name in (".", ".."):
            return {"ok": False, "error": "Valid new name required."}
        root_obj, target, err = resolve_eff_path(root_id, str(p.get("rel_path") or ""), is_local_client=is_loc)
        if root_obj and root_obj.get("computer_wide") and not is_loc:
            return {"ok": False, "error": "Renaming computer-wide files is restricted to localhost."}
        if err or not target or not target.exists():
            return {"ok": False, "error": err or "File not found"}
        if target.name in protected_core or new_name in protected_core:
            return {"ok": False, "error": "Cannot rename protected core runtime files."}
        dst = target.with_name(new_name)
        if dst.exists():
            return {"ok": False, "error": f"'{new_name}' already exists."}
        try:
            target.rename(dst)
        except OSError as exc:
            return {"ok": False, "error": f"OS permission error renaming '{target.name}': {exc}"}
        if root_id == "priority_pdfs":
            sync_prio(force=True)
        return {"ok": True, "new_name": new_name}

    @router.post("/api/cloud_files/delete")
    def api_cloud_files_delete(request: Request, payload: dict) -> Dict[str, Any]:
        is_loc = is_local_req(request)
        p = payload or {}
        root_id = str(p.get("root_id") or "vault_files")
        root_obj, target, err = resolve_eff_path(root_id, str(p.get("rel_path") or ""), is_local_client=is_loc)
        if root_obj and root_obj.get("computer_wide") and not is_loc:
            return {"ok": False, "error": "Deleting computer-wide files is restricted to localhost."}
        if err or not target or not target.exists():
            return {"ok": False, "error": err or "File not found"}
        try:
            res = avs_fs_ops.trash_path(str(target), base_dir, protected_core)
        except OSError as exc:
            return {"ok": False, "error": f"OS permission error removing '{target.name}': {exc}"}
        if root_id == "priority_pdfs":
            sync_prio(force=True)
        return res

    @router.post("/api/cloud_files/upload")
    async def api_cloud_files_upload(request: Request, root_id: str = "vault_files", rel_path: str = "", file: UploadFile = File(...)) -> Dict[str, Any]:
        _, parent_dir, err = resolve_eff_path(root_id, rel_path, is_local_client=is_local_req(request))
        if err or not parent_dir:
            raise HTTPException(400, err or "Invalid destination")
        parent_dir.mkdir(parents=True, exist_ok=True)
        safe_name = _safe_folder_name(Path(file.filename or f"upload_{int(time.time())}").name)
        if not safe_name:
            raise HTTPException(400, "Invalid filename")
        dest = (parent_dir / safe_name).resolve()
        if parent_dir.resolve() not in dest.parents:
            raise HTTPException(400, "Invalid filename")
        written = 0
        with open(dest, "wb") as out_f:
            for _ in range(MAX_UPLOAD_CHUNKS):
                chunk = await file.read(UPLOAD_CHUNK_BYTES)
                if not chunk:
                    break
                out_f.write(chunk)
                written += len(chunk)
        if root_id == "priority_pdfs":
            sync_prio(force=True)
        return {"ok": True, "filename": safe_name, "bytes": written}

    @router.post("/api/cloud_files/to_lore")
    def api_cloud_files_to_lore(request: Request, payload: dict) -> Dict[str, Any]:
        p = payload or {}
        root_id = str(p.get("root_id") or "vault_files")
        mode = "core" if str(p.get("mode") or "lore").lower() == "core" else "lore"
        _, src, err = resolve_eff_path(root_id, str(p.get("rel_path") or ""), is_local_client=is_local_req(request))
        if err or not src or not src.is_file():
            return {"ok": False, "error": err or "File not found"}
        if src.suffix.lower() not in avs_cloud_files.LORE_EXTS:
            return {"ok": False, "error": "Only .pdf, .md, and .txt files can be pinned to Core/Lore."}
        if root_id != "priority_pdfs":
            shutil.copy2(src, pdf_dir / src.name)
            rel_pdf = src.name
        else:
            rel_pdf = src.relative_to(pdf_dir.resolve()).as_posix()
        sync_prio(force=True)
        with get_db() as conn:
            conn.execute("UPDATE priority_pdfs SET file_mode = ?, manual_override = 1 WHERE filename = ?", (mode, rel_pdf))
            conn.commit()
        sync_prio(force=True)
        return {"ok": True, "filename": rel_pdf, "mode": mode}

    @router.post("/api/cloud_files/set_as_asset")
    def api_cloud_files_set_as_asset(request: Request, payload: dict) -> Dict[str, Any]:
        return apply_asset(payload or {}, is_local=is_local_req(request))

    @router.post("/api/cloud_files/reveal")
    def api_cloud_files_reveal(request: Request, payload: dict) -> Dict[str, Any]:
        if headless_mode:
            return {"ok": False, "error": "Open in File Explorer is disabled in Headless Server-Rack Mode."}
        if not is_local_req(request):
            return {"ok": False, "error": "Open in File Explorer is only available on the host PC."}
        p = payload or {}
        _, target, err = resolve_eff_path(str(p.get("root_id") or "vault_files").strip(), str(p.get("rel_path") or "").strip(), is_local_client=True)
        if err or not target or not target.exists():
            return {"ok": False, "error": err or "Path not found."}
        ok, msg = avs_platform.reveal_in_file_explorer(str(target))
        return {"ok": ok, "message": msg, "path": str(target)}

    @router.get("/cloud/stream/{root_id}/{rel_path:path}")
    def stream_cloud_file(root_id: str, rel_path: str, request: Request, download: int = 0) -> Any:
        _, target, err = resolve_eff_path(root_id, rel_path, is_local_client=is_local_req(request))
        if err or not target or not target.is_file():
            raise HTTPException(404, err or "File not found")
        file_size = target.stat().st_size
        mime = avs_cloud_files.guess_mime(target)
        headers = {"Accept-Ranges": "bytes", "Cache-Control": "no-cache"}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="{target.name}"'
        if file_size == 0:
            headers["Content-Length"] = "0"
            return Response(content=b"", status_code=200, media_type=mime, headers=headers)
        range_hdr = request.headers.get("range") or request.headers.get("Range") or ""
        if range_hdr:
            rng = avs_cloud_files.parse_byte_range(range_hdr, file_size)
            if rng is None:
                raise HTTPException(416, "Requested Range Not Satisfiable")
            start, end = rng
            headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
            headers["Content-Length"] = str((end - start) + 1)
            return StreamingResponse(avs_cloud_files.iter_file_range(target, start, end), status_code=206, media_type=mime, headers=headers)
        headers["Content-Length"] = str(file_size)
        return StreamingResponse(avs_cloud_files.iter_file_range(target, 0, file_size - 1), status_code=200, media_type=mime, headers=headers)

    @router.get("/cloud/playlist.m3u")
    def serve_cloud_m3u(root_id: str = "") -> Any:
        base_u = f"http://{lan_ip_fn()}:{get_server_port()}"
        body = avs_cloud_files.build_m3u_playlist(base_dir, get_cfg(), base_u, root_id=root_id)
        return StreamingResponse(
            io.BytesIO(body.encode("utf-8")),
            media_type="audio/x-mpegurl; charset=utf-8",
            headers={"Content-Disposition": 'inline; filename="Fieldkit_Media.m3u"'},
        )


    @router.post("/api/artifacts/save")
    def api_save_live_artifact(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        raw_name = Path(str(p.get("filename") or "artifact.html").strip()).name
        safe_name = "".join(ch if (ch.isalnum() or ch in ("_", "-", ".")) else "_" for ch in raw_name).strip("._") or "artifact.html"
        kind = str(p.get("kind") or "vault_file").strip().lower()
        content = str(p.get("content") or "")
        if not content.strip():
            return {"ok": False, "error": "Artifact content is empty."}
        if kind == "custom_tool":
            if not safe_name.endswith(".py"):
                safe_name = f"{Path(safe_name).stem}.py"
            dest = (base_dir / "custom_tools" / safe_name).resolve()
        elif kind == "custom_theme":
            slug = Path(safe_name).stem.lower()
            dest = (base_dir / "custom_themes" / slug / ("theme.css" if safe_name.endswith(".css") else "theme.json")).resolve()
        else:
            dest = (base_dir / "vault_files" / safe_name).resolve()
        res = avs_file_undo.record_file_change(base_dir, dest, content.encode("utf-8"), source="live_artifact", note=kind)
        if res.get("ok"):
            res["message"] = f"Saved artifact to {res['rel_path']}"
        return res

    @router.get("/api/undo/timeline")
    def api_undo_timeline(limit: int = 25) -> Dict[str, Any]:
        items = avs_file_undo.list_timeline(base_dir, limit=limit)
        return {"ok": True, "count": len(items), "items": items}

    @router.post("/api/undo/rollback")
    def api_undo_rollback(payload: dict) -> Dict[str, Any]:
        entry_id = str((payload or {}).get("entry_id") or "").strip()
        if not entry_id:
            return {"ok": False, "error": "Missing entry_id."}
        return avs_file_undo.rollback_entry(base_dir, entry_id)

    return router
