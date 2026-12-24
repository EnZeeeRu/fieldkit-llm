"""
fieldkit/updater.py — GitHub Version Checker, Smart Delta Sync & Full Update Download Engine (Fieldkit LLM).
100% Python standard library (`urllib.request`, `zipfile`, `hashlib`, `ast`, `json`).
Features:
  - Uses GitHub REST API `X-GitHub-Api-Version: 2026-03-10` + ETag `If-None-Match` caching.
  - Compares local version, latest GitHub Release tag/notes, latest `main` commit, and per-file SHA-256 checksums.
  - Supports Safe Full Update Download via single GitHub zipball (`codeload.github.com/{repo}/zip/refs/heads/main`)
    with staged extraction, strict managed-file allowlist, CRLF-tolerant SHA-256 verification, and Python AST/compile gate
    BEFORE touching a single live file — never overwrites user vaults, DBs, configs, models, or plugins!
"""
from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

GITHUB_API_VERSION = "2026-03-10"
BOOTSTRAP_FILES = {"Launch.bat", "Launch.sh", "manager.py"}
OTA_TEXT_EXTS = {".py", ".html", ".css", ".js", ".json", ".md", ".svg", ".sh", ".bat", ".txt", ".gitattributes", ".service", ".example", ".conf", ".yaml", ".yml", "dockerfile"}
OTA_ROOT_FILES = {
    "assistant_server.py", "ui_studio.html", "fieldkit_logo.svg", "release_emblem.svg",
    "Fieldkit_LLM_Manual.pdf", "README.md", "MYOF_MANUAL.md", "DEVELOPER_GUIDE.md", "AOCC.md",
    "manifest.json", "manifest.sig", "requirements.lock.txt", "LICENSE", "llms.txt",
    ".gitattributes", ".gitignore", "AGENTS.md", "ARCHITECTURE.md", "SECURITY.md", "DEVCHAT.md", "FIELDKIT_LLM_MANIFESTO.md", "WHY_WE_REBRANDED.md",
    "Launch.bat", "Launch.sh", "manager.py",
}
OTA_SHIPPED_CUSTOM_TOOLS = {
    "custom_tools/README.md",
    "custom_tools/_hello_world.py",
    "custom_tools/_template_tool.py",
    "custom_tools/_polyglot_demo.js",
    "custom_tools/council.py",
    "custom_tools/ftp_drop.py",
    "custom_tools/coder_forge.py",
    "custom_themes/README.md",
    "custom_themes/_template_theme/theme.json",
    "custom_themes/_template_theme/theme.css",
    "custom_modes/README.md",
    "custom_modes/_template_mode.json",
    "custom_locales/README.md",
    "custom_wiki/README.md",
    "custom_wiki/_template_wiki.md",
    "custom_ui/README.md",
    "custom_ui/_template_wmw/index.html",
    "custom_ui/_template_wmw/wmw.json",
    "custom_ui/_template_wmw/fieldos_client.js",
}
OTA_MANAGED_PREFIXES = ("fieldkit/", "locales/", "tests/", "deploy/", "scripts/")


def is_managed_ota_path(rel_path: str) -> bool:
    norm = str(rel_path or "").replace("\\", "/").lstrip("/")
    if not norm or ".." in norm or ":" in norm:
        return False
    if norm in OTA_ROOT_FILES or norm in OTA_SHIPPED_CUSTOM_TOOLS:
        return True
    return any(norm.startswith(pref) for pref in OTA_MANAGED_PREFIXES)


def parse_version_tuple(ver_str: str) -> Tuple[int, ...]:
    raw = str(ver_str or "").strip().lstrip("vV")
    core = raw.split("-", 1)[0]
    nums = [int(x) for x in re.findall(r"\d+", core)]
    return tuple(nums) if nums else (0,)


def _parse_semver_key(ver_str: str) -> Tuple[Tuple[int, int, int], int, int]:
    raw = str(ver_str or "").strip().lstrip("vV")
    parts = raw.split("-", 1)
    core_nums = [int(x) for x in re.findall(r"\d+", parts[0])]
    while len(core_nums) < 3:
        core_nums.append(0)
    core_t = (core_nums[0], core_nums[1], core_nums[2])
    if len(parts) == 1 or not parts[1].strip():
        return (core_t, 4, 0)
    pre = parts[1].strip().lower()
    stage = 3 if pre.startswith("rc") else (2 if pre.startswith("beta") else (1 if pre.startswith("alpha") else 0))
    pre_nums = [int(x) for x in re.findall(r"\d+", pre)]
    return (core_t, stage, pre_nums[0] if pre_nums else 0)


def is_remote_version_newer(local_ver: str, remote_ver: str) -> bool:
    return _parse_semver_key(remote_ver) > _parse_semver_key(local_ver)


def matches_sha256_tolerant(data: bytes, expected_sha: str, rel_path: str) -> bool:
    if not expected_sha:
        return True
    if hashlib.sha256(data).hexdigest() == expected_sha:
        return True
    ext = Path(rel_path).suffix.lower() or Path(rel_path).name.lower()
    if ext in OTA_TEXT_EXTS:
        lf_bytes = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(lf_bytes).hexdigest() == expected_sha:
            return True
        if hashlib.sha256(lf_bytes.replace(b"\n", b"\r\n")).hexdigest() == expected_sha:
            return True
    return False


def verify_python_bytes(raw_bytes: bytes, rel_path: str) -> Tuple[bool, str]:
    if not str(rel_path).endswith(".py"):
        return True, ""
    try:
        src = raw_bytes.decode("utf-8")
        ast.parse(src, filename=rel_path)
        compile(src, rel_path, "exec")
        return True, ""
    except Exception as e:
        return False, f"Python syntax gate rejected {rel_path}: {e}"


def normalize_script_eols(dest: Path, raw_bytes: bytes) -> bytes:
    """Guarantees Windows .bat scripts ALWAYS land with CRLF (preventing cmd.exe goto failures) and .sh with LF."""
    suf = dest.suffix.lower()
    if suf == ".bat":
        return raw_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if suf == ".sh":
        return raw_bytes.replace(b"\r\n", b"\n")
    return raw_bytes


def write_bytes_atomic(dest: Path, raw_bytes: bytes):
    dest.parent.mkdir(parents=True, exist_ok=True)
    final_bytes = normalize_script_eols(dest, raw_bytes)
    tmp = dest.with_name(dest.name + ".ota_tmp")
    tmp.write_bytes(final_bytes)
    tmp.replace(dest)


def _build_headers(app_version: str, gh_token: str = "", is_api: bool = True, etag: str = "") -> Dict[str, str]:
    if is_api:
        h = {
            "User-Agent": f"FieldkitLLM/{app_version}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": GITHUB_API_VERSION,
        }
        if etag:
            h["If-None-Match"] = etag
    else:
        h = {
            "User-Agent": f"FieldkitLLM/{app_version}",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        }
    if gh_token:
        h["Authorization"] = f"Bearer {gh_token}"
    return h


def _http_get_bytes(url: str, headers: Dict[str, str], timeout: float = 15.0) -> Tuple[int, bytes, Dict[str, str]]:
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
            return int(resp.status), resp.read(), hdrs
    except urllib.error.HTTPError as he:
        hdrs = {k.lower(): v for k, v in (he.headers.items() if he.headers else [])}
        return int(he.code), (he.read() if he.fp else b""), hdrs


def read_local_manifest_info(base_dir: Path, fallback_ver: str = "", fallback_codename: str = "") -> Tuple[str, str, Dict[str, str]]:
    from fieldkit import project_meta as _pm
    fb_v = fallback_ver or _pm.FIELDKIT_RUNTIME_VERSION
    fb_c = fallback_codename or _pm.FIELDKIT_RUNTIME_CODENAME
    m_p = base_dir / "manifest.json"
    if m_p.exists():
        try:
            m = json.loads(m_p.read_text(encoding="utf-8"))
            return (
                str(m.get("version") or fb_v),
                str(m.get("codename") or fb_c),
                dict(m.get("files") or {}),
            )
        except Exception:
            pass
    return fb_v, fb_c, {}


def check_github_updates(
    base_dir: Path,
    repo_slug: str = "EnZeeeRu/fieldkit-llm",
    local_version: str = "",
    local_codename: str = "",
    github_token: str = "",
    offline_mode: bool = False,
    force: bool = False,
) -> Dict[str, Any]:
    """
    Read-only GitHub Version & File-Diff Checker:
      1. Reads latest GitHub Release (tag, name, notes, URL) via API 2026-03-10 with ETag support.
      2. Reads latest commit on `main` (SHA, date, commit message).
      3. Pulls remote `manifest.json` and compares every tracked file's SHA-256 against local disk,
         cleanly separating Runtime changes vs. Bootstrapper changes (`Launch.bat`, `Launch.sh`, `manager.py`).
      Modifies 0 runtime files on disk!
    """
    slug = (repo_slug or "EnZeeeRu/fieldkit-llm").strip().strip("/")
    loc_ver, loc_code, _ = read_local_manifest_info(base_dir, local_version, local_codename)
    if offline_mode:
        return {
            "ok": False,
            "offline": True,
            "repo": slug,
            "local_version": loc_ver,
            "local_codename": loc_code,
            "update_available": False,
            "error": "Offline Mode is ON — disable Offline Mode to check GitHub for updates.",
        }

    api_base = os.environ.get("AVS_GITHUB_API_BASE", "https://api.github.com").rstrip("/")
    raw_base = os.environ.get("AVS_GITHUB_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
    stock_dir = base_dir / "stock_vault"
    stock_dir.mkdir(parents=True, exist_ok=True)
    cache_p = stock_dir / "ota_check_cache.json"
    cache: Dict[str, Any] = {}
    if cache_p.exists():
        try:
            cache = json.loads(cache_p.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    # 1. Check latest GitHub Release (optional — repos without releases still work via main manifest.json)
    rel_tag = str(cache.get("release_tag") or "")
    rel_name = str(cache.get("release_name") or "")
    rel_notes = str(cache.get("release_notes") or "")
    rel_url = str(cache.get("release_url") or f"https://github.com/{slug}/releases")
    rel_date = str(cache.get("release_date") or "")
    rel_etag = "" if force else str(cache.get("release_etag") or "")
    try:
        st_r, body_r, hdr_r = _http_get_bytes(
            f"{api_base}/repos/{slug}/releases/latest",
            _build_headers(loc_ver, github_token, is_api=True, etag=rel_etag),
            timeout=10.0,
        )
        if st_r == 200:
            rj = json.loads(body_r.decode("utf-8"))
            rel_tag = str(rj.get("tag_name") or "").strip()
            rel_name = str(rj.get("name") or rel_tag).strip()
            rel_notes = str(rj.get("body") or "").strip()[:1200]
            rel_url = str(rj.get("html_url") or rel_url).strip()
            rel_date = str(rj.get("published_at") or "").strip()[:19].replace("T", " ")
            rel_etag = hdr_r.get("etag") or ""
    except Exception:
        pass

    # 2. Check latest commit on main (with ETag 304 support)
    commit_sha = str(cache.get("commit_sha") or "")
    commit_msg = str(cache.get("commit_msg") or "")
    commit_date = str(cache.get("commit_date") or "")
    commit_etag = "" if force else str(cache.get("commit_etag") or "")
    try:
        st_c, body_c, hdr_c = _http_get_bytes(
            f"{api_base}/repos/{slug}/commits/main",
            _build_headers(loc_ver, github_token, is_api=True, etag=commit_etag),
            timeout=10.0,
        )
        if st_c == 200:
            cj = json.loads(body_c.decode("utf-8"))
            commit_sha = str(cj.get("sha") or "").strip()
            c_inner = cj.get("commit") or {}
            commit_msg = str(c_inner.get("message") or "").splitlines()[0].strip()[:120]
            commit_date = str((c_inner.get("committer") or {}).get("date") or "").strip()[:19].replace("T", " ")
            commit_etag = hdr_c.get("etag") or ""
    except Exception:
        pass

    # 3. Fetch remote manifest.json (commit-pinned if SHA known, else cache-busted main)
    bust = int(time.time())
    man_url = f"{raw_base}/{slug}/{commit_sha}/manifest.json" if commit_sha else f"{raw_base}/{slug}/main/manifest.json?t={bust}"
    remote_manifest = None
    man_err = ""
    for candidate_u in (man_url, f"{raw_base}/{slug}/main/manifest.json?t={bust}"):
        try:
            st_m, body_m, _ = _http_get_bytes(candidate_u, _build_headers(loc_ver, github_token, is_api=False), timeout=12.0)
            if st_m == 200:
                remote_manifest = json.loads(body_m.decode("utf-8"))
                break
            man_err = f"HTTP {st_m}"
        except Exception as e:
            man_err = str(e)

    if not isinstance(remote_manifest, dict):
        return {
            "ok": False,
            "repo": slug,
            "local_version": loc_ver,
            "local_codename": loc_code,
            "update_available": False,
            "error": f"Could not fetch remote manifest.json from {slug}: {man_err}",
        }

    remote_ver = str(remote_manifest.get("version") or loc_ver).strip()
    remote_code = str(remote_manifest.get("codename") or "").strip()
    remote_files = remote_manifest.get("files") or {}

    runtime_changes: List[str] = []
    bootstrap_changes: List[str] = []
    up_to_date_count = 0

    for rel_path, expected_sha in remote_files.items():
        if not is_managed_ota_path(rel_path):
            continue
        dest = (base_dir / rel_path).resolve()
        if base_dir.resolve() not in dest.parents and dest != base_dir.resolve():
            continue
        is_same = dest.exists() and bool(expected_sha) and matches_sha256_tolerant(dest.read_bytes(), expected_sha, rel_path)
        if is_same:
            up_to_date_count += 1
        else:
            if rel_path in BOOTSTRAP_FILES:
                bootstrap_changes.append(rel_path)
            else:
                runtime_changes.append(rel_path)

    # Only compare release_tag as SemVer if it looks like an actual version tag (e.g. v8.0.0), never a year/date tag!
    _rel_ver_m = re.match(r"^[vV]?(\d+\.\d+(?:\.\d+)?(?:-(?:alpha|beta|rc)\.\d+)?)(?:\b|-)", str(rel_tag or "").strip())
    rel_tag_semver = _rel_ver_m.group(1) if _rel_ver_m else ""
    local_ahead = _parse_semver_key(loc_ver) > _parse_semver_key(remote_ver)
    newer_manifest_ver = (not local_ahead) and is_remote_version_newer(loc_ver, remote_ver)
    newer_release_ver = (not local_ahead) and bool(rel_tag_semver) and is_remote_version_newer(loc_ver, rel_tag_semver)
    has_real_file_diffs = bool(runtime_changes or bootstrap_changes)
    # Version-Gated Anti-Ghost-Update Rule: every hotfix carries its own version bump.
    # Same-version file-hash drift is surfaced as quiet diagnostic info, never as a fake update banner!
    newer_ver = bool(newer_manifest_ver or (newer_release_ver and has_real_file_diffs))
    update_available = (not local_ahead) and bool(newer_manifest_ver or (newer_release_ver and has_real_file_diffs))
    short_sha = commit_sha[:7] if commit_sha else "main"

    if local_ahead:
        summary = f"✅ Local v{loc_ver} {loc_code} is ahead of {slug}@{short_sha} (v{remote_ver} {remote_code}). No downgrade needed."
    elif update_available:
        parts = []
        parts.append(f"New version v{remote_ver}" + (f" {remote_code}" if remote_code else "") + f" (installed v{loc_ver})")
        if runtime_changes:
            parts.append(f"{len(runtime_changes)} runtime file(s)")
        if bootstrap_changes:
            parts.append(f"{len(bootstrap_changes)} bootstrapper file(s)")
        summary = f"✨ Update available on {slug}@{short_sha}: " + " · ".join(parts)
    elif has_real_file_diffs:
        diff_n = len(runtime_changes) + len(bootstrap_changes)
        summary = f"✅ Up to date (v{loc_ver} {loc_code}). {diff_n} file(s) differ locally from {slug}@{short_sha} (no new version)."
    else:
        summary = f"✅ Up to date! Installed v{loc_ver} {loc_code} matches {slug}@{short_sha} ({up_to_date_count}/{len(remote_files)} files verified)."

    result = {
        "ok": True,
        "repo": slug,
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "local_version": loc_ver,
        "local_codename": loc_code,
        "remote_version": remote_ver,
        "remote_codename": remote_code,
        "local_ahead": local_ahead,
        "is_newer_version": newer_ver,
        "update_available": update_available,
        "release_tag": rel_tag,
        "release_name": rel_name,
        "release_notes": rel_notes,
        "release_url": rel_url,
        "release_date": rel_date,
        "commit_sha": short_sha,
        "commit_full_sha": commit_sha,
        "commit_msg": commit_msg,
        "commit_date": commit_date,
        "runtime_changes": runtime_changes,
        "bootstrap_changes": bootstrap_changes,
        "total_changes": len(runtime_changes) + len(bootstrap_changes),
        "up_to_date_count": up_to_date_count,
        "total_tracked": len(remote_files),
        "summary": summary,
    }

    try:
        cache_p.write_text(json.dumps({
            "repo": slug,
            "release_tag": rel_tag,
            "release_name": rel_name,
            "release_notes": rel_notes,
            "release_url": rel_url,
            "release_date": rel_date,
            "release_etag": rel_etag,
            "commit_sha": commit_sha,
            "commit_msg": commit_msg,
            "commit_date": commit_date,
            "commit_etag": commit_etag,
            "checked_at": result["checked_at"],
        }, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return result


def apply_staged_zipball_bytes(
    base_dir: Path,
    zip_bytes: bytes,
    include_bootstrap: bool = True,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Extracts a GitHub repo zipball into isolated `.temp_cache/ota_stage_<ts>/`, filters strictly
    through `is_managed_ota_path`, verifies `manifest.json` SHA-256 + Python AST/compile gate
    across ALL staged `.py` files, backs up golden `.good` copies, and atomically swaps live files.
    Never touches user DBs, configs, models, priority_pdfs, custom_assets, vault_files, or plugins!
    """
    log = log_fn or (lambda _m: None)
    base_res = base_dir.resolve()
    stock_dir = base_res / "stock_vault"
    stock_dir.mkdir(parents=True, exist_ok=True)
    stage_dir = base_res / ".temp_cache" / f"ota_stage_{int(time.time() * 1000)}"
    stage_dir.mkdir(parents=True, exist_ok=True)

    staged_files: Dict[str, bytes] = {}
    warnings_list: List[str] = []
    _is_local_myof_fork = False
    _pm_local = base_res / "fieldkit" / "project_meta.py"
    if _pm_local.is_file():
        try:
            _pm_txt = _pm_local.read_text(encoding="utf-8", errors="ignore")
            _m_gh = re.search(r'^GITHUB_REPO\s*=\s*["\']([^"\']+)["\']', _pm_txt, flags=re.M)
            if _m_gh and _m_gh.group(1).strip().lower() not in ("enzeeeru/fieldkit-llm", "enzeeeru/aethervault-studio"):
                _is_local_myof_fork = True
        except Exception:
            pass

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
            if zf.testzip() is not None:
                return {"ok": False, "error": "Downloaded archive failed CRC integrity test — aborted safely (0 files changed)."}
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if not names:
                return {"ok": False, "error": "Downloaded archive is empty."}
            # Detect GitHub top-level folder prefix (e.g. 'AetherVault-Studio-main/')
            first_parts = {n.split("/", 1)[0] for n in names if "/" in n}
            strip_prefix = (next(iter(first_parts)) + "/") if (len(first_parts) == 1 and all("/" in n for n in names)) else ""

            for member in names:
                rel = member[len(strip_prefix):] if (strip_prefix and member.startswith(strip_prefix)) else member
                rel = rel.replace("\\", "/").lstrip("/")
                if not is_managed_ota_path(rel):
                    continue
                if rel in BOOTSTRAP_FILES and not include_bootstrap and (base_res / rel).exists():
                    continue
                if _is_local_myof_fork and (rel == "fieldkit/project_meta.py" or rel.startswith(("custom_ui/", "custom_tools/", "custom_themes/", "custom_modes/", "custom_locales/", "custom_wiki/", "presets/"))) and (base_res / rel).exists():
                    continue
                raw_b = zf.read(member)
                staged_files[rel] = raw_b

        if not staged_files:
            return {"ok": False, "error": "Archive contained 0 managed Fieldkit LLM runtime files."}

        # 1. Verify against archive's manifest.json SHA-256 (if included)
        remote_ver = ""
        remote_code = ""
        if "manifest.json" in staged_files:
            _sig_ok, _sig_msg = verify_manifest_signature(staged_files["manifest.json"], staged_files.get("manifest.sig"))
            if not _sig_ok:
                return {"ok": False, "error": f"OTA Integrity Mismatch: {_sig_msg}"}
            try:
                m_obj = json.loads(staged_files["manifest.json"].decode("utf-8"))
                if not isinstance(m_obj, dict):
                    return {"ok": False, "error": "Staged manifest.json is not a valid JSON object — aborted safely (0 live files touched)."}
                remote_ver = str(m_obj.get("version") or "")
                remote_code = str(m_obj.get("codename") or "")
                m_files = m_obj.get("files") or {}
                for rel, raw_b in list(staged_files.items()):
                    exp = m_files.get(rel)
                    if exp and not matches_sha256_tolerant(raw_b, exp, rel):
                        return {
                            "ok": False,
                            "error": f"SHA-256 integrity mismatch for '{rel}' inside update package — aborted safely (0 live files touched).",
                        }
            except Exception as me:
                return {
                    "ok": False,
                    "error": f"Staged manifest.json is malformed ({me}) — aborted safely (0 live files touched).",
                }

        # 2. Pre-flight Python Syntax & AST Gate across ALL staged .py files BEFORE writing a single live file!
        for rel, raw_b in staged_files.items():
            ok_py, py_err = verify_python_bytes(raw_b, rel)
            if not ok_py:
                return {
                    "ok": False,
                    "error": f"{py_err} — Full update aborted BEFORE modifying any live files!",
                }

        # 3. Write verified files to staging dir first, then swap atomically into live base_dir
        updated_runtime: List[str] = []
        updated_bootstrap: List[str] = []
        unchanged_count = 0

        for rel, raw_b in sorted(staged_files.items()):
            dest = (base_res / rel).resolve()
            if base_res not in dest.parents and dest != base_res:
                continue
            # Check if file bytes already identical
            if dest.exists() and dest.read_bytes() == normalize_script_eols(dest, raw_b):
                unchanged_count += 1
                continue
            # Backup golden copies of critical core scripts before overwriting
            if dest.exists() and dest.parent == base_res and dest.name in ("assistant_server.py", "ui_studio.html", "manager.py"):
                shutil.copy2(dest, stock_dir / f"{dest.name}.good")
            write_bytes_atomic(dest, raw_b)
            if rel in BOOTSTRAP_FILES:
                updated_bootstrap.append(rel)
            else:
                updated_runtime.append(rel)
            log(f"[FULL OTA] Installed {rel} ({len(raw_b):,} bytes)")

        all_updated = updated_runtime + updated_bootstrap
        restart_needed = any(f.endswith(".py") for f in all_updated)
        ver_lbl = f"v{remote_ver}" + (f" {remote_code}" if remote_code else "") if remote_ver else "latest"
        out_msg = (
            f"[FULL UPDATE OK] Downloaded & verified full package ({ver_lbl}): "
            f"{len(all_updated)} file(s) updated ({len(updated_runtime)} runtime, {len(updated_bootstrap)} bootstrapper), "
            f"{unchanged_count} already identical. "
            + ("Restart server & hard-refresh browser (Ctrl+Shift+R) to apply!" if restart_needed else "Reload browser (Ctrl+Shift+R) to apply!")
        )
        return {
            "ok": True,
            "mode": "full_zipball",
            "version": remote_ver,
            "codename": remote_code,
            "updated": all_updated,
            "updated_runtime": updated_runtime,
            "updated_bootstrap": updated_bootstrap,
            "unchanged_count": unchanged_count,
            "total_staged": len(staged_files),
            "restart_required": restart_needed,
            "warnings": warnings_list,
            "output": out_msg,
        }
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)


def download_full_update(
    base_dir: Path,
    repo_slug: str = "EnZeeeRu/fieldkit-llm",
    include_bootstrap: bool = True,
    github_token: str = "",
    offline_mode: bool = False,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """
    Full Update Download (Single GitHub Archive Zipball -> Manifest Full-Pull Fallback):
    Downloads the entire verified repository spectrum from GitHub, syntax-gates all Python files,
    and updates managed files cleanly (including Bootstrapper if requested) while leaving user data untouched.
    """
    log = log_fn or (lambda _m: None)
    slug = (repo_slug or "EnZeeeRu/fieldkit-llm").strip().strip("/")
    if offline_mode:
        return {"ok": False, "output": "[FULL OTA] Offline Mode is ON — disable Offline Mode first."}

    loc_ver, _, _ = read_local_manifest_info(base_dir)
    custom_zip_url = os.environ.get("AVS_GITHUB_ZIP_URL", "").strip()
    zip_urls = [custom_zip_url] if custom_zip_url else [
        f"https://codeload.github.com/{slug}/zip/refs/heads/main",
        f"https://github.com/{slug}/archive/refs/heads/main.zip",
    ]
    headers = _build_headers(loc_ver, github_token, is_api=False)
    zip_err = ""
    for zu in zip_urls:
        try:
            log(f"[FULL OTA] Downloading full update archive from {zu} ...")
            st, data, _ = _http_get_bytes(zu, headers, timeout=45.0)
            if st == 200 and len(data) >= 22:
                res = apply_staged_zipball_bytes(base_dir, data, include_bootstrap=include_bootstrap, log_fn=log)
                if res.get("ok"):
                    return res
                zip_err = res.get("error") or "Verification failed"
                # If verification explicitly rejected corrupt/broken code, DO NOT bypass safety!
                if "syntax gate" in zip_err.lower() or "integrity mismatch" in zip_err.lower():
                    return {"ok": False, "output": f"[FULL OTA BLOCKED] {zip_err}", "error": zip_err}
            else:
                zip_err = f"HTTP {st}"
        except Exception as e:
            zip_err = str(e)

    # Fallback: download every file tracked in manifest.json into an in-memory zip and pass through the exact same gate!
    raw_base = os.environ.get("AVS_GITHUB_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
    bust = int(time.time())
    try:
        st_m, man_raw, _ = _http_get_bytes(f"{raw_base}/{slug}/main/manifest.json?t={bust}", headers, timeout=15.0)
        if st_m != 200:
            return {"ok": False, "output": f"[FULL OTA ERROR] Zipball ({zip_err}) and manifest.json fallback (HTTP {st_m}) both failed."}
        m_obj = json.loads(man_raw.decode("utf-8"))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("manifest.json", man_raw)
            for rel in (m_obj.get("files") or {}).keys():
                if not is_managed_ota_path(rel):
                    continue
                if rel in BOOTSTRAP_FILES and not include_bootstrap and (base_dir / rel).exists():
                    continue
                st_f, raw_f, _ = _http_get_bytes(f"{raw_base}/{slug}/main/{rel}?t={bust}", headers, timeout=25.0)
                if st_f != 200:
                    return {"ok": False, "output": f"[FULL OTA ERROR] Failed to fetch {rel} (HTTP {st_f}) — aborted safely."}
                zf.writestr(rel, raw_f)
        res = apply_staged_zipball_bytes(base_dir, buf.getvalue(), include_bootstrap=include_bootstrap, log_fn=log)
        if res.get("ok"):
            res["mode"] = "full_manifest_fallback"
            return res
        return {"ok": False, "output": f"[FULL OTA ERROR] {res.get('error', 'Failed')}", "error": res.get("error")}
    except Exception as fe:
        return {"ok": False, "output": f"[FULL OTA ERROR] Zipball ({zip_err}) & manifest fallback failed: {fe}"}


def resolve_release_notes(
    manifest_obj: Optional[Dict[str, Any]],
    release_tag: str = "",
    release_title: str = "",
    release_body: str = "",
    commit_msg: str = "",
    remote_version: str = "",
) -> Tuple[str, str, bool]:
    m_obj = manifest_obj if isinstance(manifest_obj, dict) else {}
    tag_low = str(release_tag or "").strip().lower()
    title_low = str(release_title or "").strip().lower()
    is_boot_rel = ("bootstrapper" in tag_low) or ("bootstrapper" in title_low)
    matches_rt = bool(
        not is_boot_rel
        and remote_version
        and release_tag
        and parse_version_tuple(release_tag) == parse_version_tuple(remote_version)
    )
    m_notes = m_obj.get("release_notes")
    if isinstance(m_notes, list) and m_notes:
        text = "\n".join(f"• {str(x).strip()}" for x in m_notes if str(x).strip())
        return text, "manifest", matches_rt
    if isinstance(m_notes, str) and m_notes.strip():
        return m_notes.strip(), "manifest", matches_rt
    if matches_rt and str(release_body or "").strip():
        return str(release_body).strip(), "release", True
    if str(commit_msg or "").strip():
        return str(commit_msg).strip(), "commit", False
    return str(release_body or "").strip() or "No release notes provided.", "fallback", matches_rt



def verify_manifest_signature(
    manifest_bytes: bytes,
    sig_bytes: Optional[bytes],
    pubkey_b64: str = "",
) -> Tuple[bool, str]:
    """
    PEP 458 / TUF-style Ed25519 signature verification for `manifest.json` + `manifest.sig`.
    When `pubkey_b64` is empty, operates in unsigned SHA-256 mode. When a public key is
    pinned (via `fieldkit/project_meta.py` or `AVS_OTA_PUBKEY_B64`), fails closed unless
    `manifest.sig` verifies cleanly against `manifest_bytes`.
    """
    from fieldkit import project_meta as _pm
    pk_b64 = str(pubkey_b64 or _pm.get_ota_signing_pubkey_b64() or "").strip()
    if not pk_b64:
        return True, "unsigned_sha256_mode"
    if not sig_bytes:
        return False, "Missing manifest.sig while a pinned Ed25519 OTA signing key is configured."
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except ImportError:
        return False, "Pinned Ed25519 key requires the 'cryptography' package to verify manifest.sig."
    try:
        pk_raw = base64.b64decode(pk_b64)
        if len(sig_bytes) == 64:
            raw_sig = sig_bytes
        else:
            raw_sig = base64.b64decode(sig_bytes.strip())
        pub = Ed25519PublicKey.from_public_bytes(pk_raw)
        pub.verify(raw_sig, manifest_bytes)
        return True, "ed25519_verified"
    except Exception as exc:
        return False, f"Ed25519 manifest.sig verification FAILED ({type(exc).__name__}): {exc}"

def run_self_test() -> str:
    assert is_managed_ota_path("fieldkit/updater.py")
    assert is_managed_ota_path("requirements.lock.txt")
    assert is_managed_ota_path("custom_locales/README.md")
    assert not is_managed_ota_path("memory_core.db")
    assert is_remote_version_newer("9.0.0", "9.1.0")
    assert not is_remote_version_newer("10.0.0", "9.1.0") and (_parse_semver_key("10.0.0") > _parse_semver_key("9.1.0"))
    assert not is_remote_version_newer("9.1.0", "9.1.0")
    rn, src, m_rt = resolve_release_notes({"release_notes": ["Compass Gate"]}, "bootstrapper-v1", "Bootstrapper", "old", "commit", "9.1.0")
    assert src == "manifest" and "Compass Gate" in rn and m_rt is False
    ok_uns, msg_uns = verify_manifest_signature(b"{}", None, pubkey_b64="")
    assert ok_uns and msg_uns == "unsigned_sha256_mode"
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        sk = Ed25519PrivateKey.generate()
        pk_b64 = base64.b64encode(sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode("ascii")
        sample_m = b'{"version":"10.0.0"}'
        sig_b = sk.sign(sample_m)
        assert verify_manifest_signature(sample_m, sig_b, pubkey_b64=pk_b64)[0] is True
        assert verify_manifest_signature(sample_m + b" ", sig_b, pubkey_b64=pk_b64)[0] is False
        assert verify_manifest_signature(sample_m, None, pubkey_b64=pk_b64)[0] is False
    except ImportError:
        pass
    return "UPDATER_SELFTEST_OK"
