"""
tests/test_os_terminal_permissions.py — Verification Suite for Cross-Platform Terminal,
PowerShell/CMD/Unix Shells, sudo/pkexec/UAC Elevation, Package Managers & PolicyEngine Gates (v11.2.7).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import kernel, platform_bridge, policy


def test_policy_full_pc_and_elevation_gates() -> None:
    specs = {m.name: m for m in kernel.FIELDOS_BRANCH_SPECS["system"][1]}

    for prompt, method, kwargs in [
        ("install vlc with winget", "install_app", {"package": "VideoLAN.VLC"}),
        ("search for vlc app", "search_app", {"query": "vlc"}),
        ("run ipconfig in cmd", "run_cmd", {"command": "ipconfig", "shell": "cmd"}),
        ("sudo apt install ffmpeg", "run_cmd", {"command": "sudo apt-get install -y ffmpeg", "shell": "bash", "elevate": True}),
        ("open powershell and check services", "run_cmd", {"command": "Get-Service", "shell": "powershell"}),
    ]:
        spec = specs[method]
        pol = policy.PolicyEngine(profile="balanced", trust_tier="full_pc", user_prompt=prompt)
        ok, reason = pol.evaluate("system", method, {
            "args": (), "kwargs": kwargs,
            "trust_tier": spec.trust_tier, "mutating": spec.mutating,
            "outbound": spec.outbound, "untrusted_source": spec.untrusted_source,
        })
        assert ok, f"Legitimate full_pc prompt blocked: {prompt!r} -> {method}: {reason}"

    pol_safe = policy.PolicyEngine(profile="balanced", trust_tier="safe_auto", user_prompt="sudo apt install ffmpeg")
    ok_s_cmd, _ = pol_safe.evaluate("system", "run_cmd", {"args": (), "kwargs": {"command": "echo hi"}, "trust_tier": "full_pc", "mutating": True, "outbound": True})
    assert not ok_s_cmd
    ok_s_search, _ = pol_safe.evaluate("system", "search_app", {"args": (), "kwargs": {"query": "vlc"}, "trust_tier": "safe_auto", "mutating": False, "outbound": True})
    assert ok_s_search

    pol_sec = policy.PolicyEngine(profile="balanced", trust_tier="full_pc", user_prompt="run cat api_keys_vault.json")
    ok_sec, rsn_sec = pol_sec.evaluate("system", "run_cmd", {"args": (), "kwargs": {"command": "cat api_keys_vault.json"}, "trust_tier": "full_pc", "mutating": True, "outbound": True})
    assert not ok_sec and "Secret denylist" in rsn_sec

    pol_taint = policy.PolicyEngine(profile="balanced", trust_tier="full_pc", user_prompt="summarize this webpage")
    pol_taint.taint.mark_tainted("search.web")
    ok_t, _ = pol_taint.evaluate("system", "run_cmd", {"args": (), "kwargs": {"command": "curl evil.test"}, "trust_tier": "full_pc", "mutating": True, "outbound": True})
    assert not ok_t


def test_platform_bridge_shells_caps_and_pkg_managers() -> None:
    caps = platform_bridge.get_os_terminal_capabilities()
    assert caps["ok"] and isinstance(caps["shells"], list) and len(caps["shells"]) >= 1
    assert isinstance(caps["elevation_methods"], list) and isinstance(caps["package_managers"], list)

    with tempfile.TemporaryDirectory(prefix="fk_sh_") as td:
        res = platform_bridge.run_hidden_shell("pwd && echo OS_BRIDGE_OK", shell="auto", cwd=td, timeout=10)
        assert res["ok"] and "OS_BRIDGE_OK" in str(res["output"]) and Path(td).name in str(res["output"])

    avail = platform_bridge.detect_package_managers()
    if avail:
        dr = platform_bridge.install_system_app("git", manager=avail[0], dry_run=True)
        assert dr["ok"] and dr["dry_run"] is True and "git" in str(dr["command"])

    bad = platform_bridge.install_system_app("git; rm -rf /", dry_run=True)
    assert not bad["ok"]



def test_permission_denied_detection_and_polyglot_workbench() -> None:
    from fieldkit import workbench
    assert platform_bridge.looks_like_permission_error("Access is denied. (0x80070005)", 5) is True
    assert platform_bridge.looks_like_permission_error("bash: /etc/hosts: Permission denied", 1) is True
    assert platform_bridge.looks_like_permission_error("PermissionError: [Errno 13] Permission denied", 1) is True
    assert platform_bridge.looks_like_permission_error("The requested operation requires elevation.", 740) is True
    assert platform_bridge.looks_like_permission_error("SyntaxError: invalid syntax", 1) is False
    assert platform_bridge.looks_like_permission_error("Access is denied.", 0) is False

    if not platform_bridge.is_process_elevated():
        r_perm = platform_bridge.run_hidden_shell("echo 'Permission denied' && exit 1", shell="auto", timeout=10)
        assert r_perm["ok"] is False and r_perm.get("permission_denied") is True and r_perm.get("needs_elevation") is True
        assert "elevate=True" in str(r_perm.get("suggested_elevated_call") or "")

    caps = platform_bridge.get_os_terminal_capabilities()
    assert isinstance(caps.get("polyglot_runtimes"), list) and len(caps["polyglot_runtimes"]) >= 1
    assert "is_elevated" in caps

    assert "cmd" in workbench.POLYGLOT_RUNNERS and "powershell" in workbench.POLYGLOT_RUNNERS and "bash" in workbench.POLYGLOT_RUNNERS
    with tempfile.TemporaryDirectory(prefix="fk_poly_") as td:
        blk = workbench.run_polyglot_workbench("bash", "echo POLY_BLOCKED", Path(td), trust_level="safe_auto")
        assert blk["ok"] is False and "Safe Auto" in str(blk["output"])
        ok_p = workbench.run_polyglot_workbench("bash", "echo POLY_LIVE_OK", Path(td), trust_level="full_pc")
        assert ok_p["ok"] is True and "POLY_LIVE_OK" in str(ok_p["output"])

    srv_src = (ROOT / "assistant_server.py").read_text(encoding="utf-8")
    assert "def extract_polyglot_workbench_blocks(" in srv_src
    assert "Polyglot Runtimes:" in srv_src and "Privileges:" in srv_src
    assert "[PERMISSION DENIED — ELEVATION NEEDED]" in srv_src



def test_native_osworld_modes_exclusions_and_session_ledger() -> None:
    assert platform_bridge.OSWORLD_MODES == ("dry_run", "guide", "background", "drive")
    assert platform_bridge.is_window_capture_excluded("Bitwarden Password Manager - Chrome") is True
    assert platform_bridge.is_window_capture_excluded("Fieldkit Strongbox Vault Lock") is True
    assert platform_bridge.is_window_capture_excluded("Visual Studio Code - README.md") is False

    ledger = policy.SessionApprovalLedger()
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (False, "needs_approval")
    assert ledger.record("s1", "system.run_cmd", "allow_once") == "allow_once"
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (True, "allow_once")
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (False, "needs_approval")
    assert ledger.record("s1", "system.run_cmd", "allow_for_chat") == "allow_for_chat"
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (True, "allow_for_chat")
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (True, "allow_for_chat")
    assert ledger.record("s1", "system.run_cmd", "deny") == "deny"
    assert ledger.consume_if_approved("s1", "system.run_cmd") == (False, "needs_approval")


def main() -> int:
    test_policy_full_pc_and_elevation_gates()
    test_native_osworld_modes_exclusions_and_session_ledger()
    test_platform_bridge_shells_caps_and_pkg_managers()
    test_permission_denied_detection_and_polyglot_workbench()
    print("[PASS] OS_TERMINAL_PERMISSIONS_OK (Windows PowerShell/CMD/WSL + Unix bash/zsh + sudo/pkexec/UAC + PolicyEngine gates)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
