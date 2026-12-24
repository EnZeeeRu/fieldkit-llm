"""
scripts/myof_init.py — Single-Command Zero-Dependency MYOF Fork Initializer (v11.1.0).
100% Python Standard Library.

Usage:
  python scripts/myof_init.py --name "CyberDeck Studio" --repo "my-org/cyberdeck" --ui template_wmw --out ../CyberDeck-Studio
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
ALL_CARTRIDGES = ("persona_core", "crate_shelf", "world_eye", "media_kiln", "bridge_rack")


def _slugify(raw: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(raw or "my_wmw")).strip("_").lower()
    return clean[:40] or "my_wmw"


def _make_short(name: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z0-9]+", name) if w]
    if len(words) >= 2:
        return "".join(w[0].upper() for w in words[:4])
    return (words[0][:4].upper() if words else "FORK")


def _stamp_project_meta(
    meta_path: Path,
    *,
    name: str,
    short: str,
    repo_slug: str,
    ui_shell: str,
    email: str,
    enabled_cartridges: set,
) -> None:
    src = meta_path.read_text(encoding="utf-8")
    subs = [
        (r'^PROJECT_NAME\s*=\s*["\'][^"\']*["\']', f'PROJECT_NAME = "{name}"'),
        (r'^PROJECT_SHORT\s*=\s*["\'][^"\']*["\']', f'PROJECT_SHORT = "{short}"'),
        (r'^UI_NAME\s*=\s*["\'][^"\']*["\']', f'UI_NAME = "{name} Shell"'),
        (r'^UI_SHELL\s*=\s*["\'][^"\']*["\']', f'UI_SHELL = "{ui_shell}"'),
        (r'^GITHUB_REPO\s*=\s*["\'][^"\']*["\']', f'GITHUB_REPO = "{repo_slug}"'),
        (r'^SUPPORT_EMAIL\s*=\s*["\'][^"\']*["\']', f'SUPPORT_EMAIL = "{email}"'),
    ]
    for pat, rep in subs:
        src = re.sub(pat, rep, src, count=1, flags=re.M)
    for cid in ALL_CARTRIDGES:
        val = "True" if cid in enabled_cartridges else "False"
        src = re.sub(rf'("{cid}"\s*:\s*)(?:True|False)', rf'\1{val}', src, count=1)
    meta_path.write_text(src, encoding="utf-8", newline="\n")


def _build_fork_manifest(dest: Path, version: str) -> int:
    files: Dict[str, str] = {}
    for fp in sorted(dest.rglob("*")):
        if not fp.is_file() or fp.is_symlink():
            continue
        rel = fp.relative_to(dest).as_posix()
        if rel == "manifest.json" or rel.startswith(".") or "/." in rel or "__pycache__" in fp.parts:
            continue
        if rel.startswith(("dist/", ".venv/", "models/", "stock_vault/", "temp_cache/")):
            continue
        files[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()
    man = {"version": version, "codename": "MYOF", "files": files}
    (dest / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return len(files)


def scaffold_fork(
    *,
    name: str,
    repo_slug: str,
    out_dir: Path,
    ui_template: str = "template_wmw",
    support_email: str = "support@localhost.local",
    cartridges: List[str] | None = None,
    init_git: bool = False,
) -> Dict[str, object]:
    src_myof = ROOT / "MYOF"
    if not src_myof.is_dir():
        raise FileNotFoundError(f"MYOF starter directory not found at {src_myof}")
    dest = Path(out_dir).resolve()
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError(f"Destination directory is not empty: {dest}")
    shutil.copytree(src_myof, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "dist", ".git"), dirs_exist_ok=True)

    shell_id = _slugify(name if ui_template == "template_wmw" else ui_template)
    if shell_id != "hello_wmw":
        tpl_src = ROOT / "custom_ui" / "_template_wmw"
        if not tpl_src.is_dir():
            tpl_src = dest / "custom_ui" / "hello_wmw"
        shell_dst = dest / "custom_ui" / shell_id
        shutil.copytree(tpl_src, shell_dst, dirs_exist_ok=True)
        wmw_p = shell_dst / "wmw.json"
        if wmw_p.is_file():
            wobj = json.loads(wmw_p.read_text(encoding="utf-8"))
            wobj["id"] = shell_id
            wobj["name"] = f"{name} Shell"
            wmw_p.write_text(json.dumps(wobj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    enabled_c = set(cartridges) if cartridges is not None else {"persona_core", "crate_shelf", "world_eye"}
    short = _make_short(name)
    _stamp_project_meta(
        dest / "fieldkit" / "project_meta.py",
        name=name,
        short=short,
        repo_slug=repo_slug,
        ui_shell=shell_id,
        email=support_email,
        enabled_cartridges=enabled_c,
    )

    origin_p = dest / "bootstrapper_sample" / "fork_origin.json"
    if origin_p.is_file():
        orig = json.loads(origin_p.read_text(encoding="utf-8"))
        orig["project_name"] = name
        orig["project_short"] = short
        orig["github_repo"] = repo_slug
        origin_p.write_text(json.dumps(orig, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    n_files = _build_fork_manifest(dest, "1.0.0")
    git_ok = False
    if init_git and shutil.which("git"):
        subprocess.run(["git", "init"], cwd=str(dest), capture_output=True)
        subprocess.run(["git", "remote", "add", "upstream", "https://github.com/EnZeeeRu/fieldkit-llm.git"], cwd=str(dest), capture_output=True)
        git_ok = True

    return {
        "ok": True,
        "name": name,
        "short": short,
        "repo": repo_slug,
        "ui_shell": shell_id,
        "out_dir": str(dest),
        "cartridges": sorted(enabled_c),
        "manifest_files": n_files,
        "git_initialized": git_ok,
    }


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Zero-Dependency Fieldkit LLM MYOF Fork Initializer")
    ap.add_argument("--name", required=True, help="Display name of your new studio")
    ap.add_argument("--repo", required=True, help="Your GitHub repo slug (owner/repo)")
    ap.add_argument("--ui", default="template_wmw", help="Starter UI template ('template_wmw' or 'hello_wmw')")
    ap.add_argument("--out", required=True, help="Output directory for the new fork")
    ap.add_argument("--email", default="support@localhost.local", help="Support email")
    ap.add_argument("--cartridges", default="persona_core,crate_shelf,world_eye", help="Comma-separated enabled cartridges")
    ap.add_argument("--init-git", action="store_true", help="Initialize Git repo with upstream AVS remote")
    args = ap.parse_args(argv)
    carts = [c.strip() for c in args.cartridges.split(",") if c.strip() in ALL_CARTRIDGES]
    res = scaffold_fork(
        name=args.name,
        repo_slug=args.repo,
        out_dir=Path(args.out),
        ui_template=args.ui,
        support_email=args.email,
        cartridges=carts,
        init_git=args.init_git,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
