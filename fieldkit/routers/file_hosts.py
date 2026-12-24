"""Modular FastAPI routes for Multi-Host File Hosting & 2-Way Remote Mounts (/api/file_hosts/*)."""
from __future__ import annotations

import mimetypes
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from fastapi import Body
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw):  # type: ignore[misc]
        return default

from fieldkit import error_hub as avs_error_hub
from fieldkit import file_hosts as avs_file_hosts, policy as avs_policy, security as avs_security
from fieldkit.routers import make_router

try:
    from fastapi.responses import Response
except ImportError:  # pragma: no cover
    Response = Any  # type: ignore[misc,assignment]


def _resolve_allowed_local_file(ctx: Dict[str, Any], raw_path: str, root_id: str = "") -> tuple[Optional[Path], str]:
    p_str = str(raw_path or "").strip()
    if not p_str:
        return None, "Missing local file path."
    blocked, b_rsn = avs_policy.is_secret_path(p_str, outbound=True)
    if blocked:
        return None, b_rsn
    roots_raw = ctx["get_cloud_roots"]() if callable(ctx.get("get_cloud_roots")) else [{"id": "base", "path": str(ctx["base_dir"])}]
    roots = [Path(str(r.get("path"))) for r in roots_raw if r.get("path")]
    rid_clean = str(root_id or "").strip().lower()
    cand = Path(p_str)
    if not cand.is_absolute():
        matched_root = None
        if rid_clean:
            for r in roots_raw:
                if str(r.get("id") or "").strip().lower() == rid_clean and r.get("path"):
                    matched_root = Path(str(r["path"]))
                    break
        if matched_root is not None:
            cand = matched_root / p_str.lstrip("/\\")
        else:
            # Also handle legacy "vault_files/foo.txt" relative to BASE_DIR without doubling
            base_cand = Path(ctx["base_dir"]) / p_str.lstrip("/\\")
            if base_cand.exists():
                cand = base_cand
            else:
                cand = (roots[0] / p_str.lstrip("/\\")) if roots else base_cand
    ok_j, j_rsn = avs_policy.is_path_within_roots(str(cand), roots)
    if not ok_j:
        return None, j_rsn
    resolved = cand.resolve()
    blocked2, b_rsn2 = avs_policy.is_secret_path(str(resolved), outbound=True)
    if blocked2:
        return None, b_rsn2
    return resolved, ""


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["file_hosts"])

    @router.get("/api/file_hosts/hosts")
    def api_list_file_hosts(file_size_bytes: int = 0):
        fh = ctx["file_hosts"]
        sz = int(file_size_bytes) if int(file_size_bytes or 0) > 0 else None
        return {"ok": True, "hosts": fh.list_hosts(file_size_bytes=sz)}

    @router.post("/api/file_hosts/{host_id}/credentials")
    def api_save_file_host_credentials(host_id: str, payload: Optional[dict] = Body(default=None)):
        try:
            return ctx["file_hosts"].save_host_credentials(host_id, payload or {})
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.delete("/api/file_hosts/{host_id}/credentials")
    def api_clear_file_host_credentials(host_id: str):
        try:
            return ctx["file_hosts"].clear_host_credentials(host_id)
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/file_hosts/{host_id}/probe")
    def api_probe_file_host(host_id: str):
        if bool(ctx["state"].get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active — disable Offline Mode to probe remote hosts."}
        try:
            return ctx["file_hosts"].probe_host(host_id)
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/file_hosts/share")
    def api_share_file_online(payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        if bool(ctx["state"].get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active — outbound sharing is disabled."}
        fp, err = _resolve_allowed_local_file(ctx, str(p.get("path") or ""), root_id=str(p.get("root_id") or ""))
        if fp is None:
            return {"ok": False, "blocked": True, "error": err}
        if not fp.is_file():
            return {"ok": False, "error": f"File not found: {fp.name}"}

        host_id = str(p.get("host") or p.get("host_id") or "auto")
        expire = str(p.get("expire") or "24h")
        password = str(p.get("password") or "")
        guest = bool(p.get("guest", False))
        remote_folder = str(p.get("remote_folder") or "")

        # Large files (>25 MB) or explicit async_job dispatch cleanly to crash-resilient job_queue
        if bool(p.get("async_job", False)) or fp.stat().st_size > 25 * 1024 * 1024:
            jq = ctx["job_queue"]
            enq = jq.enqueue_job(
                "file_host_upload",
                {
                    "local_path": str(fp),
                    "host_id": host_id,
                    "expire": expire,
                    "password": password,
                    "guest": guest,
                    "remote_folder": remote_folder,
                },
            )
            if enq.get("ok"):
                jq.start_job_background(enq["job_id"])
                return {"ok": True, "queued": True, "job_id": enq["job_id"], "file_name": fp.name}
            return enq

        try:
            return ctx["file_hosts"].upload_file(
                fp,
                host_id=host_id,
                expire=expire,
                password=password,
                guest=guest,
                remote_folder=remote_folder,
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.get("/api/file_hosts/drops")
    def api_list_file_host_drops(status: str = "active", limit: int = 100):
        return {"ok": True, "drops": ctx["file_hosts"].list_drops(status=status, limit=limit)}

    @router.delete("/api/file_hosts/drops/{drop_id}")
    def api_delete_file_host_drop(drop_id: str, remote: bool = True):
        try:
            return ctx["file_hosts"].delete_drop(drop_id, remote=bool(remote))
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.get("/api/file_hosts/mounts")
    def api_list_remote_mounts():
        return {"ok": True, "mounts": ctx["file_hosts"].list_mounts()}

    @router.post("/api/file_hosts/mounts/{host_id}/browse")
    def api_browse_remote_mount(host_id: str, payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        if bool(ctx["state"].get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active."}
        try:
            return ctx["file_hosts"].browse_mount(
                host_id,
                folder_id=str(p.get("folder_id") or ""),
                query=str(p.get("query") or ""),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/file_hosts/pull")
    def api_pull_remote_file(payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        if bool(ctx["state"].get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active."}
        url = str(p.get("url") or "").strip()
        host_id = str(p.get("host") or p.get("host_id") or "").strip()
        dest_root = str(p.get("dest_root") or "vault_files").strip()
        filename = str(p.get("filename") or p.get("item_id") or "downloaded_file.bin")
        dest_path, j_err = avs_file_hosts.resolve_safe_pull_dest(Path(ctx["base_dir"]), dest_root, filename)
        if j_err or dest_path is None:
            return {"ok": False, "blocked": True, "error": j_err or "Invalid pull destination."}
        allow_lan = bool(p.get("allow_private_lan", False))

        if bool(p.get("async_job", False)):
            jq = ctx["job_queue"]
            enq = jq.enqueue_job(
                "file_host_download",
                {"url": url, "dest_path": str(dest_path), "host_id": host_id, "allow_private_lan": allow_lan},
            )
            if enq.get("ok"):
                jq.start_job_background(enq["job_id"])
                return {"ok": True, "queued": True, "job_id": enq["job_id"], "dest_path": str(dest_path)}
            return enq

        try:
            return ctx["file_hosts"].download_to_local(url, dest_path, host_id=host_id, allow_private_lan=allow_lan)
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.get("/api/file_hosts/preview")
    def api_preview_remote_file(url: str = "", host_id: str = ""):
        """SSRF-guarded loopback streaming proxy (caps at 4 MB) so remote credentials never reach browser DOM."""
        if bool(ctx["state"].get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active."}
        target = str(url or "").strip()
        allow_lan = False
        if host_id:
            creds = ctx["file_hosts"].get_host_credentials(host_id, masked=False)
            allow_lan = bool(creds.get("allow_private_lan", False))
        ok_u, u_err = avs_security.is_safe_public_url(target, allow_private_lan=allow_lan)
        if not ok_u:
            return {"ok": False, "error": u_err}
        try:
            req = urllib.request.Request(target, headers={"User-Agent": "AetherVaultStudio/10.0.0-Ether"}, method="GET")
            with urllib.request.urlopen(req, timeout=15.0) as resp:
                chunk = resp.read(4 * 1024 * 1024)
                ctype = resp.headers.get("Content-Type") or mimetypes.guess_type(target)[0] or "application/octet-stream"
            if callable(Response) and Response is not Any:
                return Response(content=chunk, media_type=ctype)
            return {"ok": True, "content_type": ctype, "bytes": len(chunk)}
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    return router
