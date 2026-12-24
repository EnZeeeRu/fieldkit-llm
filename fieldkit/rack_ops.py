"""
fieldkit/rack_ops.py — Headless Server-Rack Hardening, DLNA Drop Folder & Subtitle XML Enhancer (v8.0.0 Aries).
Zero idle overhead on desktop PCs; activates cleanly via `AVS_HEADLESS=1`, `--headless`, or env config.
"""
from __future__ import annotations

import hmac
import html
import os
import re
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DLNA_DROP_ROOT_ID = "dlna_media"
SUBTITLE_EXTS = (".srt", ".vtt")
ARIES_EXTRA_PRIVILEGED_PREFIXES = (
    "/api/custom_tools/",
    "/api/themes/",
    "/api/modes/",
    "/api/persona/",
    "/api/byok/",
    "/api/modpack/",
    "/api/bundle/",
    "/api/kiln/",
    "/api/artifacts/",
    "/api/undo/",
    "/api/inference/",
    "/api/lan_server/",
    "/api/shield/",
    "/api/strongbox/",
    "/api/webdav/",
    "/api/vibe/",
    "/api/mcp/",
    "/api/workspaces/",
    "/api/presets/",
    "/api/chat/",
    "/api/jobs/",
    "/api/errors/",
    "/api/system/launch_manager",
    "/api/web_search/open_external",
    "/api/web_search/upgrade_ddgs",
    "/open_folder",
    "/api/cloud_files/",
    "/api/cloud_sync/",
    "/api/lang/install_pack",
    "/api/lang/dictionary/",
    "/api/bluesky/",
    "/pc_roots/",
    "/delete_priority_file",
    "/upload_priority_file",
    "/upload_asset",
)

_DRAIN_LOCK = threading.Lock()
_DRAINING = False
_DRAIN_STARTED_AT = 0.0


def begin_drain(reason: str = "SIGTERM") -> None:
    global _DRAINING, _DRAIN_STARTED_AT
    with _DRAIN_LOCK:
        if not _DRAINING:
            _DRAINING = True
            _DRAIN_STARTED_AT = time.time()
            print(f"[RACK OPS] Graceful shutdown drain initiated ({reason})", flush=True)


def reset_drain() -> None:
    global _DRAINING, _DRAIN_STARTED_AT
    with _DRAIN_LOCK:
        _DRAINING = False
        _DRAIN_STARTED_AT = 0.0


def is_draining() -> bool:
    return bool(_DRAINING)


def is_aries_privileged_mutation(path: str, method: str) -> bool:
    if (method or "GET").upper() in ("GET", "HEAD", "OPTIONS"):
        return False
    p = (path or "").strip().lower()
    return any(p.startswith(pref) for pref in ARIES_EXTRA_PRIVILEGED_PREFIXES)


def is_headless(argv: Optional[List[str]] = None) -> bool:
    args = argv if argv is not None else sys.argv[1:]
    if any(str(a).strip().lower() == "--headless" for a in args):
        return True
    raw = os.environ.get("AVS_HEADLESS")
    if raw is not None and raw.strip() != "":
        low = raw.strip().lower()
        if low in ("1", "true", "yes", "on"):
            return True
        if low in ("0", "false", "no", "off"):
            return False
    if sys.platform.startswith("linux"):
        if not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
            return True
    return False


def load_remote_api_key() -> str:
    key_file = (os.environ.get("FIELDKIT_API_KEY_FILE") or "").strip()
    if key_file:
        try:
            p = Path(key_file).expanduser()
            if p.exists() and p.is_file():
                val = p.read_text(encoding="utf-8", errors="ignore").strip().splitlines()[0].strip()
                if val:
                    return val
        except Exception:
            pass
    return (os.environ.get("FIELDKIT_API_KEY") or "").strip()


def get_env_overrides() -> Dict[str, Any]:
    host = (os.environ.get("AVS_HOST") or "0.0.0.0").strip() or "0.0.0.0"
    try:
        port = max(1, min(65535, int(os.environ.get("AVS_PORT") or "8000")))
    except Exception:
        port = 8000
    data_dir = (os.environ.get("AVS_DATA_DIR") or "").strip()
    trusted_raw = (os.environ.get("FIELDKIT_TRUSTED_PROXIES") or "").strip()
    trusted_proxies = {x.strip() for x in trusted_raw.split(",") if x.strip()}
    try:
        max_local = max(1, min(8, int(os.environ.get("AVS_MAX_CONCURRENT_LOCAL") or "1")))
    except Exception:
        max_local = 1
    try:
        queue_wait = max(0.5, min(30.0, float(os.environ.get("AVS_QUEUE_WAIT_SEC") or "2.5")))
    except Exception:
        queue_wait = 2.5
    return {
        "host": host,
        "port": port,
        "data_dir": data_dir,
        "headless": is_headless(),
        "trusted_proxies": trusted_proxies,
        "max_concurrent_local": max_local,
        "queue_wait_sec": queue_wait,
        "remote_auth_enabled": bool(load_remote_api_key()),
    }


def resolve_effective_client_ip(client_ip: str, headers: Dict[str, str], trusted_proxies: Optional[set] = None) -> str:
    ip = str(client_ip or "127.0.0.1").strip()
    proxies = trusted_proxies if trusted_proxies is not None else get_env_overrides()["trusted_proxies"]
    if not proxies:
        return ip
    if ip in proxies or "*" in proxies:
        xff = headers.get("x-forwarded-for") or headers.get("X-Forwarded-For") or ""
        if xff:
            first = xff.split(",")[0].strip()
            if first:
                return first
    return ip


def check_remote_bearer_auth(path: str, headers: Dict[str, str], expected_key: Optional[str] = None) -> Tuple[bool, int, str]:
    key = expected_key if expected_key is not None else load_remote_api_key()
    if not key:
        return True, 200, ""
    p = (path or "").strip().lower()
    if p in ("/health/live", "/health/ready", "/favicon.ico") or p.startswith("/dlna/"):
        return True, 200, ""
    auth_h = (headers.get("authorization") or headers.get("Authorization") or "").strip()
    api_h = (headers.get("x-avs-api-key") or headers.get("X-AVS-API-Key") or "").strip()
    candidate = ""
    if auth_h.lower().startswith("bearer "):
        candidate = auth_h[7:].strip()
    elif auth_h.lower().startswith("basic "):
        import base64
        try:
            decoded = base64.b64decode(auth_h[6:].strip()).decode("utf-8", errors="ignore")
            _, _, pw = decoded.partition(":")
            candidate = pw.strip()
        except Exception:
            candidate = ""
    elif api_h:
        candidate = api_h
    if candidate and hmac.compare_digest(candidate, key):
        return True, 200, ""
    return False, 401, "Missing or invalid Rack API Key (send Authorization: Bearer <key>, Basic auth password, or X-AVS-API-Key)."


class LocalInferenceGuard:
    """Bounded concurrency guard returning False when saturated so endpoints respond 503 Retry-After."""

    def __init__(self, max_slots: int = 1):
        self.max_slots = max(1, int(max_slots))
        self._sem = threading.BoundedSemaphore(self.max_slots)
        self._lock = threading.Lock()
        self._in_flight = 0
        self._rejected_503 = 0

    def try_acquire(self, timeout: float = 2.0) -> bool:
        ok = self._sem.acquire(timeout=max(0.05, float(timeout)))
        with self._lock:
            if ok:
                self._in_flight += 1
            else:
                self._rejected_503 += 1
        return ok

    def release(self) -> None:
        with self._lock:
            self._in_flight = max(0, self._in_flight - 1)
        try:
            self._sem.release()
        except ValueError:
            pass

    def stats(self) -> Dict[str, int]:
        with self._lock:
            return {"max_slots": self.max_slots, "in_flight": self._in_flight, "rejected_503": self._rejected_503}


def ensure_dlna_drop_folder(base_dir: Path) -> Path:
    drop_dir = Path(base_dir) / DLNA_DROP_ROOT_ID
    drop_dir.mkdir(parents=True, exist_ok=True)
    readme = drop_dir / "README_DROP_MEDIA_HERE.txt"
    if not readme.exists():
        try:
            readme.write_text(
                "Drop .mp4, .mkv, .mov, .mp3, .flac, .wav, .jpg, .png (and matching .srt/.vtt subtitles)\n"
                "into this folder to cast directly to Roku Media Player and VLC over LAN DLNA.\n"
                "Tip: For Roku subtitles, give the .srt file the exact same base name as the video (e.g. Movie.mkv + Movie.srt).\n",
                encoding="utf-8",
            )
        except Exception:
            pass
    return drop_dir


def augment_cloud_roots_with_dlna_drop(base_dir: Path, roots: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    drop_dir = ensure_dlna_drop_folder(base_dir)
    if any((r or {}).get("id") == DLNA_DROP_ROOT_ID for r in (roots or [])):
        return list(roots)
    drop_root = {
        "id": DLNA_DROP_ROOT_ID,
        "label": "Cast & DLNA Drop",
        "icon": "📺",
        "path": str(drop_dir.resolve()),
        "exists": True,
        "builtin": True,
        "section": "vault",
        "cloud": True,
        "dlna": True,
    }
    return [drop_root] + list(roots or [])


def filter_roots_for_dlna(base_dir: Path, roots: List[Dict[str, Any]], drop_only: bool = False) -> List[Dict[str, Any]]:
    full = augment_cloud_roots_with_dlna_drop(base_dir, roots)
    if drop_only:
        return [r for r in full if r.get("id") == DLNA_DROP_ROOT_ID]
    return [r for r in full if r.get("dlna", True) and r.get("exists", True)]


def find_sidecar_subtitles(video_path: Path) -> List[Path]:
    if not video_path or not video_path.exists():
        return []
    stem = video_path.stem
    parent = video_path.parent
    found: List[Path] = []
    seen = set()
    for ext in SUBTITLE_EXTS:
        exact = parent / f"{stem}{ext}"
        if exact.exists() and exact.is_file():
            found.append(exact)
            seen.add(exact.name.lower())
    try:
        for p in sorted(parent.iterdir(), key=lambda x: x.name.lower()):
            if not p.is_file() or p.suffix.lower() not in SUBTITLE_EXTS or p.name.lower() in seen:
                continue
            if p.stem.lower().startswith(stem.lower() + "."):
                found.append(p)
                seen.add(p.name.lower())
    except Exception:
        pass
    return found


def inject_dlna_sidecar_subtitles(soap_xml: str, roots: List[Dict[str, Any]], base_url: str) -> str:
    if not soap_xml or "&lt;item id=&quot;item:" not in soap_xml:
        return soap_xml
    root_map = {str(r.get("id") or ""): Path(str(r.get("path") or "")) for r in (roots or []) if r.get("id") and r.get("path")}
    injected_any = False

    def _enhance_item(m: re.Match) -> str:
        nonlocal injected_any
        block = m.group(0)
        if "object.item.videoItem" not in block or "CaptionInfoEx" in block:
            return block
        id_m = re.search(r'id=&quot;item:([^/&]+)/(.*?)&quot;', block)
        if not id_m:
            return block
        root_id = html.unescape(id_m.group(1))
        rel_posix = html.unescape(id_m.group(2))
        rdir = root_map.get(root_id)
        if not rdir or not rdir.exists():
            return block
        try:
            rdir_res = rdir.resolve()
            vpath = (rdir_res / rel_posix).resolve()
            if vpath != rdir_res and rdir_res not in vpath.parents:
                return block
        except Exception:
            return block
        subs = find_sidecar_subtitles(vpath)
        if not subs:
            return block
        extra_tags = []
        for idx, sub_p in enumerate(subs[:2]):
            sub_rel = sub_p.relative_to(rdir_res).as_posix()
            sub_ext = sub_p.suffix.lower().lstrip(".")
            sub_mime = "text/vtt" if sub_ext == "vtt" else "text/srt"
            sub_url = f"{base_url.rstrip('/')}/cloud/stream/{urllib.parse.quote(root_id)}/{urllib.parse.quote(sub_rel)}"
            esc_url = html.escape(sub_url)
            if idx == 0:
                extra_tags.append(f'<sec:CaptionInfoEx sec:type="{sub_ext}">{esc_url}</sec:CaptionInfoEx>')
            extra_tags.append(f'<res protocolInfo="http-get:*:{sub_mime}:*">{esc_url}</res>')
        if not extra_tags:
            return block
        injected_any = True
        return block.replace("&lt;/item&gt;", html.escape("".join(extra_tags)) + "&lt;/item&gt;", 1)

    updated = re.sub(r"&lt;item id=&quot;item:.*?&lt;/item&gt;", _enhance_item, soap_xml, flags=re.DOTALL)
    if injected_any and "xmlns:sec=" not in updated:
        updated = updated.replace(
            "xmlns:upnp=&quot;urn:schemas-upnp-org:metadata-1-0/upnp/&quot;",
            "xmlns:upnp=&quot;urn:schemas-upnp-org:metadata-1-0/upnp/&quot; xmlns:sec=&quot;http://www.sec.co.kr/&quot;",
            1,
        )
    return updated


def build_rack_status_summary(
    server_port: int, lan_ip: str, dlna_running: bool, dlna_drop_only: bool, webdav_enabled: bool, guard_stats: Dict[str, int]
) -> Dict[str, Any]:
    env = get_env_overrides()
    return {
        "headless": bool(env["headless"]),
        "draining": is_draining(),
        "host": env["host"],
        "port": int(server_port),
        "lan_url": f"http://{lan_ip}:{int(server_port)}",
        "webdav_enabled": bool(webdav_enabled),
        "webdav_url": f"http://{lan_ip}:{int(server_port)}/webdav/{DLNA_DROP_ROOT_ID}/",
        "dlna_running": bool(dlna_running),
        "dlna_drop_only": bool(dlna_drop_only),
        "dlna_drop_folder": DLNA_DROP_ROOT_ID,
        "remote_auth_enabled": bool(env["remote_auth_enabled"]),
        "trusted_proxies_count": len(env["trusted_proxies"]),
        "inference_guard": dict(guard_stats or {}),
    }
