"""
fieldkit/file_hosts.py — Capability-Aware Multi-Host File Hosting & Remote Mounts Engine
(ArVOS / AetherVault Studio v10.0.0 Ether — Ticket AVS-1000-B1).
100% Python Standard Library (backed by fieldkit.sqlite_wal, fieldkit.security, fieldkit.policy, fieldkit.error_hub).

Supported Providers (11):
  - Zero-Login Ephemeral / Hybrid:
      Gofile (Guest + Free/Premium probe), storage.to, BuzzHeavier, Pixeldrain,
      Filebin, Litterbox (1h/12h/24h/72h), Catbox (200 MB), tmpfiles (1h / 100 MB)
  - 2-Way Account & Own-Cloud Mounts:
      1Fichier, Universal SigV4 S3 (Cloudflare R2 / Backblaze B2 / MinIO / Wasabi / AWS),
      Universal WebDAV (Nextcloud / Koofr / Yandex / ownCloud / NAS)

Security & Data-Integrity Invariants:
  - Hard secret denylist (`fieldkit.policy.is_secret_path(..., outbound=True)`) unconditionally
    blocks uploading api_keys_vault.json, .env, strongbox.json, *.avsvault, memory_core.db,
    or internal stock_vault/* databases.
  - All API tokens & guest deletion handles stay strictly in `api_keys_vault.json` (never
    stored plaintext in `stock_vault/file_hosts.db`, never returned unmasked to UI).
  - `stock_vault/file_hosts.db` runs SQLite WAL and is registered in `fieldkit/strongbox.py`
    pre-seal `WAL TRUNCATE` + AES-256-GCM sealing.
  - All remote URLs pass `fieldkit.security.is_safe_public_url(..., allow_private_lan=...)`
    (loopback & cloud metadata 169.254.169.254 remain unconditionally blocked).
  - Streaming downloads write to `<dest>.part` and atomically `os.replace()` on completion.
"""
from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import http.client
import json
import mimetypes
import os
import re
import secrets
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from fieldkit import error_hub, policy, security, sqlite_wal

DB_REL_PATH = "stock_vault/file_hosts.db"
CHUNK_BYTES = 256 * 1024
USER_AGENT = "AetherVaultStudio/10.0.0-Ether"

_MB = 1024 * 1024
_GB = 1024 * 1024 * 1024

# Canonical capability matrix for all 11 supported providers
HOST_CATALOG: Dict[str, Dict[str, Any]] = {
    "gofile": {
        "id": "gofile",
        "name": "Gofile",
        "icon": "🚀",
        "kind": "hybrid",
        "guest_supported": True,
        "account_supported": True,
        "max_file_bytes": 50 * _GB,
        "guest_max_bytes": 10 * _GB,
        "default_expire": "10d",
        "expire_options": ["24h", "7d", "10d", "never"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": True,
            "mkdir": True,
            "rename": True,
            "move": True,
            "delete": True,
            "direct_link": False,  # Unlocked automatically when live tier probe detects Premium
            "password_protect": True,
            "two_way_mount": True,
        },
        "credential_fields": ["api_token"],
        "docs_url": "https://gofile.io/api",
        "notes": "Zero-login guest drops work immediately; add an Account Token to unlock 2-way folders and live Free/Premium tier detection.",
    },
    "storage_to": {
        "id": "storage_to",
        "name": "storage.to",
        "icon": "📦",
        "kind": "ephemeral",
        "guest_supported": True,
        "account_supported": False,
        "max_file_bytes": 2 * _GB,
        "guest_max_bytes": 2 * _GB,
        "default_expire": "7d",
        "expire_options": ["24h", "7d"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": False,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": False,
            "direct_link": False,
            "password_protect": False,
            "two_way_mount": False,
        },
        "credential_fields": [],
        "docs_url": "https://storage.to",
        "notes": "Zero-login quick drop up to 2 GB.",
    },
    "buzzheavier": {
        "id": "buzzheavier",
        "name": "BuzzHeavier",
        "icon": "🐝",
        "kind": "hybrid",
        "guest_supported": True,
        "account_supported": True,
        "max_file_bytes": 50 * _GB,
        "guest_max_bytes": 10 * _GB,
        "default_expire": "30d",
        "expire_options": ["7d", "30d", "never"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": True,
            "mkdir": True,
            "rename": True,
            "move": True,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": True,
        },
        "credential_fields": ["account_id"],
        "docs_url": "https://buzzheavier.com/developers",
        "notes": "Zero-login PUT uploads or 2-way folder management with your Account ID.",
    },
    "pixeldrain": {
        "id": "pixeldrain",
        "name": "Pixeldrain",
        "icon": "💧",
        "kind": "hybrid",
        "guest_supported": True,
        "account_supported": True,
        "max_file_bytes": 20 * _GB,
        "guest_max_bytes": 20 * _GB,
        "default_expire": "120d",
        "expire_options": ["30d", "120d"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": True,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": True,
        },
        "credential_fields": ["api_key"],
        "docs_url": "https://pixeldrain.com/api",
        "notes": "Fast up to 20 GB; add an API key to list and delete your uploaded files.",
    },
    "filebin": {
        "id": "filebin",
        "name": "Filebin",
        "icon": "🗂️",
        "kind": "ephemeral",
        "guest_supported": True,
        "account_supported": False,
        "max_file_bytes": 500 * _MB,
        "guest_max_bytes": 500 * _MB,
        "default_expire": "6d",
        "expire_options": ["6d"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": True,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": False,
        },
        "credential_fields": [],
        "docs_url": "https://filebin.net/api",
        "notes": "Zero-login ephemeral bin (6-day retention, up to 500 MB).",
    },
    "litterbox": {
        "id": "litterbox",
        "name": "Litterbox",
        "icon": "⏳",
        "kind": "ephemeral",
        "guest_supported": True,
        "account_supported": False,
        "max_file_bytes": 1 * _GB,
        "guest_max_bytes": 1 * _GB,
        "default_expire": "24h",
        "expire_options": ["1h", "12h", "24h", "72h"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": False,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": False,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": False,
        },
        "credential_fields": [],
        "docs_url": "https://litterbox.catbox.moe/tools.php",
        "notes": "Zero-login timed self-destructing links (1h / 12h / 24h / 72h, up to 1 GB).",
    },
    "catbox": {
        "id": "catbox",
        "name": "Catbox",
        "icon": "🐱",
        "kind": "hybrid",
        "guest_supported": True,
        "account_supported": True,
        "max_file_bytes": 200 * _MB,
        "guest_max_bytes": 200 * _MB,
        "default_expire": "never",
        "expire_options": ["never"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": False,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": False,
        },
        "credential_fields": ["userhash"],
        "docs_url": "https://catbox.moe/tools.php",
        "notes": "Permanent direct links up to 200 MB (add userhash to enable remote delete).",
    },
    "tmpfiles": {
        "id": "tmpfiles",
        "name": "tmpfiles.org",
        "icon": "⚡",
        "kind": "ephemeral",
        "guest_supported": True,
        "account_supported": False,
        "max_file_bytes": 100 * _MB,
        "guest_max_bytes": 100 * _MB,
        "default_expire": "1h",
        "expire_options": ["1h"],
        "capabilities": {
            "upload": True,
            "guest_upload": True,
            "browse": False,
            "mkdir": False,
            "rename": False,
            "move": False,
            "delete": False,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": False,
        },
        "credential_fields": [],
        "docs_url": "https://tmpfiles.org/api",
        "notes": "Ultra-fast 1-hour ephemeral drops up to 100 MB.",
    },
    "1fichier": {
        "id": "1fichier",
        "name": "1Fichier",
        "icon": "📁",
        "kind": "account",
        "guest_supported": False,
        "account_supported": True,
        "max_file_bytes": 300 * _GB,
        "guest_max_bytes": 0,
        "default_expire": "never",
        "expire_options": ["never"],
        "capabilities": {
            "upload": True,
            "guest_upload": False,
            "browse": True,
            "mkdir": True,
            "rename": True,
            "move": True,
            "delete": True,
            "direct_link": True,
            "password_protect": True,
            "two_way_mount": True,
        },
        "credential_fields": ["api_key"],
        "docs_url": "https://1fichier.com/api.html",
        "notes": "Full 2-way folder mount & direct links with your 1Fichier API key.",
    },
    "s3": {
        "id": "s3",
        "name": "S3 Compatible (R2 / B2 / MinIO)",
        "icon": "☁️",
        "kind": "own_cloud",
        "guest_supported": False,
        "account_supported": True,
        "max_file_bytes": 5 * _GB,
        "guest_max_bytes": 0,
        "default_expire": "24h",
        "expire_options": ["1h", "24h", "7d", "never"],
        "capabilities": {
            "upload": True,
            "guest_upload": False,
            "browse": True,
            "mkdir": True,
            "rename": True,
            "move": True,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": True,
        },
        "credential_fields": ["endpoint_url", "bucket", "region", "access_key_id", "secret_access_key", "public_base_url", "allow_private_lan"],
        "docs_url": "https://developers.cloudflare.com/r2/api/s3/",
        "notes": "100% stdlib AWS SigV4 client for Cloudflare R2, Backblaze B2, MinIO, Wasabi, or AWS S3.",
    },
    "webdav": {
        "id": "webdav",
        "name": "WebDAV (Nextcloud / Koofr / NAS)",
        "icon": "🌐",
        "kind": "own_cloud",
        "guest_supported": False,
        "account_supported": True,
        "max_file_bytes": 50 * _GB,
        "guest_max_bytes": 0,
        "default_expire": "never",
        "expire_options": ["never"],
        "capabilities": {
            "upload": True,
            "guest_upload": False,
            "browse": True,
            "mkdir": True,
            "rename": True,
            "move": True,
            "delete": True,
            "direct_link": True,
            "password_protect": False,
            "two_way_mount": True,
        },
        "credential_fields": ["endpoint_url", "username", "password", "root_path", "allow_private_lan"],
        "docs_url": "https://datatracker.ietf.org/doc/html/rfc4918",
        "notes": "2-way WebDAV mount for Nextcloud, Koofr, Yandex Disk, ownCloud, or LAN NAS.",
    },
}

_SECRET_CRED_KEYS = frozenset({"api_token", "api_key", "account_id", "userhash", "secret_access_key", "password"})


def normalize_host_id(host_id: str) -> str:
    raw = str(host_id or "").strip().lower().replace("-", "_").replace(".", "_")
    aliases = {
        "auto": "auto",
        "gofile": "gofile",
        "gofile_io": "gofile",
        "storage_to": "storage_to",
        "storageto": "storage_to",
        "buzzheavier": "buzzheavier",
        "buzz": "buzzheavier",
        "pixeldrain": "pixeldrain",
        "filebin": "filebin",
        "litterbox": "litterbox",
        "catbox": "catbox",
        "tmpfiles": "tmpfiles",
        "tmpfiles_org": "tmpfiles",
        "1fichier": "1fichier",
        "onefichier": "1fichier",
        "s3": "s3",
        "r2": "s3",
        "b2": "s3",
        "minio": "s3",
        "webdav": "webdav",
        "nextcloud": "webdav",
        "koofr": "webdav",
    }
    return aliases.get(raw, raw)


def parse_expire_seconds(expire: str) -> Optional[int]:
    s = str(expire or "").strip().lower()
    if not s or s in ("never", "none", "perm", "permanent"):
        return None
    m = re.fullmatch(r"(\d+)\s*([smhdw])", s)
    if not m:
        return 24 * 3600
    val = int(m.group(1))
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}[m.group(2)]
    return max(60, val * mult)


def mask_account_config(raw_cfg: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Masks all credential secrets so raw tokens NEVER reach the UI DOM or status JSON."""
    out: Dict[str, Any] = {}
    for k, v in (raw_cfg or {}).items():
        if k in _SECRET_CRED_KEYS:
            sv = str(v or "").strip()
            out[k] = ("•••" + sv[-4:]) if len(sv) >= 6 else ("••••" if sv else "")
            out[f"{k}_set"] = bool(sv)
        else:
            out[k] = v
    return out


# ===========================================================================
# Pure-Python AWS Signature Version 4 (S3 / R2 / B2 / MinIO)
# ===========================================================================
def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def sign_s3_v4_request(
    *,
    method: str,
    endpoint_url: str,
    bucket: str,
    key: str = "",
    query_params: Optional[Dict[str, str]] = None,
    region: str = "auto",
    access_key_id: str,
    secret_access_key: str,
    payload_sha256: str = "UNSIGNED-PAYLOAD",
    extra_headers: Optional[Dict[str, str]] = None,
    amz_dt: Optional[datetime.datetime] = None,
) -> Tuple[str, Dict[str, str]]:
    """
    Produces a canonical AWS SigV4 URL + signed Authorization header dictionary using
    100% Python stdlib (`hmac`, `hashlib`, `urllib.parse`). Works with R2, B2, MinIO & S3.
    """
    base = str(endpoint_url or "").strip().rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid S3 endpoint_url: {endpoint_url}")

    dt = amz_dt or datetime.datetime.now(datetime.timezone.utc)
    amz_date = dt.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = dt.strftime("%Y%m%d")
    reg = str(region or "auto").strip() or "auto"

    clean_bucket = urllib.parse.quote(str(bucket or "").strip("/"), safe="")
    clean_key = "/".join(urllib.parse.quote(seg, safe="-_.~") for seg in str(key or "").lstrip("/").split("/") if seg != "")
    base_path = parsed.path.rstrip("/")
    canonical_uri = f"{base_path}/{clean_bucket}" + (f"/{clean_key}" if clean_key else "")
    if not canonical_uri.startswith("/"):
        canonical_uri = "/" + canonical_uri

    q_items = sorted((urllib.parse.quote(str(k), safe="-_.~"), urllib.parse.quote(str(v), safe="-_.~")) for k, v in (query_params or {}).items())
    canonical_qs = "&".join(f"{k}={v}" for k, v in q_items)

    headers: Dict[str, str] = {
        "host": parsed.netloc,
        "x-amz-content-sha256": payload_sha256,
        "x-amz-date": amz_date,
    }
    for hk, hv in (extra_headers or {}).items():
        headers[str(hk).lower().strip()] = str(hv).strip()

    sorted_h = sorted(headers.items())
    canonical_headers = "".join(f"{k}:{v}\n" for k, v in sorted_h)
    signed_headers = ";".join(k for k, _ in sorted_h)

    canonical_req = "\n".join([
        method.upper(),
        canonical_uri,
        canonical_qs,
        canonical_headers,
        signed_headers,
        payload_sha256,
    ])
    cred_scope = f"{date_stamp}/{reg}/s3/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        cred_scope,
        hashlib.sha256(canonical_req.encode("utf-8")).hexdigest(),
    ])
    k_date = _hmac_sha256(("AWS4" + secret_access_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, reg)
    k_service = _hmac_sha256(k_region, "s3")
    k_signing = _hmac_sha256(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    auth_hdr = (
        f"AWS4-HMAC-SHA256 Credential={access_key_id}/{cred_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    out_headers = {k: v for k, v in headers.items() if k != "host"}
    out_headers["Authorization"] = auth_hdr
    out_headers["User-Agent"] = USER_AGENT
    full_url = f"{parsed.scheme}://{parsed.netloc}{canonical_uri}" + (f"?{canonical_qs}" if canonical_qs else "")
    return full_url, out_headers


def parse_s3_list_xml(xml_text: str) -> List[Dict[str, Any]]:
    """Parses S3 ListObjectsV2 XML into uniform Explorer items (folders + files)."""
    items: List[Dict[str, Any]] = []
    if not xml_text or not xml_text.strip():
        return items
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return items

    def _local(tag: str) -> str:
        return tag.split("}", 1)[-1] if "}" in tag else tag

    for el in root:
        ltag = _local(el.tag)
        if ltag == "CommonPrefixes":
            for child in el:
                if _local(child.tag) == "Prefix" and child.text:
                    pref = child.text.strip("/")
                    items.append({
                        "id": child.text,
                        "name": pref.split("/")[-1] + "/",
                        "is_dir": True,
                        "size": 0,
                        "modified": "",
                    })
        elif ltag == "Contents":
            k_txt, sz, lm = "", 0, ""
            for child in el:
                ct = _local(child.tag)
                if ct == "Key" and child.text:
                    k_txt = child.text
                elif ct == "Size" and child.text:
                    sz = int(child.text)
                elif ct == "LastModified" and child.text:
                    lm = child.text
            if k_txt and not k_txt.endswith("/"):
                items.append({
                    "id": k_txt,
                    "name": k_txt.split("/")[-1],
                    "is_dir": False,
                    "size": sz,
                    "modified": lm,
                })
    return items


def parse_webdav_propfind_xml(xml_text: str, request_path: str = "/") -> List[Dict[str, Any]]:
    """Parses RFC 4918 WebDAV PROPFIND multistatus XML into uniform Explorer items."""
    items: List[Dict[str, Any]] = []
    if not xml_text or not xml_text.strip():
        return items
    try:
        root = ET.fromstring(xml_text)
    except Exception:
        return items

    def _local(tag: str) -> str:
        return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()

    req_norm = urllib.parse.unquote(request_path or "/").rstrip("/") or "/"
    for resp in root.iter():
        if _local(resp.tag) != "response":
            continue
        href = ""
        is_dir = False
        size = 0
        modified = ""
        display = ""
        for ch in resp.iter():
            lt = _local(ch.tag)
            if lt == "href" and ch.text and not href:
                href = urllib.parse.unquote(ch.text.strip())
            elif lt == "collection":
                is_dir = True
            elif lt == "getcontentlength" and ch.text:
                try:
                    size = int(ch.text.strip())
                except Exception:
                    pass
            elif lt == "getlastmodified" and ch.text:
                modified = ch.text.strip()
            elif lt == "displayname" and ch.text:
                display = ch.text.strip()
        if not href:
            continue
        href_path = urllib.parse.urlparse(href).path.rstrip("/") or "/"
        if href_path == req_norm:
            continue
        name = display or href_path.split("/")[-1]
        if not name:
            continue
        items.append({
            "id": href_path,
            "name": name + ("/" if is_dir and not name.endswith("/") else ""),
            "is_dir": is_dir,
            "size": size,
            "modified": modified,
        })
    return items


# ===========================================================================
# Default HTTP Transport (Injectable for Mocked Offline Unit Tests)
# ===========================================================================
def _default_http_transport(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    body: Optional[bytes] = None,
    file_path: Optional[Path] = None,
    multipart_field: str = "",
    form_fields: Optional[Dict[str, str]] = None,
    timeout: float = 60.0,
    allow_private_lan: bool = False,
    stream_to_path: Optional[Path] = None,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    cancel_ev: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    ok_u, u_err = security.is_safe_public_url(url, allow_private_lan=allow_private_lan)
    if not ok_u:
        return {"ok": False, "status": 0, "error": u_err, "body": b"", "headers": {}}

    hdrs = {"User-Agent": USER_AGENT}
    hdrs.update(headers or {})
    data_bytes = body

    if file_path is not None and multipart_field:
        boundary = f"----AVSFormBoundary{uuid.uuid4().hex[:16]}"
        hdrs["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        parts: List[bytes] = []
        for fk, fv in (form_fields or {}).items():
            parts.append(
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{fk}\"\r\n\r\n{fv}\r\n".encode("utf-8")
            )
        fname = file_path.name.replace('"', "_")
        ctype = mimetypes.guess_type(fname)[0] or "application/octet-stream"
        parts.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{multipart_field}\"; filename=\"{fname}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
        )
        parts.append(file_path.read_bytes())
        parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
        data_bytes = b"".join(parts)
    elif file_path is not None and data_bytes is None:
        data_bytes = file_path.read_bytes()

    req = urllib.request.Request(url, data=data_bytes, headers=hdrs, method=method.upper())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            resp_hdrs = {k.lower(): v for k, v in resp.headers.items()}
            total = int(resp_hdrs.get("content-length") or 0)
            if stream_to_path is not None:
                part_p = stream_to_path.with_name(stream_to_path.name + ".part")
                part_p.parent.mkdir(parents=True, exist_ok=True)
                written = 0
                try:
                    with part_p.open("wb") as fh:
                        while True:
                            if cancel_ev is not None and cancel_ev.is_set():
                                raise InterruptedError("Transfer cancelled by user.")
                            chunk = resp.read(CHUNK_BYTES)
                            if not chunk:
                                break
                            fh.write(chunk)
                            written += len(chunk)
                            if callable(progress_cb):
                                progress_cb(written, total)
                    os.replace(part_p, stream_to_path)
                except Exception:
                    try:
                        part_p.unlink(missing_ok=True)
                    except Exception:
                        pass
                    raise
                return {"ok": 200 <= status < 300, "status": status, "bytes_written": written, "headers": resp_hdrs, "body": b""}
            raw = resp.read()
            return {"ok": 200 <= status < 300, "status": status, "body": raw, "headers": resp_hdrs}
    except urllib.error.HTTPError as he:
        err_b = b""
        try:
            err_b = he.read()[:1024]
        except Exception:
            pass
        return {"ok": False, "status": int(he.code), "error": f"HTTP {he.code}: {he.reason}", "body": err_b, "headers": {}}
    except InterruptedError as ie:
        return {"ok": False, "cancelled": True, "status": 0, "error": str(ie), "body": b"", "headers": {}}
    except Exception as exc:
        return {"ok": False, "status": 0, "error": error_hub.scrub_secrets(str(exc)), "body": b"", "headers": {}}


# ===========================================================================
# FileHostsManager (SQLite WAL Ledger + Multi-Host Operations)
# ===========================================================================

ALLOWED_PULL_ROOTS = ("vault_files", "downloaded_media", "priority_pdfs", "dlna_media", "stock_vault", "workspaces")
CORE_PROTECTED_NAMES = {
    "assistant_server.py", "manager.py", "manifest.json", "launch.bat", "launch.sh",
    "ui_studio.html", "myof_runtime.py", "myof_manager.py", "bootstrapper.py",
    "requirements.lock.txt", "workspace_config.json", "api_keys_vault.json",
}
CORE_PROTECTED_DIRS = {"avs", "myof", "tests", ".github", ".venv", "custom_tools", "deploy"}


def resolve_safe_pull_dest(base_dir: Path, dest_root: str, filename: str) -> Tuple[Optional[Path], Optional[str]]:
    """Jails remote downloads strictly inside an allowed writable user-data folder (blocks core overwrite & traversal)."""
    base = Path(base_dir).resolve()
    raw_root = str(dest_root or "vault_files").strip().replace("\\", "/").strip("/")
    top_seg = raw_root.split("/", 1)[0] if raw_root else ""
    if not raw_root or raw_root in (".", "..") or ".." in raw_root.split("/") or top_seg not in ALLOWED_PULL_ROOTS:
        return None, f"Destination root '{dest_root}' is not allowed. Permitted roots: {', '.join(ALLOWED_PULL_ROOTS)}."
    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", Path(str(filename or "downloaded_file.bin").split("?")[0]).name).strip(" .")
    if not safe_name or safe_name in (".", "..") or safe_name.lower() in CORE_PROTECTED_NAMES:
        return None, f"Refused unsafe or protected destination filename '{filename}'."
    root_dir = (base / raw_root).resolve()
    if base not in root_dir.parents:
        return None, "Destination root escaped AVS workspace."
    dest = (root_dir / safe_name).resolve()
    if root_dir not in dest.parents:
        return None, "Destination file escaped jailed folder."
    return dest, None


class FileHostsManager:
    def __init__(
        self,
        base_dir: Path,
        *,
        api_vault_loader: Optional[Callable[[], Dict[str, Any]]] = None,
        api_vault_saver: Optional[Callable[[Dict[str, Any]], None]] = None,
        http_transport: Optional[Callable[..., Dict[str, Any]]] = None,
    ) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.db_path = self.base_dir / DB_REL_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._vault_loader = api_vault_loader
        self._vault_saver = api_vault_saver
        self._http = http_transport or _default_http_transport
        self._mem_secrets: Dict[str, Any] = {"file_hosts_accounts": {}, "file_hosts_drop_tokens": {}}
        self._init_db()

    def _init_db(self) -> Path:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS active_drops (
                       drop_id TEXT PRIMARY KEY,
                       host_id TEXT NOT NULL,
                       file_name TEXT NOT NULL,
                       file_size INTEGER NOT NULL DEFAULT 0,
                       local_path TEXT NOT NULL DEFAULT '',
                       share_url TEXT NOT NULL DEFAULT '',
                       direct_url TEXT NOT NULL DEFAULT '',
                       remote_id TEXT NOT NULL DEFAULT '',
                       folder_id TEXT NOT NULL DEFAULT '',
                       tier TEXT NOT NULL DEFAULT 'guest',
                       expires_at REAL,
                       created_at REAL NOT NULL,
                       status TEXT NOT NULL DEFAULT 'active',
                       has_delete_token INTEGER NOT NULL DEFAULT 0,
                       metadata_json TEXT NOT NULL DEFAULT '{}'
                   )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS host_probes (
                       host_id TEXT PRIMARY KEY,
                       account_tier TEXT NOT NULL DEFAULT 'guest',
                       connected INTEGER NOT NULL DEFAULT 0,
                       capabilities_json TEXT NOT NULL DEFAULT '{}',
                       quota_used_bytes INTEGER NOT NULL DEFAULT 0,
                       quota_total_bytes INTEGER NOT NULL DEFAULT 0,
                       probed_at REAL NOT NULL,
                       detail TEXT NOT NULL DEFAULT ''
                   )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS remote_mounts (
                       mount_id TEXT PRIMARY KEY,
                       host_id TEXT NOT NULL,
                       label TEXT NOT NULL,
                       endpoint_url TEXT NOT NULL DEFAULT '',
                       bucket_or_root TEXT NOT NULL DEFAULT '',
                       allow_private_lan INTEGER NOT NULL DEFAULT 0,
                       enabled INTEGER NOT NULL DEFAULT 1,
                       created_at REAL NOT NULL
                   )"""
            )
        return self.db_path

    # --- Vault secret routing (NEVER store raw secrets in file_hosts.db!) ---
    def _load_vault_dict(self) -> Dict[str, Any]:
        if callable(self._vault_loader):
            try:
                data = self._vault_loader()
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return dict(self._mem_secrets)

    def _save_vault_dict(self, data: Dict[str, Any]) -> None:
        if callable(self._vault_saver):
            self._vault_saver(data)
        else:
            self._mem_secrets = dict(data)

    def get_host_credentials(self, host_id: str, *, masked: bool = False) -> Dict[str, Any]:
        hid = normalize_host_id(host_id)
        vault = self._load_vault_dict()
        accts = vault.get("file_hosts_accounts") or {}
        cfg = dict(accts.get(hid) or {})
        return mask_account_config(cfg) if masked else cfg

    def save_host_credentials(self, host_id: str, creds: Dict[str, Any]) -> Dict[str, Any]:
        hid = normalize_host_id(host_id)
        if hid not in HOST_CATALOG:
            return {"ok": False, "error": f"Unknown file host '{host_id}'."}
        c = dict(creds or {})
        # Validate custom endpoint URLs against SSRF guard immediately
        ep = str(c.get("endpoint_url") or "").strip()
        allow_lan = bool(c.get("allow_private_lan", False))
        if ep:
            ok_u, u_err = security.is_safe_public_url(ep, allow_private_lan=allow_lan)
            if not ok_u:
                return {"ok": False, "error": f"Blocked unsafe endpoint_url: {u_err}"}
        vault = self._load_vault_dict()
        accts = dict(vault.get("file_hosts_accounts") or {})
        existing = dict(accts.get(hid) or {})
        for k, v in c.items():
            # Preserve existing secret when UI submits masked placeholder
            if k in _SECRET_CRED_KEYS and isinstance(v, str) and v.startswith("•••"):
                continue
            existing[k] = v
        accts[hid] = existing
        vault["file_hosts_accounts"] = accts
        self._save_vault_dict(vault)

        # Auto-register 2-way mount metadata when endpoint/account is saved
        if HOST_CATALOG[hid]["capabilities"].get("two_way_mount"):
            with sqlite_wal.open_wal_connection(self.db_path) as conn:
                conn.execute(
                    """INSERT INTO remote_mounts (mount_id, host_id, label, endpoint_url, bucket_or_root, allow_private_lan, enabled, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                       ON CONFLICT(mount_id) DO UPDATE SET
                           endpoint_url=excluded.endpoint_url,
                           bucket_or_root=excluded.bucket_or_root,
                           allow_private_lan=excluded.allow_private_lan,
                           enabled=1""",
                    (
                        hid,
                        hid,
                        HOST_CATALOG[hid]["name"],
                        ep,
                        str(existing.get("bucket") or existing.get("root_path") or ""),
                        1 if allow_lan else 0,
                        time.time(),
                    ),
                )
        return {"ok": True, "host_id": hid, "credentials": mask_account_config(existing)}

    def clear_host_credentials(self, host_id: str) -> Dict[str, Any]:
        hid = normalize_host_id(host_id)
        vault = self._load_vault_dict()
        accts = dict(vault.get("file_hosts_accounts") or {})
        accts.pop(hid, None)
        vault["file_hosts_accounts"] = accts
        self._save_vault_dict(vault)
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute("DELETE FROM host_probes WHERE host_id = ?", (hid,))
            conn.execute("DELETE FROM remote_mounts WHERE mount_id = ?", (hid,))
        return {"ok": True, "host_id": hid, "cleared": True}

    def _save_drop_token(self, drop_id: str, token: str) -> None:
        if not token:
            return
        vault = self._load_vault_dict()
        toks = dict(vault.get("file_hosts_drop_tokens") or {})
        toks[drop_id] = str(token)
        vault["file_hosts_drop_tokens"] = toks
        self._save_vault_dict(vault)

    def _get_drop_token(self, drop_id: str) -> str:
        vault = self._load_vault_dict()
        return str((vault.get("file_hosts_drop_tokens") or {}).get(drop_id) or "")

    def _delete_drop_token(self, drop_id: str) -> None:
        vault = self._load_vault_dict()
        toks = dict(vault.get("file_hosts_drop_tokens") or {})
        if drop_id in toks:
            toks.pop(drop_id, None)
            vault["file_hosts_drop_tokens"] = toks
            self._save_vault_dict(vault)

    # --- Catalog, Capability Gating & Smart Auto-Host Selection ---
    def _get_cached_probes(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            for r in conn.execute("SELECT * FROM host_probes").fetchall():
                d = dict(r)
                try:
                    d["capabilities"] = json.loads(d.get("capabilities_json") or "{}")
                except Exception:
                    d["capabilities"] = {}
                out[str(d["host_id"])] = d
        return out

    def list_hosts(self, *, file_size_bytes: Optional[int] = None) -> List[Dict[str, Any]]:
        probes = self._get_cached_probes()
        out: List[Dict[str, Any]] = []
        for hid, spec in HOST_CATALOG.items():
            creds = self.get_host_credentials(hid, masked=False)
            has_creds = any(bool(str(creds.get(k) or "").strip()) for k in spec["credential_fields"] if k != "allow_private_lan")
            pr = probes.get(hid) or {}
            caps = dict(spec["capabilities"])
            if isinstance(pr.get("capabilities"), dict):
                caps.update(pr["capabilities"])
            tier = str(pr.get("account_tier") or ("account" if has_creds else ("guest" if spec["guest_supported"] else "unconfigured")))
            eff_max = spec["max_file_bytes"] if has_creds else (spec["guest_max_bytes"] if spec["guest_supported"] else 0)
            fits = True
            gate_reason = ""
            if not has_creds and not spec["guest_supported"]:
                fits = False
                gate_reason = "Account credentials required in Settings -> Integrations."
            elif file_size_bytes is not None and eff_max > 0 and int(file_size_bytes) > eff_max:
                fits = False
                gate_reason = f"Exceeds {round(eff_max / _MB, 1)} MB limit for {spec['name']} ({tier})."
            out.append({
                "id": hid,
                "name": spec["name"],
                "icon": spec["icon"],
                "kind": spec["kind"],
                "guest_supported": spec["guest_supported"],
                "account_supported": spec["account_supported"],
                "connected": bool(has_creds),
                "tier": tier,
                "max_file_bytes": eff_max,
                "default_expire": spec["default_expire"],
                "expire_options": list(spec["expire_options"]),
                "capabilities": caps,
                "credential_fields": list(spec["credential_fields"]),
                "credentials_masked": mask_account_config(creds),
                "fits_file": fits,
                "gate_reason": gate_reason,
                "notes": spec["notes"],
                "probe_detail": str(pr.get("detail") or ""),
            })
        return out

    def pick_best_host_for_file(self, file_size_bytes: int, *, expire: str = "24h", guest: bool = False) -> Tuple[Optional[str], str]:
        """Smart host auto-picker respecting size caps, expiry windows & connected accounts."""
        hosts = {h["id"]: h for h in self.list_hosts(file_size_bytes=file_size_bytes)}
        exp = str(expire or "24h").strip().lower()
        if guest:
            order = ["litterbox", "gofile", "pixeldrain", "storage_to", "filebin", "buzzheavier", "tmpfiles", "catbox"]
            if exp == "1h" and file_size_bytes <= 100 * _MB:
                order = ["tmpfiles", "litterbox", "gofile", "pixeldrain"]
            elif exp in ("1h", "12h", "24h", "72h") and file_size_bytes <= 1 * _GB:
                order = ["litterbox", "gofile", "pixeldrain", "storage_to", "filebin"]
            elif exp == "never" and file_size_bytes <= 200 * _MB:
                order = ["catbox", "gofile", "pixeldrain"]
            else:
                order = ["gofile", "pixeldrain", "buzzheavier", "storage_to", "filebin", "litterbox"]
        else:
            # Prefer connected own-cloud/account hosts first, then smart zero-login ephemeral hosts
            connected_first = [hid for hid in ("s3", "webdav", "gofile", "buzzheavier", "pixeldrain", "1fichier") if hosts[hid]["connected"] and hosts[hid]["fits_file"]]
            if exp in ("1h", "12h", "24h", "72h") and file_size_bytes <= 1 * _GB:
                order = connected_first + ["litterbox", "gofile", "pixeldrain", "storage_to", "filebin", "tmpfiles"]
            elif exp == "never" and file_size_bytes <= 200 * _MB:
                order = connected_first + ["catbox", "gofile", "pixeldrain"]
            else:
                order = connected_first + ["gofile", "pixeldrain", "buzzheavier", "storage_to", "filebin", "litterbox"]

        for cand in order:
            h = hosts.get(cand)
            if h and h["fits_file"]:
                if guest and not h["guest_supported"]:
                    continue
                return cand, f"Auto-selected {h['name']} ({h['tier']}) for {round(file_size_bytes / _MB, 2)} MB."
        return None, f"No configured host fits {round(file_size_bytes / _MB, 2)} MB."

    # --- Live Account & Tier Probing ---
    def _store_probe(self, host_id: str, tier: str, connected: bool, caps: Dict[str, Any], detail: str, used: int = 0, total: int = 0) -> None:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """INSERT INTO host_probes (host_id, account_tier, connected, capabilities_json, quota_used_bytes, quota_total_bytes, probed_at, detail)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(host_id) DO UPDATE SET
                       account_tier=excluded.account_tier,
                       connected=excluded.connected,
                       capabilities_json=excluded.capabilities_json,
                       quota_used_bytes=excluded.quota_used_bytes,
                       quota_total_bytes=excluded.quota_total_bytes,
                       probed_at=excluded.probed_at,
                       detail=excluded.detail""",
                (host_id, tier, 1 if connected else 0, json.dumps(caps), int(used), int(total), time.time(), detail[:240]),
            )

    def probe_host(self, host_id: str) -> Dict[str, Any]:
        hid = normalize_host_id(host_id)
        if hid not in HOST_CATALOG:
            return {"ok": False, "error": f"Unknown host '{host_id}'."}
        spec = HOST_CATALOG[hid]
        creds = self.get_host_credentials(hid, masked=False)
        caps = dict(spec["capabilities"])

        if hid == "gofile":
            tok = str(creds.get("api_token") or "").strip()
            if not tok:
                self._store_probe(hid, "guest", False, caps, "Zero-login Guest mode ready.")
                return {"ok": True, "host_id": hid, "tier": "guest", "connected": False, "capabilities": caps, "detail": "Guest mode ready."}
            r_id = self._http("GET", "https://api.gofile.io/accounts/getid", headers={"Authorization": f"Bearer {tok}"}, timeout=15.0)
            if not r_id.get("ok"):
                return {"ok": False, "host_id": hid, "error": r_id.get("error") or "Gofile auth probe failed."}
            try:
                j1 = json.loads((r_id.get("body") or b"{}").decode("utf-8", errors="replace"))
                acct_id = str(((j1.get("data") or {}).get("id")) or "").strip()
            except Exception:
                acct_id = ""
            if not acct_id:
                return {"ok": False, "host_id": hid, "error": "Gofile did not return an account ID."}
            r_det = self._http("GET", f"https://api.gofile.io/accounts/{acct_id}", headers={"Authorization": f"Bearer {tok}"}, timeout=15.0)
            tier = "free"
            used = 0
            total = 0
            if r_det.get("ok"):
                try:
                    d2 = json.loads((r_det.get("body") or b"{}").decode("utf-8", errors="replace")).get("data") or {}
                    raw_t = str(d2.get("tier") or "standard").lower()
                    tier = "premium" if ("premium" in raw_t or "pro" in raw_t or "donor" in raw_t) else "free"
                    used = int((d2.get("statsCurrent") or {}).get("storage") or 0)
                except Exception:
                    pass
            caps["direct_link"] = (tier == "premium")
            detail = f"Gofile {tier.title()} account verified (id: {acct_id[:8]}…)."
            self._store_probe(hid, tier, True, caps, detail, used=used, total=total)
            return {"ok": True, "host_id": hid, "tier": tier, "connected": True, "capabilities": caps, "detail": detail}

        if hid == "s3":
            ep = str(creds.get("endpoint_url") or "").strip()
            bucket = str(creds.get("bucket") or "").strip()
            ak = str(creds.get("access_key_id") or "").strip()
            sk = str(creds.get("secret_access_key") or "").strip()
            allow_lan = bool(creds.get("allow_private_lan", False))
            if not (ep and bucket and ak and sk):
                return {"ok": False, "host_id": hid, "error": "S3 requires endpoint_url, bucket, access_key_id, and secret_access_key."}
            ok_u, u_err = security.is_safe_public_url(ep, allow_private_lan=allow_lan)
            if not ok_u:
                return {"ok": False, "host_id": hid, "error": u_err}
            url, hdrs = sign_s3_v4_request(
                method="GET",
                endpoint_url=ep,
                bucket=bucket,
                query_params={"list-type": "2", "max-keys": "1"},
                region=str(creds.get("region") or "auto"),
                access_key_id=ak,
                secret_access_key=sk,
            )
            res = self._http("GET", url, headers=hdrs, timeout=15.0, allow_private_lan=allow_lan)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "S3 bucket probe failed."}
            detail = f"S3 bucket '{bucket}' reachable (SigV4 verified)."
            self._store_probe(hid, "own_cloud", True, caps, detail)
            return {"ok": True, "host_id": hid, "tier": "own_cloud", "connected": True, "capabilities": caps, "detail": detail}

        if hid == "webdav":
            ep = str(creds.get("endpoint_url") or "").strip()
            user = str(creds.get("username") or "").strip()
            pw = str(creds.get("password") or "").strip()
            allow_lan = bool(creds.get("allow_private_lan", False))
            if not ep:
                return {"ok": False, "host_id": hid, "error": "WebDAV requires endpoint_url."}
            ok_u, u_err = security.is_safe_public_url(ep, allow_private_lan=allow_lan)
            if not ok_u:
                return {"ok": False, "host_id": hid, "error": u_err}
            hdrs = {"Depth": "0"}
            if user or pw:
                hdrs["Authorization"] = "Basic " + base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")
            res = self._http("PROPFIND", ep, headers=hdrs, timeout=15.0, allow_private_lan=allow_lan)
            if not res.get("ok") and res.get("status") not in (200, 207):
                return {"ok": False, "host_id": hid, "error": res.get("error") or f"WebDAV probe HTTP {res.get('status')}"}
            detail = f"WebDAV endpoint verified (HTTP {res.get('status', 207)})."
            self._store_probe(hid, "own_cloud", True, caps, detail)
            return {"ok": True, "host_id": hid, "tier": "own_cloud", "connected": True, "capabilities": caps, "detail": detail}

        # Standard token/guest hosts
        has_creds = any(bool(str(creds.get(k) or "").strip()) for k in spec["credential_fields"] if k != "allow_private_lan")
        tier = "account" if has_creds else ("guest" if spec["guest_supported"] else "unconfigured")
        detail = f"{spec['name']} ready ({tier})."
        self._store_probe(hid, tier, has_creds, caps, detail)
        return {"ok": has_creds or spec["guest_supported"], "host_id": hid, "tier": tier, "connected": has_creds, "capabilities": caps, "detail": detail}

    # --- Upload / Share Online ---
    def upload_file(
        self,
        local_path: Path,
        *,
        host_id: str = "auto",
        expire: str = "24h",
        password: str = "",
        guest: bool = False,
        remote_folder: str = "",
        progress_cb: Optional[Callable[[int, int], None]] = None,
        cancel_ev: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        fp = Path(local_path).resolve()
        if not fp.is_file():
            return {"ok": False, "error": f"File not found: {fp.name}"}

        # Hard Secret & Outbound Vault Denylist (NEVER allow leaking secrets/DBs!)
        blocked, b_reason = policy.is_secret_path(str(fp), outbound=True)
        if blocked:
            return {"ok": False, "blocked": True, "error": b_reason}

        fsize = fp.stat().st_size
        hid = normalize_host_id(host_id or "auto")
        if hid == "auto":
            picked, pick_msg = self.pick_best_host_for_file(fsize, expire=expire, guest=guest)
            if not picked:
                return {"ok": False, "error": pick_msg}
            hid = picked

        if hid not in HOST_CATALOG:
            return {"ok": False, "error": f"Unknown file host '{host_id}'."}
        spec = HOST_CATALOG[hid]
        creds = {} if guest else self.get_host_credentials(hid, masked=False)
        has_creds = any(bool(str(creds.get(k) or "").strip()) for k in spec["credential_fields"] if k != "allow_private_lan")
        if not has_creds and not spec["guest_supported"]:
            return {"ok": False, "error": f"{spec['name']} requires account credentials in Settings -> Integrations."}

        max_b = spec["max_file_bytes"] if has_creds else spec["guest_max_bytes"]
        if max_b > 0 and fsize > max_b:
            return {"ok": False, "error": f"File '{fp.name}' ({round(fsize / _MB, 1)} MB) exceeds {spec['name']} limit ({round(max_b / _MB, 1)} MB)."}

        if cancel_ev is not None and cancel_ev.is_set():
            return {"ok": False, "cancelled": True, "error": "Upload cancelled before start."}

        share_url = ""
        direct_url = ""
        remote_id = ""
        folder_id = str(remote_folder or "")
        delete_token = ""
        tier = "account" if has_creds else "guest"

        if hid == "gofile":
            hdrs = {"Authorization": f"Bearer {creds['api_token']}"} if creds.get("api_token") else {}
            form = {"folderId": folder_id} if folder_id else {}
            res = self._http("POST", "https://upload.gofile.io/uploadfile", headers=hdrs, file_path=fp, multipart_field="file", form_fields=form, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "Gofile upload failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            data = j.get("data") or {}
            share_url = str(data.get("downloadPage") or "")
            remote_id = str(data.get("id") or data.get("fileId") or "")
            folder_id = str(data.get("parentFolder") or folder_id)
            delete_token = str(data.get("guestToken") or "")

        elif hid == "litterbox":
            exp_val = expire if expire in ("1h", "12h", "24h", "72h") else "24h"
            res = self._http("POST", "https://litterbox.catbox.moe/resources/internals/api.php", file_path=fp, multipart_field="fileToUpload", form_fields={"reqtype": "fileupload", "time": exp_val}, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "Litterbox upload failed."}
            share_url = (res.get("body") or b"").decode("utf-8", errors="replace").strip()
            direct_url = share_url
            remote_id = share_url.rstrip("/").split("/")[-1]

        elif hid == "catbox":
            form = {"reqtype": "fileupload"}
            if creds.get("userhash"):
                form["userhash"] = str(creds["userhash"])
            res = self._http("POST", "https://catbox.moe/user/api.php", file_path=fp, multipart_field="fileToUpload", form_fields=form, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "Catbox upload failed."}
            share_url = (res.get("body") or b"").decode("utf-8", errors="replace").strip()
            direct_url = share_url
            remote_id = share_url.rstrip("/").split("/")[-1]

        elif hid == "tmpfiles":
            res = self._http("POST", "https://tmpfiles.org/api/v1/upload", file_path=fp, multipart_field="file", timeout=120.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "tmpfiles upload failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            share_url = str(((j.get("data") or {}).get("url")) or "")
            direct_url = share_url.replace("tmpfiles.org/", "tmpfiles.org/dl/") if share_url else ""
            remote_id = share_url.rstrip("/").split("/")[-1]

        elif hid == "pixeldrain":
            hdrs = {}
            if creds.get("api_key"):
                hdrs["Authorization"] = "Basic " + base64.b64encode(f":{creds['api_key']}".encode("utf-8")).decode("ascii")
            put_url = f"https://pixeldrain.com/api/file/{urllib.parse.quote(fp.name)}"
            res = self._http("PUT", put_url, headers=hdrs, file_path=fp, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "Pixeldrain upload failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            remote_id = str(j.get("id") or "")
            share_url = f"https://pixeldrain.com/u/{remote_id}" if remote_id else ""
            direct_url = f"https://pixeldrain.com/api/file/{remote_id}" if remote_id else ""

        elif hid == "filebin":
            bin_id = folder_id or f"avs-{secrets.token_hex(6)}"
            put_url = f"https://filebin.net/{urllib.parse.quote(bin_id)}/{urllib.parse.quote(fp.name)}"
            res = self._http("POST", put_url, headers={"Accept": "application/json"}, file_path=fp, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "Filebin upload failed."}
            folder_id = bin_id
            remote_id = f"{bin_id}/{fp.name}"
            share_url = f"https://filebin.net/{bin_id}"
            direct_url = put_url

        elif hid == "buzzheavier":
            hdrs = {"Authorization": f"Bearer {creds['account_id']}"} if creds.get("account_id") else {}
            put_url = f"https://w.buzzheavier.com/{urllib.parse.quote(fp.name)}"
            res = self._http("PUT", put_url, headers=hdrs, file_path=fp, timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "BuzzHeavier upload failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            remote_id = str(((j.get("data") or {}).get("id")) or j.get("id") or "")
            share_url = f"https://buzzheavier.com/{remote_id}" if remote_id else ""

        elif hid == "storage_to":
            res = self._http("POST", "https://storage.to/api/upload", file_path=fp, multipart_field="file", timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "storage.to upload failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            share_url = str(j.get("url") or (j.get("data") or {}).get("url") or "")
            remote_id = str(j.get("id") or (j.get("data") or {}).get("id") or "")

        elif hid == "1fichier":
            hdrs = {"Authorization": f"Bearer {creds.get('api_key', '')}"}
            res = self._http("POST", "https://api.1fichier.com/v1/upload/get_upload_server.cgi", headers=hdrs, body=b"{}", timeout=20.0)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "1Fichier upload server lookup failed."}
            srv_j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            up_host = str(srv_j.get("url") or "up.1fichier.com").strip()
            up_id = str(srv_j.get("id") or secrets.token_hex(4))
            up_res = self._http("POST", f"https://{up_host}/upload.cgi?id={up_id}", headers=hdrs, file_path=fp, multipart_field="file[]", timeout=180.0, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not up_res.get("ok"):
                return {"ok": False, "host_id": hid, "error": up_res.get("error") or "1Fichier upload failed."}
            j2 = json.loads((up_res.get("body") or b"{}").decode("utf-8", errors="replace"))
            share_url = str(j2.get("url") or "")
            remote_id = str(j2.get("id") or up_id)

        elif hid == "s3":
            ep = str(creds.get("endpoint_url") or "").strip()
            bucket = str(creds.get("bucket") or "").strip()
            ak = str(creds.get("access_key_id") or "").strip()
            sk = str(creds.get("secret_access_key") or "").strip()
            allow_lan = bool(creds.get("allow_private_lan", False))
            obj_key = f"{folder_id.strip('/')}/{fp.name}".lstrip("/") if folder_id else fp.name
            ctype = mimetypes.guess_type(fp.name)[0] or "application/octet-stream"
            url, hdrs = sign_s3_v4_request(
                method="PUT",
                endpoint_url=ep,
                bucket=bucket,
                key=obj_key,
                region=str(creds.get("region") or "auto"),
                access_key_id=ak,
                secret_access_key=sk,
                extra_headers={"content-type": ctype},
            )
            res = self._http("PUT", url, headers=hdrs, file_path=fp, timeout=180.0, allow_private_lan=allow_lan, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok"):
                return {"ok": False, "host_id": hid, "error": res.get("error") or "S3 upload failed."}
            pub_base = str(creds.get("public_base_url") or "").strip().rstrip("/")
            share_url = f"{pub_base}/{urllib.parse.quote(obj_key)}" if pub_base else url
            direct_url = share_url
            remote_id = obj_key
            tier = "own_cloud"

        elif hid == "webdav":
            ep = str(creds.get("endpoint_url") or "").strip().rstrip("/")
            user = str(creds.get("username") or "").strip()
            pw = str(creds.get("password") or "").strip()
            allow_lan = bool(creds.get("allow_private_lan", False))
            sub = f"{folder_id.strip('/')}/{fp.name}".lstrip("/") if folder_id else fp.name
            put_url = f"{ep}/{urllib.parse.quote(sub)}"
            hdrs = {}
            if user or pw:
                hdrs["Authorization"] = "Basic " + base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode("ascii")
            res = self._http("PUT", put_url, headers=hdrs, file_path=fp, timeout=180.0, allow_private_lan=allow_lan, progress_cb=progress_cb, cancel_ev=cancel_ev)
            if not res.get("ok") and res.get("status") not in (200, 201, 204):
                return {"ok": False, "host_id": hid, "error": res.get("error") or f"WebDAV PUT HTTP {res.get('status')}"}
            share_url = put_url
            direct_url = put_url
            remote_id = sub
            tier = "own_cloud"

        if callable(progress_cb):
            progress_cb(fsize, fsize)

        drop_id = f"drop_{int(time.time())}_{secrets.token_hex(4)}"
        exp_sec = parse_expire_seconds(expire or spec["default_expire"])
        expires_at = (time.time() + exp_sec) if exp_sec else None
        if delete_token:
            self._save_drop_token(drop_id, delete_token)

        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """INSERT INTO active_drops
                   (drop_id, host_id, file_name, file_size, local_path, share_url, direct_url, remote_id, folder_id, tier, expires_at, created_at, status, has_delete_token, metadata_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
                (
                    drop_id,
                    hid,
                    fp.name,
                    int(fsize),
                    str(fp),
                    share_url,
                    direct_url,
                    remote_id,
                    folder_id,
                    tier,
                    expires_at,
                    time.time(),
                    1 if (delete_token or has_creds) else 0,
                    json.dumps({"expire": expire, "password_protected": bool(password)}),
                ),
            )
        return {
            "ok": True,
            "drop_id": drop_id,
            "host_id": hid,
            "host_name": spec["name"],
            "file_name": fp.name,
            "file_size": int(fsize),
            "share_url": share_url,
            "direct_url": direct_url,
            "remote_id": remote_id,
            "folder_id": folder_id,
            "tier": tier,
            "expires_at": expires_at,
            "summary": f"Shared '{fp.name}' via {spec['name']} ({tier}): {share_url}",
        }

    # --- Active Drops Ledger ---
    def list_drops(self, *, status: str = "active", limit: int = 100) -> List[Dict[str, Any]]:
        now = time.time()
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE active_drops SET status = 'expired' WHERE status = 'active' AND expires_at IS NOT NULL AND expires_at < ?",
                (now,),
            )
            if status and status != "all":
                rows = conn.execute(
                    "SELECT * FROM active_drops WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, max(1, min(500, int(limit or 100)))),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM active_drops ORDER BY created_at DESC LIMIT ?",
                    (max(1, min(500, int(limit or 100)))),
                ).fetchall()
        out: List[Dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            exp = d.get("expires_at")
            d["seconds_remaining"] = max(0, int(exp - now)) if exp else None
            out.append(d)
        return out

    def delete_drop(self, drop_id: str, *, remote: bool = True) -> Dict[str, Any]:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            row = conn.execute("SELECT * FROM active_drops WHERE drop_id = ?", (drop_id,)).fetchone()
        if not row:
            return {"ok": False, "error": f"Drop '{drop_id}' not found."}
        d = dict(row)
        hid = str(d["host_id"])
        remote_deleted = False
        remote_note = ""

        if remote and d.get("remote_id"):
            creds = self.get_host_credentials(hid, masked=False)
            dtok = self._get_drop_token(drop_id)
            if hid == "gofile" and (creds.get("api_token") or dtok):
                tok = str(creds.get("api_token") or dtok)
                res = self._http("DELETE", "https://api.gofile.io/contents", headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}, body=json.dumps({"contentsId": d["remote_id"]}).encode("utf-8"), timeout=20.0)
                remote_deleted = bool(res.get("ok"))
                remote_note = res.get("error") or ""
            elif hid == "pixeldrain" and creds.get("api_key"):
                hdrs = {"Authorization": "Basic " + base64.b64encode(f":{creds['api_key']}".encode("utf-8")).decode("ascii")}
                res = self._http("DELETE", f"https://pixeldrain.com/api/file/{d['remote_id']}", headers=hdrs, timeout=20.0)
                remote_deleted = bool(res.get("ok"))
            elif hid == "s3" and creds.get("endpoint_url"):
                url, hdrs = sign_s3_v4_request(
                    method="DELETE",
                    endpoint_url=str(creds["endpoint_url"]),
                    bucket=str(creds.get("bucket") or ""),
                    key=str(d["remote_id"]),
                    region=str(creds.get("region") or "auto"),
                    access_key_id=str(creds.get("access_key_id") or ""),
                    secret_access_key=str(creds.get("secret_access_key") or ""),
                )
                res = self._http("DELETE", url, headers=hdrs, timeout=20.0, allow_private_lan=bool(creds.get("allow_private_lan", False)))
                remote_deleted = bool(res.get("ok"))
            elif hid == "webdav" and creds.get("endpoint_url"):
                ep = str(creds["endpoint_url"]).rstrip("/")
                hdrs = {}
                if creds.get("username") or creds.get("password"):
                    hdrs["Authorization"] = "Basic " + base64.b64encode(f"{creds.get('username','')}:{creds.get('password','')}".encode("utf-8")).decode("ascii")
                res = self._http("DELETE", f"{ep}/{urllib.parse.quote(str(d['remote_id']))}", headers=hdrs, timeout=20.0, allow_private_lan=bool(creds.get("allow_private_lan", False)))
                remote_deleted = bool(res.get("ok") or res.get("status") in (200, 204))

        self._delete_drop_token(drop_id)
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute("UPDATE active_drops SET status = 'deleted', has_delete_token = 0 WHERE drop_id = ?", (drop_id,))
        return {"ok": True, "drop_id": drop_id, "host_id": hid, "remote_deleted": remote_deleted, "note": remote_note}

    # --- 2-Way Remote Mount Browsing & Atomic .part Downloads ---
    def list_mounts(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            for r in conn.execute("SELECT * FROM remote_mounts WHERE enabled = 1 ORDER BY label ASC").fetchall():
                d = dict(r)
                spec = HOST_CATALOG.get(d["host_id"], {})
                d["icon"] = spec.get("icon", "🌐")
                d["capabilities"] = dict(spec.get("capabilities") or {})
                out.append(d)
        return out

    def browse_mount(self, host_id: str, folder_id: str = "", query: str = "") -> Dict[str, Any]:
        hid = normalize_host_id(host_id)
        if hid not in HOST_CATALOG:
            return {"ok": False, "error": f"Unknown host '{host_id}'."}
        creds = self.get_host_credentials(hid, masked=False)
        items: List[Dict[str, Any]] = []

        if hid == "s3":
            ep = str(creds.get("endpoint_url") or "").strip()
            bucket = str(creds.get("bucket") or "").strip()
            if not (ep and bucket):
                return {"ok": False, "error": "S3 mount is not configured."}
            qparams = {"list-type": "2", "delimiter": "/"}
            if folder_id:
                qparams["prefix"] = folder_id.rstrip("/") + "/"
            url, hdrs = sign_s3_v4_request(
                method="GET",
                endpoint_url=ep,
                bucket=bucket,
                query_params=qparams,
                region=str(creds.get("region") or "auto"),
                access_key_id=str(creds.get("access_key_id") or ""),
                secret_access_key=str(creds.get("secret_access_key") or ""),
            )
            res = self._http("GET", url, headers=hdrs, timeout=20.0, allow_private_lan=bool(creds.get("allow_private_lan", False)))
            if not res.get("ok"):
                return {"ok": False, "error": res.get("error") or "S3 browse failed."}
            items = parse_s3_list_xml((res.get("body") or b"").decode("utf-8", errors="replace"))

        elif hid == "webdav":
            ep = str(creds.get("endpoint_url") or "").strip().rstrip("/")
            if not ep:
                return {"ok": False, "error": "WebDAV mount is not configured."}
            sub = str(folder_id or creds.get("root_path") or "").strip("/")
            target_url = f"{ep}/{urllib.parse.quote(sub)}" if sub else ep
            hdrs = {"Depth": "1"}
            if creds.get("username") or creds.get("password"):
                hdrs["Authorization"] = "Basic " + base64.b64encode(f"{creds.get('username','')}:{creds.get('password','')}".encode("utf-8")).decode("ascii")
            res = self._http("PROPFIND", target_url, headers=hdrs, timeout=20.0, allow_private_lan=bool(creds.get("allow_private_lan", False)))
            if not res.get("ok") and res.get("status") not in (200, 207):
                return {"ok": False, "error": res.get("error") or "WebDAV PROPFIND failed."}
            items = parse_webdav_propfind_xml((res.get("body") or b"").decode("utf-8", errors="replace"), urllib.parse.urlparse(target_url).path)

        elif hid == "gofile":
            tok = str(creds.get("api_token") or "").strip()
            if not tok or not folder_id:
                return {"ok": True, "host_id": hid, "folder_id": folder_id, "items": [], "note": "Provide folder_id and Gofile token to browse remote contents."}
            res = self._http("GET", f"https://api.gofile.io/contents/{urllib.parse.quote(folder_id)}", headers={"Authorization": f"Bearer {tok}"}, timeout=20.0)
            if not res.get("ok"):
                return {"ok": False, "error": res.get("error") or "Gofile browse failed."}
            j = json.loads((res.get("body") or b"{}").decode("utf-8", errors="replace"))
            children = ((j.get("data") or {}).get("children") or {})
            for cid, cval in (children.items() if isinstance(children, dict) else []):
                items.append({
                    "id": str(cval.get("id") or cid),
                    "name": str(cval.get("name") or cid),
                    "is_dir": str(cval.get("type") or "") == "folder",
                    "size": int(cval.get("size") or 0),
                    "modified": str(cval.get("modTime") or ""),
                })
        else:
            # Fallback to locally tracked drops for that host
            for dr in self.list_drops(status="active", limit=100):
                if dr["host_id"] == hid:
                    items.append({
                        "id": dr["remote_id"] or dr["drop_id"],
                        "name": dr["file_name"],
                        "is_dir": False,
                        "size": int(dr["file_size"] or 0),
                        "share_url": dr["share_url"],
                    })

        if query:
            ql = str(query).strip().lower()
            items = [it for it in items if ql in str(it.get("name") or "").lower()]
        return {"ok": True, "host_id": hid, "folder_id": folder_id, "count": len(items), "items": items}

    def download_to_local(
        self,
        url: str,
        dest_path: Path,
        *,
        host_id: str = "",
        allow_private_lan: bool = False,
        headers: Optional[Dict[str, str]] = None,
        progress_cb: Optional[Callable[[int, int], None]] = None,
        cancel_ev: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        """Streams a remote file to `<dest>.part` and atomically renames on completion (SSRF-guarded)."""
        dest = Path(dest_path).resolve()
        blocked, b_reason = policy.is_secret_path(str(dest), outbound=False)
        if blocked:
            return {"ok": False, "blocked": True, "error": f"Refusing download overwrite on protected file: {b_reason}"}
        if dest.name.lower() in CORE_PROTECTED_NAMES:
            return {"ok": False, "blocked": True, "error": f"Refusing download overwrite on protected core file '{dest.name}'."}
        try:
            rel_parts = [pt.lower() for pt in dest.relative_to(self.base_dir.resolve()).parts]
            if not rel_parts or len(rel_parts) < 2 or rel_parts[0] in CORE_PROTECTED_DIRS or rel_parts[0] not in ALLOWED_PULL_ROOTS:
                return {"ok": False, "blocked": True, "error": f"Refusing download outside allowed data vaults ({', '.join(ALLOWED_PULL_ROOTS)})."}
        except ValueError:
            return {"ok": False, "blocked": True, "error": "Refusing download outside AVS workspace directory."}

        ok_u, u_err = security.is_safe_public_url(url, allow_private_lan=allow_private_lan)
        if not ok_u:
            return {"ok": False, "error": u_err}

        req_hdrs = dict(headers or {})
        if host_id:
            hid = normalize_host_id(host_id)
            creds = self.get_host_credentials(hid, masked=False)
            if hid == "webdav" and (creds.get("username") or creds.get("password")) and "Authorization" not in req_hdrs:
                req_hdrs["Authorization"] = "Basic " + base64.b64encode(f"{creds.get('username','')}:{creds.get('password','')}".encode("utf-8")).decode("ascii")
            elif hid == "gofile" and creds.get("api_token") and "Authorization" not in req_hdrs:
                req_hdrs["Authorization"] = f"Bearer {creds['api_token']}"

        res = self._http(
            "GET",
            url,
            headers=req_hdrs,
            timeout=300.0,
            allow_private_lan=allow_private_lan,
            stream_to_path=dest,
            progress_cb=progress_cb,
            cancel_ev=cancel_ev,
        )
        if res.get("cancelled"):
            return {"ok": False, "cancelled": True, "error": res.get("error") or "Download cancelled."}
        if not res.get("ok"):
            return {"ok": False, "error": res.get("error") or "Remote download failed."}
        size_out = dest.stat().st_size if dest.exists() else int(res.get("bytes_written") or 0)
        return {"ok": True, "path": str(dest), "file_name": dest.name, "bytes_written": size_out}


def run_self_test() -> str:
    with tempfile.TemporaryDirectory(prefix="avs_file_hosts_test_") as td:
        root = Path(td)
        vault_store: Dict[str, Any] = {}

        def _mock_http(method: str, url: str, **kw: Any) -> Dict[str, Any]:
            # Enforce SSRF inside mock too just like real transport
            ok_u, u_err = security.is_safe_public_url(url, allow_private_lan=bool(kw.get("allow_private_lan", False)))
            if not ok_u:
                return {"ok": False, "status": 0, "error": u_err, "body": b"", "headers": {}}
            if "litterbox.catbox.moe" in url:
                return {"ok": True, "status": 200, "body": b"https://litter.catbox.moe/demo42.txt", "headers": {}}
            if "upload.gofile.io" in url:
                return {
                    "ok": True,
                    "status": 200,
                    "body": json.dumps({"status": "ok", "data": {"downloadPage": "https://gofile.io/d/abc123", "id": "gf_f1", "parentFolder": "gf_dir1", "guestToken": "gtok_secret_99"}}).encode("utf-8"),
                    "headers": {},
                }
            if "api.gofile.io/contents" in url and method.upper() == "DELETE":
                return {"ok": True, "status": 200, "body": b'{"status":"ok"}', "headers": {}}
            if kw.get("stream_to_path") is not None:
                dest_p: Path = kw["stream_to_path"]
                part_p = dest_p.with_name(dest_p.name + ".part")
                part_p.parent.mkdir(parents=True, exist_ok=True)
                cancel_ev = kw.get("cancel_ev")
                if cancel_ev is not None and cancel_ev.is_set():
                    part_p.unlink(missing_ok=True)
                    return {"ok": False, "cancelled": True, "error": "Cancelled"}
                payload = b"AVS_STREAM_OK_" * 100
                part_p.write_bytes(payload)
                if callable(kw.get("progress_cb")):
                    kw["progress_cb"](len(payload), len(payload))
                os.replace(part_p, dest_p)
                return {"ok": True, "status": 200, "bytes_written": len(payload), "body": b"", "headers": {}}
            return {"ok": True, "status": 200, "body": b"{}", "headers": {}}

        mgr = FileHostsManager(
            root,
            api_vault_loader=lambda: dict(vault_store),
            api_vault_saver=lambda d: vault_store.update(d),
            http_transport=_mock_http,
        )

        # 1. Size-aware capability gating & smart picker
        picked_500, _ = mgr.pick_best_host_for_file(500 * _MB, expire="24h", guest=True)
        assert picked_500 == "litterbox", picked_500
        picked_5g, _ = mgr.pick_best_host_for_file(5 * _GB, expire="24h", guest=True)
        assert picked_5g == "gofile", picked_5g

        # 2. Hard secret denylist blocks uploading api_keys_vault.json & .env
        sec_f = root / "api_keys_vault.json"
        sec_f.write_text('{"secret":"nope"}', encoding="utf-8")
        blk = mgr.upload_file(sec_f, host_id="gofile", guest=True)
        assert not blk["ok"] and blk.get("blocked") is True

        # 3. SSRF blocks metadata/loopback S3 endpoints even with allow_private_lan=True
        bad_s3 = mgr.save_host_credentials("s3", {"endpoint_url": "http://169.254.169.254/latest", "bucket": "b", "allow_private_lan": True})
        assert not bad_s3["ok"]
        ok_lan_s3 = mgr.save_host_credentials("s3", {"endpoint_url": "http://192.168.1.50:9000", "bucket": "avs", "access_key_id": "AKIA_DEMO", "secret_access_key": "SECRET_DEMO_1234", "allow_private_lan": True})
        assert ok_lan_s3["ok"] and "SECRET_DEMO" not in json.dumps(ok_lan_s3["credentials"])

        # 4. AWS SigV4 deterministic signing + XML parsers
        s3_url, s3_hdrs = sign_s3_v4_request(
            method="GET",
            endpoint_url="https://example.r2.cloudflarestorage.com",
            bucket="mybucket",
            key="docs/hello world.txt",
            region="auto",
            access_key_id="AKIA123",
            secret_access_key="SECRET456",
            amz_dt=datetime.datetime(2026, 12, 5, 12, 0, 0, tzinfo=datetime.timezone.utc),
        )
        assert "AWS4-HMAC-SHA256 Credential=AKIA123/20261205/auto/s3/aws4_request" in s3_hdrs["Authorization"]
        assert "hello%20world.txt" in s3_url
        s3_items = parse_s3_list_xml("<ListBucketResult><CommonPrefixes><Prefix>photos/</Prefix></CommonPrefixes><Contents><Key>a.txt</Key><Size>12</Size></Contents></ListBucketResult>")
        assert len(s3_items) == 2 and s3_items[0]["is_dir"] is True and s3_items[1]["size"] == 12
        dav_items = parse_webdav_propfind_xml('<d:multistatus xmlns:d="DAV:"><d:response><d:href>/dav/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop></d:propstat></d:response><d:response><d:href>/dav/report.pdf</d:href><d:propstat><d:prop><d:getcontentlength>4096</d:getcontentlength></d:prop></d:propstat></d:response></d:multistatus>', "/dav/")
        assert len(dav_items) == 1 and dav_items[0]["name"] == "report.pdf" and dav_items[0]["size"] == 4096

        # 5. Mocked Gofile upload -> Active Drops ledger -> zero plaintext token in DB -> remote delete
        demo_f = root / "hello.txt"
        demo_f.write_text("Hello ArVOS Cloud!", encoding="utf-8")
        up = mgr.upload_file(demo_f, host_id="gofile", guest=True)
        assert up["ok"] and up["share_url"] == "https://gofile.io/d/abc123"
        assert "gtok_secret_99" not in (root / DB_REL_PATH).read_bytes().decode("latin-1")
        drops = mgr.list_drops(status="active")
        assert len(drops) == 1 and drops[0]["drop_id"] == up["drop_id"]
        rm = mgr.delete_drop(up["drop_id"], remote=True)
        assert rm["ok"] and rm["remote_deleted"] is True
        assert len(mgr.list_drops(status="active")) == 0

        # 6. Atomic .part streaming download + cancel cleanup
        dl_dest = root / "vault_files" / "pulled.bin"
        dl = mgr.download_to_local("https://example.org/file.bin", dl_dest)
        assert dl["ok"] and dl_dest.is_file() and not dl_dest.with_name("pulled.bin.part").exists()
        ev = threading.Event()
        ev.set()
        dl_c = mgr.download_to_local("https://example.org/file.bin", root / "vault_files" / "aborted.bin", cancel_ev=ev)
        assert not dl_c["ok"] and dl_c.get("cancelled") is True
        dl_blk = mgr.download_to_local("https://example.org/pwn.py", root / "assistant_server.py")
        assert not dl_blk["ok"] and dl_blk.get("blocked") is True

    return "FILE_HOSTS_SELFTEST_OK"
