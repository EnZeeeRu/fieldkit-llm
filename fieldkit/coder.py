"""
fieldkit/coder.py — AetherVault Studio Coding Agent Workspace, Isolated Sandbox Test Runner & .ZIP Packager (v7.15 Lamppost).
100% Python Standard Library (`ast`, `py_compile`, `subprocess`, `zipfile`, `hashlib`, `json`).
Provides:
  - Sandboxed project directory `coded_projects/<project>/` with strict path-traversal guards.
  - Single & multi-file project authoring (`write_project_file`, `write_project_files`, `read_project_file`, `list_project_files`).
  - Isolated subprocess test runner (`test_project`): syntax + AST checks on all `.py`, JSON validation on `.json`,
    HTML `<script>` balance checks, plus isolated `subprocess.run(..., shell=False)` execution of `test_*.py`,
    specified `entry` script, or inline `test_code` with hard timeout & stdout/stderr capture.
  - CRC-verified `.ZIP` packager (`pack_project_zip`) outputting downloadable archives in `coded_projects/_zips/`
    with SHA-256 verification and structured artifact metadata for Chat UI cards & Telegram delivery.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import py_compile
import re
import subprocess
import sys
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAX_PROJECT_FILE_BYTES = 2 * 1024 * 1024  # 2 MB per source file
SKIP_PACK_DIRS = {"__pycache__", ".git", ".venv", "node_modules", ".pytest_cache", ".mypy_cache"}
SKIP_PACK_EXTS = {".pyc", ".pyo"}
PROJECT_MEMORY_FILENAME = ".avs_project_memory.json"


def sanitize_project_name(raw_name: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9._-]+", "_", (raw_name or "").strip()).strip(" ._")
    if not clean or clean.startswith("_"):
        clean = f"project_{int(time.time()) % 100000}"
    return clean[:60]


def sanitize_rel_file(raw_rel: str) -> str:
    norm = str(raw_rel or "").replace("\\", "/").strip().lstrip("/")
    parts = [p for p in norm.split("/") if p and p not in (".", "..")]
    safe_parts = [re.sub(r'[<>:"|?*\x00-\x1f]', "_", p) for p in parts]
    return "/".join(safe_parts)


def get_projects_root(base_dir: Path) -> Path:
    root = Path(base_dir).resolve() / "coded_projects"
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_zips_root(base_dir: Path) -> Path:
    zroot = get_projects_root(base_dir) / "_zips"
    zroot.mkdir(parents=True, exist_ok=True)
    return zroot


def resolve_project_dir(base_dir: Path, project_name: str, create: bool = False) -> Tuple[str, Path]:
    slug = sanitize_project_name(project_name)
    root = get_projects_root(base_dir)
    pdir = (root / slug).resolve()
    if root not in pdir.parents:
        raise ValueError("Project path escapes coded_projects boundary.")
    if create:
        pdir.mkdir(parents=True, exist_ok=True)
    return slug, pdir


def resolve_project_file(base_dir: Path, project_name: str, rel_path: str, create_parent: bool = False) -> Tuple[str, str, Path]:
    slug, pdir = resolve_project_dir(base_dir, project_name, create=create_parent)
    rel = sanitize_rel_file(rel_path)
    if not rel:
        raise ValueError("Relative filename is required (e.g. 'main.py' or 'index.html').")
    target = (pdir / rel).resolve()
    if pdir not in target.parents:
        raise ValueError(f"File path '{rel}' escapes project directory '{slug}'.")
    if create_parent:
        target.parent.mkdir(parents=True, exist_ok=True)
    return slug, rel, target


def write_project_file(base_dir: Path, project_name: str, rel_path: str, content: str) -> Dict[str, Any]:
    raw_txt = str(content if content is not None else "")
    raw_bytes = raw_txt.encode("utf-8")
    if len(raw_bytes) > MAX_PROJECT_FILE_BYTES:
        return {"ok": False, "error": f"File '{rel_path}' exceeds 2 MB limit."}
    try:
        slug, rel, target = resolve_project_file(base_dir, project_name, rel_path, create_parent=True)
        target.write_bytes(raw_bytes)
        return {
            "ok": True,
            "project": slug,
            "rel_path": rel,
            "bytes": len(raw_bytes),
            "abs_path": str(target),
            "preview_url": f"/api/projects/{urllib.parse.quote(slug)}/preview/{urllib.parse.quote(rel)}" if rel.lower().endswith((".html", ".htm", ".svg")) else "",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


def write_project_files(base_dir: Path, project_name: str, files: Dict[str, str]) -> Dict[str, Any]:
    if not isinstance(files, dict) or not files:
        return {"ok": False, "error": "Provide a non-empty dictionary of {filename: content}."}
    slug, pdir = resolve_project_dir(base_dir, project_name, create=True)
    written: List[str] = []
    errors: List[str] = []
    for rel_k, body in files.items():
        r = write_project_file(base_dir, slug, str(rel_k), str(body))
        if r.get("ok"):
            written.append(r["rel_path"])
        else:
            errors.append(f"{rel_k}: {r.get('error')}")
    info = get_project_summary(base_dir, slug)
    return {
        "ok": len(written) > 0 and len(errors) == 0,
        "project": slug,
        "written": written,
        "errors": errors,
        "file_count": info.get("file_count", len(written)),
        "files": info.get("files", written),
        "preview_url": info.get("preview_url", ""),
        "project_dir": str(pdir),
    }


def read_project_file(base_dir: Path, project_name: str, rel_path: str, max_chars: int = 24000) -> Dict[str, Any]:
    try:
        slug, rel, target = resolve_project_file(base_dir, project_name, rel_path, create_parent=False)
        if not target.exists() or not target.is_file():
            return {"ok": False, "error": f"File '{rel}' not found in project '{slug}'."}
        txt = target.read_text(encoding="utf-8", errors="replace")
        return {"ok": True, "project": slug, "rel_path": rel, "content": txt[:max_chars], "truncated": len(txt) > max_chars, "total_chars": len(txt)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def list_project_files(base_dir: Path, project_name: str) -> Dict[str, Any]:
    try:
        slug, pdir = resolve_project_dir(base_dir, project_name, create=False)
        if not pdir.exists() or not pdir.is_dir():
            return {"ok": False, "error": f"Project '{slug}' does not exist."}
        items: List[Dict[str, Any]] = []
        for f in sorted(pdir.rglob("*")):
            if not f.is_file():
                continue
            rel_parts = f.relative_to(pdir).parts
            if any(pt in SKIP_PACK_DIRS for pt in rel_parts) or f.suffix.lower() in SKIP_PACK_EXTS or f.name == PROJECT_MEMORY_FILENAME:
                continue
            rel = f.relative_to(pdir).as_posix()
            items.append({"rel_path": rel, "size": int(f.stat().st_size), "ext": f.suffix.lower()})
        return {"ok": True, "project": slug, "files": items, "count": len(items), "project_dir": str(pdir)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def get_project_summary(base_dir: Path, project_name: str) -> Dict[str, Any]:
    slug, pdir = resolve_project_dir(base_dir, project_name, create=False)
    if not pdir.exists():
        return {"ok": False, "project": slug, "exists": False}
    flist = list_project_files(base_dir, slug)
    files = flist.get("files") or []
    rel_names = [f["rel_path"] for f in files]
    total_bytes = sum(int(f.get("size") or 0) for f in files)
    html_entry = next((n for n in rel_names if n.lower() == "index.html"), None) or next((n for n in rel_names if n.lower().endswith(".html")), None)
    py_entry = next((n for n in rel_names if n.lower() in ("main.py", "app.py")), None) or next((n for n in rel_names if n.lower().endswith(".py")), None)
    zip_path = get_zips_root(base_dir) / f"{slug}.zip"
    has_zip = zip_path.exists() and zip_path.is_file()
    return {
        "ok": True,
        "exists": True,
        "project": slug,
        "file_count": len(rel_names),
        "files": rel_names[:40],
        "total_bytes": total_bytes,
        "html_entry": html_entry or "",
        "py_entry": py_entry or "",
        "preview_url": f"/api/projects/{urllib.parse.quote(slug)}/preview/{urllib.parse.quote(html_entry)}" if html_entry else "",
        "zip_ready": has_zip,
        "zip_size": int(zip_path.stat().st_size) if has_zip else 0,
        "download_url": f"/api/projects/{urllib.parse.quote(slug)}/download_zip",
        "project_dir": str(pdir),
    }


def list_all_projects(base_dir: Path) -> List[Dict[str, Any]]:
    root = get_projects_root(base_dir)
    out: List[Dict[str, Any]] = []
    for d in sorted(root.iterdir(), key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True):
        if d.is_dir() and not d.name.startswith("_") and not d.name.startswith("."):
            info = get_project_summary(base_dir, d.name)
            if info.get("ok"):
                out.append(info)
    return out


def test_project(
    base_dir: Path,
    project_name: str,
    entry: str = "",
    test_code: str = "",
    timeout_sec: float = 20.0,
) -> Dict[str, Any]:
    """
    Isolated Multi-Stage Verification & Test Runner:
      1. Compiles & AST-parses all `.py` files in the project.
      2. Validates all `.json` files and `<script>` tag balance in all `.html` files.
      3. Runs `test_code` (if provided), OR `entry` script (if provided), OR auto-discovered `test_*.py`
         (via unittest), OR `main.py` inside a killable isolated subprocess (`shell=False`, hard timeout).
    """
    t0 = time.perf_counter()
    try:
        slug, pdir = resolve_project_dir(base_dir, project_name, create=False)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    if not pdir.exists() or not pdir.is_dir():
        return {"ok": False, "error": f"Project '{slug}' does not exist."}

    flist = list_project_files(base_dir, slug).get("files") or []
    static_checks: List[Dict[str, str]] = []
    static_ok = True

    for item in flist:
        rel = item["rel_path"]
        fp = pdir / rel
        ext = item["ext"]
        if ext == ".py":
            try:
                src = fp.read_text(encoding="utf-8")
                ast.parse(src, filename=rel)
                py_compile.compile(str(fp), doraise=True)
                static_checks.append({"file": rel, "status": "PASS", "detail": "AST & py_compile OK"})
            except Exception as e:
                static_ok = False
                static_checks.append({"file": rel, "status": "FAIL", "detail": f"{type(e).__name__}: {e}"})
        elif ext == ".json":
            try:
                json.loads(fp.read_text(encoding="utf-8"))
                static_checks.append({"file": rel, "status": "PASS", "detail": "Valid JSON"})
            except Exception as e:
                static_ok = False
                static_checks.append({"file": rel, "status": "FAIL", "detail": f"JSON error: {e}"})
        elif ext in (".html", ".htm"):
            txt = fp.read_text(encoding="utf-8", errors="replace").lower()
            if txt.count("<script") != txt.count("</script>"):
                static_ok = False
                static_checks.append({"file": rel, "status": "FAIL", "detail": "Unbalanced <script> tags"})
            else:
                static_checks.append({"file": rel, "status": "PASS", "detail": "HTML structure OK"})

    if not static_ok:
        return {
            "ok": False,
            "project": slug,
            "stage": "static_analysis",
            "static_checks": static_checks,
            "output": "Static check failed:\n" + "\n".join(f"- {c['file']}: {c['detail']}" for c in static_checks if c["status"] == "FAIL"),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        }

    # Stage 2: Isolated Subprocess Execution (`shell=False`, timeout enforced)
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(pdir) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    timeout_val = max(2.0, min(45.0, float(timeout_sec)))

    run_label = ""
    cmd: List[str] = []
    temp_runner: Optional[Path] = None

    try:
        if (test_code or "").strip():
            temp_runner = pdir / f"_avs_tmp_test_{int(time.time() * 1000)}.py"
            temp_runner.write_text(str(test_code), encoding="utf-8", newline="\n")
            cmd = [sys.executable, "-u", str(temp_runner)]
            run_label = "inline test_code"
        elif (entry or "").strip():
            _, rel_e, target_e = resolve_project_file(base_dir, slug, entry, create_parent=False)
            if not target_e.exists():
                return {"ok": False, "project": slug, "error": f"Entry file '{rel_e}' not found."}
            if target_e.suffix.lower() == ".py":
                cmd = [sys.executable, "-u", str(target_e)]
                run_label = rel_e
        else:
            test_files = [f["rel_path"] for f in flist if Path(f["rel_path"]).name.startswith("test_") and f["ext"] == ".py"]
            if test_files:
                cmd = [sys.executable, "-u", "-m", "unittest", "discover", "-s", str(pdir), "-p", "test_*.py", "-v"]
                run_label = f"unittest ({', '.join(test_files[:4])})"
            else:
                py_main = next((f["rel_path"] for f in flist if f["rel_path"].lower() in ("main.py", "app.py")), None)
                if py_main:
                    # Only auto-run main.py if it doesn't look like a blocking server/GUI loop
                    src_m = (pdir / py_main).read_text(encoding="utf-8", errors="ignore")
                    if not any(k in src_m for k in ("uvicorn.run", "app.run(", "mainloop()", "while True:", "input(")):
                        cmd = [sys.executable, "-u", str(pdir / py_main)]
                        run_label = py_main

        run_out = ""
        exit_code = 0
        if cmd:
            proc = subprocess.run(
                cmd,
                cwd=str(pdir),
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_val,
                shell=False,
            )
            exit_code = int(proc.returncode)
            run_out = (proc.stdout or "").strip() or "(Executed cleanly with no output)"
        else:
            run_out = f"All {len(static_checks)} static check(s) passed cleanly (no runnable test script specified)."

        ok_all = static_ok and (exit_code == 0)
        return {
            "ok": ok_all,
            "project": slug,
            "stage": "executed" if cmd else "static_only",
            "runner": run_label or "static_verifier",
            "exit_code": exit_code,
            "static_checks": static_checks,
            "output": run_out[:8000],
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "project": slug,
            "stage": "timeout",
            "runner": run_label,
            "exit_code": -1,
            "static_checks": static_checks,
            "output": f"Execution of '{run_label}' timed out after {int(timeout_val)}s and was safely terminated.",
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        }
    except Exception as e:
        return {
            "ok": False,
            "project": slug,
            "stage": "error",
            "static_checks": static_checks,
            "output": f"{type(e).__name__}: {e}",
            "elapsed_sec": round(time.perf_counter() - t0, 2),
        }
    finally:
        if temp_runner is not None:
            try:
                temp_runner.unlink(missing_ok=True)
            except Exception:
                pass


def pack_project_zip(base_dir: Path, project_name: str, zip_name: str = "") -> Dict[str, Any]:
    """Packs a project into a CRC-verified, SHA-256-checksummed `.zip` ready for 1-click download or Telegram delivery."""
    try:
        slug, pdir = resolve_project_dir(base_dir, project_name, create=False)
    except Exception as e:
        return {"ok": False, "error": str(e)}
    if not pdir.exists() or not pdir.is_dir():
        return {"ok": False, "error": f"Project '{slug}' does not exist."}

    flist = list_project_files(base_dir, slug).get("files") or []
    if not flist:
        return {"ok": False, "error": f"Project '{slug}' has no files to pack."}

    zroot = get_zips_root(base_dir)
    zslug = sanitize_project_name(zip_name.removesuffix(".zip")) if zip_name else slug
    zip_path = zroot / f"{zslug}.zip"
    tmp_zip = zroot / f"{zslug}.zip.tmp"

    try:
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for item in flist:
                rel = item["rel_path"]
                zf.write(pdir / rel, arcname=f"{slug}/{rel}")
        with zipfile.ZipFile(tmp_zip, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise RuntimeError(f"ZIP CRC integrity check failed on '{bad}'")
        tmp_zip.replace(zip_path)
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        info = get_project_summary(base_dir, slug)
        return {
            "ok": True,
            "project": slug,
            "zip_filename": zip_path.name,
            "zip_path": str(zip_path),
            "zip_size": int(zip_path.stat().st_size),
            "sha256": sha,
            "file_count": len(flist),
            "files": [f["rel_path"] for f in flist[:40]],
            "download_url": f"/api/projects/{urllib.parse.quote(slug)}/download_zip",
            "preview_url": info.get("preview_url", ""),
            "message": f"Packed '{slug}' ({len(flist)} files, {zip_path.stat().st_size:,} bytes) into {zip_path.name} (CRC & SHA-256 verified)!",
        }
    except Exception as e:
        try:
            tmp_zip.unlink(missing_ok=True)
        except Exception:
            pass
        return {"ok": False, "error": f"Could not pack ZIP: {e}"}
FRONTEND_DESIGN_CRAFT_PROMPT = (
    "=== FRONTEND DESIGN CRAFT (HIGH-CRAFT UI STANDARD) ===\n"
    "When writing HTML/CSS/JS/React apps or interactive prototypes:\n"
    "1. Commit to an intentional visual direction & cohesive palette (1 dominant base, 1 crisp surface, 1 bold accent, high text contrast) — avoid generic unstyled gray boxes or clichéd purple-on-white boilerplate.\n"
    "2. Build clear typographic hierarchy (distinct display title scale, crisp body rhythm, monospace for metrics/code) and generous spacing/alignment.\n"
    "3. Include responsive layout (flexbox/grid), real interactive states (hover, active, keyboard shortcuts, empty/loading states), and smooth CSS transitions without external heavy CDN bloat.\n"
)


def get_design_craft_guide() -> str:
    return FRONTEND_DESIGN_CRAFT_PROMPT


def remember_project_note(base_dir: Path, project_name: str, note: str, category: str = "architecture") -> Dict[str, Any]:
    """Saves a persistent project-scoped memory note inside `coded_projects/<slug>/.avs_project_memory.json`."""
    txt = (note or "").strip()
    if not txt:
        return {"ok": False, "error": "Note text is required."}
    try:
        slug, pdir = resolve_project_dir(base_dir, project_name, create=True)
        mp = pdir / PROJECT_MEMORY_FILENAME
        notes: List[Dict[str, Any]] = []
        if mp.exists():
            try:
                notes = json.loads(mp.read_text(encoding="utf-8"))
                if not isinstance(notes, list):
                    notes = []
            except Exception:
                notes = []
        cat = re.sub(r"[^a-zA-Z0-9_-]+", "_", (category or "architecture").strip().lower())[:32] or "architecture"
        # Avoid exact duplicates
        if not any(n.get("note") == txt and n.get("category") == cat for n in notes):
            notes.append({"id": len(notes) + 1, "category": cat, "note": txt[:1200], "ts": time.strftime("%Y-%m-%d %H:%M")})
            notes = notes[-80:]
            mp.write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"ok": True, "project": slug, "category": cat, "count": len(notes), "message": f"Saved project memory [{cat}] for '{slug}' ({len(notes)} total)."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def recall_project_notes(base_dir: Path, project_name: str, query: str = "") -> Dict[str, Any]:
    """Recalls persistent project-scoped memory notes for a specific coding project (never leaks across projects)."""
    try:
        slug, pdir = resolve_project_dir(base_dir, project_name, create=False)
        mp = pdir / PROJECT_MEMORY_FILENAME
        if not mp.exists():
            return {"ok": True, "project": slug, "notes": [], "count": 0}
        notes = json.loads(mp.read_text(encoding="utf-8"))
        if not isinstance(notes, list):
            notes = []
        q = (query or "").strip().lower()
        if q:
            notes = [n for n in notes if q in str(n.get("note", "")).lower() or q in str(n.get("category", "")).lower()]
        return {"ok": True, "project": slug, "notes": notes[-25:], "count": len(notes)}
    except Exception as e:
        return {"ok": False, "error": str(e)}
