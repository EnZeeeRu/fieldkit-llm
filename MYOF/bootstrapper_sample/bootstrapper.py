#!/usr/bin/env python3
"""
bootstrapper.py — Permanent Self-Updating Sample Bootstrapper for MYOF Forks (v1.0.0, MIT License).
100% Python Standard Library.

Ship just 4 tiny files (`Launch.bat`, `Launch.sh`, `bootstrapper.py`, `fork_origin.json`) on your
fork's GitHub `releases/tag/Bootstrapper` page. When a user double-clicks `Launch.bat` / `./Launch.sh`:
  1. Reads your fork's `github_repo` from `avs/project_meta.py` (or `fork_origin.json`).
  2. Checks `https://raw.githubusercontent.com/<github_repo>/main/manifest.json`.
  3. Verifies SHA-256 checksums + Python AST syntax on every changed file BEFORE touching disk.
  4. Atomically hydrates/updates your fork (including `bootstrapper.py` itself, with seamless `--post-self-update` re-exec!).
  5. Launches `myof_manager.py` (or `assistant_server.py` if full AVS is hydrated).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Dict, Tuple

ROOT_DIR = Path(__file__).resolve().parent


def read_fork_origin() -> Dict[str, str]:
    origin = {
        "project_name": "My ArVOS Studio",
        "project_short": "MYOF",
        "github_repo": "YourHandle/My-ArVOS-Studio",
        "upstream_runtime_repo": "EnZeeeRu/AetherVault-Studio",
        "support_email": "you@example.com",
        "entry_script": "myof_manager.py",
    }
    fo_p = ROOT_DIR / "fork_origin.json"
    if fo_p.is_file():
        try:
            data = json.loads(fo_p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k in origin:
                    if data.get(k):
                        origin[k] = str(data[k]).strip()
        except Exception:
            pass
    pm_p = ROOT_DIR / "avs" / "project_meta.py"
    if pm_p.is_file():
        try:
            src = pm_p.read_text(encoding="utf-8")
            for py_k, out_k in (
                ("PROJECT_NAME", "project_name"),
                ("PROJECT_SHORT", "project_short"),
                ("GITHUB_REPO", "github_repo"),
                ("UPSTREAM_RUNTIME_REPO", "upstream_runtime_repo"),
                ("SUPPORT_EMAIL", "support_email"),
            ):
                m = re.search(rf'^{py_k}\s*=\s*["\']([^"\']+)["\']', src, flags=re.M)
                if m and m.group(1).strip():
                    origin[out_k] = m.group(1).strip()
        except Exception:
            pass
    return origin


def _http_get(url: str, timeout: float = 18.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "MYOF-Fork-Bootstrapper/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def sync_from_fork_github(origin: Dict[str, str], raw_base_override: str = "") -> Tuple[bool, int, bool, str]:
    """Downloads & SHA-256/AST-verifies files from `<github_repo>/main/manifest.json`."""
    slug = (origin.get("github_repo") or "").strip().strip("/")
    if not slug or "/" not in slug or slug.startswith("YourHandle/"):
        return False, 0, False, f"Placeholder repo '{slug}' — run `python scripts/myof_wizard.py` to set your GitHub repo."

    raw_base = (raw_base_override or f"https://raw.githubusercontent.com/{slug}/main").rstrip("/")
    bust = int(time.time())
    try:
        m_raw = _http_get(f"{raw_base}/manifest.json?t={bust}", timeout=15.0)
        m_obj = json.loads(m_raw.decode("utf-8"))
        fmap = m_obj.get("files") or {}
    except Exception as exc:
        return False, 0, False, f"Could not reach {slug}/main/manifest.json ({exc})."

    staged: Dict[str, bytes] = {}
    for rel, exp_sha in fmap.items():
        norm = str(rel or "").replace("\\", "/").lstrip("/")
        if not norm or ".." in norm or ":" in norm or norm.startswith(".") or "/." in norm:
            continue
        # Keep permanent bootstrapper Launch.bat / Launch.sh intact so self-update stays active on every launch!
        if norm in ("Launch.bat", "Launch.sh"):
            continue
        target_rel = "bootstrapper.py" if norm == "bootstrapper_sample/bootstrapper.py" else norm
        dest = (ROOT_DIR / target_rel).resolve()
        if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
            continue
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == exp_sha:
            continue
        data = _http_get(f"{raw_base}/{norm}?t={bust}", timeout=25.0)
        if hashlib.sha256(data).hexdigest() != exp_sha:
            return False, 0, False, f"SHA-256 mismatch on '{norm}' — aborted with 0 files modified."
        if target_rel.endswith(".py"):
            ast.parse(data.decode("utf-8"), filename=target_rel)
        staged[target_rel] = data

    self_before = hashlib.sha256((ROOT_DIR / "bootstrapper.py").read_bytes()).hexdigest() if (ROOT_DIR / "bootstrapper.py").is_file() else ""
    written = 0
    for norm, data in staged.items():
        dest = (ROOT_DIR / norm).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".bs_tmp")
        tmp.write_bytes(data)
        if norm.endswith("Launch.sh") and os.name != "nt":
            try:
                os.chmod(tmp, 0o755)
            except Exception:
                pass
        os.replace(tmp, dest)
        written += 1

    if staged or not (ROOT_DIR / "manifest.json").is_file():
        (ROOT_DIR / "manifest.json").write_bytes(m_raw)
    self_after = hashlib.sha256((ROOT_DIR / "bootstrapper.py").read_bytes()).hexdigest() if (ROOT_DIR / "bootstrapper.py").is_file() else ""
    self_updated = bool(self_before and self_after and self_before != self_after)
    ver = str(m_obj.get("version") or "latest")
    return True, written, self_updated, f"Synced {written} file(s) from {slug} (v{ver})."


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="MYOF Permanent Fork Bootstrapper")
    ap.add_argument("--boot-check-only", action="store_true")
    ap.add_argument("--no-update", action="store_true")
    ap.add_argument("--post-self-update", action="store_true")
    ap.add_argument("--raw-base", default="", help="Optional HTTP mirror override for local testing")
    ns, passthrough = ap.parse_known_args(argv)

    origin = read_fork_origin()
    entry = ROOT_DIR / origin["entry_script"]
    hydrated = entry.is_file()

    if ns.boot_check_only:
        print(
            f"[FORK BOOTSTRAPPER OK] {origin['project_name']} ({origin['project_short']}) "
            f"| Repo: {origin['github_repo']} | Hydrated: {hydrated} | Python {platform.python_version()}"
        )
        return 0

    if not ns.no_update:
        ok, cnt, self_upd, msg = sync_from_fork_github(origin, raw_base_override=ns.raw_base)
        print(f"[FORK SYNC] {msg}", flush=True)
        if self_upd and not ns.post_self_update:
            print("[FORK SYNC] Bootstrapper updated itself — relaunching seamlessly...", flush=True)
            return subprocess.call([sys.executable, str(Path(__file__).resolve()), "--post-self-update", *passthrough], cwd=str(ROOT_DIR))
        if not ok and not hydrated:
            print("[FORK SYNC] Runtime not hydrated yet and sync could not finish. Check your internet or fork_origin.json.")
            return 1

    if not entry.is_file():
        print(f"[FORK ERROR] Entry script '{entry.name}' not found.")
        return 1
    return subprocess.call([sys.executable, str(entry), *passthrough], cwd=str(ROOT_DIR))


if __name__ == "__main__":
    raise SystemExit(main())
