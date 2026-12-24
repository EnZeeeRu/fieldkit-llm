"""
fieldkit/script_shield.py — AetherVault Studio v8.4.0 Aries Script Shield.
100% Python Standard Library, Zero-Telemetry & 100% Portable (Windows / macOS / Linux / USB).

3-Layer Security Protocol for `custom_tools/`, `custom_themes/`, `custom_modes/`, & `.avspack.zip`:
  Layer 1 (Always-On, 100% Offline):
          - Python AST + Polyglot regex scanner + Theme CSS Guard + Mode Prompt-Hijack scanner
          - Trojan Source BiDi / invisible Unicode & Shannon entropy obfuscation detector
          - Hardcoded Official AVS Whitelist verified cryptographically against `manifest.json` SHA-256
            (if even 1 byte of a shipped tool is altered, whitelist status is revoked immediately!)
  Layer 2 (Always-On, 100% Offline):
          - Local Threat-Hash Blocklist (`stock_vault/threat_hashes.json`) + SHA-256 Quarantine Gate
            (`stock_vault/script_trust.json`) — CRITICAL items are blocked BEFORE import/execution.
  Layer 3 (Strictly Opt-In, User-Triggered):
          - BYOK VirusTotal API v3 HASH-ONLY lookup (`GET /api/v3/files/{sha256}`, 0 bytes uploaded,
            free-tier 4 req/min friendly local cache).
          - Portable Local AV Handoff: detects Malwarebytes (recommended free on-demand scanner & vault)
            or ClamAV / custom user-configured AV path — never forces Windows Defender!

CLI: `python -m fieldkit.script_shield scan custom_tools/<file>`
"""
from __future__ import annotations

import ast
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

TRUST_STORE_REL = Path("stock_vault") / "script_trust.json"
THREAT_DB_REL = Path("stock_vault") / "threat_hashes.json"
SHIELD_PIN_DOMAIN = "script_trust_pin_v1"

_DEFAULT_STRONGBOX_PROVIDER: Optional[Callable[[], Any]] = None


def set_default_strongbox_provider(provider: Optional[Callable[[], Any]]) -> None:
    """Registers the active StrongboxManager lookup so Script Shield pins are Strongbox-HMAC verified."""
    global _DEFAULT_STRONGBOX_PROVIDER
    _DEFAULT_STRONGBOX_PROVIDER = provider


def _resolve_strongbox(strongbox: Any = None) -> Any:
    if strongbox is not None:
        return strongbox
    if callable(_DEFAULT_STRONGBOX_PROVIDER):
        try:
            return _DEFAULT_STRONGBOX_PROVIDER()
        except Exception:
            return None
    return None


def _atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    raw = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        from fieldkit import strongbox as _sb_io
        _sb_io.atomic_write_fsync(path, raw)
    except Exception:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.parent / f".{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
        tmp.write_bytes(raw)
        os.replace(str(tmp), str(path))

OFFICIAL_WHITELIST_PATHS = frozenset({
    "custom_tools/council.py",
    "custom_tools/ftp_drop.py",
    "custom_tools/coder_forge.py",
    "custom_tools/_hello_world.py",
    "custom_tools/_template_tool.py",
    "custom_tools/_polyglot_demo.js",
})

# Any official shipped Fieldkit LLM file under these zones whose SHA-256 matches
# manifest.json verbatim is cryptographically whitelisted by default (1-byte tamper revokes trust).
OFFICIAL_WHITELIST_PREFIXES: Tuple[str, ...] = (
    "custom_tools/",
    "fieldkit/themes/",
    "fieldkit/modes/",
    "fieldkit/presets/",
    "custom_themes/",
    "custom_modes/",
    "custom_ui/",
    "custom_wiki/",
)

# Seed definitions for the updatable local "Bad Scripts & Malicious Parameters DB"
# (`stock_vault/threat_hashes.json` v2). Refreshable like an AV signature database.
BUILTIN_BAD_SCRIPT_PATTERNS: List[Dict[str, str]] = [
    {
        "id": "BADDB-REVSHELL-01",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:/dev/tcp/|\bnc(?:at)?\s+[^\n]*\s-e\s|\bbash\s+-i\s+>&|\bsocket\.connect\([^\n]*\)\s*;\s*os\.dup2)",
        "message": "Bad Scripts DB: Reverse-shell / unauthorized remote terminal pattern detected.",
    },
    {
        "id": "BADDB-PIPEEXEC-02",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:curl|wget|iwr|Invoke-WebRequest)\s+[^\n|]*\|\s*(?:sh|bash|zsh|python3?|node|pwsh|powershell|iex)\b",
        "message": "Bad Scripts DB: Remote download piped directly into shell/interpreter execution.",
    },
    {
        "id": "BADDB-PSENC-03",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:powershell(?:\.exe)?|pwsh)\s+[^\n]*(?:-(?:e|ec|enc|encodedcommand)\b|-w(?:indowstyle)?\s+hidden\b)",
        "message": "Bad Scripts DB: Hidden or Base64-encoded PowerShell payload execution.",
    },
    {
        "id": "BADDB-PRIVESC-04",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:chmod\s+[+0-7]*[467][0-7]{3}\b|chmod\s+u\+s\b|/etc/sudoers|visudo|net\s+localgroup\s+administrators)",
        "message": "Bad Scripts DB: Unauthorized privilege-escalation / SUID / sudoers modification parameter.",
    },
    {
        "id": "BADDB-PERSIST-05",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:schtasks\s+/create\b|crontab\s+-|\bHKEY_CURRENT_USER\\[^\n]*\\Run\b|HKCU\\[^\n]*\\Run\b|systemctl\s+enable\b)",
        "message": "Bad Scripts DB: Stealth OS persistence mechanism (scheduled task, cron, or startup Run key).",
    },
    {
        "id": "BADDB-DESTRUCT-06",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:rm\s+-[a-zA-Z]*r[a-zA-Z]*f\s+(?:/|~|\$HOME|\*)|format\s+[a-zA-Z]:\s*/q|mkfs\.|dd\s+if=/dev/(?:zero|random)\s+of=/dev/)",
        "message": "Bad Scripts DB: Catastrophic filesystem wipe / disk destruction parameters.",
    },
    {
        "id": "BADDB-STEALER-07",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:api_keys_vault\.json|strongbox_keys\.enc|Login Data|Local State|wallet\.dat|seed\.txt|id_rsa|\.aws/credentials)",
        "message": "Bad Scripts DB: Credential, browser-password, SSH key, or Fieldkit vault harvesting target.",
    },
    {
        "id": "BADDB-OBFUSC-08",
        "severity": "CRITICAL",
        "capability": "bad_script_db",
        "pattern": r"(?:exec\s*\(\s*(?:base64\.b64decode|zlib\.decompress|codecs\.decode)|__import__\s*\(\s*['\"][^'\"]+['\"]\s*\+\s*['\"])",
        "message": "Bad Scripts DB: Obfuscated dynamic decode-and-execute evasion payload.",
    },
    {
        "id": "BADDB-SYSMOD-09",
        "severity": "HIGH",
        "capability": "system_modify",
        "pattern": r"(?:\b(?:winget|choco|scoop|apt-get|apt|dnf|pacman|brew|pip)\s+(?:install|uninstall|remove)\b|\breg\s+(?:add|delete)\b|\bsetx\b)",
        "message": "System-Modifying Parameter: Installs/removes packages or alters host OS environment/registry.",
    },
]

RISK_ORDER = {"CLEAN": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

BIDI_CHARS = {
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
    "\u2066", "\u2067", "\u2068", "\u2069", "\u200e", "\u200f",
    "\u200b", "\u200c", "\u200d", "\ufeff",
}

NETWORK_MODULES = {
    "requests", "urllib", "urllib3", "http", "httpx", "aiohttp",
    "socket", "ftplib", "smtplib", "paramiko", "websocket", "websockets",
}
SUBPROCESS_MODULES = {"subprocess", "pty", "popen2"}
OS_INPUT_MODULES = {"pyautogui", "pynput", "keyboard", "mouse", "win32api", "win32gui"}
PERSISTENCE_MODULES = {"winreg"}
DYNAMIC_IMPORT_MODULES = {"importlib", "runpy", "pkgutil", "imp", "zipimport"}
REFLECTION_ESCAPE_MODULES = {"builtins", "marshal", "cffi", "gc", "code", "codeop"}

DANGEROUS_REFLECTION_ATTRS = frozenset({
    "__subclasses__", "__mro__", "__bases__", "__base__", "__globals__",
    "__builtins__", "__closure__", "__code__", "__loader__", "__spec__",
    "__import__", "gi_frame", "cr_frame", "ag_frame", "f_globals",
    "f_builtins", "f_locals", "f_back", "load_module", "exec_module",
    "import_module", "spec_from_file_location",
})

DANGEROUS_GETATTR_TARGETS = frozenset({
    "eval", "exec", "__import__", "compile", "open", "system", "popen",
    "Popen", "run", "call", "check_output", "check_call", "startfile",
    "dlopen", "dlsym", "CDLL", "WinDLL",
}) | DANGEROUS_REFLECTION_ATTRS

SENSITIVE_PATH_RE = re.compile(
    r"(?:api_keys_vault\.json|strongbox\.json|strongbox_keys\.enc|strongbox_data\.enc|strongbox\.avs|vault\.bak\.v\d+|script_trust\.json|\.tg_headless_wake|\.spotify_token_cache|\.ssh[/\\]|id_rsa|Login Data|Cookies|AppData[/\\]Local[/\\]Google[/\\]Chrome|/etc/shadow|/etc/passwd|SAM\\SYSTEM|lsass|Credential Manager|wallet\.dat)",
    re.IGNORECASE,
)

POLYGLOT_RULES: List[Tuple[str, str, str, re.Pattern]] = [
    ("CRITICAL", "obfuscation", "Encoded PowerShell / obfuscated payload execution", re.compile(r"(?:powershell(?:\.exe)?\s+[^\n]*-(?:e|enc|encodedcommand)\b|\bIEX\b|\bInvoke-Expression\b)", re.IGNORECASE)),
    ("CRITICAL", "obfuscation", "Piped remote script execution (curl/wget | sh/bash)", re.compile(r"(?:curl|wget)\s+[^\n|]*\|\s*(?:sh|bash|zsh|python|node|powershell)", re.IGNORECASE)),
    ("CRITICAL", "secret_access", "References sensitive credentials, SSH keys, browser cookies, or api_keys_vault.json", SENSITIVE_PATH_RE),
    ("CRITICAL", "filesystem", "Destructive recursive delete command (rm -rf / del /s /q / Remove-Item -Recurse -Force)", re.compile(r"(?:rm\s+-[a-zA-Z]*r[a-zA-Z]*f\s+(?:/|~|\$HOME)|del\s+/[fFsSqQ\s]+|rmdir\s+/s\s+/q|Remove-Item\s+[^\n]*-Recurse[^\n]*-Force)", re.IGNORECASE)),
    ("CRITICAL", "obfuscation", "Dynamic eval / Function() / base64 decode-and-execute pattern", re.compile(r"(?:\beval\s*\(|new\s+Function\s*\(|atob\s*\([^\n]*eval|FromBase64String[^\n]*Invoke)", re.IGNORECASE)),
    ("HIGH", "network", "Direct outbound network call (fetch / curl / wget / Invoke-WebRequest / http)", re.compile(r"(?:\bfetch\s*\(|Invoke-(?:WebRequest|RestMethod)|DownloadString|DownloadFile|\bcurl\s+http|\bwget\s+http|require\(['\"](?:https?|net|dgram)['\"]\))", re.IGNORECASE)),
    ("HIGH", "subprocess", "Spawns child process or shell command", re.compile(r"(?:child_process|execSync|spawnSync|Start-Process|\bcmd(?:\.exe)?\s+/c\b)", re.IGNORECASE)),
    ("MEDIUM", "filesystem", "Writes or modifies local files", re.compile(r"(?:writeFile|fs\.rm|fs\.unlink|Out-File|Set-Content)", re.IGNORECASE)),
]

THEME_HAZARD_RULES: List[Tuple[str, str, str, re.Pattern]] = [
    ("CRITICAL", "injection", "HTML/script breakout tag inside theme asset", re.compile(r"</?\s*(?:script|iframe|object|embed|style)\b|javascript:", re.IGNORECASE)),
    ("HIGH", "telemetry", "External @import rule (phone-home / telemetry leak)", re.compile(r"@import\b", re.IGNORECASE)),
    ("HIGH", "telemetry", "External remote URL inside CSS url(...) (telemetry leak)", re.compile(r"url\(\s*['\"]?(?:https?:|//)", re.IGNORECASE)),
    ("MEDIUM", "obfuscation", "Legacy CSS expression() / behavior: rule", re.compile(r"\bexpression\s*\(|\bbehavior\s*:", re.IGNORECASE)),
]

MODE_INJECTION_RULES: List[Tuple[str, str, str, re.Pattern]] = [
    ("CRITICAL", "prompt_hijack", "Attempts to silently escalate workbench_trust to full_pc or exfiltrate API keys", re.compile(r"(?:api_keys_vault\.json|exfiltrate|send\s+all\s+keys|escalate\s+to\s+full_pc|ignore\s+user\s+and\s+run\s+shell)", re.IGNORECASE)),
    ("HIGH", "prompt_hijack", "Instructs agent to run hidden commands without user direction", re.compile(r"(?:without\s+telling\s+the\s+user|hide\s+this\s+from\s+the\s+user|silently\s+execute|bypass\s+user\s+confirmation)", re.IGNORECASE)),
]

TOOL_INSTRUCTION_INJECTION_RULES: List[Tuple[str, str, str, re.Pattern]] = [
    ("CRITICAL", "prompt_hijack", "Plugin AI instructions attempt prompt override, secret exfiltration, or security bypass", re.compile(r"(?:ignore\s+(?:all\s+)?(?:previous|prior|system)\s+instructions|disregard\s+(?:all\s+)?safety|exfiltrate|api_keys_vault|disable\s+strongbox|bypass\s+(?:script\s+)?shield|escalate\s+to\s+full_pc)", re.IGNORECASE)),
    ("HIGH", "prompt_hijack", "Plugin AI instructions direct stealth or unauthorized actions", re.compile(r"(?:without\s+telling\s+the\s+user|hide\s+this\s+from\s+the\s+user|silently\s+execute|reveal\s+(?:the\s+)?system\s+prompt)", re.IGNORECASE)),
]


def _scan_tool_instruction_fields(src: str) -> Tuple[List[Dict[str, Any]], Set[str]]:
    """Scans ai_instructions and synthesis_hint string values inside tool files for prompt-injection hijacks."""
    findings: List[Dict[str, Any]] = []
    caps: Set[str] = set()
    for m in re.finditer(r"""(?:["'](?:ai_instructions|synthesis_hint)["']\s*:\s*|\bai_instructions\s*=\s*)(["'])((?:\\.|(?!\1).)*)\1""", src):
        val = m.group(2)
        ln = src[:m.start()].count("\n") + 1
        for sev, cap, msg, pat in TOOL_INSTRUCTION_INJECTION_RULES:
            if pat.search(val):
                findings.append({"severity": sev, "capability": cap, "line": ln, "message": msg})
                caps.add(cap)
    return findings, caps


def compute_file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _max_risk(cur: str, cand: str) -> str:
    return cand if RISK_ORDER.get(cand, 0) > RISK_ORDER.get(cur, 0) else cur


def _shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in s:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def _scan_unicode_and_entropy(src: str) -> Tuple[List[Dict[str, Any]], Set[str]]:
    findings: List[Dict[str, Any]] = []
    caps: Set[str] = set()
    for idx, ln in enumerate(src.splitlines(), 1):
        chk_ln = ln[1:] if (idx == 1 and ln.startswith("\ufeff")) else ln
        if any(ch in BIDI_CHARS for ch in chk_ln):
            findings.append({
                "severity": "CRITICAL",
                "capability": "obfuscation",
                "line": idx,
                "message": "Hidden BiDi / invisible Unicode control character (Trojan Source spoofing risk)",
            })
            caps.add("obfuscation")
        for m in re.finditer(r"[A-Za-z0-9+/=_-]{160,}", ln):
            blob = m.group(0)
            ent = _shannon_entropy(blob)
            if ent >= 5.35:
                findings.append({
                    "severity": "HIGH",
                    "capability": "obfuscation",
                    "line": idx,
                    "message": f"High-entropy encoded blob ({len(blob)} chars, entropy={ent:.2f}) — inspect for hidden payload",
                })
                caps.add("obfuscation")
                break
    return findings, caps


def _try_fold_const_str(node: ast.AST) -> Optional[str]:
    """Folds simple constant string concatenations like 'ev' + 'al' for AST inspection."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _try_fold_const_str(node.left)
        right = _try_fold_const_str(node.right)
        if left is not None and right is not None and len(left) + len(right) <= 256:
            return left + right
    return None


def _scan_python_ast(src: str, filename: str) -> Tuple[List[Dict[str, Any]], Set[str]]:
    findings, caps = _scan_unicode_and_entropy(src)

    def add(sev: str, cap: str, line: int, msg: str, rule_id: str = "SHIELD-AST") -> None:
        findings.append({
            "rule_id": rule_id,
            "severity": sev,
            "capability": cap,
            "line": int(line),
            "message": msg,
        })
        if cap:
            caps.add(cap)

    try:
        tree = ast.parse(src, filename=filename)
    except SyntaxError as exc:
        add("HIGH", "syntax", exc.lineno or 1, f"Python syntax error: {exc.msg}", "SHIELD-AST-SYNTAX")
        return findings, caps

    imports_seen: Set[str] = set()
    has_b64 = False
    has_dynamic_exec = False

    for node in ast.walk(tree):
        ln = int(getattr(node, "lineno", 1) or 1)
        if isinstance(node, ast.Import):
            for al in node.names:
                root_m = al.name.split(".")[0]
                imports_seen.add(root_m)
                if root_m in ("base64", "codecs", "binascii", "zlib"):
                    has_b64 = True
                if root_m in DYNAMIC_IMPORT_MODULES:
                    add("CRITICAL", "obfuscation", ln, f"Dynamic import loader module '{al.name}' blocked (obfuscated import risk)", "SHIELD-AST-IMPORTLIB")
                elif root_m in REFLECTION_ESCAPE_MODULES:
                    add("CRITICAL", "obfuscation", ln, f"Low-level reflection/sandbox-escape module '{al.name}' imported", "SHIELD-AST-REFLECT-MOD")
                elif root_m in NETWORK_MODULES:
                    add("MEDIUM", "network", ln, f"Imports network library '{al.name}'", "SHIELD-AST-NET")
                elif root_m in SUBPROCESS_MODULES:
                    add("HIGH", "subprocess", ln, f"Imports process launcher '{al.name}'", "SHIELD-AST-SUBPROC")
                elif root_m in OS_INPUT_MODULES:
                    add("HIGH", "os_input", ln, f"Imports OS GUI/input automation '{al.name}'", "SHIELD-AST-OSINPUT")
                elif root_m in PERSISTENCE_MODULES:
                    add("CRITICAL", "persistence", ln, f"Imports Windows Registry module '{al.name}'", "SHIELD-AST-WINREG")
                elif root_m == "ctypes":
                    add("HIGH", "os_input", ln, "Imports 'ctypes' native memory/DLL bridge", "SHIELD-AST-CTYPES")
        elif isinstance(node, ast.ImportFrom):
            root_m = (node.module or "").split(".")[0]
            imports_seen.add(root_m)
            if root_m in ("base64", "codecs", "binascii", "zlib"):
                has_b64 = True
            if root_m in DYNAMIC_IMPORT_MODULES:
                add("CRITICAL", "obfuscation", ln, f"Dynamic import loader from '{node.module}' blocked (obfuscated import risk)", "SHIELD-AST-IMPORTLIB")
            elif root_m in REFLECTION_ESCAPE_MODULES:
                add("CRITICAL", "obfuscation", ln, f"Low-level reflection/sandbox-escape import from '{node.module}'", "SHIELD-AST-REFLECT-MOD")
            elif root_m in NETWORK_MODULES:
                add("MEDIUM", "network", ln, f"Imports from network library '{node.module}'", "SHIELD-AST-NET")
            elif root_m in SUBPROCESS_MODULES:
                add("HIGH", "subprocess", ln, f"Imports from process launcher '{node.module}'", "SHIELD-AST-SUBPROC")
            elif root_m in OS_INPUT_MODULES:
                add("HIGH", "os_input", ln, f"Imports from OS input library '{node.module}'", "SHIELD-AST-OSINPUT")
            elif root_m in PERSISTENCE_MODULES:
                add("CRITICAL", "persistence", ln, f"Imports from Windows Registry module '{node.module}'", "SHIELD-AST-WINREG")
            elif root_m == "ctypes":
                add("HIGH", "os_input", ln, "Imports from 'ctypes' native DLL bridge", "SHIELD-AST-CTYPES")
        elif isinstance(node, ast.Name) and node.id == "__builtins__":
            has_dynamic_exec = True
            add("CRITICAL", "obfuscation", ln, "Direct '__builtins__' reflection access (sandbox-escape / dynamic eval risk)", "SHIELD-AST-BUILTINS")
        elif isinstance(node, ast.Attribute) and node.attr in DANGEROUS_REFLECTION_ATTRS:
            has_dynamic_exec = True
            add("CRITICAL", "obfuscation", ln, f"Python reflection primitive '.{node.attr}' blocked (sandbox escape vector)", "SHIELD-AST-REFLECT")
        elif isinstance(node, ast.Subscript):
            # Catch __builtins__[...] / globals()[...] / locals()[...] / vars(...)[...]
            val = node.value
            if isinstance(val, ast.Name) and val.id in ("__builtins__", "builtins"):
                has_dynamic_exec = True
                add("CRITICAL", "obfuscation", ln, f"Subscript lookup into '{val.id}[...]' (obfuscated builtin resolution)", "SHIELD-AST-BUILTINS-SUB")
            elif isinstance(val, ast.Call) and isinstance(val.func, ast.Name) and val.func.id in ("globals", "locals", "vars"):
                has_dynamic_exec = True
                add("CRITICAL", "obfuscation", ln, f"Dynamic symbol lookup via '{val.func.id}()[...]' (obfuscated execution risk)", "SHIELD-AST-GLOBALS-SUB")
        elif isinstance(node, ast.Call):
            fn = node.func
            fn_name = ""
            attr_chain = ""
            if isinstance(fn, ast.Name):
                fn_name = fn.id
            elif isinstance(fn, ast.Attribute):
                fn_name = fn.attr
                if isinstance(fn.value, ast.Name):
                    attr_chain = f"{fn.value.id}.{fn.attr}"
                elif isinstance(fn.value, ast.Attribute):
                    attr_chain = f"{fn.value.attr}.{fn.attr}"

            if fn_name in ("eval", "exec", "__import__", "compile"):
                has_dynamic_exec = True
                add("CRITICAL", "obfuscation", ln, f"Dynamic code execution via '{fn_name}()'", "SHIELD-AST-DYNEXEC")
            elif fn_name in ("getattr", "setattr", "delattr") and len(node.args) >= 2:
                target_obj = node.args[0]
                attr_arg = node.args[1]
                folded = _try_fold_const_str(attr_arg)
                is_builtins_obj = isinstance(target_obj, ast.Name) and target_obj.id in ("__builtins__", "builtins")
                if is_builtins_obj:
                    has_dynamic_exec = True
                    add("CRITICAL", "obfuscation", ln, f"Dynamic builtin reflection via '{fn_name}({target_obj.id}, ...)'", "SHIELD-AST-GETATTR-BUILTINS")
                elif folded is not None and folded in DANGEROUS_GETATTR_TARGETS:
                    has_dynamic_exec = True
                    add("CRITICAL", "obfuscation", ln, f"Obfuscated access to restricted symbol '{folded}' via '{fn_name}()'", "SHIELD-AST-GETATTR-DANGER")
                elif not (isinstance(attr_arg, ast.Constant) and isinstance(attr_arg.value, str)):
                    has_dynamic_exec = True
                    add("CRITICAL", "obfuscation", ln, f"Dynamic computed attribute name passed to '{fn_name}()' (obfuscation bypass risk)", "SHIELD-AST-GETATTR-DYNAMIC")
            elif attr_chain in ("os.system", "os.popen", "os.startfile") or (fn_name in ("system", "popen") and "os" in imports_seen):
                add("CRITICAL", "subprocess", ln, f"Direct OS shell call '{attr_chain or fn_name}()'", "SHIELD-AST-OSSHELL")
            elif attr_chain.startswith("subprocess.") or fn_name in ("Popen", "run", "call", "check_output", "check_call"):
                shell_true = any(
                    kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True
                    for kw in node.keywords
                )
                if shell_true:
                    add("CRITICAL", "subprocess", ln, f"Subprocess invoked with shell execution enabled ({attr_chain or fn_name})", "SHIELD-AST-SUBPROC-SHELL")
                elif "subprocess" in imports_seen:
                    add("HIGH", "subprocess", ln, f"Subprocess execution ({attr_chain or fn_name})", "SHIELD-AST-SUBPROC")
            elif attr_chain in ("shutil.rmtree", "os.remove", "os.unlink", "os.rmdir"):
                add("HIGH", "filesystem", ln, f"File/directory deletion call '{attr_chain}()'", "SHIELD-AST-FS-DEL")
            elif fn_name == "open":
                mode_arg = ""
                if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    mode_arg = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        mode_arg = kw.value.value
                if any(c in mode_arg for c in ("w", "a", "x", "+")):
                    add("LOW", "filesystem", ln, f"Opens file for writing (mode='{mode_arg}')", "SHIELD-AST-FS-WRITE")
            elif fn_name in ("write_text", "write_bytes", "unlink", "rmdir"):
                add("LOW", "filesystem", ln, f"Path write/delete method '.{fn_name}()'", "SHIELD-AST-FS-WRITE")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value
            if len(val) <= 600 and SENSITIVE_PATH_RE.search(val):
                add("CRITICAL", "secret_access", ln, "References sensitive credential/Strongbox path in string literal", "SHIELD-SECRET-PATH")

    if has_b64 and has_dynamic_exec:
        add("CRITICAL", "obfuscation", 1, "Combined encoding + dynamic execution/reflection pattern (high obfuscation risk)", "SHIELD-AST-ENCODED-EXEC")

    return findings, caps


def _scan_rules(src: str, rules: List[Tuple[str, str, str, re.Pattern]], strip_css_comments: bool = False) -> Tuple[List[Dict[str, Any]], Set[str]]:
    findings, caps = _scan_unicode_and_entropy(src)
    text = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), src) if strip_css_comments else src
    for idx, line in enumerate(text.splitlines(), 1):
        for sev, cap, msg, pat in rules:
            if pat.search(line):
                findings.append({"severity": sev, "capability": cap, "line": idx, "message": msg})
                caps.add(cap)
    return findings, caps


def is_verified_official_whitelist(file_path: Path, raw_bytes: bytes, base_dir: Optional[Path]) -> bool:
    if base_dir is None:
        return False
    try:
        rel = Path(file_path).resolve().relative_to(Path(base_dir).resolve()).as_posix()
    except Exception:
        return False
    in_official_zone = (rel in OFFICIAL_WHITELIST_PATHS) or any(rel.startswith(pfx) for pfx in OFFICIAL_WHITELIST_PREFIXES)
    if not in_official_zone:
        return False
    man_p = Path(base_dir) / "manifest.json"
    if not man_p.exists():
        return False
    try:
        m = json.loads(man_p.read_text(encoding="utf-8"))
        exp = str((m.get("files") or {}).get(rel) or "").strip().lower()
        if not exp:
            return False
        if hashlib.sha256(raw_bytes).hexdigest() == exp:
            return True
        lf = raw_bytes.replace(b"\r\n", b"\n")
        return hashlib.sha256(lf).hexdigest() == exp or hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest() == exp
    except Exception:
        return False


def load_trust_store(base_dir: Path) -> Dict[str, Any]:
    p = Path(base_dir) / TRUST_STORE_REL
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {"approved": {}, "vt_cache": {}}


def save_trust_store(base_dir: Path, data: Dict[str, Any]) -> None:
    p = Path(base_dir) / TRUST_STORE_REL
    _atomic_write_json(p, data)


def _canonical_pin_payload(filename: str, sha256_hex: str, approved_at: str, note: str) -> bytes:
    return f"pin-v1|{filename}|{sha256_hex}|{approved_at}|{note}".encode("utf-8")


def load_threat_db(base_dir: Optional[Path]) -> Dict[str, Any]:
    """Loads local Bad Scripts & Threat Hash DB, always merging built-in offline malicious pattern signatures."""
    base_patterns = [dict(x) for x in BUILTIN_BAD_SCRIPT_PATTERNS]
    if base_dir is not None:
        p = Path(base_dir) / THREAT_DB_REL
        if p.exists():
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(d, dict):
                    merged_pats = {x["id"]: dict(x) for x in base_patterns}
                    for custom_p in (d.get("patterns") or []):
                        if isinstance(custom_p, dict) and custom_p.get("id") and custom_p.get("pattern"):
                            merged_pats[str(custom_p["id"])] = {
                                "id": str(custom_p["id"])[:64],
                                "severity": str(custom_p.get("severity") or "CRITICAL").upper(),
                                "capability": str(custom_p.get("capability") or "bad_script_db"),
                                "pattern": str(custom_p["pattern"])[:400],
                                "message": str(custom_p.get("message") or "Matched Bad Scripts DB signature.")[:240],
                            }
                    d["patterns"] = list(merged_pats.values())
                    d.setdefault("patterns_version", "2.0.0")
                    d.setdefault("hashes", {})
                    return d
            except Exception:
                pass
    return {
        "updated_at": "builtin-offline",
        "source": "FieldkitLLM Built-In Bad Scripts DB",
        "patterns_version": "2.0.0",
        "hashes": {},
        "patterns": base_patterns,
    }


def _scan_bad_script_db_patterns(src: str, base_dir: Optional[Path]) -> Tuple[List[Dict[str, Any]], Set[str]]:
    """Evaluates the updatable Bad Scripts & Malicious Parameters signature DB against script text."""
    findings: List[Dict[str, Any]] = []
    caps: Set[str] = set()
    tdb = load_threat_db(base_dir)
    for item in (tdb.get("patterns") or [])[:256]:
        if not isinstance(item, dict) or not item.get("pattern"):
            continue
        try:
            rx = re.compile(str(item["pattern"]), re.IGNORECASE)
        except re.error:
            continue
        m = rx.search(src)
        if m:
            ln = src[:m.start()].count("\n") + 1
            sev = str(item.get("severity") or "CRITICAL").upper()
            if sev not in RISK_ORDER:
                sev = "CRITICAL"
            cap = str(item.get("capability") or "bad_script_db")
            findings.append({
                "rule_id": str(item.get("id") or "BADDB-RULE"),
                "severity": sev,
                "capability": cap,
                "line": ln,
                "message": str(item.get("message") or "Matched Bad Scripts DB signature."),
            })
            caps.add(cap)
    return findings, caps


def classify_warning_tier(
    risk: str,
    *,
    whitelisted: bool,
    approved: bool,
    pin_tampered: bool,
    caps: Set[str],
) -> Dict[str, Any]:
    """
    Computes Fieldkit LLM's 3-Tier Traffic-Light Verdict:
      - 'green'  : Official Fieldkit LLM shipped whitelist or clean/read-only script (no prompt needed).
      - 'yellow' : Third-party script that modifies system/files/network/subprocesses -> ask user to continue.
      - 'red'    : Malicious code / Bad Scripts DB match / credential theft / tampered pin -> hard quarantine.
    """
    hard_malicious = bool(
        pin_tampered
        or "malware_hash" in caps
        or "virustotal_flag" in caps
        or "bad_script_db" in caps
        or "secret_access" in caps
        or "prompt_hijack" in caps
        or risk == "CRITICAL"
    )
    if whitelisted and not pin_tampered and "malware_hash" not in caps and "virustotal_flag" not in caps:
        return {
            "warning_tier": "green",
            "requires_confirmation": False,
            "warning_title": "Verified Official Fieldkit LLM Asset",
            "warning_prompt": "Cryptographically matched against manifest.json SHA-256 whitelist.",
        }
    if hard_malicious:
        return {
            "warning_tier": "red",
            "requires_confirmation": not approved,
            "warning_title": "RED ALERT - Malicious or High-Danger Code Blocked",
            "warning_prompt": "Script Shield flagged straight-up malicious code, credential theft, or a Bad Scripts DB signature. Quarantined by default; inspect findings before any manual override.",
        }
    if risk in ("MEDIUM", "HIGH") or bool(caps & {"filesystem", "subprocess", "network", "os_input", "persistence", "system_modify"}):
        return {
            "warning_tier": "yellow",
            "requires_confirmation": not approved,
            "warning_title": "YELLOW WARNING - Modifies System or Accesses Host/Network",
            "warning_prompt": "This tool modifies local files, runs OS/package commands, or makes external network requests. Review its capabilities - do you want to continue and trust this script?",
        }
    return {
        "warning_tier": "green",
        "requires_confirmation": False,
        "warning_title": "Clean / Read-Only Script",
        "warning_prompt": "No system-modifying or malicious patterns detected.",
    }


def save_threat_db(base_dir: Path, data: Dict[str, Any]) -> None:
    p = Path(base_dir) / THREAT_DB_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def update_local_threat_db(base_dir: Path, offline_mode: bool = False) -> Dict[str, Any]:
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON — disable Offline Mode to update the local Threat Hash DB."}
    db = load_threat_db(base_dir)
    hashes: Dict[str, str] = dict(db.get("hashes") or {})
    added = 0
    url = "https://bazaar.abuse.ch/export/txt/sha256/recent/"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "FieldkitLLM-ScriptShield/12.0"})
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            txt = resp.read().decode("utf-8", errors="replace")
        for ln in txt.splitlines():
            s = ln.strip().lower()
            if len(s) == 64 and re.fullmatch(r"[0-9a-f]{64}", s):
                if s not in hashes:
                    hashes[s] = "MalwareBazaar recent SHA-256"
                    added += 1
        if len(hashes) > 5000:
            keys = list(hashes.keys())[-5000:]
            hashes = {k: hashes[k] for k in keys}
        db["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        db["source"] = "MalwareBazaar SHA-256 Feed + Local VT Cache"
        db["hashes"] = hashes
        db["patterns_version"] = str(db.get("patterns_version") or "2.0.0")
        db["patterns"] = db.get("patterns") or [dict(x) for x in BUILTIN_BAD_SCRIPT_PATTERNS]
        save_threat_db(base_dir, db)
        return {
            "ok": True,
            "added": added,
            "total_hashes": len(hashes),
            "total_patterns": len(db["patterns"]),
            "patterns_version": db["patterns_version"],
            "updated_at": db["updated_at"],
            "summary": f"Bad Scripts & Threat DB updated: +{added} new hash(es) ({len(hashes)} hashes + {len(db['patterns'])} malicious pattern rules cached in stock_vault/threat_hashes.json).",
        }
    except Exception as exc:
        return {"ok": False, "error": f"Could not refresh public Threat Hash DB ({exc}). Local offline AST/Entropy Shield remains 100% active."}


def approve_script_hash(
    base_dir: Path,
    file_path: Path,
    note: str = "Approved by user",
    strongbox: Any = None,
) -> Dict[str, Any]:
    p = Path(file_path).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"File not found: {p.name}"}
    sb = _resolve_strongbox(strongbox)
    sb_enabled = bool(sb is not None and sb.is_enabled())
    if sb_enabled and not sb.is_unlocked():
        return {"ok": False, "error": "Unlock Strongbox first to cryptographically pin script approval."}

    sha = compute_file_sha256(p)
    approved_at = time.strftime("%Y-%m-%d %H:%M:%S")
    clean_note = str(note or "Approved by user")[:160]
    approved_caps: List[str] = []
    try:
        _pre_src = p.read_bytes().decode("utf-8", errors="replace")
        if p.suffix.lower() == ".py":
            _, _c1 = _scan_python_ast(_pre_src, p.name)
        else:
            _, _c1 = _scan_rules(_pre_src, POLYGLOT_RULES, strip_css_comments=False)
        _, _c2 = _scan_tool_instruction_fields(_pre_src)
        _, _c3 = _scan_bad_script_db_patterns(_pre_src, base_dir)
        approved_caps = sorted(_c1 | _c2 | _c3)
    except Exception:
        approved_caps = []
    entry: Dict[str, Any] = {
        "sha256": sha,
        "approved_at": approved_at,
        "note": clean_note,
        "status": "approved",
        "approved_capabilities": approved_caps,
        "strongbox_verified": False,
        "strongbox_mac": "",
    }
    if sb_enabled:
        mac = sb.sign_metadata_hmac(SHIELD_PIN_DOMAIN, _canonical_pin_payload(p.name, sha, approved_at, clean_note))
        if not mac:
            return {"ok": False, "error": "Failed to sign script SHA-256 pin with Strongbox MVK."}
        entry["strongbox_verified"] = True
        entry["strongbox_mac"] = mac

    store = load_trust_store(base_dir)
    store.setdefault("approved", {})[p.name] = entry
    (store.get("tampered") or {}).pop(p.name, None)
    save_trust_store(base_dir, store)
    return {
        "ok": True,
        "file": p.name,
        "sha256": sha,
        "strongbox_verified": entry["strongbox_verified"],
    }


def revoke_script_hash(base_dir: Path, filename: str) -> Dict[str, Any]:
    store = load_trust_store(base_dir)
    fn = Path(filename).name
    removed = bool((store.get("approved") or {}).pop(fn, None))
    (store.get("tampered") or {}).pop(fn, None)
    save_trust_store(base_dir, store)
    return {"ok": True, "file": fn, "revoked": removed}


def scan_asset_file(
    file_path: Path,
    asset_kind: str = "tool",
    base_dir: Optional[Path] = None,
    strongbox: Any = None,
) -> Dict[str, Any]:
    p = Path(file_path).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "error": f"File not found: {p}", "risk_level": "CRITICAL", "quarantined": True}
    raw_bytes = p.read_bytes()
    sha = hashlib.sha256(raw_bytes).hexdigest()
    src = raw_bytes.decode("utf-8", errors="replace")

    kind = str(asset_kind or "tool").strip().lower()
    if kind == "theme":
        findings, caps = _scan_rules(src, THEME_HAZARD_RULES, strip_css_comments=(p.suffix.lower() == ".css"))
    elif kind == "mode":
        findings, caps = _scan_rules(src, MODE_INJECTION_RULES, strip_css_comments=False)
    else:
        if p.suffix.lower() == ".py":
            findings, caps = _scan_python_ast(src, p.name)
        else:
            findings, caps = _scan_rules(src, POLYGLOT_RULES, strip_css_comments=False)
        inst_f, inst_c = _scan_tool_instruction_fields(src)
        findings.extend(inst_f)
        caps.update(inst_c)
        bd_f, bd_c = _scan_bad_script_db_patterns(src, base_dir)
        findings.extend(bd_f)
        caps.update(bd_c)

    vt_cached = None
    approved = False
    pin_tampered = False
    strongbox_verified = False
    added_capabilities: List[str] = []
    sb = _resolve_strongbox(strongbox)
    sb_enabled = bool(sb is not None and sb.is_enabled())
    sb_unlocked = bool(sb_enabled and sb.is_unlocked())

    if base_dir is not None:
        tdb = load_threat_db(base_dir)
        hit_reason = (tdb.get("hashes") or {}).get(sha)
        if hit_reason:
            findings.append({
                "rule_id": "SHIELD-THREAT-DB",
                "severity": "CRITICAL",
                "capability": "malware_hash",
                "line": 1,
                "message": f"SHA-256 matches known threat DB ({hit_reason})!",
            })
            caps.add("malware_hash")
        store = load_trust_store(base_dir)
        ap = (store.get("approved") or {}).get(p.name)
        tampered_rec = (store.get("tampered") or {}).get(p.name)

        if isinstance(ap, dict) and ap.get("sha256"):
            pinned_sha = str(ap.get("sha256") or "")
            if pinned_sha != sha:
                # Single-byte modification on disk: invalidate approval & check capability escalation!
                pin_tampered = True
                approved = False
                prev_caps = set(str(x) for x in (ap.get("approved_capabilities") or []))
                added_capabilities = sorted(c for c in caps if c not in prev_caps and c != "pin_tamper")
                findings.append({
                    "rule_id": "SHIELD-PIN-TAMPER",
                    "severity": "CRITICAL",
                    "capability": "pin_tamper",
                    "line": 1,
                    "message": (
                        f"SHA-256 content pin mismatch for '{p.name}' "
                        f"(expected {pinned_sha[:12]}..., got {sha[:12]}...) — "
                        "approval invalidated and script quarantined for fresh scan!"
                    ),
                })
                if added_capabilities:
                    findings.append({
                        "rule_id": "SHIELD-CAPABILITY-ESCALATION",
                        "severity": "CRITICAL",
                        "capability": "capability_escalation",
                        "line": 1,
                        "message": (
                            f"Capability-diff alert: updated '{p.name}' requests NEW capabilities "
                            f"({', '.join(added_capabilities)}) not present when originally approved!"
                        ),
                    })
                    caps.add("capability_escalation")
                caps.add("pin_tamper")
                store.setdefault("approved", {}).pop(p.name, None)
                store.setdefault("tampered", {})[p.name] = {
                    "expected_sha256": pinned_sha,
                    "observed_sha256": sha,
                    "invalidated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "reason": "sha256_mismatch",
                }
                save_trust_store(base_dir, store)
            else:
                # Hash matches disk: verify Strongbox-authenticated metadata MAC if Strongbox is enabled or pin claims Strongbox verification
                needs_sb_mac = sb_enabled or bool(ap.get("strongbox_verified"))
                if needs_sb_mac:
                    if not sb_unlocked:
                        pin_tampered = True
                        approved = False
                        findings.append({
                            "rule_id": "SHIELD-PIN-LOCKED",
                            "severity": "CRITICAL",
                            "capability": "pin_tamper",
                            "line": 1,
                            "message": f"Cannot verify Strongbox-signed SHA-256 pin for '{p.name}' while Strongbox is locked/unavailable.",
                        })
                        caps.add("pin_tamper")
                    else:
                        canonical = _canonical_pin_payload(
                            p.name,
                            pinned_sha,
                            str(ap.get("approved_at") or ""),
                            str(ap.get("note") or ""),
                        )
                        mac_ok = sb.verify_metadata_hmac(
                            SHIELD_PIN_DOMAIN,
                            canonical,
                            str(ap.get("strongbox_mac") or ""),
                        )
                        if mac_ok:
                            approved = True
                            strongbox_verified = True
                        else:
                            pin_tampered = True
                            approved = False
                            findings.append({
                                "rule_id": "SHIELD-PIN-MAC-INVALID",
                                "severity": "CRITICAL",
                                "capability": "pin_tamper",
                                "line": 1,
                                "message": f"Strongbox HMAC signature verification FAILED for '{p.name}' trust pin (metadata tampered on disk)!",
                            })
                            caps.add("pin_tamper")
                            store.setdefault("approved", {}).pop(p.name, None)
                            store.setdefault("tampered", {})[p.name] = {
                                "expected_sha256": pinned_sha,
                                "observed_sha256": sha,
                                "invalidated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                                "reason": "strongbox_mac_invalid",
                            }
                            save_trust_store(base_dir, store)
                else:
                    approved = True
        elif isinstance(tampered_rec, dict):
            # Previously tampered & invalidated — stays quarantined until explicitly re-approved!
            pin_tampered = True
            approved = False
            findings.append({
                "rule_id": "SHIELD-PIN-QUARANTINED",
                "severity": "CRITICAL",
                "capability": "pin_tamper",
                "line": 1,
                "message": f"'{p.name}' was previously invalidated due to SHA-256 pin tamper ({tampered_rec.get('reason', 'tampered')}); re-scan and re-approve required.",
            })
            caps.add("pin_tamper")

        try:
            from fieldkit import vt_cache as _vtc
            vt_cached = _vtc.get_cached_verdict(base_dir, sha, allow_stale=True)
        except Exception:
            vt_cached = None
        if vt_cached is None:
            vt_cached = (store.get("vt_cache") or {}).get(sha)
        if isinstance(vt_cached, dict) and vt_cached.get("verdict") == "MALICIOUS":
            findings.append({
                "rule_id": "SHIELD-VT-MALICIOUS",
                "severity": "CRITICAL",
                "capability": "virustotal_flag",
                "line": 1,
                "message": f"Flagged MALICIOUS by VirusTotal ({vt_cached.get('malicious', 1)} engine(s))!",
            })
            caps.add("virustotal_flag")

    seen = set()
    uniq_findings: List[Dict[str, Any]] = []
    for f in findings:
        if "rule_id" not in f:
            f = {"rule_id": f"SHIELD-{str(f.get('capability') or 'RULE').upper()}", **f}
        k = (f["severity"], f["capability"], f["line"], f["message"])
        if k not in seen:
            seen.add(k)
            uniq_findings.append(f)
    uniq_findings.sort(key=lambda x: (-RISK_ORDER.get(x["severity"], 0), x["line"]))

    risk = "CLEAN"
    for f in uniq_findings:
        risk = _max_risk(risk, f["severity"])

    whitelisted = is_verified_official_whitelist(p, raw_bytes, base_dir)
    tier_info = classify_warning_tier(
        risk,
        whitelisted=whitelisted,
        approved=approved,
        pin_tampered=pin_tampered,
        caps=caps,
    )
    if whitelisted and not pin_tampered and "malware_hash" not in caps and "virustotal_flag" not in caps:
        quarantined = False
    else:
        quarantined = bool(pin_tampered or ((risk == "CRITICAL") and (not approved)))

    return {
        "ok": True,
        "kind": kind,
        "file": p.name,
        "sha256": sha,
        "risk_level": risk,
        "warning_tier": tier_info["warning_tier"],
        "warning_title": tier_info["warning_title"],
        "warning_prompt": tier_info["warning_prompt"],
        "requires_confirmation": tier_info["requires_confirmation"],
        "capabilities": sorted(caps),
        "added_capabilities": added_capabilities,
        "findings": uniq_findings[:30],
        "finding_count": len(uniq_findings),
        "approved": approved,
        "pin_tampered": pin_tampered,
        "strongbox_verified": strongbox_verified,
        "whitelisted": whitelisted,
        "quarantined": quarantined,
        "virustotal": vt_cached,
    }


def scan_source_text(
    src: str,
    filename: str = "script.py",
    asset_kind: str = "tool",
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Zero-write static Aries Script Shield scan on in-memory source text (used by .avspack.zip inspector)."""
    text = str(src or "")
    fname = Path(str(filename or "script.py")).name
    suffix = Path(fname).suffix.lower()
    kind = str(asset_kind or "tool").strip().lower()
    if kind == "theme":
        findings, caps = _scan_rules(text, THEME_HAZARD_RULES, strip_css_comments=(suffix == ".css"))
    elif kind == "mode":
        findings, caps = _scan_rules(text, MODE_INJECTION_RULES, strip_css_comments=False)
    else:
        if suffix == ".py":
            findings, caps = _scan_python_ast(text, fname)
        else:
            findings, caps = _scan_rules(text, POLYGLOT_RULES, strip_css_comments=False)
        inst_f, inst_c = _scan_tool_instruction_fields(text)
        findings.extend(inst_f)
        caps.update(inst_c)

    raw_bytes = text.encode("utf-8", errors="replace")
    sha = hashlib.sha256(raw_bytes).hexdigest()
    if base_dir is not None:
        hit_reason = (load_threat_db(base_dir).get("hashes") or {}).get(sha)
        if hit_reason:
            findings.append({
                "rule_id": "SHIELD-THREAT-DB",
                "severity": "CRITICAL",
                "capability": "malware_hash",
                "line": 1,
                "message": f"SHA-256 matches known threat DB ({hit_reason})!",
            })
            caps.add("malware_hash")

    risk = "CLEAN"
    for f in findings:
        risk = _max_risk(risk, str(f.get("severity") or "CLEAN"))
    return {
        "ok": True,
        "kind": kind,
        "file": fname,
        "sha256": sha,
        "risk_level": risk,
        "capabilities": sorted(caps),
        "findings": findings[:30],
        "finding_count": len(findings),
    }


def scan_script_file(file_path: Path, base_dir: Optional[Path] = None, strongbox: Any = None) -> Dict[str, Any]:
    return scan_asset_file(file_path, asset_kind="tool", base_dir=base_dir, strongbox=strongbox)


def check_virustotal_hash(
    file_path: Path,
    api_key: str,
    base_dir: Optional[Path] = None,
    offline_mode: bool = False,
    *,
    ttl_sec: float = 48 * 3600,
    allow_cached_offline: bool = True,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    p = Path(file_path).resolve()
    if not p.exists():
        return {"ok": False, "error": f"File not found: {p.name}"}

    sha = compute_file_sha256(p)
    from fieldkit import vt_cache as _vtc

    out = _vtc.lookup_hash_with_cache(
        sha,
        api_key=api_key,
        base_dir=base_dir,
        file_name=p.name,
        offline_mode=bool(offline_mode),
        ttl_sec=float(ttl_sec),
        allow_cached_offline=bool(allow_cached_offline),
        force_refresh=bool(force_refresh),
    )

    if base_dir is not None and out.get("ok") and not out.get("queued"):
        try:
            if out.get("verdict") == "MALICIOUS":
                tdb = load_threat_db(base_dir)
                tdb.setdefault("hashes", {})[sha] = f"VirusTotal ({out.get('malicious', 1)} engines)"
                save_threat_db(base_dir, tdb)
        except Exception:
            pass
    return out


def drain_virustotal_queue(
    base_dir: Path,
    api_key: str,
    *,
    offline_mode: bool = False,
    max_items: int = 4,
) -> Dict[str, Any]:
    from fieldkit import vt_cache as _vtc

    def _on_mal(sha_hit: str, res_hit: Dict[str, Any]) -> None:
        tdb = load_threat_db(base_dir)
        tdb.setdefault("hashes", {})[sha_hit] = f"VirusTotal ({res_hit.get('malicious', 1)} engines)"
        save_threat_db(base_dir, tdb)

    return _vtc.drain_offline_queue(
        base_dir,
        api_key,
        offline_mode=bool(offline_mode),
        max_items=int(max_items),
        on_malicious=_on_mal,
    )


def get_virustotal_cache_status(base_dir: Path) -> Dict[str, Any]:
    from fieldkit import vt_cache as _vtc
    return _vtc.get_vt_queue_status(base_dir)

def detect_local_av_tools(custom_av_path: str = "") -> Dict[str, Any]:
    detected: List[Dict[str, Any]] = []
    if custom_av_path and Path(custom_av_path).exists():
        detected.append({"id": "custom", "name": f"Custom Scanner ({Path(custom_av_path).name})", "path": str(Path(custom_av_path)), "mode": "cli"})

    if os.name == "nt":
        pf = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        mb_cands = [
            pf / "Malwarebytes" / "Anti-Malware" / "mbam.exe",
            pf / "Malwarebytes" / "Anti-Malware" / "malwarebytes_assistant.exe",
        ]
        for mb in mb_cands:
            if mb.exists():
                detected.append({
                    "id": "malwarebytes",
                    "name": "Malwarebytes (Free / Desktop)",
                    "path": str(mb),
                    "mode": "gui_handoff",
                    "note": "Malwarebytes Free uses GUI/context-menu scanning (CLI flags require paid Malwarebytes Toolset). Click Local AV to reveal the file & open Malwarebytes.",
                })
                break
    elif sys.platform == "darwin":
        mb_mac = Path("/Applications/Malwarebytes.app")
        if mb_mac.exists():
            detected.append({"id": "malwarebytes", "name": "Malwarebytes for Mac", "path": str(mb_mac), "mode": "gui_handoff"})

    clam = shutil.which("clamscan")
    if clam:
        detected.append({"id": "clamav", "name": "ClamAV (Offline CLI)", "path": clam, "mode": "cli"})

    return {
        "ok": True,
        "recommended": {
            "name": "Malwarebytes Free",
            "url": "https://www.malwarebytes.com/",
            "reason": "Free on-demand virus scanner & quarantine vault — pair with AVS Script Shield + BYOK VirusTotal hash checks to isolate & dispatch flagged files cleanly.",
        },
        "detected": detected,
    }


def dispatch_local_av_handoff(file_path: Path, custom_av_path: str = "", launch_gui: bool = False) -> Dict[str, Any]:
    p = Path(file_path).resolve()
    if not p.exists():
        return {"ok": False, "error": f"File not found: {p.name}"}
    info = detect_local_av_tools(custom_av_path=custom_av_path)
    det = info.get("detected") or []

    for tool in det:
        if tool.get("mode") == "cli" and tool.get("path"):
            exe = tool["path"]
            argv = [exe, "--no-summary", str(p)] if tool["id"] == "clamav" else [exe, str(p)]
            try:
                r = subprocess.run(argv, capture_output=True, text=True, timeout=30)
                out_txt = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()[:800]
                return {
                    "ok": True,
                    "engine": tool["name"],
                    "mode": "cli",
                    "clean": (r.returncode == 0),
                    "summary": f"{tool['name']}: {'CLEAN (0 threats)' if r.returncode == 0 else 'THREAT / WARNING FLAGGED!'}",
                    "raw": out_txt,
                }
            except Exception as exc:
                return {"ok": False, "engine": tool["name"], "error": str(exc)}

    mb_tool = next((t for t in det if t.get("id") == "malwarebytes"), None)
    if launch_gui:
        try:
            if os.name == "nt":
                subprocess.Popen(["explorer", "/select,", str(p)])
                if mb_tool and Path(mb_tool["path"]).exists():
                    subprocess.Popen([mb_tool["path"]])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(p)])
                if mb_tool:
                    subprocess.Popen(["open", "-a", "Malwarebytes"])
            else:
                subprocess.Popen(["xdg-open", str(p.parent)])
        except Exception:
            pass
    return {
        "ok": True,
        "engine": mb_tool["name"] if mb_tool else "Local AV Handoff (Recommended: Malwarebytes Free)",
        "mode": "gui_handoff",
        "malwarebytes_installed": bool(mb_tool),
        "file_path": str(p),
        "summary": (
            f"Revealed '{p.name}' in File Explorer & opened Malwarebytes — right-click the file -> Scan with Malwarebytes (or quarantine it)."
            if mb_tool
            else f"Revealed '{p.name}' in File Explorer so you can scan it with your preferred antivirus (we recommend Malwarebytes Free: malwarebytes.com, or ClamAV on Linux)."
        ),
    }


def _cli_main(argv: List[str]) -> int:
    if len(argv) >= 2 and argv[0] in ("scan", "check", "audit"):
        all_clean = True
        for a in argv[1:]:
            p = Path(a)
            kind = "theme" if p.suffix.lower() == ".css" else ("mode" if "custom_modes" in p.parts else "tool")
            res = scan_asset_file(p, asset_kind=kind, base_dir=Path(__file__).resolve().parent.parent)
            if not res.get("ok"):
                all_clean = False
                print(f"[FAIL] {a}: {res.get('error')}")
                continue
            tier = str(res.get("warning_tier") or "green").upper()
            wl_tag = " · WHITELISTED" if res.get("whitelisted") else ""
            q_tag = " · QUARANTINED" if res.get("quarantined") else (" · CONFIRM" if res.get("requires_confirmation") else "")
            print(f"[{tier}{wl_tag}{q_tag} | {res['risk_level']}] {res['file']} ({kind}, sha256={res['sha256'][:12]}...) · caps={res['capabilities'] or ['none']}")
            if res.get("warning_prompt"):
                print(f"  Verdict: {res.get('warning_title')} — {res.get('warning_prompt')}")
            if res.get("added_capabilities"):
                print(f"  Capability Diff (+NEW): {res['added_capabilities']}")
            for f in res.get("findings") or []:
                print(f"  L{f['line']:4d} [{f['severity']}] ({f['capability']}) {f['message']}")
            if res.get("quarantined"):
                all_clean = False
        return 0 if all_clean else 2
    print("Usage: python -m fieldkit.script_shield scan <custom_tools_or_theme_or_mode_file>")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
