"""
avs/security.py — Zero-Friction Localhost & Home-LAN Security Hardening (v7.15 Lamppost).
Protects high-privilege local endpoints without adding login friction for normal local/LAN use:
  1. Host Header Validation (blocks DNS Rebinding attacks from external web pages).
  2. Origin / Sec-Fetch-Site Validation (blocks cross-site CSRF from hostile browser tabs).
  3. Per-Boot 256-bit Session Token (auto-injected into Studio UI; required on browser-originated
     privileged POST/PUT/DELETE routes while keeping CLI/manager.py/API clients smooth).
  4. SSRF URL Guard (blocks external web fetches & mini-browser from probing 127.0.0.1 / private LAN / metadata IPs).
"""
from __future__ import annotations

import ipaddress
import re
import secrets
import socket
import urllib.parse
from typing import Optional, Tuple

BOOT_SESSION_TOKEN = secrets.token_urlsafe(32)

PRIVILEGED_PATH_PREFIXES = (
    "/workbench/",
    "/api/terminal/",
    "/osworld/",
    "/api/ota/update",
    "/api/ota/full_download",
    "/api/system/restart",
    "/system/shutdown",
    "/config/update",
    "/manage_package",
    "/self_heal/",
    "/code/run_sandbox",
    "/api/cloud_files/delete",
    "/api/cloud_files/rename",
    "/api/cloud_files/roots/",
    "/api/dlna/toggle",
    "/api_vault/",
    "/workspace/import",
    "/api/cloud_files/set_as_asset",
    "/api/cloud_files/reveal",
    "/api/cloud_files/save_text",
    "/api/web_search/download_media",
    "/api/system/launch_app_window",
    "/api/system/download_portable_chromium",
    "/api/projects/",
    "/api/system/window_transparency",
    "/api/system/install_pywebview",
    "/api/models/mode_pins",
    "/api/models/preload_dual",
    "/api/file_hosts/",
    "/api/presets/",
    "/api/workspaces/",
    "/api/policy/",
)

SECURITY_RESPONSE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "SAMEORIGIN",
}


def is_private_or_loopback_ip(ip_str: str) -> bool:
    if not ip_str:
        return False
    clean = str(ip_str).strip().strip("[]").replace("::ffff:", "")
    if clean in ("localhost", "testclient"):
        return True
    try:
        obj = ipaddress.ip_address(clean)
        return bool(obj.is_loopback or obj.is_private or obj.is_link_local)
    except Exception:
        return False


def _extract_host_only(host_header: str) -> str:
    h = (host_header or "").strip().lower()
    if not h:
        return ""
    if h.startswith("["):
        m = re.match(r"^\[([^\]]+)\]", h)
        return m.group(1) if m else h
    return h.split(":", 1)[0]


def is_valid_host_header(host_header: str, lan_ip: str = "", extra_hosts: Optional[set] = None) -> bool:
    """Allows localhost, loopback, active LAN IP, RFC-1918 LAN IPs, and *.local mDNS — rejects external domains (DNS rebinding!)."""
    if not host_header:
        return True
    host = _extract_host_only(host_header)
    if host in ("localhost", "127.0.0.1", "::1", "testclient"):
        return True
    if lan_ip and host == lan_ip.strip().lower():
        return True
    if extra_hosts and host in extra_hosts:
        return True
    if host.endswith(".local"):
        return True
    return is_private_or_loopback_ip(host)


def is_valid_origin_header(origin_header: str, host_header: str, lan_ip: str = "") -> bool:
    """Blocks cross-site browser requests from external origins (e.g. https://evil.com -> http://127.0.0.1:8000)."""
    if not origin_header:
        return True
    orig = origin_header.strip().lower()
    if orig == "null":
        return False
    try:
        parsed = urllib.parse.urlparse(orig)
        orig_host = (parsed.hostname or "").lower()
    except Exception:
        return False
    if not orig_host:
        return False
    req_host = _extract_host_only(host_header)
    if orig_host == req_host:
        return True
    if orig_host in ("localhost", "127.0.0.1", "::1") and req_host in ("localhost", "127.0.0.1", "::1"):
        return True
    if lan_ip and orig_host == lan_ip.strip().lower():
        return True
    return False


def is_privileged_route(path: str, method: str = "POST") -> bool:
    if (method or "GET").upper() in ("GET", "HEAD", "OPTIONS"):
        return False
    p = (path or "").strip().lower()
    return any(p.startswith(pref) for pref in PRIVILEGED_PATH_PREFIXES)


def check_request_security(
    client_ip: str,
    method: str,
    path: str,
    host_header: str,
    origin_header: str = "",
    sec_fetch_site: str = "",
    avs_token_header: str = "",
    lan_ip: str = "",
) -> Tuple[bool, int, str]:
    """
    Unified request security gate:
      1. Client IP must be loopback or private LAN.
      2. Host header must be loopback/LAN (blocks DNS rebinding).
      3. Browser cross-site requests (Sec-Fetch-Site: cross-site or external Origin) are rejected.
      4. Browser-originated mutating calls to privileged routes must carry the per-boot X-AVS-Token.
    """
    if not is_private_or_loopback_ip(client_ip):
        return False, 403, "Restricted to Localhost & Home Wi-Fi LAN."

    if host_header and not is_valid_host_header(host_header, lan_ip=lan_ip):
        return False, 403, f"Blocked untrusted Host header '{host_header}' (DNS rebinding protection)."

    sfs = (sec_fetch_site or "").strip().lower()
    req_method = (method or "GET").upper()
    req_path = (path or "").strip().lower().rstrip("/")
    _is_oauth_get_cb = req_method == "GET" and req_path in (
        "/spotify_callback",
        "/api/mcp/oauth/callback",
        "/oauth/callback",
        "/oauth/cb",
    )
    if sfs == "cross-site" and not _is_oauth_get_cb:
        return False, 403, "Blocked cross-site browser request (CSRF protection)."

    if origin_header and not is_valid_origin_header(origin_header, host_header, lan_ip=lan_ip):
        return False, 403, f"Blocked cross-origin request from '{origin_header}'."

    # Browser-originated privileged mutations must present the auto-injected per-boot session token
    is_browser_req = bool(origin_header or sfs)
    if is_browser_req and is_privileged_route(path, method):
        if not secrets.compare_digest((avs_token_header or "").strip(), BOOT_SESSION_TOKEN):
            return False, 403, "Missing or invalid X-AVS-Token on privileged route (reload the Studio tab to refresh)."

    return True, 200, ""


def is_safe_public_url(url: str, *, allow_private_lan: bool = False) -> Tuple[bool, str]:
    """
    SSRF Guard: allows only public http/https targets by default.
    Even when `allow_private_lan=True` (for self-hosted NAS/WebDAV/MinIO), loopback
    (`127.0.0.0/8`, `::1`) and link-local / cloud metadata (`169.254.0.0/16`, `fe80::/10`)
    remain unconditionally blocked.
    """
    raw = (url or "").strip()
    if not raw:
        return False, "Empty URL."
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return False, "Malformed URL."
    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Unsupported URL scheme '{parsed.scheme}'."
    host = (parsed.hostname or "").strip().lower()
    if not host:
        return False, "Missing hostname."
    if host in ("localhost", "localhost.localdomain") or host.endswith(".internal"):
        return False, f"SSRF Guard: blocked internal host '{host}'."
    if not allow_private_lan and host.endswith(".local"):
        return False, f"SSRF Guard: blocked internal host '{host}'."

    def _ip_blocked(ip_obj) -> bool:
        # Unconditionally block loopback, link-local (incl. 169.254.169.254 metadata), multicast, unspecified
        if ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified:
            return True
        if allow_private_lan:
            return bool(ip_obj.is_reserved and not ip_obj.is_private)
        return bool(ip_obj.is_private or ip_obj.is_reserved)

    try:
        direct_ip = ipaddress.ip_address(host.strip("[]"))
        if _ip_blocked(direct_ip):
            return False, f"SSRF Guard: blocked non-public IP '{host}'."
        return True, ""
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for info in infos:
            addr = info[4][0]
            ip_obj = ipaddress.ip_address(addr)
            if _ip_blocked(ip_obj):
                return False, f"SSRF Guard: '{host}' resolved to blocked IP '{addr}'."
    except socket.gaierror:
        return True, ""
    except Exception:
        return True, ""

    return True, ""
