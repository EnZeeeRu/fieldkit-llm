"""
fieldkit/webdav.py — Pure-Python Toggleable WebDAV Level 1 Mount Handler for AetherVault Studio (v8.0.0 FieldOS).
Serves existing AVS cloud roots (including `dlna_media/`) over the active FastAPI HTTP port with 0% CPU when OFF.
"""
from __future__ import annotations

import datetime
import email.utils
import html
import mimetypes
import shutil
import urllib.parse
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from fastapi import Request, Response
    from fastapi.responses import StreamingResponse
except ImportError:  # pragma: no cover - allows stdlib-only smoke/sandbox import
    Request = Any  # type: ignore[misc,assignment]
    Response = Any  # type: ignore[misc,assignment]
    StreamingResponse = Any  # type: ignore[misc,assignment]

DAV_ALLOW = "OPTIONS, PROPFIND, GET, HEAD, PUT, MKCOL, DELETE, MOVE"
CHUNK_SIZE = 256 * 1024


def _http_date(ts: float) -> str:
    try:
        return email.utils.formatdate(ts, usegmt=True)
    except Exception:
        return email.utils.formatdate(0, usegmt=True)


def _iso_date(ts: float) -> str:
    try:
        return datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        return "1970-01-01T00:00:00Z"


def _sanitize_rel(rel: str) -> str:
    return "/".join(p for p in str(rel or "").replace("\\", "/").split("/") if p and p not in (".", ".."))


def _guess_mime(path: Path) -> str:
    ext = path.suffix.lower()
    overrides = {
        ".mkv": "video/x-matroska", ".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
        ".mp3": "audio/mpeg", ".flac": "audio/flac", ".wav": "audio/wav",
        ".srt": "text/plain; charset=utf-8", ".vtt": "text/vtt; charset=utf-8",
        ".md": "text/markdown; charset=utf-8", ".json": "application/json; charset=utf-8",
    }
    if ext in overrides:
        return overrides[ext]
    mt, _ = mimetypes.guess_type(str(path))
    return mt or "application/octet-stream"


def _resolve_dav_target(roots: List[Dict[str, Any]], full_path: str) -> Tuple[Optional[Dict[str, Any]], Optional[Path], str, str]:
    clean = _sanitize_rel(urllib.parse.unquote(full_path or ""))
    if not clean:
        return None, None, "", ""
    parts = clean.split("/", 1)
    root_id = parts[0]
    rel = parts[1] if len(parts) > 1 else ""
    root = next((r for r in (roots or []) if r.get("id") == root_id and r.get("cloud", True)), None)
    if not root:
        return None, None, "", f"Unknown WebDAV root '{root_id}'."
    rdir = Path(root["path"]).resolve()
    rdir.mkdir(parents=True, exist_ok=True)
    target = (rdir / rel).resolve() if rel else rdir
    if target != rdir and rdir not in target.parents:
        return None, None, "", "Path traversal blocked."
    return root, target, rel, ""


def _prop_entry(href: str, display_name: str, is_dir: bool, size: int = 0, mtime: float = 0.0, mime: str = "") -> str:
    res_type = "<D:collection/>" if is_dir else ""
    size_tag = "" if is_dir else f"<D:getcontentlength>{int(size)}</D:getcontentlength>"
    mime_tag = "" if is_dir else f"<D:getcontenttype>{html.escape(mime or 'application/octet-stream')}</D:getcontenttype>"
    etag = f'"{int(mtime)}-{int(size)}"'
    return (
        "<D:response>"
        f"<D:href>{html.escape(href)}</D:href>"
        "<D:propstat><D:prop>"
        f"<D:displayname>{html.escape(display_name)}</D:displayname>"
        f"<D:resourcetype>{res_type}</D:resourcetype>"
        f"<D:getlastmodified>{html.escape(_http_date(mtime))}</D:getlastmodified>"
        f"<D:creationdate>{html.escape(_iso_date(mtime))}</D:creationdate>"
        f"<D:getetag>{html.escape(etag)}</D:getetag>"
        f"{size_tag}{mime_tag}"
        "</D:prop><D:status>HTTP/1.1 200 OK</D:status></D:propstat></D:response>"
    )


def _iter_file_range(path: Path, start: int, end: int):
    with path.open("rb") as f:
        f.seek(start)
        remaining = (end - start) + 1
        while remaining > 0:
            chunk = f.read(min(CHUNK_SIZE, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def _parse_range(range_header: str, file_size: int) -> Optional[Tuple[int, int]]:
    if not range_header or not range_header.startswith("bytes=") or file_size <= 0:
        return None
    spec = range_header[6:].split(",", 1)[0].strip()
    if "-" not in spec:
        return None
    s_raw, e_raw = spec.split("-", 1)
    try:
        if s_raw == "":
            length = int(e_raw)
            start = max(0, file_size - length)
            end = file_size - 1
        else:
            start = int(s_raw)
            end = int(e_raw) if e_raw else file_size - 1
        if start < 0 or end >= file_size or start > end:
            return None
        return start, end
    except Exception:
        return None


async def handle_webdav_request(
    request: Request,
    full_path: str,
    get_roots_fn: Callable[[], List[Dict[str, Any]]],
    enabled: bool,
) -> Response:
    if not enabled:
        return Response(content="WebDAV mount is OFF. Enable it in Vault Cloud or via /webdav on.", status_code=503, media_type="text/plain; charset=utf-8")

    method = (request.method or "GET").upper()
    if method == "OPTIONS":
        return Response(status_code=200, headers={"DAV": "1", "Allow": DAV_ALLOW, "MS-Author-Via": "DAV"})

    roots = [r for r in (get_roots_fn() or []) if r.get("cloud", True) and not r.get("computer_wide", False)]
    root_obj, target, rel, err = _resolve_dav_target(roots, full_path)
    if err:
        return Response(content=err, status_code=404 if "Unknown" in err else 403, media_type="text/plain")

    if method == "PROPFIND":
        depth = (request.headers.get("depth") or "1").strip().lower()
        entries: List[str] = []
        if root_obj is None:
            entries.append(_prop_entry("/webdav/", "Fieldkit WebDAV", is_dir=True, mtime=0.0))
            if depth != "0":
                for r in roots:
                    rp = Path(r["path"])
                    mt = rp.stat().st_mtime if rp.exists() else 0.0
                    entries.append(_prop_entry(f"/webdav/{urllib.parse.quote(r['id'])}/", r.get("label") or r["id"], is_dir=True, mtime=mt))
        else:
            if not target or not target.exists():
                return Response(status_code=404)
            base_href = f"/webdav/{urllib.parse.quote(root_obj['id'])}" + (f"/{urllib.parse.quote(rel)}" if rel else "")
            is_d = target.is_dir()
            if is_d and not base_href.endswith("/"):
                base_href += "/"
            st = target.stat()
            entries.append(_prop_entry(base_href, target.name or root_obj["label"], is_dir=is_d, size=st.st_size, mtime=st.st_mtime, mime=_guess_mime(target)))
            if is_d and depth != "0":
                for child in sorted(target.iterdir(), key=lambda p: (0 if p.is_dir() else 1, p.name.lower())):
                    if child.name.startswith("."):
                        continue
                    try:
                        cst = child.stat()
                    except Exception:
                        continue
                    c_href = base_href + urllib.parse.quote(child.name) + ("/" if child.is_dir() else "")
                    entries.append(_prop_entry(c_href, child.name, is_dir=child.is_dir(), size=cst.st_size, mtime=cst.st_mtime, mime=_guess_mime(child)))
        xml_body = '<?xml version="1.0" encoding="utf-8"?><D:multistatus xmlns:D="DAV:">' + "".join(entries) + "</D:multistatus>"
        return Response(content=xml_body, status_code=207, media_type="application/xml; charset=utf-8", headers={"DAV": "1"})

    if root_obj is None or target is None:
        return Response(content="Select a WebDAV root (e.g. /webdav/dlna_media/).", status_code=405, media_type="text/plain")

    if method in ("GET", "HEAD"):
        if not target.exists():
            return Response(status_code=404)
        if target.is_dir():
            return Response(content="\n".join(p.name + ("/" if p.is_dir() else "") for p in sorted(target.iterdir())), status_code=200, media_type="text/plain; charset=utf-8")
        st = target.stat()
        mime = _guess_mime(target)
        hdrs = {"Accept-Ranges": "bytes", "Last-Modified": _http_date(st.st_mtime), "Content-Length": str(st.st_size)}
        if method == "HEAD":
            return Response(status_code=200, media_type=mime, headers=hdrs)
        rng = _parse_range(request.headers.get("range") or "", st.st_size)
        if rng:
            start, end = rng
            hdrs["Content-Range"] = f"bytes {start}-{end}/{st.st_size}"
            hdrs["Content-Length"] = str((end - start) + 1)
            return StreamingResponse(_iter_file_range(target, start, end), status_code=206, media_type=mime, headers=hdrs)
        return StreamingResponse(_iter_file_range(target, 0, max(0, st.st_size - 1)), status_code=200, media_type=mime, headers=hdrs)

    if method == "PUT":
        if not rel:
            return Response(status_code=405)
        existed = target.exists()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.parent / f".{target.name}.davpart"
        try:
            with tmp.open("wb") as f:
                async for chunk in request.stream():
                    if chunk:
                        f.write(chunk)
            tmp.replace(target)
        except Exception as exc:
            tmp.unlink(missing_ok=True)
            return Response(content=f"Write failed: {exc}", status_code=500)
        return Response(status_code=204 if existed else 201)

    if method == "MKCOL":
        if not rel or target.exists():
            return Response(status_code=405)
        if not target.parent.exists():
            return Response(status_code=409)
        target.mkdir(parents=False, exist_ok=False)
        return Response(status_code=201)

    if method == "DELETE":
        if not rel:
            return Response(content="Cannot delete root folder.", status_code=403)
        if not target.exists():
            return Response(status_code=404)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return Response(status_code=204)

    if method == "MOVE":
        if not rel or not target.exists():
            return Response(status_code=404)
        dest_hdr = (request.headers.get("destination") or "").strip()
        if not dest_hdr:
            return Response(status_code=400)
        dest_path = urllib.parse.urlparse(dest_hdr).path
        if "/webdav/" not in dest_path:
            return Response(status_code=403)
        d_root, d_target, d_rel, d_err = _resolve_dav_target(roots, dest_path.split("/webdav/", 1)[1])
        if d_err or not d_root or not d_target or not d_rel:
            return Response(status_code=403)
        overwrite = (request.headers.get("overwrite") or "T").strip().upper() != "F"
        existed = d_target.exists()
        if existed and not overwrite:
            return Response(status_code=412)
        d_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(target), str(d_target))
        return Response(status_code=204 if existed else 201)

    return Response(status_code=405, headers={"Allow": DAV_ALLOW})
