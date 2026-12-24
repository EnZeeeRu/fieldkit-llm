"""
custom_tools/ftp_drop.py — Optional FieldOS Plugin Recipe: On-Demand LAN FTP Drop for Legacy Devices.
Stays completely OFF (0 sockets, 0% CPU) until explicitly started. Requires optional `pyftpdlib`.
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Dict

from fieldkit.tool_sdk import fieldkit_tool, get_toolbox

PLUGIN_META = {
    "title": "LAN FTP Media Drop (Optional)",
    "codename": "Courier",
    "tag": "courier",
    "version": "1.0.0",
    "author": "Fieldkit LLM",
    "icon": "📡",
    "category": "media",
    "description": "Optional on-demand FTP drop server pointed at dlna_media/ for FileZilla or legacy TV boxes.",
    "ai_instructions": "Check status first with ftp_drop_status before starting. Only call ftp_drop_control with action='start' or 'stop' when the user explicitly requests changing the LAN FTP server.",
    "examples": ["toolbox.call_tool('ftp_drop_status', {})", "toolbox.call_tool('ftp_drop_control', {'action': 'start'})"],
}

CONFIG_SCHEMA = [
    {"key": "port", "type": "number", "label": "FTP Control Port", "min": 1024, "max": 65535, "default": 2121},
    {"key": "target_folder", "type": "text", "label": "Relative Target Folder", "default": "dlna_media"},
    {"key": "username", "type": "text", "label": "FTP Username", "default": "avs"},
    {"key": "password", "type": "secret", "label": "FTP Password (stored securely in BYOK Vault)", "default": ""},
    {"key": "read_only", "type": "toggle", "label": "Read-Only Mode", "default": False},
]

_STATE: Dict[str, Any] = {"server": None, "thread": None, "port": 2121, "folder": "dlna_media"}


@fieldkit_tool(name="ftp_drop_status", description="Check whether the optional LAN FTP media drop server is running.", trust_tier="safe_auto", category="media", timeout=10, tag="courier_status")
def ftp_drop_status() -> Dict[str, Any]:
    running = bool(_STATE.get("server") is not None and _STATE.get("thread") and _STATE["thread"].is_alive())
    return {"ok": True, "running": running, "port": _STATE.get("port", 2121), "folder": _STATE.get("folder", "dlna_media"), "summary": f"FTP Drop is {'ON' if running else 'OFF'} (port {_STATE.get('port', 2121)})."}


@fieldkit_tool(name="ftp_drop_control", description="Start or stop the optional LAN FTP drop server (action='start', 'stop', or 'status').", trust_tier="full_pc", aliases=("courier", "ftp_drop"), category="media", timeout=15, tag="courier")
def ftp_drop_control(action: str = "status", toolbox: Any = None, vault: Any = None) -> Dict[str, Any]:
    act = str(action or "status").strip().lower()
    if act == "status":
        return ftp_drop_status()
    if act == "stop":
        srv = _STATE.get("server")
        if srv is not None:
            try:
                srv.close_all()
            except Exception:
                pass
        _STATE["server"] = None
        return {"ok": True, "summary": "FTP drop stopped."}
    if act != "start":
        return {"ok": False, "error": "Use action='start', 'stop', or 'status'."}
    if ftp_drop_status()["running"]:
        return {"ok": True, "summary": f"FTP drop already running on port {_STATE['port']}."}
    v = toolbox or vault or get_toolbox()
    cfg = v.plugin_config("ftp_drop") if (v and hasattr(v, "plugin_config")) else {}
    password = str(cfg.get("password") or "").strip()
    if not password:
        return {"ok": False, "error": "Set an FTP Password in Settings -> Plugins -> LAN FTP Media Drop -> Configure first."}
    try:
        from pyftpdlib.authorizers import DummyAuthorizer
        from pyftpdlib.handlers import FTPHandler
        from pyftpdlib.servers import FTPServer
    except ImportError:
        return {"ok": False, "error": "Optional dependency 'pyftpdlib' is not installed. Run `/pip pyftpdlib` (or use built-in WebDAV!)."}
    base = Path(__file__).resolve().parent.parent
    folder = (base / str(cfg.get("target_folder") or "dlna_media")).resolve()
    if base not in folder.parents and folder != base:
        return {"ok": False, "error": "Target folder must stay inside the Fieldkit LLM directory."}
    folder.mkdir(parents=True, exist_ok=True)
    port = int(cfg.get("port") or 2121)
    auth = DummyAuthorizer()
    perms = "elr" if bool(cfg.get("read_only", False)) else "elradfmwMT"
    auth.add_user(str(cfg.get("username") or "avs"), password, str(folder), perm=perms)
    handler = FTPHandler
    handler.authorizer = auth
    handler.passive_ports = range(60000, 60020)
    srv = FTPServer(("0.0.0.0", port), handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    _STATE.update({"server": srv, "thread": th, "port": port, "folder": folder.name})
    return {"ok": True, "summary": f"FTP drop listening on port {port} -> {folder.name}/ (passive 60000-60019)"}


def self_test() -> str:
    st = ftp_drop_status()
    assert st.get("ok") is True and st.get("running") is False
    return "FTP_DROP_SELF_TEST_OK"
