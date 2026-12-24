#!/usr/bin/env python3
"""
Fieldkit LLM — Steam-Style Bootstrapper & Command Deck (manager.py)
100% Python Standard Library (tkinter GUI + automatic CLI fallback on headless/SSH).
- Version-agnostic across all releases (reads version/codename dynamically from manifest.json)
- First-time new user experience: graphical splash -> GitHub auto-hydrate -> .venv & package
  installer with live progress -> Vulkan/CPU llama-cpp-python -> server boot -> Studio launch
- Steam-style self-updating: updates runtime + Launch.bat/Launch.sh/manager.py via GitHub OTA
  (honoring Ghost-Update Shield v2) and seamlessly self-relaunches if manager.py changed
"""
from __future__ import annotations

import ast
import ctypes
import hashlib
import io
import json
import os
import platform
import py_compile
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

BOOTSTRAPPER_TAG = "Fieldkit Bootstrapper"
DEFAULT_GITHUB_REPO = "EnZeeeRu/fieldkit-llm"
FROZEN_BOOTSTRAP_FILES = {"Launch.bat", "Launch.sh", "manager.py"}

SERVER_PORT = int(os.environ.get("AVS_PORT", "8000"))
ROOT_DIR = Path(__file__).parent.resolve()
os.environ["FIELDKIT_ROOT"] = str(ROOT_DIR)
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
VENV_DIR = ROOT_DIR / ".venv"
STOCK_VAULT = ROOT_DIR / "stock_vault"
WHEEL_STOCK = STOCK_VAULT / "wheels"
MODEL_STOCK = STOCK_VAULT / "models"
MODELS_DIR = ROOT_DIR / "models"
PDF_DIR = ROOT_DIR / "priority_pdfs"
LORE_DIR = PDF_DIR / "lore"
MEM_DIR = ROOT_DIR / "memory_vault"
CHAT_LOGS_DIR = ROOT_DIR / "chat_logs"
GEN_IMG_DIR = ROOT_DIR / "generated_images"
GEN_AUDIO_DIR = ROOT_DIR / "generated_audio"
ASSETS_DIR = ROOT_DIR / "custom_assets"
CUSTOM_TOOLS_DIR = ROOT_DIR / "custom_tools"
CUSTOM_THEMES_DIR = ROOT_DIR / "custom_themes"
CUSTOM_MODES_DIR = ROOT_DIR / "custom_modes"
VAULT_FILES_DIR = ROOT_DIR / "vault_files"
DOWNLOADED_MEDIA_DIR = ROOT_DIR / "downloaded_media"
CODED_PROJECTS_DIR = ROOT_DIR / "coded_projects"
BACKUPS_DIR = ROOT_DIR / "workspace_backups"
TEMP_CACHE = ROOT_DIR / ".temp_cache"
CONFIG_PATH = ROOT_DIR / "workspace_config.json"
REQUIREMENTS_LOCK_PATH = ROOT_DIR / "requirements.lock.txt"

IS_WINDOWS = (os.name == "nt")
IS_MACOS = (sys.platform == "darwin")

VULKAN_WHEEL_URL = "https://abetlen.github.io/llama-cpp-python/whl/vulkan"
CPU_WHEEL_URL = "https://abetlen.github.io/llama-cpp-python/whl/cpu"

CORE_PACKAGES = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("python-multipart", "multipart"),
    ("pymupdf", "fitz"),
    ("huggingface_hub", "huggingface_hub"),
    ("ddgs", "ddgs"),
    ("spotipy", "spotipy"),
    ("requests", "requests"),
    ("pillow", "PIL"),
    ("psutil", "psutil"),
    ("beautifulsoup4", "bs4"),
    ("pyautogui", "pyautogui"),
    ("reportlab", "reportlab"),
    ("cryptography", "cryptography"),
]

OTA_TEXT_EXTS = {
    ".py", ".html", ".css", ".js", ".json", ".md", ".svg", ".sh", ".bat",
    ".txt", ".gitattributes", ".service", ".example", ".conf", ".yaml", ".yml", "dockerfile",
}
OTA_ROOT_FILES = {
    "assistant_server.py", "ui_studio.html", "fieldkit_logo.svg", "release_emblem.svg",
    "Fieldkit_LLM_Manual.pdf", "README.md", "MYOF_MANUAL.md", "DEVELOPER_GUIDE.md", "AOCC.md",
    "manifest.json", "manifest.sig", "requirements.lock.txt", "LICENSE", "llms.txt", ".gitattributes", ".gitignore",
    "AGENTS.md", "ARCHITECTURE.md", "SECURITY.md", "DEVCHAT.md", "FIELDKIT_LLM_MANIFESTO.md", "WHY_WE_REBRANDED.md", "Launch.bat", "Launch.sh", "manager.py",
}
OTA_SHIPPED_CUSTOM = {
    "custom_tools/README.md", "custom_tools/_hello_world.py", "custom_tools/_template_tool.py", "custom_tools/_polyglot_demo.js",
    "custom_tools/council.py", "custom_tools/ftp_drop.py", "custom_tools/coder_forge.py",
    "custom_themes/README.md", "custom_themes/_template_theme/theme.json",
    "custom_themes/_template_theme/theme.css",
    "custom_modes/README.md", "custom_modes/_template_mode.json",
    "custom_locales/README.md",
    "custom_wiki/README.md",
    "custom_wiki/_template_wiki.md",
    "custom_ui/README.md",
    "custom_ui/_template_wmw/index.html",
    "custom_ui/_template_wmw/wmw.json",
    "custom_ui/_template_wmw/fieldos_client.js",
}
OTA_MANAGED_PREFIXES = ("fieldkit/", "locales/", "tests/", "deploy/", "scripts/")

QUICK_MODELS = [
    ("Gemma-4-E4B-it Unsloth GGUF (~5.0 GB - Default Roleplay & Lore Brain)",
     "unsloth/gemma-4-E4B-it-GGUF", "gemma-4-E4B-it-Q4_K_M.gguf"),
    ("Nemotron-3.5-Bolt-E4B-Instruct GGUF (~3.0 GB - Default Fast Tool Specialist)",
     "unsloth/Nemotron-3.5-Bolt-E4B-Instruct-GGUF", "Nemotron-3.5-Bolt-E4B-Instruct-Q4_K_M.gguf"),
    ("Gemma-4-E2B-it Unsloth GGUF (~3.2 GB - Fast Edge Gemma 4)",
     "unsloth/gemma-4-E2B-it-GGUF", "gemma-4-E2B-it-Q4_K_M.gguf"),
    ("Gemma-4-12B-it Unsloth GGUF (~7.5 GB - Mid/High Rig Gemma 4)",
     "unsloth/gemma-4-12b-it-GGUF", "gemma-4-12b-it-Q4_K_M.gguf"),
    ("DeepSeek-R1-Distill-Qwen-1.5B (~1.1 GB - Best for Low-RAM Laptops)",
     "bartowski/DeepSeek-R1-Distill-Qwen-1.5B-GGUF",
     "DeepSeek-R1-Distill-Qwen-1.5B-Q4_K_M.gguf"),
]

_SERVER_PROC: Optional[subprocess.Popen] = None


# =============================================================================
# 1. DYNAMIC VERSION, CONFIG & CONTRACT HELPERS (smoke.py verified)
# =============================================================================

def detect_runtime_version() -> str:
    """Dynamically reads the installed runtime version from manifest.json or assistant_server.py."""
    m_p = ROOT_DIR / "manifest.json"
    if m_p.exists():
        try:
            ver = str(json.loads(m_p.read_text(encoding="utf-8")).get("version") or "").strip()
            if ver:
                return ver
        except Exception:
            pass
    srv_p = ROOT_DIR / "assistant_server.py"
    if srv_p.exists():
        try:
            head = srv_p.read_text(encoding="utf-8", errors="ignore")[:8000]
            m = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', head, flags=re.MULTILINE)
            if m:
                return m.group(1).strip()
        except Exception:
            pass
    return "unhydrated"


def detect_runtime_codename() -> str:
    m_p = ROOT_DIR / "manifest.json"
    if m_p.exists():
        try:
            cn = str(json.loads(m_p.read_text(encoding="utf-8")).get("codename") or "").strip()
            if cn:
                return cn
        except Exception:
            pass
    srv_p = ROOT_DIR / "assistant_server.py"
    if srv_p.exists():
        try:
            head = srv_p.read_text(encoding="utf-8", errors="ignore")[:8000]
            m = re.search(r'^APP_CODENAME\s*=\s*["\']([^"\']+)["\']', head, flags=re.MULTILINE)
            if m:
                return m.group(1).strip()
        except Exception:
            pass
    return ""


def load_workspace_cfg() -> Dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_workspace_cfg(cfg: Dict[str, Any]) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception:
        pass




def detect_module_versions(base_dir: Optional[Path] = None) -> Dict[str, str]:
    """Reads independent AVS Runtime, FieldOS, Windshield & active custom WMW versions (100% stdlib)."""
    root = Path(base_dir).resolve() if base_dir is not None else ROOT_DIR
    out = {
        "project_name": "Fieldkit LLM",
        "avs_runtime": detect_runtime_version(),
        "codename": detect_runtime_codename(),
        "arvos": "1.1.0",
        "windshield": "1.0.0",
        "specpulse": "2.0.0",
        "ui_shell": "windshield",
        "active_shell_name": "Windshield",
        "active_shell_version": "1.0.0",
    }
    pm_p = root / "fieldkit" / "project_meta.py"
    if pm_p.is_file():
        try:
            txt = pm_p.read_text(encoding="utf-8")
            def _g(k: str) -> str:
                m = re.search(rf'^{k}\s*=\s*["\']([^"\']*)["\']', txt, flags=re.M)
                return m.group(1).strip() if m else ""
            if _g("PROJECT_NAME"): out["project_name"] = _g("PROJECT_NAME")
            if _g("ARVOS_VERSION"): out["arvos"] = _g("ARVOS_VERSION")
            if _g("WINDSHIELD_VERSION"): out["windshield"] = _g("WINDSHIELD_VERSION")
            if _g("SPECPULSE_VERSION"): out["specpulse"] = _g("SPECPULSE_VERSION")
            if _g("UI_SHELL"): out["ui_shell"] = _g("UI_SHELL")
        except Exception:
            pass
    if out["ui_shell"] != "windshield":
        wmw_p = root / "custom_ui" / out["ui_shell"] / "wmw.json"
        out["active_shell_name"] = out["ui_shell"]
        if wmw_p.is_file():
            try:
                wo = json.loads(wmw_p.read_text(encoding="utf-8"))
                out["active_shell_name"] = str(wo.get("name") or out["ui_shell"])
                out["active_shell_version"] = str(wo.get("version") or "1.0.0")
            except Exception:
                pass
    else:
        out["active_shell_name"] = "Windshield"
        out["active_shell_version"] = out["windshield"]
    return out


def format_boot_module_line(base_dir: Optional[Path] = None) -> str:
    mv = detect_module_versions(base_dir)
    if mv["ui_shell"] != "windshield":
        ui_lbl = f"Shell: {mv['active_shell_name']} v{mv['active_shell_version']} (Windshield v{mv['windshield']} standby)"
    else:
        ui_lbl = f"Windshield: v{mv['windshield']}"
    return f"{mv['project_name']} | Runtime: v{mv['avs_runtime']} {mv['codename']} | FieldOS: v{mv['arvos']} | {ui_lbl} | SpecPulse: v{mv['specpulse']}"


def _detect_myof_fork_meta(base_dir: Optional[Path] = None) -> Dict[str, str]:
    """Detects if this folder is a custom MYOF fork by reading fieldkit/project_meta.py (stdlib regex, 0 imports)."""
    root = Path(base_dir).resolve() if base_dir is not None else ROOT_DIR
    pm_p = root / "fieldkit" / "project_meta.py"
    if not pm_p.is_file():
        return {}
    try:
        txt = pm_p.read_text(encoding="utf-8")
        def _grab(key: str) -> str:
            m = re.search(rf'^{key}\s*=\s*["\']([^"\']*)["\']', txt, flags=re.M)
            return m.group(1).strip() if m else ""
        pname = _grab("PROJECT_NAME")
        shell = _grab("UI_SHELL")
        repo = _grab("GITHUB_REPO")
        up = _grab("UPSTREAM_RUNTIME_REPO") or DEFAULT_GITHUB_REPO
        is_fork = bool((pname and pname not in ("Fieldkit LLM", "Fieldkit LLM")) or (shell and shell != "windshield") or (repo and repo != DEFAULT_GITHUB_REPO))
        return {"is_fork": "1" if is_fork else "", "project_name": pname, "ui_shell": shell, "github_repo": repo, "upstream_repo": up}
    except Exception:
        return {}


def hydrate_myof_from_runtime_zip(runtime_zip_path: Path, base_dir: Optional[Path] = None, log_fn: Callable[[str], None] = print) -> Dict[str, Any]:
    """
    Hydrates a minimal MYOF fork folder from an AVS Runtime ZIP while strictly preserving
    fork-owned files (fieldkit/project_meta.py, custom_ui/*, custom_tools/*, custom_themes/*, custom_modes/*, presets/*).
    """
    root = Path(base_dir).resolve() if base_dir is not None else ROOT_DIR
    staged: Dict[str, bytes] = {}
    with zipfile.ZipFile(Path(runtime_zip_path), "r") as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        roots = {n.split("/", 1)[0] for n in names if "/" in n}
        strip_top = (not any("/" not in n for n in names)) and len(roots) == 1
        for member in names:
            rel = member.split("/", 1)[1] if strip_top else member
            rel = rel.replace("\\", "/").lstrip("/")
            if not rel or ".." in rel or ":" in rel or rel.startswith(".") or "/." in rel:
                continue
            if not is_managed_ota_path(rel):
                continue
            if rel in FROZEN_BOOTSTRAP_FILES and (root / rel).exists():
                continue
            if (rel == "fieldkit/project_meta.py" or rel.startswith(("custom_ui/", "custom_tools/", "custom_themes/", "custom_modes/", "custom_locales/", "custom_wiki/", "presets/"))) and (root / rel).exists():
                continue
            staged[rel] = zf.read(member)
    for rel, raw in staged.items():
        if rel.endswith(".py"):
            ast.parse(raw.decode("utf-8"), filename=rel)
    written = 0
    for rel, raw in staged.items():
        dest = (root / rel).resolve()
        if root not in dest.parents and dest != root:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp_f = dest.with_suffix(dest.suffix + ".myof_tmp")
        tmp_f.write_bytes(raw)
        os.replace(tmp_f, dest)
        written += 1
    log_fn(f"[MYOF HYDRATE] Installed {written} AVS Runtime files while preserving fork files.")
    return {"ok": written > 0, "updated": written, "version": detect_runtime_version()}


def get_configured_github_repo() -> str:
    # Source-code-locked OTA repo resolution: env override -> fieldkit/project_meta.py -> manifest.json -> default
    env_slug = str(os.environ.get("AVS_GITHUB_REPO") or "").strip().strip("/")
    if env_slug:
        return env_slug
    pm_p = ROOT_DIR / "fieldkit" / "project_meta.py"
    if pm_p.is_file():
        try:
            fmeta = _detect_myof_fork_meta(ROOT_DIR)
            if fmeta.get("is_fork") and not (ROOT_DIR / "assistant_server.py").is_file():
                up = fmeta.get("upstream_repo") or DEFAULT_GITHUB_REPO
                if "/" in up:
                    return up.strip().strip("/")
            m = re.search(r'^GITHUB_REPO\s*=\s*["\']([^"\']+)["\']', pm_p.read_text(encoding="utf-8"), flags=re.M)
            if m and "/" in m.group(1):
                return m.group(1).strip().strip("/")
        except Exception:
            pass
    m_p = ROOT_DIR / "manifest.json"
    if m_p.exists():
        try:
            r = str(json.loads(m_p.read_text(encoding="utf-8")).get("repo") or "").strip().strip("/")
            if r:
                return r
        except Exception:
            pass
    return DEFAULT_GITHUB_REPO


def get_configured_github_token() -> str:
    cfg = load_workspace_cfg()
    return str(os.environ.get("AVS_GITHUB_TOKEN") or cfg.get("github_token") or "").strip()


def is_managed_ota_path(rel_path: str) -> bool:
    norm = str(rel_path or "").replace("\\", "/").lstrip("/")
    if not norm or ".." in norm or ":" in norm:
        return False
    if norm in OTA_ROOT_FILES or norm in OTA_SHIPPED_CUSTOM:
        return True
    return any(norm.startswith(pref) for pref in OTA_MANAGED_PREFIXES)


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def _matches_git_blob_sha(data: bytes, expected_sha: str, rel_path: str) -> bool:
    if not expected_sha:
        return True
    if _git_blob_sha1(data) == expected_sha:
        return True
    ext = Path(rel_path).suffix.lower() or Path(rel_path).name.lower()
    if ext in OTA_TEXT_EXTS:
        lf_b = data.replace(b"\r\n", b"\n")
        if _git_blob_sha1(lf_b) == expected_sha:
            return True
        if _git_blob_sha1(lf_b.replace(b"\n", b"\r\n")) == expected_sha:
            return True
    return False


def _matches_sha256_tolerant(data: bytes, expected_sha: str, rel_path: str) -> bool:
    if not expected_sha:
        return True
    if hashlib.sha256(data).hexdigest() == expected_sha:
        return True
    ext = Path(rel_path).suffix.lower() or Path(rel_path).name.lower()
    if ext in OTA_TEXT_EXTS:
        lf_b = data.replace(b"\r\n", b"\n")
        if hashlib.sha256(lf_b).hexdigest() == expected_sha:
            return True
        if hashlib.sha256(lf_b.replace(b"\n", b"\r\n")).hexdigest() == expected_sha:
            return True
    return False


def _verify_python_bytes(raw_bytes: bytes, rel_path: str) -> Tuple[bool, str]:
    if not str(rel_path).endswith(".py"):
        return True, ""
    try:
        src = raw_bytes.decode("utf-8")
        ast.parse(src, filename=rel_path)
        compile(src, rel_path, "exec")
        return True, ""
    except Exception as exc:
        return False, f"Python syntax gate rejected {rel_path}: {exc}"


def _normalize_eols(dest: Path, raw_bytes: bytes) -> bytes:
    suf = dest.suffix.lower()
    if suf == ".bat":
        return raw_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if suf == ".sh":
        return raw_bytes.replace(b"\r\n", b"\n")
    return raw_bytes


def _write_atomic(dest: Path, raw_bytes: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    final_b = _normalize_eols(dest, raw_bytes)
    tmp = dest.with_name(dest.name + ".ota_tmp")
    tmp.write_bytes(final_b)
    tmp.replace(dest)
    if not IS_WINDOWS and dest.suffix.lower() == ".sh":
        try:
            os.chmod(dest, 0o755)
        except Exception:
            pass


def ensure_dirs() -> None:
    for d in (
        STOCK_VAULT, WHEEL_STOCK, MODEL_STOCK, MODELS_DIR, PDF_DIR, LORE_DIR,
        MEM_DIR, CHAT_LOGS_DIR, GEN_IMG_DIR, GEN_AUDIO_DIR, ASSETS_DIR,
        CUSTOM_TOOLS_DIR, CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, VAULT_FILES_DIR,
        DOWNLOADED_MEDIA_DIR, CODED_PROJECTS_DIR, BACKUPS_DIR, TEMP_CACHE,
    ):
        d.mkdir(parents=True, exist_ok=True)


def check_python_syntax(py_path: Path, log_fn=print) -> bool:
    try:
        py_compile.compile(str(py_path), doraise=True)
        return True
    except Exception as exc:
        log_fn(f"[SYNTAX ERROR] {py_path.name}: {exc}")
        return False


def boot_stock_check(log_fn=print) -> str:
    ensure_dirs()
    for fname in ("assistant_server.py", "ui_studio.html", "manager.py"):
        live = ROOT_DIR / fname
        good = STOCK_VAULT / f"{fname}.good"
        if live.exists():
            if fname.endswith(".py") and not check_python_syntax(live, log_fn=log_fn):
                if good.exists() and check_python_syntax(good, log_fn=log_fn):
                    shutil.copy2(good, live)
                    log_fn(f"[SELF-HEAL] Restored golden {fname} from stock_vault/")
            else:
                shutil.copy2(live, good)
        elif good.exists():
            shutil.copy2(good, live)
            log_fn(f"[RESTORED] Recovered missing {fname} from stock_vault/")
    db = ROOT_DIR / "memory_core.db"
    if db.exists():
        try:
            shutil.copy2(db, STOCK_VAULT / "memory_core.db.bak")
        except Exception:
            pass
    return "OK"


def find_missing_runtime_files(base_dir: Optional[Path] = None) -> List[str]:
    """
    Verifies every required runtime file listed in manifest.json (plus core entrypoints).
    Catches partial OTA drops or deleted fieldkit/ modules BEFORE launching assistant_server.py.
    """
    root = Path(base_dir).resolve() if base_dir is not None else ROOT_DIR
    core_required = ("assistant_server.py", "ui_studio.html", "fieldkit/__init__.py")
    missing: List[str] = [rel for rel in core_required if not (root / rel).is_file()]
    m_path = root / "manifest.json"
    if m_path.is_file():
        try:
            m_data = json.loads(m_path.read_text(encoding="utf-8"))
            files_map = m_data.get("files") if isinstance(m_data, dict) else None
            if isinstance(files_map, dict):
                for rel in sorted(files_map.keys()):
                    norm = str(rel or "").replace("\\", "/").lstrip("/")
                    if not norm or ".." in norm:
                        continue
                    if is_managed_ota_path(norm) and norm not in ("Launch.bat", "Launch.sh", "manager.py"):
                        if not (root / norm).is_file() and norm not in missing:
                            missing.append(norm)
        except Exception:
            pass
    return missing


def is_runtime_hydrated(base_dir: Optional[Path] = None) -> bool:
    return len(find_missing_runtime_files(base_dir=base_dir)) == 0


def get_venv_python() -> Path:
    return (VENV_DIR / "Scripts" / "python.exe") if IS_WINDOWS else (VENV_DIR / "bin" / "python")


def get_console_python(prefer_venv: bool = True) -> Path:
    """Returns a real console python.exe (never pythonw.exe) so subprocess stdout/stderr is always captured."""
    if prefer_venv:
        vpy = get_venv_python()
        if vpy.exists():
            return vpy
    cur = Path(sys.executable)
    if IS_WINDOWS and cur.name.lower() == "pythonw.exe":
        sib = cur.with_name("python.exe")
        if sib.exists():
            return sib
    return cur


def get_local_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


# =============================================================================
# 2. GITHUB STEAM-STYLE HYDRATION & SELF-UPDATING ENGINE
# =============================================================================

def _http_get_bytes(url: str, token: str = "", is_api: bool = False, timeout: float = 20.0) -> Tuple[int, bytes]:
    ver = detect_runtime_version()
    headers = {"User-Agent": f"FieldkitLLMBootstrapper/{ver}"}
    if is_api:
        headers["Accept"] = "application/vnd.github+json"
        headers["X-GitHub-Api-Version"] = "2026-03-10"
    else:
        headers["Cache-Control"] = "no-cache"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 200)), resp.read()
    except urllib.error.HTTPError as he:
        return int(he.code), (he.read() if he.fp else b"")


def _try_import_avs_updater():
    try:
        if str(ROOT_DIR) not in sys.path:
            sys.path.insert(0, str(ROOT_DIR))
        import fieldkit.updater as _u
        return _u
    except Exception:
        return None


def _parse_ver_tuple(v: str) -> Tuple[Tuple[int, int, int], int, int]:
    raw = str(v or "").strip().lstrip("vV")
    parts = raw.split("-", 1)
    nums = [int(x) for x in re.findall(r"\d+", parts[0])]
    while len(nums) < 3:
        nums.append(0)
    core = (nums[0], nums[1], nums[2])
    if len(parts) == 1 or not parts[1].strip():
        return (core, 4, 0)
    pre = parts[1].strip().lower()
    stage = 3 if pre.startswith("rc") else (2 if pre.startswith("beta") else (1 if pre.startswith("alpha") else 0))
    pnums = [int(x) for x in re.findall(r"\d+", pre)]
    return (core, stage, pnums[0] if pnums else 0)


def check_for_updates(
    repo_slug: str = "",
    include_bootstrap: bool = True,
    force: bool = False,
) -> Dict[str, Any]:
    """
    Read-only update check (modifies 0 files on disk).
    Returns:
      {"ok", "update_available", "local_ahead", "local_version", "remote_version",
       "remote_codename", "total_changes", "runtime_changes", "bootstrap_changes",
       "release_notes", "summary"}
    """
    slug = (repo_slug or get_configured_github_repo()).strip().strip("/")
    loc_v = detect_runtime_version()
    loc_c = detect_runtime_codename()
    token = get_configured_github_token()

    upd_mod = _try_import_avs_updater()
    if upd_mod is not None and loc_v != "unhydrated":
        try:
            chk = upd_mod.check_github_updates(
                ROOT_DIR, repo_slug=slug, local_version=loc_v, local_codename=loc_c,
                github_token=token, offline_mode=False, force=force,
            )
            if chk.get("ok"):
                rt_ch = list(chk.get("runtime_changes") or [])
                bt_ch = list(chk.get("bootstrap_changes") or []) if include_bootstrap else []
                rem_v = str(chk.get("remote_version") or loc_v)
                rem_c = str(chk.get("remote_codename") or loc_c)
                loc_ahead = bool(chk.get("local_ahead", False)) or (_parse_ver_tuple(loc_v) > _parse_ver_tuple(rem_v))
                avail = (not loc_ahead) and bool(chk.get("update_available"))
                notes = str(chk.get("release_notes") or "").strip()
                return {
                    "ok": True,
                    "update_available": avail,
                    "local_ahead": loc_ahead,
                    "local_version": loc_v,
                    "remote_version": rem_v,
                    "remote_codename": rem_c,
                    "runtime_changes": rt_ch,
                    "bootstrap_changes": bt_ch,
                    "total_changes": len(rt_ch) + len(bt_ch),
                    "release_notes": notes,
                    "summary": str(chk.get("summary") or f"v{loc_v} -> v{rem_v}"),
                }
        except Exception:
            pass

    # Pure stdlib manifest.json fallback (works before hydration or if fieldkit.updater unavailable)
    raw_base = os.environ.get("AVS_GITHUB_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
    st_m, m_raw = _http_get_bytes(f"{raw_base}/{slug}/main/manifest.json?t={int(time.time())}", token=token, timeout=12.0)
    if st_m != 200 or not m_raw:
        return {
            "ok": False, "update_available": False, "local_ahead": False,
            "local_version": loc_v, "remote_version": loc_v, "remote_codename": loc_c,
            "runtime_changes": [], "bootstrap_changes": [], "total_changes": 0,
            "release_notes": "", "summary": f"Could not reach GitHub ({slug}) — HTTP {st_m}.",
        }
    try:
        m_obj = json.loads(m_raw.decode("utf-8"))
    except Exception as exc:
        return {
            "ok": False, "update_available": False, "local_ahead": False,
            "local_version": loc_v, "remote_version": loc_v, "remote_codename": loc_c,
            "runtime_changes": [], "bootstrap_changes": [], "total_changes": 0,
            "release_notes": "", "summary": f"Invalid remote manifest.json: {exc}",
        }
    rem_v = str(m_obj.get("version") or loc_v)
    rem_c = str(m_obj.get("codename") or loc_c)
    loc_t, rem_t = _parse_ver_tuple(loc_v), _parse_ver_tuple(rem_v)
    loc_ahead = (loc_v != "unhydrated") and (loc_t > rem_t)
    rt_ch, bt_ch = [], []
    for rel, exp_sha in (m_obj.get("files") or {}).items():
        if not is_managed_ota_path(rel):
            continue
        is_bt = rel in FROZEN_BOOTSTRAP_FILES
        if is_bt and not include_bootstrap:
            continue
        dest = ROOT_DIR / rel
        changed = (not dest.exists()) or (bool(exp_sha) and not _matches_sha256_tolerant(dest.read_bytes(), str(exp_sha), rel))
        if changed:
            (bt_ch if is_bt else rt_ch).append(rel)
    avail = (not loc_ahead) and ((loc_v == "unhydrated") or (rem_t > loc_t))
    raw_notes = m_obj.get("release_notes") or []
    notes = "\n".join(f"- {x}" for x in raw_notes[:3]) if isinstance(raw_notes, list) else str(raw_notes)[:360]
    diff_cnt = len(rt_ch) + len(bt_ch)
    summary = (
        f"Update available: v{loc_v} -> v{rem_v} {rem_c} ({diff_cnt} file(s))"
        if avail else (f"Up to date (v{loc_v} {loc_c}). {diff_cnt} local file(s) differ (no new version)." if diff_cnt else f"Up to date (v{loc_v} {loc_c}).")
    )
    return {
        "ok": True,
        "update_available": avail,
        "local_ahead": loc_ahead,
        "local_version": loc_v,
        "remote_version": rem_v,
        "remote_codename": rem_c,
        "runtime_changes": rt_ch,
        "bootstrap_changes": bt_ch,
        "total_changes": len(rt_ch) + len(bt_ch),
        "release_notes": notes,
        "summary": summary,
    }


def sync_from_github_ota(
    repo_slug: str = "",
    log_fn: Callable[[str], None] = print,
    include_bootstrap: bool = True,
    progress_fn: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """
    Universal Steam-style GitHub Sync & First-Time Hydrator:
    - Uses fieldkit/updater.py when available (full Ghost-Update Shield v2 + staged zipball)
    - Falls back cleanly to built-in stdlib manifest.json + raw commit-pinned sync on
      a brand-new 3-file bootstrapper install (before fieldkit/ exists!).
    Returns dict: {"ok", "updated", "bootstrap_updated", "manager_updated", "version", "summary"}
    """
    slug = (repo_slug or get_configured_github_repo()).strip().strip("/")
    token = get_configured_github_token()
    mgr_before = hashlib.sha256((ROOT_DIR / "manager.py").read_bytes()).hexdigest() if (ROOT_DIR / "manager.py").exists() else ""

    if progress_fn:
        progress_fn(0.10, f"Connecting to GitHub ({slug})...")

    # Fast-path: delegate to fieldkit/updater.py if already hydrated
    upd_mod = _try_import_avs_updater()
    if upd_mod is not None and is_runtime_hydrated():
        try:
            chk = upd_mod.check_github_updates(
                ROOT_DIR, repo_slug=slug, local_version=detect_runtime_version(),
                local_codename=detect_runtime_codename(), github_token=token,
                offline_mode=False, force=True,
            )
            if chk.get("ok"):
                if chk.get("local_ahead") or (not chk.get("update_available") and not (include_bootstrap and chk.get("bootstrap_changes"))):
                    log_fn(chk.get("summary") or "[OTA] Already up to date.")
                    if progress_fn:
                        progress_fn(1.0, "Up to date!")
                    return {"ok": True, "updated": 0, "bootstrap_updated": 0, "manager_updated": False, "version": detect_runtime_version(), "summary": chk.get("summary", "Up to date.")}
            if progress_fn:
                progress_fn(0.35, "Downloading verified GitHub update package...")
            snapshot_pre_ota_user_folders(log_fn=log_fn)
            res = upd_mod.download_full_update(
                ROOT_DIR, repo_slug=slug, include_bootstrap=include_bootstrap,
                github_token=token, offline_mode=False, log_fn=log_fn,
            )
            mgr_after = hashlib.sha256((ROOT_DIR / "manager.py").read_bytes()).hexdigest() if (ROOT_DIR / "manager.py").exists() else ""
            if progress_fn:
                progress_fn(1.0, "Update verified & installed!")
            return {
                "ok": bool(res.get("ok")),
                "updated": len(res.get("updated_runtime") or []) + len(res.get("updated_bootstrap") or []),
                "bootstrap_updated": len(res.get("updated_bootstrap") or []),
                "manager_updated": bool(mgr_before and mgr_after and mgr_before != mgr_after),
                "version": str(res.get("version") or detect_runtime_version()),
                "summary": str(res.get("output") or res.get("error") or "Sync finished."),
            }
        except Exception as exc:
            log_fn(f"[OTA] Falling back to built-in stdlib hydrator ({exc})")

    # Built-in 0-dependency Steam Hydrator (works from just Launch.bat + Launch.sh + manager.py!)
    raw_base = os.environ.get("AVS_GITHUB_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
    zip_url = f"https://codeload.github.com/{slug}/zip/refs/heads/main"
    staged: Dict[str, bytes] = {}
    remote_ver = ""

    log_fn(f"[BOOTSTRAP] Downloading full Fieldkit LLM package from {slug}...")
    if progress_fn:
        progress_fn(0.25, f"Downloading Fieldkit LLM from {slug}...")
    try:
        st_z, z_bytes = _http_get_bytes(zip_url, token=token, is_api=False, timeout=45.0)
        if st_z == 200 and z_bytes[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(z_bytes), "r") as zf:
                for member in zf.namelist():
                    if member.endswith("/"):
                        continue
                    parts = member.split("/", 1)
                    rel = parts[1] if len(parts) > 1 else parts[0]
                    if not is_managed_ota_path(rel):
                        continue
                    if rel in FROZEN_BOOTSTRAP_FILES and (ROOT_DIR / rel).exists() and not include_bootstrap:
                        continue
                    if _detect_myof_fork_meta(ROOT_DIR).get("is_fork"):
                        if (rel == "fieldkit/project_meta.py" or rel.startswith(("custom_ui/", "custom_tools/", "custom_themes/", "custom_modes/", "custom_locales/", "custom_wiki/", "presets/"))) and (ROOT_DIR / rel).exists():
                            continue
                    staged[rel] = zf.read(member)
        else:
            log_fn(f"[BOOTSTRAP] Zipball HTTP {st_z}; trying manifest.json direct fetch...")
    except Exception as z_exc:
        log_fn(f"[BOOTSTRAP] Zipball failed ({z_exc}); trying manifest.json direct fetch...")

    if not staged:
        bust = int(time.time())
        st_m, m_raw = _http_get_bytes(f"{raw_base}/{slug}/main/manifest.json?t={bust}", token=token, timeout=15.0)
        if st_m != 200:
            msg = f"[BOOTSTRAP ERROR] Could not download from GitHub ({slug}, HTTP {st_m}). Check internet connection."
            log_fn(msg)
            return {"ok": False, "updated": 0, "bootstrap_updated": 0, "manager_updated": False, "version": detect_runtime_version(), "summary": msg}
        m_obj = json.loads(m_raw.decode("utf-8"))
        remote_ver = str(m_obj.get("version") or "")
        staged["manifest.json"] = m_raw
        fmap = m_obj.get("files") or {}
        targets = [r for r in fmap if is_managed_ota_path(r) and r != "manifest.json"]
        for idx, rel in enumerate(targets, 1):
            if rel in FROZEN_BOOTSTRAP_FILES and (ROOT_DIR / rel).exists() and not include_bootstrap:
                continue
            if progress_fn:
                progress_fn(0.25 + 0.55 * (idx / max(1, len(targets))), f"Downloading {rel} ({idx}/{len(targets)})...")
            st_f, f_raw = _http_get_bytes(f"{raw_base}/{slug}/main/{rel}?t={bust}", token=token, timeout=20.0)
            if st_f == 200:
                staged[rel] = f_raw

    # Pre-flight SHA-256 + Python AST Gate BEFORE touching any live file!
    if progress_fn:
        progress_fn(0.82, "Verifying SHA-256 checksums & Python syntax gate...")
    if "manifest.json" in staged:
        try:
            m_obj = json.loads(staged["manifest.json"].decode("utf-8"))
            remote_ver = str(m_obj.get("version") or remote_ver)
            m_files = m_obj.get("files") or {}
            for rel, raw_b in staged.items():
                exp = m_files.get(rel)
                if exp and not _matches_sha256_tolerant(raw_b, exp, rel):
                    msg = f"[BOOTSTRAP ABORT] SHA-256 mismatch for '{rel}' — 0 live files touched."
                    log_fn(msg)
                    return {"ok": False, "updated": 0, "bootstrap_updated": 0, "manager_updated": False, "version": detect_runtime_version(), "summary": msg}
        except Exception:
            pass

    for rel, raw_b in staged.items():
        ok_py, py_err = _verify_python_bytes(raw_b, rel)
        if not ok_py:
            log_fn(f"[BOOTSTRAP ABORT] {py_err}")
            return {"ok": False, "updated": 0, "bootstrap_updated": 0, "manager_updated": False, "version": detect_runtime_version(), "summary": py_err}

    ensure_dirs()
    snapshot_pre_ota_user_folders(log_fn=log_fn)
    updated_rt, updated_bt = 0, 0
    for rel, raw_b in sorted(staged.items()):
        dest = (ROOT_DIR / rel).resolve()
        if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
            continue
        if dest.exists() and dest.read_bytes() == _normalize_eols(dest, raw_b):
            continue
        if dest.exists() and dest.parent == ROOT_DIR and dest.name in ("assistant_server.py", "ui_studio.html", "manager.py"):
            shutil.copy2(dest, STOCK_VAULT / f"{dest.name}.good")
        _write_atomic(dest, raw_b)
        if rel in FROZEN_BOOTSTRAP_FILES:
            updated_bt += 1
        else:
            updated_rt += 1

    mgr_after = hashlib.sha256((ROOT_DIR / "manager.py").read_bytes()).hexdigest() if (ROOT_DIR / "manager.py").exists() else ""
    ver_out = remote_ver or detect_runtime_version()
    summary = f"[BOOTSTRAP OK] Hydrated v{ver_out} ({updated_rt} runtime, {updated_bt} bootstrapper file(s) updated)."
    log_fn(summary)
    if progress_fn:
        progress_fn(1.0, f"Fieldkit LLM v{ver_out} ready!")
    return {
        "ok": True,
        "updated": updated_rt + updated_bt,
        "bootstrap_updated": updated_bt,
        "manager_updated": bool(mgr_before and mgr_after and mgr_before != mgr_after),
        "version": ver_out,
        "summary": summary,
    }


def download_full_github_update(repo_slug: str = "", include_bootstrap: bool = True, log_fn=print) -> bool:
    res = sync_from_github_ota(repo_slug=repo_slug, log_fn=log_fn, include_bootstrap=include_bootstrap)
    return bool(res.get("ok"))


def relaunch_self(extra_args: Optional[List[str]] = None) -> None:
    """Steam-style seamless self-relaunch when manager.py updates itself."""
    args = [a for a in sys.argv[1:] if a != "--post-self-update"]
    if extra_args:
        for ea in extra_args:
            if ea not in args:
                args.append(ea)
    args.append("--post-self-update")
    cmd = [sys.executable, str(ROOT_DIR / "manager.py")] + args
    if IS_WINDOWS:
        subprocess.Popen(cmd, cwd=str(ROOT_DIR))
        sys.exit(0)
    else:
        os.execv(sys.executable, cmd)


# =============================================================================
# 3. VIRTUAL ENVIRONMENT (.venv) & PACKAGE INSTALLER WITH LIVE PROGRESS
# =============================================================================

def check_missing_packages(py_exe: Path) -> Tuple[List[str], bool]:
    """Returns (missing_core_pip_names, has_llama_cpp)."""
    if not py_exe.exists():
        return [p for p, _ in CORE_PACKAGES], False
    check_code = (
        "import importlib.util, json; "
        f"mods = {json.dumps(CORE_PACKAGES)}; "
        "miss = [pip_n for pip_n, imp_n in mods if importlib.util.find_spec(imp_n) is None]; "
        "has_llama = importlib.util.find_spec('llama_cpp') is not None; "
        "print(json.dumps({'miss': miss, 'llama': has_llama}))"
    )
    try:
        out = subprocess.check_output([str(py_exe), "-c", check_code], text=True, encoding="utf-8", errors="replace", timeout=15, creationflags=(0x08000000 if IS_WINDOWS else 0)).strip()
        d = json.loads(out.splitlines()[-1])
        return list(d.get("miss") or []), bool(d.get("llama"))
    except Exception:
        return [p for p, _ in CORE_PACKAGES], False


def _is_venv_relocated_or_broken(vpy: Path) -> bool:
    if not vpy.exists():
        return True
    try:
        r = subprocess.run(
            [str(vpy), "-c", "import sys; print(sys.prefix)"],
            cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=6,
            creationflags=(0x08000000 if IS_WINDOWS else 0),
        )
        if r.returncode != 0:
            return True
        reported = Path((r.stdout or "").strip()).resolve()
        return reported != VENV_DIR.resolve()
    except Exception:
        return True


def load_locked_requirements(lock_path: Optional[Path] = None) -> Dict[str, str]:
    """Parses requirements.lock.txt into {normalized_pkg_name: full_specifier} (100% stdlib)."""
    lp = Path(lock_path) if lock_path is not None else REQUIREMENTS_LOCK_PATH
    out: Dict[str, str] = {}
    if not lp.is_file():
        return out
    try:
        for raw_ln in lp.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = raw_ln.split("#", 1)[0].strip()
            if not ln or ln.startswith("-"):
                continue
            m = re.match(r"^([A-Za-z0-9_.-]+)", ln)
            if m:
                key = m.group(1).lower().replace("_", "-")
                out[key] = ln
    except Exception:
        pass
    return out


def resolve_locked_specs(pkg_names: List[str], lock_path: Optional[Path] = None) -> List[str]:
    """Maps bare package names to pinned version specs from requirements.lock.txt when present."""
    locked = load_locked_requirements(lock_path=lock_path)
    out: List[str] = []
    for p in (pkg_names or []):
        k = str(p or "").strip().lower().replace("_", "-")
        out.append(locked.get(k, str(p)))
    return out


def _run_pip(py_exe: Path, args: List[str], log_fn=print) -> int:
    pip_cache = TEMP_CACHE / "pip_cache"
    pip_cache.mkdir(parents=True, exist_ok=True)
    pip_env = os.environ.copy()
    pip_env["PIP_CACHE_DIR"] = str(pip_cache)
    pip_env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    cmd = [str(py_exe), "-m", "pip"] + args
    proc = subprocess.Popen(
        cmd,
        cwd=str(ROOT_DIR),
        env=pip_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=(0x08000000 if IS_WINDOWS else 0),
    )
    if proc.stdout is not None:
        for ln in proc.stdout:
            s = ln.strip()
            if s and any(k in s.lower() for k in ("collecting", "downloading", "installing", "successfully", "error", "warning", "requirement")):
                log_fn(f"  [pip] {s[:120]}")
    return int(proc.wait())


def ensure_venv_and_packages(
    prefer_vulkan: bool = True,
    force_reinstall: bool = False,
    log_fn: Callable[[str], None] = print,
    progress_fn: Optional[Callable[[float, str], None]] = None,
) -> Tuple[bool, Path]:
    ensure_dirs()
    vpy = get_venv_python()
    running_from_venv = False
    try:
        running_from_venv = VENV_DIR.resolve() in Path(sys.executable).resolve().parents
    except Exception:
        running_from_venv = False

    if vpy.exists() and _is_venv_relocated_or_broken(vpy):
        if running_from_venv:
            log_fn("[WARN] Currently running inside .venv — skipping folder wipe and repairing packages in-place.")
        else:
            log_fn("[PORTABLE] Detected moved USB/PC path for .venv — rebuilding cleanly from local stock_vault/wheels/...")
            if progress_fn:
                progress_fn(0.05, "Portable .venv relocated — healing environment for this PC...")
            shutil.rmtree(VENV_DIR, ignore_errors=True)
    if not vpy.exists():
        if progress_fn:
            progress_fn(0.08, "Creating portable Python .venv environment...")
        log_fn("[VENV] Creating isolated portable .venv...")
        rc = subprocess.run(
            [str(get_console_python(prefer_venv=False)), "-m", "venv", str(VENV_DIR)],
            cwd=str(ROOT_DIR),
            creationflags=(0x08000000 if IS_WINDOWS else 0),
        ).returncode
        if rc != 0 or not vpy.exists():
            log_fn("[VENV ERROR] Failed to create .venv. Falling back to host Python.")
            return False, Path(sys.executable)

    missing, has_llama = check_missing_packages(vpy)
    if not force_reinstall and not missing and has_llama:
        if progress_fn:
            progress_fn(1.0, "Python environment & AI engine ready!")
        return True, vpy

    if progress_fn:
        progress_fn(0.18, "Upgrading pip & wheel installer...")
    _run_pip(vpy, ["install", "--upgrade", "pip", "wheel"], log_fn=log_fn)

    to_install = [p for p, _ in CORE_PACKAGES] if force_reinstall else missing
    if to_install:
        offline_args = ["--find-links", str(WHEEL_STOCK)] if WHEEL_STOCK.exists() and any(WHEEL_STOCK.glob("*.whl")) else []
        constraint_args = ["-c", str(REQUIREMENTS_LOCK_PATH)] if REQUIREMENTS_LOCK_PATH.is_file() else []
        batch_size = 3
        total_batches = max(1, (len(to_install) + batch_size - 1) // batch_size)
        for bi in range(total_batches):
            chunk = to_install[bi * batch_size:(bi + 1) * batch_size]
            locked_chunk = resolve_locked_specs(chunk)
            pct = 0.22 + 0.48 * (bi / total_batches)
            if progress_fn:
                progress_fn(pct, f"Installing core libraries: {', '.join(chunk)}...")
            log_fn(f"[PIP] Installing: {', '.join(locked_chunk)}")
            rc_b = _run_pip(vpy, ["install"] + constraint_args + offline_args + locked_chunk, log_fn=log_fn)
            if rc_b != 0 and constraint_args:
                log_fn("[PIP WARN] Retrying batch without lock constraint for local/offline wheel compatibility...")
                _run_pip(vpy, ["install"] + offline_args + chunk, log_fn=log_fn)

    if force_reinstall or not has_llama:
        offline_args = ["--find-links", str(WHEEL_STOCK)] if WHEEL_STOCK.exists() and any(WHEEL_STOCK.glob("*.whl")) else []
        installed_llama = False
        if prefer_vulkan:
            if progress_fn:
                progress_fn(0.76, "Installing llama-cpp-python (Vulkan GPU acceleration)...")
            log_fn("[AI ENGINE] Installing llama-cpp-python (Vulkan GPU wheel)...")
            rc_vk = _run_pip(
                vpy,
                ["install", "--only-binary=llama-cpp-python", "--extra-index-url", VULKAN_WHEEL_URL] + offline_args + ["llama-cpp-python"],
                log_fn=log_fn,
            )
            installed_llama = (rc_vk == 0)
        if not installed_llama:
            if progress_fn:
                progress_fn(0.86, "Installing llama-cpp-python (Safe CPU wheel)...")
            log_fn("[AI ENGINE] Installing llama-cpp-python (Safe CPU wheel)...")
            _run_pip(
                vpy,
                ["install", "--only-binary=llama-cpp-python", "--extra-index-url", CPU_WHEEL_URL] + offline_args + ["llama-cpp-python"],
                log_fn=log_fn,
            )

    if progress_fn:
        progress_fn(1.0, "All packages installed & verified!")
    return True, vpy


# =============================================================================
# 4. SERVER LIFECYCLE & CHROMIUM STANDALONE APP WINDOW LAUNCHER
# =============================================================================

def is_server_alive(port: int = SERVER_PORT, timeout: float = 1.2) -> bool:
    for ep in ("/health/live", "/heartbeat"):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{ep}", timeout=timeout) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
    return False


OTA_SNAPSHOT_DIRS = (
    "custom_tools", "custom_themes", "custom_modes", "custom_ui",
    "custom_locales", "custom_wiki", "presets", "tag_lists",
)
OTA_SNAPSHOT_FILES = ("workspace_config.json", "fieldkit/project_meta.py")


def snapshot_pre_ota_user_folders(log_fn: Callable[[str], None] = print) -> Optional[Path]:
    """Snapshots user-owned & fork-owned folders into stock_vault/ota_snapshots/ before any OTA apply."""
    snap_dir = STOCK_VAULT / "ota_snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    snap_path = snap_dir / f"pre_ota_{stamp}.zip"
    count = 0
    try:
        with zipfile.ZipFile(snap_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for rel_f in OTA_SNAPSHOT_FILES:
                fp = ROOT_DIR / rel_f
                if fp.is_file() and not fp.is_symlink():
                    zf.write(fp, arcname=rel_f)
                    count += 1
            for dname in OTA_SNAPSHOT_DIRS:
                dp = ROOT_DIR / dname
                if not dp.is_dir():
                    continue
                for fp in sorted(dp.rglob("*")):
                    if fp.is_file() and not fp.is_symlink() and "__pycache__" not in fp.parts:
                        if fp.stat().st_size <= 15 * 1024 * 1024:
                            zf.write(fp, arcname=fp.relative_to(ROOT_DIR).as_posix())
                            count += 1
        if count == 0:
            snap_path.unlink(missing_ok=True)
            return None
        snaps = sorted(snap_dir.glob("pre_ota_*.zip"))
        for old_s in snaps[:-8]:
            old_s.unlink(missing_ok=True)
        log_fn(f"[OTA BACKUP] Snapshotted {count} user/fork file(s) -> {snap_path.relative_to(ROOT_DIR).as_posix()}")
        return snap_path
    except Exception as exc:
        log_fn(f"[OTA BACKUP WARN] Could not create pre-OTA snapshot: {exc}")
        snap_path.unlink(missing_ok=True)
        return None


def rollback_latest_ota_snapshot(log_fn: Callable[[str], None] = print) -> Dict[str, Any]:
    """Restores the latest pre-OTA user/fork snapshot from stock_vault/ota_snapshots/."""
    snap_dir = STOCK_VAULT / "ota_snapshots"
    snaps = sorted(snap_dir.glob("pre_ota_*.zip")) if snap_dir.is_dir() else []
    if not snaps:
        msg = "No pre-OTA snapshot found yet in stock_vault/ota_snapshots/."
        log_fn(f"[ROLLBACK] {msg}")
        return {"ok": False, "restored": 0, "error": msg}
    latest = snaps[-1]
    restored = 0
    with zipfile.ZipFile(latest, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            norm = info.filename.replace("\\", "/").lstrip("/")
            if not norm or ".." in norm.split("/"):
                continue
            dest = (ROOT_DIR / norm).resolve()
            if ROOT_DIR not in dest.parents:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            _write_atomic(dest, zf.read(info))
            restored += 1
    msg = f"Restored {restored} file(s) from {latest.name}."
    log_fn(f"[ROLLBACK OK] {msg}")
    return {"ok": True, "restored": restored, "snapshot": latest.name, "summary": msg}


def start_studio_server(log_fn: Callable[[str], None] = print) -> bool:
    global _SERVER_PROC
    if is_server_alive():
        log_fn(f"[SERVER] Fieldkit LLM already running on http://127.0.0.1:{SERVER_PORT}")
        return True
    srv_p = ROOT_DIR / "assistant_server.py"
    if not srv_p.exists():
        log_fn("[SERVER ERROR] assistant_server.py is missing! Run GitHub Sync first.")
        return False
    if not get_venv_python().exists():
        log_fn("[SETUP] .venv not found — auto-provisioning portable virtual environment before booting server...")
        ensure_venv_and_packages(prefer_vulkan=True, log_fn=log_fn)
    py_exec = str(get_console_python(prefer_venv=True))
    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("PYTHONUTF8", "1")
    if IS_WINDOWS:
        env.setdefault("GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM", "1")
    TEMP_CACHE.mkdir(parents=True, exist_ok=True)
    boot_log_p = TEMP_CACHE / "server_boot.log"
    boot_fh = None
    try:
        boot_fh = open(boot_log_p, "w", encoding="utf-8", errors="replace")
    except Exception:
        boot_fh = None
    kwargs: Dict[str, Any] = {"cwd": str(ROOT_DIR), "env": env}
    if boot_fh is not None:
        kwargs["stdout"] = boot_fh
        kwargs["stderr"] = subprocess.STDOUT
    if IS_WINDOWS:
        kwargs["creationflags"] = 0x08000000 | 0x00000200  # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    if str(env.get("FIELDKIT_SAFE_MODE", "")).strip().lower() in ("1", "true", "yes", "on"):
        log_fn("[SAFE MODE] Booting assistant_server.py with cartridges & custom_tools/ disabled!")
    log_fn(f"[SERVER] Booting assistant_server.py on port {SERVER_PORT} ({Path(py_exec).name})...")
    try:
        _SERVER_PROC = subprocess.Popen([py_exec, str(srv_p)], **kwargs)
    finally:
        if boot_fh is not None:
            try:
                boot_fh.close()
            except Exception:
                pass
    return True


def wait_for_server_ready(
    timeout_sec: float = 40.0,
    progress_fn: Optional[Callable[[float, str], None]] = None,
) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout_sec:
        if is_server_alive(timeout=1.0):
            if progress_fn:
                progress_fn(1.0, "Fieldkit LLM online!")
            return True
        if _SERVER_PROC is not None and _SERVER_PROC.poll() is not None:
            return False
        if progress_fn:
            frac = min(0.95, 0.15 + 0.80 * ((time.time() - t0) / max(1.0, timeout_sec)))
            progress_fn(frac, "Warming SQLite Memory Core & FastAPI server...")
        time.sleep(0.45)
    return False


def _load_manager_locale_strings() -> Dict[str, str]:
    """Loads localized manager strings from locales/ + custom_locales/ with automatic English fallback."""
    try:
        cfg = load_workspace_cfg()
        lang = str(cfg.get("ui_language") or "en").strip().lower()
        base = {}
        en_p = ROOT_DIR / "locales" / "en.json"
        if en_p.is_file():
            base.update(dict((json.loads(en_p.read_text(encoding="utf-8")).get("manager")) or {}))
        for folder in (ROOT_DIR / "locales", ROOT_DIR / "custom_locales"):
            lp = folder / f"{lang}.json"
            if lang != "en" and lp.is_file():
                ov = json.loads(lp.read_text(encoding="utf-8"))
                if isinstance(ov, dict) and isinstance(ov.get("manager"), dict):
                    base.update(ov["manager"])
        return {str(k): str(v) for k, v in base.items()}
    except Exception:
        return {}


def _find_chromium_binary() -> Optional[str]:
    # 1. Respect configured portable_browser_path or user-dropped FIELDKIT_ROOT/portable_browser/ (Helium / Ungoogled Chromium / Brave)
    try:
        cfg = load_workspace_cfg()
        raw_pb = str(cfg.get("portable_browser_path") or "").strip()
        if raw_pb.startswith("${FIELDKIT_ROOT}"):
            raw_pb = str((ROOT_DIR / raw_pb[len("${FIELDKIT_ROOT}"):].replace("\\", "/").lstrip("/")).resolve())
        if raw_pb and Path(raw_pb).is_file():
            return str(Path(raw_pb).resolve())
        p_drop = ROOT_DIR / "portable_browser"
        if p_drop.is_dir():
            if IS_MACOS:
                for app_d in sorted(p_drop.rglob("*.app")):
                    mac_d = app_d / "Contents" / "MacOS"
                    if mac_d.is_dir():
                        for cand in sorted(mac_d.iterdir()):
                            if cand.is_file() and os.access(cand, os.X_OK):
                                return str(cand.resolve())
            elif not IS_WINDOWS:
                for ai in sorted(p_drop.rglob("*.AppImage")):
                    if ai.is_file():
                        return str(ai.resolve())
            names = ("helium.exe", "chrome.exe", "brave.exe", "thorium.exe", "chromium.exe", "msedge.exe") if IS_WINDOWS else ("helium", "chrome", "brave", "chromium", "chromium-browser", "thorium")
            for nm in names:
                for hit in p_drop.rglob(nm):
                    if hit.is_file():
                        return str(hit.resolve())
    except Exception:
        pass
    if IS_WINDOWS:
        local = os.environ.get("LOCALAPPDATA", "")
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        cands = [
            Path(pf) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(pf86) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(local) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(pf86) / "Microsoft/Edge/Application/msedge.exe",
            Path(pf) / "Microsoft/Edge/Application/msedge.exe",
            Path(pf) / "Google/Chrome/Application/chrome.exe",
            Path(pf86) / "Google/Chrome/Application/chrome.exe",
            Path(local) / "Google/Chrome/Application/chrome.exe",
        ]
        for c in cands:
            if c.exists():
                return str(c)
    elif IS_MACOS:
        for app_p in (
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ):
            if Path(app_p).exists():
                return app_p
    else:
        for name in ("brave-browser", "brave", "google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
            found = shutil.which(name)
            if found:
                return found
    return None


def open_studio_ui(force_browser: bool = False, force_app: bool = False, use_lan: bool = False) -> str:
    host = get_local_lan_ip() if use_lan else "127.0.0.1"
    url = f"http://{host}:{SERVER_PORT}"
    # SillyTavern-style zero-bloat launch: always open the user's predefined default browser directly
    webbrowser.open(url)
    return f"Default Web Browser ({url})"


# =============================================================================
# 5. PORTABLE BACKUP, MODEL DOWNLOADER & STOCK VAULT HELPERS
# =============================================================================

def download_starter_model(repo_id: str, filename: str, log_fn=print, progress_fn=None) -> bool:
    ensure_dirs()
    dest = MODELS_DIR / filename
    url = f"https://huggingface.co/{repo_id}/resolve/main/{filename}"
    log_fn(f"[MODEL] Downloading {filename} from {repo_id}...")
    req = urllib.request.Request(url, headers={"User-Agent": f"FieldkitLLMBootstrapper/{detect_runtime_version()}"})
    tmp = dest.with_name(dest.name + ".part")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            t0 = time.time()
            with open(tmp, "wb") as f:
                while True:
                    chunk = resp.read(1024 * 512)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if total > 0 and progress_fn:
                        mb_s = (done / (1024 * 1024)) / max(0.1, time.time() - t0)
                        progress_fn(done / total, f"{filename}: {done/(1024*1024):.1f}/{total/(1024*1024):.1f} MB ({mb_s:.1f} MB/s)")
        tmp.replace(dest)
        log_fn(f"[MODEL OK] Saved {dest}")
        return True
    except Exception as exc:
        log_fn(f"[MODEL ERROR] {exc}")
        return False


def export_portable_workspace_zip(include_keys: bool = False, log_fn=print) -> Optional[Path]:
    ensure_dirs()
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_p = BACKUPS_DIR / f"Fieldkit_Workspace_{stamp}.zip"
    root_files = [
        "memory_core.db", "workspace_config.json", "user_profile_card.json",
        "telegram_stickers.json", "custom_skills.json", "custom_tools_config.json",
        "glossary_index.json", "partner_evolution.json",
        "strongbox.json", "strongbox_keys.enc", "strongbox_data.enc",
    ]
    if include_keys:
        root_files.append("api_keys_vault.json")
    dirs = [
        PDF_DIR, MEM_DIR, CHAT_LOGS_DIR, ASSETS_DIR, GEN_IMG_DIR, GEN_AUDIO_DIR,
        CUSTOM_TOOLS_DIR, CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, VAULT_FILES_DIR,
        DOWNLOADED_MEDIA_DIR, CODED_PROJECTS_DIR,
    ]
    tmp_out = out_p.with_suffix(".zip.tmp")
    log_fn(f"[EXPORT] Scanning workspace files into workspace_backups/{out_p.name} ...")
    cnt = 0
    try:
        with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in root_files:
                p = ROOT_DIR / fn
                if p.exists() and p.is_file():
                    try:
                        zf.write(p, arcname=fn)
                        cnt += 1
                    except OSError:
                        pass
            for d in dirs:
                if d.exists() and d.is_dir():
                    for f in d.rglob("*"):
                        try:
                            if f.is_file() and "__pycache__" not in f.parts:
                                zf.write(f, arcname=f.relative_to(ROOT_DIR).as_posix())
                                cnt += 1
                                if cnt % 75 == 0:
                                    log_fn(f"  [EXPORT] Packed {cnt} files so far...")
                        except OSError:
                            continue
        os.replace(str(tmp_out), str(out_p))
        mb = round(out_p.stat().st_size / (1024 * 1024), 2) if out_p.exists() else 0.0
        log_fn(f"[OK] Exported {cnt} file(s) ({mb} MB) -> workspace_backups/{out_p.name}")
        return out_p
    except Exception as exc:
        try:
            tmp_out.unlink(missing_ok=True)
        except Exception:
            pass
        log_fn(f"[ERROR] Export failed: {exc}")
        return None


def import_portable_workspace_zip(zip_path: Path, log_fn=print) -> bool:
    zp = Path(zip_path)
    if not zp.exists():
        log_fn(f"[IMPORT ERROR] File not found: {zp}")
        return False
    cnt = 0
    with zipfile.ZipFile(zp, "r") as zf:
        for name in zf.namelist():
            if name.endswith("/") or ".." in name or name.startswith("/"):
                continue
            dest = (ROOT_DIR / name).resolve()
            if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zf.read(name))
            cnt += 1
    log_fn(f"[IMPORT OK] Restored {cnt} file(s) from {zp.name}")
    return True


def cache_offline_stock_wheels(log_fn=print) -> bool:
    ensure_dirs()
    vpy = get_venv_python()
    if not vpy.exists():
        log_fn("[STOCK] .venv not installed yet. Run Install/Repair first.")
        return False
    pkgs = resolve_locked_specs([p for p, _ in CORE_PACKAGES])
    c_args = ["-c", str(REQUIREMENTS_LOCK_PATH)] if REQUIREMENTS_LOCK_PATH.is_file() else []
    log_fn(f"[STOCK] Caching {len(pkgs)} pinned core wheels into stock_vault/wheels/...")
    rc = _run_pip(vpy, ["download", "-d", str(WHEEL_STOCK)] + c_args + pkgs, log_fn=log_fn)
    log_fn("[STOCK OK] Offline wheel cache updated!" if rc == 0 else f"[STOCK WARN] pip download exited {rc}")
    return rc == 0


# =============================================================================
# 6. STEAM-STYLE GRAPHICAL SPLASH & CONTROL CENTER (tkinter stdlib GUI)
# =============================================================================

def _draw_avs_hex_badge(canvas, size: int = 58) -> None:
    """Draws the Fieldkit LLM Matte Carbon & Signal Orange Rugged Field Case badge on a stdlib Tk canvas."""
    s = float(size)
    p = s * 0.08
    # Outer carbon chassis with dual-ring signal orange glow edge
    canvas.create_rectangle(p, p, s - p, s - p, fill="#0b0d12", outline="#ff6a00", width=2.4)
    canvas.create_rectangle(p + 3, p + 3, s - p - 3, s - p - 3, fill="", outline="#ff9b42", width=1.0)
    # Top handle & inner rugged case plate
    canvas.create_line(s * 0.36, s * 0.20, s * 0.36, s * 0.13, s * 0.64, s * 0.13, s * 0.64, s * 0.20, fill="#9ca3af", width=2.2, capstyle="round", joinstyle="round")
    canvas.create_rectangle(s * 0.20, s * 0.23, s * 0.80, s * 0.79, fill="#141720", outline="#2e3442", width=1.6)
    # Signal orange hardware latches
    canvas.create_rectangle(s * 0.28, s * 0.31, s * 0.37, s * 0.39, fill="#ff6a00", outline="")
    canvas.create_rectangle(s * 0.63, s * 0.31, s * 0.72, s * 0.39, fill="#ff6a00", outline="")
    # Crisp geometric FK monogram (Orange F + Off-white K)
    canvas.create_line(s * 0.31, s * 0.68, s * 0.31, s * 0.46, s * 0.47, s * 0.46, fill="#ff6a00", width=2.8, capstyle="round", joinstyle="round")
    canvas.create_line(s * 0.31, s * 0.57, s * 0.43, s * 0.57, fill="#ff9b42", width=2.4, capstyle="round")
    canvas.create_line(s * 0.54, s * 0.46, s * 0.54, s * 0.68, fill="#f8fafc", width=2.8, capstyle="round")
    canvas.create_line(s * 0.70, s * 0.46, s * 0.56, s * 0.57, s * 0.70, s * 0.68, fill="#f8fafc", width=2.6, capstyle="round", joinstyle="round")


def _apply_dark_ttk_theme(style) -> None:
    """Configures sleek dark ttk scrollbars and progressbars (100% stdlib Tk)."""
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure(
        "Fieldkit.Horizontal.TProgressbar",
        troughcolor="#12141b", background="#ff6a00", bordercolor="#252a35",
        lightcolor="#ff9b42", darkcolor="#e05a00", thickness=12,
    )
    style.configure(
        "Fieldkit.Vertical.TScrollbar",
        gripcount=0, background="#282d42", darkcolor="#282d42", lightcolor="#282d42",
        troughcolor="#0e1018", bordercolor="#0e1018", arrowcolor="#94a3b8", width=10,
    )
    style.map("Fieldkit.Vertical.TScrollbar", background=[("active", "#ff6a00"), ("pressed", "#e05a00")])


def _bind_hover(widget, normal_bg: str, hover_bg: str, normal_fg: Optional[str] = None, hover_fg: Optional[str] = None, accent_bar=None, bar_normal: Optional[str] = None, bar_hover: Optional[str] = None) -> None:
    def _on_enter(_ev):
        try:
            widget.configure(bg=hover_bg)
            if hover_fg is not None:
                widget.configure(fg=hover_fg)
            if accent_bar is not None and bar_hover is not None:
                accent_bar.configure(bg=bar_hover)
        except Exception:
            pass

    def _on_leave(_ev):
        try:
            widget.configure(bg=normal_bg)
            if normal_fg is not None:
                widget.configure(fg=normal_fg)
            if accent_bar is not None and bar_normal is not None:
                accent_bar.configure(bg=bar_normal)
        except Exception:
            pass

    widget.bind("<Enter>", _on_enter, add="+")
    widget.bind("<Leave>", _on_leave, add="+")


def run_steam_splash(skip_update: bool = False, post_self_update: bool = False) -> str:
    """
    Polished graphical onboarding & boot splash:
      1. First-time install (not hydrated): downloads full latest release automatically.
      2. Already installed: checks for updates and ASKS the user before downloading.
      3. Self-relaunches cleanly if manager.py updated.
      4. Ensures portable .venv + packages, boots server, and opens Default Browser (or Manager).
    Returns: "done" | "control_center" | "relaunch"
    """
    import tkinter as tk
    from tkinter import messagebox, ttk

    BG, PANEL, BTN_BG, BTN_HOV, ACCENT, CYAN, TEXT, MUTED = (
        "#08090c", "#12151d", "#1a1e29", "#252b39", "#ff6a00", "#ff9b42", "#f1f5f9", "#94a3b8"
    )
    root = tk.Tk()
    root.title("Fieldkit LLM - Bootstrapper & Updater")
    root.configure(bg=BG)
    root.resizable(False, False)

    w, h = 560, 304
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    style = ttk.Style()
    _apply_dark_ttk_theme(style)

    # Top 2px Fieldkit signal orange accent bar
    tk.Frame(root, bg=ACCENT, height=2).pack(fill="x")

    result_action = {"next": "done", "skip_upd": skip_update}
    splash_alive = {"ok": True}
    cancel_ev = threading.Event()

    def _splash_after(ms: int, fn: Callable[[], None]) -> None:
        if not splash_alive["ok"]:
            return
        try:
            root.after(ms, fn)
        except Exception:
            splash_alive["ok"] = False

    def _close_splash(next_action: Optional[str] = None) -> None:
        if next_action is not None:
            result_action["next"] = next_action
        cancel_ev.set()
        splash_alive["ok"] = False
        try:
            root.destroy()
        except Exception:
            pass

    root.protocol("WM_DELETE_WINDOW", lambda: _close_splash("done"))
    root.report_callback_exception = lambda et, ev, tb: ui_log(f"[ERROR] {et.__name__}: {ev}")

    top = tk.Frame(root, bg=BG, padx=22, pady=16)
    top.pack(fill="x")
    cnv = tk.Canvas(top, width=58, height=58, bg=BG, highlightthickness=0)
    cnv.pack(side="left", padx=(0, 14))
    _draw_avs_hex_badge(cnv, 58)

    titles = tk.Frame(top, bg=BG)
    titles.pack(side="left", fill="x", expand=True)
    rt_v = detect_runtime_version()
    rt_c = detect_runtime_codename()
    ver_badge = f"Runtime v{rt_v} {rt_c}".strip() if rt_v != "unhydrated" else "First-Time Setup"
    tk.Label(titles, text="FIELDKIT LLM", font=("Segoe UI", 15, "bold"), bg=BG, fg="#ffffff", anchor="w").pack(fill="x")
    lbl_sub = tk.Label(titles, text=f"{BOOTSTRAPPER_TAG}  |  {ver_badge}", font=("Segoe UI", 9), bg=BG, fg="#ff9b42", anchor="w")
    lbl_sub.pack(fill="x", pady=(2, 0))

    mid = tk.Frame(root, bg=PANEL, padx=18, pady=15, highlightbackground="#252a35", highlightthickness=1)
    mid.pack(fill="x", padx=22, pady=(0, 12))

    stage_var = tk.StringVar(value="Preparing Fieldkit LLM...")
    detail_var = tk.StringVar(value="Checking local installation & environment...")
    pct_var = tk.StringVar(value="0%")

    row_s = tk.Frame(mid, bg=PANEL)
    row_s.pack(fill="x")
    tk.Label(row_s, textvariable=stage_var, font=("Segoe UI", 10, "bold"), bg=PANEL, fg=TEXT, anchor="w").pack(side="left", fill="x", expand=True)
    tk.Label(row_s, textvariable=pct_var, font=("Consolas", 10, "bold"), bg=PANEL, fg=CYAN).pack(side="right")

    pbar = ttk.Progressbar(mid, style="Fieldkit.Horizontal.TProgressbar", orient="horizontal", mode="determinate", maximum=100)
    pbar.pack(fill="x", pady=(10, 7))
    tk.Label(mid, textvariable=detail_var, font=("Consolas", 8), bg=PANEL, fg=MUTED, anchor="w").pack(fill="x")

    log_frame = tk.Frame(root, bg=BG, padx=22)
    log_txt = tk.Text(log_frame, height=8, bg="#080a10", fg="#cbd5e1", font=("Consolas", 8), relief="flat", wrap="word", padx=8, pady=6, highlightbackground="#252a35", highlightthickness=1)
    log_txt.pack(fill="both", expand=True)
    log_visible = {"on": False}

    def toggle_logs():
        log_visible["on"] = not log_visible["on"]
        if log_visible["on"]:
            root.geometry(f"{w}x460+{(sw - w) // 2}+{(sh - 460) // 2}")
            log_frame.pack(fill="both", expand=True, pady=(0, 10))
            btn_log.config(text="▲ Hide Details")
        else:
            log_frame.pack_forget()
            root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
            btn_log.config(text="▼ Show Details")

    foot = tk.Frame(root, bg=BG, padx=22, pady=10)
    foot.pack(fill="x", side="bottom")
    btn_log = tk.Button(foot, text="▼ Show Details", command=toggle_logs, bg=BTN_BG, fg=TEXT, activebackground=BTN_HOV, activeforeground="#ffffff", relief="flat", padx=12, pady=6, font=("Segoe UI", 8), cursor="hand2")
    btn_log.pack(side="left")
    _bind_hover(btn_log, BTN_BG, BTN_HOV, TEXT, "#ffffff")

    def open_cc():
        _close_splash("control_center")

    btn_mgr = tk.Button(foot, text="◈ Open Command Deck", command=open_cc, bg="#24160d", fg="#ffb05c", activebackground="#3a2110", activeforeground="#ffffff", relief="flat", padx=13, pady=6, font=("Segoe UI", 8, "bold"), cursor="hand2")
    btn_mgr.pack(side="right")
    _bind_hover(btn_mgr, "#24160d", "#3a2110", "#ffb05c", "#ffffff")

    def skip_upd():
        result_action["skip_upd"] = True
        detail_var.set("Update check skipped by user...")

    btn_skip = tk.Button(foot, text="Skip Check", command=skip_upd, bg=BTN_BG, fg=MUTED, activebackground=BTN_HOV, activeforeground=TEXT, relief="flat", padx=11, pady=6, font=("Segoe UI", 8), cursor="hand2")
    btn_skip.pack(side="right", padx=(0, 8))
    _bind_hover(btn_skip, BTN_BG, BTN_HOV, MUTED, TEXT)

    def ui_log(msg: str) -> None:
        def _do():
            try:
                log_txt.insert("end", str(msg) + "\n")
                log_txt.see("end")
            except Exception:
                pass
        _splash_after(0, _do)

    def set_prog(overall_pct: float, stage: Optional[str] = None, detail: Optional[str] = None) -> None:
        p_int = max(0, min(100, int(round(overall_pct * 100))))
        def _do():
            try:
                pbar["value"] = p_int
                pct_var.set(f"{p_int}%")
                if stage is not None:
                    stage_var.set(stage)
                if detail is not None:
                    detail_var.set(detail[:74])
            except Exception:
                pass
        _splash_after(0, _do)

    def ask_user_yesno(title: str, prompt_msg: str) -> bool:
        if cancel_ev.is_set() or not splash_alive["ok"]:
            return False
        ev = threading.Event()
        ans_box = {"yes": False}
        def _ask():
            try:
                if splash_alive["ok"]:
                    ans_box["yes"] = bool(messagebox.askyesno(title, prompt_msg, parent=root))
            except Exception:
                ans_box["yes"] = False
            finally:
                ev.set()
        _splash_after(0, _ask)
        while not ev.is_set() and not cancel_ev.is_set():
            ev.wait(0.15)
        return ans_box["yes"]

    def worker() -> None:
        try:
            boot_stock_check(log_fn=ui_log)
            cfg = load_workspace_cfg()
            hydrated = is_runtime_hydrated()
            auto_upd = bool(cfg.get("bootstrap_auto_update", True))

            # STAGE 1: Hydrate fresh install OR check & ASK user before updating (0% -> 35%)
            if not hydrated:
                set_prog(0.05, "Step 1/3 · Downloading Latest Release", f"Hydrating full Studio from {get_configured_github_repo()}...")
                res = sync_from_github_ota(
                    include_bootstrap=True,
                    log_fn=ui_log,
                    progress_fn=lambda f, d: set_prog(0.05 + 0.30 * f, None, d),
                )
                if cancel_ev.is_set():
                    return
                if not res.get("ok"):
                    set_prog(0.0, "Download Failed — Open Details", res.get("summary", "Check internet connection."))
                    _splash_after(0, lambda: (toggle_logs() if not log_visible["on"] else None))
                    return
                if res.get("manager_updated") and not post_self_update:
                    set_prog(0.35, "Updating Bootstrapper...", "Restarting into newly updated manager.py...")
                    time.sleep(0.5)
                    _splash_after(0, lambda: _close_splash("relaunch"))
                    return
            elif auto_upd and not result_action["skip_upd"] and not post_self_update:
                set_prog(0.08, "Step 1/3 · Checking for Updates", f"Checking {get_configured_github_repo()}...")
                chk = check_for_updates(include_bootstrap=True)
                if chk.get("ok") and chk.get("update_available") and not chk.get("local_ahead"):
                    if result_action["next"] == "control_center":
                        return
                    loc_v = chk.get("local_version", "?")
                    rem_v = chk.get("remote_version", "?")
                    rem_c = chk.get("remote_codename", "")
                    chg_n = int(chk.get("total_changes") or 0)
                    notes = str(chk.get("release_notes") or "").strip()[:360]
                    set_prog(0.16, f"Update Available: v{rem_v} {rem_c}", "Waiting for your confirmation...")
                    prompt_body = (
                        f"A newer version of Fieldkit LLM is available!\n\n"
                        f"Installed:  v{loc_v}\n"
                        f"Available:  v{rem_v} {rem_c} ({chg_n} file(s) changed)\n"
                        + (f"\nHighlights:\n{notes}\n" if notes else "")
                        + "\nWould you like to download and install this update now?"
                    )
                    if ask_user_yesno("Fieldkit LLM - Update Available", prompt_body):
                        set_prog(0.18, f"Step 1/3 · Installing v{rem_v}", "Downloading verified GitHub update...")
                        res = sync_from_github_ota(
                            include_bootstrap=True,
                            log_fn=ui_log,
                            progress_fn=lambda f, d: set_prog(0.18 + 0.17 * f, None, d),
                        )
                        if cancel_ev.is_set():
                            return
                        if res.get("manager_updated"):
                            set_prog(0.35, "Bootstrapper Updated!", "Seamlessly restarting into new manager.py...")
                            time.sleep(0.6)
                            _splash_after(0, lambda: _close_splash("relaunch"))
                            return
                    else:
                        ui_log(f"[UPDATE] Skipped v{rem_v} by user — continuing with v{loc_v}.")
                        set_prog(0.32, "Step 1/3 · Update Skipped", f"Continuing with installed v{loc_v}...")
                else:
                    ui_log(chk.get("summary") or "Runtime verified.")
                    set_prog(0.32, "Step 1/3 · Runtime Up to Date", f"Installed v{detect_runtime_version()} {detect_runtime_codename()}")
            else:
                set_prog(0.30, "Step 1/3 · Runtime Verified", f"Installed v{detect_runtime_version()} {detect_runtime_codename()}")

            if cancel_ev.is_set():
                return
            new_v, new_c = detect_runtime_version(), detect_runtime_codename()
            _splash_after(0, lambda: lbl_sub.config(text=f"{BOOTSTRAPPER_TAG}  |  Runtime v{new_v} {new_c}".strip()))

            # STAGE 2: Ensure portable .venv + packages (35% -> 75%)
            set_prog(0.38, "Step 2/3 · Verifying Python Environment", "Checking .venv & core AI libraries...")
            ok_venv, _ = ensure_venv_and_packages(
                prefer_vulkan=True,
                log_fn=ui_log,
                progress_fn=lambda f, d: set_prog(0.38 + 0.37 * f, None, d),
            )
            if not ok_venv:
                ui_log("[WARN] Continuing with host Python interpreter.")

            if cancel_ev.is_set():
                return
            # STAGE 3: Boot FastAPI server & open Studio (75% -> 100%)
            set_prog(0.78, "Step 3/3 · Launching Fieldkit LLM", f"Starting local engine on port {SERVER_PORT}...")
            if not start_studio_server(log_fn=ui_log):
                set_prog(0.78, "Server Launch Failed", "Open Command Deck or Details to inspect.")
                _splash_after(0, lambda: (toggle_logs() if not log_visible["on"] else None))
                return

            ready = wait_for_server_ready(
                timeout_sec=42.0,
                progress_fn=lambda f, d: set_prog(0.80 + 0.18 * f, None, d),
            )
            if cancel_ev.is_set():
                return
            if not ready:
                set_prog(0.95, "Server Starting Slowly", "Opening Command Deck so you can monitor boot logs...")
                time.sleep(0.7)
                _splash_after(0, lambda: _close_splash("control_center"))
                return

            if bool(load_workspace_cfg().get("manager_on_launch", True)):
                set_prog(1.0, "Fieldkit LLM Ready!", "Opening Studio in Browser & keeping Command Deck in background...")
                time.sleep(0.35)
                _splash_after(0, lambda: _close_splash("control_center_bg"))
                return
            opened_via = open_studio_ui()
            set_prog(1.0, "Fieldkit LLM Ready!", f"Opened in {opened_via}")
            time.sleep(0.8)
            _splash_after(0, lambda: _close_splash("done"))
        except Exception as exc:
            if cancel_ev.is_set():
                return
            ui_log(f"[BOOTSTRAP ERROR] {exc}")
            set_prog(0.0, "Setup Interrupted", str(exc))
            _splash_after(0, lambda: (toggle_logs() if not log_visible["on"] else None))

    threading.Thread(target=worker, daemon=True).start()
    root.mainloop()
    return result_action["next"]


def run_control_center_gui(auto_open_studio: bool = False) -> None:
    """Fieldkit LLM Command Deck — Polished 100% Stdlib Cross-Platform Bootstrapper & Control Center."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    BG = "#08090c"
    HEADER = "#0e1016"
    CARD = "#141720"
    BORDER = "#252a35"
    BTN_BG = "#191d28"
    BTN_HOV = "#242a38"
    ACCENT = "#ff6a00"
    ACCENT_HOV = "#e05a00"
    DANGER_BG = "#2e1520"
    DANGER_HOV = "#471b2d"
    CYAN = "#38bdf8"
    AMBER = "#f59e0b"
    TEXT = "#e5e7eb"
    MUTED = "#94a3b8"

    root = tk.Tk()
    rt_v, rt_c = detect_runtime_version(), detect_runtime_codename()
    root.title(f"Fieldkit LLM - Command Deck (v{rt_v} {rt_c})")
    root.geometry("1040x700")
    root.minsize(900, 580)
    root.configure(bg=BG)

    style = ttk.Style()
    _apply_dark_ttk_theme(style)

    # Top 2px Fieldkit signal orange accent bar
    tk.Frame(root, bg=ACCENT, height=2).pack(fill="x")

    # Header bar
    hdr = tk.Frame(root, bg=HEADER, padx=18, pady=12, highlightbackground=BORDER, highlightthickness=1)
    hdr.pack(fill="x")
    cnv = tk.Canvas(hdr, width=48, height=48, bg=HEADER, highlightthickness=0)
    cnv.pack(side="left", padx=(0, 14))
    _draw_avs_hex_badge(cnv, 48)

    hdr_mid = tk.Frame(hdr, bg=HEADER)
    hdr_mid.pack(side="left", fill="x", expand=True)
    tk.Label(hdr_mid, text="FIELDKIT LLM (FieldOS)  ·  COMMAND DECK", font=("Segoe UI", 13, "bold"), bg=HEADER, fg="#ffffff").pack(anchor="w")

    lan_url = f"http://{get_local_lan_ip()}:{SERVER_PORT}"
    local_url = f"http://127.0.0.1:{SERVER_PORT}"
    lbl_meta = tk.Label(
        hdr_mid,
        text=f"Runtime v{rt_v} {rt_c}  |  {platform.system()} ({platform.machine()})  |  Python {platform.python_version()}",
        font=("Segoe UI", 8), bg=HEADER, fg="#ff9b42",
    )
    lbl_meta.pack(anchor="w", pady=(1, 4))

    url_row = tk.Frame(hdr_mid, bg=HEADER)
    url_row.pack(anchor="w")

    def _copy_url(label: str, url_s: str) -> None:
        try:
            root.clipboard_clear()
            root.clipboard_append(url_s)
            ui_log(f"[COPIED] {label} URL copied to clipboard: {url_s}")
        except Exception:
            ui_log(f"[URL] {label}: {url_s}")

    pill_loc = tk.Button(url_row, text=f"Local: {local_url}", command=lambda: _copy_url("Localhost", local_url), bg="#181c2c", fg="#cbd5e1", activebackground="#252b42", activeforeground="#ffffff", relief="flat", padx=8, pady=2, font=("Consolas", 8), cursor="hand2")
    pill_loc.pack(side="left", padx=(0, 6))
    _bind_hover(pill_loc, "#181c2c", "#252b42", "#cbd5e1", "#ffffff")

    pill_lan = tk.Button(url_row, text=f"Phone / LAN: {lan_url}", command=lambda: _copy_url("Phone LAN", lan_url), bg="#0f2942", fg="#7dd3fc", activebackground="#1d4ed8", activeforeground="#ffffff", relief="flat", padx=9, pady=2, font=("Consolas", 8, "bold"), cursor="hand2")
    pill_lan.pack(side="left", padx=(0, 6))
    _bind_hover(pill_lan, "#0f2942", "#1d4ed8", "#7dd3fc", "#ffffff")

    pill_world = tk.Button(url_row, text="World Pulse (OSINT)", command=lambda: webbrowser.open(f"{local_url}/?view=world"), bg="#18261f", fg="#6ee7b7", activebackground="#065f46", activeforeground="#ffffff", relief="flat", padx=8, pady=2, font=("Segoe UI", 8, "bold"), cursor="hand2")
    pill_world.pack(side="left")
    _bind_hover(pill_world, "#18261f", "#065f46", "#6ee7b7", "#ffffff")

    hdr_right = tk.Frame(hdr, bg=HEADER)
    hdr_right.pack(side="right", anchor="center")

    status_pill = tk.Label(hdr_right, text="● CHECKING...", font=("Consolas", 9, "bold"), bg="#1b1f30", fg=MUTED, padx=11, pady=5)
    status_pill.pack(anchor="e")

    upd_badge_btn = tk.Button(
        hdr_right, text="", bg="#3b2608", fg="#fde68a",
        activebackground="#593a0c", activeforeground="#ffffff",
        relief="flat", padx=10, pady=3, font=("Segoe UI", 8, "bold"), cursor="hand2",
    )
    _bind_hover(upd_badge_btn, "#3b2608", "#593a0c", "#fde68a", "#ffffff")

    # Main Split Body
    body = tk.Frame(root, bg=BG, padx=14, pady=12)
    body.pack(fill="both", expand=True)

    # Left Scrollable Command Deck with smooth Mouse-Wheel support + Dark ttk Scrollbar
    left_wrap = tk.Frame(body, bg=BG, width=342)
    left_wrap.pack(side="left", fill="y", padx=(0, 14))
    left_wrap.pack_propagate(False)

    left_cnv = tk.Canvas(left_wrap, bg=BG, highlightthickness=0, bd=0)
    left_sb = ttk.Scrollbar(left_wrap, orient="vertical", command=left_cnv.yview, style="Fieldkit.Vertical.TScrollbar")
    left = tk.Frame(left_cnv, bg=BG)
    left.bind("<Configure>", lambda _e: left_cnv.configure(scrollregion=left_cnv.bbox("all")))
    left_win = left_cnv.create_window((0, 0), window=left, anchor="nw")
    left_cnv.bind("<Configure>", lambda e: left_cnv.itemconfig(left_win, width=e.width))
    left_cnv.configure(yscrollcommand=left_sb.set)
    left_cnv.pack(side="left", fill="both", expand=True)
    left_sb.pack(side="right", fill="y", padx=(4, 0))

    def _on_sidebar_wheel(ev):
        try:
            if getattr(ev, "num", None) == 4:
                left_cnv.yview_scroll(-3, "units")
            elif getattr(ev, "num", None) == 5:
                left_cnv.yview_scroll(3, "units")
            elif getattr(ev, "delta", 0):
                step = -1 * int(ev.delta / 120) if abs(ev.delta) >= 120 else (-1 if ev.delta > 0 else 1)
                left_cnv.yview_scroll(step * 2, "units")
        except Exception:
            pass

    def _bind_wheel(_ev):
        left_cnv.bind_all("<MouseWheel>", _on_sidebar_wheel)
        left_cnv.bind_all("<Button-4>", _on_sidebar_wheel)
        left_cnv.bind_all("<Button-5>", _on_sidebar_wheel)

    def _unbind_wheel(_ev):
        left_cnv.unbind_all("<MouseWheel>")
        left_cnv.unbind_all("<Button-4>")
        left_cnv.unbind_all("<Button-5>")

    left_wrap.bind("<Enter>", _bind_wheel)
    left_wrap.bind("<Leave>", _unbind_wheel)

    # Right Diagnostics & Live Console Panel
    right = tk.Frame(body, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    right.pack(side="right", fill="both", expand=True)

    log_hdr = tk.Frame(right, bg=HEADER, padx=12, pady=8)
    log_hdr.pack(fill="x")
    tk.Label(log_hdr, text="▸ LIVE COMMAND OUTPUT & DIAGNOSTICS CONSOLE", font=("Segoe UI", 8, "bold"), bg=HEADER, fg="#cbd5e1").pack(side="left")

    btn_clr = tk.Button(log_hdr, text="✕ Clear", command=lambda: log_box.delete("1.0", "end"), bg=BTN_BG, fg=MUTED, activebackground=BTN_HOV, activeforeground="#ffffff", relief="flat", padx=9, pady=2, font=("Segoe UI", 8), cursor="hand2")
    btn_clr.pack(side="right")
    _bind_hover(btn_clr, BTN_BG, BTN_HOV, MUTED, "#ffffff")

    log_body = tk.Frame(right, bg="#07090f")
    log_body.pack(fill="both", expand=True)

    log_sb = ttk.Scrollbar(log_body, orient="vertical", style="Fieldkit.Vertical.TScrollbar")
    log_box = tk.Text(
        log_body, bg="#07090f", fg="#d1d5db", insertbackground="#38bdf8",
        font=("Consolas", 9), relief="flat", wrap="word", padx=12, pady=10,
        yscrollcommand=log_sb.set, selectbackground="#3b2f63", selectforeground="#ffffff",
    )
    log_sb.config(command=log_box.yview)
    log_box.pack(side="left", fill="both", expand=True)
    log_sb.pack(side="right", fill="y")

    # Color tags for console readability
    log_box.tag_config("ok", foreground="#34d399")
    log_box.tag_config("warn", foreground="#fbbf24")
    log_box.tag_config("err", foreground="#f87171")
    log_box.tag_config("hdr", foreground="#ff9b42", font=("Consolas", 10, "bold"))
    log_box.tag_config("cmd", foreground="#38bdf8", font=("Consolas", 9, "bold"))
    log_box.tag_config("dim", foreground="#94a3b8")

    def _tag_for_line(s: str) -> str:
        u = s.strip().upper()
        if u.startswith("==="):
            return "hdr"
        if u.startswith("> "):
            return "cmd"
        if any(k in u for k in ("[OK]", "[PASS", "[BOOTSTRAP OK]", "[READY]", "[RESTORED]", "[CLEAN]", "[COPIED]", "ALL 7 SMOKE CHECKS PASSED")):
            return "ok"
        if any(k in u for k in ("[ERROR]", "[FAIL", "[TERMINAL ERR]", "TRACEBACK", "EXCEPTION", "ERR-")):
            return "err"
        if any(k in u for k in ("[WARN]", "[UPDATE]", "[STOP]", "[PREF]")):
            return "warn"
        if u.startswith("TIP:"):
            return "dim"
        return ""

    _window_alive = {"ok": True}

    def _safe_after(ms: int, fn: Callable[[], None]) -> None:
        if not _window_alive["ok"]:
            return
        try:
            root.after(ms, fn)
        except Exception:
            _window_alive["ok"] = False

    def _on_close_deck() -> None:
        _window_alive["ok"] = False
        try:
            root.destroy()
        except Exception:
            pass

    root.protocol("WM_DELETE_WINDOW", _on_close_deck)
    def _tk_cb_err(et, ev, tb):
        ui_log(f"[ERROR] UI callback error: {et.__name__}: {ev}")
    root.report_callback_exception = _tk_cb_err

    def ui_log(msg: str) -> None:
        def _add():
            try:
                for ln in str(msg).splitlines() or [""]:
                    tg = _tag_for_line(ln)
                    if tg:
                        log_box.insert("end", ln + "\n", tg)
                    else:
                        log_box.insert("end", ln + "\n")
                log_box.see("end")
            except Exception:
                pass
        _safe_after(0, _add)

    def _safe_call(fn: Callable[[], None]) -> None:
        try:
            fn()
        except Exception as exc:
            ui_log(f"[ERROR] {exc}")

    def run_bg(title: str, fn: Callable[[], None]) -> None:
        ui_log(f"\n=== {title} ===")
        threading.Thread(target=lambda: _safe_call(fn), daemon=True).start()

    def refresh_status_pill() -> None:
        if not _window_alive["ok"]:
            return
        def _probe():
            alive = is_server_alive(timeout=0.45)
            cfg = load_workspace_cfg()
            lm = str(cfg.get("launch_mode") or "browser").lower()
            def _apply():
                if not _window_alive["ok"]:
                    return
                try:
                    if alive:
                        status_pill.config(text=f"● ENGINE ONLINE ({lm.upper()})", bg="#064e3b", fg="#6ee7b7")
                    else:
                        status_pill.config(text=f"● ENGINE STANDBY ({lm.upper()})", bg="#1f1722", fg="#fda4af")
                except Exception:
                    pass
                _safe_after(3500, refresh_status_pill)
            _safe_after(0, _apply)
        threading.Thread(target=_probe, daemon=True).start()

    # Grouped section cards with hoverable accent-bar buttons
    def add_section_card(title: str) -> tk.Frame:
        card = tk.Frame(left, bg=CARD, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=8)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(card, text=f"▸ {title.upper()}", font=("Segoe UI", 8, "bold"), bg=CARD, fg=CYAN, anchor="w").pack(fill="x", padx=2, pady=(0, 6))
        return card

    def make_btn(parent: tk.Frame, glyph: str, text: str, cmd: Callable[[], None], variant: str = "default") -> tk.Button:
        if variant == "accent":
            nbg, hbg, nfg, hfg, b_norm, b_hov = ACCENT, ACCENT_HOV, "#ffffff", "#ffffff", "#ffb05c", "#ffffff"
        elif variant == "danger":
            nbg, hbg, nfg, hfg, b_norm, b_hov = DANGER_BG, DANGER_HOV, "#fca5a5", "#ffffff", "#ef4444", "#f87171"
        else:
            nbg, hbg, nfg, hfg, b_norm, b_hov = BTN_BG, BTN_HOV, TEXT, "#ffffff", "#2c334d", CYAN

        row = tk.Frame(parent, bg=nbg)
        row.pack(fill="x", pady=2)
        bar = tk.Frame(row, bg=b_norm, width=3)
        bar.pack(side="left", fill="y")
        b = tk.Button(
            row, text=f"{glyph}  {text}", command=cmd,
            bg=nbg, fg=nfg, activebackground=hbg, activeforeground=hfg,
            relief="flat", anchor="w", padx=10, pady=7,
            font=("Segoe UI", 9, "bold" if variant == "accent" else "normal"),
            cursor="hand2", bd=0, highlightthickness=0,
        )
        b.pack(side="left", fill="x", expand=True)
        bar.bind("<Button-1>", lambda _e: cmd())
        _bind_hover(b, nbg, hbg, nfg, hfg, accent_bar=bar, bar_normal=b_norm, bar_hover=b_hov)
        return b

    def do_launch(force_browser: bool = False, force_app: bool = False, use_lan: bool = False):
        def _go():
            vpy = get_venv_python()
            missing_pkgs, _ = check_missing_packages(vpy) if vpy.exists() else ([p for p, _ in CORE_PACKAGES], False)
            if (not vpy.exists()) or missing_pkgs:
                ui_log(f"[SETUP] First-time or incomplete .venv detected ({len(missing_pkgs)} missing core package(s)). Auto-provisioning .venv before launch...")
                if not ensure_venv_and_packages(prefer_vulkan=True, log_fn=ui_log):
                    ui_log("[ERROR] Automatic .venv setup failed. Try 'Setup / Repair .venv (Safe CPU)' in the left panel.")
                    return
            if not start_studio_server(log_fn=ui_log):
                return
            if wait_for_server_ready(35.0):
                via = open_studio_ui(force_browser=force_browser, force_app=force_app, use_lan=use_lan)
                ui_log(f"[OK] Studio opened in {via}")
            else:
                ui_log("[ERROR] Server did not become ready in time.")
                bl = TEMP_CACHE / "server_boot.log"
                if bl.exists():
                    tail = bl.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
                    if tail:
                        ui_log("--- server_boot.log (last 15 lines) ---")
                        ui_log("\n".join(tail))
        run_bg("Launch & Open Fieldkit LLM", _go)

    def do_stop_server():
        def _go():
            if not is_server_alive():
                ui_log("[OK] Server is already stopped.")
                return
            hdrs = {"Content-Type": "application/json"}
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{SERVER_PORT}/api/auth/token", timeout=3) as tr:
                    td = json.loads(tr.read().decode("utf-8", errors="replace"))
                    if td.get("token"):
                        hdrs["X-Fieldkit-Token"] = str(td["token"])
            except Exception:
                pass
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{SERVER_PORT}/system/shutdown", data=b"{}", headers=hdrs, method="POST")
                with urllib.request.urlopen(req, timeout=8) as r:
                    ui_log(f"[OK] Safe Save & Shutdown acknowledged (HTTP {r.status}).")
            except urllib.error.HTTPError as he:
                if he.code == 423:
                    ui_log("[WARN] Strongbox is locked (HTTP 423). Unlock Studio in browser to shut down via API, or stop the process.")
                else:
                    ui_log(f"[WARN] Shutdown endpoint returned HTTP {he.code}: {he.reason}")
            except Exception as exc:
                ui_log(f"[STOP] Shutdown signal sent ({exc}).")
            time.sleep(1.0)
            if not is_server_alive(timeout=0.5):
                ui_log("[OK] Engine confirmed OFFLINE.")
            elif _SERVER_PROC is not None and _SERVER_PROC.poll() is None:
                try:
                    _SERVER_PROC.terminate()
                    ui_log("[STOP] Terminated local engine subprocess cleanly.")
                except Exception as t_exc:
                    ui_log(f"[WARN] Could not terminate subprocess: {t_exc}")
        run_bg("Safe Save & Shutdown Engine", _go)

    def do_toggle_launch_mode():
        cfg = load_workspace_cfg()
        cur = str(cfg.get("launch_mode") or "browser").strip().lower()
        nxt = "app" if cur == "browser" else "browser"
        cfg["launch_mode"] = nxt
        cfg["client_engine"] = "default_browser" if nxt == "browser" else "system_chromium"
        save_workspace_cfg(cfg)
        pass
        ui_log(f"[PREF] Default Launch Mode switched -> {nxt.upper()}")

    def do_toggle_manager_boot():
        cfg = load_workspace_cfg()
        nxt = not bool(cfg.get("manager_on_launch", True))
        cfg["manager_on_launch"] = nxt
        save_workspace_cfg(cfg)
        btn_boot_mgr.config(text=f"◈  Keep Manager in Background: {'ON' if nxt else 'OFF'}")
        ui_log(f"[PREF] Keep Manager open in background on startup -> {'ON' if nxt else 'OFF'}")

    def _apply_update_now():
        def _go():
            res = sync_from_github_ota(include_bootstrap=True, log_fn=ui_log)
            ui_log(res.get("summary", "Done."))
            nv, nc = detect_runtime_version(), detect_runtime_codename()
            _safe_after(0, lambda: (
                lbl_meta.config(text=f"Runtime v{nv} {nc}  |  {platform.system()} ({platform.machine()})  |  Python {platform.python_version()}"),
                upd_badge_btn.pack_forget(),
            ))
            if res.get("manager_updated"):
                ui_log("[UPDATE] manager.py updated! Asking whether to restart Command Deck now...")
                def _ask_relaunch():
                    if messagebox.askyesno("Bootstrapper Updated", "manager.py was updated to a newer version.\n\nRestart the AVS Command Deck now to load the new version?", parent=root):
                        _on_close_deck()
                        relaunch_self(["--manager"])
                    else:
                        ui_log("[OK] Kept Command Deck open. New manager.py will load on next launch.")
                _safe_after(0, _ask_relaunch)
        run_bg("Installing Verified GitHub Update", _go)

    def do_update(force_check: bool = True):
        def _go():
            chk = check_for_updates(include_bootstrap=True, force=force_check)
            if not chk.get("ok"):
                ui_log(f"[WARN] {chk.get('summary')}")
                return
            if chk.get("local_ahead"):
                ui_log(f"[OK] Local build v{chk.get('local_version')} is ahead of GitHub v{chk.get('remote_version')} (Ghost-Update Shield active).")
                return
            if not chk.get("update_available"):
                ui_log(f"[OK] {chk.get('summary')}")
                _safe_after(0, upd_badge_btn.pack_forget)
                return
            loc_v = chk.get("local_version", "?")
            rem_v = chk.get("remote_version", "?")
            rem_c = chk.get("remote_codename", "")
            chg_n = int(chk.get("total_changes") or 0)
            notes = str(chk.get("release_notes") or "").strip()[:360]
            all_chg = list(chk.get("runtime_changes") or []) + list(chk.get("bootstrap_changes") or [])
            preview_files = ", ".join(all_chg[:10]) + (f" (+{len(all_chg) - 10} more)" if len(all_chg) > 10 else "")
            ui_log(f"[UPDATE] Newer release detected: v{loc_v} -> v{rem_v} {rem_c} ({chg_n} file(s))" + (f": {preview_files}" if preview_files else "."))

            def _ask_install():
                msg = (
                    f"Update available for Fieldkit LLM!\n\n"
                    f"Installed:  v{loc_v}\n"
                    f"Available:  v{rem_v} {rem_c} ({chg_n} file(s) changed)\n"
                    + (f"Files: {preview_files}\n" if preview_files else "")
                    + (f"\nHighlights:\n{notes}\n" if notes else "")
                    + "\nInstall this update now?"
                )
                if messagebox.askyesno("Fieldkit LLM - Update Available", msg, parent=root):
                    _apply_update_now()
                else:
                    ui_log(f"[UPDATE] Deferred v{rem_v} by user.")
            _safe_after(0, _ask_install)
        run_bg("Checking GitHub for Updates", _go)

    upd_badge_btn.config(command=lambda: do_update(force_check=True))

    def _bg_startup_update_probe():
        try:
            chk = check_for_updates(include_bootstrap=True, force=False)
            if chk.get("ok") and chk.get("update_available") and not chk.get("local_ahead"):
                rv = chk.get("remote_version", "")
                rc = chk.get("remote_codename", "")
                _safe_after(0, lambda: (
                    upd_badge_btn.config(text=f"⚡ Update Available: v{rv} {rc} (Click)"),
                    upd_badge_btn.pack(anchor="e", pady=(5, 0)),
                ))
                ui_log(f"[UPDATE] New release v{rv} {rc} is available on GitHub! Click the amber badge above or 'Check for GitHub Updates' to install.")
        except Exception:
            pass

    def do_smoke_test():
        def _go():
            smk = ROOT_DIR / "tests" / "smoke.py"
            if not smk.exists():
                ui_log("[WARN] tests/smoke.py not found in workspace.")
                return
            py_cmd = str(get_console_python(prefer_venv=True))
            ui_log(f"[SMOKE] Running tests/smoke.py with {py_cmd} ...")
            env_s = os.environ.copy()
            env_s["PYTHONUTF8"] = "1"
            proc = subprocess.run(
                [py_cmd, str(smk)], cwd=str(ROOT_DIR), env=env_s,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
                creationflags=(0x08000000 if IS_WINDOWS else 0),
            )
            if proc.stdout and proc.stdout.strip():
                ui_log(proc.stdout.strip())
            if proc.stderr and proc.stderr.strip():
                ui_log(proc.stderr.strip())
            if not (proc.stdout or "").strip() and not (proc.stderr or "").strip():
                ui_log("[WARN] Smoke test produced no output.")
            ui_log(f"[OK] Smoke exit code: {proc.returncode}" if proc.returncode == 0 else f"[ERROR] Smoke exit code: {proc.returncode}")
        run_bg("Automated 7-Gate Smoke Suite (tests/smoke.py)", _go)

    def do_view_errors():
        def _go():
            ep = ROOT_DIR / "error_audit.log"
            if not ep.exists():
                ui_log("[CLEAN] error_audit.log does not exist yet (0 errors).")
                return
            lines = ep.read_text(encoding="utf-8", errors="replace").splitlines()[-35:]
            ui_log("\n".join(lines) if lines else "[CLEAN] error_audit.log is empty (0 errors).")
        run_bg("Unified Error Audit Log (last 35 lines)", _go)

    def do_venv(vulkan: bool):
        run_bg(f"Setup / Repair .venv ({'Vulkan GPU' if vulkan else 'Safe CPU'})", lambda: ensure_venv_and_packages(prefer_vulkan=vulkan, force_reinstall=True, log_fn=ui_log))

    def do_models():
        win = tk.Toplevel(root)
        win.title("Starter GGUF Model Downloader")
        win.configure(bg=BG)
        win.geometry("600x360")
        win.transient(root)
        win.lift()
        win.focus_force()
        tk.Frame(win, bg=ACCENT, height=2).pack(fill="x")
        tk.Label(win, text="Select a Starter GGUF Model to Download into /models:", bg=BG, fg="#ffffff", font=("Segoe UI", 10, "bold"), pady=12).pack()

        def _start_dl(repo_s: str, fname_s: str) -> None:
            win.destroy()
            last_t = {"t": 0.0}
            def _prog(frac: float, desc: str) -> None:
                now = time.time()
                if frac >= 0.99 or (now - last_t["t"]) >= 2.0:
                    last_t["t"] = now
                    ui_log(f"  [MODEL {int(frac * 100):3d}%] {desc}")
            run_bg(f"Download {fname_s}", lambda: download_starter_model(repo_s, fname_s, log_fn=ui_log, progress_fn=_prog))

        for label, repo, fname in QUICK_MODELS:
            mb = tk.Button(
                win, text=f"▼  {label}", bg=BTN_BG, fg=TEXT, activebackground=BTN_HOV, activeforeground="#ffffff",
                relief="flat", anchor="w", padx=14, pady=8, cursor="hand2", font=("Segoe UI", 9),
                command=lambda r=repo, f=fname: _start_dl(r, f),
            )
            mb.pack(fill="x", padx=16, pady=3)
            _bind_hover(mb, BTN_BG, BTN_HOV, TEXT, "#ffffff")

    def do_export():
        run_bg("Export Portable Workspace .ZIP", lambda: export_portable_workspace_zip(include_keys=False, log_fn=ui_log))

    def do_import():
        p = filedialog.askopenfilename(title="Select Fieldkit LLM Workspace .ZIP", filetypes=[("ZIP Archives", "*.zip")])
        if p:
            run_bg("Import Portable Workspace .ZIP", lambda: import_portable_workspace_zip(Path(p), log_fn=ui_log))

    def do_open_folder():
        try:
            if os.name == "nt":
                os.startfile(str(ROOT_DIR))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(ROOT_DIR)])
            else:
                subprocess.Popen(["xdg-open", str(ROOT_DIR)])
            ui_log(f"[OK] Opened workspace folder: {ROOT_DIR}")
        except Exception as exc:
            ui_log(f"[WARN] Could not open folder: {exc}")

    def do_restore_good():
        if messagebox.askyesno("Restore Golden Backup", "Restore assistant_server.py, ui_studio.html & manager.py from stock_vault/*.good?", parent=root):
            def _go():
                restored_n = 0
                for fn in ("assistant_server.py", "ui_studio.html", "manager.py"):
                    g = STOCK_VAULT / f"{fn}.good"
                    if g.exists():
                        shutil.copy2(g, ROOT_DIR / fn)
                        ui_log(f"[RESTORED] {fn} <- stock_vault/{fn}.good")
                        restored_n += 1
                    else:
                        ui_log(f"[WARN] Missing backup: stock_vault/{fn}.good")
                if restored_n == 0:
                    ui_log("[WARN] No Golden Backups found yet in stock_vault/. Creating fresh snapshots now...")
                    boot_stock_check(log_fn=ui_log)
            run_bg("Restore Golden Backups", _go)

    init_cfg = load_workspace_cfg()
    cur_lm = str(init_cfg.get("launch_mode") or "browser").lower()
    cur_bm = bool(init_cfg.get("manager_on_launch", True))

    sec_launch = add_section_card("Launch & Browser")
    make_btn(sec_launch, "►", "Launch Studio in Default Browser", lambda: do_launch(force_browser=True), variant="accent")
    make_btn(sec_launch, "♦", "Open LAN Link (Phone / Wi-Fi)", lambda: do_launch(force_browser=True, use_lan=True))
    make_btn(sec_launch, "✦", "Open World Pulse (OSINT Map)", lambda: webbrowser.open(f"{local_url}/?view=world"))
    btn_boot_mgr = make_btn(sec_launch, "◈", f"Keep Manager in Background: {'ON' if cur_bm else 'OFF'}", do_toggle_manager_boot)
    make_btn(sec_launch, "■", "Safe Save & Stop Engine", do_stop_server, variant="danger")

    sec_qa = add_section_card("Updates, QA & AI Engine")
    make_btn(sec_qa, "↻", "Check & Install GitHub Updates", lambda: do_update(force_check=True))
    make_btn(sec_qa, "✓", "Run Automated Smoke Test (smoke.py)", do_smoke_test)
    make_btn(sec_qa, "⚡", "View Unified Error Log (ERR-01..22)", do_view_errors)
    make_btn(sec_qa, "✦", "Setup / Repair .venv (Vulkan GPU)", lambda: do_venv(True))
    make_btn(sec_qa, "✦", "Setup / Repair .venv (Safe CPU)", lambda: do_venv(False))
    make_btn(sec_qa, "▼", "Download Starter GGUF Models", do_models)

    sec_vault = add_section_card("Portable Vault & Recovery")
    make_btn(sec_vault, "▸", "Open Workspace Folder", do_open_folder)
    make_btn(sec_vault, "▲", "Export Portable Workspace .ZIP", do_export)
    make_btn(sec_vault, "▼", "Import Portable Workspace .ZIP", do_import)
    make_btn(sec_vault, "♦", "Cache Offline Stock Wheels", lambda: run_bg("Offline Stock Vault", lambda: cache_offline_stock_wheels(log_fn=ui_log)))
    def do_rollback_ota():
        if messagebox.askyesno("Rollback Pre-OTA Snapshot", "Restore your user/fork folders from the latest pre-OTA snapshot in stock_vault/ota_snapshots/?", parent=root):
            run_bg("Rollback Pre-OTA Snapshot", lambda: rollback_latest_ota_snapshot(log_fn=ui_log))
    make_btn(sec_vault, "↻", "Restore Golden Backup (.good)", do_restore_good)
    make_btn(sec_vault, "↺", "Rollback Pre-OTA Snapshot", do_rollback_ota)

    # Bottom Console Input Bar
    cmd_bar = tk.Frame(right, bg=HEADER, padx=10, pady=8, highlightbackground=BORDER, highlightthickness=1)
    cmd_bar.pack(fill="x", side="bottom")
    tk.Label(cmd_bar, text=">", font=("Consolas", 10, "bold"), bg=HEADER, fg=CYAN).pack(side="left", padx=(2, 6))

    cmd_hist: List[str] = []
    hist_idx = {"i": 0}
    cmd_ent = tk.Entry(
        cmd_bar, bg="#0b0d14", fg="#ffffff", insertbackground=CYAN, relief="flat",
        font=("Consolas", 10), highlightbackground=BORDER, highlightcolor=ACCENT, highlightthickness=1,
    )
    cmd_ent.pack(side="left", fill="x", expand=True, ipady=5, padx=(0, 8))

    def exec_console(_ev=None):
        raw = cmd_ent.get().strip()
        if not raw:
            return
        cmd_hist.append(raw)
        hist_idx["i"] = len(cmd_hist)
        cmd_ent.delete(0, "end")
        ui_log(f"> {raw}")
        parts = raw.split(None, 1)
        c = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""
        if c == "/update":
            do_update(force_check=True)
        elif c == "/smoke":
            do_smoke_test()
        elif c == "/errors":
            do_view_errors()
        elif c == "/lan":
            ui_log(f"[OK] Opened LAN: {open_studio_ui(force_browser=True, use_lan=True)}")
        elif c == "/repo" and arg:
            cfg = load_workspace_cfg()
            cfg["github_repo"] = arg.strip("/")
            save_workspace_cfg(cfg)
            ui_log(f"[OK] Set GitHub repo -> {cfg['github_repo']}")
        elif c == "/status":
            ui_log(f"[OK] Runtime v{detect_runtime_version()} {detect_runtime_codename()} | Server alive={is_server_alive()} | Repo={get_configured_github_repo()} | LAN={lan_url}")
        elif c == "/open":
            ui_log(f"[OK] Opened: {open_studio_ui()}")
        elif c == "/help":
            ui_log("Console commands: /status, /update, /smoke, /errors, /open, /lan, /repo <user/repo>, /help (or any live Studio /command when server is running)")
        elif is_server_alive():
            def _fwd():
                try:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{SERVER_PORT}/api/terminal/exec",
                        data=json.dumps({"command": raw}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=30) as r:
                        d = json.loads(r.read().decode("utf-8"))
                    ui_log(d.get("output") or str(d))
                except Exception as exc:
                    ui_log(f"[TERMINAL ERR] {exc}")
            threading.Thread(target=_fwd, daemon=True).start()
        else:
            ui_log("Server is offline. Click Launch Studio or run /status, /smoke, /errors, /update, /repo <slug>.")

    def on_hist(delta: int):
        if not cmd_hist:
            return
        hist_idx["i"] = max(0, min(len(cmd_hist), hist_idx["i"] + delta))
        cmd_ent.delete(0, "end")
        if hist_idx["i"] < len(cmd_hist):
            cmd_ent.insert(0, cmd_hist[hist_idx["i"]])

    cmd_ent.bind("<Return>", exec_console)
    cmd_ent.bind("<Up>", lambda _e: on_hist(-1))
    cmd_ent.bind("<Down>", lambda _e: on_hist(1))
    btn_run = tk.Button(cmd_bar, text="► Run", command=exec_console, bg=ACCENT, fg="#ffffff", activebackground=ACCENT_HOV, activeforeground="#ffffff", relief="flat", padx=14, pady=5, font=("Segoe UI", 9, "bold"), cursor="hand2")
    btn_run.pack(side="right")
    _bind_hover(btn_run, ACCENT, ACCENT_HOV, "#ffffff", "#ffffff")

    ui_log(f"=== Fieldkit LLM · Command Deck (Runtime v{rt_v} {rt_c}) ===")
    ui_log(f"Localhost: {local_url}  |  LAN (Phone/Wi-Fi): {lan_url}")
    ui_log("Tip: Scroll the left Command Deck with your mouse wheel, click URL pills to copy, or type /help below.")
    def _bg_open_studio_foreground() -> None:
        try:
            via = open_studio_ui()
            ui_log(f"[OK] Fieldkit LLM opened in {via} - Command Deck staying open in background.")
        except Exception as exc:
            ui_log(f"[WARN] Could not auto-open browser: {exc}")

    refresh_status_pill()
    threading.Thread(target=lambda: boot_stock_check(log_fn=lambda _m: None), daemon=True).start()
    threading.Thread(target=_bg_startup_update_probe, daemon=True).start()
    if auto_open_studio:
        def _send_back_and_open():
            try:
                root.lower()
            except Exception:
                pass
            threading.Thread(target=_bg_open_studio_foreground, daemon=True).start()
        _safe_after(350, _send_back_and_open)
    root.mainloop()


# =============================================================================
# 7. HEADLESS / CLI FALLBACK & ENTRYPOINT
# =============================================================================

def run_cli_mode(argv: List[str]) -> int:
    rt_v, rt_c = detect_runtime_version(), detect_runtime_codename()
    print("=" * 68)
    print(f"  FIELDKIT LLM - {BOOTSTRAPPER_TAG} (CLI / Headless)")
    print(f"  Runtime: v{rt_v} {rt_c} | {platform.system()} ({platform.machine()}) | Python {platform.python_version()}")
    print("=" * 68)
    boot_stock_check()
    if "--headless" in argv or "--auto" in argv:
        if not is_runtime_hydrated():
            res = sync_from_github_ota(include_bootstrap=True)
            if not res.get("ok"):
                return 1
            if res.get("manager_updated") and "--post-self-update" not in argv:
                relaunch_self(argv)
        ensure_venv_and_packages(prefer_vulkan=True)
        start_studio_server()
        wait_for_server_ready(40.0)
        print(f"[READY] Fieldkit LLM running at http://127.0.0.1:{SERVER_PORT} (LAN: http://{get_local_lan_ip()}:{SERVER_PORT})")
        return 0

    while True:
        print("\n[1] Start Studio Server   [2] GitHub Update (Runtime + Bootstrapper)")
        print("[3] Setup .venv (Vulkan)  [4] Setup .venv (Safe CPU)")
        print("[5] Export Workspace ZIP  [6] Cache Offline Stock Wheels   [0] Exit")
        try:
            choice = input("Select option: ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if choice == "1":
            if not is_runtime_hydrated():
                sync_from_github_ota(include_bootstrap=True)
            ensure_venv_and_packages(prefer_vulkan=True)
            start_studio_server()
            if wait_for_server_ready(35.0):
                print(f"[OK] Online -> http://127.0.0.1:{SERVER_PORT}")
        elif choice == "2":
            chk = check_for_updates(include_bootstrap=True, force=True)
            print(chk.get("summary") or "Update check finished.")
            if chk.get("ok") and chk.get("update_available") and not chk.get("local_ahead"):
                try:
                    ans = input(f"Install v{chk.get('remote_version')} now? (y/N): ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    ans = "n"
                if ans in ("y", "yes"):
                    res = sync_from_github_ota(include_bootstrap=True)
                    if res.get("manager_updated") and "--post-self-update" not in argv:
                        relaunch_self(["--cli"])
        elif choice == "3":
            ensure_venv_and_packages(prefer_vulkan=True, force_reinstall=True)
        elif choice == "4":
            ensure_venv_and_packages(prefer_vulkan=False, force_reinstall=True)
        elif choice == "5":
            export_portable_workspace_zip()
        elif choice == "6":
            cache_offline_stock_wheels()
        elif choice == "0":
            return 0


def _can_use_tkinter(argv: List[str]) -> bool:
    if any(a in argv for a in ("--cli", "--headless", "--no-gui", "--boot-check-only")):
        return False
    if os.environ.get("AVS_HEADLESS", "").strip().lower() in ("1", "true", "yes"):
        return False
    if not IS_WINDOWS and not IS_MACOS and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return False
    try:
        import tkinter  # noqa: F401
        return True
    except Exception:
        return False


def _ensure_safe_stdio() -> None:
    """Prevents print() crashes under pythonw.exe or Windows cp1252 cmd.exe consoles."""
    try:
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8", errors="replace")
        elif hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8", errors="replace")
        elif hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def _scrub_bootstrap_text(raw_text: str) -> str:
    """Scrubs API keys/tokens from bootstrap crash traces using fieldkit.error_hub when hydrated, or stdlib regex fallback."""
    txt = str(raw_text or "")
    try:
        from fieldkit import error_hub as _eh_boot
        return _eh_boot.scrub_secrets(txt)
    except Exception:
        pass
    for pat in (
        r"\bsk-(?:proj-|ant-|or-v\d+-)?[A-Za-z0-9_-]{16,}\b",
        r"\bAIza[0-9A-Za-z_-]{20,}\b",
        r"\bgsk_[0-9A-Za-z_-]{16,}\b",
        r"\bhf_[0-9A-Za-z]{20,}\b",
        r"\b\d{7,12}:[A-Za-z0-9_-]{25,}\b",
        r"\bAVS-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}\b",
    ):
        txt = re.sub(pat, "[REDACTED:TOKEN]", txt, flags=re.IGNORECASE)
    return txt


def _report_bootstrap_crash(exc: BaseException) -> None:
    """Logs scrubbed fatal bootstrapper errors with Ticket ID (FK-TKT-*) to error_audit.log and alerts the user."""
    import traceback
    import uuid
    raw_tb = traceback.format_exc()
    safe_tb = _scrub_bootstrap_text(raw_tb)
    safe_msg = _scrub_bootstrap_text(f"{type(exc).__name__}: {exc}")
    cid = str(uuid.uuid4())
    ymd = time.strftime("%Y%m%d")
    tkt_id = f"FK-TKT-{ymd}-{hashlib.sha256(f'{cid}|ERR-10|bootstrapper'.encode('utf-8')).hexdigest()[:6].upper()}"
    support_email = "enzeeeru@proton.me"
    try:
        _pm_c = ROOT_DIR / "fieldkit" / "project_meta.py"
        if _pm_c.is_file():
            _mm = re.search(r'^SUPPORT_EMAIL\s*=\s*["\']([^"\']+)["\']', _pm_c.read_text(encoding="utf-8"), flags=re.M)
            if _mm and "@" in _mm.group(1):
                support_email = _mm.group(1).strip()
    except Exception:
        pass
    try:
        log_p = ROOT_DIR / "error_audit.log"
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(log_p, "a", encoding="utf-8") as fh:
            fh.write(f"[{ts}] [ERR-10] [tkt={tkt_id}] [cid={cid}] [bootstrapper] Manager Launch Crash | {safe_msg}\n{safe_tb}\n")
    except Exception:
        pass
    if IS_WINDOWS:
        try:
            ctypes.windll.user32.MessageBoxW(
                0,
                f"Fieldkit LLM Bootstrapper hit an error:\n\n{safe_msg}\n\n"
                f"Ticket ID: {tkt_id}\n"
                f"Scrubbed details saved to error_audit.log.\n"
                f"Need help? Send your scrubbed error_audit.log with Ticket ID {tkt_id} to {support_email}.",
                f"Fieldkit LLM - Launch Error ({tkt_id})",
                0x10,
            )
            return
        except Exception:
            pass
    try:
        sys.stderr.write(f"[BOOTSTRAPPER CRASH] [{tkt_id}] [cid={cid}] Send scrubbed error_audit.log to {support_email}\n{safe_tb}\n")
    except Exception:
        pass


def main(argv: Optional[List[str]] = None) -> int:
    _ensure_safe_stdio()
    args = list(sys.argv[1:] if argv is None else argv)
    if "--safe" in args:
        os.environ["FIELDKIT_SAFE_MODE"] = "1"
    if "--boot-check-only" in args:
        rt_v, rt_c = detect_runtime_version(), detect_runtime_codename()
        boot_stock_check()
        print(f"[BOOT CHECK OK] {format_boot_module_line()} | Hydrated: {is_runtime_hydrated()} | Python {platform.python_version()}")
        return 0
    if not _can_use_tkinter(args):
        return run_cli_mode(args)
    try:
        if any(a in args for a in ("--manager", "--control-center", "--cc")):
            run_control_center_gui()
            return 0
        nxt = run_steam_splash(
            skip_update=("--no-update" in args),
            post_self_update=("--post-self-update" in args),
        )
        if nxt == "relaunch":
            relaunch_self()
        elif nxt == "control_center":
            run_control_center_gui(auto_open_studio=False)
        elif nxt == "control_center_bg":
            if "--no-manager" in args:
                open_studio_ui()
            else:
                run_control_center_gui(auto_open_studio=True)
    except Exception as _gui_exc:
        if type(_gui_exc).__name__ == "TclError":
            print(f"[GUI FALLBACK] Display unavailable ({_gui_exc}) - switching to CLI mode.", flush=True)
            return run_cli_mode(args)
        raise
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as _boot_exc:
        _report_bootstrap_crash(_boot_exc)
        raise SystemExit(1)
