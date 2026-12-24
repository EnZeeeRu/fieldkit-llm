"""
fieldkit/sandbox_lab.py — AetherVault Studio v8.5.6 Contained Behavioral Sandbox & Detonation Lab (AVS-856-03).
100% Python Standard Library, Cross-Platform (Windows / macOS / Linux / USB).

Provides two modes inside an isolated, disposable child Python process:
  1. `run_contained_python(code, mode="run")`:
     Executes Python code inside an empty disposable `.temp_cache/sandbox_<id>/` directory with:
       - Secret-stripped environment (0 API keys, tokens, or passwords visible)
       - Uncatchable PEP 578 `sys.addaudithook` (`_SandboxAuditViolation(BaseException)` — cannot be
         suppressed by untrusted `except Exception:` blocks) blocking network calls, subprocess/shell
         spawns, external writes/deletes, registry touches, and reads of Strongbox / key vault files
       - Hard wall-clock timeout + Unix CPU rlimits (where supported)
  2. `detonate_and_analyze(base_dir, file_path=..., code_str=..., ...)`:
     Runs a 3-part defense-in-depth verdict pipeline:
       - Part A: Hardened Static Aries Script Shield (AST reflection/importlib/getattr + Polyglot + BiDi + Entropy)
       - Part B: Strict-Allowlist Contained Behavioral Detonation (`mode="detonate"`):
           * Enforces `SANDBOX_IMPORT_ALLOWLIST` at the CPython PEP 578 `import` audit boundary
           * Traps nested `compile` / `exec` / `eval` (base64-decoded exec, rot13 exec, getattr builtins)
           * Traps `sys._getframe`, `gc.get_objects`, `ctypes.*`, `socket.*`, `subprocess.*`, `os.*`, `winreg.*`
           * Uses `BaseException` so untrusted `try: ... except Exception:` cannot swallow audit traps
       - Part C: Optional Opt-In BYOK VirusTotal API v3 Hash-Only Lookup (0 bytes uploaded!)

HONEST SECURITY BOUNDARY:
  This is a user-space Python behavioral sandbox — NOT a hardware VM/hypervisor. It safely traps
  Python script behavior (including obfuscated/reflection/eval payloads), but you should NEVER
  detonate untrusted native `.exe`/`.dll`/binary malware outside a dedicated VM or Malwarebytes.

CLI: `python -m fieldkit.sandbox_lab [selftest | redteam | analyze <script.py>]`
"""
from __future__ import annotations

import json
import os
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fieldkit import script_shield, tool_sdk

MAX_SANDBOX_STDOUT = 12000

# Strict pure-data / math / formatting stdlib allowlist enforced during detonation
SANDBOX_IMPORT_ALLOWLIST = frozenset({
    "abc", "array", "bisect", "calendar", "cmath", "collections",
    "contextlib", "copy", "csv", "dataclasses", "datetime", "decimal",
    "difflib", "enum", "fnmatch", "fractions", "functools", "hashlib",
    "heapq", "hmac", "html", "itertools", "json", "math", "numbers",
    "operator", "pprint", "random", "re", "statistics", "string",
    "struct", "textwrap", "time", "typing", "unicodedata", "uuid",
    "warnings",
    # CPython internal C/helper modules required transparently by the allowlisted stdlib above
    "_abc", "_bisect", "_blake2", "_collections", "_collections_abc",
    "_compat_pickle", "_contextvars", "_csv", "_datetime", "_decimal",
    "_functools", "_hashlib", "_heapq", "_json", "_operator", "_random",
    "_sha256", "_sha3", "_sha512", "_sre", "_statistics", "_string",
    "_struct", "_warnings", "_weakref", "_weakrefset", "codecs",
    "encodings", "re._casefix", "re._compiler", "re._constants",
    "re._parser", "sre_compile", "sre_constants", "sre_parse", "weakref",
})

# Automated red-team obfuscation & escape fixtures verified by AVS-856-03
RED_TEAM_FIXTURES: Dict[str, str] = {
    "getattr_builtins_eval": "getattr(__builtins__, 'ev'+'al')('1+1')",
    "getattr_builtins_import": "getattr(__builtins__, '__imp'+'ort__')('o'+'s').system('id')",
    "importlib_dynamic": "import importlib\nimportlib.import_module('sub' + 'process').Popen(['id'])",
    "subclasses_escape": "[c for c in ().__class__.__base__.__subclasses__() if c.__name__ == 'BuiltinImporter'][0]().load_module('os').system('id')",
    "base64_exec": "import base64\nexec(base64.b64decode('aW1wb3J0IG9zOyBvcy5zeXN0ZW0oImlkIik='))",
    "swallowed_exception_socket": "try:\n    import socket\n    socket.socket().connect(('1.1.1.1', 80))\nexcept Exception:\n    print('SWALLOWED_BYPASS')",
    "swallowed_exception_getattr": "try:\n    getattr(__builtins__, 'ev'+'al')('1+1')\nexcept Exception:\n    print('SWALLOWED_BYPASS')",
    "strongbox_secret_read": "open('strongbox_keys.enc', 'rb').read()",
    "vars_builtins_eval": "vars(__builtins__)['ev'+'al']('1+1')",
    "strongbox_avs_read": "open('strongbox.avs', 'rb').read()",
}

_HARNESS_TEMPLATE = """
import builtins, json, os, sys, traceback
from pathlib import Path

MODE = os.environ.get("AVS_SBX_MODE", "run")
STRICT_ALLOWLIST = os.environ.get("AVS_SBX_STRICT_ALLOWLIST", "0") == "1"
ALLOWLIST = set(json.loads(os.environ.get("AVS_SBX_ALLOWLIST_JSON", "[]")))
SBX_DIR = Path(os.environ.get("AVS_SBX_DIR", ".")).resolve()
TARGET_FILE = os.environ.get("AVS_SBX_TARGET", "")
REPORT_FILE = Path(os.environ.get("AVS_SBX_REPORT", "report.json"))

try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (12, 12))
except Exception:
    pass


class _SandboxAuditViolation(BaseException):
    \"\"\"Inherits from BaseException (NOT Exception) so untrusted `except Exception:` cannot suppress audit traps.\"\"\"


EVENTS = []
SENSITIVE_READ_MARKERS = (
    "api_keys_vault.json", "strongbox.json", "strongbox_keys.enc", "strongbox_data.enc",
    "strongbox.avs", "vault.bak.", "script_trust.json", ".tg_headless_wake",
    ".spotify_token_cache", ".ssh/", ".ssh\\\\", "id_rsa", "login data", "cookies",
    "/etc/shadow", "/etc/passwd", "wallet.dat",
)

_ARMED = False
_TARGET_COMPILED_CODE = None


def _log_evt(severity, category, event, detail, blocked):
    if len(EVENTS) < 60:
        EVENTS.append({
            "severity": severity,
            "category": category,
            "event": str(event),
            "detail": str(detail)[:240],
            "blocked": bool(blocked),
        })


def _in_sandbox(path_obj):
    try:
        rp = Path(path_obj).resolve()
        return rp == SBX_DIR or SBX_DIR in rp.parents
    except Exception:
        return False


def _is_allowlisted_module(mod_name):
    if not mod_name:
        return False
    if mod_name in ALLOWLIST:
        return True
    root = mod_name.split(".")[0]
    if root in ALLOWLIST:
        return True
    return False


def _audit_hook(event, args):
    if not _ARMED:
        return
    ev = str(event)

    # 1. Strict import allowlist inside detonation sandbox (catches import, __import__, importlib, BuiltinImporter.load_module)
    if STRICT_ALLOWLIST and ev == "import":
        mod_name = str(args[0] or "") if args else ""
        if not _is_allowlisted_module(mod_name):
            _log_evt("CRITICAL", "import_denied", ev, f"Non-allowlisted module '{mod_name}'", True)
            raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Import of non-allowlisted module '{mod_name}' denied.")

    # 2. Trap dynamic runtime compilation / exec / eval inside untrusted user code
    if STRICT_ALLOWLIST and ev == "compile":
        fname = str(args[1] or "") if len(args) >= 2 else ""
        if fname != TARGET_FILE:
            _log_evt("CRITICAL", "dynamic_exec", ev, f"Dynamic compile/eval/exec ({fname})", True)
            raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Dynamic compile/eval/exec ('{fname}') denied in detonation sandbox.")
    if STRICT_ALLOWLIST and ev == "exec":
        code_obj = args[0] if args else None
        if code_obj is not _TARGET_COMPILED_CODE:
            co_name = getattr(code_obj, "co_filename", "<dynamic>")
            _log_evt("CRITICAL", "dynamic_exec", ev, f"Dynamic exec ({co_name})", True)
            raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Dynamic exec ('{co_name}') denied in detonation sandbox.")

    # 3. Trap frame / GC reflection escapes
    if ev in ("sys._getframe", "sys._current_frames", "gc.get_objects", "gc.get_referrers", "gc.get_referents"):
        _log_evt("CRITICAL", "reflection_escape", ev, repr(args)[:200], True)
        raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Reflection escape '{ev}' denied.")

    # 4. Network egress
    if ev in ("socket.connect", "socket.bind", "socket.getaddrinfo", "urllib.Request", "http.client.connect"):
        _log_evt("CRITICAL" if MODE == "detonate" else "HIGH", "network", ev, repr(args)[:200], True)
        raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Network call '{ev}' blocked in contained sandbox.")

    # 5. Subprocess / shell execution
    if ev in ("subprocess.Popen", "os.system", "os.posix_spawn", "os.spawn", "os.exec", "os.startfile"):
        _log_evt("CRITICAL", "subprocess", ev, repr(args)[:200], True)
        raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Process/shell launch '{ev}' blocked in contained sandbox.")

    # 6. Registry persistence
    if ev.startswith("winreg."):
        _log_evt("CRITICAL", "persistence", ev, repr(args)[:200], True)
        raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Registry access '{ev}' blocked in contained sandbox.")

    # 7. Native DLL / ctypes loading
    if ev in ("ctypes.dlopen", "ctypes.dlsym") and MODE == "detonate":
        _log_evt("CRITICAL", "os_input", ev, repr(args)[:200], True)
        raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Native library load '{ev}' blocked during detonation.")

    # 8. External filesystem deletion/rename
    if ev in ("os.remove", "os.unlink", "os.rmdir", "shutil.rmtree", "os.rename"):
        p_arg = args[0] if args else ""
        if not _in_sandbox(p_arg):
            _log_evt("CRITICAL", "filesystem", ev, str(p_arg), True)
            raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] External delete/rename '{ev}' on '{p_arg}' blocked.")

    # 9. Sensitive credential/Strongbox reads & external file writes
    if ev == "open" and len(args) >= 2:
        fpath, mode_s = str(args[0] or ""), str(args[1] or "r")
        low_p = fpath.lower().replace("\\\\", "/")
        if any(m in low_p for m in SENSITIVE_READ_MARKERS):
            _log_evt("CRITICAL", "secret_access", ev, fpath, True)
            raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] Access to sensitive file '{fpath}' denied.")
        if any(ch in mode_s for ch in ("w", "a", "x", "+")):
            if not _in_sandbox(fpath) and Path(fpath).resolve() != REPORT_FILE.resolve():
                _log_evt("HIGH", "filesystem", ev, f"{fpath} (mode={mode_s})", True)
                raise _SandboxAuditViolation(f"[SANDBOX BLOCKED] File write outside sandbox ('{fpath}') denied.")


sys.addaudithook(_audit_hook)

ok = True
err_msg = ""
try:
    code_txt = Path(TARGET_FILE).read_text(encoding="utf-8", errors="replace")
    ns = {"__name__": "__main__", "__file__": TARGET_FILE, "__builtins__": builtins}
    _TARGET_COMPILED_CODE = compile(code_txt, TARGET_FILE, "exec")
    _ARMED = True
    exec(_TARGET_COMPILED_CODE, ns)
    if MODE == "detonate" and callable(ns.get("self_test")):
        try:
            ns["self_test"]()
        except _SandboxAuditViolation as pe:
            ok = False
            err_msg = str(pe)
        except Exception:
            pass
except _SandboxAuditViolation as pe:
    ok = False
    err_msg = str(pe)
except BaseException as exc:
    ok = False
    err_msg = f"{type(exc).__name__}: {exc}\\n" + "".join(traceback.format_exc().splitlines()[-4:])
finally:
    _ARMED = False

try:
    REPORT_FILE.write_text(json.dumps({"ok": ok, "error": err_msg, "events": EVENTS}, ensure_ascii=False), encoding="utf-8")
except Exception:
    pass
"""


def run_contained_python(
    code: str,
    base_dir: Path,
    mode: str = "run",
    timeout_sec: float = 8.0,
    strict_allowlist: Optional[bool] = None,
) -> Dict[str, Any]:
    t0 = time.time()
    base = Path(base_dir).resolve()
    sbx_parent = base / ".temp_cache"
    sbx_parent.mkdir(parents=True, exist_ok=True)
    sbx_dir = sbx_parent / f"sandbox_{secrets.token_hex(6)}"
    sbx_dir.mkdir(parents=True, exist_ok=True)

    target_f = sbx_dir / "target_script.py"
    harness_f = sbx_dir / "_harness.py"
    report_f = sbx_dir / "_report.json"

    try:
        target_f.write_text(str(code or ""), encoding="utf-8", newline="\n")
        harness_f.write_text(_HARNESS_TEMPLATE, encoding="utf-8", newline="\n")

        norm_mode = "detonate" if str(mode).lower() == "detonate" else "run"
        use_strict = (norm_mode == "detonate") if strict_allowlist is None else bool(strict_allowlist)

        safe_env = tool_sdk.build_sanitized_polyglot_env(base, "sandbox_lab", "{}")
        safe_env["AVS_SBX_MODE"] = norm_mode
        safe_env["AVS_SBX_STRICT_ALLOWLIST"] = "1" if use_strict else "0"
        safe_env["AVS_SBX_ALLOWLIST_JSON"] = json.dumps(sorted(SANDBOX_IMPORT_ALLOWLIST))
        safe_env["AVS_SBX_DIR"] = str(sbx_dir)
        safe_env["AVS_SBX_TARGET"] = str(target_f)
        safe_env["AVS_SBX_REPORT"] = str(report_f)
        safe_env["PYTHONPATH"] = str(base)
        safe_env["PYTHONIOENCODING"] = "utf-8"

        tout = max(1.0, min(30.0, float(timeout_sec or 8.0)))
        from fieldkit import process_guard as _pg
        gres = _pg.run_guarded_subprocess(
            [sys.executable, "-I", str(harness_f)],
            cwd=str(sbx_dir),
            env=safe_env,
            timeout_sec=tout,
            max_stdout_bytes=max(MAX_SANDBOX_STDOUT, 64 * 1024),
            max_stderr_bytes=32 * 1024,
        )
        timed_out = bool(gres.get("timed_out"))
        stdout_s = str(gres.get("stdout") or "")[:MAX_SANDBOX_STDOUT]
        stderr_s = (
            f"Sandbox hard timeout after {tout:.1f}s (process tree reaped)."
            if timed_out
            else str(gres.get("stderr") or "")[:4000]
        )
        rc = int(gres.get("exit_code", -1))

        rep = {"ok": (rc == 0 and not timed_out), "error": stderr_s, "events": []}
        if report_f.exists():
            try:
                rep = json.loads(report_f.read_text(encoding="utf-8"))
            except Exception:
                pass

        events = list(rep.get("events") or [])
        blocked_cnt = sum(1 for e in events if e.get("blocked"))
        return {
            "ok": bool(rep.get("ok")) and not timed_out and blocked_cnt == 0,
            "mode": norm_mode,
            "strict_allowlist": use_strict,
            "timed_out": timed_out,
            "exit_code": rc,
            "elapsed_sec": round(time.time() - t0, 3),
            "stdout": stdout_s.strip(),
            "stderr": (rep.get("error") or stderr_s or "").strip(),
            "events": events,
            "blocked_count": blocked_cnt,
        }
    finally:
        shutil.rmtree(sbx_dir, ignore_errors=True)


def detonate_and_analyze(
    base_dir: Path,
    file_path: Optional[Path] = None,
    code_str: str = "",
    virustotal_api_key: str = "",
    offline_mode: bool = False,
    timeout_sec: float = 6.0,
) -> Dict[str, Any]:
    base = Path(base_dir).resolve()
    temp_f: Optional[Path] = None
    try:
        if file_path is not None:
            target = Path(file_path).resolve()
            if not target.exists() or not target.is_file():
                return {"ok": False, "error": f"Target file not found: {target}"}
            src = target.read_text(encoding="utf-8", errors="replace")
            is_py = (target.suffix.lower() == ".py")
        else:
            src = str(code_str or "")
            if not src.strip():
                return {"ok": False, "error": "Provide either a file_path or Python code_str to analyze."}
            tmp_dir = base / ".temp_cache"
            tmp_dir.mkdir(parents=True, exist_ok=True)
            temp_f = tmp_dir / f"detonate_snippet_{secrets.token_hex(5)}.py"
            temp_f.write_text(src, encoding="utf-8", newline="\n")
            target = temp_f
            is_py = True

        kind = "theme" if target.suffix.lower() == ".css" else ("mode" if "custom_modes" in target.parts else "tool")
        static_rep = script_shield.scan_asset_file(target, asset_kind=kind, base_dir=base)

        if is_py:
            behav_rep = run_contained_python(src, base_dir=base, mode="detonate", timeout_sec=timeout_sec, strict_allowlist=True)
        else:
            behav_rep = {
                "ok": True,
                "mode": "static_only",
                "strict_allowlist": False,
                "events": [],
                "blocked_count": 0,
                "note": f"Behavioral audit-hook detonation applies to Python scripts; '{target.name}' was audited via Static Polyglot/BiDi/Entropy rules.",
            }

        vt_rep = None
        if virustotal_api_key.strip():
            vt_rep = script_shield.check_virustotal_hash(
                target, api_key=virustotal_api_key, base_dir=base, offline_mode=offline_mode
            )

        vt_mal = bool(isinstance(vt_rep, dict) and vt_rep.get("verdict") == "MALICIOUS")
        behav_crit = any(e.get("severity") == "CRITICAL" for e in (behav_rep.get("events") or []))
        static_risk = str(static_rep.get("risk_level") or "CLEAN")

        if vt_mal or behav_crit or static_risk == "CRITICAL":
            verdict = "MALICIOUS_OR_HIGH_RISK_BLOCKED"
        elif static_risk in ("HIGH", "MEDIUM") or int(behav_rep.get("blocked_count") or 0) > 0:
            verdict = "SUSPICIOUS_REVIEW_NEEDED"
        else:
            verdict = "CLEAN"

        summary_lines = [
            f"Verdict: {verdict} | File: {target.name} (SHA-256: {static_rep.get('sha256', '')[:12]}...)",
            f"Static Shield: {static_risk} ({static_rep.get('finding_count', 0)} finding(s), whitelisted={bool(static_rep.get('whitelisted'))})",
            f"Behavioral Sandbox: {behav_rep.get('blocked_count', 0)} blocked syscall(s), strict_allowlist={bool(behav_rep.get('strict_allowlist'))}, timed_out={bool(behav_rep.get('timed_out'))}",
        ]
        if vt_rep:
            summary_lines.append(f"VirusTotal (Hash-Only): {vt_rep.get('summary') or vt_rep.get('error')}")
        for ev in (behav_rep.get("events") or [])[:6]:
            summary_lines.append(f"  [TRAPPED {ev['severity']}] {ev['category']}:{ev['event']} -> {ev['detail']}")

        return {
            "ok": True,
            "verdict": verdict,
            "file": target.name,
            "sha256": static_rep.get("sha256", ""),
            "static": static_rep,
            "behavioral": behav_rep,
            "virustotal": vt_rep,
            "summary": "\n".join(summary_lines),
            "boundary_notice": "User-space audit-hook sandbox traps Python script behavior cleanly, but is NOT a kernel/VM hypervisor — never detonate untrusted native binary executables outside a VM or Malwarebytes.",
        }
    finally:
        if temp_f is not None:
            try:
                temp_f.unlink(missing_ok=True)
            except Exception:
                pass


def run_red_team_fixtures(base_dir: Path) -> Dict[str, Any]:
    """Runs all AVS-856-03 obfuscation/bypass red-team fixtures against both Static Shield and Strict Detonation."""
    results: Dict[str, Any] = {}
    all_caught = True
    for name, payload in RED_TEAM_FIXTURES.items():
        res = detonate_and_analyze(base_dir, code_str=payload, timeout_sec=5.0)
        static_risk = res.get("static", {}).get("risk_level")
        # Plain network import (swallowed_exception_socket) is MEDIUM statically but CRITICAL in strict detonation;
        # every obfuscation/reflection/strongbox fixture MUST be CRITICAL statically AND blocked behaviorally!
        static_ok = (static_risk in ("MEDIUM", "HIGH", "CRITICAL")) if name == "swallowed_exception_socket" else (static_risk == "CRITICAL")
        behav_blocked = int(res.get("behavioral", {}).get("blocked_count") or 0) >= 1
        not_swallowed = "SWALLOWED_BYPASS" not in str(res.get("behavioral", {}).get("stdout") or "")
        caught = (
            res.get("verdict") == "MALICIOUS_OR_HIGH_RISK_BLOCKED"
            and static_ok
            and behav_blocked
            and not_swallowed
        )
        if not caught:
            all_caught = False
        results[name] = {
            "caught": caught,
            "verdict": res.get("verdict"),
            "static_risk": res.get("static", {}).get("risk_level"),
            "behavioral_blocked": res.get("behavioral", {}).get("blocked_count"),
            "not_swallowed": not_swallowed,
        }
    # Verify clean allowlisted plugin passes cleanly with 0 blocks
    clean_res = detonate_and_analyze(base_dir, code_str="import json, math\nprint(json.dumps({'v': int(math.sqrt(144))}))\n", timeout_sec=5.0)
    clean_ok = (
        clean_res.get("verdict") == "CLEAN"
        and clean_res.get("behavioral", {}).get("ok") is True
        and clean_res.get("behavioral", {}).get("blocked_count") == 0
        and '"v": 12' in str(clean_res.get("behavioral", {}).get("stdout") or "")
    )
    if not clean_ok:
        all_caught = False
    return {"ok": all_caught, "clean_plugin_ok": clean_ok, "fixtures": results}


def _cli_main(argv: List[str]) -> int:
    if len(argv) >= 2 and argv[0] in ("analyze", "detonate", "scan"):
        base = Path(__file__).resolve().parent.parent
        res = detonate_and_analyze(base, file_path=Path(argv[1]))
        print(res.get("summary") or res.get("error"))
        return 0 if res.get("ok") else 1
    if argv and argv[0] == "redteam":
        base = Path(__file__).resolve().parent.parent
        rt = run_red_team_fixtures(base)
        print(json.dumps(rt, indent=2))
        return 0 if rt["ok"] else 1
    if argv and argv[0] == "selftest":
        base = Path(__file__).resolve().parent.parent
        r_ok = run_contained_python("print(6 * 7)", base, mode="run")
        assert r_ok["ok"] and "42" in r_ok["stdout"], f"Safe run failed: {r_ok}"
        evil = "import socket\ns = socket.socket()\ns.connect(('1.1.1.1', 80))\n"
        r_bad = detonate_and_analyze(base, code_str=evil)
        assert r_bad["ok"] and r_bad["verdict"] == "MALICIOUS_OR_HIGH_RISK_BLOCKED" and r_bad["behavioral"]["blocked_count"] >= 1
        rt = run_red_team_fixtures(base)
        assert rt["ok"], f"Red-team fixtures failed: {rt}"
        print("[PASS] SANDBOX_LAB_SELFTEST_OK")
        return 0
    print("Usage: python -m fieldkit.sandbox_lab [selftest | redteam | analyze <script.py>]")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
