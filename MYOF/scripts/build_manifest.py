#!/usr/bin/env python3
"""
scripts/build_manifest.py — 1-Command Dotfile-Free `manifest.json` Builder for MYOF Forks (MIT License).
100% Python Standard Library.

Run this before pushing updates to your fork's GitHub `main` branch so your fork's
self-updating launcher (`myof_manager.py --update-fork` or AVS `manager.py`) can verify
every file with SHA-256 checksums and zero hidden-dotfile ghost diffs!
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import project_meta as avs_meta

SKIP_DIRS = {".git", ".github", ".venv", "__pycache__", ".temp_cache", "models", "vault_files", "stock_vault", "workspaces", "dist"}
SKIP_FILES = {"manifest.json", "myof_config.json", "myof_vault.json", "myof_memory.json", "error_audit.log", ".gitignore", ".gitattributes"}


def build_fork_manifest(base_dir: Path = ROOT) -> dict:
    root = Path(base_dir).resolve()
    files: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        parts = set(p.relative_to(root).parts)
        if parts & SKIP_DIRS:
            continue
        if rel in SKIP_FILES or rel.startswith(".") or "/." in rel or p.suffix in (".pyc", ".pyo", ".part"):
            continue
        files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    mods = avs_meta.get_module_versions(root)
    return {
        "version": mods["active_shell_version"] if mods.get("is_custom_shell") else mods["avs_runtime"],
        "codename": mods["project_name"],
        "repo": avs_meta.get_github_repo(),
        "upstream_runtime_repo": avs_meta.get_upstream_runtime_repo(),
        "modules": {
            "avs_runtime": mods["avs_runtime"],
            "arvos": mods["arvos"],
            "windshield": mods["windshield"],
            "specpulse": mods["specpulse"],
            "wmw_socket": mods.get("wmw_socket", "1.0.0"),
        },
        "files": dict(sorted(files.items())),
    }


def main() -> int:
    man = build_fork_manifest(ROOT)
    out = ROOT / "manifest.json"
    out.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"[MANIFEST OK] Wrote {out.name} for {man['repo']} (v{man['version']}, {len(man['files'])} SHA-256 files, 0 hidden dotfiles).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
