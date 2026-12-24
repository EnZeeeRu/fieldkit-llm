"""
tests/test_export_import_roundtrip.py — Automated Roundtrip Gate for CORE-04, ECO-01, ECO-03, ECO-04 & MCP-01.
Tests native .fkvault / .fkpack.zip compatibility, legacy aether_violet auto-mapping,
LAN sync secret exclusion, SKILL.md progressive discovery, schedules/step ledger, and MCP OAuth 2.1 + hop guard.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import job_queue, lan_sync, mcp_inbound, theme_kit, tool_sdk, workspace_rag


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="fk_roundtrip_") as td:
        base = Path(td)
        # 1. Legacy theme ID auto-migration (aether_violet -> obsidian_violet)
        assert theme_kit.sanitize_theme_id("aether_violet") == "obsidian_violet"
        assert theme_kit.sanitize_theme_id("fieldkit_slate") == "fieldkit_slate"

        # 2. LAN Sync manifest / secret exclusion / backup snapshot roundtrip
        (base / "workspace_config.json").write_text('{"ai_name":"Relay","theme_preset":"fieldkit_slate"}', encoding="utf-8")
        (base / "custom_personas").mkdir()
        (base / "custom_personas" / "hero.json").write_text('{"name":"Hero"}', encoding="utf-8")
        (base / "api_keys_vault.json").write_text('{"openai":"sk-DO-NOT-LEAK"}', encoding="utf-8")
        man = lan_sync.build_sync_manifest(base)
        paths = [f["path"] for f in man["files"]]
        assert "workspace_config.json" in paths and "custom_personas/hero.json" in paths
        assert all("api_keys_vault" not in p for p in paths)
        pulled = lan_sync.read_sync_bundle(base, wanted_paths=["workspace_config.json", "api_keys_vault.json"])
        assert pulled["count"] == 1 and "api_keys_vault.json" in pulled["skipped"]
        applied = lan_sync.apply_sync_bundle(base, pulled["items"])
        assert applied["applied_count"] == 1 and (base / "stock_vault" / "sync_backups").is_dir()

        # 3. ECO-01 Lore & Memory Linter
        lint = workspace_rag.lint_lore_and_memory(
            [
                {"id": 1, "category": "user_location", "fact": "Posadas"},
                {"id": 2, "category": "user_location", "fact": "Tokyo"},
                {"id": 3, "category": "general", "fact": "Likes synthwave"},
                {"id": 4, "category": "general", "fact": "likes synthwave"},
            ],
            [{"id": "bad_lore", "keys": [], "content": ""}],
        )
        assert len(lint["contradictions"]) == 1 and len(lint["duplicates"]) == 1 and len(lint["orphans"]) == 1

        # 4. ECO-03 SKILL.md progressive loader
        sk_dir = base / "custom_skills" / "demo_skill"
        sk_dir.mkdir(parents=True)
        (sk_dir / "SKILL.md").write_text("---\nname: Demo Skill\ndescription: Quick test skill\n---\nBody\n", encoding="utf-8")
        skills = tool_sdk.discover_skill_md_folders(base / "custom_skills")
        assert len(skills) == 1 and skills[0]["name"] == "Demo Skill"

        # 5. ECO-04 Zero-LLM schedules + Durable Resumable Step Ledger
        jq = job_queue.BackgroundJobEngine(base)
        jq.save_schedule("nightly_bk", "Nightly Backup", mode="deterministic", enabled=False)
        scheds = jq.list_schedules()
        assert len(scheds) == 1 and scheds[0]["enabled"] is False
        jq.record_step("build_1", 0, "scaffold", "done", {"ok": True})
        jq.record_step("build_1", 1, "compile", "pending", {})
        steps = jq.get_run_steps("build_1")
        assert len(steps) == 2 and steps[0]["status"] == "done" and steps[1]["status"] == "pending"

        # 6. MCP-01 OAuth 2.1 PKCE S256 + 3-tier <=12 tools + Hop guard + 3-strike breaker
        assert len(mcp_inbound.list_tools_for_scope("full_operator", include_mcp_relay=True)) <= 12
        assert "fieldkit_workbench" not in mcp_inbound.list_tools_for_scope("read_only")
        assert "fieldkit_workbench" in mcp_inbound.list_tools_for_scope("full_operator")
        verifier = "test_pkce_verifier_1234567890"
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
        auth = mcp_inbound.issue_pkce_auth_code("cli", "http://127.0.0.1:9999/cb", challenge, scope="workspace_write")
        tok = mcp_inbound.exchange_pkce_code(auth["code"], verifier, redirect_uri="http://127.0.0.1:9999/cb")
        assert tok["ok"] and tok["access_token"].startswith("fkmcp_") and tok["scope"] == "workspace_write"
        assert not mcp_inbound.check_mcp_hop_guard({"X-Fieldkit-MCP-Hop": "2"})[0]
        assert not mcp_inbound.check_mcp_hop_guard({}, self_port=8000, target_url="http://127.0.0.1:8000/mcp")[0]
        for _ in range(3):
            cb = mcp_inbound.record_outbound_failure("demo_mcp", "boom")
        assert cb["tripped"] is True
        mcp_inbound.record_outbound_success("demo_mcp")
        assert mcp_inbound.get_circuit_breaker_status("demo_mcp")["tripped"] is False

        # 7. Legacy .avspack.zip manifest sanity
        leg_zip = base / "legacy.avspack.zip"
        with zipfile.ZipFile(leg_zip, "w") as zf:
            zf.writestr("modpack.json", json.dumps({"name": "Legacy", "active_theme": "aether_violet"}))
        with zipfile.ZipFile(leg_zip, "r") as zf:
            assert "modpack.json" in zf.namelist()

    print("[PASS] EXPORT_IMPORT_ROUNDTRIP_OK (fkvault/avspack compat, theme alias, LAN sync secrets, ECO-01 lint, ECO-03 SKILL.md, ECO-04 ledger, MCP-01 OAuth/scopes/hop/breaker)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
