#!/usr/bin/env python3
"""
myof_runtime.py — Real, Self-Contained MYOF Mini-Runtime (v2.1.0, MIT License).
Speaks the EXACT SAME API & NDJSON event contract as full Fieldkit LLM (`assistant_server.py`),
so any custom WMW shell built here runs unchanged on both MYOF Mini-Runtime and Full AVS!

Included out of the box (100% Python stdlib baseline; optional `llama-cpp-python` for local GGUF):
  1. Local GGUF Engine (`models/*.gguf` scanner, background loader via `llama_cpp.Llama`, GPU auto-offload,
     adaptive `fieldkit/model_polish.py` sampling & `<think>`/`<|channel>thought` stripping)
  2. Hugging Face GGUF Downloader (`fieldkit/model_gallery.py` curated 27-model catalog + stdlib streaming download)
  3. BYOK / Local API Streaming Engine (Ollama, llama-server, Gemini OpenAI-compat, Groq, OpenRouter, Custom)
     persisted in `myof_vault.json` (0600) — zero env vars required!
  4. Real ArVOS v1.1.0 Kernel + Policy Engine + Basic Tools:
     - `toolbox.files` (`list`, `read`, `write` — path-jailed to `vault_files/` / workspace)
     - `toolbox.search` (`web`, `weather` — 100% stdlib live search & Open-Meteo weather)
     - `toolbox.memory` (`save`, `list`, `search` — persistent `myof_memory.json`)
     - `toolbox.system` (`pc_info`, `specs` — live SpecPulse hardware telemetry)
     - `toolbox.manager` (`models`, `tools`, `health`)
     - Drop-in `custom_tools/*.py` (`@hello`, etc.) + Multi-round ArVOS ```workbench execution loop!
  5. SpecPulse v2.0.0 Living SVG Hardware Monitor & Benchmark (`/specpulse`, `/api/specpulse/*`)
"""
from __future__ import annotations

import ast
import importlib.util
import io
import hashlib
import ipaddress
import json
import os
import platform
import re
import secrets
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fieldkit import hardware_monitor as avs_hw
from fieldkit import kernel as avs_kernel
from fieldkit import model_gallery as avs_gallery
from fieldkit import model_polish as avs_polish
from fieldkit import platform_bridge as avs_platform
from fieldkit import policy as avs_policy
from fieldkit import project_meta as avs_meta
from fieldkit import specpulse_ui as avs_specpulse_ui
from fieldkit import wmw_socket as avs_wmw_socket
from fieldkit import vram_guard as avs_vram_guard

# --- Optional Plug-In Cartridges (Graceful Load: toggle False in project_meta.CARTRIDGES or delete files safely!) ---
_CFG_CARTRIDGES = dict(getattr(avs_meta, "CARTRIDGES", {}))

def _cartridge_wanted(cid: str) -> bool:
    return bool(_CFG_CARTRIDGES.get(cid, True))

avs_persona_core = None
if _cartridge_wanted("persona_core"):
    try:
        from fieldkit import persona_core as avs_persona_core  # type: ignore[no-redef]
    except Exception:
        avs_persona_core = None

avs_cloud_files = None
if _cartridge_wanted("crate_shelf"):
    try:
        from fieldkit import cloud_files as avs_cloud_files  # type: ignore[no-redef]
    except Exception:
        avs_cloud_files = None

avs_world_feeds = None
avs_world_eye_ui = None
if _cartridge_wanted("world_eye"):
    try:
        from fieldkit import world_eye_ui as avs_world_eye_ui  # type: ignore[no-redef]
        from fieldkit import world_feeds as avs_world_feeds  # type: ignore[no-redef]
    except Exception:
        avs_world_feeds = None
        avs_world_eye_ui = None

ACTIVE_CARTRIDGES: Dict[str, bool] = {
    "persona_core": avs_persona_core is not None,
    "crate_shelf": avs_cloud_files is not None,
    "world_eye": (avs_world_feeds is not None and avs_world_eye_ui is not None),
    "media_kiln": False,
    "bridge_rack": False,
}
from fieldkit.routers.specpulse_routes import default_gpu_diag, normalize_telemetry_payload

MYOF_RUNTIME_VERSION = "2.9.0"
BOOT_TOKEN = secrets.token_urlsafe(24)

MODELS_DIR = ROOT_DIR / "models"
VAULT_FILES_DIR = ROOT_DIR / "vault_files"
CONFIG_PATH = ROOT_DIR / "myof_config.json"
API_VAULT_PATH = ROOT_DIR / "myof_vault.json"
MEMORY_PATH = ROOT_DIR / "myof_memory.json"
WORLD_EYE = avs_world_feeds.WorldFeedsManager() if avs_world_feeds is not None else None
BENCH_TMP = Path(tempfile.gettempdir()) / "myof_specpulse_bench"
for _d in (MODELS_DIR, VAULT_FILES_DIR, BENCH_TMP):
    _d.mkdir(parents=True, exist_ok=True)

LLM_LOCK = threading.RLock()
STATE: Dict[str, Any] = {
    "llm": None,
    "current_model": "",
    "loading_model": False,
    "gpu_offload": False,
    "active_api_label": "",
    "last_error": "",
    "download": {"active": False, "filename": "", "percent": 0.0, "speed_mbps": 0.0, "error": None},
    "sessions": {},
}

PROVIDER_PRESETS: Dict[str, Dict[str, str]] = {
    "ollama": {"name": "Ollama (Local)", "base_url": "http://127.0.0.1:11434/v1", "default_model": "gemma3:4b"},
    "llama_server": {"name": "llama-server (Local)", "base_url": "http://127.0.0.1:8080/v1", "default_model": "local-model"},
    "gemini": {"name": "Google Gemini (OpenAI Compat)", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "default_model": "gemini-2.5-flash"},
    "groq": {"name": "Groq Cloud", "base_url": "https://api.groq.com/openai/v1", "default_model": "llama-3.3-70b-versatile"},
    "openrouter": {"name": "OpenRouter", "base_url": "https://openrouter.ai/api/v1", "default_model": "google/gemma-3-27b-it:free"},
    "custom": {"name": "Custom OpenAI Endpoint", "base_url": "http://127.0.0.1:1234/v1", "default_model": "local-model"},
}


# ---------------------------------------------------------------------------
# 1. PERSISTENT CONFIG, API VAULT & MEMORY HELPERS (100% STDLIB)
# ---------------------------------------------------------------------------
def _atomic_write_json(path: Path, obj: Any, private: bool = False) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if private and os.name != "nt":
        try:
            os.chmod(tmp, 0o600)
        except Exception:
            pass
    os.replace(tmp, path)


def load_config() -> Dict[str, Any]:
    default = {"brain_mode": "hybrid", "last_loaded_model": "", "n_ctx": 4096, "policy_profile": "balanced"}
    if CONFIG_PATH.is_file():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default.update(data)
        except Exception:
            pass
    return default


def save_config(cfg: Dict[str, Any]) -> None:
    _atomic_write_json(CONFIG_PATH, cfg)


def load_api_vault() -> Dict[str, Any]:
    if API_VAULT_PATH.is_file():
        try:
            data = json.loads(API_VAULT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("slots"), list):
                return data
        except Exception:
            pass
    # Also honor optional env vars seamlessly if no slot saved yet
    env_url = os.environ.get("MYOF_OPENAI_URL", "").strip()
    if env_url:
        return {"slots": [{
            "id": "env_slot",
            "provider": "custom",
            "label": "Env OpenAI Slot",
            "base_url": env_url.rstrip("/"),
            "model": os.environ.get("MYOF_MODEL", "gpt-4o-mini").strip(),
            "keys": [os.environ.get("MYOF_OPENAI_KEY", "").strip()] if os.environ.get("MYOF_OPENAI_KEY") else [],
            "enabled": True,
        }]}
    return {"slots": []}


def get_masked_api_vault() -> Dict[str, Any]:
    v = load_api_vault()
    out_slots = []
    for s in v.get("slots") or []:
        if not isinstance(s, dict):
            continue
        keys = [str(k) for k in (s.get("keys") or []) if str(k).strip()]
        out_slots.append({
            "id": str(s.get("id") or "slot_1"),
            "provider": str(s.get("provider") or "custom"),
            "label": str(s.get("label") or "API Slot"),
            "base_url": str(s.get("base_url") or ""),
            "model": str(s.get("model") or ""),
            "enabled": bool(s.get("enabled", True)),
            "key_count": len(keys),
            "has_key": bool(keys),
        })
    return {"slots": out_slots, "templates": PROVIDER_PRESETS}


def save_api_slot(payload: Dict[str, Any]) -> Dict[str, Any]:
    p = payload or {}
    prov = str(p.get("provider") or "custom").strip().lower()
    tpl = PROVIDER_PRESETS.get(prov, PROVIDER_PRESETS["custom"])
    base_url = str(p.get("base_url") or tpl["base_url"]).strip().rstrip("/")
    if base_url.endswith("/chat/completions"):
        base_url = base_url[: -len("/chat/completions")].rstrip("/")
    model = str(p.get("model") or tpl["default_model"]).strip()
    label = str(p.get("label") or f"{tpl['name']} ({model})").strip()
    raw_keys = p.get("keys") or ([] if not p.get("api_key") else [p.get("api_key")])
    if isinstance(raw_keys, str):
        raw_keys = [k.strip() for k in re.split(r"[\r\n,]+", raw_keys) if k.strip()]
    keys = [str(k).strip() for k in raw_keys if str(k).strip()]
    vault = load_api_vault()
    slots = [s for s in (vault.get("slots") or []) if isinstance(s, dict) and s.get("id") != "primary_slot"]
    slots.insert(0, {
        "id": "primary_slot",
        "provider": prov,
        "label": label,
        "base_url": base_url,
        "model": model,
        "keys": keys,
        "enabled": True,
    })
    _atomic_write_json(API_VAULT_PATH, {"slots": slots}, private=True)
    STATE["active_api_label"] = label
    cfg = load_config()
    if cfg.get("brain_mode") == "local_only":
        cfg["brain_mode"] = "hybrid"
        save_config(cfg)
    return {"ok": True, "slot_label": label, "api_vault": get_masked_api_vault()}


def load_memories() -> List[Dict[str, str]]:
    if MEMORY_PATH.is_file():
        try:
            d = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return d
        except Exception:
            pass
    return []


def save_memory_fact(category: str, fact: str) -> str:
    cat = str(category or "general").strip()[:40] or "general"
    txt = str(fact or "").strip()[:400]
    if not txt:
        return "Memory fact cannot be empty."
    mems = load_memories()
    mems.append({"ts": time.strftime("%Y-%m-%d %H:%M"), "category": cat, "fact": txt})
    _atomic_write_json(MEMORY_PATH, mems[-100:])
    return f"Saved memory [{cat}]: {txt}"


# ---------------------------------------------------------------------------
# 2. LOCAL GGUF MODEL ENGINE + HUGGING FACE DOWNLOADER
# ---------------------------------------------------------------------------
def list_local_models() -> List[str]:
    if not MODELS_DIR.is_dir():
        return []
    return sorted(
        p.name for p in MODELS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() == ".gguf" and "mmproj" not in p.name.lower()
    )


def has_llama_cpp() -> bool:
    return importlib.util.find_spec("llama_cpp") is not None


def unload_local_model() -> None:
    with LLM_LOCK:
        llm = STATE.get("llm")
        if llm is not None:
            try:
                if hasattr(llm, "close"):
                    llm.close()
            except Exception:
                pass
        STATE["llm"] = None
        STATE["current_model"] = ""
        STATE["gpu_offload"] = False


def _myof_live_hw_limits() -> Dict[str, Any]:
    return dict(avs_specpulse_ui.check_pc_ward(model_size_gb=1.0).get("host") or {})


def preflight_myof_model(filename: str = "", model_size_gb: Optional[float] = None) -> Dict[str, Any]:
    hw = _myof_live_hw_limits()
    cfg = load_config()
    clean = Path(str(filename or STATE.get("current_model") or "")).name
    mpath = (MODELS_DIR / clean).resolve() if clean else None
    if mpath is not None and (MODELS_DIR.resolve() not in mpath.parents or not mpath.is_file()):
        mpath = None
    return avs_vram_guard.preflight_vram_kv_advisor(
        model_path=mpath,
        model_name=clean or "Candidate GGUF",
        model_size_gb=model_size_gb,
        n_ctx=int(cfg.get("n_ctx") or 4096),
        total_vram_gb=hw["total_vram_gb"],
        used_vram_mb=hw["used_vram_mb"],
        free_ram_gb=hw["free_ram_gb"],
    )


def list_myof_modes() -> Dict[str, Any]:
    if not ACTIVE_CARTRIDGES["persona_core"] or avs_persona_core is None:
        return {"ok": True, "cartridge_enabled": False, "active": "assistant", "modes": [{"id": "assistant", "name": "Assistant (Core)", "icon": "🛠️", "base_engine": "assistant", "source": "stock"}]}
    cfg = load_config()
    st = avs_persona_core.build_persona_status(
        ROOT_DIR,
        active_mode=str(cfg.get("workspace_mode") or "assistant"),
        vibe_enabled=bool(cfg.get("vibe_state_enabled", False)),
        memories=load_memories(),
    )
    return {"ok": True, "cartridge_enabled": True, "active": st["active_mode"], "modes": st["modes"], "persona": st}

def load_local_model(filename: str) -> Tuple[bool, str]:
    clean = Path(str(filename or "")).name
    target = (MODELS_DIR / clean).resolve()
    if MODELS_DIR.resolve() not in target.parents or not target.is_file():
        msg = f"GGUF file '{clean}' not found in {MODELS_DIR}"
        STATE["last_error"] = msg
        return False, msg
    if not has_llama_cpp():
        msg = "llama-cpp-python is not installed in this environment. Run `python myof_manager.py --install-gguf` or connect an API/Ollama slot."
        STATE["last_error"] = msg
        return False, msg

    hw = _myof_live_hw_limits()
    n_ctx = int(load_config().get("n_ctx") or 4096)
    m_gb = avs_vram_guard.get_gguf_total_size_gb(target)
    ward = avs_vram_guard.check_pc_ward_safety(
        model_size_gb=m_gb,
        total_vram_gb=hw["total_vram_gb"],
        used_vram_mb=hw["used_vram_mb"],
        free_ram_gb=hw["free_ram_gb"],
        n_ctx=n_ctx,
    )
    if ward.get("blocked"):
        STATE["last_error"] = ward["reason"]
        return False, ward["reason"]

    plan = avs_vram_guard.build_stepped_offload_plan(
        model_size_gb=m_gb,
        total_vram_gb=hw["total_vram_gb"],
        used_vram_mb=hw["used_vram_mb"],
        n_ctx=n_ctx,
    )
    cpu_threads = max(1, (os.cpu_count() or 4) - 1)
    with LLM_LOCK:
        STATE["loading_model"] = True
        STATE["last_error"] = ""
        try:
            unload_local_model()
            from llama_cpp import Llama
            loaded = None
            chosen_lbl = "CPU"
            last_exc: Optional[Exception] = None
            for step_ngl, step_kqv, step_lbl in plan["attempts"]:
                try:
                    loaded = Llama(
                        model_path=str(target),
                        n_ctx=min(n_ctx, 4096) if step_ngl == 0 else n_ctx,
                        n_threads=cpu_threads,
                        n_gpu_layers=int(step_ngl),
                        offload_kqv=bool(step_kqv),
                        use_mmap=(step_ngl == 0),
                        verbose=False,
                    )
                    STATE["gpu_offload"] = bool(step_ngl != 0)
                    chosen_lbl = step_lbl
                    break
                except Exception as exc:
                    last_exc = exc
            if loaded is None:
                raise RuntimeError(str(last_exc or "Model load failed"))
            STATE["llm"] = loaded
            STATE["current_model"] = clean
            cfg = load_config()
            cfg["last_loaded_model"] = clean
            save_config(cfg)
            return True, f"Loaded {clean} ({chosen_lbl})"
        except Exception as exc:
            STATE["last_error"] = str(exc)
            return False, str(exc)
        finally:
            STATE["loading_model"] = False


def start_hf_gguf_download(repo_id: str, filename: str) -> Dict[str, Any]:
    rid = str(repo_id or "").strip().strip("/")
    fn = str(filename or "").strip().lstrip("/\\")
    if not rid or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", rid) or ".." in rid:
        return {"ok": False, "error": "Invalid Hugging Face repo_id (expected owner/repo)."}
    if not fn or ".." in fn or ":" in fn or not fn.lower().endswith(".gguf"):
        return {"ok": False, "error": "Invalid GGUF filename."}
    if STATE["download"]["active"]:
        return {"ok": False, "error": "A download is already in progress."}

    leaf = Path(fn).name
    dest = (MODELS_DIR / leaf).resolve()
    if MODELS_DIR.resolve() not in dest.parents:
        return {"ok": False, "error": "Blocked path escape."}

    def _worker() -> None:
        STATE["download"] = {"active": True, "filename": leaf, "percent": 1.0, "speed_mbps": 0.0, "error": None}
        tmp = dest.with_suffix(".gguf.part")
        try:
            url = f"https://huggingface.co/{rid}/resolve/main/{urllib.parse.quote(fn)}"
            req = urllib.request.Request(url, headers={"User-Agent": f"MYOF-MiniRuntime/{MYOF_RUNTIME_VERSION}"})
            t0 = time.time()
            got = 0
            with urllib.request.urlopen(req, timeout=45) as resp, open(tmp, "wb") as out_f:
                total = int(resp.headers.get("Content-Length") or "0")
                dchk = avs_vram_guard.check_disk_headroom(MODELS_DIR, total, require_unknown_reserve=True)
                if not dchk.get("ok"):
                    raise RuntimeError(dchk["message"])
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    got += len(chunk)
                    dt = max(0.05, time.time() - t0)
                    STATE["download"]["speed_mbps"] = round((got / (1024 * 1024)) / dt, 2)
                    if total > 0:
                        STATE["download"]["percent"] = round(min(99.5, (got * 100.0) / total), 1)
            os.replace(tmp, dest)
            STATE["download"] = {"active": False, "filename": leaf, "percent": 100.0, "speed_mbps": STATE["download"]["speed_mbps"], "error": None}
        except Exception as exc:
            try:
                tmp.unlink(missing_ok=True)
            except Exception:
                pass
            STATE["download"] = {"active": False, "filename": leaf, "percent": 0.0, "speed_mbps": 0.0, "error": str(exc)}

    threading.Thread(target=_worker, daemon=True).start()
    return {"ok": True, "started": True, "filename": leaf, "repo_id": rid}


# ---------------------------------------------------------------------------
# 3. BASIC ARVOS TOOLS (FILES · SEARCH · WEATHER · MEMORY · SYSTEM · CUSTOM_TOOLS)
# ---------------------------------------------------------------------------
def discover_custom_tools() -> Dict[str, Dict[str, Any]]:
    tools: Dict[str, Dict[str, Any]] = {}
    tdir = ROOT_DIR / "custom_tools"
    if not tdir.is_dir():
        return tools
    for pyf in sorted(tdir.glob("*.py")):
        if pyf.name.startswith("_"):
            continue
        try:
            sp = importlib.util.spec_from_file_location(f"myof_tool_{pyf.stem}", str(pyf))
            if sp is None or sp.loader is None:
                continue
            mod = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(mod)
            meta = getattr(mod, "TOOL_META", {}) if isinstance(getattr(mod, "TOOL_META", None), dict) else {}
            fn = getattr(mod, "run", None)
            if callable(fn):
                cmd = str(meta.get("command") or pyf.stem).strip().lower()
                tools[cmd] = {
                    "name": str(meta.get("name") or pyf.stem),
                    "command": cmd,
                    "description": str(meta.get("description") or ""),
                    "fn": fn,
                    "file": pyf.name,
                }
        except Exception as exc:
            tools[pyf.stem] = {"name": pyf.stem, "command": pyf.stem, "error": str(exc), "file": pyf.name}
    return tools


def _safe_workspace_path(rel_path: str) -> Path:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    if ".." in clean or ":" in clean:
        raise ValueError("Path traversal blocked by ArVOS policy.")
    cand = (VAULT_FILES_DIR / clean).resolve() if clean else VAULT_FILES_DIR.resolve()
    if cand != VAULT_FILES_DIR.resolve() and VAULT_FILES_DIR.resolve() not in cand.parents:
        raise ValueError("Path must stay inside vault_files/.")
    return cand


def tool_files_list(subpath: str = "") -> str:
    target = _safe_workspace_path(subpath)
    if not target.exists():
        return f"Directory '{subpath}' does not exist inside vault_files/."
    items = sorted(p.name + ("/" if p.is_dir() else f" ({p.stat().st_size} B)") for p in target.iterdir())
    return "vault_files/" + (subpath or "") + ":\n" + ("\n".join(f"- {x}" for x in items[:50]) if items else "(empty — use toolbox.files.write('note.txt', 'hello') to create files)")


def tool_files_read(rel_path: str, max_chars: int = 3500) -> str:
    target = _safe_workspace_path(rel_path)
    if not target.is_file():
        return f"File '{rel_path}' not found in vault_files/."
    return target.read_text(encoding="utf-8", errors="replace")[:max_chars]


def tool_files_write(rel_path: str, content: str, append: bool = False) -> str:
    target = _safe_workspace_path(rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text_out = str(content or "")
    if append and target.is_file():
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(text_out)
    else:
        target.write_text(text_out, encoding="utf-8")
    verb = "Appended" if append else "Wrote"
    return f"{verb} {len(text_out)} chars to vault_files/{target.relative_to(VAULT_FILES_DIR).as_posix()}"


def tool_fs_tree(subpath: str = "", depth: int = 2) -> str:
    root_t = _safe_workspace_path(subpath)
    if not root_t.exists():
        return f"Path '{subpath}' not found in vault_files/."
    max_d = max(1, min(int(depth or 2), 4))
    lines = [f"vault_files/{subpath.strip('/')}" if subpath else "vault_files/"]
    def _walk(p: Path, lvl: int) -> None:
        if lvl > max_d or len(lines) >= 60:
            return
        for child in sorted(p.iterdir()):
            indent = "  " * lvl
            lines.append(f"{indent}{child.name}{'/' if child.is_dir() else ''}")
            if child.is_dir():
                _walk(child, lvl + 1)
    if root_t.is_dir():
        _walk(root_t, 1)
    return "\n".join(lines)


def _is_ssrf_blocked_url(url: str) -> Optional[str]:
    raw_u = str(url or "").strip()
    try:
        parsed = urlparse(raw_u)
        port = parsed.port
    except ValueError as exc:
        return f"Blocked invalid URL/port (SSRF fail-closed): {exc}"
    if parsed.scheme not in ("http", "https"):
        return "Only http:// and https:// URLs are allowed."
    if port is not None and not (1 <= int(port) <= 65535):
        return f"Blocked out-of-range port {port} (SSRF fail-closed)."
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or host in ("localhost", "localhost.localdomain") or host.endswith((".local", ".internal")):
        return f"Blocked local host '{host}' (SSRF protection)."
    try:
        lit_ip = ipaddress.ip_address(host)
        if not lit_ip.is_global:
            return f"Blocked non-public IP {lit_ip} (SSRF protection)."
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        if not infos:
            return f"Blocked unresolvable host '{host}' (SSRF fail-closed)."
        for info in infos:
            ip_s = info[4][0]
            ip_obj = ipaddress.ip_address(ip_s)
            if not ip_obj.is_global:
                return f"Blocked non-public IP {ip_s} for '{host}' (SSRF protection)."
    except Exception as exc:
        return f"Blocked unresolvable/invalid host '{host}' (SSRF fail-closed): {exc}"
    return None


class _SafeSSRFRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Re-validates every HTTP redirect hop against SSRF rules (bounded to 5 hops)."""
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        abs_next = urllib.parse.urljoin(req.full_url, str(newurl or ""))
        blk = _is_ssrf_blocked_url(abs_next)
        if blk:
            raise urllib.error.URLError(f"Redirect blocked: {blk}")
        return super().redirect_request(req, fp, code, msg, headers, abs_next)


_SAFE_URL_OPENER = urllib.request.build_opener(_SafeSSRFRedirectHandler())


def tool_fetch_url(url: str, max_chars: int = 3200) -> str:
    blk = _is_ssrf_blocked_url(url)
    if blk:
        return blk
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"MYOF-MiniRuntime/{MYOF_RUNTIME_VERSION}"})
        with _SAFE_URL_OPENER.open(req, timeout=10) as resp:
            raw = resp.read(250_000).decode("utf-8", errors="replace")
        raw = re.sub(r"<(script|style)[^>]*>[\s\S]*?</\1>", " ", raw, flags=re.I)
        txt = re.sub(r"<[^>]+>", " ", raw)
        txt = re.sub(r"\s+", " ", txt).strip()
        return txt[: max(200, min(int(max_chars or 3200), 8000))] or "(empty page)"
    except Exception as exc:
        return f"Fetch failed: {exc}"


def tool_web_search(query: str, max_results: int = 5) -> str:
    q = str(query or "").strip()
    if not q:
        return "Provide search keywords."
    try:
        url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": q})
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        hits = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, flags=re.S)
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</(?:a|div)>', html, flags=re.S)
        out = []
        for idx, (href, raw_title) in enumerate(hits[:max_results]):
            title = re.sub(r"<[^>]+>", "", raw_title).strip()
            snip = re.sub(r"<[^>]+>", "", snippets[idx]).strip() if idx < len(snippets) else ""
            out.append(f"{idx + 1}. {title} — {snip} ({href})")
        if out:
            return f"Web results for '{q}':\n" + "\n".join(out)
    except Exception:
        pass
    # Fallback: Wikipedia OpenSearch API (100% stdlib)
    try:
        wurl = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "opensearch", "search": q, "limit": str(max_results), "format": "json"})
        req = urllib.request.Request(wurl, headers={"User-Agent": f"MYOF-MiniRuntime/{MYOF_RUNTIME_VERSION}"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            arr = json.loads(resp.read().decode("utf-8", errors="replace"))
        titles, links = (arr[1] if len(arr) > 1 else []), (arr[3] if len(arr) > 3 else [])
        if titles:
            return f"Wikipedia matches for '{q}':\n" + "\n".join(f"- {t}: {l}" for t, l in zip(titles, links))
    except Exception as exc:
        return f"Web search unavailable offline ({exc})."
    return f"No live results returned for '{q}'."


def tool_weather(city: str = "Posadas") -> str:
    c = str(city or "Posadas").strip()
    try:
        gurl = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": c, "count": "1", "language": "en"})
        with urllib.request.urlopen(urllib.request.Request(gurl, headers={"User-Agent": "MYOF/2.1"}), timeout=8) as resp:
            geo = json.loads(resp.read().decode("utf-8"))
        res = (geo.get("results") or [None])[0]
        if not res:
            return f"City '{c}' not found."
        lat, lon, label = res["latitude"], res["longitude"], f"{res.get('name')}, {res.get('country', '')}"
        wurl = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,wind_speed_10m"
        with urllib.request.urlopen(urllib.request.Request(wurl, headers={"User-Agent": "MYOF/2.1"}), timeout=8) as resp:
            cur = (json.loads(resp.read().decode("utf-8")).get("current") or {})
        return f"Weather for {label}: {cur.get('temperature_2m')}°C, Humidity {cur.get('relative_humidity_2m')}%, Wind {cur.get('wind_speed_10m')} km/h (Open-Meteo)"
    except Exception as exc:
        return f"Weather lookup failed ({exc})."


def tool_pc_info() -> str:
    tele = normalize_telemetry_payload(avs_hw.get_live_telemetry_payload() or {})
    specs = avs_hw.get_cached_static_specs() or {}
    cpu_name = (specs.get("cpu") or {}).get("name") or platform.processor() or platform.machine()
    return (
        f"Host: {platform.node()} ({platform.system()} {platform.release()}) | CPU: {cpu_name} "
        f"| Live SpecPulse v{avs_specpulse_ui.SPECPULSE_VERSION}: CPU {tele.get('cpu_percent', 0):.1f}% · "
        f"RAM {tele.get('ram_percent', 0):.1f}% ({tele.get('ram_free_gb', 0):.1f} GB free) · "
        f"GPU {tele.get('gpu_util_percent', 0):.1f}% | Models: {list_local_models() or 'none'}"
    )


class _MiniBackendBridge:
    """
    Backs FieldOSKernel (`toolbox.<branch>.<method>`) with exact `FIELDOS_BRANCH_SPECS` backend_attr names
    so every core ArVOS method works cleanly inside MYOF Mini-Runtime without AttributeError!
    """
    # --- files branch ---
    def files(self, query: str = "") -> str: return tool_files_list(query)
    def list_files(self, path: str = "") -> str: return tool_files_list(path)
    def read_file(self, path: str, max_chars: int = 3500) -> str: return tool_files_read(path, max_chars=max_chars)
    def write_file(self, path: str, content: str, append: bool = False) -> str: return tool_files_write(path, content, append=append)
    def fs_tree(self, path: str = "", depth: int = 2) -> str: return tool_fs_tree(path, depth=depth)
    def write_desktop(self, filename: str, content: str) -> str:
        return tool_files_write(f"desktop_exports/{Path(str(filename or 'note.txt')).name}", content)

    # --- search branch ---
    def web(self, query: str, engine: str = "auto", max_results: int = 6) -> str: return tool_web_search(query, max_results=max_results)
    def fetch_url(self, url: str, max_chars: int = 3200) -> str: return tool_fetch_url(url, max_chars=max_chars)
    def docs(self, topic: str) -> str: return tool_web_search(f"{topic} documentation", max_results=5)
    def weather(self, location: str = "", latitude: Any = None, longitude: Any = None) -> str: return tool_weather(location or "Posadas")
    def world_briefing(self, **_kw: Any) -> str: return "World Pulse OSINT requires full AVS Runtime (`python myof_manager.py --hydrate-avs`)."

    # --- memory branch ---
    def profile(self) -> Dict[str, Any]:
        return {"project": avs_meta.PROJECT_NAME, "memories": len(load_memories()), "brain_mode": load_config().get("brain_mode")}
    def memory_save(self, category: str, fact: str) -> str: return save_memory_fact(category, fact)
    def save_memory(self, category: str, fact: str) -> str: return save_memory_fact(category, fact)
    def memory_list(self) -> List[Dict[str, str]]: return load_memories()
    def list_memories(self) -> List[Dict[str, str]]: return load_memories()
    def forget(self, target: str) -> str:
        t = str(target or "").strip().lower()
        if not t:
            return "Specify a keyword to forget."
        before = load_memories()
        after = [m for m in before if t not in m.get("fact", "").lower() and t not in m.get("category", "").lower()]
        removed = len(before) - len(after)
        _atomic_write_json(MEMORY_PATH, after)
        return f"Removed {removed} memory item(s) matching '{target}'."
    def lore(self, keywords: str = "") -> str: return self.workspace_query(keywords)
    def workspace_query(self, query: str = "", workspace_id: str = "", top_k: int = 5) -> str:
        q = str(query or "").lower()
        hits = []
        for p in sorted(VAULT_FILES_DIR.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".txt", ".md", ".json"):
                body = p.read_text(encoding="utf-8", errors="replace")
                if not q or q in body.lower() or q in p.name.lower():
                    hits.append(f"[{p.relative_to(VAULT_FILES_DIR).as_posix()}] {body[:280]}")
        return "\n".join(hits[: int(top_k or 5)]) or f"No vault_files/ matches for '{query}'."
    def workspace_ingest(self, doc_name: str, content: str, workspace_id: str = "") -> str:
        return tool_files_write(Path(str(doc_name or "doc.txt")).name, content)
    def memory_search(self, query: str = "") -> str:
        q = str(query or "").lower()
        hits = [m for m in load_memories() if not q or q in m.get("fact", "").lower() or q in m.get("category", "").lower()]
        return "\n".join(f"- [{m['category']}] {m['fact']}" for m in hits[-15:]) or "No saved memories."

    # --- manager branch ---
    def models(self) -> List[str]: return list_local_models()
    def list_models(self) -> List[str]: return list_local_models()
    def load_model(self, name: str) -> str: return load_local_model(name)[1]
    def vram_preflight(self, model_name: str = "", **_kw: Any) -> Dict[str, Any]:
        return {"ok": True, "models": list_local_models(), "has_llama_cpp": has_llama_cpp(), "gpu_diag": default_gpu_diag()}
    def settings(self) -> Dict[str, Any]: return load_config()
    def toggle(self, setting: str, value: Any) -> Dict[str, Any]:
        cfg = load_config()
        if setting in ("brain_mode", "n_ctx", "policy_profile"):
            cfg[setting] = value
            save_config(cfg)
            return {"ok": True, setting: value}
        return {"ok": False, "error": f"Unknown MYOF setting '{setting}'."}
    def job_queue_status(self, job_id: str = "") -> Dict[str, Any]: return {"ok": True, "download": dict(STATE["download"])}
    def handoff(self, target_mode: str = "assistant", reason: str = "") -> str: return f"MYOF Mini-Runtime runs in single-mode assistant ({reason or 'ok'})."
    def pip_list(self) -> Dict[str, bool]:
        return {pkg: (importlib.util.find_spec(pkg) is not None) for pkg in ("llama_cpp", "psutil", "fastapi", "uvicorn")}

    # --- system branch ---
    def pc_info(self) -> str: return tool_pc_info()
    def open_app(self, app: str = "") -> str:
        if os.name == "nt":
            _ok_o, msg_o = avs_platform.open_path_or_uri(str(app or ""))
            return msg_o
        _ok_u, msg_u = avs_platform.launch_unix_app(str(app or ""))
        return msg_u
    def browser(self, **_kw: Any) -> str: return "Portable browser control requires full AVS Runtime (`python myof_manager.py --hydrate-avs`)."
    def osworld(self, **_kw: Any) -> str: return "OSWorld desktop automation requires full AVS Runtime."
    def run_cmd(self, command: str = "", shell: str = "auto", timeout: float = 30.0) -> str:
        if str(load_config().get("workbench_trust") or "safe_auto") != "full_pc":
            return "Safe Auto Gate: set workbench_trust='full_pc' in myof_config.json to allow host shell commands."
        res = avs_platform.run_hidden_shell(str(command or ""), timeout=float(timeout or 30.0), shell=str(shell or "auto"))
        return f"[Shell:{res.get('shell', shell)} exit={res.get('exit_code', -1)}]\n{str(res.get('output') or '')[:3000]}"
    def search_app(self, query: str = "", manager: str = "auto") -> str:
        res = avs_platform.search_system_app(str(query or ""), manager=str(manager or "auto"))
        return str(res.get("output") or res.get("error") or "")
    def install_app(self, package: str = "", manager: str = "auto", dry_run: bool = False) -> str:
        is_full = (str(load_config().get("workbench_trust") or "safe_auto") == "full_pc")
        res = avs_platform.install_system_app(str(package or ""), manager=str(manager or "auto"), dry_run=(bool(dry_run) or not is_full))
        return str(res.get("output") or res.get("error") or "")
    def coder(self, **_kw: Any) -> str: return "Coder Forge requires full AVS Runtime."
    def mcp_status(self) -> Dict[str, Any]: return {"ok": True, "servers": [], "note": "MCP bridge available in full AVS Runtime."}
    def mcp_call(self, **_kw: Any) -> str: return "MCP calls require full AVS Runtime."
    def retrieve(self, **_kw: Any) -> str: return "Chunk retrieval requires full AVS Runtime."
    def call_custom(self, command: str, args: str = "") -> str:
        entry = discover_custom_tools().get(str(command or "").lower())
        if entry and callable(entry.get("fn")):
            return str(entry["fn"](args))
        return f"Custom tool '{command}' not found."

def build_mini_arvos_toolbox(user_prompt: str = "") -> Tuple[Any, avs_policy.PolicyEngine]:
    pol = avs_policy.PolicyEngine(
        profile=str(load_config().get("policy_profile") or "balanced"),
        trust_tier="safe_auto",
        allowed_roots=[VAULT_FILES_DIR, ROOT_DIR],
        user_prompt=user_prompt,
    )
    bridge = _MiniBackendBridge()
    def _gate(branch: str, method: str, meta: Dict[str, Any]) -> Tuple[bool, str]:
        if branch in ("cloud", "media"):
            return False, f"Branch '{branch}' requires full AVS Runtime (`python myof_manager.py --hydrate-avs`)."
        return True, "ok"
    tb = avs_kernel.build_live_toolbox(
        bridge,
        policy_gate=_gate,
        allowed_branches=["files", "search", "memory", "manager", "system"],
        host_specs_hint=avs_vram_guard.build_host_specs_dashboard_line(**{k: v for k, v in _myof_live_hw_limits().items() if k != "used_vram_mb"}),
    )
    return tb, pol


def execute_mini_workbench(code: str, user_prompt: str = "") -> str:
    """Executes a short ArVOS ```workbench snippet safely against `toolbox` with blocked dangerous imports."""
    src = str(code or "").strip()
    if not src:
        return "(empty workbench block)"
    # AST-level policy guard (blocks bare open/eval/exec/__import__ & system imports, WITHOUT false-blocking toolbox.search.open!)
    try:
        _wb_tree = ast.parse(src, filename="<myof_workbench>")
    except SyntaxError as _se:
        return f"Workbench syntax error: {_se}"
    _banned_mods = {
        "os", "subprocess", "shutil", "socket", "ctypes", "sys", "pathlib", "importlib",
        "builtins", "gc", "inspect", "urllib", "http", "io", "tempfile", "pickle", "marshal", "code", "runpy",
    }
    _banned_calls = {
        "open", "eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr",
        "globals", "locals", "vars", "dir", "type", "object", "breakpoint", "input", "memoryview", "super",
    }
    for _node in ast.walk(_wb_tree):
        if isinstance(_node, ast.Import):
            for _a in _node.names:
                if (_a.name.split(".", 1)[0]) in _banned_mods:
                    return f"Blocked import '{_a.name}' by ArVOS Mini-Workbench policy: use `toolbox.*`."
        elif isinstance(_node, ast.ImportFrom):
            if ((_node.module or "").split(".", 1)[0]) in _banned_mods:
                return f"Blocked import from '{_node.module}' by ArVOS Mini-Workbench policy: use `toolbox.*`."
        elif isinstance(_node, ast.Attribute) and _node.attr.startswith("_"):
            return f"Blocked private/dunder attribute '.{_node.attr}' by ArVOS Mini-Workbench policy."
        elif isinstance(_node, ast.Name) and _node.id.startswith("__"):
            return f"Blocked dunder identifier '{_node.id}' by ArVOS Mini-Workbench policy."
        elif isinstance(_node, ast.Call) and isinstance(_node.func, ast.Name) and _node.func.id in _banned_calls:
            return f"Blocked call '{_node.func.id}()' by ArVOS Mini-Workbench policy: use `toolbox.files.*`, `toolbox.search.*`, `toolbox.memory.*`, or `toolbox.system.*`."
    tb, _pol = build_mini_arvos_toolbox(user_prompt)
    buf = io.StringIO()
    safe_builtins = {
        "print": print, "len": len, "str": str, "int": int, "float": float, "bool": bool,
        "list": list, "dict": dict, "set": set, "tuple": tuple, "range": range,
        "enumerate": enumerate, "sorted": sorted, "min": min, "max": max, "sum": sum, "round": round,
    }
    env = {"__builtins__": safe_builtins, "toolbox": tb, "custom_tool": _MiniBackendBridge().call_custom}
    try:
        with redirect_stdout(buf):
            exec(compile(src, "<myof_workbench>", "exec"), env, env)  # noqa: S102
        return (buf.getvalue().strip() or "(executed with no stdout)")[:3500]
    except Exception as exc:
        hint = avs_kernel.build_surgical_repair_hint(exc)
        return f"Workbench error: {exc}\n{hint}"


# ---------------------------------------------------------------------------
# 4. REAL STREAMING BRAIN ENGINE (LOCAL GGUF + BYOK OPENAI-COMPAT + ARVOS LOOP)
# ---------------------------------------------------------------------------
def _pick_active_api_slot() -> Optional[Dict[str, Any]]:
    for s in (load_api_vault().get("slots") or []):
        if isinstance(s, dict) and s.get("enabled", True) and s.get("base_url"):
            return s
    return None


def _stream_from_local_gguf(messages: List[Dict[str, str]]) -> Generator[str, None, None]:
    llm = STATE.get("llm")
    if llm is None:
        return
    hints = avs_polish.provider_profile_hints(STATE.get("current_model") or "", "assistant")
    with LLM_LOCK:
        stream = llm.create_chat_completion(
            messages=messages,
            temperature=float(hints.get("temperature", 0.72)),
            top_p=float(hints.get("top_p", 0.94)),
            max_tokens=1024,
            stream=True,
        )
        for chunk in stream:
            delta = (((chunk.get("choices") or [{}])[0].get("delta") or {}).get("content") or "")
            if delta:
                yield str(delta)


def _stream_from_openai_slot(slot: Dict[str, Any], messages: List[Dict[str, str]]) -> Generator[str, None, None]:
    base = str(slot.get("base_url") or "").rstrip("/")
    url = base if base.endswith("/chat/completions") else (base + "/chat/completions")
    model = str(slot.get("model") or "local-model")
    keys = [str(k).strip() for k in (slot.get("keys") or []) if str(k).strip()]
    hdrs = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if keys:
        hdrs["Authorization"] = f"Bearer {keys[0]}"
    body = json.dumps({"model": model, "messages": messages, "stream": True}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=45) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "text/event-stream" not in ctype and "application/json" in ctype:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            txt = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")
            if txt:
                yield str(txt)
            return
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data:"):
                continue
            payload_s = line[5:].strip()
            if payload_s == "[DONE]":
                break
            try:
                obj = json.loads(payload_s)
                delta = (((obj.get("choices") or [{}])[0].get("delta") or {}).get("content") or "")
                if delta:
                    yield str(delta)
            except Exception:
                continue


def _build_system_prompt() -> str:
    active_brain = STATE.get("current_model") or STATE.get("active_api_label") or "standby"
    dash = avs_kernel.build_dashboard(
        preset_name="MYOF Mini-Runtime",
        policy_profile=str(load_config().get("policy_profile") or "balanced"),
        workspace_id="default",
        workspace_mode="assistant",
        trust_tier="safe_auto",
        active_model=active_brain,
        explorer_roots=["vault_files"],
        cloud_hosts_summary=["local-only"],
        allowed_branches=["files", "search", "memory", "manager", "system"],
    )
    mems = load_memories()[-8:]
    mem_txt = "\n".join(f"- [{m['category']}] {m['fact']}" for m in mems)
    tools_list = ", ".join(f"@{k}" for k in sorted(discover_custom_tools()))
    return (
        f"You are {avs_meta.PROJECT_NAME}, a helpful local-first AI assistant running on ArVOS v{avs_meta.ARVOS_VERSION}.\n"
        f"{dash}\n"
        f"- Custom Tools: {tools_list or 'none'} (call via custom_tool('hello', 'arg'))\n"
        "- To run a tool, emit a concise Python ```workbench block using `print(toolbox.files.list())`, "
        "`print(toolbox.search.web('query'))`, `print(toolbox.search.weather('city'))`, "
        "`print(toolbox.memory.save('cat', 'fact'))`, or `print(toolbox.system.pc_info())`.\n"
        + (f"\nSaved User Memories:\n{mem_txt}\n" if mem_txt else "")
    )


def stream_chat_events(session_id: str, message: str) -> Generator[Dict[str, Any], None, None]:
    """Canonical ArVOS NDJSON event stream (`step`, `token`, `done`, `issue`) matching assistant_server.py!"""
    text = str(message or "").strip()
    if not text:
        yield {"type": "done", "reply": "Send a message, or try `@web`, `@weather`, `@files`, `@mem`, `@specs`, or `@hello`."}
        return

    # 1. Instant built-in & custom `@` / `/` tool commands (work even with ZERO model loaded!)
    low = text.lower()
    if low.startswith(("/bopit", "@bopit", "/forkit", "@forkit", "/ptero", "@ptero")):
        out = avs_kernel.format_progressive_help("bopit")
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low in ("/specs", "/specpulse", "@specs", "@pc"):
        yield {"type": "step", "text": "Reading live SpecPulse v2.0.0 telemetry..."}
        out = tool_pc_info()
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low.startswith("@web "):
        q = text[5:].strip()
        yield {"type": "step", "text": f"Searching live web for '{q[:40]}'..."}
        out = tool_web_search(q)
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low.startswith("@weather"):
        city = text[8:].strip() or "Posadas"
        yield {"type": "step", "text": f"Fetching Open-Meteo weather for '{city}'..."}
        out = tool_weather(city)
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low.startswith("@files"):
        sub = text[6:].strip()
        yield {"type": "step", "text": "Listing workspace vault_files/..."}
        out = tool_files_list(sub)
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low.startswith("@read "):
        rel = text[6:].strip()
        out = tool_files_read(rel)
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if low.startswith("@mem") or low.startswith("@remember"):
        arg = text.split(None, 1)[1].strip() if " " in text else ""
        if arg:
            out = save_memory_fact("note", arg)
        else:
            out = _MiniBackendBridge().memory_search("")
        yield {"type": "token", "text": out}
        yield {"type": "done", "reply": out}
        return
    if text.startswith("@"):
        parts = text[1:].split(None, 1)
        cmd = parts[0].lower() if parts else ""
        arg = parts[1] if len(parts) > 1 else ""
        tools = discover_custom_tools()
        entry = tools.get(cmd)
        if entry and callable(entry.get("fn")):
            yield {"type": "step", "text": f"Running custom tool @{cmd}..."}
            out = str(entry["fn"](arg))
            yield {"type": "token", "text": out}
            yield {"type": "done", "reply": out}
            return

    # 2. Pick active Brain (Local GGUF vs. Saved API/Ollama Slot based on brain_mode)
    cfg = load_config()
    bmode = str(cfg.get("brain_mode") or "hybrid")
    slot = _pick_active_api_slot()

    # Auto-load last local GGUF if local/hybrid and no API slot configured
    if STATE.get("llm") is None and bmode in ("local_only", "hybrid") and not (bmode == "hybrid" and slot):
        cands = ([cfg.get("last_loaded_model")] if cfg.get("last_loaded_model") else []) + list_local_models()
        cands = [c for c in cands if c and (MODELS_DIR / c).is_file()]
        if cands and has_llama_cpp():
            yield {"type": "step", "text": f"Loading local GGUF '{cands[0]}'..."}
            load_local_model(cands[0])

    use_api = (bmode == "smart_api" and slot is not None) or (bmode == "hybrid" and slot is not None and STATE.get("llm") is None)
    use_local = (STATE.get("llm") is not None) and not (bmode == "smart_api")

    if not use_api and not use_local:
        err_msg = (
            "No local GGUF model or API slot is active yet.\n"
            "• Click **🧠 Brain & Models** at the top of Hello WMW to load/download a GGUF model or save an Ollama / Gemini / Groq / OpenRouter key.\n"
            "• Or test built-in tools right now without a model: `@hello`, `@web python`, `@weather`, `@files`, `@mem hello`, or `@specs`."
        )
        yield {"type": "issue", "issue": {"code": "ERR_MODEL_NOT_LOADED", "title": "No Active Brain", "message": "Select a local GGUF or configure an API provider in Brain & Models.", "fix": "Open 🧠 Brain & Models"}}
        yield {"type": "done", "reply": err_msg}
        return

    # 3. Run real ArVOS conversation + up to 2 Workbench tool rounds!
    hist = STATE["sessions"].setdefault(session_id or "session_main", [])
    messages: List[Dict[str, str]] = [{"role": "system", "content": _build_system_prompt()}] + hist[-10:] + [{"role": "user", "content": text}]
    brain_lbl = slot["label"] if use_api else STATE.get("current_model", "Local GGUF")
    yield {"type": "step", "text": f"Generating via {brain_lbl}..."}

    final_reply = ""
    try:
        for rnd in range(2):
            gen = _stream_from_openai_slot(slot, messages) if use_api else _stream_from_local_gguf(messages)
            raw_round = ""
            for tok in gen:
                raw_round += tok
                if "```workbench" not in raw_round:
                    yield {"type": "token", "text": tok}

            wb_match = re.search(r"```workbench\s*\n([\s\S]*?)```", raw_round)
            if wb_match and rnd == 0:
                code_blk = wb_match.group(1).strip()
                yield {"type": "step", "text": "Running ArVOS toolbox workbench..."}
                tool_out = execute_mini_workbench(code_blk, user_prompt=text)
                messages.append({"role": "assistant", "content": raw_round})
                messages.append({"role": "user", "content": f"[ArVOS Workbench Output]\n{tool_out}\nNow give a concise final answer."})
                continue

            final_reply = avs_polish.normalize_model_output(raw_round, ai_name=avs_meta.PROJECT_NAME, is_assistant_mode=True)
            break
    except Exception as exc:
        err_s = f"Brain error ({brain_lbl}): {exc}"
        yield {"type": "issue", "issue": {"code": "ERR_BRAIN_CALL", "title": "Brain Request Failed", "message": str(exc), "fix": "Check your API key/URL or local GGUF settings."}}
        yield {"type": "done", "reply": err_s}
        return

    hist.append({"role": "user", "content": text})
    hist.append({"role": "assistant", "content": final_reply})
    STATE["sessions"][session_id or "session_main"] = hist[-24:]
    yield {"type": "done", "reply": final_reply}


# ---------------------------------------------------------------------------
# 5. STATUS, 4-LAYER HEALTH & STDLIB HTTP SERVER (EXACT AVS API CONTRACT!)
# ---------------------------------------------------------------------------
def inject_boot_token(html_path: Path) -> str:
    html = html_path.read_text(encoding="utf-8", errors="replace")
    meta_tag = f'<meta name="avs-token" content="{BOOT_TOKEN}">'
    if "</head>" in html:
        return html.replace("</head>", f"  {meta_tag}\n</head>", 1)
    return meta_tag + "\n" + html


def build_status_payload() -> Dict[str, Any]:
    mods = avs_meta.get_module_versions(ROOT_DIR)
    mods["myof_mini_runtime"] = MYOF_RUNTIME_VERSION
    cfg = load_config()
    tools = discover_custom_tools()
    slot = _pick_active_api_slot()
    return {
        "ok": True,
        "version": mods["avs_runtime"],
        "myof_mini_runtime": MYOF_RUNTIME_VERSION,
        "ui_shell": avs_meta.get_ui_shell(),
        "models": list_local_models(),
        "model_bag": avs_gallery.CURATED_LLM_MODELS,
        "current_model": STATE.get("current_model") or "",
        "loading_model": bool(STATE.get("loading_model")),
        "gpu_offload": bool(STATE.get("gpu_offload")),
        "has_llama_cpp": has_llama_cpp(),
        "brain_mode": cfg.get("brain_mode", "hybrid"),
        "active_api_label": (slot.get("label") if slot else ""),
        "api_vault": get_masked_api_vault(),
        "download": dict(STATE["download"]),
        "last_error": STATE.get("last_error", ""),
        "module_versions": mods,
        "custom_tools": [k for k, v in tools.items() if not v.get("error")],
    }


def build_layer_health() -> Dict[str, Any]:
    mods = avs_meta.get_module_versions(ROOT_DIR)
    mods["myof_mini_runtime"] = MYOF_RUNTIME_VERSION
    faults: List[str] = []

    rt_issues: List[str] = []
    rt_ok = True

    ar_issues: List[str] = []
    tools = discover_custom_tools()
    tool_errs = [k for k, v in tools.items() if v.get("error")]
    try:
        dash = avs_kernel.build_dashboard(active_model=STATE.get("current_model") or "standby")
        pol = avs_policy.PolicyEngine(profile="balanced", trust_tier="safe_auto")
        ar_ok = bool(avs_kernel.OS_NAME in dash and (getattr(pol, "profile_id", None) or getattr(pol, "profile", None) or callable(getattr(pol, "evaluate", None))))
    except Exception as exc:
        ar_ok = False
        ar_issues.append(str(exc))
    if not ar_ok:
        faults.append("arvos")

    ws_issues: List[str] = []
    sh = avs_meta.get_active_shell_info(ROOT_DIR)
    has_stock_ws = (ROOT_DIR / "ui_studio.html").is_file()
    if sh.get("is_custom") and not sh.get("entry_exists"):
        ws_issues.append(f"Custom shell '{sh['id']}' entry HTML missing")
    elif not sh.get("is_custom") and not has_stock_ws:
        ws_issues.append("ui_studio.html not hydrated")
    ws_ok = len(ws_issues) == 0
    if not ws_ok:
        faults.append("windshield")

    sp_issues: List[str] = []
    try:
        tele = normalize_telemetry_payload(avs_hw.get_live_telemetry_payload() or {})
        sp_ok = bool("<svg" in avs_specpulse_ui.SPECPULSE_V2_HTML and isinstance(tele, dict))
    except Exception as exc:
        sp_ok = False
        sp_issues.append(str(exc))
    if not sp_ok:
        faults.append("specpulse")

    return {
        "ok": len(faults) == 0,
        "verdict": "ALL_LAYERS_OK" if not faults else ("FAULT_" + "_".join(f.upper() for f in faults)),
        "fault_layers": faults,
        "banner": f"{mods['banner']} [Mini-Runtime v{MYOF_RUNTIME_VERSION}]",
        "module_versions": mods,
        "layers": {
            "runtime": {"ok": rt_ok, "version": f"mini-{MYOF_RUNTIME_VERSION}", "checks": {"has_llama_cpp": has_llama_cpp(), "local_models": len(list_local_models()), "api_slots": len(load_api_vault().get("slots") or [])}, "issues": rt_issues},
            "arvos": {"ok": ar_ok, "version": mods["arvos"], "checks": {"builtin_tools": ["files", "search", "weather", "memory", "pc_info"], "custom_tools": list(tools.keys()), "custom_tools_errors": tool_errs}, "issues": ar_issues},
            "windshield": {"ok": ws_ok, "version": mods["windshield"], "active_shell": sh, "checks": {"stock_windshield_hydrated": has_stock_ws}, "issues": ws_issues},
            "specpulse": {"ok": sp_ok, "version": mods["specpulse"], "checks": {"svg_dashboard_ok": True, "standalone_ready": True}, "issues": sp_issues},
        },
    }




def build_wmw_plug() -> Dict[str, Any]:
    tools = discover_custom_tools()
    return avs_wmw_socket.build_wmw_plug_manifest(
        ROOT_DIR,
        runtime_tier="myof_mini",
        capabilities={
            "local_gguf": True,
            "llama_cpp_installed": has_llama_cpp(),
            "hf_gallery": True,
            "byok_api": True,
            "arvos_workbench": True,
            "custom_tools": True,
            "specpulse": True,
            "world_pulse": ACTIVE_CARTRIDGES["world_eye"],
            "pc_ward": True,
            "explorer_2_0": ACTIVE_CARTRIDGES["crate_shelf"],
            "custom_modes": ACTIVE_CARTRIDGES["persona_core"],
            "persona_core": ACTIVE_CARTRIDGES["persona_core"],
            "themes": True,
            "github_ota": True,
            "stock_windshield": (ROOT_DIR / "ui_studio.html").is_file(),
        },
        custom_tools=[k for k, v in tools.items() if not v.get("error")],
        active_branches=["files", "search", "memory", "manager", "system"],
        cartridges=ACTIVE_CARTRIDGES,
        extra_meta={"myof_mini_runtime": MYOF_RUNTIME_VERSION},
    )


def list_myof_themes() -> Dict[str, Any]:
    themes = list(avs_wmw_socket.STOCK_MINI_THEMES)
    cdir = ROOT_DIR / "custom_themes"
    if cdir.is_dir():
        for jf in sorted(cdir.rglob("theme.json")):
            if jf.parent.name.startswith("_"):
                continue
            try:
                obj = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(obj, dict) and obj.get("id") and isinstance(obj.get("colors"), dict):
                    themes.append({"id": str(obj["id"]), "name": str(obj.get("name") or obj["id"]), "icon": str(obj.get("icon") or "🎨"), "colors": obj["colors"]})
            except Exception:
                pass
    return {"ok": True, "themes": themes, "token_contract": avs_wmw_socket.CANONICAL_THEME_TOKENS}


def check_fork_github_ota() -> Dict[str, Any]:
    """Checks the fork's configured GITHUB_REPO (or UPSTREAM_RUNTIME_REPO) manifest.json cleanly."""
    slug = avs_meta.get_github_repo()
    up_slug = avs_meta.get_upstream_runtime_repo()
    if slug.startswith("YourHandle/"):
        return {
            "ok": True,
            "configured": False,
            "repo": slug,
            "upstream_repo": up_slug,
            "summary": "Placeholder GITHUB_REPO ('YourHandle/My-Fieldkit-Fork'). Edit fieldkit/project_meta.py to connect your own GitHub repo!",
        }
    url = f"https://raw.githubusercontent.com/{slug}/main/manifest.json?t={int(time.time())}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"MYOF-MiniRuntime/{MYOF_RUNTIME_VERSION}"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            remote_m = json.loads(resp.read().decode("utf-8"))
        r_ver = str(remote_m.get("version") or "unknown")
        r_files = remote_m.get("files") or {}
        changed = []
        for rel, exp_h in r_files.items():
            fp = ROOT_DIR / rel
            if not fp.is_file() or hashlib.sha256(fp.read_bytes()).hexdigest() != exp_h:
                changed.append(rel)
        return {
            "ok": True,
            "configured": True,
            "repo": slug,
            "upstream_repo": up_slug,
            "remote_version": r_ver,
            "changed_count": len(changed),
            "changed_files": changed[:20],
            "update_available": len(changed) > 0,
            "summary": f"{slug}@{r_ver}: {len(changed)} file(s) differ from local." if changed else f"{slug}@{r_ver}: Up to date!",
        }
    except Exception as exc:
        return {"ok": False, "configured": True, "repo": slug, "upstream_repo": up_slug, "error": str(exc), "summary": f"Could not reach {slug}/main/manifest.json ({exc})."}


def _resolve_root_html() -> Tuple[int, str]:
    sh = avs_meta.get_ui_shell()
    if sh != "windshield":
        idx = (ROOT_DIR / "custom_ui" / sh / "index.html").resolve()
        croot = (ROOT_DIR / "custom_ui").resolve()
        if croot in idx.parents and idx.is_file():
            return 200, inject_boot_token(idx)
    if (ROOT_DIR / "ui_studio.html").is_file():
        return 200, inject_boot_token(ROOT_DIR / "ui_studio.html")
    return 200, f"<h2>{avs_meta.format_runtime_banner(ROOT_DIR)}</h2><p>Visit <a href='/specpulse'>/specpulse</a>.</p>"


def _resolve_custom_ui_asset(rel_path: str) -> Optional[Tuple[bytes, str]]:
    clean = str(rel_path or "").replace("\\", "/").lstrip("/")
    if not clean or ".." in clean or ":" in clean:
        return None
    croot = (ROOT_DIR / "custom_ui").resolve()
    target = (croot / clean).resolve()
    if croot not in target.parents or not target.is_file():
        return None
    ext = target.suffix.lower()
    ctype = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}.get(ext, "application/octet-stream")
    return target.read_bytes(), ctype


def serve_stdlib(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    class _MiniHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:  # noqa: A002
            return

        def _send(self, raw: bytes, ctype: str, code: int = 200) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _json(self, obj: Any, code: int = 200) -> None:
            self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", code)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)
            if path == "/":
                code, html = _resolve_root_html()
                self._send(html.encode("utf-8"), "text/html; charset=utf-8", code)
            elif path == "/windshield":
                if (ROOT_DIR / "ui_studio.html").is_file():
                    self._send(inject_boot_token(ROOT_DIR / "ui_studio.html").encode("utf-8"), "text/html; charset=utf-8", 200)
                else:
                    self._json({"ok": False, "error": "Stock Windshield not hydrated (run `python myof_manager.py --hydrate-avs` to install it)."}, 404)
            elif path.startswith("/custom_ui/"):
                asset = _resolve_custom_ui_asset(path[len("/custom_ui/"):])
                if asset:
                    self._send(asset[0], asset[1], 200)
                else:
                    self._json({"ok": False, "error": "Asset not found"}, 404)
            elif path == "/api/auth/token":
                self._json({"ok": True, "token": BOOT_TOKEN, "version": avs_meta.FIELDKIT_RUNTIME_VERSION})
            elif path == "/status":
                self._json(build_status_payload())
            elif path == "/api/system/layer_health":
                self._json(build_layer_health())
            elif path == "/api/wmw/plug":
                self._json(build_wmw_plug())
            elif path == "/api/themes":
                self._json(list_myof_themes())
            elif path == "/api/policy/profiles":
                self._json({"ok": True, "profiles": ["chill", "balanced", "fortress"], "active": load_config().get("policy_profile", "balanced")})
            elif path == "/api/presets":
                self._json({"ok": True, "presets": [{"id": "myof_default", "name": "MYOF Balanced Starter", "policy_profile": "balanced", "branches": ["files", "search", "memory", "manager", "system"]}]})
            elif path == "/api/ota/check":
                self._json(check_fork_github_ota())
            elif path == "/api/modes":
                self._json(list_myof_modes())
            elif path == "/api/persona/status":
                if not ACTIVE_CARTRIDGES["persona_core"] or avs_persona_core is None:
                    self._json({"ok": False, "cartridge_enabled": False, "error": "PersonaCore cartridge disabled."}, 404)
                else:
                    _cfg_p = load_config()
                    self._json(avs_persona_core.build_persona_status(ROOT_DIR, active_mode=str(_cfg_p.get("workspace_mode") or "assistant"), vibe_enabled=bool(_cfg_p.get("vibe_state_enabled", False)), memories=load_memories()))
            elif path == "/api/vram/preflight":
                _m_q = (qs.get("model") or [""])[0]
                _sz_q = (qs.get("size_gb") or [""])[0]
                self._json(preflight_myof_model(_m_q, model_size_gb=float(_sz_q) if _sz_q else None))
            elif path == "/api/cloud_files/roots":
                if not ACTIVE_CARTRIDGES["crate_shelf"] or avs_cloud_files is None:
                    self._json({"ok": False, "error": "CrateShelf Explorer cartridge disabled."}, 404)
                else:
                    _c_cfg = {"vault_cloud": {"enabled": True, "computer_wide_explorer": False, "custom_roots": []}}
                    self._json({"ok": True, "roots": avs_cloud_files.get_cloud_roots(ROOT_DIR, _c_cfg, is_local_client=True)})
            elif path == "/api/cloud_files/list":
                if not ACTIVE_CARTRIDGES["crate_shelf"] or avs_cloud_files is None:
                    self._json({"ok": False, "error": "CrateShelf Explorer cartridge disabled."}, 404)
                else:
                    _c_cfg = {"vault_cloud": {"enabled": True, "computer_wide_explorer": False, "custom_roots": []}}
                    self._json(avs_cloud_files.list_directory(ROOT_DIR, _c_cfg, root_id=(qs.get("root_id") or ["vault_files"])[0], rel_path=(qs.get("path") or [""])[0], search=(qs.get("search") or [""])[0], is_local_client=True))
            elif path == "/api/custom_tools":
                self._json({"ok": True, "plugins": {k: {kk: vv for kk, vv in v.items() if kk != "fn"} for k, v in discover_custom_tools().items()}})
            elif path == "/api/hf/gallery":
                self._json({"ok": True, "llm_models": avs_gallery.CURATED_LLM_MODELS, "specialist_models": avs_gallery.CURATED_SPECIALIST_MODELS, "installed_media": avs_gallery.scan_installed_media_models(ROOT_DIR)})
            elif path == "/api/hf/search":
                q = (qs.get("q") or [""])[0]
                cat = (qs.get("category") or ["llm"])[0]
                self._json(avs_gallery.search_huggingface_hub(query=q, category=cat, limit=15))
            elif path == "/worldeye":
                if not ACTIVE_CARTRIDGES["world_eye"] or avs_world_eye_ui is None:
                    self._json({"ok": False, "error": "World Eye cartridge is disabled in fieldkit/project_meta.py (CARTRIDGES)."}, 404)
                else:
                    self._send(avs_world_eye_ui.WORLD_EYE_V2_HTML.encode("utf-8"), "text/html; charset=utf-8", 200)
            elif path == "/api/world/layers":
                if not WORLD_EYE or not avs_world_eye_ui:
                    self._json({"ok": False, "error": "World Eye cartridge disabled."}, 404)
                else:
                    self._json({"ok": True, "version": avs_world_eye_ui.WORLD_EYE_VERSION, "offline": False, "layers": WORLD_EYE.list_layers(), "credits": WORLD_EYE.list_credits()})
            elif path == "/api/world/search":
                self._json(WORLD_EYE.search_global((qs.get("q") or [""])[0]) if WORLD_EYE else {"ok": False, "error": "World Eye cartridge disabled."}, 200 if WORLD_EYE else 404)
            elif path.startswith("/api/world/flight/"):
                self._json(WORLD_EYE.enrich_flight(urllib.parse.unquote(path[len("/api/world/flight/"):]), callsign=(qs.get("callsign") or [""])[0]) if WORLD_EYE else {"ok": False, "error": "World Eye cartridge disabled."}, 200 if WORLD_EYE else 404)
            elif path.startswith("/api/world/feed/"):
                if not WORLD_EYE:
                    self._json({"ok": False, "error": "World Eye cartridge disabled."}, 404)
                else:
                    _ly = path[len("/api/world/feed/"):].strip("/")
                    _qlat = (qs.get("lat") or [""])[0]; _qlon = (qs.get("lon") or [""])[0]
                    self._json(WORLD_EYE.fetch_layer(_ly, lat=float(_qlat) if _qlat else None, lon=float(_qlon) if _qlon else None, radius_km=float((qs.get("radius_km") or ["250"])[0] or 250), query=(qs.get("query") or [""])[0], limit=int((qs.get("limit") or ["40"])[0] or 40), force_refresh=(qs.get("force_refresh") or ["0"])[0] in ("1", "true")))
            elif path == "/specpulse":
                self._send(avs_specpulse_ui.SPECPULSE_V2_HTML.encode("utf-8"), "text/html; charset=utf-8", 200)
            elif path == "/api/specpulse/specs":
                self._json(avs_hw.get_cached_static_specs())
            elif path == "/api/specpulse/telemetry":
                self._json(normalize_telemetry_payload(avs_hw.get_live_telemetry_payload() or {}))
            elif path == "/api/specpulse/gpu_diag":
                self._json(default_gpu_diag())
            elif path == "/api/specpulse/ward":
                _wsz = (qs.get("size_gb") or [""])[0]
                self._json(avs_specpulse_ui.check_pc_ward(
                    model_name=(qs.get("model") or [""])[0],
                    model_size_gb=float(_wsz) if _wsz else None,
                    n_ctx=int((qs.get("n_ctx") or [str(load_config().get("n_ctx") or 4096)])[0] or 4096),
                    kv_quant=(qs.get("kv_quant") or ["fp16"])[0],
                    disk_dir=MODELS_DIR,
                ))
            elif path == "/api/specpulse/benchmark/status":
                self._json(avs_hw.get_benchmark_status())
            else:
                self._json({"ok": False, "error": f"Not found: {path}"}, 404)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            # CSRF / Cross-Origin guard: browser POSTs with Origin/Sec-Fetch-Site must carry valid X-Fieldkit-Token
            if self.headers.get("Origin") or self.headers.get("Sec-Fetch-Site"):
                tok = (self.headers.get("X-Fieldkit-Token") or "").strip()
                if not secrets.compare_digest(tok, BOOT_TOKEN):
                    self._json({"ok": False, "error": "Missing or invalid X-Fieldkit-Token (reload tab)."}, 403)
                    return
            clen = int(self.headers.get("Content-Length") or "0")
            raw_body = self.rfile.read(min(clen, 1024 * 1024)) if clen > 0 else b"{}"
            try:
                payload = json.loads(raw_body.decode("utf-8", errors="replace")) if raw_body else {}
            except Exception:
                payload = {}

            if path == "/chat_stream":
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                sid = str(payload.get("session_id") or "session_main")
                msg = str(payload.get("message") or "")
                for ev in stream_chat_events(sid, msg):
                    self.wfile.write((json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
                    self.wfile.flush()
            elif path == "/v1/chat/completions":
                msgs = payload.get("messages") or []
                last_u = next((str(m.get("content") or "") for m in reversed(msgs) if isinstance(m, dict) and m.get("role") == "user"), "")
                final_txt = ""
                for ev in stream_chat_events("openai_v1", last_u):
                    if ev.get("type") == "done":
                        final_txt = str(ev.get("reply") or "")
                self._json({"id": "myof-chat", "object": "chat.completion", "choices": [{"index": 0, "message": {"role": "assistant", "content": final_txt}, "finish_reason": "stop"}]})
            elif path == "/select_model":
                fn = str(payload.get("filename") or "").strip()
                if fn and not STATE["loading_model"]:
                    threading.Thread(target=load_local_model, args=(fn,), daemon=True).start()
                    self._json({"ok": True, "loading": True, "filename": fn})
                else:
                    self._json({"ok": False, "error": "Provide a GGUF filename from models/."})
            elif path == "/unload_model":
                unload_local_model()
                self._json({"ok": True})
            elif path == "/download_model":
                self._json(start_hf_gguf_download(str(payload.get("repo_id") or ""), str(payload.get("filename") or "")))
            elif path == "/brain/mode":
                mode = str(payload.get("brain_mode") or "hybrid").strip()
                if mode not in ("local_only", "smart_api", "hybrid"):
                    mode = "hybrid"
                cfg = load_config()
                cfg["brain_mode"] = mode
                save_config(cfg)
                if mode == "smart_api":
                    unload_local_model()
                self._json({"ok": True, "brain_mode": mode})
            elif path == "/api_vault/slot/save":
                self._json(save_api_slot(payload))
            elif path == "/api/specpulse/benchmark/start":
                self._json(avs_hw.start_benchmark(temp_dir=BENCH_TMP))
            elif path == "/api/cloud_files/save_text":
                if not ACTIVE_CARTRIDGES["crate_shelf"] or avs_cloud_files is None:
                    self._json({"ok": False, "error": "CrateShelf Explorer cartridge disabled."}, 404)
                else:
                    _c_cfg = {"vault_cloud": {"enabled": True, "computer_wide_explorer": False, "custom_roots": []}}
                    self._json(avs_cloud_files.save_text_file(ROOT_DIR, _c_cfg, str(payload.get("root_id") or "vault_files"), str(payload.get("rel_path") or ""), str(payload.get("content") or ""), is_local_client=True))
            elif path == "/api/persona/mode":
                if not ACTIVE_CARTRIDGES["persona_core"] or avs_persona_core is None:
                    self._json({"ok": False, "error": "PersonaCore cartridge disabled."}, 404)
                else:
                    _cfg_p = load_config()
                    if payload.get("mode"):
                        _cfg_p["workspace_mode"] = str(payload["mode"]).strip().lower()
                    if "vibe_enabled" in payload:
                        _cfg_p["vibe_state_enabled"] = bool(payload["vibe_enabled"])
                    save_config(_cfg_p)
                    self._json(avs_persona_core.build_persona_status(ROOT_DIR, active_mode=str(_cfg_p.get("workspace_mode") or "assistant"), vibe_enabled=bool(_cfg_p.get("vibe_state_enabled", False)), memories=load_memories()))
            elif path == "/api/persona/vibe/reset":
                if not ACTIVE_CARTRIDGES["persona_core"] or avs_persona_core is None:
                    self._json({"ok": False, "error": "PersonaCore cartridge disabled."}, 404)
                else:
                    self._json({"ok": True, "vibe": avs_persona_core.reset_vibe_snapshot(ROOT_DIR)})
            elif path == "/api/ota/update":
                import myof_manager as _mm_ota
                self._json(_mm_ota.update_from_own_fork_repo())
            else:
                self._json({"ok": False, "error": f"Unknown POST path: {path}"}, 404)

    return ThreadingHTTPServer((host, int(port)), _MiniHandler)


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="MYOF Mini-Runtime (Local GGUF + BYOK + ArVOS Tools + SpecPulse)")
    ap.add_argument("--host", default=os.environ.get("AVS_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("AVS_PORT", "8000")))
    args = ap.parse_args()
    srv = serve_stdlib(host=args.host, port=args.port)
    actual_port = srv.server_address[1]
    print(f"[BOOT] {avs_meta.format_runtime_banner(ROOT_DIR)} | Mini-Runtime v{MYOF_RUNTIME_VERSION} | http://{args.host}:{actual_port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
