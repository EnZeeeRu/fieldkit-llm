#!/usr/bin/env python3
"""
scripts/myof_wizard.py — 60-Second Interactive (or CLI) Fork Setup Wizard (MIT License).
100% Python Standard Library.

Stamps your studio identity into `fieldkit/project_meta.py`, `custom_ui/<shell>/wmw.json`,
`bootstrapper_sample/fork_origin.json`, and regenerates a dotfile-free `manifest.json`.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ACCENT_PRESETS = {
    "violet": ("#7c3aed", "#a78bfa"),
    "cyan": ("#0284c7", "#38bdf8"),
    "emerald": ("#10b981", "#34d399"),
    "amber": ("#d97706", "#fbbf24"),
    "rose": ("#e11d48", "#fb7185"),
}


def _slug_shell(name: str) -> str:
    clean = re.sub(r"[^a-z0-9_]+", "_", str(name or "").strip().lower()).strip("_")
    return clean or "hello_wmw"


def _replace_py_str(src: str, key: str, value: str) -> str:
    safe_val = json.dumps(str(value))
    return re.sub(rf'^{key}\s*=\s*["\'].*["\']', f"{key} = {safe_val}", src, count=1, flags=re.M)


def apply_fork_identity(
    *,
    name: str,
    short: str,
    repo: str,
    shell: str,
    accent: str,
    email: str,
    base_dir: Path = ROOT,
) -> dict:
    root = Path(base_dir).resolve()
    repo_clean = repo.strip().strip("/")
    handle = repo_clean.split("/", 1)[0] if "/" in repo_clean else "Creator"
    shell_id = _slug_shell(shell)
    acc_hex, acc_soft = ACCENT_PRESETS.get(accent.lower(), (accent if accent.startswith("#") else "#6366f1", "#38bdf8"))

    # 1. Stamp fieldkit/project_meta.py
    pm_p = root / "fieldkit/project_meta.py"
    src = pm_p.read_text(encoding="utf-8")
    for k, v in (
        ("PROJECT_NAME", name),
        ("PROJECT_SHORT", short.upper()[:10]),
        ("UI_NAME", name),
        ("UI_SHELL", shell_id),
        ("MAINTAINER_HANDLE", handle),
        ("GITHUB_REPO", repo_clean),
        ("SUPPORT_EMAIL", email.strip()),
    ):
        src = _replace_py_str(src, k, v)
    pm_p.write_text(src, encoding="utf-8", newline="\n")

    # 2. Ensure custom_ui/<shell_id>/ exists (copy from hello_wmw if new shell name chosen)
    src_shell = root / "custom_ui/hello_wmw"
    dst_shell = root / "custom_ui" / shell_id
    if shell_id != "hello_wmw" and src_shell.is_dir() and not dst_shell.exists():
        shutil.copytree(src_shell, dst_shell)
    if dst_shell.is_dir():
        wmw_p = dst_shell / "wmw.json"
        wmw = json.loads(wmw_p.read_text(encoding="utf-8")) if wmw_p.is_file() else {}
        wmw.update({"id": shell_id, "name": name, "author": handle, "entry": "index.html"})
        wmw_p.write_text(json.dumps(wmw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        idx_p = dst_shell / "index.html"
        if idx_p.is_file():
            html = idx_p.read_text(encoding="utf-8")
            html = html.replace("/custom_ui/hello_wmw/fieldos_client.js", f"/custom_ui/{shell_id}/fieldos_client.js")
            html = re.sub(r"--accent:\s*#[0-9a-fA-F]{3,8};", f"--accent: {acc_hex};", html, count=1)
            html = re.sub(r"--accent-soft:\s*#[0-9a-fA-F]{3,8};", f"--accent-soft: {acc_soft};", html, count=1)
            idx_p.write_text(html, encoding="utf-8", newline="\n")

    # 3. Stamp bootstrapper_sample/fork_origin.json
    fo_p = root / "bootstrapper_sample/fork_origin.json"
    if fo_p.parent.is_dir():
        fo_p.write_text(json.dumps({
            "project_name": name,
            "project_short": short.upper()[:10],
            "github_repo": repo_clean,
            "upstream_runtime_repo": "EnZeeeRu/fieldkit-llm",
            "support_email": email.strip(),
            "entry_script": "myof_manager.py",
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # 4. Regenerate dotfile-free manifest.json
    from scripts.build_manifest import build_fork_manifest
    man = build_fork_manifest(root)
    (root / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"ok": True, "name": name, "short": short.upper()[:10], "repo": repo_clean, "shell": shell_id, "accent": acc_hex, "manifest_files": len(man["files"])}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="MYOF 60-Second Fork Setup Wizard")
    ap.add_argument("--name", default="")
    ap.add_argument("--short", default="")
    ap.add_argument("--repo", default="")
    ap.add_argument("--shell", default="")
    ap.add_argument("--accent", default="cyan")
    ap.add_argument("--email", default="")
    ap.add_argument("--non-interactive", action="store_true")
    ns = ap.parse_args(argv)

    if ns.non_interactive:
        name = ns.name or "My FieldOS Studio"
        short = ns.short or re.sub(r"[^A-Za-z0-9]", "", name)[:6] or "MYOF"
        repo = ns.repo or "YourHandle/My-Fieldkit-Fork"
        shell = ns.shell or "hello_wmw"
        accent = ns.accent or "cyan"
        email = ns.email or "you@example.com"
    else:
        print("\n=== 🛠️ MYOF 60-Second Fork Setup Wizard ===")
        name = ns.name or (input("1. Studio Name [My FieldOS Studio]: ").strip() or "My FieldOS Studio")
        default_short = re.sub(r"[^A-Za-z0-9]", "", name)[:6].upper() or "MYOF"
        short = ns.short or (input(f"2. Short Code [{default_short}]: ").strip() or default_short)
        repo = ns.repo or (input("3. Your GitHub Repo (owner/repo) [YourHandle/My-Fieldkit-Fork]: ").strip() or "YourHandle/My-Fieldkit-Fork")
        shell = ns.shell or (input("4. Custom WMW Shell Folder [hello_wmw]: ").strip() or "hello_wmw")
        accent = ns.accent or (input("5. Accent Color (violet|cyan|emerald|amber|rose|#hex) [cyan]: ").strip() or "cyan")
        email = ns.email or (input("6. Support Email [you@example.com]: ").strip() or "you@example.com")

    res = apply_fork_identity(name=name, short=short, repo=repo, shell=shell, accent=accent, email=email)
    print(f"\n[WIZARD OK] Configured '{res['name']}' ({res['short']}) -> {res['repo']} | shell=custom_ui/{res['shell']} | manifest={res['manifest_files']} files")
    print("Next 3 steps:")
    print("  1. Run: python scripts/verify_my_fork.py        (Fork Dyno self-check)")
    print("  2. Run: python scripts/pack_bootstrapper.py     (Build dist/<SHORT>_Bootstrapper.zip)")
    print(f"  3. Upload your files to https://github.com/{res['repo']} (main) & attach the ZIP to releases/tag/Bootstrapper!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
