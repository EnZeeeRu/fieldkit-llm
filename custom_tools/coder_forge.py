"""
custom_tools/coder_forge.py — Official Fieldkit LLM Coder & Behavioral Sandbox Plugin (`Forge`).
Provides:
  - `@coder` / `/forge` (`forge_sandbox_run`): Run Python snippets inside the strictly contained
    Behavioral Sandbox (secret-stripped env, audit-hook blocked network/shell/external writes).
  - `@maketool` (`forge_create_tool`): Author, Script-Shield-check, sandbox-test & hot-load
    new `custom_tools/<name>.py` plugins on the fly (follows AOCC.md).
  - `@detonate` (`forge_detonate_audit`): Analyze any script/file via Static FieldOS Script Shield
    + Contained Behavioral Detonation + optional BYOK VirusTotal Hash-Only Lookup!
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from fieldkit.tool_sdk import fieldkit_tool, get_toolbox

PLUGIN_META = {
    "title": "Coder & Behavioral Sandbox (Forge)",
    "codename": "Forge",
    "tag": "coder",
    "version": "1.0.0",
    "author": "Enzeru (EnZeeeRu)",
    "icon": "⚒️",
    "category": "development",
    "description": "Strictly contained Python sandbox runner, AI self-tool builder (AOCC), and behavioral detonation + VirusTotal hash analyzer.",
    "synthesis_hint": "Report sandbox stdout, any trapped behavioral events, and clear pass/blocked verdict.",
    "ai_instructions": "Use forge_sandbox_run for untrusted Python snippets, forge_detonate_audit to audit suspicious scripts/files before running them, and forge_create_tool to build & verify reusable plugins in custom_tools/. Never execute unverified native binaries.",
    "examples": [
        "toolbox.call_tool('forge_sandbox_run', {'code': 'print(2 + 2)'})",
        "toolbox.call_tool('forge_detonate_audit', {'target_or_code': 'custom_tools/my_script.py', 'virustotal': False})",
    ],
}

CONFIG_SCHEMA = [
    {"key": "default_timeout", "type": "slider", "label": "Sandbox Timeout (seconds)", "min": 2, "max": 25, "step": 1, "default": 8},
    {"key": "enable_vt_hash_by_default", "type": "toggle", "label": "Auto-run BYOK VirusTotal Hash Lookup during @detonate", "default": False},
]


@fieldkit_tool(
    name="forge_sandbox_run",
    description="Execute Python code safely inside AVS's strictly contained Behavioral Sandbox (secret-stripped env, blocks network/shell/external writes).",
    trust_tier="safe_auto",
    aliases=("coder", "forge", "sandbox", "run_sandbox"),
    category="development",
    timeout=30,
    tag="coder",
)
def forge_sandbox_run(code: str = "", timeout: float = 8.0, toolbox: Any = None, vault: Any = None) -> Dict[str, Any]:
    from fieldkit import sandbox_lab
    clean = str(code or "").strip()
    if not clean:
        return {"ok": False, "error": "Provide Python code to execute in the contained sandbox."}
    v = toolbox or vault or get_toolbox()
    cfg = v.plugin_config("coder_forge") if (v and hasattr(v, "plugin_config")) else {}
    t_sec = float(timeout or cfg.get("default_timeout") or 8.0)
    base_dir = Path(__file__).resolve().parent.parent
    res = sandbox_lab.run_contained_python(clean, base_dir=base_dir, mode="run", timeout_sec=t_sec)
    out_parts = []
    if res.get("stdout"):
        out_parts.append(f"STDOUT:\n{res['stdout']}")
    if res.get("stderr"):
        out_parts.append(f"STDERR:\n{res['stderr']}")
    if res.get("events"):
        out_parts.append(f"TRAPPED SYSCALLS ({len(res['events'])}): " + "; ".join(f"{e['category']}:{e['event']} ({e['detail']})" for e in res["events"][:5]))
    summary = "\n".join(out_parts) or f"(Completed in {res.get('elapsed_sec')}s with no output)"
    return {"ok": bool(res.get("ok")), "summary": summary, "sandbox": res}


@fieldkit_tool(
    name="forge_create_tool",
    description="Create, Script-Shield-scan, sandbox-verify, and hot-load a new reusable plugin inside custom_tools/<name>.py.",
    trust_tier="safe_auto",
    aliases=("maketool", "build_tool", "new_tool"),
    category="development",
    timeout=30,
    tag="maketool",
)
def forge_create_tool(name: str = "", code: str = "", test_code: str = "", toolbox: Any = None, vault: Any = None) -> Dict[str, Any]:
    v = toolbox or vault or get_toolbox()
    if not str(name or "").strip() or not str(code or "").strip():
        return {"ok": False, "error": "Provide both 'name' and Python 'code' to create a custom tool."}
    if v is not None and hasattr(v, "create_tool"):
        msg = str(v.create_tool(name, code, test_code))
        ok = ("PASSED" in msg) or ("hot-reloaded" in msg)
        return {"ok": ok, "summary": msg}
    return {"ok": False, "error": "Live vault runtime not available to register plugin."}


@fieldkit_tool(
    name="forge_detonate_audit",
    description="Analyze a script file or Python snippet with Static FieldOS Script Shield + Contained Behavioral Detonation + optional BYOK VirusTotal hash lookup.",
    trust_tier="safe_auto",
    aliases=("detonate", "analyze_script", "malware_check"),
    category="security",
    timeout=30,
    tag="detonate",
)
def forge_detonate_audit(target: str = "", virustotal: bool = False, toolbox: Any = None, vault: Any = None) -> Dict[str, Any]:
    from fieldkit import sandbox_lab
    raw = str(target or "").strip()
    if not raw:
        return {"ok": False, "error": "Provide a relative script path (e.g. custom_tools/my_script.py) or Python snippet to analyze."}
    base_dir = Path(__file__).resolve().parent.parent
    v = toolbox or vault or get_toolbox()
    cfg = v.plugin_config("coder_forge") if (v and hasattr(v, "plugin_config")) else {}
    use_vt = bool(virustotal or cfg.get("enable_vt_hash_by_default", False))
    if v is not None and hasattr(v, "sandbox_analyze"):
        res = v.sandbox_analyze(raw, virustotal=use_vt)
    else:
        cand = (base_dir / raw).resolve()
        if (base_dir in cand.parents or cand == base_dir) and cand.exists() and cand.is_file():
            res = sandbox_lab.detonate_and_analyze(base_dir, file_path=cand)
        else:
            res = sandbox_lab.detonate_and_analyze(base_dir, code_str=raw)
    return {"ok": bool(res.get("ok")), "summary": res.get("summary") or res.get("error", ""), "report": res}


def self_test() -> str:
    r1 = forge_sandbox_run("print('FORGE_SANDBOX_ALIVE')")
    assert r1.get("ok") and "FORGE_SANDBOX_ALIVE" in r1.get("summary", ""), f"Forge run failed: {r1}"
    r2 = forge_detonate_audit("import socket; socket.socket().connect(('1.1.1.1', 80))")
    assert r2.get("ok") and "MALICIOUS_OR_HIGH_RISK_BLOCKED" in r2.get("summary", ""), f"Forge detonate failed: {r2}"
    return "CODER_FORGE_OK"
