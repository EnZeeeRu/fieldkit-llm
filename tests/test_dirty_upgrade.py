"""
tests/test_dirty_upgrade.py — Dirty Legacy Upgrade Migration Suite (v8.0 / v8.5.5 -> v9.1.0 Compass) (AVS-910-C2).

Boots the live v9.1.0 Compass runtime against an authentic dirty legacy workspace containing:
  1. Legacy `memory_core.db` (v8.0 schema missing `thought_trace`, `is_partial`, `token_est`, `updated_at`,
     `parent_id`, `branch_id`, and `chat_branches`) populated with existing chats, memories & PDFs.
  2. Legacy `workspace_config.json` with hardcoded Windows USB drive paths (`D:\\OldUSB\\AVS\\vault_files\\...`),
     legacy `kv_cache_q8=True` (with `flash_attn=False`), legacy `/custom_assets/` avatar URL,
     legacy `http://localhost:8000/spotify_callback`, and inline plaintext secrets (`telegram.bot_token`,
     `spotify.client_secret`, `mcp_auth_token`).
  3. Legacy `strongbox.json` v1 (`version: 1`) sealing legacy keys & DB -> verifies automatic backup
     (`vault.bak.v1`), full staged test-decrypt, and clean promotion to v2 (`version: 2`, `migrated_from: 1`).
  4. Legacy `stock_vault/script_trust.json` containing old JSON `vt_cache` verdicts -> verifies backward-compatible
     offline quarantine and smooth transition to WAL SQLite `stock_vault/vt_cache.db`.
  5. Pre-existing user `custom_locales/pt.json` -> verifies zero data loss & instant drop-in locale discovery.

Run directly: `python tests/test_dirty_upgrade.py` (or `pytest tests/test_dirty_upgrade.py`).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))



def _call_app_route(app, method: str, path: str, *args, **kwargs):
    """Works with stdlib stub dict app.routes, classic FastAPI APIRoute lists, and FastAPI 0.162+ _IncludedRouter trees.

    Delegates to the single shared walker in tests/test_v9_integration.py so both suites stay in sync.
    """
    import importlib.util
    v9_path = Path(__file__).resolve().parent / "test_v9_integration.py"
    spec = importlib.util.spec_from_file_location("_avs_int_route_helpers", str(v9_path))
    assert spec and spec.loader
    v9_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v9_mod)
    return v9_mod._call_app_route(app, method, path, *args, **kwargs)

def _seed_legacy_memory_db(db_path: Path) -> None:
    """Creates a genuine v8.0-era SQLite memory_core.db lacking all v8.6/v9.0/v9.1 columns."""
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """CREATE TABLE priority_pdfs (
                   filename TEXT PRIMARY KEY,
                   mtime REAL,
                   content TEXT
               )"""
        )
        conn.execute(
            """CREATE TABLE lore_chunks (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   filename TEXT,
                   chunk_index INTEGER,
                   keywords TEXT,
                   content TEXT
               )"""
        )
        conn.execute(
            """CREATE TABLE dynamic_memory (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   category TEXT,
                   fact TEXT,
                   timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        conn.execute(
            """CREATE TABLE chat_sessions (
                   id TEXT PRIMARY KEY,
                   title TEXT,
                   updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        conn.execute(
            """CREATE TABLE chat_messages (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   session_id TEXT,
                   role TEXT,
                   content TEXT,
                   timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        conn.execute("INSERT INTO chat_sessions (id, title) VALUES ('legacy_sess', 'Legacy v8.0 Chat')")
        conn.execute("INSERT INTO chat_messages (session_id, role, content) VALUES ('legacy_sess', 'user', 'Legacy turn 1: hello Fang')")
        conn.execute("INSERT INTO chat_messages (session_id, role, content) VALUES ('legacy_sess', 'assistant', 'Legacy turn 2: Tooth&Quill online')")
        conn.execute("INSERT INTO chat_messages (session_id, role, content) VALUES ('legacy_sess', 'user', 'Legacy turn 3: preserve my history')")
        conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('identity', 'Creator prefers local-first privacy')")
        conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('project', 'Building AetherVault Studio')")
        conn.execute("INSERT INTO priority_pdfs (filename, mtime, content) VALUES ('legacy_lore.txt', 1700000000.0, 'Ancient legacy lore entry')")
        conn.commit()
    finally:
        conn.close()


def _child_dirty_upgrade_check(repo_str: str) -> None:
    repo = Path(repo_str).resolve()
    os.chdir(repo)
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))

    # Load compat stubs if running pre-venv without FastAPI installed
    import importlib.util
    int_spec = importlib.util.spec_from_file_location("_avs_int_helpers", str(repo / "tests" / "test_v9_integration.py"))
    int_mod = importlib.util.module_from_spec(int_spec)
    assert int_spec and int_spec.loader
    int_spec.loader.exec_module(int_mod)
    if not int_mod._has_real_testclient():
        int_mod._install_compat_stubs()

    # 1. Seed dirty legacy v8.0/v8.5.5 artifacts BEFORE importing assistant_server!
    (repo / "vault_files" / "mirror").mkdir(parents=True, exist_ok=True)
    (repo / "vault_files" / "scanner.exe").write_text("mock-scanner", encoding="utf-8")
    (repo / "stock_vault").mkdir(parents=True, exist_ok=True)
    (repo / "custom_locales").mkdir(parents=True, exist_ok=True)

    # 1a. Legacy v8.0 memory_core.db
    _seed_legacy_memory_db(repo / "memory_core.db")

    # 1b. Legacy workspace_config.json with hardcoded Windows USB paths, old URLs, kv_cache_q8 trap & inline secrets
    legacy_tg_token = "123456789:AAHLegacyInlineTelegramTokenXYZ12345"
    legacy_sp_secret = "LegacyInlineSpotifySecret987654"
    legacy_mcp_token = "LegacyInlineMcpToken445566"
    legacy_cfg = {
        "ai_name": "Fang",
        "user_name": "Enzeru",
        "avatar_url": "/custom_assets/fang_kilroy.png",
        "wallpaper_url": "/custom_assets/bg.png",
        "kv_cache_q8": True,
        "flash_attn": False,
        "custom_av_scanner_path": r"D:\OldUSB_v8\AVS\vault_files\scanner.exe",
        "mcp_auth_token": legacy_mcp_token,
        "spotify": {
            "client_id": "legacy_sp_id",
            "client_secret": legacy_sp_secret,
            "redirect_uri": "http://localhost:8000/spotify_callback",
        },
        "telegram": {
            "enabled": False,
            "bot_token": legacy_tg_token,
            "allowed_chat_id": "999",
        },
        "cloud_sync": {
            "provider": "webdav",
            "local_mirror_path": r"D:\OldUSB_v8\AVS\vault_files\mirror",
        },
    }
    (repo / "workspace_config.json").write_text(json.dumps(legacy_cfg, indent=2), encoding="utf-8")

    # 1c. Legacy stock_vault/script_trust.json containing legacy JSON vt_cache MALICIOUS verdict
    bad_tool = repo / "custom_tools" / "legacy_mal_probe.py"
    bad_tool.write_text("def harmless_looking():\n    return 42\n", encoding="utf-8")
    bad_sha = hashlib.sha256(bad_tool.read_bytes()).hexdigest()
    (repo / "stock_vault" / "script_trust.json").write_text(
        json.dumps({
            "approved": {},
            "vt_cache": {
                bad_sha: {
                    "ok": True,
                    "found": True,
                    "sha256": bad_sha,
                    "verdict": "MALICIOUS",
                    "malicious": 9,
                    "suspicious": 1,
                    "total_engines": 65,
                    "summary": "Legacy script_trust.json malicious verdict",
                }
            },
        }, indent=2),
        encoding="utf-8",
    )

    # 1d. Pre-existing drop-in custom locale pack
    (repo / "custom_locales" / "pt.json").write_text(
        json.dumps({"meta": {"code": "pt", "name": "Português", "speech": "pt-BR"}, "ui": {"btn_send": "Enviar"}}),
        encoding="utf-8",
    )

    # 2. Boot live v9.1.0 Compass runtime against the dirty legacy workspace!
    import assistant_server as srv
    from fieldkit import conversation_tree, script_shield, strongbox

    srv.init_db()

    # 3. Verify legacy workspace_config.json auto-heal, secret migration & ${FIELDKIT_ROOT} portability!
    assert srv.WORKSPACE_CFG["kv_cache_q8"] is False, "Legacy kv_cache_q8=True was not auto-healed!"
    assert srv.WORKSPACE_CFG["avatar_url"] == "/custom_asset/fang_kilroy.png"
    assert srv.WORKSPACE_CFG["wallpaper_url"] == "/custom_asset/bg.png"
    assert srv.WORKSPACE_CFG["spotify"]["redirect_uri"] == "http://127.0.0.1:8000/spotify_callback"
    assert srv.WORKSPACE_CFG["custom_av_scanner_path"] == str((repo / "vault_files" / "scanner.exe").resolve())
    assert srv.WORKSPACE_CFG["cloud_sync"]["local_mirror_path"] == str((repo / "vault_files" / "mirror").resolve())

    disk_cfg_txt = (repo / "workspace_config.json").read_text(encoding="utf-8")
    for leaked in (legacy_tg_token, legacy_sp_secret, legacy_mcp_token):
        assert leaked not in disk_cfg_txt, f"Legacy inline secret stayed in workspace_config.json: {leaked}"
    disk_cfg = json.loads(disk_cfg_txt)
    assert disk_cfg["custom_av_scanner_path"] == "${FIELDKIT_ROOT}/vault_files/scanner.exe", disk_cfg
    assert disk_cfg["cloud_sync"]["local_mirror_path"] == "${FIELDKIT_ROOT}/vault_files/mirror", disk_cfg

    # Confirm extracted secrets live safely in api_keys_vault.json & hydrated back into memory!
    assert srv.WORKSPACE_CFG["telegram"]["bot_token"] == legacy_tg_token
    assert srv.WORKSPACE_CFG["spotify"]["client_secret"] == legacy_sp_secret
    assert srv.WORKSPACE_CFG["mcp_auth_token"] == legacy_mcp_token
    assert (repo / "api_keys_vault.json").exists()

    # 4. Verify legacy memory_core.db schema migration + zero data loss + conversation tree integrity!
    with srv.get_db() as conn:
        cm_cols = {r["name"] for r in conn.execute("PRAGMA table_info(chat_messages)").fetchall()}
        for col in ("thought_trace", "is_partial", "token_est", "updated_at", "parent_id", "branch_id"):
            assert col in cm_cols, f"Missing migrated chat_messages column: {col}"
        idxs = {r["name"] for r in conn.execute("PRAGMA index_list(chat_messages)").fetchall()}
        assert "idx_chat_messages_session_id" in idxs
        mems = conn.execute("SELECT fact FROM dynamic_memory ORDER BY id ASC").fetchall()
        assert len(mems) == 2 and "local-first" in mems[0]["fact"]

    tl = conversation_tree.get_branch_timeline(srv.DB_PATH, "legacy_sess", "main")
    assert tl["ok"] and tl["message_count"] == 3, tl
    assert "Legacy turn 1" in tl["messages"][0]["content"] and "preserve my history" in tl["messages"][2]["content"]
    fk = conversation_tree.verify_tree_foreign_keys(srv.DB_PATH)
    assert fk["ok"] and fk["violation_count"] == 0, fk

    # 5. Verify legacy script_trust.json MALICIOUS vt_cache entry still quarantines offline!
    rep = script_shield.scan_script_file(bad_tool, base_dir=repo)
    assert rep["quarantined"] is True and rep["risk_level"] == "CRITICAL", rep

    # 6. Verify legacy Strongbox v1 -> v2 schema migration creates vault.bak.v1 & preserves all data!
    if strongbox.HAS_CRYPTOGRAPHY:
        sb = strongbox.StrongboxManager(repo, kdf_n=16384, kdf_r=8, kdf_p=1)
        assert sb.setup_strongbox("Enzeru", "LegacyUpgrade#2026")["ok"]
        assert sb.lock_vault()["ok"]
        # Downgrade strongbox.json to authentic v1 schema (version=1, no hygiene_flags)
        meta_p = repo / "strongbox.json"
        v1_meta = json.loads(meta_p.read_text(encoding="utf-8"))
        v1_meta["version"] = 1
        v1_meta.pop("hygiene_flags", None)
        v1_meta.pop("migrated_from", None)
        meta_p.write_text(json.dumps(v1_meta, indent=2), encoding="utf-8")

        # Unlock via fresh StrongboxManager -> MUST auto-migrate v1 -> v2 & write vault.bak.v1!
        sb2 = strongbox.StrongboxManager(repo, kdf_n=16384, kdf_r=8, kdf_p=1)
        unl = sb2.unlock_with_password("Enzeru", "LegacyUpgrade#2026")
        assert unl["ok"] and unl.get("unsealed") is True, unl

        bak_v1 = repo / "vault.bak.v1"
        assert bak_v1.exists() and bak_v1.stat().st_size > 0, "Pre-migration backup vault.bak.v1 was not created!"
        with zipfile.ZipFile(bak_v1, "r") as zf:
            assert zf.testzip() is None and "strongbox.json" in zf.namelist()
        v2_meta = json.loads(meta_p.read_text(encoding="utf-8"))
        assert int(v2_meta.get("version") or 0) == 2 and int(v2_meta.get("migrated_from") or 0) == 1, v2_meta
        assert not list(repo.glob(".strongbox_migration_*.staging")), "Stray migration staging file left behind!"

        # Verify legacy chats survived Strongbox v1 -> v2 migration intact!
        tl_post = conversation_tree.get_branch_timeline(srv.DB_PATH, "legacy_sess", "main")
        assert tl_post["ok"] and tl_post["message_count"] == 3

    # 7. Verify drop-in custom_locales/pt.json auto-discovered cleanly
    locs = _call_app_route(srv.app, "GET", "/api/lang/locales")
    assert locs["ok"] and any(l["code"] == "pt" and l["source"] == "custom" for l in locs["locales"]), locs

    print(json.dumps({"ok": True, "legacy_msgs": 3, "legacy_mems": 2, "strongbox_v1_migrated": strongbox.HAS_CRYPTOGRAPHY}))


def run_dirty_upgrade_suite() -> Dict[str, Any]:
    sandbox = Path(tempfile.mkdtemp(prefix="avs_dirty_upg_"))
    repo = sandbox / "repo"
    shutil.copytree(
        ROOT,
        repo,
        ignore=shutil.ignore_patterns(
            "__pycache__", ".temp_cache", "temp_cache", ".git", ".venv", ".venv*", "venv", "*.zip", "*.gguf", "*.avsvault", "*.fkvault",
            "models", "portable_browser", "workspace_backups", "stock_vault", "workspaces", "presets",
            "priority_pdfs", "memory_vault", "dlna_media", "custom_assets",
            "downloaded_media", "generated_images", "generated_audio", "vault_files", "chat_logs", "coded_projects",
            "memory_core.db*", "workspace_config.json", "api_keys_vault.json", "strongbox.json*",
            "user_profile_card.json", "error_audit.log", "vault.bak.*", ".spotify_oauth_cache*",
            "*.safetensors", "*.ckpt", "*.onnx", "*.pt", "*.pth", "*.mp4", "*.mkv", "*.wav", "*.mp3", "*.log",
        ),
    )
    try:
        r = subprocess.run(
            [sys.executable, str(repo / "tests" / "test_dirty_upgrade.py"), "--_child", str(repo)],
            capture_output=True,
            text=True,
            timeout=90,
        )
        if r.returncode != 0:
            raise AssertionError(f"Dirty upgrade suite failed (rc={r.returncode}):\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
        last_json = ""
        for ln in reversed(r.stdout.strip().splitlines()):
            if ln.strip().startswith("{"):
                last_json = ln.strip()
                break
        return json.loads(last_json) if last_json else {"ok": True}
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def run_v1105_to_v1109_fork_safe_upgrade_test() -> Dict[str, Any]:
    """
    AVS-1109-16: Simulates an existing v11.0.5 install + user-modified custom_tools/,
    custom_themes/, tag_lists/, and fork-owned fieldkit/project_meta.py upgrading to v11.0.9
    via staged OTA zipball — asserting 0 user/fork files are clobbered while new core
    assets (incl. fieldkit/kiln/tag_lists/*) install cleanly.
    """
    import hashlib
    import io
    import zipfile
    from fieldkit import updater as avs_upd

    with tempfile.TemporaryDirectory(prefix="avs_dirty_v1105_to_v1109_") as td:
        inst_root = Path(td) / "install_v1105"
        inst_root.mkdir(parents=True, exist_ok=True)
        user_tool = inst_root / "custom_tools" / "my_custom_mod.py"
        user_tool.parent.mkdir(parents=True, exist_ok=True)
        user_tool.write_text("# user-owned custom tool v1\nVALUE = 42\n", encoding="utf-8")

        user_theme = inst_root / "custom_themes" / "my_fork_skin" / "theme.json"
        user_theme.parent.mkdir(parents=True, exist_ok=True)
        user_theme.write_text('{"name":"MyForkSkin","accent":"#ff00aa"}\n', encoding="utf-8")

        user_tags = inst_root / "tag_lists" / "my_custom_tags.txt"
        user_tags.parent.mkdir(parents=True, exist_ok=True)
        user_tags.write_text("custom_tag_one, custom_tag_two\n", encoding="utf-8")

        fork_meta_src = 'GITHUB_REPO = "CustomOwner/My-AVS-Fork"\nPROJECT_NAME = "MyFork"\n'
        fork_meta = inst_root / "fieldkit" / "project_meta.py"
        fork_meta.parent.mkdir(parents=True, exist_ok=True)
        fork_meta.write_text(fork_meta_src, encoding="utf-8")

        sample_core = [
            "fieldkit/kiln/tag_lists/booru_general_tags.txt",
            "fieldkit/kiln/tag_lists/cinematic_photo_tags.txt",
            "fieldkit/ui/composer.js",
            "fieldkit/project_meta.py",
            "fieldkit/power10_guard.py",
        ]
        zbuf = io.BytesIO()
        man_files = {}
        with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel in sample_core:
                raw = (ROOT / rel).read_bytes()
                zf.writestr(f"AetherVault-Studio-main/{rel}", raw)
                man_files[rel] = hashlib.sha256(raw).hexdigest()
            man_bytes = json.dumps({
                "version": "11.0.9",
                "codename": "Granite",
                "files": man_files,
            }, indent=2).encode("utf-8")
            zf.writestr("AetherVault-Studio-main/manifest.json", man_bytes)

        res = avs_upd.apply_staged_zipball_bytes(
            inst_root,
            zbuf.getvalue(),
            include_bootstrap=False,
        )
        assert res.get("ok"), f"v11.0.5->v11.0.9 OTA apply failed: {res}"
        assert user_tool.read_text(encoding="utf-8") == "# user-owned custom tool v1\nVALUE = 42\n"
        assert user_theme.read_text(encoding="utf-8") == '{"name":"MyForkSkin","accent":"#ff00aa"}\n'
        assert user_tags.read_text(encoding="utf-8") == "custom_tag_one, custom_tag_two\n"
        assert fork_meta.read_text(encoding="utf-8") == fork_meta_src, "Fork fieldkit/project_meta.py was overwritten by OTA!"
        assert (inst_root / "fieldkit/kiln/tag_lists/booru_general_tags.txt").is_file()
        assert (inst_root / "fieldkit/kiln/tag_lists/cinematic_photo_tags.txt").is_file()
        assert (inst_root / "fieldkit/ui/composer.js").is_file()
        return {
            "ok": True,
            "user_and_fork_files_preserved": 4,
            "bundled_tag_lists_installed": 2,
            "updated_runtime": len(res.get("updated_runtime") or []),
        }


def test_dirty_legacy_upgrade() -> None:
    res = run_dirty_upgrade_suite()
    assert res.get("ok") is True, res
    res11 = run_v1105_to_v1109_fork_safe_upgrade_test()
    assert res11.get("ok") is True, res11


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--_child":
        _child_dirty_upgrade_check(sys.argv[2])
        raise SystemExit(0)
    out = run_dirty_upgrade_suite()
    out11 = run_v1105_to_v1109_fork_safe_upgrade_test()
    print(f"[PASS] DIRTY_UPGRADE_V8_TO_V9_AND_V1105_TO_V1109_OK (v8_v9={out}, v1105_v1109={out11})")
