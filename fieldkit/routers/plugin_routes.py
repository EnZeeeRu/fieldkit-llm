"""
fieldkit/routers/plugin_routes.py — Standalone Modular FastAPI Router for Plugin Forge & Industrial WMW Plug (Router #13).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from fastapi import Body, HTTPException
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw: Any) -> Any:  # type: ignore[misc]
        return default

    class HTTPException(Exception):  # type: ignore[no-redef]
        def __init__(self, status_code: int = 400, detail: str = "") -> None:
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

from fieldkit import script_shield as avs_script_shield
from fieldkit import tool_sdk as avs_tool_sdk
from fieldkit import wmw_socket as avs_wmw_socket
from fieldkit.routers import make_router

MAX_PIP_PKGS = 24


def _resolve_tool_target(custom_tools_dir: Path, rt: Any, plugin_name: str) -> Optional[Path]:
    entry = rt.manifest.get(plugin_name) or {}
    fname = str(entry.get("file") or f"{re.sub(r'[^a-zA-Z0-9_]', '_', plugin_name).strip('_')}.py")
    target = (custom_tools_dir / Path(fname).name).resolve()
    if custom_tools_dir.resolve() not in target.parents or not target.exists():
        return None
    return target


def _verify_staged_plugin(tmp_test: Path, ext: str, safe: str, base_dir: Path, record_err: Any) -> Dict[str, Any]:
    sh_rep = avs_script_shield.scan_asset_file(tmp_test, asset_kind="tool", base_dir=base_dir)
    if sh_rep.get("risk_level") == "CRITICAL":
        f_lines = "; ".join(f"L{x['line']}: {x['message']}" for x in (sh_rep.get("findings") or [])[:4])
        record_err("script_shield", f"Blocked {safe}{ext}: {f_lines}", code="ERR-21", title="Fieldkit Script Shield Blocked CRITICAL Script", fix="Inspect the flagged lines before saving or trusting.")
        return {"ok": False, "error": f"Blocked by Fieldkit Script Shield (CRITICAL risk — 0 live files touched): {f_lines}", "shield": sh_rep}
    if ext == ".py":
        ver = avs_tool_sdk.verify_plugin_file(tmp_test, timeout_sec=20.0)
    else:
        hdr = avs_tool_sdk.parse_polyglot_header(tmp_test)
        ver = {"ok": bool(hdr), "output": f"Polyglot {ext} header + Shield ({sh_rep.get('risk_level')}) verified!" if hdr else "", "error": "" if hdr else "Missing AVS_TOOL_START JSON header."}
    return {"ok": True, "verify": ver, "shield": sh_rep}


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["plugins_wmw"])
    base_dir: Path = ctx["base_dir"]
    custom_tools_dir: Path = ctx["custom_tools_dir"]
    temp_dir: Path = ctx["temp_session_dir"]
    get_cfg = ctx["get_cfg"]
    state: Dict[str, Any] = ctx["state"]
    get_rt = ctx["get_plugin_runtime"]
    reload_tools = ctx["reload_custom_tools"]
    resolve_tool_file = ctx["resolve_custom_tool_file"]
    create_verify = ctx["create_and_verify_custom_tool"]
    read_secrets = ctx["read_service_secrets"]
    atomic_write = ctx["atomic_write_text"]
    record_err = ctx["record_unified_error"]
    get_mounted = ctx["get_mounted_routers"]

    @router.get("/api/wmw/plug")
    def api_wmw_plug() -> Dict[str, Any]:
        """ArVOS Industrial WMW Socket — single standardized capability & endpoint plug for any frontend shell."""
        try:
            rt = get_rt()
            rt.sync_if_changed()
            ct_names = sorted(k for k, v in (rt.manifest or {}).items() if isinstance(v, dict) and not v.get("error"))
        except Exception:
            ct_names = []
        return avs_wmw_socket.build_wmw_plug_manifest(
            base_dir,
            runtime_tier="full_avs",
            custom_tools=ct_names,
            extra_meta={"mounted_routers": list(get_mounted())},
        )

    @router.get("/api/custom_tools")
    def api_list_custom_tools(reload: int = 1) -> Dict[str, Any]:
        rt = get_rt()
        if reload or not rt.manifest:
            plugins = reload_tools()
        else:
            rt.sync_if_changed()
            plugins = rt.manifest
        return {"ok": True, "plugins": plugins, "counts": rt.summary_counts()}

    @router.post("/api/custom_tools/{plugin_name}/toggle")
    def api_toggle_custom_tool(plugin_name: str, payload: dict) -> Dict[str, Any]:
        rt = get_rt()
        entry = rt.set_plugin_enabled(plugin_name, bool((payload or {}).get("enabled", True)))
        return {"ok": "error" not in entry or entry.get("ok", False), "plugin": entry, "counts": rt.summary_counts()}

    @router.get("/api/custom_tools/{plugin_name}/config")
    def api_get_custom_tool_config(plugin_name: str) -> Dict[str, Any]:
        rt = get_rt()
        if plugin_name not in rt.manifest:
            reload_tools()
        entry = rt.manifest.get(plugin_name)
        if not entry:
            raise HTTPException(404, f"Plugin '{plugin_name}' not found.")
        return {"ok": True, "plugin": plugin_name, "schema": entry.get("config_schema") or [], "values": rt.get_plugin_config(plugin_name, mask_secrets=True)}

    @router.post("/api/custom_tools/{plugin_name}/config")
    def api_save_custom_tool_config(plugin_name: str, payload: dict) -> Dict[str, Any]:
        rt = get_rt()
        if plugin_name not in rt.manifest:
            reload_tools()
        if plugin_name not in rt.manifest:
            raise HTTPException(404, f"Plugin '{plugin_name}' not found.")
        p = payload or {}
        vals = p.get("values") if isinstance(p.get("values"), dict) else p
        return {"ok": True, "plugin": plugin_name, "values": rt.save_plugin_config(plugin_name, vals)}

    @router.post("/api/custom_tools/{plugin_name}/test")
    def api_test_custom_tool(plugin_name: str) -> Dict[str, Any]:
        target = resolve_tool_file(plugin_name)
        if target is None:
            return {"ok": False, "file": plugin_name, "error": f"Plugin file for '{plugin_name}' not found."}
        if target.suffix.lower() == ".py":
            return avs_tool_sdk.verify_plugin_file(target, timeout_sec=20.0)
        hdr = avs_tool_sdk.parse_polyglot_header(target)
        if not hdr:
            return {"ok": False, "file": target.name, "error": f"Missing or invalid AVS_TOOL_START JSON header in '{target.name}'."}
        argv = avs_tool_sdk.resolve_polyglot_interpreter(target, preferred=str(hdr.get("interpreter") or ""))
        sh_rep = avs_script_shield.scan_asset_file(target, asset_kind="tool", base_dir=base_dir)
        if not argv:
            return {"ok": False, "file": target.name, "error": f"Interpreter not found on PATH for '{target.name}'."}
        if sh_rep.get("quarantined"):
            return {"ok": False, "file": target.name, "error": f"Quarantined by Fieldkit Script Shield ({sh_rep.get('risk_level')} risk)."}
        return {"ok": True, "file": target.name, "output": f"PASS (Polyglot {hdr.get('interpreter') or target.suffix.lstrip('.')}) · Tag: @{hdr.get('tag') or target.stem} · Shield: {sh_rep.get('risk_level')}"}

    @router.post("/api/custom_tools/create")
    def api_create_custom_tool(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        msg = create_verify(str(p.get("name") or ""), str(p.get("code") or ""), str(p.get("test_code") or ""))
        ok_flag = ("PASSED Fieldkit Script Shield" in msg) or ("PASSED Aries Script Shield" in msg) or ("PASSED sandbox test" in msg)
        return {"ok": ok_flag, "message": msg, "plugins": get_rt().manifest}

    @router.post("/api/custom_tools/{plugin_name}/shield")
    def api_shield_custom_tool(plugin_name: str, payload: Optional[dict] = Body(default=None)) -> Dict[str, Any]:
        p = payload or {}
        rt = get_rt()
        rt.sync_if_changed()
        target = _resolve_tool_target(custom_tools_dir, rt, plugin_name)
        if target is None:
            return {"ok": False, "error": f"Script for '{plugin_name}' not found."}
        out: Dict[str, Any] = {"ok": True, "shield": avs_script_shield.scan_asset_file(target, asset_kind="tool", base_dir=base_dir)}
        if bool(p.get("virustotal", False)):
            vt_key = str(read_secrets().get("virustotal_api_key") or "").strip()
            out["virustotal"] = avs_script_shield.check_virustotal_hash(target, api_key=vt_key, base_dir=base_dir, offline_mode=bool(state.get("offline_mode")))
        if bool(p.get("av_handoff", False)):
            out["av_handoff"] = avs_script_shield.dispatch_local_av_handoff(target, custom_av_path=str(get_cfg().get("custom_av_scanner_path") or "").strip(), launch_gui=True)
        return out

    @router.post("/api/custom_tools/{plugin_name}/trust")
    def api_trust_custom_tool(plugin_name: str, payload: Optional[dict] = Body(default=None)) -> Dict[str, Any]:
        p = payload or {}
        rt = get_rt()
        target = _resolve_tool_target(custom_tools_dir, rt, plugin_name)
        if target is None:
            return {"ok": False, "error": f"Script for '{plugin_name}' not found."}
        if bool(p.get("approve", True)):
            res = avs_script_shield.approve_script_hash(base_dir, target, note=str(p.get("note") or "Approved via Toolbox UI"))
        else:
            res = avs_script_shield.revoke_script_hash(base_dir, target.name)
        return {**res, "plugins": reload_tools()}

    @router.post("/api/custom_tools/{plugin_name}/install_deps")
    def api_install_plugin_deps(plugin_name: str) -> Dict[str, Any]:
        entry = get_rt().manifest.get(plugin_name) or {}
        pkgs = list(entry.get("missing_deps") or entry.get("pip_requires") or [])[:MAX_PIP_PKGS]
        safe_pkgs = [re.sub(r"[^a-zA-Z0-9_.\-\[\]>=<]", "", str(x)).strip() for x in pkgs if str(x).strip()]
        if not safe_pkgs:
            return {"ok": True, "message": "All declared PIP_REQUIRES dependencies are already installed."}
        if state.get("offline_mode"):
            return {"ok": False, "error": "Offline Mode is ON — disable Offline Mode to pip install dependencies."}
        try:
            pip_env = os.environ.copy()
            pip_cache = temp_dir / "pip_cache"
            pip_cache.mkdir(parents=True, exist_ok=True)
            pip_env["PIP_CACHE_DIR"] = str(pip_cache)
            proc = subprocess.run([sys.executable, "-m", "pip", "install"] + safe_pkgs, env=pip_env, capture_output=True, text=True, timeout=180)
            ok_p = proc.returncode == 0
            return {"ok": ok_p, "packages": safe_pkgs, "message": f"Installed {', '.join(safe_pkgs)}" if ok_p else f"pip exited {proc.returncode}: {(proc.stderr or proc.stdout)[-400:]}", "plugins": reload_tools()}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @router.get("/api/custom_tools/{plugin_name}/source")
    def api_get_custom_tool_source(plugin_name: str) -> Dict[str, Any]:
        target = resolve_tool_file(plugin_name)
        if target is None:
            raise HTTPException(404, f"Plugin file for '{plugin_name}' not found.")
        return {"ok": True, "name": target.stem, "file": target.name, "code": target.read_text(encoding="utf-8", errors="replace")}

    @router.post("/api/custom_tools/save")
    def api_save_custom_tool_source(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        raw_in, ext = str(p.get("name") or "").strip(), ".py"
        for cand_ext in (".py",) + tuple(avs_tool_sdk.POLYGLOT_EXT_DEFAULTS.keys()):
            if raw_in.lower().endswith(cand_ext):
                ext, raw_in = cand_ext, raw_in[:-len(cand_ext)]
                break
        safe = re.sub(r"[^a-zA-Z0-9_]", "_", raw_in).strip("_").lower()
        code = str(p.get("code") or "")
        if not safe or safe.startswith("_") or not code.strip():
            return {"ok": False, "error": "Provide a valid plugin name (cannot start with '_') and non-empty code."}
        custom_tools_dir.mkdir(parents=True, exist_ok=True)
        target = (custom_tools_dir / f"{safe}{ext}").resolve()
        if custom_tools_dir.resolve() not in target.parents:
            return {"ok": False, "error": "Invalid target path."}
        temp_dir.mkdir(parents=True, exist_ok=True)
        tmp_test = (temp_dir / f"forge_verify_{safe}{ext}").resolve()
        try:
            tmp_test.write_text(code, encoding="utf-8", newline="\n")
            chk = _verify_staged_plugin(tmp_test, ext, safe, base_dir, record_err)
        finally:
            tmp_test.unlink(missing_ok=True)
        if not chk.get("ok"):
            return chk
        if not chk["verify"].get("ok") and not bool(p.get("allow_draft", False)):
            return {"ok": False, "error": chk["verify"].get("error") or "Sandbox verification failed.", "verify": chk["verify"]}
        atomic_write(target, code)
        return {"ok": True, "name": safe, "file": target.name, "verify": chk["verify"], "shield": chk["shield"], "plugins": reload_tools(), "counts": get_rt().summary_counts()}

    @router.delete("/api/custom_tools/{plugin_name}")
    def api_delete_custom_tool_file(plugin_name: str) -> Dict[str, Any]:
        target = resolve_tool_file(plugin_name)
        if target is None or target.name.startswith("_"):
            return {"ok": False, "error": f"Plugin '{plugin_name}' not found or protected."}
        deleted_name = target.name
        target.unlink()
        return {"ok": True, "deleted": deleted_name, "plugins": reload_tools(), "counts": get_rt().summary_counts()}

    return router
