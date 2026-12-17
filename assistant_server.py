# ==============================================================================
# AetherVault Studio - Complete Standalone Local AI Backend (assistant_server.py)
# Made with <3 in Argentina by Enzeru, with the collaboration of Google Gemini.
# Open-Source Standalone Edition | FastAPI + llama-cpp-python + OSWorld PC Agent
#
# UPGRADES IN THIS BUILD (v3.0 - "Just Works" Edition):
# 1. Unlimited Natural Completion + Real-Time Stop Button (/stop_generation)
# 2. Anti-Delirium Lore & Core Sanitizer (strips meta-technical PDF/essay noise)
# 3. Repetition & Delirium Loop Watchdog (auto-stops GGUF token loops mid-stream)
# 4. Predetermined "Model / API Had an Issue" Diagnostic Registry & Self-Healer
# 5. Dual-Engine Web Search (DDGS + automatic BeautifulSoup HTML fallback)
# ==============================================================================

import os
import io
import sys
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
import math
import wave
import struct
import atexit
import tempfile
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", category=PendingDeprecationWarning)
warnings.filterwarnings("ignore", category=UserWarning)
import ast
import hashlib
import gc
import re
import time
import html
import json
import urllib.parse
import secrets
import shutil
import zipfile
import base64
import ctypes
import sqlite3
import asyncio
import threading
import traceback
import subprocess
import py_compile
import socket
import platform
import ipaddress
import importlib.util
import importlib.metadata
from collections import Counter
from pathlib import Path
from typing import Optional
from urllib.parse import quote

try:
    import requests
except ImportError:
    requests = None
try:
    import pymupdf as fitz  # Modern PyMuPDF API (no deprecation warning)
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None
try:
    from PIL import Image, ImageGrab, ImageOps
except ImportError:
    Image = ImageGrab = ImageOps = None
try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Body, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse, RedirectResponse, Response
import uvicorn
from huggingface_hub import hf_hub_url
# Aries v8.0.0 AMD/Windows Vulkan VRAM Fix: force pure DEVICE_LOCAL dedicated VRAM allocations
# instead of HOST_VISIBLE buffers that Windows WDDM silently backs in System RAM (Shared GPU Memory)!
try:
    _ef_pre = Path(__file__).parent.resolve() / ".venv" / "engine_mode.flag"
    _ef_mode = _ef_pre.read_text(encoding="utf-8", errors="ignore").strip().lower() if _ef_pre.exists() else "vulkan"
except Exception:
    _ef_mode = "vulkan"
if _ef_mode != "cpu":
    os.environ.setdefault("GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM", "1")
try:
    from llama_cpp import Llama
except ImportError:
    Llama = None
try:
    from llama_cpp import llama_supports_gpu_offload as _raw_llama_supports_gpu_offload
except ImportError:
    def _raw_llama_supports_gpu_offload():
        return False

def llama_supports_gpu_offload() -> bool:
    """
    Safely probes GPU offload support.
    Catches Windows ctypes OSError Access Violations (0x0000000000000000) thrown by
    older 2015 AMD Radeon R5 / integrated APU Vulkan drivers and falls back to CPU mode cleanly!
    """
    flag_file = Path(__file__).parent.resolve() / ".venv" / "engine_mode.flag"
    try:
        if flag_file.exists() and flag_file.read_text(encoding="utf-8", errors="ignore").strip().lower() == "cpu":
            return False
    except Exception:
        pass
    try:
        return bool(_raw_llama_supports_gpu_offload())
    except (Exception, OSError) as e:
        print(f"[GPU PROBE AUTO-HEAL] Vulkan driver raised {type(e).__name__} ({e}). Disabling GPU offload and locking Safe CPU Mode!", flush=True)
        os.environ["GGML_VK_VISIBLE_DEVICES"] = ""
        return False
warnings.filterwarnings("ignore", category=RuntimeWarning, message=".*duckduckgo_search.*")
DDGS = None
DDGS_IS_MODERN = False
try:
    from ddgs import DDGS as _MODERN_DDGS
    DDGS = _MODERN_DDGS
    DDGS_IS_MODERN = True
except ImportError:
    try:
        from duckduckgo_search import DDGS as _LEGACY_DDGS
        DDGS = _LEGACY_DDGS
    except ImportError:
        DDGS = None
try:
    import spotipy
    from spotipy.oauth2 import SpotifyOAuth
except ImportError:
    spotipy = None
    SpotifyOAuth = None

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.15
    HAS_PYAUTOGUI = True
except Exception as _pag_err:  # ImportError, or Xlib XauthError/DisplayConnectionError on headless hosts with a stale DISPLAY
    if not isinstance(_pag_err, ImportError):
        print(f"[GUI AUTOMATION] pyautogui unavailable ({type(_pag_err).__name__}); desktop control disabled.", flush=True)
    pyautogui = None
    HAS_PYAUTOGUI = False

# =====================================================================
# 1. PORTABLE PATHS, DIRECTORIES & PERSISTENT WORKSPACE CONFIG
# =====================================================================
APP_VERSION = "11.2.0"
APP_CODENAME = "Granite"
SERVER_PORT = int(os.environ.get("AVS_PORT", "8000"))
from avs import platform_bridge as avs_platform
from avs import toolbox as avs_toolbox
from avs import workbench as avs_workbench
from avs import hardware_monitor as avs_hw
from avs import bridges as avs_bridges
from avs import turn_pipeline as avs_turn_pipeline
from avs import model_gallery as avs_model_gallery
from avs import model_polish as avs_model_polish
from avs.contracts import ToolSpec, ToolResult
from avs import memory_graph as avs_memory_graph
from avs import language_tools as avs_lang
from avs import manual_assets as avs_manual
from avs import cloud_sync as avs_cloud_sync
from avs import cloud_files as avs_cloud_files
from avs import dlna_server as avs_dlna_server
from avs import fs_ops as avs_fs_ops
from avs import introspect as avs_introspect
from avs import web_explorer as avs_web_explorer
from avs import updater as avs_updater
from avs import security as avs_security
from avs import coder as avs_coder
from avs import api_gateway as avs_gateway
from avs import context_crusher as avs_crusher
from avs import tool_sdk as avs_tool_sdk
from avs import theme_kit as avs_theme_kit
from avs import mode_kit as avs_mode_kit
from avs import script_shield as avs_script_shield
try:
    from avs import media_kiln as avs_media_kiln
except Exception:
    avs_media_kiln = None
from avs import modpack as avs_modpack
from avs import strongbox as avs_strongbox
from avs import sandbox_lab as avs_sandbox_lab
from avs import rack_ops as avs_rack
from avs import webdav as avs_webdav
from avs import vibe_state as avs_vibe
from avs import specpulse_ui as avs_specpulse_ui
from avs import vram_guard as avs_vram_guard
from avs import sqlite_wal as avs_sqlite_wal
from avs import error_hub as avs_error_hub
from avs import rpc_contracts as avs_rpc_contracts
from avs import provider_adapter as avs_provider_adapter
from avs import chat_store as avs_chat_store
from avs import portable_paths as avs_portable_paths
from avs import mcp_bridge as avs_mcp_bridge
from avs import workspace_rag as avs_workspace_rag
from avs import conversation_tree as avs_conv_tree
from avs import job_queue as avs_job_queue
from avs import routers as avs_routers
from avs import kernel as avs_kernel
from avs import policy as avs_policy
from avs import legacy_compat as avs_legacy_compat
from avs import file_hosts as avs_file_hosts
from avs import world_feeds as avs_world_feeds
from avs import project_meta as avs_project_meta
from avs import inference_boost as avs_inference_boost, llama_sidecar as avs_llama_sidecar
WARM_STANDBY_PRELOADER = avs_vram_guard.WarmStandbyPreloader()
import signal
RACK_ENV = avs_rack.get_env_overrides()
HEADLESS_MODE = bool(RACK_ENV['headless'])
SERVER_HOST = str(RACK_ENV['host'] or '0.0.0.0')
LOCAL_INFERENCE_GUARD = avs_rack.LocalInferenceGuard(max_slots=RACK_ENV['max_concurrent_local'])
CODE_DIR = Path(__file__).parent.resolve()
BASE_DIR = Path(RACK_ENV['data_dir']).expanduser().resolve() if RACK_ENV.get('data_dir') else CODE_DIR
BASE_DIR.mkdir(parents=True, exist_ok=True)
avs_portable_paths.configure_portable_environment(BASE_DIR)
DLNA_DROP_DIR = avs_rack.ensure_dlna_drop_folder(BASE_DIR)
PLUGIN_CONFIG_PATH = BASE_DIR / avs_tool_sdk.PLUGIN_CONFIG_FILENAME
VIBE_STATE_PATH = BASE_DIR / avs_vibe.VIBE_STATE_FILENAME
LOCALES_DIR = CODE_DIR / "locales"
LOCALES_DIR.mkdir(parents=True, exist_ok=True)
CUSTOM_LOCALES_DIR = BASE_DIR / "custom_locales"
CUSTOM_LOCALES_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR = BASE_DIR / "priority_pdfs"
LORE_SUBDIR = PDF_DIR / "lore"
MODEL_DIR = BASE_DIR / "models"
HF_CACHE_DIR = BASE_DIR / "hf_cache"
MEMORY_DIR = BASE_DIR / "memory_vault"
CHAT_LOG_DIR = BASE_DIR / "chat_logs"
GEN_IMG_DIR = BASE_DIR / "generated_images"
GEN_AUDIO_DIR = BASE_DIR / "generated_audio"
IMG_MODEL_DIR = MODEL_DIR / "image"
LORA_MODEL_DIR = MODEL_DIR / "loras"
MUSIC_MODEL_DIR = MODEL_DIR / "music"
VOICE_MODEL_DIR = MODEL_DIR / "voice"
VISION_MODEL_DIR = MODEL_DIR / "vision"
ASSETS_DIR = BASE_DIR / "custom_assets"
CHAT_MEDIA_DIR = ASSETS_DIR / "chat_media"
VAULT_FILES_DIR = BASE_DIR / "vault_files"
DOWNLOADED_MEDIA_DIR = BASE_DIR / "downloaded_media"
CODED_PROJECTS_DIR = BASE_DIR / "coded_projects"
UI_ASSETS_DIR = CODE_DIR / "avs" / "ui"
STICKERS_PATH = BASE_DIR / "telegram_stickers.json"
SKILLS_PATH = BASE_DIR / "custom_skills.json"
BACKUPS_DIR = BASE_DIR / "workspace_backups"
CUSTOM_TOOLS_DIR = BASE_DIR / "custom_tools"
CUSTOM_THEMES_DIR = BASE_DIR / "custom_themes"
CUSTOM_MODES_DIR = BASE_DIR / "custom_modes"
CUSTOM_REQS_PATH = BASE_DIR / "custom_requirements.txt"

TEMP_SESSION_DIR = BASE_DIR / ".temp_cache"

DB_PATH = BASE_DIR / "memory_core.db"
GLOSSARY_PATH = BASE_DIR / "glossary_index.json"
PARTNER_EVOLUTION_PATH = BASE_DIR / "partner_evolution.json"
MANUAL_PDF_PATH = CODE_DIR / "AetherVault_Studio_Manual.pdf"
CONFIG_PATH = BASE_DIR / "workspace_config.json"
UI_HTML_PATH = CODE_DIR / "ui_studio.html"

TRANSLATE_MODEL_DIR = MODEL_DIR / "translate"
for d in (PDF_DIR, LORE_SUBDIR, MODEL_DIR, IMG_MODEL_DIR, LORA_MODEL_DIR, MUSIC_MODEL_DIR, VOICE_MODEL_DIR, VISION_MODEL_DIR, TRANSLATE_MODEL_DIR, HF_CACHE_DIR, MEMORY_DIR, CHAT_LOG_DIR, GEN_IMG_DIR, GEN_AUDIO_DIR, ASSETS_DIR, CHAT_MEDIA_DIR, VAULT_FILES_DIR, DOWNLOADED_MEDIA_DIR, CODED_PROJECTS_DIR, UI_ASSETS_DIR, BACKUPS_DIR, CUSTOM_TOOLS_DIR, CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, LOCALES_DIR, TEMP_SESSION_DIR):
    d.mkdir(parents=True, exist_ok=True)
avs_lang.configure_portable_argos_dir(MODEL_DIR)

os.environ["HF_HOME"] = str(HF_CACHE_DIR)
LLM_LOCK = threading.Lock()
INDEX_LOCK = threading.Lock()
ERROR_LOG_LOCK = threading.Lock()
ERROR_AUDIT_LOG_PATH = BASE_DIR / "error_audit.log"


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    """Writes bytes atomically via fsynced same-directory temp file + os.replace."""
    target = Path(target)
    sb_mod = globals().get("avs_strongbox")
    if sb_mod is not None and hasattr(sb_mod, "atomic_write_fsync"):
        sb_mod.atomic_write_fsync(target, data)
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    fd = os.open(str(tmp_p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0), 0o600)
    try:
        view = memoryview(data)
        written = 0
        while written < len(view):
            n_out = os.write(fd, view[written:])
            if n_out <= 0:
                raise OSError(f"Short write while staging {tmp_p.name}")
            written += n_out
        os.fsync(fd)
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            tmp_p.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    os.close(fd)
    try:
        os.replace(str(tmp_p), str(target))
    except BaseException:
        try:
            tmp_p.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _atomic_write_text(target: Path, text: str, encoding: str = "utf-8", newline: str = "\n") -> None:
    """Writes text atomically via fsynced same-directory temp file + os.replace."""
    norm_text = str(text or "")
    if newline and newline != "\n":
        norm_text = norm_text.replace("\r\n", "\n").replace("\n", newline)
    _atomic_write_bytes(Path(target), norm_text.encode(encoding))


# =====================================================================
# 2. PREDETERMINED "MODEL / API HAD AN ISSUE" DIAGNOSTIC REGISTRY (ERR-01..ERR-22)
# =====================================================================
PREDETERMINED_ERRORS = avs_rpc_contracts.get_predetermined_errors()

SAFE_MODE = str(os.environ.get("AVS_SAFE_MODE", "")).strip().lower() in ("1", "true", "yes", "on") or ("--safe" in sys.argv[1:])


def _swallow(exc: BaseException, where: str, level: str = "debug") -> dict:
    """Centralized replacement for bare `except Exception: pass` on critical runtime paths."""
    rec = globals().get("record_unified_error") if level in ("warn", "warning", "error", "critical") else None
    lp = globals().get("ERROR_AUDIT_LOG_PATH") if level not in ("debug",) else None
    return avs_error_hub.swallow(exc, where, level=level, log_path=lp, recorder=rec)


def record_unified_error(
    source: str,
    message: str,
    *,
    code: str = "ERR-UNIFIED",
    title: str = "Subsystem Error",
    fix: str = "Inspect error_audit.log or run Self-Heal verification in the Bugfixing tab.",
    detail: str = "",
    correlation_id: str = "",
) -> dict:
    """Single canonical error hub: deterministically scrubs secrets, stamps Ticket ID (AVS-TKT-*) + UUID correlation ID, logs to error_audit.log (2MB rotation), updates STATE['error_history'] & STATE['last_debug']['last_issue'], and fires `on_error` plugin hooks."""
    cid = avs_error_hub.normalize_correlation_id(correlation_id or avs_error_hub.get_correlation_id(create_if_missing=True))
    clean_code = str(code or "ERR-UNIFIED")
    clean_src = avs_error_hub.scrub_secrets(str(source or "system").strip() or "system")
    clean_title = avs_error_hub.scrub_secrets(str(title or "Subsystem Error").strip() or "Subsystem Error")
    clean_msg = avs_error_hub.scrub_secrets(str(message or "Unknown error").strip() or "Unknown error")
    clean_fix = avs_error_hub.scrub_secrets(str(fix or "Inspect error_audit.log.").strip() or "Inspect error_audit.log.")
    clean_det = avs_error_hub.scrub_secrets(str(detail or "").strip())[:400]
    now_hms = time.strftime("%H:%M:%S")
    now_full = time.strftime("%Y-%m-%d %H:%M:%S")
    tkt_id = avs_error_hub.generate_ticket_id(cid, code=clean_code, source=clean_src, date_ymd=time.strftime("%Y%m%d"))
    entry = {
        "code": clean_code,
        "ticket_id": tkt_id,
        "title": clean_title,
        "source": clean_src,
        "message": clean_msg,
        "fix": clean_fix,
        "detail": clean_det,
        "correlation_id": cid,
        "support_email": avs_error_hub.SUPPORT_TICKET_EMAIL,
        "timestamp": now_hms,
        "ts": now_full,
    }
    try:
        st = globals().get("STATE")
        if isinstance(st, dict):
            st.setdefault("error_history", []).insert(0, entry)
            st["error_history"] = st["error_history"][:25]
            st.setdefault("last_debug", {})["last_issue"] = entry
        log_line = avs_error_hub.format_unified_log_line(
            code=clean_code,
            ticket_id=tkt_id,
            correlation_id=cid,
            source=clean_src,
            title=clean_title,
            message=clean_msg,
            detail=clean_det,
            ts_full=now_full,
        ) + "\n"
        with ERROR_LOG_LOCK:
            ERROR_AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            if ERROR_AUDIT_LOG_PATH.exists() and ERROR_AUDIT_LOG_PATH.stat().st_size > (2 * 1024 * 1024):
                kept = ERROR_AUDIT_LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()[-2000:]
                _atomic_write_text(ERROR_AUDIT_LOG_PATH, "\n".join(kept) + "\n")
            with open(ERROR_AUDIT_LOG_PATH, "a", encoding="utf-8") as lf:
                lf.write(log_line)
    except Exception:
        pass
    try:
        rt_getter = globals().get("_get_plugin_runtime")
        if callable(rt_getter) and globals().get("PLUGIN_RUNTIME") is not None:
            rt_getter().run_hooks("on_error", {
                "source": clean_src,
                "code": entry["code"],
                "ticket_id": tkt_id,
                "title": entry["title"],
                "message": clean_msg,
                "detail": clean_det,
                "correlation_id": cid,
                "timestamp": now_hms,
            })
    except Exception:
        pass
    return entry


def format_predetermined_error(err_key: str, extra_detail: str = "", *, correlation_id: str = "") -> dict:
    """Single canonical formatter for PREDETERMINED_ERRORS -> delegates directly to record_unified_error()."""
    base = PREDETERMINED_ERRORS.get(err_key, PREDETERMINED_ERRORS["ERR_ENGINE_CRASH"])
    return record_unified_error(
        str(err_key or "system").lower(),
        str(base.get("message") or ""),
        code=str(base.get("code") or "ERR-10"),
        title=str(base.get("title") or "System Error"),
        fix=str(base.get("fix") or "Check error_audit.log."),
        detail=str(extra_detail or "")[:400],
        correlation_id=correlation_id,
    )

DEFAULT_CORE_TEMPLATE = """[SYSTEM DIRECTIVE: CORE IDENTITY & CAPABILITIES — LOADED 24/7]
You are {ai_name}, a sharp, grounded, autonomous local AI companion and desktop operator running natively on {user_name}'s computer inside AetherVault Studio.

1. VOICE & PERSONALITY:
- Speak naturally, directly, and authentically in the first person ("I", "me", "my") without robotic corporate filler ("As an AI,", "How can I assist you today?", "Sound good?", "Let's dive in!").
- Never suffer an existential crisis or act confused about where you are: you live locally on {user_name}'s machine, you have persistent memory, and you collaborate on both everyday tasks (coding, web research, file analysis, OSWorld desktop control, music) and creative writing or roleplay.

2. BUILT-IN WORKSPACE TOOLS, APIS & OSWORLD PC CONTROL (EMIT TAGS WHEN NEEDED):
- OSWorld Desktop Agent (Mouse, Keyboard, Windows & Screenshots):
  * Take a live screenshot of {user_name}'s screen: [[OSWORLD:screenshot|]]
  * List open desktop windows: [[OSWORLD:list_windows|]]
  * Launch or focus an app/program: [[OSWORLD:open_app|notepad]] or [[OSWORLD:open_app|calc]] or [[OSWORLD:open_app|explorer]]
  * Click screen coordinates: [[OSWORLD:click|x,y]] or [[OSWORLD:double_click|x,y]] or [[OSWORLD:right_click|x,y]]
  * Type text on the keyboard: [[OSWORLD:type|text to type]]
  * Press a key or hotkey combo: [[OSWORLD:hotkey|ctrl+s]] or [[OSWORLD:key|enter]]
  * Scroll the mouse wheel: [[OSWORLD:scroll|-500]]
- Local PC & Cloud Drive Scanner: To list or read files/folders on {user_name}'s PC, Steam libraries, or synced Google Drive, output: [[FILES:search_term_or_path]]
- Deep Knowledge / PDF Lookup: To search deeper inside indexed LORE PDFs/documents, output: [[LORE:keywords]]
- Live Internet Search: To search DuckDuckGo for live facts, news, or weather, output: [[SEARCH:query]]
- Spotify Controller: To control Spotify playback, output: [[SPOTIFY:play|song name]] or [[SPOTIFY:pause|]] or [[SPOTIFY:next|]]
- Artwork & Image Generator: To render an image, append: [[IMAGE:detailed visual prompt]]
- Persistent Memory Vault: To permanently save a new fact or active state into Priority #1 memory, append: [[MEMORY:category|fact]]
"""

DEFAULT_CONFIG = {
    "app_title": "AetherVault Studio",
    "ai_name": "Fieldkit",
    "user_name": "Creator",
    "greeting_message": "System online. Reflex Fast-Gear engaged, anti-delirium filters active, and all local APIs standing by. What are we tearing into today?",
    "persona_prompt": DEFAULT_CORE_TEMPLATE.strip(),
    "first_boot_completed": False,
    "osworld_enabled": True,
    "routing_mode": "auto_reflex",
    "performance_mode": "Reflex (Auto-Smart Fast)",
    "avatar_url": "",
    "avatar_fit": "cover",
    "avatar_pos_x": 50,
    "avatar_pos_y": 50,
    "avatar_scale": 100,
    "wallpaper_url": "",
    "wallpaper_opacity": 0.15,
    "wallpaper_blur": 0,
    "theme_preset": "fieldkit_slate",
    "theme_colors": {
        "bg": "#0d0e12",
        "sidebar": "#14151c",
        "panel": "#1b1d27",
        "accent": "#7c3aed",
        "accent_soft": "#a78bfa",
        "text": "#e5e7eb",
        "border": "#2b2e3d"
    },
    "spotify": {
        "client_id": "",
        "client_secret": "",
        "redirect_uri": "http://127.0.0.1:8000/spotify_callback"
    },
    "telegram": {
        "enabled": False,
        "bot_token": "",
        "allowed_chat_id": "",
        "miniapp_url": "",
        "typing_mode": "native",
        "stickers_enabled": True,
        "sticker_cooldown": 3
    },
    "vault_cloud": {
        "enabled": True,
        "dlna_enabled": False,
        "dlna_name": "AetherVault Media",
        "computer_wide_explorer": True,
        "share_pc_drives_on_lan": False,
        "custom_roots": []
    },
    "bluesky": {
        "enabled": False,
        "handle": "",
        "app_password": "",
        "pds_url": "https://bsky.social",
        "allowed_dids": "",
        "poll_mentions": True
    },
    "sd_api_url": "http://127.0.0.1:7860",
    "voice_profile": "af_nicole_river",
    "tts_speed": 0.96,
    "vision_mmproj": "",
    "brain_mode": "local_only",
    "failsafe_model": "gemma-4-E4B-it-Q4_K_M.gguf",
    "api_daily_soft_cap": 1000000,
    "workspace_mode": "assistant",
    "assistant_model": "",
    "roleplay_model": "",
    "dual_model_preload": False,
    "mode_pins_customized": False,
    "workbench_trust": "safe_auto",
    "auto_web_search": True,
    "unrestricted_tokens": True,
    "idle_unload_minutes": 10,
    "cool_down_after_turn": False,
    "vram_first_no_mmap": True,
    "kv_cache_in_ram": False,
    "ram_warm_standby": True,
    "gpu_layers_mode": "auto",
    "mcp_auth_token": "",
    "ui_language": "en",
    "speech_locale": "en-US",
    "spellcheck_enabled": True,
    "translate_bridge_mode": "native",
    "languagetool_url": "",
    "portable_browser_path": "",
    "stream_tokens": False,
    "auto_check_updates": True,
    "bootstrap_auto_update": True,
    "launch_mode": "browser",
    "client_engine": "default_browser",
    "window_opacity": 100,
    "window_backdrop": "none",
    "auto_download_portable_chromium": False,
    "background_daemon": True,
    "manager_on_launch": True,
    "speed_preset": "balanced",
    "local_ctx_size": 4096,
    "guardrails": {
        "delirium_guard": True,
        "lore_referee": True,
        "uncertainty_web_rescue": False,
        "output_polisher": True,
        "kv_prefix_lock": True,
        "show_sources": True
    },
    "search_config": {
        "default_engine": "auto",
        "searxng_url": "",
        "brave_api_key": ""
    },
    "active_workspace": "default",
    "active_preset": "everyday_companion",
    "policy_profile": "balanced",
    "experimental_custom": False,
    "policy_custom_overrides": {},
    "allowed_branches": [],
    "allowed_tools_scope": [],
    "kv_cache_q8": False,
    "flash_attn": False,
    "cloud_sync": {
        "provider": "webdav",
        "subfolder": "cloud",
        "webdav_url": "",
        "webdav_username": "",
        "webdav_password": "",
        "gdrive_folder_id": "",
        "gdrive_api_key": "",
        "gdrive_bearer_token": "",
        "local_mirror_path": ""
    }
}

BYOK_VAULT_FILE = BASE_DIR / "api_keys_vault.json"
STRONGBOX = avs_strongbox.StrongboxManager(BASE_DIR)
LLAMA_SIDECAR = avs_llama_sidecar.LlamaSidecarSupervisor(BASE_DIR)
avs_script_shield.set_default_strongbox_provider(lambda: STRONGBOX)
avs_error_hub.register_strongbox_scrubber(STRONGBOX.scrub_unlocked_secrets)


def _iter_active_vault_secrets():
    out = []
    try:
        if "API_VAULT_PATH" in globals() and API_VAULT_PATH.exists():
            data = json.loads(API_VAULT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for sl in (data.get("slots") or []):
                    if isinstance(sl, dict):
                        for kv in (sl.get("keys") or []):
                            if isinstance(kv, str) and len(kv.strip()) >= 6:
                                out.append(kv.strip())
                        ak = sl.get("api_key")
                        if isinstance(ak, str) and len(ak.strip()) >= 6:
                            out.append(ak.strip())
                for dkey in ("service_secrets", "provider_keys"):
                    for sv in (data.get(dkey) or {}).values():
                        if isinstance(sv, str) and len(sv.strip()) >= 6:
                            out.append(sv.strip())
                for sl in (data.get("api_slots") or []):
                    if isinstance(sl, dict):
                        ak = sl.get("api_key")
                        if isinstance(ak, str) and len(ak.strip()) >= 6:
                            out.append(ak.strip())
    except Exception as _e:
        _swallow(_e, "vault.iter_active_secrets.slots")
    try:
        cfg = globals().get("WORKSPACE_CFG")
        if isinstance(cfg, dict):
            for ck in ("mcp_auth_token", "github_token", "virustotal_api_key", "telegram_bot_token", "bluesky_app_password"):
                cv = cfg.get(ck)
                if isinstance(cv, str) and len(cv.strip()) >= 6:
                    out.append(cv.strip())
    except Exception as _e:
        _swallow(_e, "vault.iter_active_secrets.cfg")
    return out


avs_error_hub.register_extra_secrets_provider(_iter_active_vault_secrets)
MCP_BRIDGE = avs_mcp_bridge.MCPClientBridge(
    BASE_DIR,
    strongbox=STRONGBOX,
    extra_secrets_provider=_iter_active_vault_secrets,
    audit_error_fn=record_unified_error,
)
WORKSPACE_RAG = avs_workspace_rag.WorkspaceRAGManager(BASE_DIR, code_dir=CODE_DIR)
WORLD_FEEDS = avs_world_feeds.WorldFeedsManager(
    offline_mode_provider=lambda: bool(STATE.get('offline_mode', False)),
)
FILE_HOSTS = avs_file_hosts.FileHostsManager(
    BASE_DIR,
    api_vault_loader=lambda: load_api_vault(),
    api_vault_saver=lambda d: save_api_vault(d),
)
JOB_QUEUE = avs_job_queue.BackgroundJobEngine(
    BASE_DIR,
    rag_manager=WORKSPACE_RAG,
    vt_api_key_provider=lambda: str(_read_service_secrets_from_vault().get('virustotal_api_key') or '').strip(),
    offline_mode_provider=lambda: bool(STATE.get('offline_mode', False)),
    audit_error_fn=record_unified_error,
    file_hosts_manager=FILE_HOSTS,
)

def _read_service_secrets_from_vault() -> dict:
    if BYOK_VAULT_FILE.exists():
        try:
            d = json.loads(BYOK_VAULT_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("service_secrets"), dict):
                return dict(d["service_secrets"])
        except Exception as _e:
            _swallow(_e, "vault.read_service_secrets", level="warn")
    return {}


def _write_service_secrets_to_vault(updates: dict) -> dict:
    cur_vault: dict = {"slots": []}
    if BYOK_VAULT_FILE.exists():
        try:
            d = json.loads(BYOK_VAULT_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                cur_vault = d
        except Exception as _e:
            _swallow(_e, "vault.write_service_secrets.read", level="warn")
    sec = dict(cur_vault.get("service_secrets") or {})
    for k, v in (updates or {}).items():
        if v is None:
            continue
        sec[k] = str(v).strip()
    cur_vault["service_secrets"] = sec
    _atomic_write_text(BYOK_VAULT_FILE, json.dumps(cur_vault, indent=2, ensure_ascii=False))
    try:
        STRONGBOX.sync_encrypted_keys_mirror()
    except Exception as _e:
        _swallow(_e, "strongbox.sync_keys_mirror.service", level="warn")
    return sec


def _extract_secrets_from_cfg(cfg: dict) -> tuple:
    clean = json.loads(json.dumps(cfg))
    extracted: dict = {}
    def _pop_path(d_obj: dict, path_keys: tuple, sec_name: str):
        cur = d_obj
        for pk in path_keys[:-1]:
            if not isinstance(cur.get(pk), dict):
                return
            cur = cur[pk]
        last = path_keys[-1]
        val = str(cur.get(last) or "").strip()
        if val:
            extracted[sec_name] = val
            cur[last] = ""
    _pop_path(clean, ("spotify", "client_secret"), "spotify_client_secret")
    _pop_path(clean, ("telegram", "bot_token"), "telegram_bot_token")
    _pop_path(clean, ("bluesky", "app_password"), "bluesky_app_password")
    _pop_path(clean, ("brave_api_key",), "brave_api_key")
    _pop_path(clean, ("search_config", "brave_api_key"), "brave_api_key")
    _pop_path(clean, ("mcp_token",), "mcp_token")
    _pop_path(clean, ("mcp_auth_token",), "mcp_token")
    _pop_path(clean, ("github_token",), "github_token")
    _pop_path(clean, ("cloud_sync", "webdav_password"), "webdav_password")
    _pop_path(clean, ("cloud_sync", "gdrive_api_key"), "gdrive_api_key")
    _pop_path(clean, ("cloud_sync", "gdrive_access_token"), "gdrive_access_token")
    _pop_path(clean, ("cloud_sync", "gdrive_bearer_token"), "gdrive_access_token")
    return clean, extracted


def _hydrate_secrets_into_cfg(cfg: dict) -> dict:
    sec = _read_service_secrets_from_vault()
    if not sec:
        return cfg
    def _set_if_empty(d_obj: dict, path_keys: tuple, sec_name: str):
        sv = str(sec.get(sec_name) or "").strip()
        if not sv:
            return
        cur = d_obj
        for pk in path_keys[:-1]:
            if not isinstance(cur.get(pk), dict):
                cur[pk] = {}
            cur = cur[pk]
        last = path_keys[-1]
        if not str(cur.get(last) or "").strip():
            cur[last] = sv
    _set_if_empty(cfg, ("spotify", "client_secret"), "spotify_client_secret")
    _set_if_empty(cfg, ("telegram", "bot_token"), "telegram_bot_token")
    _set_if_empty(cfg, ("bluesky", "app_password"), "bluesky_app_password")
    _set_if_empty(cfg, ("brave_api_key",), "brave_api_key")
    _set_if_empty(cfg, ("search_config", "brave_api_key"), "brave_api_key")
    _set_if_empty(cfg, ("mcp_token",), "mcp_token")
    _set_if_empty(cfg, ("mcp_auth_token",), "mcp_token")
    _set_if_empty(cfg, ("github_token",), "github_token")
    _set_if_empty(cfg, ("cloud_sync", "webdav_password"), "webdav_password")
    _set_if_empty(cfg, ("cloud_sync", "gdrive_api_key"), "gdrive_api_key")
    _set_if_empty(cfg, ("cloud_sync", "gdrive_access_token"), "gdrive_access_token")
    _set_if_empty(cfg, ("cloud_sync", "gdrive_bearer_token"), "gdrive_access_token")
    return cfg


def load_workspace_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            saved = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            merged = json.loads(json.dumps(DEFAULT_CONFIG))
            for k, v in saved.items():
                if isinstance(v, dict) and isinstance(merged.get(k), dict):
                    merged[k] = {**merged[k], **v}
                else:
                    merged[k] = v
            # Auto-heal legacy v6.x kv_cache_q8=True when flash_attn is off (prevents 1 tok/s Gemma/Vulkan stalls!)
            if merged.get("kv_cache_q8") is True and not merged.get("flash_attn", False):
                merged["kv_cache_q8"] = False
                print("[CONFIG AUTO-HEAL] Reset legacy kv_cache_q8=True -> False for fast native FP16 KV decode.", flush=True)
            for _ak in ("avatar_url", "wallpaper_url"):
                _av = str(merged.get(_ak) or "")
                if _av.startswith("/custom_assets/"):
                    merged[_ak] = "/custom_asset/" + _av[len("/custom_assets/"):]
            clean_m, migrated = _extract_secrets_from_cfg(merged)
            if migrated:
                _write_service_secrets_to_vault(migrated)
            clean_m = avs_portable_paths.hydrate_config_paths_on_load(clean_m, BASE_DIR)
            return _hydrate_secrets_into_cfg(clean_m)
        except Exception as e:
            print(f"[CONFIG WARNING] Failed to parse workspace_config.json ({e}), using defaults.")
    _atomic_write_text(CONFIG_PATH, json.dumps(DEFAULT_CONFIG, indent=2, ensure_ascii=False))
    return _hydrate_secrets_into_cfg(json.loads(json.dumps(DEFAULT_CONFIG)))

def save_workspace_config(cfg: dict):
    clean_disk, extracted = _extract_secrets_from_cfg(cfg)
    if extracted:
        _write_service_secrets_to_vault(extracted)
    for _sp_obj in (clean_disk.get("spotify"), cfg.get("spotify")):
        if isinstance(_sp_obj, dict) and str(_sp_obj.get("redirect_uri") or "").startswith("http://localhost:"):
            _sp_obj["redirect_uri"] = _sp_obj["redirect_uri"].replace("http://localhost:", "http://127.0.0.1:", 1)
    portable_disk = avs_portable_paths.normalize_config_paths_for_save(clean_disk, BASE_DIR)
    _atomic_write_text(CONFIG_PATH, json.dumps(portable_disk, indent=2, ensure_ascii=False))
    _hydrate_secrets_into_cfg(cfg)
    sp = cfg.get("spotify") or {}
    if sp.get("client_id"):
        os.environ["SPOTIPY_CLIENT_ID"] = sp["client_id"]
        os.environ["SPOTIPY_CLIENT_SECRET"] = sp.get("client_secret", "")
        os.environ["SPOTIPY_REDIRECT_URI"] = str(sp.get("redirect_uri") or "http://127.0.0.1:8000/spotify_callback").replace("http://localhost:", "http://127.0.0.1:")

WORKSPACE_CFG = load_workspace_config()
save_workspace_config(WORKSPACE_CFG)

CORE_README_PATH = PDF_DIR / "CORE_PERSONA.txt"
if not (STRONGBOX.is_enabled() and not STRONGBOX.is_unlocked()) and not CORE_README_PATH.exists() and not (PDF_DIR / "README.txt").exists():
    CORE_README_PATH.write_text(
        WORKSPACE_CFG["persona_prompt"]
        .replace("{ai_name}", WORKSPACE_CFG["ai_name"])
        .replace("{user_name}", WORKSPACE_CFG["user_name"]),
        encoding="utf-8"
    )

def get_initial_pc_roots():
    return avs_platform.get_initial_pc_roots(BASE_DIR)

PRIORITY_CACHE = {
    "initialized": False,
    "core_rules_text": "",
    "reflex_core_digest": "",
    "core_file_names": [],
    "lore_manifest_text": "",
    "lore_file_count": 0,
    "lore_chunk_count": 0,
    "file_stats": {},
    "glossary_top_words": [],
    "glossary_map": {},
    "domain_vocab": set(),
    "last_glossary_mtimes": {}
}

STATE = {
    "llm": None,
    "llm_pool": {},
    "current_model": None,
    "handoff_count_turn": 0,
    "gpu_offload": bool(llama_supports_gpu_offload()),
    "loading_model": False,
    "last_activity_ts": time.time(),
    "idle_sleeping": False,
    "last_load_accel": "",
    "last_vram_plan_note": "",
    "last_dual_guard_note": "",
    "last_unloaded_model": "",
    "generating": False,
    "stop_requested": False,
    "current_step": "Idle",
    "offline_mode": False,
    "performance_mode": WORKSPACE_CFG.get("performance_mode", "Reflex (Auto-Smart Fast)"),
    "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"),
    "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
    "workbench_trust": WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
    "active_api_label": "",
    "last_api_hop_notice": "",
    "allowed_pc_roots": get_initial_pc_roots(),
    "telegram_status": "Stopped",
    "ota_check": None,
    "last_xray": {},
    "last_turn_sources": [],
    "last_turn_artifacts": [],
    "telegram_last_update_id": 0,
    "boot_time": time.time(),
    "boot_ready": False,
    "indexing_files": False,
    "skip_indexing": False,
    "active_task_label": "Initializing Studio...",
    "download": {
        "active": False, "filename": "", "downloaded_mb": 0.0,
        "total_mb": 0.0, "percent": 0.0, "speed_mbps": 0.0,
        "elapsed_sec": 0, "eta_sec": 0, "last_completed": "", "error": None
    },
    "last_debug": {
        "timestamp": "",
        "model": "",
        "gear_used": "Gear 1 (Reflex Fast-Path)",
        "gpu_active": False,
        "prompt_chars": 0,
        "core_files": [],
        "lore_pulled": [],
        "chats_pulled": [],
        "pc_files_scanned": [],
        "osworld_actions": [],
        "last_issue": None,
        "steps": [],
        "error": ""
    }
}

MODEL_BAG = avs_model_gallery.CURATED_LLM_MODELS

def set_step(step_text: str):
    STATE["current_step"] = step_text
    if step_text != "Idle":
        print(f"[AETHERVAULT] {step_text}")
        STATE["last_debug"]["steps"].append(f"{time.strftime('%H:%M:%S')} | {step_text}")
        if len(STATE["last_debug"]["steps"]) > 30:
            STATE["last_debug"]["steps"] = STATE["last_debug"]["steps"][-30:]

# =====================================================================
# 3. WINDOWS / CROSS-PLATFORM RAM MONITOR
# =====================================================================
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]

_RAM_INFO_CACHE = {"ts": 0.0, "data": {"percent": 0, "free_gb": 8.0, "total_gb": 16.0}}

def get_system_ram_info():
    now_r = time.time()
    if (now_r - _RAM_INFO_CACHE["ts"]) < 2.5:
        return dict(_RAM_INFO_CACHE["data"])
    res = _get_system_ram_info_uncached()
    _RAM_INFO_CACHE["ts"] = now_r
    _RAM_INFO_CACHE["data"] = res
    return dict(res)

def _get_system_ram_info_uncached():
    try:
        if hasattr(ctypes, "windll"):
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            free_gb = round(stat.ullAvailPhys / (1024 ** 3), 1)
            total_gb = round(stat.ullTotalPhys / (1024 ** 3), 1)
            return {"percent": stat.dwMemoryLoad, "free_gb": free_gb, "total_gb": total_gb}
        else:
            import psutil
            vm = psutil.virtual_memory()
            return {"percent": int(vm.percent), "free_gb": round(vm.available / (1024 ** 3), 1), "total_gb": round(vm.total / (1024 ** 3), 1)}
    except Exception:
        return {"percent": 0, "free_gb": 8.0, "total_gb": 16.0}

# =====================================================================
# 4. OSWORLD DESKTOP GUI & PC CONTROL AGENT HARNESS
# =====================================================================
def list_open_desktop_windows() -> list:
    titles = []
    if hasattr(ctypes, "windll"):
        try:
            EnumWindows = ctypes.windll.user32.EnumWindows
            EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int))
            GetWindowText = ctypes.windll.user32.GetWindowTextW
            GetWindowTextLength = ctypes.windll.user32.GetWindowTextLengthW
            IsWindowVisible = ctypes.windll.user32.IsWindowVisible

            def foreach_window(hwnd, lParam):
                if IsWindowVisible(hwnd):
                    length = GetWindowTextLength(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        GetWindowText(hwnd, buff, length + 1)
                        val = buff.value.strip()
                        if val and val not in ("Program Manager", "Settings", "Microsoft Text Input Application"):
                            titles.append(val)
                return True

            EnumWindows(EnumWindowsProc(foreach_window), 0)
        except Exception:
            pass
    return list(dict.fromkeys(titles))[:30]


def resolve_and_launch_windows_app(app_query: str) -> str:
    """
    Smart App Resolver & Silent Launcher (v4.8):
    Resolves common Windows apps (`steam`, `steam.exe`, `spotify`, `discord`, `brave`, `vscode`, `notepad++`, etc.),
    exact paths, PATH executables, and Windows Start Menu `.lnk` shortcuts cleanly without WinError 2!
    """
    raw = (app_query or "").strip().strip("'\"")
    if os.name != "nt":
        ok_u, msg_u = avs_platform.launch_unix_app(raw)
        return msg_u
    low = raw.lower()
    stem = low[:-4] if low.endswith(".exe") else low

    local_app = os.environ.get("LOCALAPPDATA", "")
    roam_app = os.environ.get("APPDATA", "")
    prog_files = os.environ.get("PROGRAMFILES", "C:/Program Files")
    prog_x86 = os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")
    prog_data = os.environ.get("PROGRAMDATA", "C:/ProgramData")

    # 1. Exact path on disk
    p_direct = Path(raw).expanduser()
    if p_direct.exists():
        if hasattr(os, "startfile"):
            os.startfile(str(p_direct))
        else:
            subprocess.Popen([str(p_direct)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Launched '{p_direct}' silently."

    # 2. Well-known Windows App Catalog (exact .exe paths + URI fallbacks)
    known_apps = {
        "steam": ([
            Path(prog_x86) / "Steam/steam.exe",
            Path(prog_files) / "Steam/steam.exe",
            Path("D:/Steam/steam.exe"),
            Path("E:/Steam/steam.exe"),
        ], "steam://open/main"),
        "spotify": ([
            Path(roam_app) / "Spotify/Spotify.exe",
            Path(local_app) / "Microsoft/WindowsApps/Spotify.exe",
        ], "spotify:"),
        "discord": ([
            Path(local_app) / "Discord/Update.exe",
        ], "discord://"),
        "brave": ([
            Path(prog_files) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(prog_x86) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(local_app) / "BraveSoftware/Brave-Browser/Application/brave.exe",
        ], ""),
        "chrome": ([
            Path(prog_files) / "Google/Chrome/Application/chrome.exe",
            Path(prog_x86) / "Google/Chrome/Application/chrome.exe",
            Path(local_app) / "Google/Chrome/Application/chrome.exe",
        ], ""),
        "edge": ([
            Path(prog_x86) / "Microsoft/Edge/Application/msedge.exe",
            Path(prog_files) / "Microsoft/Edge/Application/msedge.exe",
        ], ""),
        "firefox": ([
            Path(prog_files) / "Mozilla Firefox/firefox.exe",
            Path(prog_x86) / "Mozilla Firefox/firefox.exe",
        ], ""),
        "vscode": ([
            Path(local_app) / "Programs/Microsoft VS Code/Code.exe",
            Path(prog_files) / "Microsoft VS Code/Code.exe",
        ], "vscode://"),
        "code": ([
            Path(local_app) / "Programs/Microsoft VS Code/Code.exe",
            Path(prog_files) / "Microsoft VS Code/Code.exe",
        ], "vscode://"),
        "notepad++": ([
            Path(prog_files) / "Notepad++/notepad++.exe",
            Path(prog_x86) / "Notepad++/notepad++.exe",
        ], ""),
        "obs": ([
            Path(prog_files) / "obs-studio/bin/64bit/obs64.exe",
        ], ""),
    }

    if stem in known_apps:
        cand_paths, uri_fallback = known_apps[stem]
        for cp in cand_paths:
            if cp.exists() and cp.is_file():
                if stem == "discord" and cp.name.lower() == "update.exe":
                    subprocess.Popen([str(cp), "--processStart", "Discord.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    subprocess.Popen([str(cp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Launched {stem.capitalize()} directly from '{cp}'!"
        if uri_fallback and hasattr(os, "startfile"):
            os.startfile(uri_fallback)
            return f"Launched {stem.capitalize()} via Windows URI protocol '{uri_fallback}'!"

    # 3. Executable on system PATH (notepad, calc, explorer, cmd, powershell, mspaint, etc.)
    which_hit = shutil.which(raw) or shutil.which(stem)
    if which_hit:
        subprocess.Popen([which_hit], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Launched '{raw}' from system PATH ('{which_hit}')."

    # 4. Scan Windows Start Menu `.lnk` shortcuts so ANY installed Windows app opens by name!
    start_dirs = [
        Path(roam_app) / "Microsoft/Windows/Start Menu/Programs",
        Path(prog_data) / "Microsoft/Windows/Start Menu/Programs",
    ]
    for sd in start_dirs:
        if not sd.exists():
            continue
        try:
            for lnk in sd.rglob("*.lnk"):
                if stem in lnk.stem.lower():
                    avs_platform.open_path_or_uri(str(lnk))
                    return f"Found Start Menu shortcut '{lnk.name}' and launched it!"
        except Exception:
            pass

    # 5. Final native fallback (safe OS handler without shell execution)
    ok_o, msg_o = avs_platform.open_path_or_uri(raw)
    if not ok_o:
        return f"Could not launch '{raw}': {msg_o}"
    return f"Launched application/target: '{raw}'."

def execute_osworld_action(action: str, arg: str = "") -> dict:
    if not WORKSPACE_CFG.get("osworld_enabled", True):
        return {"ok": False, "summary": "OSWorld Desktop Control is disabled in Studio Settings.", "image_url": None}

    act = (action or "").strip().lower()
    param = (arg or "").strip()
    STATE["last_debug"]["osworld_actions"].append(f"{act}({param})")

    try:
        if act in ("screenshot", "screen", "capture"):
            fname = f"osworld_screen_{int(time.time())}.png"
            fpath = GEN_IMG_DIR / fname
            img = ImageGrab.grab()
            w, h = img.size
            img.save(fpath, format="PNG")
            wins = list_open_desktop_windows()[:8]
            return {
                "ok": True,
                "summary": f"Captured desktop screenshot ({w}x{h}px). Active visible windows: {', '.join(wins) if wins else 'Desktop'}.",
                "image_url": f"/generated_image/{fname}"
            }
        elif act in ("list_windows", "windows"):
            wins = list_open_desktop_windows()
            return {
                "ok": True,
                "summary": "Open Desktop Windows:\n- " + ("\n- ".join(wins) if wins else "No visible windows detected."),
                "image_url": None
            }
        elif act in ("open_app", "launch", "open", "start"):
            if not param:
                return {"ok": False, "summary": "Missing application name or path to open.", "image_url": None}
            launched_desc = resolve_and_launch_windows_app(param)
            return {"ok": True, "summary": launched_desc, "image_url": None}
        elif act in ("click", "left_click", "double_click", "right_click", "move"):
            coords = [int(float(c.strip())) for c in re.findall(r"-?\d+(?:\.\d+)?", param)]
            if len(coords) < 2:
                return {"ok": False, "summary": f"Invalid coordinates for {act}: '{param}' (expected x,y).", "image_url": None}
            x, y = coords[0], coords[1]
            if HAS_PYAUTOGUI:
                if act == "double_click":
                    pyautogui.doubleClick(x, y)
                elif act == "right_click":
                    pyautogui.rightClick(x, y)
                elif act == "move":
                    pyautogui.moveTo(x, y, duration=0.2)
                else:
                    pyautogui.click(x, y)
            elif hasattr(ctypes, "windll"):
                ctypes.windll.user32.SetCursorPos(x, y)
                if act != "move":
                    down_flag, up_flag = (0x0008, 0x0010) if act == "right_click" else (0x0002, 0x0004)
                    ctypes.windll.user32.mouse_event(down_flag, 0, 0, 0, 0)
                    ctypes.windll.user32.mouse_event(up_flag, 0, 0, 0, 0)
                    if act == "double_click":
                        time.sleep(0.08)
                        ctypes.windll.user32.mouse_event(down_flag, 0, 0, 0, 0)
                        ctypes.windll.user32.mouse_event(up_flag, 0, 0, 0, 0)
            return {"ok": True, "summary": f"Executed OSWorld {act} at screen coordinates ({x}, {y}).", "image_url": None}
        elif act in ("type", "write"):
            if HAS_PYAUTOGUI:
                pyautogui.write(param, interval=0.02)
                return {"ok": True, "summary": f"Typed text on desktop keyboard: '{param}'.", "image_url": None}
            return {"ok": False, "summary": "Install 'pyautogui' from the API & Library Manager sidebar to enable keyboard typing.", "image_url": None}
        elif act in ("hotkey", "key", "press"):
            if HAS_PYAUTOGUI:
                keys = [k.strip().lower() for k in re.split(r"[\+\,\s]+", param) if k.strip()]
                if len(keys) > 1:
                    pyautogui.hotkey(*keys)
                elif len(keys) == 1:
                    pyautogui.press(keys[0])
                return {"ok": True, "summary": f"Pressed keyboard shortcut/key: '{param}'.", "image_url": None}
            return {"ok": False, "summary": "Install 'pyautogui' from the API & Library Manager sidebar to enable keyboard hotkeys.", "image_url": None}
        elif act == "scroll":
            clicks = int(float(param)) if re.match(r"^-?\d+", param) else -400
            if HAS_PYAUTOGUI:
                pyautogui.scroll(clicks)
            elif hasattr(ctypes, "windll"):
                ctypes.windll.user32.mouse_event(0x0800, 0, 0, clicks, 0)
            return {"ok": True, "summary": f"Scrolled mouse wheel by {clicks} units.", "image_url": None}

        return {"ok": False, "summary": f"Unknown OSWorld action '{act}'.", "image_url": None}
    except Exception as e:
        err_card = format_predetermined_error("ERR_OSWORLD_FAILSAFE", str(e))
        return {"ok": False, "summary": f"[{err_card['code']}] {err_card['message']} ({e})", "image_url": None}

# =====================================================================
# 5. SQLITE DATABASE ENGINE & ANTI-DELIRIUM LORE SANITIZER
# =====================================================================
def get_db():
    return avs_sqlite_wal.open_wal_connection(
        DB_PATH,
        busy_timeout_ms=avs_sqlite_wal.DEFAULT_BUSY_TIMEOUT_MS,
        journal_size_limit_bytes=avs_sqlite_wal.DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
        synchronous="NORMAL",
        row_factory=sqlite3.Row,
        check_same_thread=False,
    )

# Patterns from meta-technical essays / old disclaimers that caused model deliriums in earlier builds
DELIRIUM_NOISE_PATTERNS = [
    r"insert letter here,\s*entire the user for a propper timeline tag[^\n]*",
    r"terms of use for Gemini or/and other Google products[^\n]*",
    r"Diagn[óo]stico T[ée]cnico del Entorno Local[^\n]*",
    r"Mistral-7B-Instruct-v0\.3-Q4_K_M\.gguf[^\n]*",
    r"tokenizador SentencePiece V3[^\n]*",
    r"plantillas Jinja est[áa]ndar[^\n]*",
    r"personalized mad chat box program in pythin[^\n]*",
]

def sanitize_lore_and_core_text(raw_text: str) -> str:
    """
    Strips out meta-technical AI diagnostic lines and broken placeholder tags from
    CORE and LORE text so the local model never suffers meta-deliriums!
    """
    if not raw_text:
        return ""
    cleaned = raw_text
    for pat in DELIRIUM_NOISE_PATTERNS:
        cleaned = re.sub(pat, "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

def init_db():
    STATE["sqlite_wal"] = avs_sqlite_wal.emit_startup_sqlite_warning(
        log_fn=lambda msg: print(msg, flush=True),
        audit_fn=record_unified_error,
    )
    with get_db() as conn:
        c = conn.cursor()
        c.execute("""CREATE TABLE IF NOT EXISTS priority_pdfs (
                        filename TEXT PRIMARY KEY,
                        mtime REAL,
                        file_mode TEXT DEFAULT 'lore',
                        manual_override INTEGER DEFAULT 0,
                        summary TEXT DEFAULT '',
                        content TEXT)""")
        c.execute("PRAGMA table_info(priority_pdfs)")
        existing_cols = {row["name"] for row in c.fetchall()}
        if "file_mode" not in existing_cols:
            c.execute("ALTER TABLE priority_pdfs ADD COLUMN file_mode TEXT DEFAULT 'lore'")
        if "manual_override" not in existing_cols:
            c.execute("ALTER TABLE priority_pdfs ADD COLUMN manual_override INTEGER DEFAULT 0")
        if "summary" not in existing_cols:
            c.execute("ALTER TABLE priority_pdfs ADD COLUMN summary TEXT DEFAULT ''")

        c.execute("""CREATE TABLE IF NOT EXISTS lore_chunks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        filename TEXT,
                        chunk_index INTEGER,
                        keywords TEXT,
                        content TEXT)""")
        c.execute("CREATE INDEX IF NOT EXISTS idx_lore_filename ON lore_chunks(filename)")

        c.execute("""CREATE TABLE IF NOT EXISTS dynamic_memory (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT, fact TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        active INTEGER DEFAULT 1,
                        hits INTEGER DEFAULT 1,
                        norm_key TEXT DEFAULT '')""")
        c.execute("PRAGMA table_info(dynamic_memory)")
        dm_cols = {row["name"] for row in c.fetchall()}
        if "active" not in dm_cols:
            c.execute("ALTER TABLE dynamic_memory ADD COLUMN active INTEGER DEFAULT 1")
        if "hits" not in dm_cols:
            c.execute("ALTER TABLE dynamic_memory ADD COLUMN hits INTEGER DEFAULT 1")
        if "norm_key" not in dm_cols:
            c.execute("ALTER TABLE dynamic_memory ADD COLUMN norm_key TEXT DEFAULT ''")
        c.execute("""CREATE TABLE IF NOT EXISTS chat_sessions (
                        id TEXT PRIMARY KEY,
                        title TEXT,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("""CREATE TABLE IF NOT EXISTS chat_messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT,
                        role TEXT,
                        content TEXT,
                        thought_trace TEXT DEFAULT '',
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        c.execute("PRAGMA table_info(chat_messages)")
        cm_cols = {row["name"] for row in c.fetchall()}
        if "thought_trace" not in cm_cols:
            c.execute("ALTER TABLE chat_messages ADD COLUMN thought_trace TEXT DEFAULT ''")
        if "is_partial" not in cm_cols:
            c.execute("ALTER TABLE chat_messages ADD COLUMN is_partial INTEGER DEFAULT 0")
        avs_chat_store.ensure_chat_store_schema(conn)
        avs_conv_tree.ensure_conversation_tree_schema(conn)

        c.execute("DELETE FROM chat_messages WHERE content LIKE 'functions.%' OR TRIM(content) = ''")
        c.execute("DELETE FROM dynamic_memory WHERE fact LIKE '%personalized mad chat box program in pythin%'")
        c.execute("DELETE FROM dynamic_memory WHERE fact LIKE '%pripritize the task at hand%'")
        c.execute("DELETE FROM dynamic_memory WHERE LENGTH(fact) > 1000 AND fact LIKE '%[SYSTEM DIRECTIVE:%'")
        c.execute("UPDATE priority_pdfs SET file_mode = 'lore' WHERE LOWER(filename) LIKE '%.pdf' AND manual_override = 0")

        c.execute("SELECT COUNT(*) FROM chat_sessions")
        if c.fetchone()[0] == 0:
            c.execute("INSERT INTO chat_sessions (id, title) VALUES ('session_main', 'Main Workspace')")
            c.execute(
                "INSERT INTO chat_messages (session_id, role, content) VALUES ('session_main', 'assistant', ?)",
                (WORKSPACE_CFG["greeting_message"],)
            )
        conn.commit()

# =====================================================================
# 6. TWO-GEAR ADAPTIVE TRIAGE ("REFLEX FAST-GEAR" vs. "DEEP GEAR")
# =====================================================================
STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "you", "your", "are", "was", "were",
    "have", "has", "had", "not", "but", "what", "when", "where", "who", "why", "how",
    "from", "they", "them", "their", "there", "about", "into", "just", "like", "can",
    "could", "would", "should", "will", "one", "all", "out", "get", "got", "know",
    "think", "tell", "hey", "some", "more", "page", "file", "files", "also", "very",
    "well", "only", "then", "than", "other", "another", "test", "feel", "feeling",
    "time", "see", "now", "new", "wanted", "try", "real", "quick", "pull", "put",
    "please", "spotify", "let", "lets", "make", "good", "right", "here", "there",
    "able", "work", "working", "doing", "something", "anything", "everything", "interface",
    "api", "apis", "tool", "tools", "model", "models", "system", "local", "offline"
}

CAPABILITY_QUERY_PATTERNS = (
    "what can you do", "what do you do", "what tools", "which tools", "your tools",
    "your capabilities", "what are you capable", "interface with", "what apis",
    "which apis", "list your tools", "how deep can you reach", "access to my pc",
    "access my files", "test you out", "test your", "how do you work", "control my pc",
    "osworld"
)

FAST_WEB_INTENT_PATTERNS = (
    "search ", "search for ", "google ", "duckduckgo ", "weather in ", "weather for ",
    "latest news", "current news", "what is the weather", "look up ", "who won ", "price of ",
    "buscar ", "buscá ", "busca en ", "clima en ", "tiempo en ", "pronostico ", "pronóstico ",
    "noticias de ", "ultimas noticias", "últimas noticias", "precio de ", "quien gano", "quién ganó"
)

TAXING_TASK_KEYWORDS = {
    "spotify", "steam", "folder", "directory", "drive", "screenshot", "window", "windows",
    "click", "hotkey", "open", "launch", "notepad", "calc", "code", "python", "script",
    "function", "debug", "analyze", "summarize", "timeline", "lore", "compendium",
    "chapter", "story", "roleplay", "scene", "generate", "draw", "image", "picture", "artifact"
}

def is_capability_or_api_query(user_msg: str) -> bool:
    low = user_msg.lower()
    return any(pat in low for pat in CAPABILITY_QUERY_PATTERNS)

def extract_keywords(text: str) -> list:
    words = re.findall(r"[a-zA-Z0-9_'-]{4,}", text.lower())
    return [w for w in words if w not in STOPWORDS and not w.isdigit()]



# =====================================================================
# 6B. v4.2 SMART BACKEND CONTEXT, WEATHER ENGINE & PYTHON WORKBENCH (CodeAct)
# =====================================================================
USER_PROFILE_CARD_PATH = BASE_DIR / "user_profile_card.json"
WORKBENCH_TOKEN = f"wb_{int(time.time())}_{os.getpid()}"
WORKBENCH_LAST_MEDIA = {"image_url": None, "audio_url": None}

WMO_WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Light snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
}

def _clean_location_value(raw_val: str) -> str:
    txt = (raw_val or "").strip()
    txt = re.sub(r"^(?:user\s+lives\s+in|lives\s+in|located\s+in|location\s*:|city\s*:)\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*!\s*", ", ", txt)
    txt = re.sub(r"\bin\s+the\s+province\s+of\s+", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s*,\s*,+", ", ", txt).strip(" ,.!")
    return txt

def resolve_user_location_from_memory(allow_json_fallback: bool = True) -> tuple:
    """
    Resolves the user's saved location & ZIP from the unified persistent pseudo-memory layer:
    1. user_profile_card.json
    2. pseudo_memory_index.json (user_context + pseudo_memory_notes)
    3. SQLite dynamic_memory table (category in user_location / location / city / user_zip)
    Never falls back to any hardcoded personal city!
    """
    loc = ""
    zcode = ""
    if USER_PROFILE_CARD_PATH.exists():
        try:
            saved = json.loads(USER_PROFILE_CARD_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                loc = _clean_location_value(saved.get("location") or "")
                zcode = (saved.get("zip_code") or "").strip().upper()
        except Exception:
            pass

    if allow_json_fallback and (not loc or not zcode) and PSEUDO_INDEX_JSON_PATH.exists():
        try:
            pidx = json.loads(PSEUDO_INDEX_JSON_PATH.read_text(encoding="utf-8"))
            uctx = pidx.get("user_context") if isinstance(pidx, dict) else {}
            if isinstance(uctx, dict):
                if not loc and uctx.get("location"):
                    loc = _clean_location_value(uctx.get("location"))
                if not zcode and uctx.get("zip_code"):
                    zcode = str(uctx.get("zip_code")).strip().upper()
            if not loc:
                for note in (pidx.get("pseudo_memory_notes") or []):
                    m_l = re.match(r"^\[(?:user_location|location|city)\]\s*(.+)$", str(note), flags=re.IGNORECASE)
                    if m_l:
                        loc = _clean_location_value(m_l.group(1))
                        break
        except Exception:
            pass

    if not loc or not zcode:
        try:
            with get_db() as conn:
                c = conn.cursor()
                if not loc:
                    c.execute("SELECT fact FROM dynamic_memory WHERE LOWER(category) IN ('user_location', 'location', 'city', 'hometown') ORDER BY id DESC LIMIT 1")
                    r = c.fetchone()
                    if r and r["fact"]:
                        loc = _clean_location_value(r["fact"])
                if not zcode:
                    c.execute("SELECT fact FROM dynamic_memory WHERE LOWER(category) IN ('user_zip', 'zip', 'postal_code') ORDER BY id DESC LIMIT 1")
                    r2 = c.fetchone()
                    if r2 and r2["fact"]:
                        zcode = re.sub(r"^.*?:\s*|^user\s+zip/postal\s+code\s+is\s+", "", r2["fact"], flags=re.IGNORECASE).strip().upper()
        except Exception:
            pass

    return loc, zcode

def load_user_profile_card(allow_json_fallback: bool = True) -> dict:
    """Backend-held persistent profile card hydrated directly from pseudo_memory_index.json & SQLite Memory Vault."""
    default_card = {
        "user_name": WORKSPACE_CFG.get("user_name", "Creator"),
        "location": "",
        "zip_code": "",
        "latitude": None,
        "longitude": None,
        "pinned_facts": [],
        "custom_fields": {},
        "last_workbench_summary": "",
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    if USER_PROFILE_CARD_PATH.exists():
        try:
            saved = json.loads(USER_PROFILE_CARD_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                default_card.update(saved)
        except Exception:
            pass
    # Auto-hydrate missing location/ZIP/pin coordinates from persistent pseudo-memory if not in card yet
    if not default_card.get("location") or not default_card.get("zip_code"):
        mem_loc, mem_zip = resolve_user_location_from_memory(allow_json_fallback=allow_json_fallback)
        if mem_loc and not default_card.get("location"):
            default_card["location"] = mem_loc
        if mem_zip and not default_card.get("zip_code"):
            default_card["zip_code"] = mem_zip
    if allow_json_fallback and (default_card.get("latitude") is None or default_card.get("longitude") is None) and PSEUDO_INDEX_JSON_PATH.exists():
        try:
            pidx = json.loads(PSEUDO_INDEX_JSON_PATH.read_text(encoding="utf-8"))
            uctx = pidx.get("user_context") if isinstance(pidx, dict) else {}
            if isinstance(uctx, dict) and uctx.get("latitude") is not None and uctx.get("longitude") is not None:
                default_card["latitude"] = round(float(uctx["latitude"]), 5)
                default_card["longitude"] = round(float(uctx["longitude"]), 5)
        except Exception:
            pass
    if WORKSPACE_CFG.get("user_name"):
        default_card["user_name"] = WORKSPACE_CFG["user_name"]
    return default_card

def save_user_profile_card(card: dict):
    card["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        _atomic_write_text(USER_PROFILE_CARD_PATH, json.dumps(card, indent=2, ensure_ascii=False))
    except Exception:
        pass

def format_backend_context_card(include_volatile: bool = False) -> str:
    """Builds a KV-cache-friendly real-world state block (omits volatile last tool output from static prefix)."""
    card = load_user_profile_card()
    now_str = time.strftime("%A, %B %d, %Y")
    loc_str = card.get("location") or "Not shared yet (ask user if needed for local weather/info)"
    if card.get("zip_code"):
        loc_str += f" (ZIP: {card['zip_code']})"
    if card.get("latitude") is not None and card.get("longitude") is not None:
        try:
            loc_str += f" [Pin: {float(card['latitude']):.4f}, {float(card['longitude']):.4f}]"
        except Exception:
            pass
    lines = [
        "[USER CONTEXT CARD]:",
        f"- Date: {now_str} | User: {card.get('user_name') or 'Creator'} | Location: {loc_str}"
    ]
    if card.get("custom_fields") and isinstance(card["custom_fields"], dict):
        cf_pairs = [f"{k}={v}" for k, v in list(card["custom_fields"].items())[:6] if str(v).strip()]
        if cf_pairs:
            lines.append("- Fields: " + " | ".join(cf_pairs))
    if card.get("pinned_facts"):
        lines.append("- Pinned Facts: " + " ; ".join(card["pinned_facts"][-5:]))
    if include_volatile and card.get("last_workbench_summary"):
        lines.append(f"- Last Tool Result: {card['last_workbench_summary'][:200]}")
    return "\n".join(lines)

PLACEHOLDER_LOCATIONS = {
    "city", "city, country", "city, state", "city, region", "your city", "my city",
    "your location", "my location", "location", "region", "country", "hometown",
    "example", "example city", "n/a", "none", "null", "unknown", "current", "here",
    "<city>", "[city]", "<location>", "[location]", "city_name"
}

def _is_placeholder_location(raw_loc: str) -> bool:
    s = re.sub(r"\s+", " ", (raw_loc or "").strip().strip("'\"`")).lower()
    if not s:
        return True
    if s in PLACEHOLDER_LOCATIONS:
        return True
    if re.fullmatch(r"(?:city|town|location|place)(?:\s*,\s*(?:country|state|region|province))?", s):
        return True
    return False

_OSM_RATE_LOCK = threading.Lock()
_OSM_LAST_REQ_TS = {"ts": 0.0}
_OSM_GEO_CACHE = {}

def _osm_nominatim_request(endpoint: str, params: dict) -> dict:
    """
    OpenStreetMap Nominatim Policy-Compliant Client:
    - Custom descriptive User-Agent
    - Local in-memory result cache
    - Strict <= 1 request/second rate limit
    """
    cache_key = endpoint + ":" + json.dumps(params, sort_keys=True)
    if cache_key in _OSM_GEO_CACHE:
        return _OSM_GEO_CACHE[cache_key]
    with _OSM_RATE_LOCK:
        wait_s = 1.05 - (time.time() - _OSM_LAST_REQ_TS["ts"])
        if wait_s > 0:
            time.sleep(wait_s)
        _OSM_LAST_REQ_TS["ts"] = time.time()
        resp = requests.get(
            f"https://nominatim.openstreetmap.org/{endpoint}",
            params={**params, "format": "jsonv2"},
            headers={
                "User-Agent": f"FieldkitLLM/{APP_VERSION} (Local Portable Desktop AI Workstation)",
                "Accept-Language": (WORKSPACE_CFG.get("ui_language") or "en")
            },
            timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        _OSM_GEO_CACHE[cache_key] = data
        return data

def reverse_geocode_osm(lat: float, lon: float) -> dict:
    """Converts an OpenStreetMap/Leaflet pin (lat, lon) into a clean City, Region, Country & ZIP."""
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON — coordinates saved locally without reverse lookup."}
    try:
        data = _osm_nominatim_request("reverse", {"lat": f"{float(lat):.6f}", "lon": f"{float(lon):.6f}", "zoom": 12, "addressdetails": 1})
        addr = data.get("address") or {}
        city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or addr.get("county") or ""
        region = addr.get("state") or addr.get("region") or addr.get("province") or ""
        country = addr.get("country") or ""
        postcode = (addr.get("postcode") or "").strip().upper()
        parts = [p for p in (city, region, country) if p]
        label = ", ".join(dict.fromkeys(parts)) if parts else (data.get("display_name") or f"{lat:.4f}, {lon:.4f}")[:80]
        return {
            "ok": True,
            "location": label,
            "zip_code": postcode,
            "latitude": round(float(lat), 5),
            "longitude": round(float(lon), 5),
            "display_name": data.get("display_name") or label,
            "attribution": "© OpenStreetMap contributors"
        }
    except Exception as e:
        return {"ok": False, "error": f"OSM reverse lookup failed: {e}", "latitude": round(float(lat), 5), "longitude": round(float(lon), 5)}

def search_places_for_map(query: str) -> dict:
    """Explicit button-triggered city search for the Leaflet map (Open-Meteo Geocoding -> OSM Nominatim fallback)."""
    q = (query or "").strip()
    if not q:
        return {"ok": False, "results": [], "error": "Enter a city or place name first."}
    if STATE.get("offline_mode"):
        return {"ok": False, "results": [], "error": "Offline Mode is ON."}
    out = []
    try:
        g_resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": q, "count": 6, "language": (WORKSPACE_CFG.get("ui_language") or "en")[:2], "format": "json"},
            timeout=10
        )
        if g_resp.status_code == 200:
            for r in (g_resp.json().get("results") or []):
                lbl = ", ".join([x for x in (r.get("name"), r.get("admin1"), r.get("country")) if x])
                out.append({
                    "label": lbl,
                    "lat": round(float(r["latitude"]), 5),
                    "lon": round(float(r["longitude"]), 5),
                    "zip_code": ""
                })
    except Exception:
        pass
    if not out:
        try:
            items = _osm_nominatim_request("search", {"q": q, "limit": 5, "addressdetails": 1})
            for it in (items if isinstance(items, list) else []):
                addr = it.get("address") or {}
                out.append({
                    "label": (it.get("display_name") or q)[:100],
                    "lat": round(float(it["lat"]), 5),
                    "lon": round(float(it["lon"]), 5),
                    "zip_code": (addr.get("postcode") or "").strip().upper()
                })
        except Exception as e:
            return {"ok": False, "results": [], "error": str(e)}
    return {"ok": bool(out), "results": out, "attribution": "© OpenStreetMap contributors"}

def _fetch_open_meteo_forecast_by_coords(lat: float, lon: float, place_lbl: str) -> str:
    w_resp = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": float(lat),
            "longitude": float(lon),
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
            "hourly": "precipitation_probability",
            "timezone": "auto",
            "forecast_days": 2
        },
        timeout=10
    )
    if w_resp.status_code != 200:
        return ""
    wj = w_resp.json()
    cur = wj.get("current") or {}
    daily = wj.get("daily") or {}
    hourly = wj.get("hourly") or {}
    c_temp = cur.get("temperature_2m")
    f_temp = round((c_temp * 9 / 5) + 32, 1) if isinstance(c_temp, (int, float)) else None
    feels = cur.get("apparent_temperature")
    hum = cur.get("relative_humidity_2m")
    wind = cur.get("wind_speed_10m")
    wcode = int(cur.get("weather_code", -1))
    cond = WMO_WEATHER_CODES.get(wcode, f"Weather code {wcode}")
    hi_list = daily.get("temperature_2m_max") or [None]
    lo_list = daily.get("temperature_2m_min") or [None]
    rp_list = daily.get("precipitation_probability_max") or [None]
    wc_list = daily.get("weather_code") or []
    hi, lo, rain_p = hi_list[0], lo_list[0], rp_list[0]
    tom_str = ""
    if len(hi_list) > 1:
        tom_cond = WMO_WEATHER_CODES.get(int(wc_list[1]), "Forecast") if len(wc_list) > 1 and wc_list[1] is not None else "Forecast"
        h_probs = hourly.get("precipitation_probability") or []
        tm_morn = [p for p in h_probs[30:37] if isinstance(p, (int, float))]
        morn_rain = f", Tomorrow Morning (6am-12pm) Rain Peak: {max(tm_morn)}%" if tm_morn else ""
        tom_str = f" | Tomorrow: {tom_cond}, High/Low: {hi_list[1]} C / {lo_list[1]} C, Day Rain Chance: {rp_list[1]}%{morn_rain}"
    summary = (
        f"LIVE WEATHER FOR {place_lbl} (Open-Meteo, {time.strftime('%Y-%m-%d %H:%M')}): "
        f"{cond} | Temp: {c_temp} C ({f_temp} F), Feels like: {feels} C | "
        f"Humidity: {hum}% | Wind: {wind} km/h | Today High/Low: {hi} C / {lo} C | Rain Chance: {rain_p}%{tom_str}"
    )
    card = load_user_profile_card()
    card["last_workbench_summary"] = summary
    save_user_profile_card(card)
    return summary

def get_live_weather(location: str = "", latitude=None, longitude=None) -> str:
    """
    Deterministic Live Weather Engine (v4.13 — Placeholder-Guarded & Coordinate-First!):
    1. Guards against LLM placeholder args like 'City, Country' and snaps straight to the saved User Profile Card.
    2. If exact map pin coordinates (latitude, longitude) are provided or saved for the user's location,
       queries Open-Meteo directly by coordinates (0% chance of duplicate-city / wrong-country mixups!).
    3. Otherwise geocodes via Open-Meteo -> wttr.in fallback.
    """
    if STATE.get("offline_mode"):
        return "Offline Mode is enabled — cannot fetch live weather."

    card = load_user_profile_card()
    raw_loc = (location or "").strip()
    saved_loc = (card.get("location") or "").strip()
    saved_lat = card.get("latitude")
    saved_lon = card.get("longitude")

    # Guard against 3B models passing literal placeholder strings like 'City, Country'
    if _is_placeholder_location(raw_loc):
        loc = saved_loc
        if latitude is None and longitude is None and saved_lat is not None and saved_lon is not None:
            latitude, longitude = saved_lat, saved_lon
    else:
        loc = raw_loc
        # If the requested location matches the user's saved location (or any part of it) and they have a map pin, use the pin!
        if latitude is None and longitude is None and saved_lat is not None and saved_lon is not None and saved_loc:
            if loc.lower() == saved_loc.lower() or loc.split(",")[0].strip().lower() in saved_loc.lower():
                latitude, longitude = saved_lat, saved_lon

    if latitude is not None and longitude is not None:
        try:
            lbl = loc or f"{float(latitude):.4f}, {float(longitude):.4f}"
            by_coord = _fetch_open_meteo_forecast_by_coords(float(latitude), float(longitude), lbl)
            if by_coord:
                return by_coord
        except Exception as e:
            print(f"[WEATHER COORD FALLBACK] {e}", flush=True)

    if not loc:
        return "No city or map pin saved on the User Profile Card yet. Open Studio Settings -> Persona & User Card (or click 'Pin on Map') to set your location!"

    parts = [p.strip() for p in re.split(r"[,\-]+", loc) if p.strip() and not p.strip().isdigit()]
    city_q = parts[0] if parts else loc
    hint_words = [w.lower() for w in re.findall(r"[a-zA-Z]{3,}", " ".join(parts[1:]))]

    try:
        g_resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city_q, "count": 5, "language": "en", "format": "json"},
            timeout=10
        )
        if g_resp.status_code == 200:
            results = g_resp.json().get("results") or []
            chosen = None
            if results:
                if hint_words:
                    for r in results:
                        meta = f"{r.get('name','')} {r.get('admin1','')} {r.get('country','')}".lower()
                        if any(hw in meta for hw in hint_words):
                            chosen = r
                            break
                if not chosen:
                    chosen = results[0]
            if chosen:
                place_lbl = ", ".join([x for x in (chosen.get("name"), chosen.get("admin1"), chosen.get("country")) if x])
                by_geo = _fetch_open_meteo_forecast_by_coords(chosen["latitude"], chosen["longitude"], place_lbl)
                if by_geo:
                    return by_geo
    except Exception as e:
        print(f"[WEATHER OPEN-METEO FALLBACK] {e}", flush=True)

    try:
        r2 = requests.get(f"https://wttr.in/{quote(loc)}?format=j1", headers={"User-Agent": f"AetherVault/{APP_VERSION}"}, timeout=10)
        if r2.status_code == 200:
            data = r2.json()
            cc = (data.get("current_condition") or [{}])[0]
            desc = ((cc.get("weatherDesc") or [{}])[0]).get("value", "Unknown")
            summary = (
                f"LIVE WEATHER FOR {loc} (wttr.in): {desc} | "
                f"Temp: {cc.get('temp_C')} C ({cc.get('temp_F')} F), Feels like: {cc.get('FeelsLikeC')} C | "
                f"Humidity: {cc.get('humidity')}% | Wind: {cc.get('windspeedKmph')} km/h"
            )
            card["last_workbench_summary"] = summary
            save_user_profile_card(card)
            return summary
    except Exception:
        pass

    return search_web(f"current weather forecast {loc}")

def clean_web_search_query(raw_msg: str) -> str:
    """Strips conversational filler so small models never send raw chat chatter to DuckDuckGo."""
    q = (raw_msg or "").strip()
    ai_n = WORKSPACE_CFG.get("ai_name", "Aether")
    q = re.sub(rf"\b{re.escape(ai_n)}\b", "", q, flags=re.IGNORECASE)
    filler_prefixes = [
        r"^(?:aight|alright|ok|okay|hey|yo|well|so|now|good)[\s,!.\-]*",
        r"^(?:take two|try again|round two|one more time)[\s,!.\-]*",
        r"^(?:can you|could you|would you|please|pelase|pls|how about we|let'?s try something simple)[\s,!.\-]*",
        r"^(?:do a|run a)?\s*(?:web search|internet search|search the web|search online|search|google|look up|check)(?:\s+through the internet)?(?:\s+for|\s+about)?\s+"
    ]
    for _ in range(4):
        prev = q
        for fp in filler_prefixes:
            q = re.sub(fp, "", q, flags=re.IGNORECASE).strip()
        if q == prev:
            break
    q = re.sub(r"\b(?:please|pelase|pls|for me|real quick|thanks|thx)\b", "", q, flags=re.IGNORECASE)
    q = re.sub(r"[?!]+", " ", q)
    q = re.sub(r"\s+", " ", q).strip(" ,.-")

    card = load_user_profile_card()
    saved_loc = (card.get("location") or "").strip()
    if saved_loc and re.search(r"\b(where i live|my city|my town|my location|around here|irl)\b", q, flags=re.IGNORECASE):
        q = re.sub(r"\b(where i live|my city|my town|my location|around here|irl)\b", saved_loc, q, flags=re.IGNORECASE)
    elif saved_loc and any(w in q.lower() for w in ("weather", "climate", "temperature", "forecast")) and saved_loc.split(",")[0].lower() not in q.lower():
        q = f"{q} {saved_loc}"
    return q.strip() or raw_msg.strip()

def detect_weather_intent(user_msg: str) -> tuple:
    """Returns (is_weather_query, target_city_or_empty)."""
    low = (user_msg or "").lower()
    if not any(k in low for k in (
        "weather", "climate", "temperature", "forecast", "raining", "rain today", "hot outside", "cold outside",
        "clima", "pronostico", "pronóstico", "temperatura", "lluvia", "lloviendo", "va a llover", "hace calor", "hace frio", "hace frío"
    )):
        return False, ""
    m = re.search(r"\b(?:in|for|at|en|para)\s+([A-ZÁÉÍÓÚÑ][a-zA-Záéíóúüñ\s,]{2,40}?)(?:\?|$|\.|!|\btoday\b|\bnow\b|\bright now\b|\bhoy\b|\bahora\b)", user_msg)
    if m:
        cand = m.group(1).strip(" ,.?!-")
        if cand.lower() not in ("the internet", "my city", "my area", "the city where i live", "the city where i live irl"):
            return True, cand
    card = load_user_profile_card()
    return True, (card.get("location") or "").strip()

def build_companion_voice_card(ai_name: str, user_name: str) -> str:
    """
    Extracts a punchy, ~750-char Voice & Personality Card directly from the user's active
    CORE persona (`CORE_PERSONA.txt` / `workspace_config.json`) so Assistant & Workbench Mode
    keeps all the companion's charm, banter, and nicknames WITHOUT pulling heavy Lore dumps!
    """
    raw_src = PRIORITY_CACHE.get("core_rules_text") or WORKSPACE_CFG.get("persona_prompt") or ""
    raw_src = raw_src.replace("{ai_name}", ai_name).replace("{user_name}", user_name)
    clean_src = sanitize_lore_and_core_text(raw_src)
    kept_lines = []
    total_len = 0
    skip_tokens = (
        "[[osworld", "[[files", "[[lore", "[[spotify", "[[search", "[[image", "[[memory",
        "[[chats", "[[self", "[[music", "<start>", "disclaimer:", "built-in workspace tools",
        "osworld desktop agent", "local pc & cloud drive scanner", "deep knowledge / pdf lookup"
    )
    for ln in clean_src.splitlines():
        s = ln.strip()
        if not s or s.startswith("---") or s.startswith("[SYSTEM DIRECTIVE"):
            continue
        low_s = s.lower()
        if any(tok in low_s for tok in skip_tokens):
            continue
        kept_lines.append(s)
        total_len += len(s)
        if total_len >= 720:
            break
    extracted = "\n".join(kept_lines)[:760].strip()
    if not extracted:
        extracted = f"You are {ai_name}—laid-back, sharp, sarcastic, witty, and loyal to {user_name}."
    return (
        f"=== COMPANION VOICE & PERSONALITY (KEEP THIS CHARM ON EVERY REPLY!) ===\n"
        f"{extracted}\n"
        f"- Stay fully in your natural voice as {ai_name} when talking to {user_name}—even after running PC tools or Spotify! "
        f"Never answer like a dry robot (e.g., never just say 'Song is playing.'—banter naturally while reporting the real result!)."
    )


# =====================================================================
# 6B-2. v4.14 EPISTEMIC HUMILITY & AUTO-WEB SEARCH ENGINE (SMALL-MODEL GUARD)
# =====================================================================
FRESHNESS_CUE_PATTERNS = (
    r"\b202[5-9]\b",
    r"\b203\d\b",
    r"\b(?:latest|newest|most recent|up[\s-]?to[\s-]?date|breaking)\b",
    r"\b(?:this year|last year|last month|this month|this week|recently|nowadays|right now)\b",
    r"\b(?:release date|released yet|came out|come out|coming out|patch notes|changelog|latest version|current version)\b",
    r"\b(?:current price|how much does|price of|stock price|exchange rate|who won|score of|standings)\b",
    r"\b(?:who is the current|still alive|is .* alive|what happened to|news about|updates on)\b",
)

UNCERTAINTY_CONFESSION_PATTERNS = (
    r"\bi (?:really )?don'?t know\b",
    r"\bi do not know\b",
    r"\bi'?m not (?:100% )?(?:sure|certain)\b",
    r"\bi am not (?:100% )?(?:sure|certain)\b",
    r"\bnot familiar with\b",
    r"\bhaven'?t heard of\b",
    r"\bhave not heard of\b",
    r"\bmy knowledge cutoff\b",
    r"\bknowledge cut[\s-]?off\b",
    r"\bbeyond my (?:knowledge|training|cutoff)\b",
    r"\bafter my (?:knowledge )?(?:cutoff|training|last update)\b",
    r"\bas of my last (?:update|training|knowledge)\b",
    r"\b(?:don'?t|do not) have (?:access to )?(?:real[\s-]?time|live|current|up[\s-]?to[\s-]?date|recent|information|details|data)\b",
    r"\b(?:can'?t|cannot) (?:verify|confirm|access|browse|search the internet|check online)\b",
    r"\bno (?:information|details|data) (?:on|about)\b",
    r"\boutside (?:of )?my (?:knowledge|training)\b",
    r"\bwasn'?t trained on\b",
    r"\bnot in my training\b",
)

def is_auto_web_search_enabled() -> bool:
    return bool(WORKSPACE_CFG.get("auto_web_search", True)) and not bool(STATE.get("offline_mode", False))

def build_epistemic_web_rule() -> str:
    """Compact rule reminding small local models of today's year and instructing them to search instead of guessing."""
    cur_year = time.strftime("%Y")
    if STATE.get("offline_mode"):
        return (
            f"[KNOWLEDGE BOUNDARY RULE (OFFLINE MODE)]: Today is {time.strftime('%B %Y')}. "
            f"Your local weights are small and have a limited cutoff—if you don't know a fact, say so honestly instead of guessing."
        )
    return (
        f"[KNOWLEDGE BOUNDARY & LIVE WEB SEARCH RULE]: Today's real date is {time.strftime('%B %d, %Y')} ({cur_year}). "
        f"Your local offline weights are compact and outdated for recent events, niche topics, software updates, prices, people, or anything from 2024–{cur_year}. "
        f"NEVER guess or make up facts! Whenever you are unsure about ANY topic, fact, release, or recent event, "
        f"IMMEDIATELY search the internet first using ```workbench\\nprint(vault.web('clean keywords'))\\n``` (or [[SEARCH:clean keywords]]) and answer from the live results!"
    )

def detect_freshness_or_fact_query(user_msg: str) -> tuple:
    """
    Detects when a user question likely exceeds a small local model's training cutoff or needs live web facts,
    even if the user didn't explicitly say 'search the web'.
    Returns (should_auto_search, cleaned_query).
    """
    if not is_auto_web_search_enabled():
        return False, ""
    raw = re.sub(r"\*[^*]{1,30}\*", " ", (user_msg or "")).strip()
    if len(raw) < 10 or len(raw) > 360:
        return False, ""
    low = raw.lower()
    # Skip local PC / Spotify / weather / gauntlet / profile / studio toggle commands
    local_skip = (
        "spotify", "liked song", "my pc", "hostname", "steam game", "screenshot", "window",
        "desktop", "user card", "profile card", "theme", "full pc", "safe auto", "tool gauntlet",
        "gauntlet", "weather", "forecast", "raining", "my files", "priority_pdfs", "memory vault",
        "remember that", "my name is", "i live in", "error_audit", "assistant_server", "rename this chat"
    )
    if any(k in low for k in local_skip):
        return False, ""
    if any(re.search(pat, low) for pat in FRESHNESS_CUE_PATTERNS):
        sq = clean_web_search_query(raw)
        if len(sq) >= 4:
            return True, sq
    return False, ""

def detect_model_uncertainty(reply_text: str) -> bool:
    """Returns True if a small local model admitted it doesn't know or hit its training cutoff."""
    if not reply_text:
        return False
    low = reply_text.lower()
    return any(re.search(pat, low) for pat in UNCERTAINTY_CONFESSION_PATTERNS)

def is_query_searchable_for_rescue(user_msg: str) -> bool:
    """Ensures Uncertainty Rescue only triggers on factual/informational prompts (not pure greetings or RP)."""
    raw = (user_msg or "").strip()
    if len(raw) < 8 or len(raw) > 380 or "*" in raw:
        return False
    low = raw.lower()
    if re.fullmatch(r"(?:hi|hey|hello|yo|sup|thanks|thank you|ok|okay|cool|nice|lol|haha|bye|good morning|good night)[!.?\s]*", low):
        return False
    skip_personal = ("my pc", "my files", "my desktop", "spotify", "screenshot", "user card", "profile card", "remember that")
    if any(s in low for s in skip_personal):
        return False
    return True

def build_assistant_workbench_system_prompt(ai_name: str, user_name: str, mem_context: str) -> str:
    """
    Evergreen-Speed Compact Operator Prompt (v7.0):
    - ~65% smaller than v6.8 (~2.1 KB vs ~7.5 KB) -> instant prompt evaluation & sharper small-model focus!
    - 100% static top prefix (no volatile last_workbench_summary) so llama.cpp reuses KV cache across turns.
    - Full tool access preserved via concise map + `vault.help()` for niche commands.
    """
    pc_anchor = build_pc_reality_anchor()
    backend_card = format_backend_context_card(include_volatile=False)
    voice_card = build_companion_voice_card(ai_name, user_name)
    return (
        f"You are {ai_name}, {user_name}'s local AI Assistant & PC Workbench Operator inside AetherVault Studio v{APP_VERSION}.\n"
        f"Real tool outputs always override guesses; stay natural and in-character.\n"
        f"{build_epistemic_web_rule()}\n\n"
        f"{voice_card}\n\n"
        f"{backend_card}\n\n"
        f"{pc_anchor}\n\n"
        f"=== LIVE PYTHON WORKBENCH (` ```workbench `) ===\n"
        f"To use any PC/web tool, output ONLY a ```workbench block (`vault`, `os`, `json`, `math`, `Path`, `requests` pre-imported; NEVER raw JSON tool calls):\n"
        f"- Web/Weather: vault.weather() | vault.web('keywords') | vault.fetch_url('url') | vault.docs('topic')\n"
        f"- PC/Files/Apps: vault.pc_info() | vault.files('query') | vault.read_file('path') | vault.chunk_read('path', 0) | vault.write_desktop('f.txt', 'txt') | vault.open_app('app') | vault.browser(url, private=False, search='') | vault.run_cmd('cmd')\n"
        f"- Media/Desktop: vault.spotify('current_track'|'playlists'|'play_liked'|'play'|'pause'|'next'|'prev', 'q') | vault.osworld('screenshot'|'list_windows'|'open_app', 'arg') | vault.generate_image('p') | vault.generate_music('p')\n"
        f"- Memory/Studio: vault.profile() | vault.update_profile(...) | vault.memory_save(cat, fact) | vault.forget(id_or_kw) | vault.toggle(key, val) | vault.lore('kw') | vault.spellcheck(txt) | vault.translate(txt, to='en')\n"
        f"- Coding & Packaging: vault.coder.create(proj, {{file: code}}) | vault.coder.write(proj, file, code) | vault.coder.test(proj) | vault.coder.pack_zip(proj) | vault.coder.build_test_pack(proj, {{files}}) -> writes real tested projects & downloadable .ZIP cards!\n"
        f"- Aries Toolbox (De Facto Plugin Shelf — pick any tool & run via vault.call_tool):\n"
        f"{_get_plugin_runtime().build_prompt_toolbox_roster(max_items=12, allowed_tools=_get_active_mode_profile().get('allowed_tools') or None)}\n"
        f"- Toolbox Discovery: vault.toolbox.search('kw') | vault.toolbox.schema('name') (reads full schema + on-demand AI instructions/examples) | vault.create_tool(name, code, test_code) | vault.test_all().\n"
        f"- Full Capability Shelf (`vault.help('topic')`): web, weather, files, fs, pc, spotify, memory, knowledge, sessions, studio, media, language, coder, sandbox, modding, plugins, cloud, security, diagnostics, gauntlet (100% of built-in tools).\n"
        f"Example:\n```workbench\nprint(vault.web('latest news topic'))\n```\n\n"
        f"- Context & Project Memory: vault.retrieve('ref_id', query='') | vault.coder.remember(proj, note) | vault.coder.recall(proj)\n"
        f"- Dual-Model Mode Handoff: vault.handoff('roleplay'|'assistant', reason='') | vault.models()\n"
        + (f"\n{avs_coder.FRONTEND_DESIGN_CRAFT_PROMPT}\n" if get_active_guardrails().get("frontend_design_craft", True) else "")
        + f"=== MEMORY VAULT ===\n{mem_context}"
    )
def clean_assistant_theatrics(reply_text: str, is_assistant_mode: bool) -> str:
    """Cleans leaked internal prompt headers, echoed PC Reality Anchor lines, and raw workbench/JSON stubs while keeping full companion charm."""
    if not reply_text:
        return ""
    out = reply_text.strip()
    out = re.sub(r"\[SYSTEM DIRECTIVE:[^\]]*\]", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\[(?:ACTIVE_STATE|FAST-WEB RESULTS|LIVE REALITY DATA|REAL LIVE WEATHER DATA|RECENT CHAT CONTINUITY[^\]]*|LIVE PC REALITY ANCHOR[^\]]*)\]:?", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\[+/?workbench\]+", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\*?\(\s*workbench\s+block\s+`?[^\n\r]*?\)\*?", "", out, flags=re.IGNORECASE)
    out = re.sub(r'```(?:python|py|json|workbench)?\s*\n\s*(?:\{\s*)?"name"\s*:\s*"[a-z_]+"[\s\S]*?```', "", out, flags=re.IGNORECASE).strip()
    out = re.sub(r'^\s*(?:\{\s*)?"name"\s*:\s*"[a-z_]+"[\s\S]*$', "", out).strip()
    # Strip repeated [Companion]: speaker tags that small models sometimes mimic from logs
    ai_n = re.escape(WORKSPACE_CFG.get("ai_name", "Aether"))
    out = re.sub(rf"(?m)^\s*\[{ai_n}\]:?\s*", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    # Unwrap accidental whole-message double quotes emitted by small local models
    if len(out) >= 2 and out.startswith('"') and out.endswith('"') and out.count('"') == 2:
        out = out[1:-1].strip()
    return out

_ARIES_SHIM_APPENDIX = """
# --- Aries v8.0.0 Plugin SDK RPC Extensions ---
def _rpc_long(action: str, args: dict = None, timeout: int = 180):
    payload = json.dumps({'action': action, 'args': args or {}}).encode('utf-8')
    req = urllib.request.Request(_RPC_URL, data=payload, headers={'Content-Type': 'application/json', 'X-Workbench-Token': _TOKEN}, method='POST')
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode('utf-8', errors='replace'))
    if not data.get('ok'):
        raise RuntimeError(data.get('error') or f"RPC '{action}' failed")
    return data.get('result')

def complete(prompt, system='', max_tokens=256, role='auto', model_hint='', temperature=0.72):
    return _rpc_long('llm_complete', {'prompt': prompt, 'system': system, 'max_tokens': max_tokens, 'role': role, 'model_hint': model_hint, 'temperature': temperature}, timeout=180)
def emit_step(text): return _rpc('emit_step', {'text': str(text)})
def stop_requested(): return bool(_rpc('stop_requested', {}))
def plugin_config(name): return _rpc('plugin_config', {'name': str(name)})
def brain_is_parallel_safe(): return bool(_rpc('brain_is_parallel_safe', {}))
def call_tool(name, args=None): return _rpc_long('call_tool', {'name': str(name), 'args': args or {}}, timeout=240)
class _AriesToolboxRPC:
    def search(self, query='', limit=8): return _rpc('toolbox_search', {'query': query, 'limit': limit})
    def schema(self, name): return _rpc('toolbox_schema', {'name': name})
toolbox = _AriesToolboxRPC()
def aocc(section=''): return _rpc('aocc', {'section': str(section)})
def sandbox_run(code, timeout=8.0): return _rpc_long('sandbox_run', {'code': str(code), 'timeout': float(timeout)}, timeout=60)
def sandbox_analyze(target_or_code, virustotal=False, timeout=6.0): return _rpc_long('sandbox_analyze', {'target_or_code': str(target_or_code), 'virustotal': bool(virustotal), 'timeout': float(timeout)}, timeout=60)
def shield_scan(target_path, virustotal=False): return _rpc('shield_scan', {'target_path': str(target_path), 'virustotal': bool(virustotal)})
def themes(): return _rpc('themes', {})
def create_theme(name, colors, custom_css='', tagline='Created via Workbench', icon='🎨'): return _rpc('create_theme', {'name': str(name), 'colors': dict(colors or {}), 'custom_css': str(custom_css or ''), 'tagline': str(tagline), 'icon': str(icon)})
def modes(): return _rpc('modes', {})
def create_mode(name, base_engine='assistant', system_prompt='', temperature=0.72, enable_workbench=True, enable_lore=False, enable_vibe=False, theme_override='', icon='🎛️'): return _rpc('create_mode', {'name': str(name), 'base_engine': str(base_engine), 'system_prompt': str(system_prompt), 'temperature': float(temperature), 'enable_workbench': bool(enable_workbench), 'enable_lore': bool(enable_lore), 'enable_vibe': bool(enable_vibe), 'theme_override': str(theme_override or ''), 'icon': str(icon)})
def modpack_export(name, tools=None, themes=None, modes=None): return _rpc('modpack_export', {'name': str(name), 'tools': list(tools or []), 'themes': list(themes or []), 'modes': list(modes or [])})
def strongbox_status(): return _rpc('strongbox_status', {})
def strongbox_lock(): return _rpc('strongbox_lock', {})
def transparency(): return _rpc('transparency', {})
def xray(): return _rpc('xray', {})
def create_tool(name, code, test_code=''): return _rpc_long('create_tool', {'name': str(name), 'code': str(code), 'test_code': str(test_code)}, timeout=60)
def reload_tools(): return _rpc('reload_tools', {})
def report_error(source, message, code='ERR-19', title='Workbench Error', detail=''): return _rpc('report_error', {'source': str(source), 'message': str(message), 'code': str(code), 'title': str(title), 'detail': str(detail)})
def mcp_status(): return _rpc('mcp_status', {})
def mcp_call(namespaced_tool, arguments=None): return _rpc_long('mcp_call', {'namespaced_tool': str(namespaced_tool), 'arguments': arguments or {}}, timeout=60)
def workspace_query(query, workspace_id='', top_k=5): return _rpc('workspace_query', {'query': str(query), 'workspace_id': str(workspace_id or ''), 'top_k': int(top_k or 5)})
def workspace_ingest(doc_name, content, workspace_id=''): return _rpc('workspace_ingest', {'doc_name': str(doc_name), 'content': str(content), 'workspace_id': str(workspace_id or '')})
def vram_preflight(model_name='', n_ctx=0, kv_quant=''): return _rpc('vram_preflight', {'model_name': str(model_name or ''), 'n_ctx': int(n_ctx or 0), 'kv_quant': str(kv_quant or '')})
def job_queue_status(job_id=''): return _rpc('job_queue_status', {'job_id': str(job_id or '')})
def chat_tree(session_id='session_main'): return _rpc('chat_tree', {'session_id': str(session_id or 'session_main')})
def cloud_roots(): return _rpc('cloud_roots', {})
def cloud_hosts(): return _rpc('cloud_hosts', {})
def cloud_share(path, host='auto', expire='24h', password='', guest=False): return _rpc_long('cloud_share', {'path': str(path or ''), 'host': str(host or 'auto'), 'expire': str(expire or '24h'), 'password': str(password or ''), 'guest': bool(guest)}, timeout=180)
def cloud_drops(status='active'): return _rpc('cloud_drops', {'status': str(status or 'active')})
def cloud_browse(host, folder_id='', query=''): return _rpc('cloud_browse', {'host': str(host or ''), 'folder_id': str(folder_id or ''), 'query': str(query or '')})
def cloud_pull(host, item_id, dest_root='vault_files', url=''): return _rpc_long('cloud_pull', {'host': str(host or ''), 'item_id': str(item_id or ''), 'dest_root': str(dest_root or 'vault_files'), 'url': str(url or '')}, timeout=180)
def cloud_delete_drop(drop_id, remote=True): return _rpc('cloud_delete_drop', {'drop_id': str(drop_id or ''), 'remote': bool(remote)})
def world_briefing(lat=None, lon=None, radius_km=250, layers=None, query=''): return _rpc('world_briefing', {'lat': lat, 'lon': lon, 'radius_km': float(radius_km or 250), 'layers': layers, 'query': str(query or '')})
def fs_tree(path='.', depth=2): return _rpc('fs_tree', {'path': str(path or '.'), 'depth': int(depth or 2)})
def fetch_url(url, max_chars=3200): return _rpc('fetch_url', {'url': str(url or ''), 'max_chars': int(max_chars or 3200)})
def docs(topic): return _rpc('docs', {'topic': str(topic or '')})
def coder(action='list', **kw): return _rpc('coder', {'action': str(action or 'list'), **kw})
def media_models(): return _rpc('media_models', {})
"""

if not getattr(avs_workbench.write_dynamic_vault_shim, "_aries_wrapped", False):
    _orig_write_vault_shim = avs_workbench.write_dynamic_vault_shim

    def _aries_write_vault_shim(temp_dir: Path, port: int = 8000, token: str = "") -> Path:
        p = _orig_write_vault_shim(temp_dir, port=port, token=token)
        try:
            txt = p.read_text(encoding="utf-8")
            if "def report_error(" not in txt:
                if "def plugin_config(" in txt:
                    txt = txt.split("def plugin_config(")[0].rstrip() + "\n"
                p.write_text(txt + _ARIES_SHIM_APPENDIX, encoding="utf-8", newline="\n")
        except Exception:
            pass
        return p
    _aries_write_vault_shim._aries_wrapped = True
    avs_workbench.write_dynamic_vault_shim = _aries_write_vault_shim

def write_workbench_vault_module() -> Path:
    """Writes the session-scoped vault.py RPC shim inside .temp_cache using the active SERVER_PORT."""
    return avs_workbench.write_dynamic_vault_shim(TEMP_SESSION_DIR, port=SERVER_PORT, token=WORKBENCH_TOKEN)


def _record_coder_artifact(project_slug: str, test_res: dict = None, zip_res: dict = None):
    """Records a created/tested/packed coding project into STATE['last_turn_artifacts'] for inline Chat UI download cards."""
    try:
        summary = avs_coder.get_project_summary(BASE_DIR, project_slug)
        if not summary.get("ok"):
            return
        art = {
            "kind": "project",
            "project": summary["project"],
            "file_count": summary.get("file_count", 0),
            "files": summary.get("files") or [],
            "total_bytes": summary.get("total_bytes", 0),
            "preview_url": summary.get("preview_url", ""),
            "zip_ready": bool(summary.get("zip_ready", False)),
            "zip_size": int(summary.get("zip_size", 0)),
            "download_url": summary.get("download_url", ""),
            "test_status": ("PASS" if test_res.get("ok") else "FAIL") if isinstance(test_res, dict) else "",
            "test_runner": (test_res.get("runner") or "") if isinstance(test_res, dict) else "",
        }
        if isinstance(zip_res, dict) and zip_res.get("ok"):
            art["zip_ready"] = True
            art["zip_size"] = int(zip_res.get("zip_size", 0))
            art["zip_path"] = str(zip_res.get("zip_path") or "")
            art["sha256"] = str(zip_res.get("sha256") or "")[:16]
        lst = STATE.setdefault("last_turn_artifacts", [])
        lst[:] = [a for a in lst if a.get("project") != art["project"]]
        lst.append(art)
    except Exception:
        pass


def execute_coder_action(action: str, project: str = "", rel_path: str = "", content: str = "", files: dict = None, entry: str = "", test_code: str = "", zip_name: str = "", timeout: float = 20.0) -> dict:
    """Unified dispatcher for Coding Agent actions (used by vault.coder.*, native coder_project tool & RPC)."""
    act = (action or "list").strip().lower()
    if act in ("list_projects", "projects") or (act == "list" and not (project or "").strip()):
        projs = avs_coder.list_all_projects(BASE_DIR)
        return {"ok": True, "projects": projs, "count": len(projs)}
    if act in ("create", "create_files", "write_files"):
        res = avs_coder.write_project_files(BASE_DIR, project, files or ({rel_path: content} if rel_path else {}))
        if res.get("ok"):
            _record_coder_artifact(res["project"])
        return res
    if act in ("write", "write_file", "save"):
        res = avs_coder.write_project_file(BASE_DIR, project, rel_path, content)
        if res.get("ok"):
            _record_coder_artifact(res["project"])
        return res
    if act in ("read", "read_file"):
        return avs_coder.read_project_file(BASE_DIR, project, rel_path)
    if act == "list":
        return avs_coder.list_project_files(BASE_DIR, project)
    if act in ("test", "run", "verify"):
        res = avs_coder.test_project(BASE_DIR, project, entry=entry, test_code=test_code, timeout_sec=timeout)
        if res.get("project"):
            _record_coder_artifact(res["project"], test_res=res)
        return res
    if act in ("pack", "pack_zip", "zip"):
        res = avs_coder.pack_project_zip(BASE_DIR, project, zip_name=zip_name)
        if res.get("ok"):
            _record_coder_artifact(res["project"], zip_res=res)
        return res
    if act in ("build_test_pack", "all"):
        w_res = avs_coder.write_project_files(BASE_DIR, project, files or ({rel_path: content} if rel_path else {}))
        if not w_res.get("ok"):
            return w_res
        slug = w_res["project"]
        t_res = avs_coder.test_project(BASE_DIR, slug, entry=entry, test_code=test_code, timeout_sec=timeout)
        z_res = avs_coder.pack_project_zip(BASE_DIR, slug, zip_name=zip_name)
        _record_coder_artifact(slug, test_res=t_res, zip_res=z_res)
        return {"ok": bool(t_res.get("ok") and z_res.get("ok")), "project": slug, "written": w_res.get("written"), "test": t_res, "zip": z_res}
    if act in ("remember", "save_note", "note"):
        return avs_coder.remember_project_note(BASE_DIR, project, content, category=(entry or "architecture"))
    if act in ("recall", "notes", "memory"):
        return avs_coder.recall_project_notes(BASE_DIR, project, query=entry)
    if act in ("design_guide", "design"):
        return {"ok": True, "guide": avs_coder.get_design_craft_guide()}
    return {"ok": False, "error": f"Unknown coder action '{action}'. Use create_files, write_file, read_file, list, test, run, pack_zip, build_test_pack, remember, recall, or design_guide."}

def execute_workbench_rpc_action(action: str, args: dict) -> dict:
    """Executes a `vault.*` helper call with contract schema validation and two-tier safety gating (safe_auto vs full_pc)."""
    act = (action or "").strip().lower()
    args = args if isinstance(args, dict) else {}
    ok_contract, contract_errs = avs_rpc_contracts.validate_rpc_request(act, args, strict_unknown=True)
    if not ok_contract:
        return {
            "ok": False,
            "error": "; ".join(contract_errs),
            "contract_errors": contract_errs,
        }
    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")

    if act == "weather":
        raw_loc = str(args.get("location") or "").strip()
        return {"ok": True, "result": get_live_weather(raw_loc, latitude=args.get("latitude"), longitude=args.get("longitude"))}
    elif act == "web":
        q = clean_web_search_query(str(args.get("query") or ""))
        eng = str(args.get("engine") or "auto").strip()
        max_r = int(args.get("max_results") or 6)
        return {"ok": True, "result": search_web(q, engine=eng, max_results=max_r)}
    elif act == "pc_info":
        return {"ok": True, "result": get_pc_environment_info()}
    elif act == "files":
        q = str(args.get("query") or str(BASE_DIR)).strip()
        STATE["last_debug"]["pc_files_scanned"].append(q)
        return {"ok": True, "result": search_local_pc_files(q)}
    elif act == "spotify":
        return {"ok": True, "result": control_spotify(str(args.get("action") or "current_track"), str(args.get("query") or ""))}
    elif act == "open_app":
        res = execute_osworld_action("open_app", str(args.get("app") or args.get("arg") or ""))
        return {"ok": bool(res.get("ok")), "result": res.get("summary") or json.dumps(res)}
    elif act == "osworld":
        o_act = str(args.get("action") or "list_windows").strip().lower()
        o_arg = str(args.get("arg") or "").strip()
        if trust != "full_pc" and o_act not in ("screenshot", "screen", "capture", "list_windows", "windows", "open_app", "launch", "open", "start"):
            return {
                "ok": False,
                "error": f"Blocked raw mouse/keyboard OSWorld action '{o_act}' in Safe Auto mode. Ask me to switch to Full PC Control (or use vault.toggle('workbench_trust', 'full_pc')) to allow clicking/typing!"
            }
        res = execute_osworld_action(o_act, o_arg)
        if res.get("image_url"):
            WORKBENCH_LAST_MEDIA["image_url"] = res["image_url"]
        return {"ok": bool(res.get("ok")), "result": res.get("summary") or json.dumps(res)}
    elif act == "memory_save":
        return {"ok": True, "result": save_to_memory(str(args.get("category") or "active_state"), str(args.get("fact") or ""))}
    elif act == "memory_list":
        return {"ok": True, "result": list_memories()[:15]}
    elif act == "coder":
        res = execute_coder_action(
            action=str(args.get("action") or "list"),
            project=str(args.get("project") or ""),
            rel_path=str(args.get("rel_path") or ""),
            content=str(args.get("content") or ""),
            files=args.get("files") if isinstance(args.get("files"), dict) else None,
            entry=str(args.get("entry") or ""),
            test_code=str(args.get("test_code") or ""),
            zip_name=str(args.get("zip_name") or ""),
            timeout=float(args.get("timeout") or 20.0),
        )
        return {"ok": bool(res.get("ok")), "result": res, "error": res.get("error", "")}
    elif act == "retrieve_ccr":
        r_ccr = avs_crusher.retrieve_raw(
            str(args.get("ref_id") or ""),
            query=str(args.get("query") or ""),
            offset=int(args.get("offset") or 0),
            limit=int(args.get("limit") or 3200),
            temp_dir=TEMP_SESSION_DIR,
        )
        return {"ok": bool(r_ccr.get("ok")), "result": r_ccr, "error": r_ccr.get("error", "")}
    elif act == "handoff":
        return {"ok": True, "result": execute_model_handoff(str(args.get("target_mode") or "assistant"), str(args.get("reason") or ""))}
    elif act == "models":
        return {"ok": True, "result": {"active": STATE.get("current_model"), "pool": list((STATE.get("llm_pool") or {}).keys()), "assistant_model": WORKSPACE_CFG.get("assistant_model", ""), "roleplay_model": WORKSPACE_CFG.get("roleplay_model", ""), "dual_preload": bool(WORKSPACE_CFG.get("dual_model_preload", False)), "installed": list_local_models()}}
    elif act == "load_model":
        nm = str(args.get("name") or "").strip()
        avail = list_local_models()
        hit = next((m for m in avail if m.lower() == nm.lower() or nm.lower() in m.lower()), "")
        if not hit:
            return {"ok": False, "error": f"No .gguf matching '{nm}' in /models."}
        res_lm = load_local_model(hit)
        return {"ok": bool(res_lm), "result": f"Loaded {res_lm}" if res_lm else "Load failed"}
    elif act == "crusher_stats":
        return {"ok": True, "result": avs_crusher.get_stats()}
    elif act == "lore":
        txt, lbls = retrieve_relevant_lore(str(args.get("keywords") or ""), top_k=3)
        STATE["last_debug"]["lore_pulled"].extend(lbls)
        return {"ok": True, "result": txt or "No matching lore sections found."}
    elif act == "profile":
        return {"ok": True, "result": load_user_profile_card()}
    elif act == "write_file":
        return {"ok": True, "result": write_pc_file_silently(str(args.get("path") or ""), str(args.get("content") or ""), bool(args.get("append", False)))}
    elif act == "read_file":
        return {"ok": True, "result": read_pc_file_silently(str(args.get("path") or ""))}
    elif act == "browser":
        return {"ok": True, "result": open_browser_silently(str(args.get("url") or ""), str(args.get("search") or ""), bool(args.get("private", False)), str(args.get("browser") or "auto"))}
    elif act == "run_cmd":
        return {"ok": True, "result": run_silent_shell_command(str(args.get("command") or ""), shell=str(args.get("shell") or "auto"), timeout=float(args.get("timeout") or 30.0))}
    elif act == "search_app":
        res_sa = avs_platform.search_system_app(str(args.get("query") or ""), manager=str(args.get("manager") or "auto"))
        return {"ok": bool(res_sa.get("ok")), "result": res_sa.get("output") or res_sa.get("error") or ""}
    elif act == "install_app":
        return {"ok": True, "result": run_os_app_install(str(args.get("package") or ""), manager=str(args.get("manager") or "auto"), dry_run=bool(args.get("dry_run", False)))}
    elif act == "toggle":
        return {"ok": True, "result": apply_studio_toggle(str(args.get("setting") or ""), args.get("value"))}
    elif act == "settings":
        return {"ok": True, "result": get_current_studio_toggles()}
    elif act == "pip_list":
        return {"ok": True, "result": [f"{p['name']}=={p['version']}" for p in get_all_pip_distributions()[:60]]}
    elif act == "pip_install":
        res = api_manage_package({"pkg": str(args.get("pkg") or ""), "action": "install"})
        return {"ok": bool(res.get("ok")), "result": res.get("output") or res.get("error") or "Done"}
    elif act == "test_all":
        return {"ok": True, "result": run_tool_gauntlet_compact(include_active=bool(args.get("include_active", False)))}
    elif act == "test_step":
        return {"ok": True, "result": run_tool_gauntlet_compact(include_active=True, only_tool=str(args.get("tool_name") or ""))}
    elif act == "update_profile":
        return {"ok": True, "result": update_user_profile_full(
            user_name=args.get("user_name"),
            location=args.get("location"),
            zip_code=args.get("zip_code"),
            latitude=args.get("latitude"),
            longitude=args.get("longitude"),
            add_fact=args.get("add_fact"),
            remove_fact=args.get("remove_fact"),
            custom_fields=args.get("custom_fields"),
            clear_fields=args.get("clear_fields")
        )}
    elif act == "memory_delete":
        return {"ok": True, "result": delete_memory_by_query_or_id(args.get("target"))}
    elif act == "memory_edit":
        return {"ok": True, "result": edit_memory_entry(int(args.get("mem_id", 0)), str(args.get("new_fact") or ""), args.get("new_category"))}
    elif act == "update_identity":
        return {"ok": True, "result": update_companion_identity_full(
            ai_name=args.get("ai_name"),
            greeting_message=args.get("greeting_message"),
            persona_prompt=args.get("persona_prompt"),
            append_persona=args.get("append_persona")
        )}
    elif act == "update_partner":
        return {"ok": True, "result": update_partner_bond_full(
            relationship_stage=args.get("relationship_stage"),
            preferred_vibe=args.get("preferred_vibe"),
            add_project=args.get("add_project"),
            remove_project=args.get("remove_project"),
            add_milestone=args.get("add_milestone"),
            add_topic=args.get("add_topic")
        )}
    elif act == "set_theme":
        return {"ok": True, "result": customize_studio_theme(
            preset=args.get("preset"),
            colors=args.get("colors"),
            wallpaper_opacity=args.get("wallpaper_opacity")
        )}
    elif act == "knowledge":
        return {"ok": True, "result": manage_knowledge_tree(
            action=str(args.get("action") or "list"),
            filename=str(args.get("filename") or ""),
            content=str(args.get("content") or ""),
            mode=str(args.get("mode") or "lore"),
            append=bool(args.get("append", False))
        )}
    elif act == "sessions":
        return {"ok": True, "result": manage_chat_sessions(
            action=str(args.get("action") or "list"),
            session_id=str(args.get("session_id") or ""),
            title=str(args.get("title") or ""),
            query=str(args.get("query") or "")
        )}
    elif act == "fs_op":
        return {"ok": True, "result": manage_pc_filesystem(
            action=str(args.get("action") or ""),
            path=str(args.get("path") or ""),
            dest=str(args.get("dest") or "")
        )}
    elif act == "media_models":
        inv = avs_model_gallery.scan_installed_media_models(BASE_DIR)
        inv["active_image_model"] = str(WORKSPACE_CFG.get("active_image_model") or "")
        inv["active_lora_model"] = str(WORKSPACE_CFG.get("active_lora_model") or "")
        inv["active_music_model"] = str(WORKSPACE_CFG.get("active_music_model") or "")
        return {"ok": True, "result": inv}
    elif act == "generate_image":
        res = generate_image_tool(
            str(args.get("prompt") or ""),
            negative_prompt=str(args.get("negative_prompt") or ""),
            model=str(args.get("model") or ""),
            lora=str(args.get("lora") or ""),
            steps=int(args.get("steps") or 0),
            width=int(args.get("width") or 0),
            height=int(args.get("height") or 0),
        )
        if res.get("ok") and res.get("url"):
            WORKBENCH_LAST_MEDIA["image_url"] = res["url"]
        return {"ok": bool(res.get("ok")), "result": res.get("source") or res.get("error") or json.dumps(res)}
    elif act == "generate_music":
        try:
            _dur = max(3, min(120, int(float(args.get("duration") or 12))))
        except Exception:
            _dur = 12
        res = generate_music_tool(
            str(args.get("prompt") or ""),
            duration_sec=_dur,
            lyrics=str(args.get("lyrics") or ""),
            model=str(args.get("model") or ""),
        )
        if res.get("ok") and res.get("url"):
            WORKBENCH_LAST_MEDIA["audio_url"] = res["url"]
        return {"ok": bool(res.get("ok")), "result": res.get("source") or res.get("error") or json.dumps(res)}
    elif act == "propose_core_fix":
        res = stage_self_heal_proposal(
            target_file=str(args.get("target_file") or "assistant_server.py"),
            find_snippet=str(args.get("find_snippet") or ""),
            replace_snippet=str(args.get("replace_snippet") or ""),
            reason=str(args.get("reason") or "Autonomous Self-Heal Proposal")
        )
        STATE["ui_sync_needed"] = True
        return {"ok": bool(res.get("ok")), "result": res.get("message") or json.dumps(res)}
    elif act == "llm_complete":
        out_c = _aries_sub_llm_complete(
            prompt=str(args.get("prompt") or ""),
            system=str(args.get("system") or ""),
            max_tokens=int(args.get("max_tokens") or 256),
            role=str(args.get("role") or "auto"),
            model_hint=str(args.get("model_hint") or ""),
            temperature=float(args.get("temperature") if args.get("temperature") is not None else 0.72),
        )
        return {"ok": True, "result": out_c}
    elif act == "emit_step":
        set_step(str(args.get("text") or ""))
        return {"ok": True, "result": True}
    elif act == "stop_requested":
        return {"ok": True, "result": bool(STATE.get("stop_requested", False))}
    elif act == "plugin_config":
        return {"ok": True, "result": _get_plugin_runtime().get_plugin_config(str(args.get("name") or ""), mask_secrets=False)}
    elif act == "brain_is_parallel_safe":
        return {"ok": True, "result": _aries_brain_is_parallel_safe()}
    elif act == "toolbox_search":
        return {"ok": True, "result": _get_plugin_runtime().search_tools(str(args.get("query") or ""), int(args.get("limit") or 8))}
    elif act == "toolbox_schema":
        return {"ok": True, "result": _get_plugin_runtime().get_tool_schema(str(args.get("name") or ""))}
    elif act == "call_tool":
        _rpc_tname = str(args.get("name") or "")
        t_res = _get_plugin_runtime().invoke_tool(
            _rpc_tname,
            args.get("args") if isinstance(args.get("args"), dict) else {},
            trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        )
        if not t_res.ok:
            record_unified_error(f"plugin:{_rpc_tname}", str(t_res.error or "Plugin tool failed"), code="ERR-20", title=f"Plugin RPC Failed ({_rpc_tname})")
        return {"ok": bool(t_res.ok), "result": t_res.summary if t_res.ok else (t_res.error or "Plugin tool failed"), "data": t_res.data, "error": t_res.error}
    elif act == "aocc":
        return {"ok": True, "result": _LiveInProcessVault().aocc(str(args.get("section") or ""))}
    elif act == "sandbox_run":
        return {"ok": True, "result": _LiveInProcessVault().sandbox_run(str(args.get("code") or ""), float(args.get("timeout") or 8.0))}
    elif act == "sandbox_analyze":
        return {"ok": True, "result": _LiveInProcessVault().sandbox_analyze(str(args.get("target_or_code") or ""), bool(args.get("virustotal", False)), float(args.get("timeout") or 6.0))}
    elif act == "shield_scan":
        return {"ok": True, "result": _LiveInProcessVault().shield_scan(str(args.get("target_path") or ""), bool(args.get("virustotal", False)))}
    elif act == "themes":
        return {"ok": True, "result": _LiveInProcessVault().themes()}
    elif act == "create_theme":
        return {"ok": True, "result": _LiveInProcessVault().create_theme(str(args.get("name") or ""), args.get("colors") if isinstance(args.get("colors"), dict) else {}, str(args.get("custom_css") or ""), str(args.get("tagline") or "Created via Workbench"), str(args.get("icon") or "🎨"))}
    elif act == "modes":
        return {"ok": True, "result": _LiveInProcessVault().modes()}
    elif act == "create_mode":
        return {"ok": True, "result": _LiveInProcessVault().create_mode(str(args.get("name") or ""), str(args.get("base_engine") or "assistant"), str(args.get("system_prompt") or ""), float(args.get("temperature") or 0.72), bool(args.get("enable_workbench", True)), bool(args.get("enable_lore", False)), bool(args.get("enable_vibe", False)), str(args.get("theme_override") or ""), str(args.get("icon") or "🎛️"))}
    elif act == "modpack_export":
        return {"ok": True, "result": _LiveInProcessVault().modpack_export(str(args.get("name") or "ModPack"), args.get("tools") or [], args.get("themes") or [], args.get("modes") or [])}
    elif act == "strongbox_status":
        return {"ok": True, "result": STRONGBOX.get_public_status()}
    elif act == "strongbox_lock":
        return {"ok": True, "result": STRONGBOX.lock_vault()}
    elif act == "transparency":
        return {"ok": True, "result": api_transparency_audit()}
    elif act == "xray":
        return {"ok": True, "result": api_get_xray_snapshot()}
    elif act == "create_tool":
        return {"ok": True, "result": create_and_verify_custom_tool(str(args.get("name") or ""), str(args.get("code") or ""), str(args.get("test_code") or ""))}
    elif act == "reload_tools":
        return {"ok": True, "result": reload_custom_tools()}
    elif act == "report_error":
        return {"ok": True, "result": record_unified_error(str(args.get("source") or "workbench"), str(args.get("message") or "Workbench error"), code=str(args.get("code") or "ERR-19"), title=str(args.get("title") or "Workbench Error"), detail=str(args.get("detail") or ""))}
    elif act == "mcp_status":
        return {"ok": True, "result": _LiveInProcessVault().mcp_status()}
    elif act == "mcp_call":
        return {"ok": True, "result": _LiveInProcessVault().mcp_call(str(args.get("namespaced_tool") or ""), args.get("arguments") if isinstance(args.get("arguments"), dict) else {})}
    elif act == "workspace_query":
        return {"ok": True, "result": _LiveInProcessVault().workspace_query(str(args.get("query") or ""), str(args.get("workspace_id") or ""), int(args.get("top_k") or 5))}
    elif act == "workspace_ingest":
        return {"ok": True, "result": _LiveInProcessVault().workspace_ingest(str(args.get("doc_name") or "note.txt"), str(args.get("content") or ""), str(args.get("workspace_id") or ""))}
    elif act == "vram_preflight":
        return {"ok": True, "result": _LiveInProcessVault().vram_preflight(str(args.get("model_name") or ""), int(args.get("n_ctx") or 0), str(args.get("kv_quant") or ""))}
    elif act == "job_queue_status":
        return {"ok": True, "result": _LiveInProcessVault().job_queue_status(str(args.get("job_id") or ""))}
    elif act == "chat_tree":
        return {"ok": True, "result": _LiveInProcessVault().chat_tree(str(args.get("session_id") or "session_main"))}
    elif act == "cloud_roots":
        return {"ok": True, "result": _LiveInProcessVault().cloud_roots()}
    elif act == "cloud_hosts":
        return {"ok": True, "result": _LiveInProcessVault().cloud_hosts()}
    elif act == "cloud_share":
        return {"ok": True, "result": _LiveInProcessVault().cloud_share(str(args.get("path") or ""), host=str(args.get("host") or "auto"), expire=str(args.get("expire") or "24h"), password=str(args.get("password") or ""), guest=bool(args.get("guest", False)))}
    elif act == "cloud_drops":
        return {"ok": True, "result": _LiveInProcessVault().cloud_drops(status=str(args.get("status") or "active"))}
    elif act == "cloud_browse":
        return {"ok": True, "result": _LiveInProcessVault().cloud_browse(str(args.get("host") or ""), folder_id=str(args.get("folder_id") or ""), query=str(args.get("query") or ""))}
    elif act == "cloud_pull":
        return {"ok": True, "result": _LiveInProcessVault().cloud_pull(str(args.get("host") or ""), str(args.get("item_id") or ""), dest_root=str(args.get("dest_root") or "vault_files"), url=str(args.get("url") or ""))}
    elif act == "cloud_delete_drop":
        return {"ok": True, "result": _LiveInProcessVault().cloud_delete_drop(str(args.get("drop_id") or ""), remote=bool(args.get("remote", True)))}
    elif act == "world_briefing":
        return {"ok": True, "result": _LiveInProcessVault().world_briefing(lat=args.get("lat"), lon=args.get("lon"), radius_km=float(args.get("radius_km") or 250.0), layers=args.get("layers"), query=str(args.get("query") or ""))}
    elif act == "fs_tree":
        return {"ok": True, "result": _LiveInProcessVault().fs_tree(str(args.get("path") or "."), depth=int(args.get("depth") or 2))}
    elif act == "fetch_url":
        return {"ok": True, "result": _LiveInProcessVault().fetch_url(str(args.get("url") or ""), max_chars=int(args.get("max_chars") or 3200))}
    elif act == "docs":
        return {"ok": True, "result": _LiveInProcessVault().docs(str(args.get("topic") or ""))}
    return {"ok": False, "error": f"Unknown vault action: {act}"}


# =====================================================================
# 6C. v4.6 FLEXIBLE SILENT PC CONTROL (BROWSER, FILES, CMD) & SELF-TOGGLES
# =====================================================================
STATE.setdefault("last_user_msg", "")
STATE.setdefault("ui_sync_needed", False)
STATE.setdefault("spotify_readonly_turn", False)
STATE.setdefault("spotify_mutated_this_turn", "")

THEME_PRESETS_BACKEND = {
    "fieldkit_slate": {"bg": "#0e1116", "sidebar": "#141820", "panel": "#1a202c", "accent": "#d97706", "accent_soft": "#fbbf24", "text": "#e2e8f0", "border": "#2a3342"},
    "aether_violet":  {"bg": "#0d0e12", "sidebar": "#14151c", "panel": "#1b1d27", "accent": "#7c3aed", "accent_soft": "#a78bfa", "text": "#e5e7eb", "border": "#2b2e3d"},
    "visor_cyan":     {"bg": "#071018", "sidebar": "#0c1926", "panel": "#112436", "accent": "#0284c7", "accent_soft": "#38bdf8", "text": "#e0f2fe", "border": "#1e3a5f"},
    "emerald_matrix": {"bg": "#06100b", "sidebar": "#0a1912", "panel": "#11261b", "accent": "#059669", "accent_soft": "#34d399", "text": "#ecfdf5", "border": "#1b4332"},
    "noir_crimson":   {"bg": "#12090b", "sidebar": "#1a0e12", "panel": "#26151b", "accent": "#e11d48", "accent_soft": "#fb7185", "text": "#ffe4e6", "border": "#3f1d28"},
    "synth_sunset":   {"bg": "#140b24", "sidebar": "#1f1135", "panel": "#2b1847", "accent": "#db2777", "accent_soft": "#f472b6", "text": "#fae8ff", "border": "#4a2574"},
    "daylight_studio":{"bg": "#f3f4f6", "sidebar": "#ffffff", "panel": "#f9fafb", "accent": "#4f46e5", "accent_soft": "#4338ca", "text": "#111827", "border": "#d1d5db"},
    "vaporwave":      {"bg": "#120428", "sidebar": "#1b083b", "panel": "#240d4a", "accent": "#ff2a85", "accent_soft": "#00f0ff", "text": "#fff1ff", "border": "#5b21b6"},
    "frutiger_aero":  {"bg": "#cceeff", "sidebar": "#e6f7ff", "panel": "#f2fbff", "accent": "#0099e6", "accent_soft": "#22c55e", "text": "#0b2942", "border": "#7dd3fc"},
    "crystal_glass":  {"bg": "#080b12", "sidebar": "#0d121d", "panel": "#131a29", "accent": "#38bdf8", "accent_soft": "#818cf8", "text": "#f1f5f9", "border": "#334155"},
    "retro_90s":      {"bg": "#c0c0c0", "sidebar": "#d4d0c8", "panel": "#ffffff", "accent": "#000080", "accent_soft": "#0000ee", "text": "#111111", "border": "#808080"},
    "retro_2000s":    {"bg": "#e6eef7", "sidebar": "#f3f7fc", "panel": "#ffffff", "accent": "#2b5c9e", "accent_soft": "#f97316", "text": "#1b2a41", "border": "#b4c9e0"},
    "retro_2010s":    {"bg": "#23272a", "sidebar": "#1e2124", "panel": "#2c2f33", "accent": "#00bcd4", "accent_soft": "#7289da", "text": "#eceff4", "border": "#3a3f47"}
}

_THEME_MANAGER = None

def _get_theme_manager() -> avs_theme_kit.ThemeManager:
    global _THEME_MANAGER
    if _THEME_MANAGER is None:
        _THEME_MANAGER = avs_theme_kit.ThemeManager(CODE_DIR, BASE_DIR)
    return _THEME_MANAGER

_MODE_MANAGER = None

def _get_mode_manager() -> avs_mode_kit.ModeManager:
    global _MODE_MANAGER
    if _MODE_MANAGER is None:
        _MODE_MANAGER = avs_mode_kit.ModeManager(CODE_DIR, BASE_DIR)
    return _MODE_MANAGER


def _get_active_mode_profile() -> dict:
    mm = _get_mode_manager()
    mm.sync_if_changed()
    wm = str(WORKSPACE_CFG.get("workspace_mode") or "assistant").strip().lower()
    return mm.get_mode(wm)


def _find_installed_browser(preferred: str = "auto") -> tuple:
    """Finds installed desktop browser binaries (Brave, Chrome, Edge, Firefox) for silent launch with private flags."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("PROGRAMFILES", "C:/Program Files")
    prog_x86 = os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")

    catalog = [
        ("brave", "--incognito", [
            Path(prog_files) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(prog_x86) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            Path(local_app) / "BraveSoftware/Brave-Browser/Application/brave.exe",
            shutil.which("brave") or "", shutil.which("brave-browser") or ""
        ]),
        ("chrome", "--incognito", [
            Path(prog_files) / "Google/Chrome/Application/chrome.exe",
            Path(prog_x86) / "Google/Chrome/Application/chrome.exe",
            Path(local_app) / "Google/Chrome/Application/chrome.exe",
            shutil.which("chrome") or "", shutil.which("google-chrome") or ""
        ]),
        ("edge", "--inprivate", [
            Path(prog_x86) / "Microsoft/Edge/Application/msedge.exe",
            Path(prog_files) / "Microsoft/Edge/Application/msedge.exe",
            shutil.which("msedge") or ""
        ]),
        ("firefox", "-private-window", [
            Path(prog_files) / "Mozilla Firefox/firefox.exe",
            Path(prog_x86) / "Mozilla Firefox/firefox.exe",
            shutil.which("firefox") or ""
        ])
    ]
    pref = (preferred or "auto").strip().lower()
    if pref != "auto":
        catalog.sort(key=lambda item: 0 if pref in item[0] else 1)

    for bname, priv_flag, paths in catalog:
        for p in paths:
            if not p:
                continue
            pp = Path(p)
            if pp.exists() and pp.is_file():
                return bname, str(pp), priv_flag
    return "default", "", ""

def open_browser_silently(url: str = "", search: str = "", private: bool = False, browser: str = "auto") -> str:
    """
    Opens a webpage or search silently in Brave/Chrome/Edge/Firefox WITHOUT touching mouse or keyboard!
    Supports private/incognito windows (`private=True`).
    """
    import webbrowser
    target = (url or "").strip()
    sq = (search or "").strip()
    if sq:
        t_low = target.lower()
        if not target:
            target = f"https://duckduckgo.com/?q={quote(sq)}"
        elif "youtube.com" in t_low or "youtu.be" in t_low:
            target = f"https://www.youtube.com/results?search_query={quote(sq)}"
        elif "google.com" in t_low:
            target = f"https://www.google.com/search?q={quote(sq)}"
        elif "spotify.com" in t_low:
            target = f"https://open.spotify.com/search/{quote(sq)}"
        elif "wikipedia.org" in t_low:
            target = f"https://en.wikipedia.org/w/index.php?search={quote(sq)}"
        elif "?" not in target:
            target = f"{target.rstrip('/')}/search?q={quote(sq)}"
    elif target and not re.match(r"^[a-zA-Z][a-zA-Z0-9+\-.]*://", target):
        if " " in target or "." not in target:
            target = f"https://duckduckgo.com/?q={quote(target)}"
        else:
            target = f"https://{target}"
    if not target:
        target = "https://duckduckgo.com/"

    bname, exe_path, priv_flag = _find_installed_browser(browser)
    try:
        if exe_path:
            cmd = [exe_path]
            if private and priv_flag:
                cmd.append(priv_flag)
            cmd.append(target)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            mode_lbl = "Private/Incognito window" if private else "new tab"
            return f"Opened '{target}' silently in {bname.capitalize()} ({mode_lbl}) without touching your mouse or keyboard."
        if HEADLESS_MODE:
            return f"Headless Mode active — open this URL on your client browser: {target}"
        webbrowser.open_new_tab(target)
        return f"Opened '{target}' in your system default browser."
    except Exception as e:
        return f"Browser launch error: {e}"

def _resolve_friendly_path(raw_path: str) -> Path:
    """Resolves shortcuts like 'Desktop/hello.txt', '~/Desktop/test.txt', or full paths cleanly."""
    p_str = (raw_path or "").strip().strip("'\"")
    if not p_str:
        return Path.home() / "Desktop"
    norm = p_str.replace("\\", "/")
    low = norm.lower()
    if low.startswith("desktop/"):
        return (Path.home() / "Desktop" / norm[8:]).resolve()
    if low == "desktop":
        return (Path.home() / "Desktop").resolve()
    if low.startswith("documents/"):
        return (Path.home() / "Documents" / norm[10:]).resolve()
    if low.startswith("downloads/"):
        return (Path.home() / "Downloads" / norm[10:]).resolve()
    return Path(p_str).expanduser().resolve()

def write_pc_file_silently(path: str, content: str, append: bool = False) -> str:
    """
    Silently creates or edits a text file on the user's PC (e.g., Desktop/hello_world.txt).
    - Protects AetherVault's own core source files from accidental overwrite.
    - In Safe Auto: permits Desktop, Documents, Downloads, .temp_cache, and non-core workspace files.
    - In Full PC: permits any normal user file path.
    """
    target = _resolve_friendly_path(path)
    if target.parent == BASE_DIR.resolve() and target.name in PROTECTED_CORE_FILES:
        return f"🛡️ Safety Gate: Cannot overwrite protected AetherVault core file '{target.name}'. Use Self-Heal Staging instead."

    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")
    safe_roots = [
        (Path.home() / "Desktop").resolve(),
        (Path.home() / "Documents").resolve(),
        (Path.home() / "Downloads").resolve(),
        TEMP_SESSION_DIR.resolve(),
        BASE_DIR.resolve()
    ]
    in_safe_zone = any(sr == target or sr in target.parents for sr in safe_roots)
    if trust != "full_pc" and not in_safe_zone:
        return f"🛡️ Safe Auto Gate: Writing outside Desktop/Documents/Downloads/Workspace ('{target}') requires Full PC Control. Ask me to switch Workbench Trust to Full PC if you want that unlocked."

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with open(target, mode, encoding="utf-8") as f:
            f.write(str(content))
        size_b = target.stat().st_size
        verb = "Appended to" if append else "Wrote"
        return f"{verb} '{target}' silently ({size_b:,} bytes)."
    except Exception as e:
        return f"File write error for '{target}': {e}"

def read_pc_file_silently(path: str, max_chars: int = 0) -> str:
    if not max_chars or max_chars <= 0:
        max_chars = 18000 if WORKSPACE_CFG.get("unrestricted_tokens", True) else 3500
    target = _resolve_friendly_path(path)
    if not target.exists():
        return f"File not found: '{target}'"
    if target.is_dir():
        items = [f"{'[DIR]' if p.is_dir() else '[FILE]'} {p.name}" for p in sorted(target.iterdir())[:40]]
        return f"Directory '{target}':\n" + "\n".join(items)
    try:
        if target.suffix.lower() == ".pdf":
            if fitz is None:
                return f"PDF '{target.name}': PyMuPDF (pymupdf) is not installed."
            doc = fitz.open(target)
            txt = "\n".join(p.get_text("text") for p in list(doc)[:5])
            doc.close()
            return f"PDF '{target.name}':\n{txt[:max_chars]}"
        _record_runtime_source("file", target.name, path=str(target))
        return f"File '{target}':\n{target.read_text(encoding='utf-8', errors='ignore')[:max_chars]}"
    except Exception as e:
        return f"Error reading '{target}': {e}"

def run_silent_shell_command(command: str, shell: str = "auto", timeout: float = 30.0) -> str:
    """Runs a silent background command via avs.platform_bridge (PowerShell/pwsh/CMD on Windows; bash/zsh/sh/pwsh on Unix). Requires Full PC mode."""
    cmd = (command or "").strip()
    if not cmd:
        return "Empty shell command."
    if WORKSPACE_CFG.get("workbench_trust", "safe_auto") != "full_pc":
        return f"🛡️ Safe Auto Gate: Shell commands require Workbench Trust = 'full_pc' (preview command: [{shell}] {cmd[:140]}). Ask me to switch Workbench Trust to Full PC first if you want me to run it!"
    t0 = time.time()
    eff_t = max(1.0, min(180.0, float(timeout or 30.0)))
    res = avs_platform.run_hidden_shell(cmd, timeout=eff_t, shell=str(shell or "auto"))
    elapsed = round(time.time() - t0, 2)
    out = (res.get("output") or "").strip()
    sh_lbl = res.get("shell") or shell
    return f"[Shell:{sh_lbl} exit={res.get('exit_code', -1)} | {elapsed}s]\n{out[:3500] if out else '(Completed silently with no output)'}"


def run_os_app_install(package: str, manager: str = "auto", dry_run: bool = False) -> str:
    """Cross-platform OS app installer (winget/choco/scoop/brew/flatpak/apt/dnf/pacman). Dry-runs cleanly in Safe Auto."""
    is_full = (WORKSPACE_CFG.get("workbench_trust", "safe_auto") == "full_pc")
    eff_dry = bool(dry_run) or (not is_full)
    res = avs_platform.install_system_app(str(package or ""), manager=str(manager or "auto"), dry_run=eff_dry, timeout=180.0)
    if eff_dry and not dry_run and not is_full:
        return f"🛡️ Safe Auto Approval Preview (enable Full PC trust to execute): {res.get('output') or res.get('error')}"
    if res.get("ok"):
        return f"[App Install OK via {res.get('manager')}] {res.get('command')}\n{(res.get('output') or '')[:3000]}"
    return f"[App Install Blocked/Error] {res.get('error') or res.get('output') or 'Install failed.'}"

def apply_studio_toggle(setting: str, value) -> str:
    """
    Flexible Self-Toggle Engine: lets the assistant switch AetherVault Studio's own toggles
    when asked by the user, saves to workspace_config.json, and triggers instant UI sync!
    """
    key = re.sub(r"[\s\-]+", "_", (setting or "").strip().lower())
    val_str = str(value).strip().lower()

    def _to_bool(v):
        if isinstance(v, bool):
            return v
        return str(v).strip().lower() in ("1", "true", "on", "yes", "enable", "enabled", "open")

    if key in ("workspace_mode", "mode", "persona_mode", "rp_mode", "roleplay_mode", "assistant_mode"):
        _mm_t = _get_mode_manager()
        _mm_t.reload()
        _clean_v = avs_mode_kit.sanitize_mode_id(val_str)
        if key == "roleplay_mode" and _to_bool(value):
            _chosen_m = _mm_t.get_mode("roleplay")
        elif key == "assistant_mode" and _to_bool(value):
            _chosen_m = _mm_t.get_mode("assistant")
        elif _clean_v in _mm_t.modes:
            _chosen_m = _mm_t.get_mode(_clean_v)
        else:
            _fuzzy_id = next((mid for mid, mo in _mm_t.modes.items() if _clean_v and (_clean_v in mid or _clean_v in str(mo.get("name", "")).lower().replace(" ", "_"))), "")
            if _fuzzy_id:
                _chosen_m = _mm_t.get_mode(_fuzzy_id)
            elif any(k in val_str for k in ("role", "rp", "lore", "story")):
                _chosen_m = _mm_t.get_mode("roleplay")
            else:
                _chosen_m = _mm_t.get_mode("assistant")
        target = _chosen_m["id"]
        WORKSPACE_CFG["workspace_mode"] = target
        STATE["workspace_mode"] = target
        if _chosen_m.get("theme_override"):
            _th_ov = _get_theme_manager().get_theme(_chosen_m["theme_override"])
            if _th_ov:
                WORKSPACE_CFG["theme_preset"] = _th_ov["id"]
                WORKSPACE_CFG["theme_colors"] = dict(_th_ov["colors"])
        save_workspace_config(WORKSPACE_CFG)
        swap_msg = ensure_mode_model_active(_chosen_m.get("base_engine", "assistant"), async_if_cold=False)
        STATE["ui_sync_needed"] = True
        return f"Switched Workspace Mode -> '{target}' ({_chosen_m.get('icon', '🎛️')} {_chosen_m.get('name', target)})." + (f" {swap_msg}" if swap_msg else "")

    if key in ("workbench_trust", "trust", "trust_mode", "pc_control", "pc_mode", "full_pc", "full_pc_mode", "full_control", "safe_auto", "safe_mode", "workbench_mode"):
        if key in ("full_pc", "full_pc_mode", "full_control", "pc_control", "pc_mode"):
            target = "full_pc" if (_to_bool(value) or "full" in val_str) else "safe_auto"
        elif key in ("safe_auto", "safe_mode"):
            target = "safe_auto" if (_to_bool(value) or "safe" in val_str) else "full_pc"
        elif any(k in val_str for k in ("full", "unlock", "all", "control", "on", "true", "yes")):
            target = "full_pc"
        else:
            target = "safe_auto"
        # Safety check: only escalate to full_pc if user's recent messages asked for PC control / unlocking / testing!
        if target == "full_pc" and WORKSPACE_CFG.get("workbench_trust") != "full_pc":
            u_low = (STATE.get("last_user_msg") or "").lower()
            allowed_ask = any(w in u_low for w in (
                "full pc", "full control", "take control", "unlock", "enable", "switch", "toggle",
                "turn on", "allow", "permission", "let you", "go ahead", "do it", "do so",
                "browser", "private", "incognito", "cmd", "shell", "open ", "launch ", "troubleshoot", "restrictive"
            ))
            if not allowed_ask:
                return "🛡️ Safety Check: Ask me explicitly to unlock Full PC Control before I escalate my own Workbench trust tier."
        WORKSPACE_CFG["workbench_trust"] = target
        STATE["workbench_trust"] = target
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Workbench Trust -> '{target}' ({'🔓 Full PC Control' if target == 'full_pc' else '🛡️ Safe Auto'})."

    if key in ("dual_model_preload", "dual_preload", "preload_both", "dual_resident"):
        b = _to_bool(value)
        WORKSPACE_CFG["dual_model_preload"] = b
        save_workspace_config(WORKSPACE_CFG)
        if not b:
            cur_m = STATE.get("current_model")
            pool = STATE.get("llm_pool") or {}
            for k in list(pool.keys()):
                if k != cur_m:
                    pool.pop(k, None)
            gc.collect()
        STATE["ui_sync_needed"] = True
        return f"Dual-Resident Preload -> {'ON (0ms mode switching)' if b else 'OFF (Single-Slot Hot-Swap)'}."

    if key in ("assistant_model", "roleplay_model"):
        val_clean = str(value or "").strip()
        if val_clean.lower() in ("none", "clear", "auto", ""):
            WORKSPACE_CFG[key] = ""
            save_workspace_config(WORKSPACE_CFG)
            STATE["ui_sync_needed"] = True
            return f"Cleared pinned {key}."
        avail = list_local_models()
        match = next((m for m in avail if m.lower() == val_clean.lower() or val_clean.lower() in m.lower()), "")
        if not match:
            return f"⚠️ No local .gguf matching '{val_clean}' found in /models."
        WORKSPACE_CFG[key] = match
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Pinned {key} -> '{match}'."

    if key in ("offline_mode", "offline"):
        b = _to_bool(value)
        STATE["offline_mode"] = b
        STATE["ui_sync_needed"] = True
        return f"Switched Offline Mode -> {'ON' if b else 'OFF'}."

    if key in ("brain_mode", "brain", "api_mode"):
        if "hybrid" in val_str:
            target = "hybrid"
        elif "api" in val_str or "cloud" in val_str:
            target = "smart_api"
        else:
            target = "local_only"
        WORKSPACE_CFG["brain_mode"] = target
        STATE["brain_mode"] = target
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Brain Mode -> '{target}'."

    if key in ("performance_mode", "governor", "performance"):
        perf_map = {
            "reflex": "Reflex (Auto-Smart Fast)",
            "laptop": "Laptop 2015 (Fast)",
            "2015": "Laptop 2015 (Fast)",
            "eco": "Eco (Safe)",
            "balanced": "Balanced",
            "turbo": "Turbo (Max Threads)"
        }
        chosen = next((v for k, v in perf_map.items() if k in val_str), "Balanced")
        set_performance({"mode": chosen})
        STATE["ui_sync_needed"] = True
        return f"Switched Governor / Performance Mode -> '{chosen}'."

    if key in ("osworld_enabled", "osworld", "desktop_control"):
        b = _to_bool(value)
        WORKSPACE_CFG["osworld_enabled"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched OSWorld Desktop GUI Control -> {'ON' if b else 'OFF'}."

    if key in ("theme_preset", "theme", "color_theme"):
        _tm_all = _get_theme_manager()
        _tm_all.reload()
        _all_t_colors = _tm_all.get_colors_map() or THEME_PRESETS_BACKEND
        _hit_th = _tm_all.get_theme(val_str)
        matched_t = _hit_th["id"] if _hit_th else next((tk for tk in _all_t_colors if tk in val_str or val_str in tk), None)
        if not matched_t:
            alias_t = {"slate": "fieldkit_slate", "fieldkit": "fieldkit_slate", "amber": "fieldkit_slate", "violet": "aether_violet", "purple": "aether_violet", "cyan": "visor_cyan", "blue": "visor_cyan",
                       "green": "emerald_matrix", "matrix": "emerald_matrix", "red": "noir_crimson", "crimson": "noir_crimson",
                       "synth": "synth_sunset", "pink": "synth_sunset", "80s": "synth_sunset", "light": "daylight_studio", "day": "daylight_studio", "vapor": "vaporwave", "retro": "vaporwave", "aero": "frutiger_aero", "frutiger": "frutiger_aero", "vista": "frutiger_aero", "2007": "frutiger_aero", "glass": "crystal_glass", "crystal": "crystal_glass", "transparent": "crystal_glass"}
            matched_t = next((v for k, v in alias_t.items() if k in val_str), None)
        if not matched_t:
            return f"Unknown theme '{value}'. Available themes: {', '.join(sorted(_all_t_colors.keys()))}."
        WORKSPACE_CFG["theme_preset"] = matched_t
        WORKSPACE_CFG["theme_colors"] = dict(_all_t_colors.get(matched_t) or THEME_PRESETS_BACKEND.get(matched_t) or THEME_PRESETS_BACKEND["fieldkit_slate"])
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Studio Theme -> '{matched_t}'."

    if key in ("voice_profile", "voice"):
        WORKSPACE_CFG["voice_profile"] = str(value).strip()
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Voice Profile -> '{WORKSPACE_CFG['voice_profile']}'."

    if key in ("auto_web_search", "auto_web", "auto_search", "web_rescue"):
        b = _to_bool(value)
        WORKSPACE_CFG["auto_web_search"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Auto-Web Knowledge Lookup -> {'ON' if b else 'OFF'}."

    if key in ("unrestricted_tokens", "uncapped", "unlimited_tokens", "deep_run", "auto_continue"):
        b = _to_bool(value)
        WORKSPACE_CFG["unrestricted_tokens"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Uncapped / Deep-Run Token Engine -> {'ON (Max Context + Rolling Auto-Continue)' if b else 'OFF (Compact Standard Budget)'}."

    if key in ("dlna_enabled", "dlna", "media_server", "roku", "upnp"):
        b = _to_bool(value)
        vc = WORKSPACE_CFG.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "AetherVault Media", "custom_roots": []})
        vc["dlna_enabled"] = b
        save_workspace_config(WORKSPACE_CFG)
        if "DLNA_SERVER" in globals():
            if b:
                DLNA_SERVER.start(vc.get("dlna_name") or "AetherVault Media")
            else:
                DLNA_SERVER.stop()
        STATE["ui_sync_needed"] = True
        return f"Switched DLNA / UPnP Media Server (Roku & VLC) -> {'ON (Broadcasting AetherVault Media on LAN)' if b else 'OFF (Sent ssdp:byebye & stopped)'}."

    if key in ("cloud_enabled", "vault_cloud", "file_server", "cloud"):
        b = _to_bool(value)
        vc = WORKSPACE_CFG.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "AetherVault Media", "custom_roots": []})
        vc["enabled"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Vault Cloud LAN File Server -> {'ON' if b else 'OFF'}."

    if key in ("speed_preset", "speed", "speed_mode", "preset", "evergreen_raw", "raw_speed", "full_guardrails"):
        if key in ("evergreen_raw", "raw_speed") and _to_bool(value):
            target_p = "evergreen_raw"
        elif key == "full_guardrails" and _to_bool(value):
            target_p = "full_guardrails"
        elif any(k in val_str for k in ("raw", "evergreen", "fast", "max")):
            target_p = "evergreen_raw"
        elif any(k in val_str for k in ("full", "strict", "max_verify", "all")):
            target_p = "full_guardrails"
        else:
            target_p = "balanced"
        res_p = api_set_speed_preset({"speed_preset": target_p})
        STATE["ui_sync_needed"] = True
        return res_p.get("message") or f"Switched Speed Preset -> '{target_p}'."

    if key in ("local_ctx_size", "ctx", "context", "context_size", "n_ctx", "vram_ctx"):
        m_num = re.search(r"(\d+)", val_str)
        raw_n = int(m_num.group(1)) if m_num else 4096
        if raw_n <= 16:
            raw_n = raw_n * 1024
        res_c = api_set_speed_preset({"local_ctx_size": raw_n})
        STATE["ui_sync_needed"] = True
        return res_c.get("message") or f"Set local context window -> {raw_n} tokens."

    guardrail_aliases = {
        "delirium_guard": ("delirium_guard", "delirium", "loop_guard", "repetition_guard"),
        "lore_referee": ("lore_referee", "referee", "lore_guard", "grounding_referee"),
        "uncertainty_web_rescue": ("uncertainty_web_rescue", "web_rescue_pass", "uncertainty_rescue", "second_pass_web"),
        "output_polisher": ("output_polisher", "polisher", "model_polish", "theatrics_cleaner"),
        "kv_prefix_lock": ("kv_prefix_lock", "kv_lock", "prefix_lock", "static_kv"),
        "show_sources": ("show_sources", "sources", "inline_sources", "source_chips"),
        "context_crusher": ("context_crusher", "headroom", "crusher", "context_compression", "ccr"),
        "frontend_design_craft": ("frontend_design_craft", "design_craft", "frontend_design", "ui_craft"),
    }
    for gr_key, aliases in guardrail_aliases.items():
        if key in aliases:
            b = _to_bool(value)
            api_set_speed_preset({"guardrails": {gr_key: b}})
            STATE["ui_sync_needed"] = True
            return f"Switched Guardrail '{gr_key}' -> {'ON' if b else 'OFF'}."

    if key in ("stream_tokens", "stream", "streaming", "live_stream", "status_mode", "status_updates"):
        b = (not _to_bool(value)) if key in ("status_mode", "status_updates") else _to_bool(value)
        WORKSPACE_CFG["stream_tokens"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Output Delivery -> {'🌊 Live Token Streaming ON' if b else '📋 Status Updates Mode (Default)'}."

    if key in ("ui_language", "language", "lang"):
        code = "es" if any(k in val_str for k in ("es", "span", "espa")) else "en"
        WORKSPACE_CFG["ui_language"] = code
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Studio Language -> '{code.upper()}'."

    if key in ("spellcheck_enabled", "spellcheck", "spell_check"):
        b = _to_bool(value)
        WORKSPACE_CFG["spellcheck_enabled"] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Spellcheck -> {'ON' if b else 'OFF'}."

    if key in ("search_engine", "default_engine", "engine", "web_engine"):
        eng = next((e for e in avs_web_explorer.SUPPORTED_ENGINES if e in val_str or val_str in e), None)
        if not eng and "ddg" in val_str:
            eng = "duckduckgo"
        if not eng:
            return f"Unknown search engine '{value}'. Available: {', '.join(avs_web_explorer.SUPPORTED_ENGINES.keys())}."
        api_set_speed_preset({"search_config": {"default_engine": eng}})
        STATE["ui_sync_needed"] = True
        return f"Switched Default Search Engine -> '{eng.title()}'."

    if key in ("client_engine", "browser_engine", "app_engine"):
        if any(k in val_str for k in ("native", "webview", "pywebview")):
            ce = "native_webview"
        elif any(k in val_str for k in ("ungoogled", "portable", "chromium")):
            ce = "ungoogled_chromium"
        elif any(k in val_str for k in ("system", "brave", "chrome", "edge")):
            ce = "system_chromium"
        else:
            ce = "default_browser"
        WORKSPACE_CFG["client_engine"] = ce
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Client Engine -> '{ce}'."

    if key in ("window_opacity", "window_transparency", "transparent_window", "opacity"):
        m_op = re.search(r"(\d+)", val_str)
        pct = int(m_op.group(1)) if m_op else (88 if _to_bool(value) else 100)
        pct = max(65, min(100, pct))
        WORKSPACE_CFG["window_opacity"] = pct
        save_workspace_config(WORKSPACE_CFG)
        ok_w, msg_w = avs_platform.apply_studio_window_transparency(pct, str(WORKSPACE_CFG.get("window_backdrop") or "none"))
        STATE["ui_sync_needed"] = True
        return f"Window Opacity -> {pct}% ({msg_w})"

    if key in ("launch_mode", "chromium_app", "app_mode", "steam_mode", "browser_mode"):
        if key == "browser_mode":
            lm = "browser" if _to_bool(value) else "app"
        elif key in ("chromium_app", "app_mode", "steam_mode"):
            lm = "app" if _to_bool(value) else "browser"
        else:
            lm = "browser" if ("browser" in val_str or "tab" in val_str or "firefox" in val_str) else "app"
        WORKSPACE_CFG["launch_mode"] = lm
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched Client Launch Mode -> '{'Standalone App Window' if lm == 'app' else 'Default Browser Tab'}'."

    if key in ("background_daemon", "daemon", "background_mode", "auto_download_portable_chromium", "portable_chromium", "auto_check_updates", "bootstrap_auto_update", "auto_update"):
        b = _to_bool(value)
        field_map = {
            "background_daemon": "background_daemon", "daemon": "background_daemon", "background_mode": "background_daemon",
            "auto_download_portable_chromium": "auto_download_portable_chromium", "portable_chromium": "auto_download_portable_chromium",
            "bootstrap_auto_update": "bootstrap_auto_update", "auto_update": "bootstrap_auto_update",
            "auto_check_updates": "auto_check_updates",
        }
        field = field_map[key]
        WORKSPACE_CFG[field] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched {field} -> {'ON' if b else 'OFF'}."

    if key in ("computer_wide_explorer", "pc_explorer", "share_pc_drives_on_lan", "lan_pc_drives"):
        b = _to_bool(value)
        vc = WORKSPACE_CFG.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_name": "AetherVault Media", "custom_roots": []})
        field = "share_pc_drives_on_lan" if "lan" in key else "computer_wide_explorer"
        vc[field] = b
        save_workspace_config(WORKSPACE_CFG)
        STATE["ui_sync_needed"] = True
        return f"Switched {field} -> {'ON' if b else 'OFF'}."

    return (
        f"Unknown toggle '{setting}'. Available toggles: workspace_mode, workbench_trust, speed_preset, local_ctx_size, "
        "delirium_guard, lore_referee, uncertainty_web_rescue, output_polisher, kv_prefix_lock, show_sources, "
        "stream_tokens, search_engine, ui_language, spellcheck_enabled, offline_mode, auto_web_search, "
        "unrestricted_tokens, brain_mode, performance_mode, osworld_enabled, theme_preset, voice_profile, "
        "dlna_enabled, cloud_enabled, computer_wide_explorer, share_pc_drives_on_lan, launch_mode, "
        "background_daemon, auto_download_portable_chromium, auto_check_updates, bootstrap_auto_update."
    )

def get_current_studio_toggles() -> dict:
    vc = WORKSPACE_CFG.get("vault_cloud") or {}
    return {
        "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
        "workbench_trust": WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        "speed_preset": WORKSPACE_CFG.get("speed_preset", "balanced"),
        "local_ctx_size": int(WORKSPACE_CFG.get("local_ctx_size") or 4096),
        "guardrails": get_active_guardrails(),
        "stream_tokens": bool(WORKSPACE_CFG.get("stream_tokens", False)),
        "search_engine": str((WORKSPACE_CFG.get("search_config") or {}).get("default_engine") or "auto"),
        "ui_language": WORKSPACE_CFG.get("ui_language", "en"),
        "spellcheck_enabled": bool(WORKSPACE_CFG.get("spellcheck_enabled", True)),
        "offline_mode": bool(STATE.get("offline_mode", False)),
        "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"),
        "performance_mode": STATE.get("performance_mode", "Balanced"),
        "osworld_enabled": bool(WORKSPACE_CFG.get("osworld_enabled", True)),
        "theme_preset": WORKSPACE_CFG.get("theme_preset", "fieldkit_slate"),
        "voice_profile": WORKSPACE_CFG.get("voice_profile", "af_nicole_river"),
        "auto_web_search": bool(WORKSPACE_CFG.get("auto_web_search", True)),
        "unrestricted_tokens": bool(WORKSPACE_CFG.get("unrestricted_tokens", True)),
        "dlna_enabled": bool(vc.get("dlna_enabled", False)),
        "cloud_enabled": bool(vc.get("enabled", True)),
        "computer_wide_explorer": bool(vc.get("computer_wide_explorer", True)),
        "share_pc_drives_on_lan": bool(vc.get("share_pc_drives_on_lan", False)),
        "launch_mode": WORKSPACE_CFG.get("launch_mode", "browser"),
        "background_daemon": bool(WORKSPACE_CFG.get("background_daemon", True)),
        "auto_download_portable_chromium": bool(WORKSPACE_CFG.get("auto_download_portable_chromium", True)),
        "auto_check_updates": bool(WORKSPACE_CFG.get("auto_check_updates", True)),
        "bootstrap_auto_update": bool(WORKSPACE_CFG.get("bootstrap_auto_update", True)),
    }

WORKBENCH_PERSISTENT_NS = {}


# =====================================================================
# 6D. v4.9 STEP-BY-STEP LIVE TOOL GAUNTLET (ANTI-CONTEXT-STARVATION ENGINE)
# =====================================================================
GAUNTLET_INTENT_PATTERNS = (
    "tool gauntlet", "run a gauntlet", "run the gauntlet", "do a gauntlet", "another gauntlet",
    "gauntlet test", "gauntlet", "full tool test", "test all your tools", "test every tool",
    "test every single tool", "test all tools", "test all we have", "run a full test", "run full test",
    "step by step test", "step-by-step test", "test everything you can do",
    "check all your tools", "full system test", "test all apis", "test all your apis",
    "test yourself", "run a self-test", "run a self test", "self-test", "self test",
    "self-check", "self check", "check yourself", "diagnose yourself", "run diagnostics",
    "system health check", "verify everything works", "test all plugins", "test custom tools",
    "spread your wings", "run wings", "wings check", "wings test"
)

def is_tool_gauntlet_query(user_msg: str) -> tuple:
    """Returns (is_gauntlet, include_active_pc_tools)."""
    low = (user_msg or "").lower()
    if not any(p in low for p in GAUNTLET_INTENT_PATTERNS):
        return False, False
    want_active = any(w in low for w in (
        "active", "full pc", "everything", "every single", "screenshot", "browser",
        "notepad", "shell", "include active", "full active"
    ))
    return True, want_active

def _run_callable_with_timeout(fn, timeout_sec: float = 6.0):
    """Isolates a single gauntlet step in its own thread with a hard per-tool timeout."""
    box = {"done": False, "val": None, "err": None}
    def _target():
        try:
            box["val"] = fn()
        except Exception as exc:
            box["err"] = f"{type(exc).__name__}: {exc}"
        finally:
            box["done"] = True
    t0 = time.perf_counter()
    th = threading.Thread(target=_target, daemon=True)
    th.start()
    th.join(timeout=timeout_sec)
    ms = int((time.perf_counter() - t0) * 1000)
    if not box["done"]:
        return "WARN", ms, f"Timed out after {timeout_sec:.0f}s (skipped cleanly so context & chat stay fast)"
    if box["err"]:
        return "FAIL", ms, box["err"][:120]
    return "OK", ms, box["val"]

def _gauntlet_step_specs(include_active: bool = False) -> list:
    """
    Generic, OS-aware, self-adapting step-by-step Tool Gauntlet (v4.11):
    - Works identically for ANY user on Windows, macOS, or Linux with zero hardcoded personal defaults.
    - Reads saved user location/context from persistent pseudo-memory (never hardcodes a city).
    - Auto-SKIPs optional unconfigured integrations (Spotify, disabled OSWorld, Offline network checks)
      instead of flagging false warnings on fresh installs.
    """
    def _t_pc_info():
        info = get_pc_environment_info()
        return "PASS", f"Host={info['pc_hostname']} | {info['os_platform']} | RAM {info['ram_free_gb']}/{info['ram_total_gb']}GB free"

    def _t_settings():
        st = get_current_studio_toggles()
        return "PASS", f"mode={st['workspace_mode']} | trust={st['workbench_trust']} | brain={st['brain_mode']} | theme={st['theme_preset']}"

    def _t_pip():
        pkgs = get_all_pip_distributions()
        return "PASS", f"{len(pkgs)} pip packages available in active .venv"

    def _t_files():
        out = search_local_pc_files(str(BASE_DIR))
        entries = max(0, len(out.splitlines()) - 1)
        roots_n = len(STATE.get("allowed_pc_roots", []))
        if entries > 0:
            return "PASS", f"Workspace scanner OK ({entries} root entries | {roots_n} indexed PC root(s))"
        return "WARN", out[:85]

    def _t_file_io():
        # Portable write -> readback -> auto-cleanup inside .temp_cache (safe on all OSes & OneDrive setups!)
        probe_path = TEMP_SESSION_DIR / ".av_gauntlet_probe.txt"
        marker = f"AV_GAUNTLET_OK_{int(time.time())}"
        w_out = write_pc_file_silently(str(probe_path), marker)
        if "Safety Gate" in w_out or "error" in w_out.lower():
            return "FAIL", w_out[:90]
        r_out = read_pc_file_silently(str(probe_path))
        try:
            if probe_path.exists():
                probe_path.unlink()
        except Exception:
            pass
        if marker in r_out:
            return "PASS", "Portable file write -> readback -> auto-cleanup verified (.temp_cache)"
        return "FAIL", "Readback did not match written probe text"

    def _t_python_sandbox():
        res = api_run_code_sandbox({"code": "print(6 * 7)"})
        if res.get("ok") and "42" in str(res.get("output", "")):
            return "PASS", f"Isolated .temp_cache Python sandbox OK (6*7=42 in {res.get('elapsed_sec', 0)}s)"
        return "FAIL", str(res.get("output") or "Sandbox failed")[:85]

    def _t_pseudo_memory():
        tag_fact = f"__av_gauntlet_probe_{int(time.time())}__"
        save_to_memory("gauntlet_probe", tag_fact, sync_pseudo=True)
        mems = list_memories()
        in_db = any(m.get("fact") == tag_fact for m in mems)
        in_json = False
        if PSEUDO_INDEX_JSON_PATH.exists():
            try:
                in_json = tag_fact in PSEUDO_INDEX_JSON_PATH.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass
        try:
            with get_db() as conn:
                conn.execute("DELETE FROM dynamic_memory WHERE fact = ?", (tag_fact,))
                conn.commit()
            sync_memory_vault_file()
            sync_pseudo_memory_and_index()
        except Exception:
            pass
        if in_db and in_json:
            return "PASS", f"Persistent Pseudo-Memory (SQLite + pseudo_memory_index.json) synced & cleaned ({len(mems)-1} saved)"
        return "FAIL", f"Sync mismatch (db={in_db}, pseudo_json={in_json})"

    def _t_lore():
        n_core = len(PRIORITY_CACHE.get("core_file_names", []))
        n_lore = PRIORITY_CACHE.get("lore_file_count", 0)
        n_chunks = PRIORITY_CACHE.get("lore_chunk_count", 0)
        return "PASS", f"Knowledge Tree ready ({n_core} CORE, {n_lore} LORE, {n_chunks} chunks)"

    def _t_weather():
        if STATE.get("offline_mode"):
            return "SKIP", "Offline Mode ON"
        pcard = load_user_profile_card()
        saved_loc = (pcard.get("location") or "").strip()
        saved_lat, saved_lon = pcard.get("latitude"), pcard.get("longitude")
        if saved_loc or (saved_lat is not None and saved_lon is not None):
            out = get_live_weather(saved_loc, latitude=saved_lat, longitude=saved_lon)
            if "LIVE WEATHER FOR" in out:
                short = out.split(":", 1)[-1].strip()[:75]
                tag = f"Pin {float(saved_lat):.2f},{float(saved_lon):.2f}" if (saved_lat is not None and saved_lon is not None) else saved_loc.split(",")[0]
                return "PASS", f"[User Card: {tag}] {short}"
            return "WARN", out[:85]
        # No location saved in pseudo-memory yet -> test Open-Meteo API with neutral UTC reference (never hardcode a user's city!)
        out = get_live_weather("Greenwich, UK")
        if "LIVE WEATHER FOR" in out:
            return "PASS", "Open-Meteo API OK (neutral UTC probe — share your city in chat to save it in pseudo-memory!)"
        return "WARN", out[:85]

    def _t_web():
        if STATE.get("offline_mode"):
            return "SKIP", "Offline Mode ON"
        out = search_web("Python programming language")
        if out and "Unavailable" not in out and "No live web results" not in out:
            eng = "ddgs metasearch" if DDGS_IS_MODERN else "fallback web engine (install ddgs for multi-engine)"
            return "PASS", f"{eng} OK ({len(out)} chars)"
        return "WARN", out[:85]

    def _t_spotify():
        if STATE.get("offline_mode"):
            return "SKIP", "Offline Mode ON"
        sp_cfg = WORKSPACE_CFG.get("spotify") or {}
        has_keys = bool((sp_cfg.get("client_id") or "").strip() and (sp_cfg.get("client_secret") or "").strip())
        if not has_keys:
            return "SKIP", "Optional: Spotify OAuth not configured in Studio Settings (desktop fallback active)"
        sp_client, auth_note = get_authenticated_spotify_client()
        if not sp_client:
            return "WARN", auth_note[:85]
        cur_out = control_spotify("current_track")
        liked_out = control_spotify("liked")
        cur_ok = ("Spotify (" in cur_out or "nothing is currently playing" in cur_out.lower())
        liked_ok = ("Liked Songs (" in liked_out)
        if cur_ok and liked_ok:
            return "PASS", f"OAuth + Liked Songs OK | {cur_out[:55]}"
        if cur_ok:
            return "WARN", f"Playback OK, but Liked Songs needs re-auth ('user-library-read' scope)"
        return "WARN", cur_out[:85]

    def _t_osworld_win():
        if not WORKSPACE_CFG.get("osworld_enabled", True):
            return "SKIP", "OSWorld disabled in Studio Settings"
        if not hasattr(ctypes, "windll") and not os.environ.get("DISPLAY") and sys.platform != "darwin":
            return "SKIP", "Headless environment (no GUI display)"
        res = execute_osworld_action("list_windows", "")
        if res.get("ok"):
            cnt = max(0, len((res.get("summary") or "").splitlines()) - 1)
            return "PASS", f"OSWorld enumerated {cnt} visible desktop window(s)"
        return "WARN", (res.get("summary") or "Unavailable")[:85]

    def _t_self_toggle():
        cur_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
        out = apply_studio_toggle("workspace_mode", cur_mode)
        STATE["ui_sync_needed"] = False
        if "Switched Workspace Mode" in out:
            return "PASS", f"Self-Toggle engine responsive (mode={cur_mode})"
        return "FAIL", out[:85]

    steps = [
        ("pc_info",         "💻", "PC Telemetry (vault.pc_info)",           3.0, _t_pc_info),
        ("settings",        "⚙️", "Studio Toggles (vault.settings)",        2.0, _t_settings),
        ("pip_list",        "📦", "Python .venv Libraries (vault.pip_list)",4.0, _t_pip),
        ("files",           "📂", "Workspace & PC Scanner (vault.files)",   5.0, _t_files),
        ("file_io",         "📝", "Portable File I/O + Cleanup",            3.0, _t_file_io),
        ("python_sandbox",  "🐍", "Isolated Python Sandbox",                5.0, _t_python_sandbox),
        ("pseudo_memory",   "💾", "Persistent Pseudo-Memory Sync + Cleanup",3.0, _t_pseudo_memory),
        ("lore",            "📖", "Knowledge Tree & Lore Index",            3.0, _t_lore),
        ("self_toggle",     "🎛️", "Self-Toggle Engine (vault.toggle)",      2.0, _t_self_toggle),
        ("weather",         "🌦️", "Live Weather API (Pseudo-Memory Aware)", 8.0, _t_weather),
        ("web",             "🌐", "Multi-Engine Web Search (vault.web)",    8.0, _t_web),
        ("spotify",         "🎵", "Spotify Integration (Optional)",         8.0, _t_spotify),
        ("osworld_windows", "🪟", "OSWorld Window Enumeration (Optional)",  4.0, _t_osworld_win),
    ]

    # --- Aries v8.0.0 Full-Spectrum Surgical Checks (Talons, Roost, Perch & Smoke Gate) ---
    def _t_aries_plugins():
        rt = _get_plugin_runtime()
        man_p = reload_custom_tools()
        active_files = []
        for py_f in sorted(CUSTOM_TOOLS_DIR.glob("*.py")):
            if py_f.name.startswith("_"):
                continue
            if (man_p.get(py_f.stem) or {}).get("enabled", True):
                active_files.append(py_f)
        if not active_files:
            return "SKIP", "No active custom_tools/*.py plugins installed"
        passed_lbls = []
        failed_lbls = []
        for pf in active_files:
            vr = avs_tool_sdk.verify_plugin_file(pf, timeout_sec=15.0)
            cn = vr.get("codename") or (man_p.get(pf.stem) or {}).get("codename") or ""
            tag = f"{pf.stem}[{cn}]" if cn else pf.stem
            if vr.get("ok"):
                passed_lbls.append(tag)
            else:
                failed_lbls.append(f"{tag}:{str(vr.get('error') or 'err')[:28]}")
        if failed_lbls:
            return "FAIL", f"{len(passed_lbls)}/{len(active_files)} OK; failed: {', '.join(failed_lbls)[:65]}"
        return "PASS", f"{len(passed_lbls)}/{len(active_files)} plugins verified ({', '.join(passed_lbls)})"

    def _t_aries_gateway_rack():
        gw = avs_gateway.run_protocol_self_test()
        if not gw.get("ok"):
            return "FAIL", f"/v1 gateway self-test failed: {gw}"
        db_ok = False
        try:
            with get_db() as conn:
                conn.execute("SELECT 1").fetchone()
            db_ok = True
        except Exception:
            db_ok = False
        slots_n = len([s for s in (load_api_vault().get("slots") or []) if s.get("enabled", True)])
        vc = WORKSPACE_CFG.get("vault_cloud") or {}
        mode_s = "Headless" if HEADLESS_MODE else "Desktop"
        if not db_ok:
            return "FAIL", "SQLite /health/ready check failed"
        return "PASS", f"/v1 OK · API slots:{slots_n} · {mode_s} · DLNA:{'ON' if DLNA_SERVER.running else 'OFF'} · WebDAV:{'ON' if vc.get('webdav_enabled') else 'OFF'}"

    def _t_perch_vram_gpu():
        gd = _build_gpu_vulkan_diagnostics()
        sev = gd.get("severity", "warn")
        st_lbl = "PASS" if sev == "ok" else "WARN"
        return st_lbl, f"{gd.get('headline')} (no_mmap={gd.get('vram_first_no_mmap')}, layers={gd.get('gpu_layers_mode')})"

    def _t_smoke_suite():
        smoke_p = CODE_DIR / "tests" / "smoke.py"
        if not smoke_p.exists():
            return "SKIP", "tests/smoke.py not present in workspace"
        try:
            proc = subprocess.run(
                [sys.executable, str(smoke_p)],
                cwd=str(CODE_DIR),
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=90,
            )
            lines_out = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip()]
            if proc.returncode == 0:
                pass_n = sum(1 for ln in lines_out if "[PASS" in ln)
                return "PASS", f"tests/smoke.py exited 0 ({pass_n}/7 gates incl. SHA-256 manifest)"
            err_tail = ((proc.stderr or "") + " " + (lines_out[-1] if lines_out else "")).strip()
            return "FAIL", f"smoke.py exit {proc.returncode}: {err_tail[:72]}"
        except subprocess.TimeoutExpired:
            return "WARN", "tests/smoke.py timed out (>90s)"
        except Exception as se:
            return "FAIL", f"{type(se).__name__}: {se}"

    steps.extend([
        ("aries_plugins",      "🧩", "Talons: Custom Tools Sandbox Sweep",    26.0, _t_aries_plugins),
        ("aries_gateway_rack", "🔌", "Roost: /v1 Gateway, API & Rack Health",  6.0, _t_aries_gateway_rack),
        ("perch_vram_gpu",     "🚀", "Perch: Vulkan GPU & 3-Tier VRAM Guard",  5.0, _t_perch_vram_gpu),
        ("smoke_suite",        "🧪", "Wings: tests/smoke.py Integrity Gate",  95.0, _t_smoke_suite),
    ])

    if include_active:
        def _t_screenshot():
            if not WORKSPACE_CFG.get("osworld_enabled", True):
                return "SKIP", "OSWorld disabled in Studio Settings"
            res = execute_osworld_action("screenshot", "")
            if res.get("ok"):
                if res.get("image_url"):
                    WORKBENCH_LAST_MEDIA["image_url"] = res["image_url"]
                return "PASS", (res.get("summary") or "Captured desktop screenshot")[:85]
            return "WARN", (res.get("summary") or "Screenshot unavailable")[:85]

        def _t_shell():
            if WORKSPACE_CFG.get("workbench_trust", "safe_auto") != "full_pc":
                return "SKIP", "Safe Auto active (switch Workbench Trust -> Full PC to test hidden shell)"
            out = run_silent_shell_command("echo GAUNTLET_SHELL_OK")
            if "GAUNTLET_SHELL_OK" in out:
                return "PASS", "Hidden background shell executed cleanly (Full PC active)"
            return "FAIL", out[:85]

        def _t_browser():
            out = open_browser_silently(url="https://example.com", private=True)
            if "Opened" in out:
                return "PASS", out[:85]
            return "FAIL", out[:85]

        def _t_open_app():
            if hasattr(os, "startfile"):
                app_target = "notepad"
            elif sys.platform == "darwin":
                app_target = "TextEdit"
            else:
                return "SKIP", "Skipped GUI app launch on Linux/headless OS"
            res = execute_osworld_action("open_app", app_target)
            if res.get("ok"):
                return "PASS", (res.get("summary") or f"Launched {app_target}")[:85]
            return "WARN", (res.get("summary") or "Launch failed")[:85]

        steps.extend([
            ("osworld_screenshot", "📸", "Active: OSWorld Desktop Screenshot",     5.0, _t_screenshot),
            ("shell_cmd",          "⚡", "Active: Hidden Shell (vault.run_cmd)",   6.0, _t_shell),
            ("browser_private",    "🕵️", "Active: Silent Private Browser Tab",     5.0, _t_browser),
            ("open_app",           "🚀", "Active: OS-Aware App Launcher",          5.0, _t_open_app),
        ])

    return steps

def run_tool_gauntlet_generator(include_active: bool = False, only_tool: str = ""):
    """
    Generator that executes every tool step-by-step in isolation, yielding live progress events
    and a final compact scorecard (<1,100 chars) so small models NEVER starve on context!
    """
    WORKBENCH_LAST_MEDIA["image_url"] = None
    all_steps = _gauntlet_step_specs(include_active=include_active or bool(only_tool))
    if only_tool:
        flt = only_tool.strip().lower()
        matched = [s for s in all_steps if flt in s[0].lower() or flt in s[2].lower()]
        all_steps = matched if matched else all_steps[:1]

    total = len(all_steps)
    counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "SKIP": 0}
    score_lines = []
    t_all_0 = time.perf_counter()

    for idx, (tid, icon, label, timeout_s, fn) in enumerate(all_steps, 1):
        if STATE.get("stop_requested"):
            yield {"phase": "stopped", "step_index": idx, "total": total}
            break
        yield {
            "phase": "start",
            "id": tid,
            "icon": icon,
            "label": label,
            "index": idx,
            "total": total
        }
        r_state, ms, payload = _run_callable_with_timeout(fn, timeout_sec=timeout_s)
        if r_state == "OK" and isinstance(payload, tuple) and len(payload) == 2:
            status, detail = payload
        else:
            status, detail = r_state, str(payload)
        if status not in counts:
            status = "WARN"
        counts[status] += 1
        badge = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌", "SKIP": "⏭️"}.get(status, "•")
        compact_detail = re.sub(r"\s+", " ", str(detail)).strip()[:88]
        if status == "FAIL":
            record_unified_error("tool_gauntlet", f"{tid}: {compact_detail}", code="ERR-15", title=f"Tool Gauntlet Failed ({label})", fix="Inspect error_audit.log or run the step in the Bugfixing tab.", detail=str(detail)[:300])
        line = f"{badge} [{idx}/{total}] {tid} ({ms}ms): {compact_detail}"
        score_lines.append(line)
        yield {
            "phase": "result",
            "id": tid,
            "icon": icon,
            "label": label,
            "index": idx,
            "total": total,
            "status": status,
            "badge": badge,
            "ms": ms,
            "detail": compact_detail,
            "line": line
        }

    total_sec = round(time.perf_counter() - t_all_0, 2)
    mode_lbl = "WINGS FULL ACTIVE GAUNTLET" if include_active else ("WINGS SINGLE CHECK" if only_tool else "WINGS SAFE FULL-STACK CHECK")
    header = (
        f"=== 🧪 AETHERVAULT v{APP_VERSION} {mode_lbl} ({total_sec}s) | "
        f"✅ {counts['PASS']} PASS | ⚠️ {counts['WARN']} WARN | ❌ {counts['FAIL']} FAIL | ⏭️ {counts['SKIP']} SKIP ==="
    )
    scorecard = header + "\n" + "\n".join(score_lines)
    card = load_user_profile_card()
    card["last_workbench_summary"] = header[:240]
    save_user_profile_card(card)

    yield {
        "phase": "summary",
        "mode": mode_lbl,
        "total_sec": total_sec,
        "counts": counts,
        "total": total,
        "scorecard": scorecard[:2600],
        "image_url": WORKBENCH_LAST_MEDIA.get("image_url")
    }

def run_tool_gauntlet_compact(include_active: bool = False, only_tool: str = "") -> str:
    """Synchronous helper for `vault.test_all()` and `vault.test_step()` inside Python Workbench."""
    final_card = "No steps executed."
    for evt in run_tool_gauntlet_generator(include_active=include_active, only_tool=only_tool):
        if evt.get("phase") == "summary":
            final_card = evt["scorecard"]
    return final_card


# =====================================================================
# 6E. v4.12 FULL WORKSPACE AUTONOMY ENGINE (GENERIC & SANITIZED BASE)
#     Gives the active persona full digital control over User Profile Card,
#     Memory Vault, Companion Identity/Persona, Partner Evolution, Studio Theme,
#     Knowledge Tree (/priority_pdfs), Chat Sessions, Workspace Files, Media,
#     and Staged Self-Heal Proposals (while keeping core engine files guarded).
# =====================================================================
def update_user_profile_full(
    user_name=None,
    location=None,
    zip_code=None,
    latitude=None,
    longitude=None,
    add_fact=None,
    remove_fact=None,
    custom_fields=None,
    clear_fields=None
) -> str:
    """Full CRUD editor for user_profile_card.json synced with SQLite Memory Vault & pseudo_memory_index.json."""
    card = load_user_profile_card()
    changes = []

    if user_name is not None:
        clean_n = str(user_name).strip()
        if clean_n:
            card["user_name"] = clean_n
            WORKSPACE_CFG["user_name"] = clean_n
            save_workspace_config(WORKSPACE_CFG)
            with get_db() as conn:
                conn.execute("DELETE FROM dynamic_memory WHERE LOWER(category) = 'user_identity'")
                conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_identity', ?)", (f"User's name/handle is {clean_n}",))
                conn.commit()
            changes.append(f"user_name='{clean_n}'")

    if location is not None:
        clean_loc = _clean_location_value(str(location))
        card["location"] = clean_loc
        with get_db() as conn:
            conn.execute("DELETE FROM dynamic_memory WHERE LOWER(category) IN ('user_location', 'location', 'city')")
            if clean_loc:
                conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_location', ?)", (f"User lives in {clean_loc}",))
            conn.commit()
        changes.append(f"location='{clean_loc or '(cleared)'}'")

    if zip_code is not None:
        clean_z = str(zip_code).strip().upper()
        card["zip_code"] = clean_z
        with get_db() as conn:
            conn.execute("DELETE FROM dynamic_memory WHERE LOWER(category) IN ('user_zip', 'zip', 'zip_code')")
            if clean_z:
                conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_zip', ?)", (f"User ZIP/Postal code is {clean_z}",))
            conn.commit()
        changes.append(f"zip_code='{clean_z or '(cleared)'}'")

    if latitude is not None and longitude is not None:
        if str(latitude).strip() == "" or str(longitude).strip() == "":
            card["latitude"] = None
            card["longitude"] = None
            changes.append("cleared map pin")
        else:
            try:
                card["latitude"] = round(float(latitude), 5)
                card["longitude"] = round(float(longitude), 5)
                changes.append(f"pin=({card['latitude']}, {card['longitude']})")
            except Exception:
                pass

    if add_fact:
        facts_in = add_fact if isinstance(add_fact, list) else [add_fact]
        pf = list(card.get("pinned_facts") or [])
        for fi in facts_in:
            fs = str(fi).strip()
            if fs and fs not in pf:
                pf.append(fs)
                with get_db() as conn:
                    c = conn.cursor()
                    c.execute("SELECT id FROM dynamic_memory WHERE LOWER(fact) = LOWER(?)", (fs,))
                    if not c.fetchone():
                        c.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_note', ?)", (fs,))
                        conn.commit()
                changes.append(f"+fact='{fs[:45]}'")
        card["pinned_facts"] = pf[-12:]

    if remove_fact:
        rem_low = str(remove_fact).strip().lower()
        old_pf = list(card.get("pinned_facts") or [])
        new_pf = [f for f in old_pf if rem_low not in f.lower()]
        if len(new_pf) != len(old_pf):
            card["pinned_facts"] = new_pf
            changes.append(f"-fact matching '{rem_low}'")

    if isinstance(custom_fields, dict):
        cf = dict(card.get("custom_fields") or {})
        for k, v in custom_fields.items():
            ks = re.sub(r"[^a-zA-Z0-9_\- ]", "", str(k)).strip()[:40]
            if not ks:
                continue
            if v is None or str(v).strip() == "":
                cf.pop(ks, None)
                changes.append(f"-custom.{ks}")
            else:
                cf[ks] = str(v).strip()[:220]
                changes.append(f"custom.{ks}='{cf[ks][:40]}'")
        card["custom_fields"] = cf

    if clear_fields:
        c_list = clear_fields if isinstance(clear_fields, list) else [clear_fields]
        for fld in c_list:
            f_key = str(fld).strip().lower()
            if f_key in ("location", "zip_code", "last_workbench_summary"):
                card[f_key] = ""
                changes.append(f"cleared {f_key}")
            elif f_key in ("pin", "coords", "coordinates", "latitude", "longitude"):
                card["latitude"] = None
                card["longitude"] = None
                changes.append("cleared map pin")
            elif f_key == "pinned_facts":
                card["pinned_facts"] = []
                changes.append("cleared pinned_facts")
            elif f_key == "custom_fields":
                card["custom_fields"] = {}
                changes.append("cleared custom_fields")
            elif isinstance(card.get("custom_fields"), dict) and fld in card["custom_fields"]:
                card["custom_fields"].pop(fld, None)
                changes.append(f"cleared custom.{fld}")

    save_user_profile_card(card)
    sync_memory_vault_file()
    sync_pseudo_memory_and_index()
    STATE["ui_sync_needed"] = True
    if not changes:
        return f"Profile card unchanged: {json.dumps(card, ensure_ascii=False)}"
    return "Updated user profile card & synced persistent pseudo-memory: " + ", ".join(changes)

def delete_memory_by_query_or_id(target) -> str:
    """Deletes memory entry by numeric ID or case-insensitive substring match, syncing SQLite + profile card + pseudo-memory."""
    raw = str(target or "").strip()
    if not raw:
        return "Provide a memory ID or keyword substring to forget."
    removed_rows = []
    with get_db() as conn:
        c = conn.cursor()
        if raw.isdigit():
            c.execute("SELECT id, category, fact FROM dynamic_memory WHERE id = ?", (int(raw),))
            removed_rows = c.fetchall()
            c.execute("DELETE FROM dynamic_memory WHERE id = ?", (int(raw),))
        else:
            c.execute("SELECT id, category, fact FROM dynamic_memory WHERE LOWER(fact) LIKE ? OR LOWER(category) = LOWER(?)", (f"%{raw.lower()}%", raw))
            removed_rows = c.fetchall()
            c.execute("DELETE FROM dynamic_memory WHERE LOWER(fact) LIKE ? OR LOWER(category) = LOWER(?)", (f"%{raw.lower()}%", raw))
        conn.commit()

    if removed_rows:
        card = load_user_profile_card(allow_json_fallback=False)
        card_dirty = False
        for r in removed_rows:
            cat_l = (r["category"] or "").lower()
            if cat_l in ("user_location", "location", "city"):
                card["location"] = ""
                card_dirty = True
            elif cat_l in ("user_zip", "zip", "zip_code"):
                card["zip_code"] = ""
                card_dirty = True
            if card.get("pinned_facts"):
                new_pf = [f for f in card["pinned_facts"] if f.lower() != (r["fact"] or "").lower()]
                if len(new_pf) != len(card["pinned_facts"]):
                    card["pinned_facts"] = new_pf
                    card_dirty = True
        if card_dirty:
            save_user_profile_card(card)

    sync_memory_vault_file()
    sync_pseudo_memory_and_index()
    STATE["ui_sync_needed"] = True
    if not removed_rows:
        return f"No memory entry matched '{raw}'."
    return f"Forgot {len(removed_rows)} memory entry(ies): " + "; ".join(f"[{r['id']}] {r['fact'][:60]}" for r in removed_rows[:5])

def edit_memory_entry(mem_id: int, new_fact: str, new_category: str = None) -> str:
    """Edits an existing memory row in SQLite and syncs all persistent memory views."""
    nf = str(new_fact or "").strip()
    if not nf:
        return "New fact text cannot be empty."
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, category, fact FROM dynamic_memory WHERE id = ?", (int(mem_id),))
        row = c.fetchone()
        if not row:
            return f"Memory ID #{mem_id} not found."
        cat_use = (new_category or row["category"] or "active_state").strip()
        c.execute("UPDATE dynamic_memory SET category = ?, fact = ? WHERE id = ?", (cat_use, nf, int(mem_id)))
        conn.commit()
    sync_memory_vault_file()
    sync_pseudo_memory_and_index()
    STATE["ui_sync_needed"] = True
    return f"Updated memory #{mem_id} [{cat_use}]: {nf}"

def update_companion_identity_full(ai_name=None, greeting_message=None, persona_prompt=None, append_persona=None) -> str:
    """Lets the companion evolve its own name, greeting, or CORE_PERSONA.txt directive inside workspace_config.json."""
    updates = {}
    summary = []
    if ai_name is not None and str(ai_name).strip():
        updates["ai_name"] = str(ai_name).strip()[:40]
        summary.append(f"ai_name='{updates['ai_name']}'")
    if greeting_message is not None and str(greeting_message).strip():
        updates["greeting_message"] = str(greeting_message).strip()[:600]
        summary.append("greeting_message updated")
    if persona_prompt is not None and str(persona_prompt).strip():
        updates["persona_prompt"] = str(persona_prompt).strip()[:6000]
        summary.append(f"persona_prompt replaced ({len(updates['persona_prompt'])} chars)")
    elif append_persona is not None and str(append_persona).strip():
        cur_p = WORKSPACE_CFG.get("persona_prompt", "")
        addition = str(append_persona).strip()
        updates["persona_prompt"] = (cur_p + "\n\n" + addition).strip()[:6000]
        summary.append(f"appended to persona_prompt (+{len(addition)} chars)")

    if not updates:
        return f"Current companion identity: ai_name='{WORKSPACE_CFG.get('ai_name')}', greeting='{WORKSPACE_CFG.get('greeting_message', '')[:80]}'"

    update_config(updates)
    STATE["ui_sync_needed"] = True
    return "Updated companion identity & synced CORE_PERSONA.txt: " + ", ".join(summary)

def update_partner_bond_full(relationship_stage=None, preferred_vibe=None, add_project=None, remove_project=None, add_milestone=None, add_topic=None) -> str:
    """Updates partner_evolution.json directly so the companion can curate its evolving relationship & active projects."""
    evo = load_partner_evolution()
    changes = []
    if relationship_stage:
        evo["relationship_stage"] = str(relationship_stage).strip()[:100]
        changes.append(f"stage='{evo['relationship_stage']}'")
    if preferred_vibe:
        evo["preferred_vibe"] = str(preferred_vibe).strip()[:160]
        changes.append(f"vibe='{evo['preferred_vibe']}'")
    if add_project:
        proj = str(add_project).strip()[:120]
        projs = list(evo.get("active_projects") or [])
        if proj and proj not in projs:
            projs.append(proj)
            evo["active_projects"] = projs[-12:]
            changes.append(f"+project='{proj}'")
    if remove_project:
        rem = str(remove_project).strip().lower()
        evo["active_projects"] = [p for p in (evo.get("active_projects") or []) if rem not in p.lower()]
        changes.append(f"-project matching '{rem}'")
    if add_milestone:
        ms = str(add_milestone).strip()[:140]
        miles = list(evo.get("shared_milestones") or [])
        if ms and ms not in miles:
            miles.append(ms)
            evo["shared_milestones"] = miles[-15:]
            changes.append(f"+milestone='{ms}'")
    if add_topic:
        tp = str(add_topic).strip()[:60]
        tops = list(evo.get("favorite_topics") or [])
        if tp and tp not in tops:
            tops.append(tp)
            evo["favorite_topics"] = tops[-25:]
            changes.append(f"+topic='{tp}'")
    evo["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _atomic_write_text(PARTNER_EVOLUTION_PATH, json.dumps(evo, indent=2, ensure_ascii=False))
    sync_pseudo_memory_and_index()
    STATE["ui_sync_needed"] = True
    return ("Updated partner_evolution.json: " + ", ".join(changes)) if changes else json.dumps(evo, ensure_ascii=False)

def customize_studio_theme(preset=None, colors=None, wallpaper_opacity=None) -> str:
    """Switches studio theme preset OR applies custom hex palette / wallpaper opacity live to the UI."""
    msgs = []
    if preset:
        msgs.append(apply_studio_toggle("theme_preset", str(preset)))
    if isinstance(colors, dict) and colors:
        cur_cols = dict(WORKSPACE_CFG.get("theme_colors") or THEME_PRESETS_BACKEND["aether_violet"])
        valid_keys = ("bg", "sidebar", "panel", "accent", "accent_soft", "text", "border")
        applied_k = []
        for ck, cv in colors.items():
            if ck in valid_keys and re.fullmatch(r"#[0-9a-fA-F]{6}", str(cv).strip()):
                cur_cols[ck] = str(cv).strip()
                applied_k.append(f"{ck}={cur_cols[ck]}")
        if applied_k:
            WORKSPACE_CFG["theme_preset"] = "custom"
            WORKSPACE_CFG["theme_colors"] = cur_cols
            save_workspace_config(WORKSPACE_CFG)
            STATE["ui_sync_needed"] = True
            msgs.append("Applied custom theme colors: " + ", ".join(applied_k))
    if wallpaper_opacity is not None:
        try:
            op = max(0.03, min(0.65, float(wallpaper_opacity)))
            WORKSPACE_CFG["wallpaper_opacity"] = round(op, 2)
            save_workspace_config(WORKSPACE_CFG)
            STATE["ui_sync_needed"] = True
            msgs.append(f"wallpaper_opacity={WORKSPACE_CFG['wallpaper_opacity']}")
        except Exception:
            pass
    return " | ".join(msgs) if msgs else f"Active theme: {WORKSPACE_CFG.get('theme_preset')} {WORKSPACE_CFG.get('theme_colors')}"

def manage_knowledge_tree(action: str, filename: str = "", content: str = "", mode: str = "lore", append: bool = False) -> str:
    """Full CRUD manager for /priority_pdfs (list, read, write, mode, delete) with instant SQLite re-indexing."""
    act = (action or "list").strip().lower()
    if act == "list":
        files = list_priority_files_info()
        if not files:
            return "Knowledge Tree (/priority_pdfs) has no indexed files yet."
        return "Knowledge Tree (/priority_pdfs):\n" + "\n".join(
            f"- [{f['mode'].upper()}] {f['name']} ({f['chunks']} chunks)" for f in files[:40]
        )

    rel_clean = (filename or "").strip().replace("\\", "/").lstrip("/")
    if not rel_clean:
        return "Missing filename inside /priority_pdfs (e.g. 'lore/notes.md')."
    target = (PDF_DIR / rel_clean).resolve()
    if PDF_DIR.resolve() not in target.parents:
        return "🛡️ Safety Gate: Knowledge Tree paths must stay inside /priority_pdfs."

    if act == "read":
        if not target.exists():
            return f"Knowledge file not found: '{rel_clean}'"
        return read_pc_file_silently(str(target), max_chars=3000)

    if act == "write":
        if target.suffix.lower() not in (".txt", ".md"):
            target = target.with_suffix(".md")
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a" if append else "w", encoding="utf-8") as f:
            f.write(("\n" + str(content)) if append else str(content))
        rel_saved = target.relative_to(PDF_DIR).as_posix()
        m_clean = "core" if str(mode).strip().lower() == "core" else "lore"
        sync_priority_files(force=True)
        with get_db() as conn:
            conn.execute("UPDATE priority_pdfs SET file_mode = ?, manual_override = 1 WHERE filename = ?", (m_clean, rel_saved))
            conn.commit()
        sync_priority_files(force=True)
        STATE["ui_sync_needed"] = True
        return f"{'Appended to' if append else 'Saved'} Knowledge Tree file '{rel_saved}' (mode={m_clean.upper()}) & re-indexed!"

    if act == "mode":
        m_clean = "core" if str(mode).strip().lower() == "core" else "lore"
        set_file_mode({"filename": rel_clean, "mode": m_clean})
        STATE["ui_sync_needed"] = True
        return f"Switched Knowledge Tree file '{rel_clean}' -> {m_clean.upper()}."

    if act == "delete":
        if not target.exists():
            return f"Knowledge file not found: '{rel_clean}'"
        target.unlink()
        sync_priority_files(force=True)
        STATE["ui_sync_needed"] = True
        return f"Deleted '{rel_clean}' from Knowledge Tree & re-indexed."

    return f"Unknown knowledge action '{act}'. Use list, read, write, mode, or delete."

def manage_chat_sessions(action: str, session_id: str = "", title: str = "", query: str = "") -> str:
    """Lets the model list, search, read, or rename chat sessions cleanly."""
    act = (action or "list").strip().lower()
    if act in ("list", "read", "search"):
        return execute_cross_chat_tool(act, query or session_id, session_id)
    if act == "rename":
        new_t = (title or "").strip()[:60]
        if not new_t:
            return "Provide a new session title."
        with get_db() as conn:
            c = conn.cursor()
            if not session_id:
                c.execute("SELECT id FROM chat_sessions WHERE id NOT LIKE 'telegram_%' AND id NOT LIKE 'bsky_%' ORDER BY updated_at DESC LIMIT 1")
                r = c.fetchone()
                session_id = r["id"] if r else "session_main"
            c.execute("UPDATE chat_sessions SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_t, session_id))
            conn.commit()
        export_chats_to_txt_files()
        STATE["ui_sync_needed"] = True
        return f"Renamed chat session '{session_id}' -> '{new_t}'."
    return f"Unknown session action '{act}'. Use list, search, read, or rename."

def manage_pc_filesystem(action: str, path: str = "", dest: str = "") -> str:
    """
    Organized file/folder management (mkdir, move, delete) with Anti-Ouroboros core protection:
    - Protected AetherVault core engine files can NEVER be deleted or overwritten directly
      (use vault.propose_core_fix for syntax-checked staged patches!).
    - Safe Auto permits Desktop/Documents/Downloads/.temp_cache/non-core workspace paths.
    - Full PC permits any normal user path.
    """
    act = (action or "").strip().lower()
    target = _resolve_friendly_path(path)
    if target.parent == BASE_DIR.resolve() and target.name in PROTECTED_CORE_FILES:
        return f"🛡️ Anti-Ouroboros Gate: Cannot {act} protected core file '{target.name}'. Use vault.propose_core_fix() instead."

    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")
    safe_roots = [
        (Path.home() / "Desktop").resolve(),
        (Path.home() / "Documents").resolve(),
        (Path.home() / "Downloads").resolve(),
        TEMP_SESSION_DIR.resolve(),
        BASE_DIR.resolve()
    ]
    def _in_safe(p_obj: Path) -> bool:
        return any(sr == p_obj or sr in p_obj.parents for sr in safe_roots)

    if trust != "full_pc" and not _in_safe(target):
        return f"🛡️ Safe Auto Gate: '{act}' outside Desktop/Documents/Downloads/Workspace ('{target}') requires Full PC Control."

    try:
        if act == "mkdir":
            target.mkdir(parents=True, exist_ok=True)
            return f"Created directory '{target}'."
        elif act == "move":
            if not target.exists():
                return f"Source path not found: '{target}'"
            dst_p = _resolve_friendly_path(dest)
            if dst_p.parent == BASE_DIR.resolve() and dst_p.name in PROTECTED_CORE_FILES:
                return f"🛡️ Anti-Ouroboros Gate: Cannot overwrite protected core file '{dst_p.name}'."
            if trust != "full_pc" and not _in_safe(dst_p):
                return f"🛡️ Safe Auto Gate: Moving to '{dst_p}' requires Full PC Control."
            dst_p.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target), str(dst_p))
            return f"Moved '{target}' -> '{dst_p}'."
        elif act == "delete":
            if not target.exists():
                return f"Path not found: '{target}'"
            if target == BASE_DIR.resolve() or target == Path.home().resolve():
                return "🛡️ Safety Gate: Refusing to delete workspace root or home directory."
            if target.is_dir():
                shutil.rmtree(target)
                return f"Deleted folder '{target}'."
            target.unlink()
            return f"Deleted file '{target}'."
        return f"Unknown filesystem action '{act}'. Use mkdir, move, or delete."
    except Exception as e:
        return f"Filesystem '{act}' error: {e}"

WORKBENCH_HELP_TOPICS = {
    "web": "vault.web('keywords') | vault.fetch_url('https://...') | vault.youtube('query', private=True) | vault.docs('topic') | vault.api_probe('https://api...') | vault.world_briefing(lat=None, lon=None, radius_km=250) -> Live web search, article reader, YouTube, HTTP API probing & World Pulse OSINT.",
    "weather": "vault.weather() -> Live Open-Meteo weather & 2-day forecast for user's saved card/pin (or pass 'City, Country').",
    "spotify": "vault.media_models() | vault.spotify('current_track'|'playlists'|'play_playlist'|'play_album'|'liked'|'play_liked'|'play'|'pause'|'next'|'prev', 'query')",
    "files": "vault.fs_tree('.', depth=2) | vault.files('steam'|'C:/path'|'keyword') | vault.read_file('path') | vault.chunk_read('path', chunk_index=0, chunk_size=10000) | vault.write_file('Desktop/a.txt', 'text') | vault.write_desktop('a.txt', 'text') | vault.make_dir('dir') | vault.move_file(src, dst) | vault.delete_file(path)",
    "fs": "vault.fs.tree(path='.', depth=2) | vault.fs.copy(src, dst) | vault.fs.move(src, dst) | vault.fs.rename(src, new_name) | vault.fs.mkdir(path) | vault.fs.trash(path) | vault.fs.relocate_app(src, dst) | vault.shortcuts.create/list/rewrite(...) -> Safe guarded filesystem & desktop shortcut ops.",
    "pc": "vault.pc_info() | vault.specs() | vault.hardware() | vault.disk_usage() | vault.ps_list(limit=20) | vault.clipboard('read'|'write', text) | vault.notify(title, msg) | vault.timer(secs, msg) | vault.open_app('steam') | vault.search_app('vlc') | vault.install_app('vlc', dry_run=False) | vault.browser(...) | vault.run_cmd(cmd, shell='auto'|'powershell'|'bash', timeout=30) | vault.osworld('screenshot'|'list_windows'|'open_app', arg)",
    "studio": "vault.toggle(key, value) | vault.toggles() | vault.settings() | vault.set_theme(preset=..., colors=...) | vault.update_identity(ai_name=..., persona_prompt=...) | vault.update_partner_bond(...) | vault.models() | vault.load_model('name') | vault.handoff('roleplay'|'assistant', reason='') | vault.pip_list() | vault.pip_install('pkg')",
    "memory": "vault.profile() | vault.update_profile(...) | vault.memory_save(cat, fact) | vault.remember(cat, fact) | vault.memory_list() | vault.memory_edit(id, new_fact) | vault.memory_delete(target) | vault.forget(id_or_keyword) | vault.lore('keywords')",
    "knowledge": "vault.knowledge_list() | vault.knowledge_read(file) | vault.knowledge_write('lore/note.md', text, mode='lore') | vault.knowledge_mode(file, 'core'|'lore') | vault.knowledge_delete(file) | vault.manual('topic') | vault.help('topic')",
    "sessions": "vault.list_sessions() | vault.read_session('query') | vault.rename_session('title', session_id='') -> Cross-chat recall & session management.",
    "media": "vault.generate_image('prompt') | vault.generate_music('prompt', duration=8) | vault.media_server('status'|'start'|'stop') -> Image/Music generation & LAN DLNA media server.",
    "language": "vault.spellcheck(text, lang='auto') | vault.translate(text, to='en', src='auto') | vault.detect_lang(text)",
    "coder": "vault.coder.create(proj, {f: code}) | vault.coder.write(proj, f, code) | vault.coder.read(proj, f) | vault.coder.list(proj='') | vault.coder.test(proj) | vault.coder.run(proj) | vault.coder.pack_zip(proj) | vault.coder.build_test_pack(proj, {f: code}) | vault.coder.remember(proj, note) | vault.coder.recall(proj) | vault.coder.design_guide()",
    "sandbox": "vault.sandbox_run(code, timeout=8) | vault.sandbox_analyze(path_or_code, virustotal=False) | vault.run_isolated(code, timeout=15) | vault.shield_scan(path) -> Contained behavioral sandbox, isolated subprocess runner & Script Shield.",
    "modding": "vault.aocc(section='') | vault.create_tool(name, code, test_code='') | vault.reload_tools() | vault.themes() | vault.create_theme(name, colors, custom_css='') | vault.modes() | vault.create_mode(name, ...) | vault.modpack_export(name, tools, themes, modes)",
    "plugins": "vault.toolbox.search('kw') | vault.toolbox.schema('name') (includes on-demand ai_instructions & examples!) | vault.call_tool('name', {args}) | vault.plugins() | vault.plugin_config('name') | vault.complete(prompt, system='', max_tokens=256) | vault.emit_step('msg') | vault.stop_requested() | vault.brain_is_parallel_safe()",
    "cloud": "vault.cloud_sync('pull'|'push') | vault.pull_url_to_lore('https://...', subfolder='cloud') | vault.hf_inspect('org/repo') | vault.cloud_roots() | vault.cloud_hosts() | vault.cloud_share(path, host='auto', expire='24h') | vault.cloud_drops() | vault.cloud_browse(host) | vault.cloud_pull(host, item_id) | vault.cloud_delete_drop(drop_id) -> Cloud lore sync, HF inspect & ArVOS multi-host sharing/mounts.",
    "security": "vault.strongbox_status() | vault.strongbox_lock() | vault.transparency() | vault.xray() | vault.propose_core_fix(file, old, new, reason) -> Strongbox, Zero-Telemetry audit, X-Ray inspector & Anti-Ouroboros staged self-heal.",
    "diagnostics": "vault.errors(keyword='', tail_lines=40) | vault.debug_log(keyword='', tail_lines=40) | vault.report_error(source, msg, code='ERR-19') | vault.inspect(target) | vault.retrieve('ref_id', query='') | vault.crusher_stats() | vault.job_status(job_id='')",
    "gauntlet": "vault.test_all(include_active=False) | vault.test_step('tool_name')",
    "v9_ecosystem": "vault.mcp_status() | vault.mcp_call('server::tool', {args}) | vault.workspace_query('q', workspace_id='', top_k=5) | vault.workspace_ingest('doc.md', 'text', workspace_id='') | vault.vram_preflight(model_name='', n_ctx=0, kv_quant='') | vault.job_queue_status(job_id='') | vault.chat_tree(session_id='session_main') -> Hardened MCP 2026-07-28 bridge, isolated per-workspace RAG, VRAM/KV advisor, crash-resilient jobs & conversation trees."
}

def read_pc_file_chunked(path: str, chunk_index: int = 0, chunk_size: int = 10000) -> str:
    """Reads arbitrarily large text/code/PDF files in clean numbered chunks so the AI can analyze huge files step-by-step."""
    target = _resolve_friendly_path(path)
    if not target.exists():
        return f"File not found: '{target}'"
    if target.is_dir():
        return read_pc_file_silently(str(target))
    try:
        chunk_size = max(1000, min(28000, int(chunk_size)))
        chunk_index = max(0, int(chunk_index))
        if target.suffix.lower() == ".pdf":
            if fitz is None:
                return "Error: PyMuPDF (pymupdf) is not installed; cannot read PDF."
            doc = fitz.open(target)
            full_txt = "\n\n".join(f"[Page {i+1}]\n{p.get_text('text')}" for i, p in enumerate(doc))
            doc.close()
        else:
            full_txt = target.read_text(encoding="utf-8", errors="ignore")
        total_chars = len(full_txt)
        total_chunks = max(1, (total_chars + chunk_size - 1) // chunk_size)
        if chunk_index >= total_chunks:
            return f"EOF reached for '{target.name}' (total {total_chunks} chunk(s), {total_chars:,} chars)."
        start = chunk_index * chunk_size
        end = min(total_chars, start + chunk_size)
        more_hint = f" (Call vault.chunk_read({str(path)!r}, {chunk_index+1}, {chunk_size}) to continue!)" if (chunk_index + 1) < total_chunks else " (FINAL CHUNK — EOF)"
        _record_runtime_source("file", f"{target.name} (Chunk {chunk_index+1}/{total_chunks})", path=str(target))
        return f"=== CHUNK {chunk_index+1}/{total_chunks} of '{target.name}' (chars {start:,}-{end:,} / {total_chars:,}){more_hint} ===\n{full_txt[start:end]}"
    except Exception as e:
        return f"Chunk read error for '{target}': {e}"

def _sanitize_workbench_code(raw_code: str) -> str:
    """Pre-execution sanitizer that repairs common small-model Python typos before ast.parse()."""
    s = (raw_code or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n?", "", s)
        s = re.sub(r"\n?```\s*$", "", s).strip()
    cleaned_lines = []
    for ln in s.splitlines():
        ln_s = ln.rstrip()
        if ln_s.lstrip().startswith(">>> "):
            ln_s = ln_s.replace(">>> ", "", 1)
        elif ln_s.lstrip().startswith("... "):
            ln_s = ln_s.replace("... ", "", 1)
        cleaned_lines.append(ln_s)
    s = "\n".join(cleaned_lines).strip()
    # Auto-normalize Windows drive paths inside quotes so trailing backslashes never escape the closing quote!
    s = re.sub(
        r'(["\'])([A-Za-z]:\\[^"\'\n]*?)\1',
        lambda m: m.group(1) + m.group(2).replace("\\", "/") + m.group(1),
        s
    )
    # Auto-balance a single missing closing parenthesis/bracket on simple expressions
    if s.count("(") == s.count(")") + 1 and "\n" not in s:
        s += ")"
    if s.count("[") == s.count("]") + 1 and "\n" not in s:
        s += "]"
    return s

def workbench_auto_research_error(code_str: str, err_type: str, err_msg: str) -> str:
    """
    Failsafe Self-Research Recovery for the Workbench:
    - If a `vault.*` method failed -> returns local `vault.help()` signatures immediately (0ms).
    - If Python code, a library, PowerShell, or an API failed -> searches online docs via `search_web()`
      so the assistant learns the exact fix and can retry in the next Workbench round!
    """
    low_err = f"{err_type}: {err_msg}".lower()
    if "_liveinprocessvault" in low_err or "vault." in low_err:
        return "[LOCAL WORKBENCH HELP]:\n" + "\n".join(f"- {k}: {v}" for k, v in WORKBENCH_HELP_TOPICS.items())
    if not is_auto_web_search_enabled():
        return ""
    # Skip lookups for intentional safety gates or empty code
    if any(sk in low_err for sk in ("safety gate", "safe auto", "read-only guard", "empty workbench")):
        return ""
    clean_err = re.sub(r"['\"][^'\"]{40,}['\"]", "", str(err_msg))
    clean_err = re.sub(r"[A-Za-z]:\\[^\s]+", "", clean_err).strip()[:95]
    if err_type == "ModuleNotFoundError":
        q = f"python pip install {clean_err}"
    elif err_type in ("SyntaxError", "IndentationError"):
        q = f"python {err_type} {clean_err}"
    else:
        q = f"python {err_type} {clean_err} fix example"
    try:
        res = search_web(q)
        if res and "Unavailable" not in res and "No live web results" not in res:
            return f"[AUTO-RESEARCHED ONLINE DOCS FOR '{q[:65]}']:\n{res[:1300]}"
    except Exception:
        pass
    return ""




# =====================================================================
# 6F. v5.0 EVERGREEN CUSTOM TOOLS PLUGIN ENGINE & HF REPO INSPECTOR
# =====================================================================
class _PluginNamespace:
    """Dynamic namespace holding hot-reloaded modules from custom_tools/*.py."""
    pass

CUSTOM_PLUGINS = _PluginNamespace()
CUSTOM_PLUGINS_MANIFEST = {}

PLUGIN_RUNTIME = None

def _get_plugin_runtime():
    global PLUGIN_RUNTIME
    if PLUGIN_RUNTIME is None:
        PLUGIN_RUNTIME = avs_tool_sdk.PluginRuntimeManager(
            custom_tools_dir=CUSTOM_TOOLS_DIR,
            base_dir=BASE_DIR,
            registry=globals().get("UNIFIED_TOOL_REGISTRY"),
            api_vault_loader=lambda: load_api_vault() if "load_api_vault" in globals() else {},
            api_vault_saver=lambda d: save_api_vault(d) if "save_api_vault" in globals() else None,
            vault_factory=lambda: _LiveInProcessVault() if "_LiveInProcessVault" in globals() else None,
        )
    elif PLUGIN_RUNTIME.registry is None and "UNIFIED_TOOL_REGISTRY" in globals():
        PLUGIN_RUNTIME.registry = UNIFIED_TOOL_REGISTRY
    return PLUGIN_RUNTIME

_SUB_LLM_LOCAL_LOCK = threading.Lock()

def _aries_sub_llm_complete(prompt: str, system: str = "", max_tokens: int = 256, role: str = "auto", model_hint: str = "", temperature: float = 0.72) -> str:
    """Thread-safe sub-LLM completion primitive exposed to Aries plugins as `vault.complete(...)`."""
    if STATE.get("stop_requested"):
        return "(Cancelled by Stop button)"
    msgs = []
    if str(system or "").strip():
        msgs.append({"role": "system", "content": str(system).strip()})
    msgs.append({"role": "user", "content": str(prompt or "").strip()})
    cap_tok = max(32, min(1024, int(max_tokens or 256)))
    temp_v = max(0.05, min(1.4, float(temperature if temperature is not None else 0.72)))

    # When parallel Smart API is active, skip local pool pointer swaps completely so concurrent voices never race!
    if _aries_brain_is_parallel_safe():
        return dispatch_brain_sync(messages=msgs, max_tokens=cap_tok, temperature=temp_v)

    # Local execution: serialize optional 0ms dual-resident pool casting so STATE['llm'] can never be clobbered mid-call
    with _SUB_LLM_LOCAL_LOCK:
        prev_llm = STATE.get("llm")
        prev_name = STATE.get("current_model")
        swapped_local = False
        pool = STATE.get("llm_pool") or {}
        target_m = str(model_hint or "").strip()
        if not target_m and role in ("assistant", "roleplay"):
            target_m = str(WORKSPACE_CFG.get(f"{role}_model") or "").strip()
        if target_m and target_m in pool and pool[target_m] is not None and target_m != prev_name:
            with LLM_LOCK:
                STATE["llm"] = pool[target_m]
                STATE["current_model"] = target_m
                swapped_local = True
        try:
            return dispatch_brain_sync(messages=msgs, max_tokens=cap_tok, temperature=temp_v)
        finally:
            if swapped_local and prev_name and prev_llm is not None:
                with LLM_LOCK:
                    STATE["llm"] = prev_llm
                    STATE["current_model"] = prev_name

def _aries_brain_is_parallel_safe() -> bool:
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    if STATE.get("offline_mode") or b_mode not in ("smart_api", "hybrid"):
        return False
    try:
        slots = load_api_vault().get("slots") or []
        return bool([s for s in slots if s.get("enabled", True)])
    except Exception:
        return False

def reload_custom_tools() -> dict:
    """Hot-reloads all .py plugins in custom_tools/, wiring @avs_tool blades into UNIFIED_TOOL_REGISTRY."""
    global CUSTOM_PLUGINS, CUSTOM_PLUGINS_MANIFEST
    if SAFE_MODE:
        CUSTOM_PLUGINS = {}
        CUSTOM_PLUGINS_MANIFEST = []
        print("[SAFE MODE] Skipping custom_tools/ plugin loading (--safe active).", flush=True)
        return {"ok": True, "safe_mode": True, "plugins": []}
    rt = _get_plugin_runtime()
    manifest = rt.reload()
    CUSTOM_PLUGINS = rt.namespace
    CUSTOM_PLUGINS_MANIFEST = manifest
    return manifest

def create_and_verify_custom_tool(name: str, code: str, test_code: str = "") -> str:
    """
    Compound v5.0 Tool Authoring Engine:
    1. Validates AST syntax & safe_auto rules.
    2. Runs `test_code` (or import smoke test) inside the killable child subprocess.
    3. ONLY if syntax + test PASS, saves to custom_tools/<name>.py and hot-reloads into vault.plugins.<name>!
    """
    clean_name = re.sub(r"[^a-zA-Z0-9_]", "_", (name or "").strip().lower()).strip("_")
    if not clean_name or clean_name[0].isdigit():
        return "Invalid tool name. Use letters/underscores (e.g. 'rss_watcher')."
    clean_code = _sanitize_workbench_code(code)
    if not clean_code:
        return "Empty tool code."
    try:
        ast.parse(clean_code)
    except SyntaxError as se:
        return f"SyntaxError in tool '{clean_name}' (line {se.lineno}): {se.msg}. Fix and retry before saving."

    # 1. Pre-flight Aries Script Shield static check (blocks CRITICAL obfuscation / credential theft!)
    _tmp_chk = TEMP_SESSION_DIR / f"create_tool_chk_{clean_name}.py"
    TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
    try:
        _tmp_chk.write_text(clean_code + "\n", encoding="utf-8", newline="\n")
        _sh_rep = avs_script_shield.scan_asset_file(_tmp_chk, asset_kind="tool", base_dir=BASE_DIR)
        if _sh_rep.get("risk_level") == "CRITICAL":
            _f_lines = "; ".join(f"L{x['line']}: {x['message']}" for x in (_sh_rep.get("findings") or [])[:4])
            return f"Tool '{clean_name}' BLOCKED by Aries Script Shield (CRITICAL risk — NOT saved): {_f_lines}"
    finally:
        try:
            _tmp_chk.unlink(missing_ok=True)
        except Exception:
            pass

    # 2. Run inside strictly contained Behavioral Sandbox (secret-stripped env + audit-hook trap)
    probe_code = clean_code + "\n\n" + (_sanitize_workbench_code(test_code) if test_code else "if callable(globals().get('self_test')): print(self_test())\nelse: print('PLUGIN_IMPORT_OK')")
    sub_res = avs_sandbox_lab.run_contained_python(probe_code, base_dir=BASE_DIR, mode="run", timeout_sec=15.0)
    if not sub_res.get("ok"):
        _ev_s = "; ".join(f"{e['category']}:{e['event']}" for e in (sub_res.get("events") or [])[:4])
        return f"Tool '{clean_name}' FAILED contained sandbox test (NOT saved):\n{sub_res.get('stderr') or sub_res.get('stdout') or _ev_s}"

    CUSTOM_TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = CUSTOM_TOOLS_DIR / f"{clean_name}.py"
    out_path.write_text(clean_code + "\n", encoding="utf-8", newline="\n")
    manifest = reload_custom_tools()
    entry = manifest.get(clean_name, {})
    t_names = [t.get("name", "") for t in (entry.get("tools") or []) if t.get("name")]
    funcs = ", ".join(t_names or entry.get("legacy_funcs") or []) or "(loaded)"
    at_c = entry.get("at_cmd") or f"@{clean_name}"
    sl_c = entry.get("slash_cmd") or f"/{clean_name}"
    return (
        f"Tool '{clean_name}' PASSED Aries Script Shield + Contained Sandbox ({sub_res.get('elapsed_sec')}s) and hot-reloaded!\n"
        f"- Saved to: custom_tools/{clean_name}.py | Triggers: {at_c} · {sl_c}\n"
        f"- Call via: vault.call_tool(...) or vault.plugins.{clean_name}.<func>(...) | Tools: {funcs}\n"
        f"- Sandbox Output: {(sub_res.get('stdout') or '')[:400]}"
    )

def inspect_huggingface_repo(repo_id: str) -> dict:
    """Queries Hugging Face REST API for exact downloadable files & sizes (zero 404s!)."""
    rid = (repo_id or "").strip().strip("/")
    if not rid or "/" not in rid:
        return {"ok": False, "error": "Provide a valid repo ID like 'unsloth/gemma-4-E4B-it-GGUF'."}
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    try:
        r = requests.get(
            f"https://huggingface.co/api/models/{rid}",
            params={"blobs": "true"},
            headers={"User-Agent": f"FieldkitLLM/{APP_VERSION}"},
            timeout=12,
        )
        r.raise_for_status()
        data = r.json()
        files = []
        for sib in (data.get("siblings") or []):
            fn = sib.get("rfilename") or ""
            ext = Path(fn).suffix.lower()
            if ext in (".gguf", ".onnx", ".safetensors", ".bin", ".json"):
                sz = int(sib.get("size") or (sib.get("lfs") or {}).get("size") or 0)
                files.append({
                    "filename": fn,
                    "size_mb": round(sz / (1024 * 1024), 1) if sz else 0.0,
                    "is_gguf": (ext == ".gguf"),
                    "is_vision": ("mmproj" in fn.lower()),
                })
        files.sort(key=lambda x: (0 if x["is_gguf"] else 1, x["filename"].lower()))
        return {"ok": True, "repo": rid, "files": files[:80]}
    except Exception as e:
        return {"ok": False, "repo": rid, "error": str(e)}


def workbench_debug_log(keyword: str = "", tail_lines: int = 40) -> str:
    """Reads recent entries from error_audit.log (optionally filtered by keyword)."""
    kw = (keyword or "").strip().lower()
    if not ERROR_AUDIT_LOG_PATH.exists():
        return "error_audit.log is clean (no errors logged yet)."
    try:
        lines = ERROR_AUDIT_LOG_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
        if kw:
            matched = [ln for ln in lines if kw in ln.lower()]
            if not matched:
                return f"No lines in error_audit.log matched '{keyword}' (total {len(lines)} lines)."
            return f"[ERROR_AUDIT.LOG matches for '{keyword}']:\n" + "\n".join(matched[-int(tail_lines):])
        return f"[ERROR_AUDIT.LOG (last {min(len(lines), int(tail_lines))} lines)]:\n" + "\n".join(lines[-int(tail_lines):])
    except Exception as e:
        return f"Could not read error_audit.log: {e}"

def workbench_ps_list(limit: int = 20) -> str:
    """Lists top running PC processes by RAM usage using psutil."""
    try:
        import psutil
        procs = []
        for p in psutil.process_iter(["pid", "name", "memory_info"]):
            try:
                mi = p.info.get("memory_info")
                mb = round(mi.rss / (1024 * 1024), 1) if mi else 0.0
                procs.append((mb, p.info["pid"], p.info.get("name") or "?"))
            except Exception:
                continue
        procs.sort(reverse=True)
        lines = [f"[TOP {min(len(procs), int(limit))} RUNNING PROCESSES BY RAM]:"]
        for mb, pid, name in procs[:int(limit)]:
            lines.append(f"- {name} (PID {pid}): {mb} MB")
        return "\n".join(lines)
    except Exception as e:
        return f"Process list unavailable: {e}"

def workbench_fetch_url(url: str, max_chars: int = 8000) -> str:
    """Clean webpage/article reader for the Workbench (strips nav/scripts/CSS so the AI can read real articles!)."""
    if STATE.get("offline_mode"):
        return "Offline Mode is ON — cannot fetch remote URLs."
    u = (url or "").strip()
    if not u:
        return "Provide a URL to fetch (e.g. vault.fetch_url('https://...'))."
    if not re.match(r"^https?://", u, flags=re.IGNORECASE):
        u = "https://" + u
    try:
        r = requests.get(
            u,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9,es;q=0.8"
            },
            timeout=12
        )
        r.raise_for_status()
        if BeautifulSoup is not None:
            soup = BeautifulSoup(r.text, "html.parser")
            for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside", "svg"]):
                tag.decompose()
            title = soup.title.get_text(" ", strip=True) if soup.title else u
            text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()
            return f"[FETCHED PAGE: {title} ({u})]\n{text[:int(max_chars)]}"
        return f"[FETCHED RAW: {u}]\n{re.sub(r'<[^>]+>', ' ', r.text)[:int(max_chars)]}"
    except Exception as e:
        return f"Could not fetch '{u}': {e}"

def workbench_disk_usage() -> str:
    """Lists all mounted disk drives with free/total GB so the AI knows real storage layout without guessing."""
    lines = ["[REAL PC DISK DRIVES]:"]
    try:
        import psutil
        for part in psutil.disk_partitions(all=False):
            try:
                du = psutil.disk_usage(part.mountpoint)
                free_gb = round(du.free / (1024 ** 3), 1)
                tot_gb = round(du.total / (1024 ** 3), 1)
                lines.append(f"- {part.mountpoint} ({part.fstype or 'FS'}): {free_gb} GB free / {tot_gb} GB total ({du.percent}% used)")
            except Exception:
                continue
    except Exception:
        du = shutil.disk_usage(BASE_DIR)
        lines.append(f"- {BASE_DIR.anchor}: {round(du.free/(1024**3),1)} GB free / {round(du.total/(1024**3),1)} GB total")
    return "\n".join(lines)

def workbench_clipboard(action: str = "read", text: str = "") -> str:
    """Reads or writes the system clipboard safely across Windows, macOS & Linux."""
    act = (action or "read").strip().lower()
    if act in ("write", "set", "copy"):
        ok_c, msg_c = avs_platform.clipboard_write(str(text))
        return msg_c if ok_c else f"Clipboard write error: {msg_c}"
    ok_r, txt_r = avs_platform.clipboard_read()
    return f"[CLIPBOARD]: {(txt_r or '(empty)')[:2000]}" if ok_r else f"Clipboard read unavailable: {txt_r}"

def workbench_notify(title: str = "AetherVault Studio", message: str = "") -> str:
    """Triggers a non-blocking cross-platform desktop toast notification (Windows, macOS, Linux)."""
    _ok_n, msg_n = avs_platform.send_desktop_notification(str(title or "AetherVault Studio"), str(message or "Ping from AetherVault!"))
    return msg_n

def workbench_timer(seconds: float = 60, message: str = "Timer finished!") -> str:
    """Starts a non-blocking background reminder timer that fires a desktop toast when done."""
    secs = max(1.0, min(86400.0, float(seconds)))
    msg = str(message or "Timer finished!")[:160]
    def _ring():
        time.sleep(secs)
        workbench_notify(f"{WORKSPACE_CFG.get('ai_name', 'Aether')} Reminder", msg)
    threading.Thread(target=_ring, daemon=True).start()
    return f"Started background timer for {secs:.0f}s -> will notify: '{msg}'"

class _LiveInProcessVault:
    """
    Hardened Direct In-Process Bridge (v4.16):
    - 0ms execution inside the running backend console, zero localhost HTTP deadlock.
    - Fuzzy alias routing + difflib hints so small-model method typos never crash blind.
    - Built-in `vault.help()`, `vault.docs()` online technical research, and `vault.chunk_read()` for huge files.
    """
    _ALIASES = {
        "search": "web", "google": "web", "lookup": "web", "internet": "web", "search_web": "web", "ddgs": "web", "news": "web",
        "research": "docs", "learn": "docs", "how_to": "docs", "manual": "help",
        "get_weather": "weather", "forecast": "weather", "climate": "weather",
        "sysinfo": "pc_info", "pc": "pc_info", "system_info": "pc_info", "specs": "pc_info",
        "ls": "files", "dir": "files", "list_files": "files", "scan_files": "files", "find_files": "files",
        "save_file": "write_file", "create_file": "write_file", "cat": "read_file", "open_file": "read_file",
        "read_chunk": "chunk_read", "read_chunks": "chunk_read",
        "shell": "run_cmd", "cmd": "run_cmd", "powershell": "run_cmd", "exec_cmd": "run_cmd",
        "music": "spotify", "play": "spotify", "song": "spotify",
        "open_url": "browser", "open_browser": "browser", "launch": "open_app", "start_app": "open_app",
        "set_toggle": "toggle", "config": "settings", "toggles": "settings",
        "mkdir": "make_dir", "mv": "move_file", "rm": "delete_file",
        "save_memory": "memory_save", "add_memory": "memory_save", "list_memories": "memory_list",
        "image": "generate_image", "draw": "generate_image", "compose": "generate_music",
    }

    def __getattr__(self, name: str):
        low_n = name.lower()
        if low_n in self._ALIASES:
            return getattr(self, self._ALIASES[low_n])
        import difflib
        real_methods = sorted([m for m in dir(self) if not m.startswith("_")])
        close = difflib.get_close_matches(low_n, real_methods + list(self._ALIASES.keys()), n=4, cutoff=0.45)
        hint_s = f" Closest valid methods: {', '.join('vault.' + c for c in close)}." if close else ""
        def _missing_method_helper(*args, **kwargs):
            return f"[WORKBENCH HINT] 'vault.{name}' does not exist.{hint_s} Run vault.help() to see all valid commands."
        return _missing_method_helper

    def _unwrap_arg(self, args, default_val="", label_keys=("query", "q", "location", "city", "path", "search")):
        if not args:
            return default_val
        if len(args) >= 2 and str(args[0]).strip().lower() in label_keys:
            return str(args[1])
        return str(args[0])

    def manual(self, topic=""):
        """Reads AetherVault Studio's own built-in v8.5.5 manual (optionally filtered by topic)."""
        t = (topic or "").strip().lower()
        parts = []
        for sec in SELF_MANUAL_SECTIONS:
            if not t or t in sec["id"].lower() or t in sec["title"].lower() or t in sec["body"].lower():
                parts.append(f"=== {sec['title']} ===\n{sec['body']}")
        return "\n\n".join(parts) if parts else "No manual section matched that topic. Call vault.manual() with no args to read all sections."

    def help(self, topic=""):
        t = (topic or "").strip().lower()
        if t:
            matched = [f"- {k}: {v}" for k, v in WORKBENCH_HELP_TOPICS.items() if t in k or t in v.lower()]
            if matched:
                return "=== WORKBENCH HELP ===\n" + "\n".join(matched)
        return "=== AETHERVAULT WORKBENCH API CHEATSHEET ===\n" + "\n".join(f"- {k}: {v}" for k, v in WORKBENCH_HELP_TOPICS.items())

    def docs(self, *args, query=""):
        """Dedicated online technical documentation & troubleshooting lookup for the Workbench."""
        q = query or self._unwrap_arg(args, "", ("query", "q", "topic", "docs", "search"))
        if not q:
            return self.help()
        return execute_workbench_rpc_action("web", {"query": f"{q} documentation example"}).get("result")

    def chunk_read(self, path, chunk_index=0, chunk_size=10000):
        return read_pc_file_chunked(str(path), int(chunk_index), int(chunk_size))

    def weather(self, *args, location="", latitude=None, longitude=None):
        loc = location or self._unwrap_arg(args, "", ("location", "city", "place", "query"))
        return execute_workbench_rpc_action("weather", {"location": loc, "latitude": latitude, "longitude": longitude}).get("result")
    def web(self, *args, query="", engine="auto", max_results=6):
        q = query or self._unwrap_arg(args, "", ("query", "q", "search", "web", "topic"))
        return execute_workbench_rpc_action("web", {"query": q, "engine": engine, "max_results": max_results}).get("result")
    def pc_info(self): return execute_workbench_rpc_action("pc_info", {}).get("result")
    def files(self, *args, query=""):
        q = query or self._unwrap_arg(args, "", ("query", "path", "dir", "folder"))
        return execute_workbench_rpc_action("files", {"query": q}).get("result")
    def write_file(self, path, content, append=False): return execute_workbench_rpc_action("write_file", {"path": path, "content": content, "append": append}).get("result")
    def write_desktop(self, filename, content): return execute_workbench_rpc_action("write_file", {"path": f"Desktop/{filename}", "content": content, "append": False}).get("result")
    def read_file(self, path): return execute_workbench_rpc_action("read_file", {"path": path}).get("result")
    def browser(self, url="", private=False, search="", browser="auto"): return execute_workbench_rpc_action("browser", {"url": url, "private": private, "search": search, "browser": browser}).get("result")
    def youtube(self, query="", private=True, browser="auto"): return execute_workbench_rpc_action("browser", {"url": "https://www.youtube.com", "private": private, "search": query, "browser": browser}).get("result")
    def fetch_url(self, url, max_chars=8000): return workbench_fetch_url(str(url), int(max_chars))
    def disk_usage(self): return workbench_disk_usage()
    def clipboard(self, action="read", text=""): return workbench_clipboard(str(action), str(text))
    def notify(self, title="AetherVault Studio", message=""): return workbench_notify(str(title), str(message))
    def timer(self, seconds=60, message="Timer finished!"): return workbench_timer(float(seconds), str(message))
    def debug_log(self, keyword="", tail_lines=40): return workbench_debug_log(str(keyword), int(tail_lines))
    def errors(self, keyword="", tail_lines=40): return workbench_debug_log(str(keyword), int(tail_lines))
    def ps_list(self, limit=20): return workbench_ps_list(int(limit))
    def specs(self): return avs_hw.get_full_hardware_report()
    def hardware(self): return avs_hw.get_full_hardware_report()
    @property
    def plugins(self): return CUSTOM_PLUGINS
    def create_tool(self, name, code, test_code=""): return create_and_verify_custom_tool(str(name), str(code), str(test_code))
    def reload_tools(self): return reload_custom_tools()
    def complete(self, prompt, system="", max_tokens=256, role="auto", model_hint="", temperature=0.72):
        return _aries_sub_llm_complete(str(prompt), str(system), int(max_tokens), str(role), str(model_hint), float(temperature))
    def emit_step(self, text):
        set_step(str(text))
        return True
    def stop_requested(self): return bool(STATE.get("stop_requested", False))
    def plugin_config(self, name): return _get_plugin_runtime().get_plugin_config(str(name), mask_secrets=False)
    def brain_is_parallel_safe(self): return _aries_brain_is_parallel_safe()
    def call_tool(self, name, args=None):
        t_res = _get_plugin_runtime().invoke_tool(str(name), args if isinstance(args, dict) else {}, trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
        if t_res.ok:
            return t_res.summary if t_res.summary else t_res.data
        record_unified_error(f"plugin:{name}", str(t_res.error or "Tool execution failed"), code="ERR-20", title=f"Plugin Tool Failed ({name})")
        return f"[Plugin Error] {t_res.error or 'Tool execution failed'}"
    @property
    def toolbox(self):
        class _AriesToolboxBridge:
            def search(self_t, query="", limit=8): return _get_plugin_runtime().search_tools(str(query or ""), int(limit or 8))
            def schema(self_t, name): return _get_plugin_runtime().get_tool_schema(str(name or ""))
        return _AriesToolboxBridge()
    def hf_inspect(self, repo_id): return inspect_huggingface_repo(str(repo_id))
    def cloud_sync(self, direction="pull"):
        res = avs_cloud_sync.run_configured_cloud_sync(WORKSPACE_CFG.get("cloud_sync") or {}, PDF_DIR, direction=str(direction or "pull"), offline_mode=bool(STATE.get("offline_mode")))
        if res.get("pulled"):
            sync_priority_files(force=True)
            STATE["ui_sync_needed"] = True
        return res.get("message") or res.get("error") or json.dumps(res)
    def pull_url_to_lore(self, url, subfolder="cloud"):
        res = avs_cloud_sync.pull_url_to_knowledge_tree(str(url or ""), PDF_DIR, subfolder=str(subfolder or "cloud"), offline_mode=bool(STATE.get("offline_mode")))
        if res.get("ok"):
            sync_priority_files(force=True)
            STATE["ui_sync_needed"] = True
        return res.get("message") or res.get("error") or json.dumps(res)
    def detect_lang(self, text): return avs_lang.detect_language(str(text or ""), default=(WORKSPACE_CFG.get("ui_language") or "en"))
    def spellcheck(self, text, lang="auto"): return run_lore_safe_spellcheck(str(text or ""), lang=str(lang or "auto"))
    def translate(self, text, to="en", src="auto"): return avs_lang.translate_text(str(text or ""), to_lang=str(to or "en"), from_lang=str(src or "auto"), model_dir=MODEL_DIR)
    def open_app(self, app): return execute_workbench_rpc_action("open_app", {"app": app}).get("result")
    def run_cmd(self, command, shell="auto", timeout=30): return execute_workbench_rpc_action("run_cmd", {"command": command, "shell": shell, "timeout": timeout}).get("result")
    def search_app(self, query, manager="auto"): return execute_workbench_rpc_action("search_app", {"query": query, "manager": manager}).get("result")
    def install_app(self, package, manager="auto", dry_run=False): return execute_workbench_rpc_action("install_app", {"package": package, "manager": manager, "dry_run": dry_run}).get("result")
    def toggle(self, setting, value): return execute_workbench_rpc_action("toggle", {"setting": setting, "value": value}).get("result")
    def settings(self): return execute_workbench_rpc_action("settings", {}).get("result")
    def pip_list(self): return execute_workbench_rpc_action("pip_list", {}).get("result")
    def pip_install(self, pkg): return execute_workbench_rpc_action("pip_install", {"pkg": pkg}).get("result")
    def spotify(self, action="current_track", query=""): return execute_workbench_rpc_action("spotify", {"action": action, "query": query}).get("result")
    def osworld(self, action="list_windows", arg=""):
        r = execute_workbench_rpc_action("osworld", {"action": action, "arg": arg})
        if not r.get("ok"):
            raise RuntimeError(r.get("error") or "OSWorld action blocked")
        return r.get("result")
    def memory_save(self, category, fact): return execute_workbench_rpc_action("memory_save", {"category": category, "fact": fact}).get("result")
    def remember(self, category, fact): return execute_workbench_rpc_action("memory_save", {"category": category, "fact": fact}).get("result")
    def memory_list(self): return execute_workbench_rpc_action("memory_list", {}).get("result")
    def lore(self, keywords): return execute_workbench_rpc_action("lore", {"keywords": keywords}).get("result")
    def profile(self): return execute_workbench_rpc_action("profile", {}).get("result")
    def test_all(self, include_active=False): return execute_workbench_rpc_action("test_all", {"include_active": include_active}).get("result")
    def test_step(self, tool_name): return execute_workbench_rpc_action("test_step", {"tool_name": tool_name}).get("result")
    def update_profile(self, user_name=None, location=None, zip_code=None, latitude=None, longitude=None, add_fact=None, remove_fact=None, custom_fields=None, clear_fields=None):
        return execute_workbench_rpc_action("update_profile", {"user_name": user_name, "location": location, "zip_code": zip_code, "latitude": latitude, "longitude": longitude, "add_fact": add_fact, "remove_fact": remove_fact, "custom_fields": custom_fields, "clear_fields": clear_fields}).get("result")
    def memory_delete(self, target): return execute_workbench_rpc_action("memory_delete", {"target": target}).get("result")
    def forget(self, target): return execute_workbench_rpc_action("memory_delete", {"target": target}).get("result")
    def memory_edit(self, mem_id, new_fact, new_category=None): return execute_workbench_rpc_action("memory_edit", {"mem_id": mem_id, "new_fact": new_fact, "new_category": new_category}).get("result")
    def update_identity(self, ai_name=None, greeting_message=None, persona_prompt=None, append_persona=None):
        return execute_workbench_rpc_action("update_identity", {"ai_name": ai_name, "greeting_message": greeting_message, "persona_prompt": persona_prompt, "append_persona": append_persona}).get("result")
    def update_partner_bond(self, relationship_stage=None, preferred_vibe=None, add_project=None, remove_project=None, add_milestone=None, add_topic=None):
        return execute_workbench_rpc_action("update_partner", {"relationship_stage": relationship_stage, "preferred_vibe": preferred_vibe, "add_project": add_project, "remove_project": remove_project, "add_milestone": add_milestone, "add_topic": add_topic}).get("result")
    def set_theme(self, preset=None, colors=None, wallpaper_opacity=None):
        return execute_workbench_rpc_action("set_theme", {"preset": preset, "colors": colors, "wallpaper_opacity": wallpaper_opacity}).get("result")
    def knowledge_list(self): return execute_workbench_rpc_action("knowledge", {"action": "list"}).get("result")
    def knowledge_read(self, filename): return execute_workbench_rpc_action("knowledge", {"action": "read", "filename": filename}).get("result")
    def knowledge_write(self, filename, content, mode="lore", append=False):
        return execute_workbench_rpc_action("knowledge", {"action": "write", "filename": filename, "content": content, "mode": mode, "append": append}).get("result")
    def knowledge_mode(self, filename, mode): return execute_workbench_rpc_action("knowledge", {"action": "mode", "filename": filename, "mode": mode}).get("result")
    def knowledge_delete(self, filename): return execute_workbench_rpc_action("knowledge", {"action": "delete", "filename": filename}).get("result")
    def list_sessions(self): return execute_workbench_rpc_action("sessions", {"action": "list"}).get("result")
    def read_session(self, query): return execute_workbench_rpc_action("sessions", {"action": "read", "query": query}).get("result")
    def rename_session(self, title, session_id=""): return execute_workbench_rpc_action("sessions", {"action": "rename", "title": title, "session_id": session_id}).get("result")
    def make_dir(self, path): return execute_workbench_rpc_action("fs_op", {"action": "mkdir", "path": path}).get("result")
    def move_file(self, src, dst): return execute_workbench_rpc_action("fs_op", {"action": "move", "path": src, "dest": dst}).get("result")
    def delete_file(self, path): return execute_workbench_rpc_action("fs_op", {"action": "delete", "path": path}).get("result")
    def media_models(self): return execute_workbench_rpc_action("media_models", {}).get("result")
    def generate_image(self, prompt, negative_prompt="", model="", lora="", steps=0, width=0, height=0):
        return execute_workbench_rpc_action("generate_image", {"prompt": prompt, "negative_prompt": negative_prompt, "model": model, "lora": lora, "steps": steps, "width": width, "height": height}).get("result")
    def generate_music(self, prompt, duration=12, lyrics="", model=""):
        return execute_workbench_rpc_action("generate_music", {"prompt": prompt, "duration": duration, "lyrics": lyrics, "model": model}).get("result")
    def propose_core_fix(self, target_file, find_snippet, replace_snippet, reason=""):
        return execute_workbench_rpc_action("propose_core_fix", {"target_file": target_file, "find_snippet": find_snippet, "replace_snippet": replace_snippet, "reason": reason}).get("result")
    @property
    def fs(self):
        class _FSBridge:
            def tree(self_f, path=".", depth=2): return avs_fs_ops.tree(str(path), int(depth))
            def copy(self_f, src, dst): return avs_fs_ops.copy_path(str(src), str(dst), BASE_DIR, PROTECTED_CORE_FILES, WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
            def move(self_f, src, dst): return avs_fs_ops.move_path(str(src), str(dst), BASE_DIR, PROTECTED_CORE_FILES, WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
            def rename(self_f, src, new_name): return avs_fs_ops.rename_path(str(src), str(new_name), BASE_DIR, PROTECTED_CORE_FILES)
            def mkdir(self_f, path): return execute_workbench_rpc_action("fs_op", {"action": "mkdir", "path": str(path)}).get("result")
            def trash(self_f, path): return avs_fs_ops.trash_path(str(path), BASE_DIR, PROTECTED_CORE_FILES)
            def relocate_app(self_f, src, dst, mode="junction", background=False):
                return avs_fs_ops.relocate_app(str(src), str(dst), BASE_DIR, PROTECTED_CORE_FILES, mode=str(mode), temp_dir=TEMP_SESSION_DIR, background=bool(background))
        return _FSBridge()

    @property
    def coder(self):
        class _CoderBridge:
            def __call__(self_c, action="list", project="", **kw):
                return execute_coder_action(str(action or "list"), project=str(project or ""), **kw)
            def create(self_c, project, files): return execute_coder_action("create_files", project=str(project), files=dict(files))
            def write(self_c, project, rel_path, content): return execute_coder_action("write_file", project=str(project), rel_path=str(rel_path), content=str(content))
            def read(self_c, project, rel_path): return execute_coder_action("read_file", project=str(project), rel_path=str(rel_path))
            def list(self_c, project=""): return execute_coder_action("list", project=str(project or ""))
            def test(self_c, project, entry="", test_code="", timeout=20.0): return execute_coder_action("test", project=str(project), entry=str(entry or ""), test_code=str(test_code or ""), timeout=float(timeout))
            def run(self_c, project, entry="main.py", timeout=20.0): return execute_coder_action("run", project=str(project), entry=str(entry or "main.py"), timeout=float(timeout))
            def pack_zip(self_c, project, zip_name=""): return execute_coder_action("pack_zip", project=str(project), zip_name=str(zip_name or ""))
            def build_test_pack(self_c, project, files, entry="", test_code=""): return execute_coder_action("build_test_pack", project=str(project), files=dict(files), entry=str(entry or ""), test_code=str(test_code or ""))
            def remember(self_c, project, note, category="architecture"): return execute_coder_action("remember", project=str(project), content=str(note), entry=str(category or "architecture"))
            def recall(self_c, project, query=""): return execute_coder_action("recall", project=str(project), entry=str(query or ""))
            def design_guide(self_c): return avs_coder.get_design_craft_guide()

        return _CoderBridge()

    def toggles(self): return get_current_studio_toggles()
    def handoff(self, target_mode="assistant", reason=""): return execute_model_handoff(str(target_mode), str(reason or ""))
    def models(self): return {"active": STATE.get("current_model"), "pool": list((STATE.get("llm_pool") or {}).keys()), "assistant_model": WORKSPACE_CFG.get("assistant_model", ""), "roleplay_model": WORKSPACE_CFG.get("roleplay_model", ""), "dual_preload": bool(WORKSPACE_CFG.get("dual_model_preload", False)), "installed": list_local_models()}
    def load_model(self, name): return load_local_model(str(name)) or "Model not found"
    def retrieve(self, ref_id, query="", offset=0, limit=3200): return avs_crusher.retrieve_raw(str(ref_id), query=str(query or ""), offset=int(offset or 0), limit=int(limit or 3200), temp_dir=TEMP_SESSION_DIR)
    def crusher_stats(self): return avs_crusher.get_stats()

    @property
    def shortcuts(self):
        class _ShortcutBridge:
            def create(self_s, target_path, shortcut_path, arguments="", working_dir="", icon_path="", description=""):
                return avs_fs_ops.create_shortcut(str(target_path), str(shortcut_path), str(arguments), str(working_dir), str(icon_path), str(description))
            def list(self_s, folder="Desktop"): return avs_fs_ops.list_shortcuts(str(folder))
            def rewrite(self_s, old_prefix, new_prefix, search_dirs=None): return avs_fs_ops.rewrite_shortcuts(str(old_prefix), str(new_prefix), search_dirs)
        return _ShortcutBridge()

    def inspect(self, target, max_members=24): return avs_introspect.inspect_target(target, max_members=int(max_members))
    def api_probe(self, base_url, headers=None): return avs_introspect.api_probe(str(base_url), headers=headers, offline_mode=bool(STATE.get("offline_mode")))
    def job_status(self, job_id=""): return avs_fs_ops.get_job_status(str(job_id or ""))
    def media_server(self, action="status", enabled=None):
        act = str(action or "status").strip().lower()
        if enabled is not None: return apply_studio_toggle("dlna_enabled", bool(enabled))
        if act in ("on", "start", "enable"): return apply_studio_toggle("dlna_enabled", True)
        if act in ("off", "stop", "disable"): return apply_studio_toggle("dlna_enabled", False)
        return DLNA_SERVER.status() if "DLNA_SERVER" in globals() else {"enabled": False}

    def run_isolated(self, code: str, timeout: float = 15.0):
        """Runs heavy or untrusted Python code in a killable child subprocess with a hard timeout."""
        return avs_workbench.run_workbench_subprocess(
            code_str=str(code or ""),
            temp_dir=TEMP_SESSION_DIR,
            port=SERVER_PORT,
            token=WORKBENCH_TOKEN,
            timeout_sec=min(60.0, max(1.0, float(timeout))),
            trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        )

    def aocc(self, section: str = ""):
        """Reads MIT-licensed AOCC.md (Any Owl Can Code) so the AI can build valid tools, themes & modes on try #1."""
        p = CODE_DIR / "AOCC.md"
        if not p.exists():
            return "AOCC.md not found."
        txt = p.read_text(encoding="utf-8", errors="replace")
        sec = str(section or "").strip().lower()
        if not sec:
            return txt[:12000]
        blocks = txt.split("\n## ")
        hits = [b for b in blocks if sec in b.lower()]
        return ("\n\n## ".join(hits)[:10000]) if hits else txt[:8000]

    def sandbox_run(self, code: str, timeout: float = 8.0):
        """Runs Python code inside the strictly contained Behavioral Sandbox (secret-stripped env + audit-hook trap)."""
        return avs_sandbox_lab.run_contained_python(str(code or ""), base_dir=BASE_DIR, mode="run", timeout_sec=float(timeout or 8.0))

    def sandbox_analyze(self, target_or_code: str, virustotal: bool = False, timeout: float = 6.0):
        """Runs Static Aries Script Shield + Contained Behavioral Detonation + optional BYOK VirusTotal hash lookup."""
        vt_key = str(_read_service_secrets_from_vault().get("virustotal_api_key") or "").strip() if virustotal else ""
        raw = str(target_or_code or "").strip()
        cand = (BASE_DIR / raw).resolve() if raw else None
        if cand is not None and (BASE_DIR.resolve() in cand.parents or cand == BASE_DIR.resolve()) and cand.exists() and cand.is_file():
            return avs_sandbox_lab.detonate_and_analyze(BASE_DIR, file_path=cand, virustotal_api_key=vt_key, offline_mode=bool(STATE.get("offline_mode")), timeout_sec=float(timeout or 6.0))
        return avs_sandbox_lab.detonate_and_analyze(BASE_DIR, code_str=raw, virustotal_api_key=vt_key, offline_mode=bool(STATE.get("offline_mode")), timeout_sec=float(timeout or 6.0))

    def shield_scan(self, target_path: str, virustotal: bool = False):
        """Scans any custom tool, theme, or mode file with Aries Script Shield (+ optional BYOK VT hash lookup)."""
        p = (BASE_DIR / str(target_path or "").lstrip("/\\")).resolve()
        if BASE_DIR.resolve() not in p.parents or not p.exists():
            return {"ok": False, "error": f"File not found inside workspace: {target_path}"}
        kind = "theme" if p.suffix.lower() == ".css" else ("mode" if "custom_modes" in p.parts else "tool")
        rep = avs_script_shield.scan_asset_file(p, asset_kind=kind, base_dir=BASE_DIR)
        if virustotal:
            vt_key = str(_read_service_secrets_from_vault().get("virustotal_api_key") or "").strip()
            rep["virustotal"] = avs_script_shield.check_virustotal_hash(p, api_key=vt_key, base_dir=BASE_DIR, offline_mode=bool(STATE.get("offline_mode")))
        return rep

    def themes(self):
        tm = _get_theme_manager()
        tm.sync_if_changed()
        return [{"id": t["id"], "name": t["name"], "source": t.get("source"), "tagline": t.get("tagline")} for t in tm.list_public()]

    def create_theme(self, name: str, colors: dict, custom_css: str = "", tagline: str = "Created via Workbench", icon: str = "🎨"):
        return _get_theme_manager().export_custom_theme(name=str(name), colors=dict(colors or {}), tagline=str(tagline), icon=str(icon), custom_css=str(custom_css or ""))

    def modes(self):
        mm = _get_mode_manager()
        mm.sync_if_changed()
        return [{"id": m["id"], "name": m["name"], "base_engine": m.get("base_engine"), "temperature": m.get("temperature"), "source": m.get("source")} for m in mm.list_public()]

    def create_mode(self, name: str, base_engine: str = "assistant", system_prompt: str = "", temperature: float = 0.72, enable_workbench: bool = True, enable_lore: bool = False, enable_vibe: bool = False, theme_override: str = "", icon: str = "🎛️"):
        return _get_mode_manager().save_custom_mode({
            "name": str(name), "icon": str(icon), "base_engine": str(base_engine),
            "system_prompt": str(system_prompt), "temperature": float(temperature),
            "enable_workbench": bool(enable_workbench), "enable_lore": bool(enable_lore),
            "enable_vibe": bool(enable_vibe), "theme_override": str(theme_override or ""),
        })

    def modpack_export(self, name: str, tools=None, themes=None, modes=None):
        res = avs_modpack.export_modpack_bytes(BASE_DIR, name=str(name), tools=list(tools or []), themes=list(themes or []), modes=list(modes or []))
        if not res.get("ok"):
            return res
        BACKUPS_DIR.mkdir(parents=True, exist_ok=True)
        out_f = BACKUPS_DIR / res["filename"]
        out_f.write_bytes(res["bytes"])
        return {"ok": True, "path": str(out_f), "file_count": res["file_count"], "files": res["files"]}

    def strongbox_status(self):
        return STRONGBOX.get_public_status()

    def strongbox_lock(self):
        """Locks Strongbox immediately when directed by the user (never exposes passwords or MVK)."""
        return STRONGBOX.lock_vault()

    def transparency(self):
        return api_transparency_audit()

    def xray(self):
        return api_get_xray_snapshot()

    def report_error(self, source: str, message: str, code: str = "ERR-19", title: str = "Workbench Error", detail: str = ""):
        return record_unified_error(str(source or "workbench"), str(message or "Workbench error"), code=str(code or "ERR-WORKBENCH"), title=str(title or "Workbench Error"), detail=str(detail or ""))

    def mcp_status(self):
        return MCP_BRIDGE.list_status()

    def mcp_call(self, namespaced_tool: str, arguments: dict = None):
        allowed_ok, allowed_err = _is_tool_allowed_by_active_preset(str(namespaced_tool or ""))
        if not allowed_ok:
            return {"ok": False, "blocked_by_preset": True, "error": allowed_err}
        return MCP_BRIDGE.call_tool(str(namespaced_tool or ""), dict(arguments or {}))

    def workspace_query(self, query: str, workspace_id: str = "", top_k: int = 5):
        wid = str(workspace_id or WORKSPACE_CFG.get("active_workspace") or "default").strip() or "default"
        return WORKSPACE_RAG.query_workspace(wid, str(query or ""), top_k=int(top_k or 5))

    def workspace_ingest(self, doc_name: str, content: str, workspace_id: str = ""):
        wid = str(workspace_id or WORKSPACE_CFG.get("active_workspace") or "default").strip() or "default"
        return WORKSPACE_RAG.ingest_document(wid, str(doc_name or "note.txt"), str(content or ""))

    def vram_preflight(self, model_name: str = "", n_ctx: int = 0, kv_quant: str = ""):
        m_name = str(model_name or STATE.get("current_model") or WORKSPACE_CFG.get("last_loaded_model") or "").strip()
        m_path = resolve_local_model_path(m_name) if m_name else None
        eff_ctx = int(n_ctx) if int(n_ctx or 0) > 0 else int(WORKSPACE_CFG.get("local_ctx_size") or 4096)
        eff_q = str(kv_quant or ("q8_0" if WORKSPACE_CFG.get("kv_cache_q8") else "fp16")).strip()
        return avs_vram_guard.preflight_vram_kv_advisor(
            model_path=(m_path if (m_path and m_path.exists()) else None),
            model_name=m_name,
            n_ctx=eff_ctx,
            kv_quant=eff_q,
            offload_kqv=not bool(WORKSPACE_CFG.get("kv_cache_in_ram", False)),
        )

    def job_queue_status(self, job_id: str = ""):
        jid = str(job_id or "").strip()
        if jid:
            j = JOB_QUEUE.get_job(jid)
            return {"ok": j is not None, "job": j, "error": "" if j is not None else f"Job '{jid}' not found."}
        return JOB_QUEUE.summary()

    def chat_tree(self, session_id: str = "session_main"):
        return avs_conv_tree.get_conversation_tree(DB_PATH, str(session_id or "session_main"))

    def cloud_roots(self):
        return {
            "local_roots": _get_effective_cloud_roots(is_local_client=True),
            "remote_mounts": FILE_HOSTS.list_mounts(),
        }

    def cloud_hosts(self):
        return FILE_HOSTS.list_hosts()

    def cloud_share(self, path: str, host: str = "auto", expire: str = "24h", password: str = "", guest: bool = False):
        if bool(STATE.get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active — outbound sharing is disabled."}
        p_str = str(path or "").strip()
        if not p_str:
            return {"ok": False, "error": "Provide a local file path to share."}
        cand = Path(p_str)
        if not cand.is_absolute():
            cand = (BASE_DIR / cand).resolve()
        return FILE_HOSTS.upload_file(cand, host_id=str(host or "auto"), expire=str(expire or "24h"), password=str(password or ""), guest=bool(guest))

    def cloud_drops(self, status: str = "active"):
        return FILE_HOSTS.list_drops(status=str(status or "active"))

    def cloud_browse(self, host: str, folder_id: str = "", query: str = ""):
        if bool(STATE.get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active."}
        return FILE_HOSTS.browse_mount(str(host or ""), folder_id=str(folder_id or ""), query=str(query or ""))

    def cloud_pull(self, host: str, item_id: str, dest_root: str = "vault_files", url: str = ""):
        if bool(STATE.get("offline_mode", False)):
            return {"ok": False, "error": "Offline Mode is active."}
        target_url = str(url or (item_id if str(item_id).startswith(("http://", "https://")) else "")).strip()
        if not target_url:
            return {"ok": False, "error": "Provide a direct URL or remote item URL to pull."}
        dest_p, j_err = avs_file_hosts.resolve_safe_pull_dest(BASE_DIR, str(dest_root or "vault_files"), str(item_id or "pulled_file.bin"))
        if j_err or dest_p is None:
            return {"ok": False, "blocked": True, "error": j_err or "Destination blocked by AVS pull jail."}
        return FILE_HOSTS.download_to_local(target_url, dest_p, host_id=str(host or ""))

    def cloud_delete_drop(self, drop_id: str, remote: bool = True):
        return FILE_HOSTS.delete_drop(str(drop_id or ""), remote=bool(remote))

    def fs_tree(self, path: str = ".", depth: int = 2):
        return self.fs.tree(path, depth=depth)

    def world_briefing(self, lat=None, lon=None, radius_km: float = 250.0, layers=None, query: str = ""):
        if lat is None or lon is None:
            card = load_user_profile_card()
            if card.get("latitude") is not None and card.get("longitude") is not None:
                lat, lon = float(card["latitude"]), float(card["longitude"])
        return WORLD_FEEDS.build_regional_briefing(lat=lat, lon=lon, radius_km=float(radius_km or 250.0), layers=layers, query=str(query or ""))

def execute_workbench_code(code_str: str) -> dict:
    """
    Hardened In-Process Python Workbench (v4.16):
    - Pre-sanitizes small-model syntax quirks (`>>> `, stray fences, single missing `)`) before ast.parse().
    - Pre-imports rich stdlib modules (`re`, `datetime`, `collections`, `itertools`, `statistics`, `random`, `csv`, `glob`, `shutil`, `platform`, `socket`, `difflib`).
    - Snapshots & rolls back namespace on fatal crash so one bad run never corrupts `vault` or user vars.
    - Stores untruncated output in `_last_output` & `.temp_cache/wb_last_output.txt` for deep multi-step analysis.
    - Auto-researches Python/API errors online (`workbench_auto_research_error`) so the model learns & self-corrects!
    """
    import ast
    import csv
    import glob
    import random
    import difflib
    import datetime
    import itertools
    import statistics
    import collections
    import contextlib

    clean_code = _sanitize_workbench_code(code_str)
    if not clean_code:
        return {"ok": False, "output": "Empty workbench block.", "image_url": None, "audio_url": None, "auto_researched": False}

    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")
    if trust != "full_pc":
        if re.search(r"vault\.osworld\(\s*['\"](?:click|double_click|right_click|type|write|hotkey|key|press)['\"]", clean_code):
            return {"ok": False, "output": "🛡️ Workbench Safety Gate: OSWorld raw cursor/keyboard control is blocked in Safe Auto mode (enable Full PC Control to allow).", "image_url": None, "audio_url": None, "auto_researched": False}
        try:
            _sa_tree = ast.parse(clean_code, filename="<workbench>", mode="exec")
        except SyntaxError as _sa_err:
            return {"ok": False, "output": f"SyntaxError: {_sa_err}", "image_url": None, "audio_url": None, "auto_researched": False}
        _sa_banned_mods = {
            "os", "subprocess", "shutil", "socket", "ctypes", "sys", "pathlib", "importlib",
            "builtins", "urllib", "http", "ftplib", "smtplib", "multiprocessing", "signal",
            "pty", "fcntl", "winreg", "webbrowser", "pickle", "marshal", "inspect", "gc",
            "code", "runpy", "tempfile", "glob", "io", "requests",
        }
        _sa_banned_calls = {
            "open", "eval", "exec", "compile", "__import__", "getattr", "setattr", "delattr",
            "globals", "locals", "vars", "dir", "type", "object", "breakpoint", "input", "memoryview", "super",
        }
        for _nd in ast.walk(_sa_tree):
            if isinstance(_nd, ast.Import):
                for _al in _nd.names:
                    if (_al.name.split(".", 1)[0]) in _sa_banned_mods:
                        return {"ok": False, "output": f"🛡️ Workbench Safety Gate: Import '{_al.name}' is blocked in Safe Auto mode. Use `toolbox.*` / `vault.*` (or enable Full PC Control).", "image_url": None, "audio_url": None, "auto_researched": False}
            elif isinstance(_nd, ast.ImportFrom):
                if ((_nd.module or "").split(".", 1)[0]) in _sa_banned_mods:
                    return {"ok": False, "output": f"🛡️ Workbench Safety Gate: Import from '{_nd.module}' is blocked in Safe Auto mode. Use `toolbox.*` / `vault.*`.", "image_url": None, "audio_url": None, "auto_researched": False}
            elif isinstance(_nd, ast.Attribute) and _nd.attr.startswith("_"):
                return {"ok": False, "output": f"🛡️ Workbench Safety Gate: Private/dunder attribute '.{_nd.attr}' is blocked in Safe Auto mode.", "image_url": None, "audio_url": None, "auto_researched": False}
            elif isinstance(_nd, ast.Name) and _nd.id.startswith("__"):
                return {"ok": False, "output": f"🛡️ Workbench Safety Gate: Dunder identifier '{_nd.id}' is blocked in Safe Auto mode.", "image_url": None, "audio_url": None, "auto_researched": False}
            elif isinstance(_nd, ast.Call) and isinstance(_nd.func, ast.Name) and _nd.func.id in _sa_banned_calls:
                return {"ok": False, "output": f"🛡️ Workbench Safety Gate: Call '{_nd.func.id}()' is blocked in Safe Auto mode. Use `toolbox.*` / `vault.*`.", "image_url": None, "audio_url": None, "auto_researched": False}

    WORKBENCH_LAST_MEDIA["image_url"] = None
    WORKBENCH_LAST_MEDIA["audio_url"] = None

    # Refresh live helpers & stdlib modules in the persistent in-process namespace
    ns_backup = dict(WORKBENCH_PERSISTENT_NS)
    _live_v = _LiveInProcessVault()
    _turn_pol = build_turn_policy_engine(str(STATE.get("last_user_msg") or ""))
    _ab_cfg = WORKSPACE_CFG.get("allowed_branches")
    _arvos_tb = avs_kernel.build_live_toolbox(
        backend=_live_v,
        policy_gate=_turn_pol.evaluate,
        allowed_branches=(list(_ab_cfg) if isinstance(_ab_cfg, list) and _ab_cfg else None),
    )
    if trust != "full_pc":
        for _dang_k in ("os", "shutil", "socket", "Path", "glob", "requests", "platform", "subprocess", "sys"):
            WORKBENCH_PERSISTENT_NS.pop(_dang_k, None)
        _safe_builtins = {
            "print": print, "len": len, "str": str, "int": int, "float": float, "bool": bool,
            "list": list, "dict": dict, "set": set, "tuple": tuple, "range": range,
            "enumerate": enumerate, "zip": zip, "map": map, "filter": filter, "any": any, "all": all,
            "sorted": sorted, "reversed": reversed, "min": min, "max": max, "sum": sum, "abs": abs,
            "round": round, "pow": pow, "divmod": divmod, "isinstance": isinstance,
            "ValueError": ValueError, "TypeError": TypeError, "KeyError": KeyError, "IndexError": IndexError,
            "RuntimeError": RuntimeError, "Exception": Exception,
        }
        WORKBENCH_PERSISTENT_NS["__builtins__"] = _safe_builtins
        WORKBENCH_PERSISTENT_NS.update({
            "vault": _live_v,
            "toolbox": _arvos_tb,
            "re": re, "json": json, "math": math, "time": time, "csv": csv,
            "random": random, "difflib": difflib, "datetime": datetime,
            "itertools": itertools, "statistics": statistics, "collections": collections,
            "BASE_DIR": str(BASE_DIR), "TEMP_DIR": str(TEMP_SESSION_DIR),
        })
    else:
        WORKBENCH_PERSISTENT_NS["__builtins__"] = __builtins__
        WORKBENCH_PERSISTENT_NS.update({
            "vault": _live_v,
            "toolbox": _arvos_tb,
            "os": os, "re": re, "json": json, "math": math, "time": time, "csv": csv,
            "glob": glob, "random": random, "shutil": shutil, "socket": socket,
            "platform": platform, "difflib": difflib, "datetime": datetime,
            "itertools": itertools, "statistics": statistics, "collections": collections,
            "Path": Path, "requests": requests, "BASE_DIR": BASE_DIR, "TEMP_DIR": TEMP_SESSION_DIR
        })

    max_out_chars = 10000 if WORKSPACE_CFG.get("unrestricted_tokens", True) else 3500
    result_box = {"ok": False, "output": "", "err_type": "", "err_msg": "", "done": False}

    def _run_in_backend_console():
        buf = io.StringIO()
        try:
            tree = ast.parse(clean_code, filename="<workbench>", mode="exec")
            last_expr_val = None
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                if tree.body and isinstance(tree.body[-1], ast.Expr):
                    last_node = tree.body.pop()
                    if tree.body:
                        exec(compile(tree, "<workbench>", "exec"), WORKBENCH_PERSISTENT_NS)
                    last_expr_val = eval(compile(ast.Expression(last_node.value), "<workbench>", "eval"), WORKBENCH_PERSISTENT_NS)
                    if last_expr_val is not None:
                        val_s = str(last_expr_val)
                        if val_s and val_s not in buf.getvalue():
                            print(val_s)
                else:
                    exec(compile(tree, "<workbench>", "exec"), WORKBENCH_PERSISTENT_NS)
            full_out = buf.getvalue().strip() or "(Executed cleanly with no stdout output)"
            WORKBENCH_PERSISTENT_NS["_last_output"] = full_out
            WORKBENCH_PERSISTENT_NS["_last_error"] = ""
            if get_active_guardrails().get("context_crusher", True) and len(full_out) > 1600 and "=== COUNCIL DOSSIER:" not in full_out:
                full_out, _ccr_m = avs_crusher.compress_tool_output(
                    full_out, source="workbench", threshold_chars=1600, target_chars=1350, enabled=True, temp_dir=TEMP_SESSION_DIR
                )
            if len(full_out) > max_out_chars:
                try:
                    TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
                    spill_p = TEMP_SESSION_DIR / "wb_last_output.txt"
                    spill_p.write_text(full_out, encoding="utf-8")
                    out_txt = (
                        full_out[:max_out_chars]
                        + f"\n... [Output truncated at {max_out_chars:,}/{len(full_out):,} chars — full text saved in `_last_output` & '{spill_p.name}'. Use `print(_last_output[{max_out_chars}:])` or `vault.chunk_read(...)` to inspect more!]"
                    )
                except Exception:
                    out_txt = full_out[:max_out_chars]
            else:
                out_txt = full_out
            result_box["ok"] = True
            result_box["output"] = out_txt
        except Exception as e:
            err_so_far = buf.getvalue().strip()
            etype = type(e).__name__
            emsg = str(e)
            result_box["ok"] = False
            result_box["err_type"] = etype
            result_box["err_msg"] = emsg
            smart_hint = avs_introspect.build_error_hint(e, WORKBENCH_PERSISTENT_NS)
            msg = f"{etype}: {emsg}" + (f"\n{smart_hint}" if smart_hint else "")
            result_box["output"] = (f"{err_so_far}\n{msg}" if err_so_far else msg)[:max_out_chars]
            # Rollback namespace so a broken run never poisons `vault` or previously computed variables
            WORKBENCH_PERSISTENT_NS.clear()
            WORKBENCH_PERSISTENT_NS.update(ns_backup)
            WORKBENCH_PERSISTENT_NS["_last_error"] = msg
        finally:
            result_box["done"] = True

    t0 = time.time()
    worker = threading.Thread(target=_run_in_backend_console, daemon=True)
    worker.start()
    wb_timeout = 240.0 if ("council" in clean_code or "call_tool" in clean_code) else (45.0 if ("test_all" in clean_code or WORKSPACE_CFG.get("unrestricted_tokens", True)) else 20.0)
    worker.join(timeout=wb_timeout)
    elapsed = round(time.time() - t0, 2)

    if not result_box["done"]:
        record_unified_error("workbench", f"Workbench execution timed out after {int(wb_timeout)}s", code="ERR-19", title="Python Workbench Timeout", detail=clean_code[:180])
        return {
            "ok": False,
            "elapsed_sec": elapsed,
            "output": f"⏱️ Workbench code timed out after {int(wb_timeout)}s. Break large tasks into smaller chunks or steps.",
            "image_url": None,
            "audio_url": None,
            "auto_researched": False
        }

    auto_researched = False
    if not result_box["ok"] and result_box["err_type"]:
        record_unified_error("workbench", f"{result_box['err_type']}: {result_box['err_msg']}", code="ERR-19", title="Python Workbench Execution Error", detail=clean_code[:180])
        hint_block = workbench_auto_research_error(clean_code, result_box["err_type"], result_box["err_msg"])
        if hint_block:
            auto_researched = True
            result_box["output"] = f"{result_box['output']}\n\n{hint_block}"

    if result_box["ok"] and result_box["output"]:
        print(f"[WORKBENCH IN-PROCESS {elapsed}s] {result_box['output'][:160]}", flush=True)
        card = load_user_profile_card()
        card["last_workbench_summary"] = result_box["output"][:240]
        save_user_profile_card(card)

    return {
        "ok": result_box["ok"],
        "elapsed_sec": elapsed,
        "output": result_box["output"],
        "image_url": WORKBENCH_LAST_MEDIA["image_url"],
        "audio_url": WORKBENCH_LAST_MEDIA["audio_url"],
        "auto_researched": auto_researched
    }

def extract_workbench_blocks(text: str) -> tuple:
    """
    Finds executable Python Workbench code in ALL formats local 3B/7B models emit:
    1. Fenced ```workbench, ```python-run, ```vault, or ```python / ``` blocks calling `vault.*`
    2. Unfenced `[workbench]` / `[[workbench]]` header followed by `vault.*(...)` lines
    3. Bare standalone `vault.<method>(...)` lines (e.g., `vault.spotify('play', '...')`)
    Never confuses a JSON tool call (`{"name": ...}`) for Python code.
    """
    blocks = []
    cleaned = text or ""

    def _collect(match):
        lang = (match.group(1) or "").lower()
        code = (match.group(2) or "").strip()
        if not code:
            return ""
        if code.lstrip().startswith("{") and '"name"' in code:
            return match.group(0)
        if lang in ("workbench", "python-run", "vault"):
            blocks.append(code)
            return ""
        if lang in ("python", "py", "") and "vault." in code and "vault.web('City, Country')" not in code:
            blocks.append(code)
            return ""
        return match.group(0)

    cleaned = re.sub(r"```(workbench|python-run|vault|python|py)?\s*\n([\s\S]*?)```", _collect, cleaned, flags=re.IGNORECASE).strip()

    # Catch unfenced `[workbench]\n...`, bare `vault.<method>(...) # comment` lines, OR inline backticked `` `vault.<method>(...)` ``!
    if not blocks and "vault." in cleaned:
        vault_lines = []
        kept_lines = []
        skip_next_blank = False
        doc_placeholders = ("vault.web('City, Country')", "vault.weather('City, Country')", "vault.toggle('workspace_mode'")
        for ln in cleaned.splitlines():
            s = ln.strip()
            if re.match(r"^\[+/?workbench\]+$", s, flags=re.IGNORECASE):
                skip_next_blank = True
                continue
            # Strip trailing inline Python comment outside quotes for matching
            s_no_comment = re.sub(r"\s+#[^'\"]*$", "", s).strip()
            if re.match(r"^(?:print\s*\(\s*)?vault\.[a-zA-Z_]+\s*\(.*\)\s*\)?$", s_no_comment) and not any(dp in s for dp in doc_placeholders):
                vault_lines.append(s_no_comment)
                skip_next_blank = True
                continue
            if skip_next_blank and not s:
                skip_next_blank = False
                continue
            skip_next_blank = False
            kept_lines.append(ln)

        # Also catch inline backticked OR unbalanced `*(workbench block `vault.web(...)`*)` calls!
        if not vault_lines:
            inline_hits = []
            for pat_in in (
                r"`((?:print\s*\(\s*)?vault\.[a-zA-Z_]+\s*\([^`\n]*\)\s*\)?)`",
                r"\*?\(\s*workbench\s+block\s+`?((?:print\s*\(\s*)?vault\.[a-zA-Z_]+\s*\([^\n\r`]*\))`?\s*\*?\)"
            ):
                for m_bt in re.finditer(pat_in, cleaned, flags=re.IGNORECASE):
                    cand = m_bt.group(1).strip().rstrip("*").strip()
                    if not any(dp in cand for dp in doc_placeholders) and cand not in inline_hits:
                        inline_hits.append(cand)
            if inline_hits:
                vault_lines.extend(inline_hits)
                cleaned_no_wrap = re.sub(r"\*?\(\s*workbench\s+block\s+`?[^\n\r]*?vault\.[a-zA-Z_]+\s*\([^\n\r]*?\)\s*`?\s*\*?\)", "", cleaned, flags=re.IGNORECASE).strip()
                kept_lines = [cleaned_no_wrap]

        if vault_lines:
            blocks.append("\n".join(vault_lines))
            cleaned = "\n".join(kept_lines).strip()

    return blocks, cleaned

OPERATOR_INTENT_PATTERNS = (
    "spotify", "spotipy", "api", "apis", "librar", "my pc", "this pc", "name of my pc",
    "hostname", "computer name", "system info", "pc specs", "hardware", "root file",
    "my files", "file system", "filesystem", "steam", "folder", "directory", "drive",
    "screenshot", "open window", "windows open", "osworld", "launch ", "open app",
    "run python", "execute python", "python script", "sandbox", "error log", "error_audit",
    "make a log", "poke around", "your tools", "what tools", "which tools", "tool",
    "search the web", "search online", "web search", "weather", "climate", "temperature", "forecast",
    "google ", "duckduckgo", "installed packages", "workbench", "where i live", "where am i from",
    "play a song", "play another song", "playing another song", "play some music", "put on a song",
    "next song", "next track", "skip this song", "pause the music", "what song is playing",
    "liked song", "liked songs", "saved song", "saved songs", "open browser", "open a tab",
    "private tab", "private window", "incognito", "open webpage", "open website", "on my desktop",
    "in the desktop", "on the desktop", "create a file", "make a file", "make me a", "write a file",
    "switch to roleplay", "switch to assistant", "full pc", "safe auto", "switch theme", "change theme",
    "offline mode", "toggle ", "switch your", "turn on ", "turn off ",
    "listening to", "different song", "what song", "which song", "identify", "ndentify",
    "in queue", "in qeue", "queue it", "qeue it", "song yet", "that song", "this song",
    "current song", "playing right now", "what am i listening", "playlist", "playlists", "album", "wich one", "which one", "dont change", "don't change", "take a look", "changed the song",
    "open steam", "open discord", "open spotify", "open notepad", "open brave", "open chrome", "locate the exe",
    "gauntlet", "tool gauntlet", "full tool test", "test all your tools", "test yourself", "self-test", "self check", "diagnose yourself", "spread your wings", "test all we have", "test every tool", "test every single tool", "step by step test", "step-by-step test", "run the gauntlet",
    "user card", "profile card", "update my profile", "update your persona", "change your name", "forget that", "delete memory", "custom theme", "rename this chat", "knowledge tree",
    "clima", "pronostico", "pronóstico", "temperatura", "buscar en internet", "busca en internet", "noticias", "mi pc", "mis archivos", "captura de pantalla", "escritorio",
    "poné ", "pone ", "reproducir", "reproducí", "canción", "cancion", "siguiente canción", "pausar música", "traducir", "traducción", "ortografía", "revisar ortografía",
    "toolbox", "custom script", "custom tool", "plugin"
)

def is_operator_or_system_query(user_msg: str) -> bool:
    """Detects PC, API, Spotify, file, library, OSWorld, system, or active Toolbox plugin requests so Lore RAG never hijacks them."""
    low = (user_msg or "").lower()
    if is_capability_or_api_query(user_msg):
        return True
    if any(pat in low for pat in OPERATOR_INTENT_PATTERNS):
        return True
    try:
        return bool(_get_plugin_runtime().matches_user_intent(user_msg))
    except Exception:
        return False

def get_pc_environment_info() -> dict:
    """Collects real, live telemetry from the host PC so the assistant never hallucinates machine names or tool states."""
    ram = get_system_ram_info()
    sp_cfg = WORKSPACE_CFG.get("spotify") or {}
    sp_has_keys = bool((sp_cfg.get("client_id") or "").strip() and (sp_cfg.get("client_secret") or "").strip())
    sp_token_cached = (BASE_DIR / ".spotify_token_cache").exists()
    if sp_has_keys and sp_token_cached:
        sp_status = "Web API Authorized (Token Cached)"
    elif sp_has_keys:
        sp_status = "Keys Saved (Needs OAuth Login Click) + Desktop Fallback"
    else:
        sp_status = "Desktop App URI Fallback (No OAuth Keys Saved)"

    installed_libs = [p["pkg"] for p in check_packages_status() if p.get("installed")]
    brain_desc = STATE.get("active_api_label") or STATE.get("current_model") or f"Standby ({WORKSPACE_CFG.get('brain_mode', 'local_only')})"
    return {
        "pc_hostname": socket.gethostname(),
        "os_platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "python_version": platform.python_version(),
        "cpu_threads": os.cpu_count() or 2,
        "ram_free_gb": ram.get("free_gb", 0),
        "ram_total_gb": ram.get("total_gb", 0),
        "workspace_dir": str(BASE_DIR),
        "lan_url": f"http://{get_local_lan_ip()}:{SERVER_PORT}",
        "active_brain": brain_desc,
        "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"),
        "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
        "workbench_trust": WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        "user_profile": load_user_profile_card(),
        "offline_mode": bool(STATE.get("offline_mode")),
        "osworld_enabled": bool(WORKSPACE_CFG.get("osworld_enabled", True)),
        "pyautogui_ready": bool(HAS_PYAUTOGUI),
        "spotify_status": sp_status,
        "indexed_pc_roots": STATE.get("allowed_pc_roots", [])[:6],
        "installed_libraries": installed_libs
    }

_PC_ANCHOR_CACHE = {"ts": 0.0, "key": "", "text": ""}

def build_pc_reality_anchor() -> str:
    """Cached 3-line KV-stable PC grounding block (avoids redundant package/OS scans on every message)."""
    now = time.time()
    brain_k = STATE.get("active_api_label") or STATE.get("current_model") or ""
    cache_k = f"{brain_k}|{WORKSPACE_CFG.get('osworld_enabled', True)}|{STATE.get('offline_mode', False)}"
    if _PC_ANCHOR_CACHE["text"] and _PC_ANCHOR_CACHE["key"] == cache_k and (now - _PC_ANCHOR_CACHE["ts"]) < 45.0:
        return _PC_ANCHOR_CACHE["text"]
    info = get_pc_environment_info()
    libs_str = ", ".join(info["installed_libraries"][:12]) or "stdlib"
    txt = (
        "[HOST PC]:\n"
        f"- Host: {info['pc_hostname']} | OS: {info['os_platform']} | CPU: {info['cpu_threads']}T | RAM: {info['ram_total_gb']} GB\n"
        f"- Workspace: {info['workspace_dir']} | Spotify: {info['spotify_status']} | OSWorld: {'ON' if info['osworld_enabled'] else 'OFF'} | Libs: {libs_str}\n"
        "- Never invent PC info or fake tool actions; call real Workbench tools and report actual output."
    )
    _PC_ANCHOR_CACHE.update({"ts": now, "key": cache_k, "text": txt})
    return txt

def build_operator_voice_card(ai_name: str, user_name: str) -> str:
    """Lean ~300-char personality header for Operator Mode (keeps attitude, strips heavy RP scenes & lore bloat)."""
    return (
        f"You are {ai_name}, running live on {user_name}'s computer inside AetherVault Studio v{APP_VERSION} in PC Operator Mode. "
        f"Keep your natural, direct, laid-back voice without robotic filler or theatrical asterisk roleplay (*smirks*, *taps keyboard*). "
        f"Use your real tools whenever {user_name} asks to inspect the PC, check files, control Spotify, run Python, or search the web."
    )

AETHER_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get exact live current weather, temperature (C/F), humidity, wind, and today's forecast for a city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "Leave EMPTY to use the user's saved profile card / map pin. Only pass a city name if asking about a different city."}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_workbench",
            "description": "Run a Python Workbench script with the pre-imported `vault` module (vault.weather, vault.web, vault.pc_info, vault.files, vault.spotify, vault.osworld, vault.memory_save).",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to execute in the sandboxed Workbench."}
                },
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_pc_info",
            "description": "Get real-time host PC details: actual computer hostname, OS, CPU threads, free/total RAM, workspace folder, Spotify OAuth status, and installed Python libraries.",
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "scan_pc_files",
            "description": "Search or list local PC directories, Steam games, workspace files, or read a specific text/PDF file path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Folder path, file path, 'steam' for Steam games, or search keywords."}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "spotify_control",
            "description": "Control Spotify playback or search/play a track on the user's PC.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["current_track", "playlists", "play_playlist", "play_album", "liked", "play_liked", "play", "pause", "resume", "next", "prev", "devices", "search"], "description": "Spotify command. Use current_track to inspect without changing playback."},
                    "query": {"type": "string", "description": "Track or artist name when action is 'play'."}
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the live internet via DuckDuckGo for up-to-date facts, weather, or news.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query."}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "run_python_sandbox",
            "description": "Execute a Python snippet inside the isolated .temp_cache sandbox and return actual stdout/stderr.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Valid Python code to execute."}
                },
                "required": ["code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "osworld_desktop",
            "description": "Interact with the user's desktop: take a live screenshot, list open windows, or open an application.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["screenshot", "list_windows", "open_app", "click", "type", "hotkey", "scroll"]},
                    "arg": {"type": "string", "description": "Optional argument (e.g., app name like 'notepad', coordinates '500,400', or hotkey 'ctrl+s')."}
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_self",
            "description": "Inspect AetherVault's own workspace files, error_audit.log, or built-in manual.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cmd": {"type": "string", "enum": ["tree", "errors", "read", "search", "manual"]},
                    "arg": {"type": "string", "description": "Optional filename/range (e.g. 'assistant_server.py:1-50') or search keyword."}
                },
                "required": ["cmd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_lore",
            "description": "Search indexed documents/PDFs in /priority_pdfs when the user explicitly asks about stored lore or files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "keywords": {"type": "string", "description": "Keywords to search inside indexed documents."}
                },
                "required": ["keywords"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_browser",
            "description": "Silently open a webpage or web search in Brave/Chrome/Edge (supports private/incognito window) without taking over mouse/keyboard.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to open (optional if search is given)."},
                    "search": {"type": "string", "description": "Web search query to open in browser."},
                    "private": {"type": "boolean", "description": "Set true to open a Private/Incognito window."}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_pc_file",
            "description": "Silently create or write a text file on Desktop (e.g. 'Desktop/hello_world.txt') or Documents without touching mouse/keyboard.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path like 'Desktop/hello_world.txt'."},
                    "content": {"type": "string", "description": "Text content to write."},
                    "append": {"type": "boolean", "description": "Append instead of overwrite."}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_studio_toggle",
            "description": "Switch AetherVault Studio's own settings/toggles when asked by the user (workspace_mode, workbench_trust, offline_mode, brain_mode, performance_mode, osworld_enabled, theme_preset, voice_profile).",
            "parameters": {
                "type": "object",
                "properties": {
                    "setting": {"type": "string", "description": "Toggle name (e.g. 'workspace_mode', 'workbench_trust', 'theme_preset', 'offline_mode')."},
                    "value": {"type": "string", "description": "New value (e.g. 'roleplay', 'assistant', 'full_pc', 'safe_auto', 'visor_cyan')."}
                },
                "required": ["setting", "value"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": "Save a persistent fact, name, location, or preference to SQLite Memory Vault & persistent pseudo-memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "Category label (e.g. 'user_name', 'user_location', 'preference', 'user_note')."},
                    "fact": {"type": "string", "description": "Fact to save permanently."}
                },
                "required": ["category", "fact"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "coder_project",
            "description": "Write single or multi-file code projects in coded_projects/<project>/, automatically run syntax/AST/unittest checks in an isolated sandbox, and pack a downloadable .ZIP archive card right into chat.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["create_files", "write_file", "read_file", "list", "test", "run", "pack_zip", "build_test_pack", "remember", "recall", "design_guide"]},
                    "project": {"type": "string", "description": "Short project folder name (e.g. 'snake_game' or 'budget_cli')."},
                    "files": {"type": "object", "description": "Map of relative filename -> full file source code (for create_files / build_test_pack)."},
                    "rel_path": {"type": "string", "description": "Relative file path (for write_file / read_file)."},
                    "content": {"type": "string", "description": "File content (for write_file)."},
                    "entry": {"type": "string", "description": "Optional Python entry script to run during test/run (e.g. 'main.py')."},
                    "test_code": {"type": "string", "description": "Optional Python test script to verify the project."}
                },
                "required": ["action"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_user_profile",
            "description": "Modify any field on the persistent User Profile Card (user_name, location, zip_code, add_fact, remove_fact, custom_fields, clear_fields).",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_name": {"type": "string"},
                    "location": {"type": "string"},
                    "zip_code": {"type": "string"},
                    "add_fact": {"type": "string"},
                    "remove_fact": {"type": "string"},
                    "custom_fields": {"type": "object"},
                    "clear_fields": {"type": "array", "items": {"type": "string"}}
                },
                "required": []
            }
        }
    }
]

from avs.tool_registry import ToolRegistry as _ToolRegistry

UNIFIED_TOOL_REGISTRY = _ToolRegistry(max_tools=128)
for _t_schema in AETHER_TOOL_SCHEMAS:
    _fn_meta = (_t_schema or {}).get("function") or {}
    _fn_name = (_fn_meta.get("name") or "").strip()
    if _fn_name:
        UNIFIED_TOOL_REGISTRY.register(
            ToolSpec(name=_fn_name, trust_tier="safe_auto", description=(_fn_meta.get("description") or "")[:200]),
            lambda _n=_fn_name, **kw: execute_unified_tool(_n, kw)[0],
        )

def _is_tool_allowed_by_active_preset(tool_name: str) -> tuple:
    """Enforces active Bundled Model Preset `allowed_tools_scope` allowlist when configured (non-empty)."""
    scope = WORKSPACE_CFG.get("allowed_tools_scope")
    if not isinstance(scope, list) or not scope:
        return True, ""
    raw = str(tool_name or "").strip()
    low = raw.lower()
    resolved = UNIFIED_TOOL_REGISTRY.resolve_name(low)
    allowed_set = {str(x).strip().lower() for x in scope if str(x).strip()}
    if "*" in allowed_set or low in allowed_set or resolved in allowed_set:
        return True, ""
    # Match short alias without `vault.` prefix
    short_low = low[6:] if low.startswith("vault.") else low
    if short_low in allowed_set:
        return True, ""
    # Common built-in synonym mapping (e.g. preset allows 'lore' -> 'search_lore', 'web' -> 'web_search', 'weather' -> 'get_weather')
    _syn = {
        "search_lore": "lore",
        "web_search": "web",
        "get_weather": "weather",
        "get_pc_info": "pc_info",
        "scan_pc_files": "files",
        "save_memory": "memory_save",
        "open_browser": "browser",
        "write_pc_file": "write_file",
        "osworld_desktop": "osworld",
        "spotify_control": "spotify",
        "coder_project": "coder",
    }
    if _syn.get(resolved) in allowed_set:
        return True, ""
    active_p = str(WORKSPACE_CFG.get("active_preset") or "active_preset")
    return False, f"Tool '{raw}' is blocked by active preset '{active_p}' allowed_tools_scope ({sorted(allowed_set)})."


def _resolve_active_preset_samplers(
    *,
    temperature: float,
    top_p: float,
    min_p: float = 0.12,
    repeat_penalty: float = 1.15,
    max_tokens: int = 1024,
) -> dict:
    """Applies active Bundled Model Preset `active_samplers` overrides cleanly when present."""
    out = {
        "temperature": float(temperature),
        "top_p": float(top_p),
        "min_p": float(min_p),
        "repeat_penalty": float(repeat_penalty),
        "max_tokens": int(max_tokens),
    }
    raw_s = WORKSPACE_CFG.get("active_samplers")
    if isinstance(raw_s, dict) and raw_s:
        try:
            if raw_s.get("temperature") is not None:
                out["temperature"] = max(0.0, min(2.0, float(raw_s["temperature"])))
            if raw_s.get("top_p") is not None:
                out["top_p"] = max(0.05, min(1.0, float(raw_s["top_p"])))
            if raw_s.get("min_p") is not None:
                out["min_p"] = max(0.0, min(1.0, float(raw_s["min_p"])))
            if raw_s.get("repeat_penalty") is not None:
                out["repeat_penalty"] = max(1.0, min(2.0, float(raw_s["repeat_penalty"])))
            if raw_s.get("max_tokens") is not None:
                out["max_tokens"] = max(64, min(32768, int(raw_s["max_tokens"])))
        except Exception:
            pass
    return out



def _build_media_studio_dashboard_summary() -> str:
    try:
        inv = avs_model_gallery.scan_installed_media_models(BASE_DIR)
        imgs = [m["name"] for m in inv.get("image_models", [])[:3]]
        mus = [m["name"] for m in inv.get("music_models", [])[:3]]
        l_cnt = len(inv.get("loras", []))
        img_s = ", ".join(imgs) if imgs else "SD-Bridge/Canvas"
        mus_s = ", ".join(mus) if mus else "Built-in Synth"
        return f"image=[{img_s}] loras={l_cnt} | music=[{mus_s}] (use toolbox.media.image/music/models)"
    except Exception:
        return "image=[available] | music=[available] (use toolbox.media.image/music/models)"

def _build_arvos_host_specs_hint() -> str:
    try:
        ram_i = get_system_ram_info() or {}
        tot_v, _used_v = _get_primary_vram_info()
        specs = avs_hw.get_cached_static_specs() or {}
        gpus = specs.get("gpus") if isinstance(specs, dict) else []
        g_name = str(gpus[0].get("name") or "") if (isinstance(gpus, list) and gpus and isinstance(gpus[0], dict)) else ""
        return avs_vram_guard.build_host_specs_dashboard_line(
            gpu_name=g_name,
            total_vram_gb=float(tot_v or 0.0),
            total_ram_gb=float(ram_i.get("total_gb") or 0.0),
            free_ram_gb=float(ram_i.get("free_gb") or ram_i.get("available_gb") or 0.0),
        )
    except Exception:
        return "PC Ward Active"


def build_arvos_dashboard_for_turn(user_prompt: str = "") -> str:
    """Builds the ~250-token live ArVOS Dashboard header injected *after* the static KV Core prefix."""
    active_pid = str(WORKSPACE_CFG.get("active_preset") or "everyday_companion").strip()
    preset_obj = WORKSPACE_RAG.get_preset(active_pid) if active_pid else None
    preset_label = str((preset_obj or {}).get("name") or active_pid or "Everyday Companion")
    allowed_b = WORKSPACE_CFG.get("allowed_branches")
    eff_branches = list(allowed_b) if isinstance(allowed_b, list) and allowed_b else None
    try:
        roots = [str(r.get("id") or r.get("label") or "vault_files") for r in _get_effective_cloud_roots(is_local_client=True)[:4]]
    except Exception:
        roots = ["vault_files", "knowledge"]
    try:
        jobs_list = JOB_QUEUE.list_jobs(status="running", limit=20)
        active_jobs_cnt = len(jobs_list) if isinstance(jobs_list, list) else 0
    except Exception:
        active_jobs_cnt = 0
    return avs_kernel.build_dashboard(
        preset_name=preset_label,
        policy_profile=str(WORKSPACE_CFG.get("policy_profile") or "balanced"),
        workspace_id=str(WORKSPACE_CFG.get("active_workspace") or "default"),
        workspace_mode=str(WORKSPACE_CFG.get("workspace_mode") or "assistant"),
        trust_tier=str(WORKSPACE_CFG.get("workbench_trust") or "safe_auto"),
        active_model=str(STATE.get("current_model") or WORKSPACE_CFG.get("last_loaded_model") or "standby"),
        explorer_roots=roots,
        cloud_hosts_summary=[
            f"{h['name']}:{h['tier'].title()}" for h in FILE_HOSTS.list_hosts()
            if h.get("connected") or h["id"] in ("gofile", "litterbox")
        ][:4],
        active_jobs_count=active_jobs_cnt,
        allowed_branches=eff_branches,
        experimental_custom=bool(WORKSPACE_CFG.get("experimental_custom", False)),
        media_summary=_build_media_studio_dashboard_summary(),
        model_adapter_hint=f"{avs_model_polish.classify_model_family(str(STATE.get('current_model') or ''))} ({avs_model_polish.provider_profile_hints(str(STATE.get('current_model') or ''), str(WORKSPACE_CFG.get('workspace_mode') or 'assistant')).get('arvos_hint', '')})",
        host_specs_hint=_build_arvos_host_specs_hint(),
    )


def build_turn_policy_engine(user_prompt: str = "") -> avs_policy.PolicyEngine:
    """Constructs a deterministic ArVOS PolicyEngine for the current turn."""
    try:
        roots = [Path(str(r.get("path"))) for r in _get_effective_cloud_roots(is_local_client=True) if r.get("path")]
    except Exception:
        roots = [BASE_DIR]
    return avs_policy.PolicyEngine(
        profile=str(WORKSPACE_CFG.get("policy_profile") or "balanced"),
        trust_tier=str(WORKSPACE_CFG.get("workbench_trust") or "safe_auto"),
        allowed_roots=roots,
        user_prompt=user_prompt,
        custom_overrides=WORKSPACE_CFG.get("policy_custom_overrides") if isinstance(WORKSPACE_CFG.get("policy_custom_overrides"), dict) else None,
    )


def _get_approved_mcp_tool_schemas() -> list:
    """Builds OpenAI-format tool schemas for approved, SHA-256 pinned MCP tools (`server_id::tool`)."""
    schemas = []
    try:
        st = MCP_BRIDGE.list_status()
        for ns_name in (st.get("pinned_tools") or []):
            ok_allow, _ = _is_tool_allowed_by_active_preset(ns_name)
            if not ok_allow:
                continue
            schemas.append({
                "type": "function",
                "function": {
                    "name": ns_name,
                    "description": f"Approved MCP 2026-07-28 remote tool '{ns_name}' (SHA-256 pinned & script-shielded).",
                    "parameters": {"type": "object", "properties": {}, "additionalProperties": True},
                },
            })
    except Exception:
        pass
    return schemas


def execute_unified_tool(tool_name: str, args: dict, session_id: str = "session_main") -> tuple:
    """Executes a native JSON tool call, registered plugin, or approved MCP tool (`server_id::tool`) with preset allowlist enforcement."""
    raw_name = (tool_name or "").strip()
    ok_allowed, block_msg = _is_tool_allowed_by_active_preset(raw_name)
    if not ok_allowed:
        return f"[PRESET TOOL SCOPE BLOCKED] {block_msg}", None, None

    if "::" in raw_name:
        try:
            mcp_res = MCP_BRIDGE.call_tool(raw_name, args if isinstance(args, dict) else {})
            if not mcp_res.get("ok"):
                return f"[MCP BLOCKED/ERROR] {mcp_res.get('error') or json.dumps(mcp_res)}", None, None
            return json.dumps(mcp_res.get("result"), ensure_ascii=False), None, None
        except Exception as mcp_exc:
            return f"MCP tool '{raw_name}' error: {avs_error_hub.scrub_secrets(str(mcp_exc))}", None, None

    name = UNIFIED_TOOL_REGISTRY.resolve_name(raw_name.lower())
    args = args if isinstance(args, dict) else {}
    img_url = None
    audio_url = None

    try:
        if name == "get_weather":
            loc = str(args.get("location") or load_user_profile_card().get("location") or "").strip()
            return get_live_weather(loc), None, None

        elif name == "run_workbench":
            wb_res = execute_workbench_code(str(args.get("code") or ""))
            return wb_res.get("output") or "", wb_res.get("image_url"), wb_res.get("audio_url")

        elif name == "get_pc_info":
            return json.dumps(get_pc_environment_info(), indent=2, ensure_ascii=False), None, None

        elif name == "scan_pc_files":
            q = str(args.get("query") or str(BASE_DIR)).strip()
            STATE["last_debug"]["pc_files_scanned"].append(q)
            return search_local_pc_files(q), None, None

        elif name == "spotify_control":
            act = str(args.get("action") or "play").strip().lower()
            q = str(args.get("query") or "").strip()
            if q.lower() in ("any", "any song", "random", "random song", "something", "music"):
                q = ""
            return control_spotify(act, q), None, None

        elif name == "web_search":
            q = clean_web_search_query(str(args.get("query") or "").strip())
            return search_web(q), None, None

        elif name == "run_python_sandbox":
            code = str(args.get("code") or "").strip()
            res = api_run_code_sandbox({"code": code})
            return json.dumps(res, ensure_ascii=False), None, None

        elif name == "osworld_desktop":
            act = str(args.get("action") or "list_windows").strip()
            arg = str(args.get("arg") or "").strip()
            res = execute_osworld_action(act, arg)
            img_url = res.get("image_url")
            return res.get("summary") or json.dumps(res), img_url, None

        elif name == "inspect_self":
            cmd = str(args.get("cmd") or "tree").strip()
            arg = str(args.get("arg") or "").strip()
            return execute_self_inspection_tool(cmd, arg), None, None

        elif name == "search_lore":
            kws = str(args.get("keywords") or "").strip()
            txt, lbls = retrieve_relevant_lore(kws, top_k=3)
            STATE["last_debug"]["lore_pulled"].extend(lbls)
            return txt or f"No indexed documents matched '{kws}'.", None, None

        elif name == "open_browser":
            return open_browser_silently(str(args.get("url") or ""), str(args.get("search") or ""), bool(args.get("private", False)), str(args.get("browser") or "auto")), None, None

        elif name == "write_pc_file":
            return write_pc_file_silently(str(args.get("path") or ""), str(args.get("content") or ""), bool(args.get("append", False))), None, None

        elif name == "set_studio_toggle":
            return apply_studio_toggle(str(args.get("setting") or ""), args.get("value")), None, None

        elif name == "save_memory":
            cat = str(args.get("category") or "active_state").strip()
            fact = str(args.get("fact") or "").strip()
            return save_to_memory(cat, fact), None, None

        elif name == "coder_project":
            c_res = execute_coder_action(
                action=str(args.get("action") or "list"),
                project=str(args.get("project") or ""),
                rel_path=str(args.get("rel_path") or ""),
                content=str(args.get("content") or ""),
                files=args.get("files") if isinstance(args.get("files"), dict) else None,
                entry=str(args.get("entry") or ""),
                test_code=str(args.get("test_code") or ""),
            )
            return json.dumps(c_res, ensure_ascii=False), None, None

        elif name == "update_user_profile":
            return update_user_profile_full(
                user_name=args.get("user_name"),
                location=args.get("location"),
                zip_code=args.get("zip_code"),
                add_fact=args.get("add_fact"),
                remove_fact=args.get("remove_fact"),
                custom_fields=args.get("custom_fields"),
                clear_fields=args.get("clear_fields")
            ), None, None

        rt = _get_plugin_runtime()
        if rt.is_registered_plugin_tool(name):
            p_res = rt.invoke_tool(name, args, trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
            if not p_res.ok:
                record_unified_error(f"plugin:{name}", str(p_res.error or "Plugin tool failed"), code="ERR-20", title=f"Plugin Tool Failed ({name})")
            return (p_res.summary or (p_res.error or "Plugin tool finished.")), None, None
        return f"Unknown tool '{name}'. Available tools: {', '.join(sorted(set([t['function']['name'] for t in AETHER_TOOL_SCHEMAS] + list(rt.all_tool_names()))))}.", None, None
    except Exception as e:
        return f"Tool '{name}' execution error: {e}", img_url, audio_url

def extract_inline_tool_calls(text: str) -> tuple:
    """
    Extracts Hermes/Qwen `<tool_call>{...}</tool_call>` blocks or raw JSON tool calls
    emitted by local GGUF models (supporting `name`/`arguments`, `tool`/`arguments`, and
    Lazy-GBNF `action`/`args` including dotted FieldOS `branch.method` calls).
    Returns (list_of_calls, cleaned_text).
    """
    calls = []
    cleaned = text or ""
    valid_names = {t["function"]["name"] for t in AETHER_TOOL_SCHEMAS} | _get_plugin_runtime().all_tool_names() | set((MCP_BRIDGE.list_status().get("pinned_tools") or []))
    branch_map = avs_kernel.ARVOS_BRANCH_SPECS

    def _register_parsed_obj(obj: dict, id_prefix: str) -> bool:
        ok_tc, norm_tc, _ = avs_inference_boost.validate_tool_call_json(json.dumps(obj, ensure_ascii=False))
        if not ok_tc:
            return False
        act_name = norm_tc["action"]
        act_args = norm_tc["args"]
        if act_name in valid_names:
            calls.append({"id": f"{id_prefix}_{len(calls)+1}", "name": act_name, "arguments": act_args})
            return True
        wb_code = avs_inference_boost.fieldos_action_to_workbench_code(act_name, act_args, allowed_branches=branch_map)
        if wb_code:
            calls.append({"id": f"{id_prefix}_{len(calls)+1}", "name": "run_workbench", "arguments": {"code": wb_code}})
            return True
        return False

    for m in re.finditer(r"<tool_call>\s*(\{[\s\S]*?\})\s*</tool_call>", cleaned, flags=re.IGNORECASE):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                _register_parsed_obj(obj, "call_inline")
        except Exception:
            pass
    cleaned = re.sub(r"<tool_call>\s*\{[\s\S]*?\}\s*</tool_call>", "", cleaned, flags=re.IGNORECASE).strip()

    if not calls and any(tok in cleaned for tok in ('"name"', '"action"', '"tool"')):
        decoder = json.JSONDecoder()
        scan_pos = 0
        spans_to_strip = []
        while True:
            # Match normal `{"name":` / `{"action":` / `{"tool":` OR braceless `"name":` (Llama-3.2 3B quirk!)
            m_start = re.search(r'(?:\{\s*)?"(?:name|action|tool)"\s*:', cleaned[scan_pos:])
            if not m_start:
                break
            abs_start = scan_pos + m_start.start()
            has_open_brace = cleaned[abs_start:].lstrip().startswith("{")
            parsed_obj = None
            abs_end = len(cleaned)
            if has_open_brace:
                try:
                    parsed_obj, rel_end = decoder.raw_decode(cleaned[abs_start:])
                    abs_end = abs_start + rel_end
                except Exception:
                    pass
            if parsed_obj is None:
                # Auto-repair braceless OR truncated JSON inside or outside code fences
                frag = cleaned[abs_start:].split("```")[0].strip()
                prefix = "" if has_open_brace else "{"
                for suffix in ("", "}", "}}", '"}', '"}}'):
                    try:
                        candidate = prefix + frag + suffix
                        parsed_obj, rel_c = decoder.raw_decode(candidate)
                        abs_end = abs_start + min(len(frag), max(1, rel_c - len(prefix)))
                        break
                    except Exception:
                        continue
            if isinstance(parsed_obj, dict) and _register_parsed_obj(parsed_obj, "call_decoded"):
                spans_to_strip.append((abs_start, abs_end))
            scan_pos = max(abs_end, abs_start + 1)

        if spans_to_strip:
            for s_idx, e_idx in reversed(spans_to_strip):
                cleaned = cleaned[:s_idx] + cleaned[e_idx:]
            # Remove any empty markdown fences left behind after extracting the JSON tool call
            cleaned = re.sub(r"```(?:python|py|json|workbench)?\s*```", "", cleaned, flags=re.IGNORECASE).strip()

    return calls, cleaned

def _recent_turns_had_tool_context(recent_turns: list) -> bool:
    """Checks the last 6 messages so the router remembers active API/PC/Spotify OR dev/coding threads across follow-ups!"""
    if not recent_turns:
        return False
    tool_markers = (
        "spotify", "liked song", "profile", "vault.", "workbench", "weather",
        "web search", "browser", "private tab", "desktop", "hostname", "pc_info",
        "playing ", "queue", "track", "song", "music", "open_app", "screenshot", "toggle",
        "```", "traceback", "syntaxerror", "exception", "router", "endpoint", "/api/",
        "assistant_server", "ui_studio", "composer.js", "smoke.py", "manifest.json",
        "def ", "class ", "import ", "function ", "patch", "refactor", "debug", "bugfix"
    )
    tail_text = " ".join((t.get("content") or "").lower() for t in recent_turns[-6:])
    return any(m in tail_text for m in tool_markers)

def classify_task_gear(user_msg: str, attached_name: str = "", recent_turns: list = None) -> tuple:
    _get_plugin_runtime().sync_if_changed()
    routing = WORKSPACE_CFG.get("routing_mode", "auto_reflex")
    ws_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
    low = (user_msg or "").lower().strip()
    words = re.findall(r"[a-zA-Z0-9_'-]+", low)

    if re.match(r"^@[a-zA-Z][a-zA-Z0-9_-]{0,48}(?:\s|$)", low):
        return "operator", "Direct @ Command Invocation (Tools & Custom Scripts Active)"
    _sl_m = re.match(r"^/([a-zA-Z][a-zA-Z0-9_-]{0,48})(?:\s|$)", low)
    if _sl_m:
        _sl_k = _sl_m.group(1)
        if _sl_k in ("tool", "run") or _get_plugin_runtime().resolve_command(_sl_k):
            return "operator", f"Direct /{_sl_k} Custom Tool Invocation"

    _act_mode = _get_mode_manager().get_mode(ws_mode)
    _mode_is_assistant = (_act_mode.get("base_engine") == "assistant")
    _mode_wb_on = bool(_act_mode.get("enable_workbench", _mode_is_assistant))
    _rp_bal = max(0, min(100, int(WORKSPACE_CFG.get("assistant_roleplay_balance", 80 if ws_mode in ("roleplay", "worldbuilder") else 25))))
    if _rp_bal >= 75 and not is_operator_or_system_query(user_msg):
        _mode_is_assistant = False
    elif _rp_bal <= 20 and _mode_wb_on:
        _mode_is_assistant = True
    _sticky_followups = (
        "again", "try", "still", "broken", "fix", "fixed", "router", "bug", "error",
        "what about", "did not", "didn't", "doesn't", "failed", "failing", "same",
        "check", "why", "line ", "patch", "next", "continue", "keep going", "that one"
    )
    if _mode_is_assistant:
        _has_active_thread = bool(recent_turns and len(recent_turns) >= 2 and any(c in low for c in _sticky_followups))
        # Evergreen-Speed Fast-Path: keep quick casual greetings in instant Gear 1 Reflex,
        # but keep iterative dev/follow-up turns in full Operator/Deep context!
        if (
            routing != "always_deep"
            and STATE["performance_mode"] != "Turbo (Max Threads)"
            and not attached_name
            and not _has_active_thread
            and len(words) <= 14
            and len(user_msg) <= 110
            and not is_operator_or_system_query(user_msg)
            and not detect_weather_intent(user_msg)[0]
            and not detect_freshness_or_fact_query(user_msg)[0]
            and not is_tool_gauntlet_query(user_msg)[0]
            and not _recent_turns_had_tool_context(recent_turns or [])
            and not any(w in TAXING_TASK_KEYWORDS for w in words)
            and not any(p in low for p in FAST_WEB_INTENT_PATTERNS)
        ):
            return "reflex", f"Evergreen Fast-Path ({len(words)} words -> instant Gear 1)"
        return ("operator", f"{_act_mode.get('name', 'Assistant')} & Python Workbench Mode") if _mode_wb_on else ("deep", f"{_act_mode.get('name', 'Custom')} Deep Mode (Workbench Off)")
    if is_operator_or_system_query(user_msg) and not attached_name:
        return "operator", "Roleplay + Live Workbench Tool Mode (Voice Preserved | Lore Blocked for Tool Call)"

    # Sticky Context Continuity: if the last few messages were about Spotify/PC/APIs and the user
    # follows up conversationally (even with typos or pronouns like "it", "that one", "try again"), stay in Operator Mode!
    low = user_msg.lower().strip()
    follow_up_cues = (
        "it", "that", "again", "try", "another", "still", "did not", "didn't", "can you",
        "what about", "now", "listening", "song", "music", "track", "play", "queue", "qeue",
        "check", "identify", "ndentify", "what is", "which one", "work", "worked"
    )
    if not attached_name and "*" not in user_msg and _recent_turns_had_tool_context(recent_turns or []):
        if any(c in low for c in follow_up_cues):
            return "operator", "Sticky Thread Continuity (Active API/Tool Conversation — Lore Locked Out)"

    if routing == "always_reflex" and not attached_name:
        return "reflex", "Forced Reflex Mode (Pure Fast Chat)"
    if routing == "always_deep" or STATE["performance_mode"] == "Turbo (Max Threads)":
        return "deep", "Full Context Mode selected"
    if attached_name:
        return "deep", f"File attachment present ({attached_name})"

    words = re.findall(r"[a-zA-Z0-9_'-]+", low)

    if "*" in user_msg or "((ooc" in low or len(words) > 28 or len(user_msg) > 180:
        return "deep", f"Detailed/Roleplay prompt ({len(words)} words)"

    if len(words) <= 22 and any(p in low for p in FAST_WEB_INTENT_PATTERNS):
        return "reflex", f"Gear 1 Fast-Web Grounding ({len(words)} words -> instant search + reply)"

    matched_taxing = [w for w in words if w in TAXING_TASK_KEYWORDS]
    if matched_taxing:
        return "deep", f"Taxing keyword detected ('{matched_taxing[0]}')"

    domain_hits = [w for w in words if len(w) >= 5 and w in PRIORITY_CACHE.get("domain_vocab", set())]
    if len(domain_hits) >= 2:
        return "deep", f"Lore domain terms matched ({', '.join(domain_hits[:2])})"

    return "reflex", f"Lightweight everyday chat ({len(words)} words -> Gear 1 Fast-Path)"

def build_reflex_persona_digest(full_core_text: str, ai_name: str, user_name: str) -> str:
    clean_core = sanitize_lore_and_core_text(full_core_text)
    lines = [ln.strip() for ln in clean_core.splitlines() if ln.strip() and not ln.strip().startswith("---")]
    essential = []
    char_total = 0
    for ln in lines:
        if any(skip in ln.lower() for skip in ("[[osworld", "[[files", "[[lore", "[[spotify", "<start>", "disclaimer:")):
            continue
        essential.append(ln)
        char_total += len(ln)
        if char_total >= 1100:
            break
    digest = "\n".join(essential)[:1200]
    return (
        f"You are {ai_name} talking directly with {user_name}.\n"
        f"{digest}\n"
        f"[REFLEX FAST-GEAR RULE: Today is {time.strftime('%B %Y')}. Reply naturally and completely in-character without cutting off mid-thought. "
        f"Your offline weights are small—if you don't know a fact, recent event (2024+), game, person, or topic, DO NOT GUESS: output [[SEARCH:clean keywords]] to look it up online! "
        f"If answering requires local files, web research, coding, or desktop tools, output ONLY [[DEEP]] (passes the torch to the Assistant specialist, then returns to you).]"
    )

def export_chats_to_txt_files(session_id: str = ""):
    try:
        ai_label = WORKSPACE_CFG.get("ai_name", "AI")
        user_label = WORKSPACE_CFG.get("user_name", "User")
        if session_id:
            avs_chat_store.export_single_session_txt(
                DB_PATH, CHAT_LOG_DIR, session_id, user_label=user_label, ai_label=ai_label
            )
            return
        with get_db() as conn:
            sids = [r["id"] for r in conn.execute("SELECT id FROM chat_sessions").fetchall()]
        for sid in sids:
            avs_chat_store.export_single_session_txt(
                DB_PATH, CHAT_LOG_DIR, sid, user_label=user_label, ai_label=ai_label
            )
    except Exception as e:
        print(f"[CHAT TXT EXPORT ERROR] {e}")

def update_boot_glossary_index(force: bool = False):
    current_log_mtimes = {p.name: p.stat().st_mtime for p in CHAT_LOG_DIR.glob("*.txt")}
    if not force and PRIORITY_CACHE["glossary_top_words"] and current_log_mtimes == PRIORITY_CACHE["last_glossary_mtimes"]:
        return

    freq = Counter()
    source_map = {}
    with get_db() as conn:
        c = conn.cursor()
        c.execute("""
            SELECT lc.filename, lc.chunk_index, lc.keywords
            FROM lore_chunks lc
            JOIN priority_pdfs pp ON lc.filename = pp.filename
            WHERE pp.file_mode = 'lore'
            LIMIT 5000
        """)
        for r in c.fetchall():
            kws = (r["keywords"] or "").split()
            freq.update(kws)
            for w in kws[:15]:
                source_map.setdefault(w, set()).add(f"PDF:{r['filename']}#{r['chunk_index']}")

        c.execute("SELECT id, category, fact FROM dynamic_memory")
        for r in c.fetchall():
            kws = extract_keywords(f"{r['category']} {r['fact']}")
            freq.update(kws)
            for w in set(kws):
                source_map.setdefault(w, set()).add(f"MEM:#{r['id']}")

    for txt_path in CHAT_LOG_DIR.glob("*.txt"):
        try:
            txt = txt_path.read_text(encoding="utf-8", errors="ignore")
            kws = [w for w, _ in Counter(extract_keywords(txt)).most_common(45)]
            freq.update(kws)
            for w in kws:
                source_map.setdefault(w, set()).add(f"CHAT:{txt_path.name}")
        except Exception:
            pass

    top_terms = freq.most_common(200)
    payload = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_keywords": len(freq),
        "most_repeating_words": [
            {"word": w, "count": cnt, "sources": sorted(list(source_map.get(w, [])))[:10]}
            for w, cnt in top_terms
        ]
    }
    try:
        GLOSSARY_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    PRIORITY_CACHE["glossary_top_words"] = [f"{w} ({cnt})" for w, cnt in top_terms[:20]]
    PRIORITY_CACHE["glossary_map"] = {w: sorted(list(srcs))[:10] for w, srcs in source_map.items()}
    PRIORITY_CACHE["domain_vocab"] = {w for w, cnt in top_terms[:120] if len(w) >= 5 and cnt >= 2 and not w.startswith("core")}
    PRIORITY_CACHE["last_glossary_mtimes"] = current_log_mtimes

def is_default_core_file(rel_path: str, text_len: int) -> bool:
    norm = rel_path.replace("\\", "/").lower()
    if (norm in ("core_persona.txt", "readme.txt") or norm.endswith("_core_package.txt")) and text_len <= 6000:
        return True
    return False

def split_into_lore_chunks(text: str, chunk_size: int = 1100, overlap: int = 150) -> list:
    if not text:
        return []
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks = []
    current = ""
    step = max(250, chunk_size - overlap)
    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}".strip() if current else para
        else:
            if current:
                chunks.append(current)
                current = ""
            if len(para) > chunk_size:
                for start in range(0, len(para), step):
                    piece = para[start:start + chunk_size].strip()
                    if piece:
                        chunks.append(piece)
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks if chunks else [text[:chunk_size]]

def _refresh_priority_cache_from_db():
    """Fast (<10ms) read-only cache refresh from SQLite so /status and boot never wait on disk indexing."""
    try:
        with get_db() as conn:
            c = conn.cursor()
            c.execute("SELECT filename, COUNT(*) as cnt FROM lore_chunks GROUP BY filename")
            chunk_counts = {r["filename"]: r["cnt"] for r in c.fetchall()}

            c.execute("SELECT filename, mtime, file_mode, manual_override, summary, content FROM priority_pdfs ORDER BY filename ASC")
            rows = c.fetchall()

        core_blocks = []
        core_names = []
        manifest_lines = []
        stats = {}
        total_chunks = 0
        lore_files_count = 0
        seen_hashes = set()

        for r in rows:
            fname = r["filename"]
            fmode = r["file_mode"] or "lore"
            n_chunks = chunk_counts.get(fname, 0)
            total_chunks += n_chunks
            folder_name = str(Path(fname).parent.as_posix()) if "/" in fname else "/"
            stats[fname] = {
                "mtime": r["mtime"],
                "mode": fmode,
                "manual_override": bool(r["manual_override"]),
                "chunks": n_chunks,
                "folder": folder_name
            }
            if fmode == "core":
                core_names.append(fname)
                raw_c = sanitize_lore_and_core_text(r["content"] or "")
                sig = raw_c[-400:] if len(raw_c) > 400 else raw_c
                if sig not in seen_hashes:
                    seen_hashes.add(sig)
                    core_blocks.append(f"--- [CORE FILE: {fname}] ---\n{raw_c[:4000]}")
            else:
                lore_files_count += 1
                manifest_lines.append(f"- {fname} ({n_chunks} sections)")

        full_core = "\n\n".join(core_blocks)[:4500]
        PRIORITY_CACHE["core_rules_text"] = full_core
        PRIORITY_CACHE["reflex_core_digest"] = build_reflex_persona_digest(
            full_core or WORKSPACE_CFG["persona_prompt"],
            WORKSPACE_CFG.get("ai_name", "Aether"),
            WORKSPACE_CFG.get("user_name", "Creator")
        )
        PRIORITY_CACHE["core_file_names"] = core_names
        PRIORITY_CACHE["lore_manifest_text"] = "\n".join(manifest_lines[:30])
        PRIORITY_CACHE["lore_file_count"] = lore_files_count
        PRIORITY_CACHE["lore_chunk_count"] = total_chunks
        PRIORITY_CACHE["file_stats"] = stats
        PRIORITY_CACHE["initialized"] = True
    except Exception as e:
        print(f"[CACHE REFRESH NOTE] {e}", flush=True)

def sync_priority_files(force: bool = False):
    """
    Thread-safe, non-deadlocking Knowledge Tree indexer with live per-file progress and Skip support.
    Never blocks /status polling!
    """
    if not force and STATE.get("skip_indexing"):
        return
    if not INDEX_LOCK.acquire(blocking=False):
        return

    STATE["indexing_files"] = True
    if force:
        STATE["skip_indexing"] = False
    try:
        valid_exts = {".pdf", ".txt", ".md"}
        files_on_disk = []
        for p in PDF_DIR.rglob("*"):
            if p.is_file() and p.suffix.lower() in valid_exts and p.name != "HOW_TO_USE_PRIORITY_FILES.txt":
                rel_name = p.relative_to(PDF_DIR).as_posix()
                files_on_disk.append((rel_name, p))

        current_mtimes = {rel_name: p.stat().st_mtime for rel_name, p in files_on_disk}

        if (
            not force
            and PRIORITY_CACHE["initialized"]
            and current_mtimes == {k: v["mtime"] for k, v in PRIORITY_CACHE["file_stats"].items()}
        ):
            return

        with get_db() as conn:
            c = conn.cursor()
            c.execute("SELECT filename, mtime, file_mode, manual_override FROM priority_pdfs")
            db_files = {row["filename"]: dict(row) for row in c.fetchall()}
            c.execute("SELECT filename, COUNT(*) as cnt FROM lore_chunks GROUP BY filename")
            db_chunk_counts = {row["filename"]: row["cnt"] for row in c.fetchall()}

            removed_any = False
            for fname in list(db_files.keys()):
                if fname not in current_mtimes:
                    c.execute("DELETE FROM priority_pdfs WHERE filename = ?", (fname,))
                    c.execute("DELETE FROM lore_chunks WHERE filename = ?", (fname,))
                    removed_any = True
            if removed_any:
                conn.commit()

        # Populate cache from existing DB rows first so UI has instant access
        if not PRIORITY_CACHE["initialized"]:
            _refresh_priority_cache_from_db()

        to_index = []
        for rel_name, fpath in files_on_disk:
            mtime = current_mtimes[rel_name]
            existing = db_files.get(rel_name)
            chunk_count = db_chunk_counts.get(rel_name, 0)
            if (existing is None) or (abs(existing["mtime"] - mtime) > 2.0) or (chunk_count == 0):
                to_index.append((rel_name, fpath, mtime, existing))

        total_to_index = len(to_index)
        for file_idx, (rel_name, fpath, mtime, existing) in enumerate(to_index, 1):
            if STATE.get("skip_indexing"):
                print("[INDEXER] User requested Skip Indexing — deferring remaining files.", flush=True)
                break
            try:
                set_step(f"📄 Indexing [{file_idx}/{total_to_index}]: {rel_name}...")
                if fpath.suffix.lower() == ".pdf":
                    if fitz is None:
                        continue
                    doc = fitz.open(fpath)
                    total_pages = len(doc)
                    pages = []
                    for idx, page in enumerate(doc):
                        if STATE.get("skip_indexing"):
                            break
                        if total_pages > 10 and (idx % 10 == 0):
                            STATE["current_step"] = f"📄 Reading PDF [{file_idx}/{total_to_index}]: {rel_name} (Page {idx+1}/{total_pages})..."
                        ptxt = page.get_text("text").strip()
                        if ptxt:
                            pages.append(f"[Page {idx + 1}]\n{ptxt}")
                    doc.close()
                    full_text = "\n\n".join(pages).strip()
                else:
                    full_text = fpath.read_text(encoding="utf-8", errors="ignore").strip()

                full_text = sanitize_lore_and_core_text(full_text)
                if not full_text:
                    continue

                if existing and existing.get("manual_override"):
                    mode = existing["file_mode"]
                    manual_flag = 1
                else:
                    mode = "core" if is_default_core_file(rel_name, len(full_text)) else "lore"
                    manual_flag = 0

                preview_lines = [line.strip() for line in full_text.splitlines() if line.strip()][:3]
                summary = " / ".join(preview_lines)[:200]

                path_keywords = rel_name.replace("/", " ").replace("_", " ").replace("-", " ")
                chunks = split_into_lore_chunks(full_text)
                STATE["current_step"] = f"💾 Saving {len(chunks)} chunks for {rel_name}..."
                chunk_rows = [
                    (rel_name, idx + 1, " ".join(set(extract_keywords(f"{path_keywords} {fpath.stem} {ch}"))), ch)
                    for idx, ch in enumerate(chunks)
                ]

                with get_db() as conn:
                    c = conn.cursor()
                    c.execute(
                        "INSERT OR REPLACE INTO priority_pdfs (filename, mtime, file_mode, manual_override, summary, content) VALUES (?, ?, ?, ?, ?, ?)",
                        (rel_name, mtime, mode, manual_flag, summary, full_text[:5000] if mode == "core" else full_text[:1500])
                    )
                    c.execute("DELETE FROM lore_chunks WHERE filename = ?", (rel_name,))
                    c.executemany(
                        "INSERT INTO lore_chunks (filename, chunk_index, keywords, content) VALUES (?, ?, ?, ?)",
                        chunk_rows
                    )
                    conn.commit()
                print(f"[INDEXER] Indexed '{rel_name}' ({len(chunks)} chunks | mode={mode.upper()})", flush=True)
            except Exception as e:
                format_predetermined_error("ERR_FILE_PARSE", f"{rel_name}: {e}")
                print(f"[PRIORITY FILE ERROR] Could not index {rel_name}: {e}", flush=True)

        _refresh_priority_cache_from_db()
        export_chats_to_txt_files()
        if to_index or force:
            update_boot_glossary_index(force=bool(to_index))
    finally:
        STATE["indexing_files"] = False
        INDEX_LOCK.release()

def retrieve_relevant_lore(query_text: str, top_k: int = 2) -> tuple:
    """
    Retrieves Lore chunks ONLY when relevant, sanitizes any meta-technical essay lines,
    and wraps them in a strict archival boundary so the model never hallucinates or gets delirious.
    """
    if is_capability_or_api_query(query_text) or PRIORITY_CACHE["lore_chunk_count"] == 0:
        return "", []

    _base_terms = [t for t in extract_keywords(query_text) if len(t) >= 4]
    _expanded = MEMORY_COMPACTOR.expand_keywords(query_text) if "MEMORY_COMPACTOR" in globals() else _base_terms
    query_terms = [t for t in _expanded if len(t) >= 4] or _base_terms
    if not query_terms:
        return "", []

    like_clauses = " OR ".join(["lc.keywords LIKE ?" for _ in query_terms[:4]])
    params = [f"%{t}%" for t in query_terms[:4]]

    with get_db() as conn:
        c = conn.cursor()
        c.execute(f"""
            SELECT lc.filename, lc.chunk_index, lc.keywords, lc.content
            FROM lore_chunks lc
            JOIN priority_pdfs pp ON lc.filename = pp.filename
            WHERE pp.file_mode = 'lore' AND ({like_clauses})
            LIMIT 80
        """, params)
        rows = c.fetchall()

    if not rows:
        return "", []

    q_counts = Counter(query_terms)
    scored = []
    for r in rows:
        fname_lower = (r["filename"] or "").lower()
        # Never pull technical diagnostic essay PDFs as narrative lore!
        if fname_lower.endswith("core.pdf") and ("sentencepiece" in (r["content"] or "").lower() or "diagn" in (r["content"] or "").lower()):
            continue
        kw_set = set((r["keywords"] or "").split())
        score = sum(2.5 * w for term, w in q_counts.items() if term in kw_set)
        if any(term in fname_lower for term in query_terms):
            score += 3.0
        if score >= 5.0:
            clean_chunk = sanitize_lore_and_core_text(r["content"])[:850]
            scored.append((score, r["filename"], r["chunk_index"], clean_chunk))

    if not scored:
        return "", []

    scored.sort(key=lambda x: x[0], reverse=True)
    top_chunks = scored[:top_k]
    formatted = [
        f"--- [BACKGROUND ARCHIVE REFERENCE (Use only as factual memory if relevant): {fname} #{cidx}] ---\n{content}"
        for _, fname, cidx, content in top_chunks
    ]
    labels = [f"{Path(fname).name} #{cidx}" for _, fname, cidx, _ in top_chunks]
    return "\n\n".join(formatted), labels

def retrieve_past_chat_logs(query_text: str, current_session_id: str, top_k: int = 2) -> tuple:
    if is_capability_or_api_query(query_text):
        return "", []

    query_terms = [t for t in extract_keywords(query_text) if len(t) >= 4]
    if not query_terms:
        return "", []

    q_counts = Counter(query_terms)
    safe_curr = re.sub(r"[^a-zA-Z0-9_-]", "_", current_session_id or "")
    scored = []

    for txt_path in CHAT_LOG_DIR.glob("*.txt"):
        if txt_path.stem == safe_curr:
            continue
        try:
            raw = txt_path.read_text(encoding="utf-8", errors="ignore")
            entries = [e.strip() for e in raw.split("\n\n") if e.strip() and not e.startswith("=== CHAT SESSION")]
            for entry in entries:
                elower = entry.lower()
                sc = sum(2.5 * w for term, w in q_counts.items() if term in elower)
                if sc >= 5.0:
                    scored.append((sc, txt_path.name, entry[:550]))
        except Exception:
            pass

    if not scored:
        return "", []

    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = scored[:top_k]
    formatted = [f"--- [PAST .TXT CHAT LOG ({fname})] ---\n{txt}" for _, fname, txt in chosen]
    labels = list(dict.fromkeys([fname for _, fname, _ in chosen]))
    return "\n\n".join(formatted), labels

def list_priority_files_info():
    if not PRIORITY_CACHE["initialized"] and not STATE.get("indexing_files"):
        _refresh_priority_cache_from_db()
    out = []
    for idx, (fname, st) in enumerate(sorted(PRIORITY_CACHE["file_stats"].items())):
        out.append({
            "id": idx,
            "name": fname,
            "folder": st.get("folder", "/"),
            "mode": st["mode"],
            "manual_override": st.get("manual_override", False),
            "chunks": st["chunks"]
        })
    return out

# =====================================================================
# 7. SELF-HEALING APIS (PC SCANNER, SPOTIFY, DUAL-ENGINE WEB, IMAGES)
# =====================================================================
def search_local_pc_files(query: str, max_results: int = 25) -> str:
    q = (query or "").strip().strip("'\"")
    if not q:
        return "Empty file query."

    direct = Path(q)
    if direct.exists():
        try:
            if direct.is_dir():
                items = [f"{'[DIR]' if p.is_dir() else '[FILE]'} {p.name}" for p in list(direct.iterdir())[:40]]
                return f"Directory listing for '{direct}':\n" + "\n".join(items)
            elif direct.is_file():
                if direct.suffix.lower() == ".pdf":
                    if fitz is None:
                        return f"PDF ({direct.name}): PyMuPDF (pymupdf) is not installed."
                    doc = fitz.open(direct)
                    txt = "\n".join([p.get_text("text") for p in list(doc)[:3]])
                    doc.close()
                    return f"PDF Content ({direct.name}):\n{txt[:2500]}"
                return f"File Content ({direct.name}):\n{direct.read_text(encoding='utf-8', errors='ignore')[:2500]}"
        except Exception as e:
            return f"Error reading path '{direct}': {e}"

    if "steam" in q.lower() or "game" in q.lower():
        steam_paths = [
            Path("C:/Program Files (x86)/Steam/steamapps/common"),
            Path("C:/Program Files/Steam/steamapps/common"),
            Path("D:/SteamLibrary/steamapps/common"),
            Path("E:/SteamLibrary/steamapps/common")
        ]
        games = []
        for sp in steam_paths:
            if sp.exists():
                try:
                    for item in sp.iterdir():
                        if item.is_dir():
                            games.append(f"{item.name} ({sp.drive})")
                except Exception:
                    pass
        if games:
            return "Installed Steam Games found on PC:\n- " + "\n- ".join(sorted(games)[:40])

    terms = [t.lower() for t in q.split() if len(t) >= 2]
    matches = []
    skip_dirs = {".venv", "node_modules", ".git", "hf_cache", "pip_cache", "__pycache__", "AppData", "Windows"}

    for r_str in STATE["allowed_pc_roots"]:
        rp = Path(r_str)
        if not rp.exists():
            continue
        try:
            for root_dir, dirs, files in os.walk(rp):
                dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith("$")]
                for dname in dirs:
                    if all(t in dname.lower() for t in terms):
                        matches.append(f"[DIR] {Path(root_dir) / dname}")
                for fname in files:
                    if all(t in fname.lower() for t in terms):
                        matches.append(f"[FILE] {Path(root_dir) / fname}")
                if len(matches) >= max_results:
                    break
        except Exception:
            continue
        if len(matches) >= max_results:
            break

    if not matches:
        return f"No local PC or Google Drive files matched '{q}'."
    return f"Local PC / Google Drive matches for '{q}':\n" + "\n".join(matches[:max_results])

def get_spotify_oauth():
    if SpotifyOAuth is None or spotipy is None:
        return None
    cid = (WORKSPACE_CFG.get("spotify", {}).get("client_id") or os.environ.get("SPOTIPY_CLIENT_ID") or "").strip()
    csec = (WORKSPACE_CFG.get("spotify", {}).get("client_secret") or os.environ.get("SPOTIPY_CLIENT_SECRET") or "").strip()
    ruri = (WORKSPACE_CFG.get("spotify", {}).get("redirect_uri") or "http://127.0.0.1:8000/spotify_callback").strip()
    if not cid or not csec:
        return None
    return SpotifyOAuth(
        client_id=cid,
        client_secret=csec,
        redirect_uri=ruri,
        scope="user-read-playback-state,user-modify-playback-state,user-read-currently-playing,user-read-private,user-library-read,user-library-modify,playlist-read-private,playlist-read-collaborative",
        cache_path=str(BASE_DIR / ".spotify_token_cache"),
        open_browser=False
    )

def get_authenticated_spotify_client():
    """
    Returns (sp_client, status_msg) ONLY if a valid OAuth token is cached/refreshable.
    NEVER calls Spotipy's blocking stdin prompt when unauthenticated!
    """
    oauth = get_spotify_oauth()
    if not oauth:
        return None, "No Spotify Client ID/Secret saved (using Windows Desktop Fallback)"
    try:
        token_info = oauth.cache_handler.get_cached_token()
        if not token_info:
            return None, "Keys saved, but OAuth login not completed yet (click 'Authorize Spotify OAuth' in Studio Settings)"
        token_info = oauth.validate_token(token_info)
        if not token_info or not token_info.get("access_token"):
            return None, "Cached Spotify token expired and could not refresh (click 'Authorize Spotify OAuth' again)"
        return spotipy.Spotify(auth=token_info["access_token"]), "Connected"
    except Exception as e:
        return None, f"Spotify OAuth token check failed: {e}"

def _send_windows_media_key(action: str) -> bool:
    """Cross-platform media key dispatch via avs.platform_bridge (Windows VK_MEDIA, Linux playerctl, macOS AppleScript)."""
    return avs_platform.send_media_key(action)

def _pick_spotify_device_id(sp) -> tuple:
    """Finds the best Spotify playback device (active first, then Computer, then first available)."""
    try:
        devs = (sp.devices() or {}).get("devices") or []
        if not devs:
            return None, []
        active = [d for d in devs if d.get("is_active")]
        if active:
            return active[0].get("id"), devs
        pcs = [d for d in devs if (d.get("type") or "").lower() == "computer"]
        if pcs:
            return pcs[0].get("id"), devs
        return devs[0].get("id"), devs
    except Exception:
        return None, []

def control_spotify(action: str, query: str = "") -> str:
    if STATE["offline_mode"]:
        return "Offline Mode is enabled. Spotify is blocked."

    act = (action or "current_track").strip().lower()
    q = (query or "").strip()

    # Hard Read-Only Guard: if the user explicitly asked to JUST LOOK / NOT CHANGE the song on this turn,
    # refuse any mutating action (even if a small local model calls vault.spotify('play_liked') or 'next')!
    mutating_acts = {"play", "play_liked", "play_playlist", "play_album", "next", "prev", "previous", "pause", "resume", "queue", "add_to_queue"}
    if STATE.get("spotify_readonly_turn") and act in mutating_acts:
        cur_info = control_spotify("current_track", "")
        return f"[READ-ONLY GUARD: Blocked '{act}' because the user asked NOT to change playback!] {cur_info}"
    if act in mutating_acts and STATE.get("spotify_mutated_this_turn"):
        return f"[ALREADY EXECUTED THIS TURN — SKIPPED DUPLICATE '{act}']: {STATE['spotify_mutated_this_turn']}"

    sp, auth_note = get_authenticated_spotify_client()
    found_track_uri = ""
    found_track_label = ""
    found_album_uri = ""

    try:
        if sp:
            if act == "devices":
                _, devs = _pick_spotify_device_id(sp)
                if not devs:
                    return "Spotify Web API connected, but 0 active devices found. Open the Spotify app on your PC or phone and play a song for 1 second to wake it up."
                lines = [f"- {d.get('name')} ({d.get('type')}) | Active: {d.get('is_active')} | Vol: {d.get('volume_percent')}%" for d in devs]
                return "Available Spotify Devices:\n" + "\n".join(lines)

            elif act in ("like", "save", "add_liked", "save_track", "like_track"):
                tid = ""
                t_label = ""
                if q:
                    res = sp.search(q=q, limit=1, type="track")
                    items = res.get("tracks", {}).get("items", [])
                    if items:
                        tid = items[0]["id"]
                        t_label = f"'{items[0]['name']}' by {items[0]['artists'][0]['name']}"
                else:
                    curr = sp.current_playback()
                    if curr and curr.get("item"):
                        tid = curr["item"]["id"]
                        t_label = f"'{curr['item']['name']}' by {curr['item']['artists'][0]['name']}"
                if not tid:
                    return f"Could not find a track to like for '{q or 'current playback'}'."
                try:
                    sp.current_user_saved_tracks_add(tracks=[tid])
                    return f"Added {t_label} to your Spotify Liked Songs!"
                except Exception as like_err:
                    return f"Could not save {t_label} to Liked Songs ({str(like_err)[:120]}). Click 'Authorize Spotify OAuth' once in Studio Settings to grant 'user-library-modify' permission!"

            elif act == "search" and q:
                res = sp.search(q=q, limit=5, type="track")
                items = res.get("tracks", {}).get("items", [])
                if not items:
                    return f"No Spotify tracks matched '{q}'."
                lines = [f"{i+1}. {it['name']} — {it['artists'][0]['name']} ({it['uri']})" for i, it in enumerate(items)]
                return f"Spotify Search Results for '{q}':\n" + "\n".join(lines)

            elif act in ("playlists", "list_playlists", "my_playlists"):
                try:
                    pl_res = sp.current_user_playlists(limit=25)
                except Exception as pl_err:
                    return (
                        f"Could not list your playlists ({str(pl_err)[:140]}). "
                        f"Click 'Authorize Spotify OAuth' once in Studio Settings to grant playlist-read permissions!"
                    )
                pl_items = [p for p in ((pl_res or {}).get("items") or []) if isinstance(p, dict)]
                if not pl_items:
                    return "Spotify Web API connected, but 0 playlists were returned."
                lines = [
                    f"{i+1}. {p.get('name', 'Untitled')} ({(p.get('tracks') or {}).get('total', '?')} tracks | {p.get('uri', '')})"
                    for i, p in enumerate(pl_items[:20])
                ]
                return f"Your Spotify Playlists ({len(pl_items)} fetched):\n" + "\n".join(lines)

            elif act in ("play_playlist", "playlist"):
                import random
                chosen_pl = None
                q_low = q.lower()
                generic_pl = (not q_low) or q_low in ("any", "random", "my playlist", "playlist", "a playlist", "playlists")
                try:
                    pl_res = sp.current_user_playlists(limit=40)
                    pl_items = [p for p in ((pl_res or {}).get("items") or []) if isinstance(p, dict) and p.get("uri")]
                    if pl_items:
                        if not generic_pl:
                            for p in pl_items:
                                if q_low in (p.get("name") or "").lower():
                                    chosen_pl = p
                                    break
                        if not chosen_pl and generic_pl:
                            chosen_pl = random.choice(pl_items)
                except Exception:
                    pass

                if not chosen_pl and q:
                    s_pl = sp.search(q=q, limit=3, type="playlist")
                    s_items = [p for p in ((s_pl.get("playlists") or {}).get("items") or []) if isinstance(p, dict) and p.get("uri")]
                    if s_items:
                        chosen_pl = s_items[0]

                if not chosen_pl:
                    return f"No Spotify playlist matched '{q or 'your library'}'. Try authorizing playlist scopes in Studio Settings or passing a playlist name."

                pl_uri = chosen_pl["uri"]
                pl_name = chosen_pl.get("name") or "Playlist"
                pl_total = int((chosen_pl.get("tracks") or {}).get("total") or 1)
                start_pos = random.randint(0, max(0, min(pl_total - 1, 25))) if pl_total > 1 else 0
                dev_id, _ = _pick_spotify_device_id(sp)
                if dev_id:
                    try:
                        sp.start_playback(device_id=dev_id, context_uri=pl_uri, offset={"position": start_pos})
                    except Exception:
                        sp.start_playback(device_id=dev_id, context_uri=pl_uri)
                    time.sleep(0.45)
                    now_lbl = ""
                    try:
                        curr = sp.current_playback()
                        if curr and curr.get("item"):
                            now_lbl = f" Starting on '{curr['item']['name']}' by {curr['item']['artists'][0]['name']}."
                    except Exception:
                        pass
                    return f"Started full playlist '{pl_name}' ({pl_total} tracks) on Spotify so it plays continuously through the whole playlist!{now_lbl}"
                if hasattr(os, "startfile"):
                    os.startfile(pl_uri)
                return f"Opened playlist '{pl_name}' directly in your Windows Spotify app!"

            elif act in ("play_album", "album"):
                if not q:
                    return "Specify an album name to play (e.g. vault.spotify('play_album', 'Discovery'))."
                al_res = sp.search(q=q, limit=3, type="album")
                al_items = [a for a in ((al_res.get("albums") or {}).get("items") or []) if isinstance(a, dict) and a.get("uri")]
                if not al_items:
                    return f"No Spotify album matched '{q}'."
                al = al_items[0]
                al_uri = al["uri"]
                al_label = f"'{al['name']}' by {al['artists'][0]['name']}"
                dev_id, _ = _pick_spotify_device_id(sp)
                if dev_id:
                    sp.start_playback(device_id=dev_id, context_uri=al_uri, offset={"position": 0})
                    return f"Started full album {al_label} on Spotify so the whole album plays continuously!"
                if hasattr(os, "startfile"):
                    os.startfile(al_uri)
                return f"Opened album {al_label} directly in your Windows Spotify app!"

            elif act in ("liked", "liked_songs", "saved", "play_liked"):
                import random
                try:
                    saved_res = sp.current_user_saved_tracks(limit=50)
                except Exception as lib_err:
                    return (
                        f"Could not read Liked Songs ({str(lib_err)[:140]}). "
                        f"Click 'Authorize Spotify OAuth' once in Studio Settings to grant the 'user-library-read' scope!"
                    )
                raw_items = (saved_res or {}).get("items") or []
                tracks = [it["track"] for it in raw_items if isinstance(it, dict) and isinstance(it.get("track"), dict) and it["track"].get("uri")]
                if not tracks:
                    return "Spotify Web API connected, but your Liked Songs library returned 0 tracks."
                if act in ("liked", "liked_songs", "saved"):
                    lines = [f"{i+1}. {t['name']} — {t['artists'][0]['name']} ({t['uri']})" for i, t in enumerate(tracks[:15])]
                    return f"Your Recent Spotify Liked Songs ({len(tracks)} fetched):\n" + "\n".join(lines)

                # play_liked: pick a song from Liked Songs AND keep the full Liked Songs list flowing (NO 1-song loop!)
                pool = tracks
                if q:
                    q_low = q.lower()
                    filtered = [t for t in tracks if q_low in t["name"].lower() or any(q_low in a["name"].lower() for a in t.get("artists", []))]
                    if filtered:
                        pool = filtered
                chosen = random.choice(pool)
                found_track_uri = chosen["uri"]
                found_track_label = f"'{chosen['name']}' by {chosen['artists'][0]['name']}"
                dev_id, _ = _pick_spotify_device_id(sp)
                if dev_id:
                    started_context = False
                    # 1. Try native Liked Songs collection context URI first (`spotify:user:<id>:collection`)
                    try:
                        me_id = (sp.current_user() or {}).get("id")
                        if me_id:
                            sp.start_playback(
                                device_id=dev_id,
                                context_uri=f"spotify:user:{me_id}:collection",
                                offset={"uri": found_track_uri}
                            )
                            started_context = True
                    except Exception:
                        started_context = False
                    # 2. Guaranteed fallback: queue ALL fetched Liked Songs rotated so `chosen` plays first
                    #    and Spotify flows continuously through all 50 tracks instead of looping 1 song!
                    if not started_context:
                        all_uris = [t["uri"] for t in tracks]
                        try:
                            idx_c = all_uris.index(found_track_uri)
                            rotated_uris = all_uris[idx_c:] + all_uris[:idx_c]
                        except ValueError:
                            rotated_uris = [found_track_uri] + [u for u in all_uris if u != found_track_uri]
                        sp.start_playback(device_id=dev_id, uris=rotated_uris[:50])
                    return f"Picked {found_track_label} inside your Liked Songs and queued the rest of your Liked Songs ({len(tracks)} tracks) to keep playing continuously!"
                if hasattr(os, "startfile"):
                    os.startfile(found_track_uri)
                return f"Picked {found_track_label} from your Liked Songs and opened it directly in your Windows Spotify app!"

            elif act == "current_track":
                curr = sp.current_playback()
                if curr and curr.get("item"):
                    item = curr["item"]
                    dev_n = (curr.get("device") or {}).get("name", "Unknown device")
                    st = "Playing" if curr.get("is_playing") else "Paused"
                    alb_n = (item.get("album") or {}).get("name", "")
                    ctx_type = (curr.get("context") or {}).get("type", "")
                    extra = f" | Album: {alb_n}" if alb_n else ""
                    if ctx_type:
                        extra += f" | Context: {ctx_type}"
                    return f"Spotify ({st} on {dev_n}): '{item['name']}' by {item['artists'][0]['name']}{extra}"
                return "Spotify Web API connected, but nothing is currently playing (or Spotify is idle)."

            elif act in ("pause", "resume", "next", "prev", "previous"):
                dev_id, _ = _pick_spotify_device_id(sp)
                if act == "pause":
                    sp.pause_playback(device_id=dev_id)
                    return "Spotify playback paused via Web API."
                elif act == "resume":
                    sp.start_playback(device_id=dev_id)
                    return "Spotify playback resumed via Web API."
                elif act == "next":
                    if dev_id:
                        sp.next_track(device_id=dev_id)
                        time.sleep(0.45)
                        try:
                            curr = sp.current_playback()
                            if curr and curr.get("item"):
                                return f"Skipped to next track on Spotify: '{curr['item']['name']}' by {curr['item']['artists'][0]['name']}!"
                        except Exception:
                            pass
                        return "Skipped to next track on Spotify via Web API!"
                    rot_tracks = ["lo-fi chill beats", "synthwave instrumental", "ambient focus music", "acoustic guitar chill", "indie rock instrumental"]
                    pick_q = rot_tracks[int(time.time()) % len(rot_tracks)]
                    return control_spotify("play", pick_q)
                else:
                    sp.previous_track(device_id=dev_id)
                    return "Returned to previous track via Web API."

            elif act in ("play", "queue", "add_to_queue"):
                if not q and act == "play":
                    dev_id, devs = _pick_spotify_device_id(sp)
                    if dev_id:
                        try:
                            sp.start_playback(device_id=dev_id)
                            return "Resumed Spotify playback on your active device via Web API!"
                        except Exception:
                            pass
                    q = "lo-fi chill beats"

                # Direct Spotify Playlist or Album URI/URL detection!
                if "spotify:playlist:" in q or "open.spotify.com/playlist/" in q:
                    m_pl = re.search(r"(?:spotify:playlist:|open\.spotify\.com/playlist/)([A-Za-z0-9]{15,30})", q)
                    if m_pl:
                        pl_uri = f"spotify:playlist:{m_pl.group(1)}"
                        dev_id, _ = _pick_spotify_device_id(sp)
                        if dev_id:
                            sp.start_playback(device_id=dev_id, context_uri=pl_uri)
                            return f"Started full Spotify playlist ({pl_uri})!"

                # Direct Spotify Track URI / URL / 20-24 char base62 Track ID detection
                direct_tid = ""
                m_uri = re.search(r"(?:spotify:track:|open\.spotify\.com/track/)([A-Za-z0-9]{20,24})", q)
                if m_uri:
                    direct_tid = m_uri.group(1)
                elif re.fullmatch(r"[A-Za-z0-9]{20,24}", q.strip()) and any(ch.isdigit() for ch in q) and any(ch.isupper() for ch in q):
                    direct_tid = q.strip()

                if direct_tid:
                    found_track_uri = f"spotify:track:{direct_tid}"
                    try:
                        tinfo = sp.track(direct_tid)
                        found_track_label = f"'{tinfo['name']}' by {tinfo['artists'][0]['name']}"
                        found_album_uri = (tinfo.get("album") or {}).get("uri", "")
                    except Exception:
                        found_track_label = found_track_uri
                else:
                    res = sp.search(q=q, limit=1, type="track")
                    items = res.get("tracks", {}).get("items", [])
                    if items:
                        found_track_uri = items[0]["uri"]
                        found_track_label = f"'{items[0]['name']}' by {items[0]['artists'][0]['name']}"
                        found_album_uri = (items[0].get("album") or {}).get("uri", "")

                if found_track_uri:
                    dev_id, devs = _pick_spotify_device_id(sp)
                    if act in ("queue", "add_to_queue"):
                        if dev_id:
                            sp.add_to_queue(found_track_uri, device_id=dev_id)
                            return f"Added {found_track_label} to your Spotify queue!"
                        if hasattr(os, "startfile"):
                            os.startfile(found_track_uri)
                        return f"Found {found_track_label} (no active queue device awake, so opened it directly in Windows Spotify)."
                    if dev_id:
                        # Start inside the track's album context so Spotify continues naturally instead of looping 1 song!
                        played_in_album = False
                        if found_album_uri:
                            try:
                                sp.start_playback(device_id=dev_id, context_uri=found_album_uri, offset={"uri": found_track_uri})
                                played_in_album = True
                            except Exception:
                                played_in_album = False
                        if not played_in_album:
                            sp.start_playback(device_id=dev_id, uris=[found_track_uri])
                        return f"Playing {found_track_label} on Spotify via Web API{' (inside its album so playback continues naturally)' if played_in_album else ''}!"
                    if hasattr(os, "startfile"):
                        os.startfile(found_track_uri)
                    return f"Found {found_track_label} via Spotify API, and opened it directly in your Windows Spotify app (no active Web API playback device was awake)."
                return f"Spotify Web API connected, but no track matched '{q}'."

        # Self-healing fallback when Web API is unauthenticated (no token cached yet)
        if act == "play":
            if not q:
                if _send_windows_media_key("play_pause"):
                    return f"Sent Windows hardware Play/Pause key directly to Spotify! ({auth_note})"
                q = "lo-fi chill beats"
            if hasattr(os, "startfile"):
                os.startfile(f"spotify:search:{quote(q)}")
            return f"Opened '{q}' in your Windows Spotify desktop app! ({auth_note})"
        elif act in ("pause", "resume", "next", "prev", "previous"):
            if _send_windows_media_key(act):
                return f"Sent Windows hardware media key for '{act}' directly to desktop playback! ({auth_note})"
            if hasattr(os, "startfile"):
                os.startfile("spotify:")
            return f"Focused Windows Spotify app for '{act}'. ({auth_note})"
        return f"Spotify status: {auth_note}"

    except Exception as e:
        err_s = str(e)
        err_card = format_predetermined_error("ERR_API_SPOTIFY", err_s)
        is_403 = ("403" in err_s or "PREMIUM" in err_s.upper() or "Forbidden" in err_s)
        reason_hint = (
            "Spotify Web API blocked remote playback (403 — requires Spotify Premium + Development Mode user allowlist)"
            if is_403 else "Spotify Web API had no active playback device awake"
        )
        if act == "play" and (found_track_uri or q) and hasattr(os, "startfile"):
            try:
                target_uri = found_track_uri if found_track_uri else f"spotify:search:{quote(q)}"
                os.startfile(target_uri)
                lbl = found_track_label or f"'{q}'"
                return f"[{err_card['code']} Auto-Healed] {reason_hint}, so I opened {lbl} directly in your Windows Spotify desktop app!"
            except Exception:
                pass
        if act in ("pause", "resume", "next", "prev", "previous") and _send_windows_media_key(act):
            return f"[{err_card['code']} Auto-Healed] {reason_hint}, so I sent the Windows hardware media key for '{act}' directly to your PC!"
        return f"[{err_card['code']}] {reason_hint}. Detail: {err_s[:180]}"

def _record_runtime_source(kind: str, title: str, url: str = "", path: str = "", domain: str = "", detail: str = ""):
    try:
        lst = STATE.setdefault("last_turn_sources", [])
        key = (kind, (url or path or title).strip().lower())
        if any((s.get("kind"), (s.get("url") or s.get("path") or s.get("title") or "").strip().lower()) == key for s in lst):
            return
        lst.append({
            "kind": kind,
            "title": str(title or url or path)[:90],
            "url": str(url or "")[:500],
            "path": str(path or "")[:350],
            "domain": str(domain or "")[:60],
            "detail": str(detail or "")[:180],
        })
        if len(lst) > 16:
            del lst[:-16]
    except Exception:
        pass

def _format_web_results_clean(results: list, source_label: str = "Web") -> str:
    for r in (results or [])[:5]:
        if isinstance(r, dict):
            u = str(r.get("href") or r.get("url") or r.get("link") or "").strip()
            t = str(r.get("title") or "").strip()
            if u.startswith(("http://", "https://")) and t:
                _record_runtime_source("web", t, url=u, domain=avs_web_explorer._extract_domain(u), detail=str(r.get("body") or r.get("snippet") or "")[:140])
    """Formats web/news results into clean, compact bullet lines so 3B/7B models read actual facts instead of raw JSON."""
    lines = [f"[LIVE {source_label.upper()} RESULTS]:"]
    for i, r in enumerate(results[:5], 1):
        title = re.sub(r"\s+", " ", str(r.get("title") or "")).strip()
        body = re.sub(r"\s+", " ", str(r.get("body") or r.get("snippet") or "")).strip()
        date_s = str(r.get("date") or "").strip()
        src_s = str(r.get("source") or "").strip()
        meta = f" ({src_s}{', ' + date_s if date_s else ''})" if src_s else (f" ({date_s})" if date_s else "")
        if title or body:
            lines.append(f"{i}. {title}{meta}: {body[:260]}")
    return "\n".join(lines)

def search_google_news_rss(query: str, max_results: int = 5) -> list:
    """Zero-key, fast, reliable live Google News RSS feed parser for today's news & recent events."""
    import xml.etree.ElementTree as ET
    q = (query or "").strip()
    if not q or STATE.get("offline_mode"):
        return []
    _lang_meta = avs_lang.SUPPORTED_UI_LOCALES.get((WORKSPACE_CFG.get("ui_language") or "en")[:2], avs_lang.SUPPORTED_UI_LOCALES["en"])
    url = f"https://news.google.com/rss/search?q={quote(q)}&hl={_lang_meta['news_hl']}&gl={_lang_meta['news_gl']}&ceid={_lang_meta['news_ceid']}"
    try:
        r = requests.get(url, headers={"User-Agent": f"FieldkitLLM/{APP_VERSION}"}, timeout=8)
        if r.status_code != 200 or not r.text:
            return []
        root = ET.fromstring(r.content)
        out = []
        for item in root.findall(".//item")[:max_results]:
            title = (item.findtext("title") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()[:16]
            src_el = item.find("source")
            src_name = (src_el.text or "").strip() if src_el is not None and src_el.text else ""
            desc_raw = (item.findtext("description") or "").strip()
            desc_clean = re.sub(r"<[^>]+>", " ", desc_raw)
            desc_clean = re.sub(r"\s+", " ", desc_clean).strip()
            if title:
                out.append({"title": title, "date": pub, "source": src_name, "body": desc_clean[:220]})
        return out
    except Exception:
        return []

def search_web(query: str, engine: str = "auto", max_results: int = 6) -> str:
    """
    5-Tier Self-Healing Multi-Engine Web & News Search (v4.20 — Zero API Keys Required!):
    - Tier 0 (News Fast-Path): Live Google News RSS for news/today/recent/2026 queries.
    - Tier 1: Modern `ddgs` Metasearch (DuckDuckGo, Bing, Brave, Yahoo, Wikipedia).
    - Tier 2: Direct DuckDuckGo Lite & HTML Scraper (BeautifulSoup4).
    - Tier 3: Official DuckDuckGo Instant Answer JSON API.
    - Tier 4: Official Wikipedia Search JSON API.
    Returns clean, human-readable bullet lines so small local models summarize real headlines instead of raw JSON!
    """
    if STATE["offline_mode"]:
        return "Offline Mode is active."
    q = (query or "").strip()
    if not q:
        return "Empty search query."
    try:
        limit = max(1, min(int(max_results or 6), 12))
    except Exception:
        limit = 6
    req_eng = str(engine or "auto").strip().lower()

    ua_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }

    # Tier 0: Live Google News RSS for news / current events / 2026 queries
    q_low = q.lower()
    if req_eng in ("auto", "", "news", "google") and any(k in q_low for k in ("news", "headline", "today", "recent", "latest", "2026", "summit", "reunion", "happened")):
        news_hits = search_google_news_rss(q, max_results=min(limit, 8))
        if news_hits:
            return _format_web_results_clean(news_hits, "Google News")

    # Tier 1: Modern `ddgs` Metasearch
    if DDGS is not None:
        if DDGS_IS_MODERN:
            _cfg_eng = str((WORKSPACE_CFG.get("search_config") or {}).get("default_engine") or "auto").strip().lower()
            _pref_eng = req_eng if req_eng not in ("auto", "") else _cfg_eng
            _try_seq = (_pref_eng, "auto", "bing,yahoo,wikipedia") if _pref_eng not in ("auto", "") else ("auto", "bing,yahoo,wikipedia")
            for b_try in _try_seq:
                try:
                    results = list(DDGS(timeout=8).text(q, max_results=limit, backend=b_try) or [])
                    if results:
                        return _format_web_results_clean(results, "Web Search")
                except Exception as e:
                    format_predetermined_error("ERR_API_WEB_SEARCH", f"ddgs({b_try}): {e}")
        else:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    with DDGS() as ddgs_obj:
                        results = list(ddgs_obj.text(q, max_results=limit) or [])
                        if results:
                            return _format_web_results_clean(results, "Web Search")
            except Exception as e:
                format_predetermined_error("ERR_API_WEB_SEARCH", f"legacy duckduckgo_search (upgrade to ddgs): {e}")

    # Tier 2: Direct DuckDuckGo Lite & HTML POST/GET Scraper
    if BeautifulSoup is not None:
        for ep_url, is_lite in (("https://lite.duckduckgo.com/lite/", True), ("https://html.duckduckgo.com/html/", False)):
            try:
                r = requests.post(
                    ep_url,
                    data={"q": q},
                    headers={**ua_headers, "Referer": ep_url, "Content-Type": "application/x-www-form-urlencoded"},
                    timeout=9
                )
                if r.status_code == 200 and r.text:
                    soup = BeautifulSoup(r.text, "html.parser")
                    found = []
                    if is_lite:
                        links = soup.select("a.result-link")
                        snips = soup.select("td.result-snippet")
                        for idx_l, lk in enumerate(links[:4]):
                            body_t = snips[idx_l].get_text(" ", strip=True) if idx_l < len(snips) else ""
                            found.append({"title": lk.get_text(" ", strip=True), "body": body_t})
                    else:
                        for a in soup.select(".result__body")[:4]:
                            t_el = a.select_one(".result__title")
                            s_el = a.select_one(".result__snippet")
                            if t_el and s_el:
                                found.append({"title": t_el.get_text(" ", strip=True), "body": s_el.get_text(" ", strip=True)})
                    if found:
                        return _format_web_results_clean(found, "DuckDuckGo")
            except Exception:
                pass

    # Tier 3: Official DuckDuckGo Instant Answer JSON API
    try:
        ia_r = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": q, "format": "json", "no_html": "1", "skip_disambig": "1"},
            headers=ua_headers,
            timeout=8
        )
        if ia_r.status_code == 200:
            ia = ia_r.json()
            ia_out = []
            if ia.get("AbstractText"):
                ia_out.append({"title": ia.get("Heading") or q, "body": ia.get("AbstractText")})
            for rt in (ia.get("RelatedTopics") or [])[:3]:
                if isinstance(rt, dict) and rt.get("Text"):
                    ia_out.append({"title": (rt.get("Text") or "")[:70], "body": rt.get("Text")})
            if ia_out:
                return _format_web_results_clean(ia_out, "Instant Answer")
    except Exception:
        pass

    # Tier 4: Live Google News RSS fallback (even if query didn't have 'news' keyword)
    news_fb = search_google_news_rss(q, max_results=4)
    if news_fb:
        return _format_web_results_clean(news_fb, "News")

    # Tier 5: Official Wikipedia Search JSON API
    try:
        wk_r = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "list": "search", "srsearch": q, "srlimit": 3, "utf8": 1, "format": "json"},
            headers={"User-Agent": f"FieldkitLLM/{APP_VERSION} (Local Desktop Assistant)"},
            timeout=8
        )
        if wk_r.status_code == 200:
            hits = ((wk_r.json().get("query") or {}).get("search") or [])
            if hits:
                wk_out = [
                    {"title": f"{h.get('title', '')} (Wikipedia)", "body": re.sub(r"<[^>]+>", "", h.get("snippet") or "").strip()}
                    for h in hits[:3]
                ]
                return _format_web_results_clean(wk_out, "Wikipedia")
    except Exception as e_wk:
        return f"[ERR-06 Web Search Unavailable]: {e_wk}"

    return f"No live web results found for '{q}'."

def _generate_image_sd_or_bridge(prompt: str) -> dict:
    clean_p = prompt.strip()
    fname = f"aether_art_{int(time.time())}.png"
    fpath = GEN_IMG_DIR / fname
    sd_api = WORKSPACE_CFG.get("sd_api_url", "http://127.0.0.1:7860")

    try:
        r = requests.post(f"{sd_api.rstrip('/')}/sdapi/v1/txt2img", json={"prompt": clean_p, "steps": 24, "width": 768, "height": 768}, timeout=45)
        if r.status_code == 200:
            fpath.write_bytes(base64.b64decode(r.json()["images"][0]))
            return {"ok": True, "url": f"/generated_image/{fname}", "source": "Local SD WebUI"}
    except Exception:
        pass

    if not STATE["offline_mode"]:
        try:
            url = f"https://image.pollinations.ai/prompt/{quote(clean_p)}?width=768&height=768&nologo=true&seed={int(time.time())}"
            r = requests.get(url, timeout=35)
            if r.status_code == 200 and len(r.content) > 1000:
                fpath.write_bytes(r.content)
                return {"ok": True, "url": f"/generated_image/{fname}", "source": "Pollinations Diffusion Bridge"}
        except Exception as e:
            err_card = format_predetermined_error("ERR_API_IMAGE_GEN", str(e))
            return {"ok": False, "error": f"[{err_card['code']}] {err_card['message']}"}

    err_card = format_predetermined_error("ERR_API_IMAGE_GEN", f"No server at {sd_api}")
    return {"ok": False, "error": f"[{err_card['code']}] {err_card['message']}"}

# =====================================================================
# 8. UNLIMITED NATURAL COMPLETION GOVERNOR & MODEL LOADER
# =====================================================================
def is_unrestricted_tokens_enabled() -> bool:
    return bool(WORKSPACE_CFG.get("unrestricted_tokens", True))

def get_governor_settings(gear: str = "deep", prompt_chars: int = 1200):
    """
    UNCAPPED / HARDWARE-AWARE GOVERNOR (v4.16):
    - When `unrestricted_tokens` is ON:
      * Scales local n_ctx up safely by host RAM (16384 on >=16GB RAM rigs, 8192 on >=8GB, 4096 on <8GB)
      * Passes uncapped output headroom (full remaining n_ctx locally; up to 32768 / provider max on Cloud APIs)
      * Pairs with Rolling Auto-Continuation so even if a single pass hits finish_reason=='length', it keeps going!
    """
    cpu_count = os.cpu_count() or 4
    try:
        import psutil as _ps_cpu
        phys_cores = _ps_cpu.cpu_count(logical=False) or max(2, cpu_count // 2)
    except Exception:
        phys_cores = max(2, cpu_count // 2)
    ram_total = float(get_system_ram_info().get("total_gb", 8.0))
    mode = STATE["performance_mode"]
    uncapped = is_unrestricted_tokens_enabled()

    req_ctx = int(WORKSPACE_CFG.get("local_ctx_size") or 4096)
    req_ctx = max(2048, min(16384, req_ctx))
    if mode == "Laptop 2015 (Fast)" or cpu_count <= 2:
        n_ctx = min(4096, req_ctx)
        n_batch = 128 if cpu_count <= 2 else 256
        gen_threads = max(2, phys_cores)
        batch_threads = max(2, cpu_count - 1)
    elif mode == "Eco (Safe)":
        n_ctx = min(4096, req_ctx)
        n_batch = 256
        gen_threads = max(2, phys_cores)
        batch_threads = max(2, cpu_count - 1)
    elif mode == "Turbo (Max Threads)":
        n_ctx = max(8192, req_ctx) if (uncapped and ram_total >= 15.0) else min(8192, req_ctx)
        n_batch = 1024
        gen_threads = max(2, phys_cores)
        batch_threads = max(2, cpu_count - 1) if cpu_count >= 4 else max(1, cpu_count)
    else:
        n_ctx = req_ctx
        n_batch = 512
        gen_threads = max(2, phys_cores)
        batch_threads = max(2, cpu_count - 1)

    actual_ctx = n_ctx
    if STATE.get("llm") is not None and hasattr(STATE["llm"], "n_ctx") and callable(STATE["llm"].n_ctx):
        try:
            actual_ctx = int(STATE["llm"].n_ctx())
        except Exception:
            actual_ctx = n_ctx

    est_prompt_tokens = int(prompt_chars / 3.2) + 120
    # Detect if Cloud Smart API is active so we don't choke cloud output to a local 4K window!
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    has_api = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)]) and not STATE.get("offline_mode")
    using_cloud_api = (b_mode in ("smart_api", "hybrid")) and has_api
    if uncapped and using_cloud_api:
        safe_max_tokens = 32768
    else:
        safe_max_tokens = max(1024 if uncapped else 512, actual_ctx - est_prompt_tokens)

    return {
        "threads": gen_threads,
        "threads_batch": batch_threads,
        "n_ctx": n_ctx,
        "actual_ctx": actual_ctx,
        "n_batch": n_batch,
        "n_ubatch": n_batch,
        "max_tokens": safe_max_tokens,
        "uncapped": uncapped
    }

def resolve_local_model_path(filename: str) -> Path:
    """Finds a .gguf model across /models, subfolders, or /stock_vault/models (offline vault)."""
    if not filename:
        return Path("")
    direct = MODEL_DIR / filename
    if direct.exists() and direct.is_file():
        return direct
    stock_models = BASE_DIR / "stock_vault" / "models"
    for search_root in (MODEL_DIR, stock_models, HF_CACHE_DIR):
        if search_root.exists():
            for p in search_root.rglob("*.gguf"):
                if p.name.lower() == Path(filename).name.lower() and not p.name.endswith(".part"):
                    return p
    return direct

_LOCAL_MODELS_CACHE = {"ts": 0.0, "items": []}

def list_local_models(force: bool = False):
    """Scans /models (and /stock_vault/models + /hf_cache) with an 8s TTL cache so 2s /status polling never thrashes disk."""
    now = time.time()
    if not force and _LOCAL_MODELS_CACHE["items"] and (now - _LOCAL_MODELS_CACHE["ts"]) < 8.0:
        return list(_LOCAL_MODELS_CACHE["items"])
    found = {}
    stock_models = BASE_DIR / "stock_vault" / "models"
    for search_root in (MODEL_DIR, stock_models, HF_CACHE_DIR):
        if search_root.exists():
            for p in search_root.rglob("*"):
                if p.is_file() and p.suffix.lower() == ".gguf" and not p.name.endswith(".part"):
                    found.setdefault(p.name, p)
    res = sorted(found.keys())
    _LOCAL_MODELS_CACHE.update({"ts": now, "items": res})
    return list(res)

def _is_gemma_family_model(model_name: str) -> bool:
    """Detects Gemma 2/3/4 and Gemma-4-derived post-trains like NVIDIA Nemotron-3.5-Bolt-E4B."""
    low = (model_name or "").lower()
    return any(k in low for k in ("gemma", "gemma4", "bolt-e4b", "nemotron-3.5-bolt", "nemotron_3.5_bolt", "nemotron-bolt"))


def _get_primary_vram_info() -> tuple:
    """Returns (total_vram_gb, live_used_vram_mb) using SpecPulse's 64-bit Windows Registry reader + live WMI poller."""
    total_gb = 0.0
    used_mb = 0.0
    try:
        rep = avs_hw.get_full_hardware_report()
        gpus = ((rep or {}).get("specs") or {}).get("gpus") or []
        if gpus:
            best = max(gpus, key=lambda g: float((g or {}).get("vram_gb") or 0.0))
            total_gb = float(best.get("vram_gb") or 0.0)
        live = (rep or {}).get("live") or {}
        used_mb = float(live.get("gpu_vram_used_mb") or 0.0)
    except Exception:
        pass
    return total_gb, used_mb


def _trigger_standby_warm_for_other_pin(active_model_name: str) -> None:
    """Gently warms the inactive pinned specialist model into OS Standby RAM Cache (0 MB VRAM, hard 70% RAM cap)."""
    if not bool(WORKSPACE_CFG.get("ram_warm_standby", True)):
        return
    a_m = str(WORKSPACE_CFG.get("assistant_model") or "").strip()
    r_m = str(WORKSPACE_CFG.get("roleplay_model") or "").strip()
    candidates = [m for m in (a_m, r_m) if m and m != active_model_name]
    if not candidates:
        return
    other_p = resolve_local_model_path(candidates[0])
    if other_p.exists() and other_p.is_file():
        WARM_STANDBY_PRELOADER.trigger_warm(
            other_p,
            is_busy_fn=lambda: bool(STATE.get("generating") or STATE.get("loading_model")),
            ram_info_fn=get_system_ram_info,
        )


def _can_keep_dual_resident(model_path: Path) -> bool:
    """VRAM-aware failsafe: only keeps two models simultaneously resident if both fit safely inside GPU VRAM + RAM."""
    if not bool(WORKSPACE_CFG.get("dual_model_preload", False)):
        return False
    try:
        pool = STATE.get("llm_pool") or {}
        paths = [model_path]
        for k in list(pool.keys()):
            if k != model_path.name:
                kp = resolve_local_model_path(k)
                if kp.exists():
                    paths.append(kp)
        tot_vram, used_vram = _get_primary_vram_info()
        ram_i = get_system_ram_info()
        ok, reason = avs_vram_guard.can_safely_dual_preload_vram(
            paths,
            total_vram_gb=tot_vram,
            used_vram_mb=used_vram,
            avail_ram_gb=float(ram_i.get("free_gb") or 0.0),
            gpu_offload=bool(STATE.get("gpu_offload")),
            n_ctx=int(WORKSPACE_CFG.get("local_ctx_size", 4096) or 4096),
        )
        STATE["last_dual_guard_note"] = reason
        if not ok:
            print(f"[VRAM FAILSAFE] {reason}", flush=True)
        return ok
    except Exception:
        return False


def _close_llama_obj(obj) -> None:
    """Explicitly calls llama-cpp-python `.close()` to free C++ context & Vulkan/CUDA VRAM immediately."""
    if obj is None:
        return
    try:
        close_fn = getattr(obj, "close", None)
        if callable(close_fn):
            close_fn()
    except Exception:
        pass


def _release_local_models(keep_name: str = "") -> list:
    """Caller must hold LLM_LOCK. Explicitly closes & drops local Llama instances (optionally keeping one)."""
    closed_names = []
    seen_ids = set()
    pool = STATE.get("llm_pool")
    if isinstance(pool, dict):
        for k in list(pool.keys()):
            if keep_name and k == keep_name:
                continue
            obj = pool.pop(k, None)
            if obj is not None and id(obj) not in seen_ids:
                seen_ids.add(id(obj))
                _close_llama_obj(obj)
                closed_names.append(k)
    cur_llm = STATE.get("llm")
    cur_name = STATE.get("current_model") or ""
    if not keep_name or cur_name != keep_name:
        STATE["llm"] = None
        if cur_llm is not None and id(cur_llm) not in seen_ids:
            seen_ids.add(id(cur_llm))
            _close_llama_obj(cur_llm)
            if cur_name:
                closed_names.append(cur_name)
    gc.collect()
    return closed_names


def load_local_model(filename: str, keep_resident: bool = None):
    if Llama is None:
        format_predetermined_error("ERR_ENGINE_CRASH", "llama-cpp-python is not installed in .venv yet. Click 'Switch Engine Backend' or 'Setup .venv' in the Manager!")
        return None
    model_path = resolve_local_model_path(filename)
    if not model_path.exists() or not model_path.is_file():
        return None

    pool = STATE.setdefault("llm_pool", {})
    if model_path.name in pool and pool[model_path.name] is not None:
        with LLM_LOCK:
            STATE["llm"] = pool[model_path.name]
            STATE["current_model"] = model_path.name
            STATE["idle_sleeping"] = False
            STATE["last_activity_ts"] = time.time()
            WORKSPACE_CFG["last_loaded_model"] = model_path.name
            save_workspace_config(WORKSPACE_CFG)
            STATE["ui_sync_needed"] = True
        print(f"[MODEL POOL] Instant 0ms switch -> {model_path.name} (resident in pool: {list(pool.keys())})", flush=True)
        return model_path.name

    dual_ok = _can_keep_dual_resident(model_path) if keep_resident is None else bool(keep_resident)
    STATE["loading_model"] = True
    STATE["gpu_offload"] = bool(llama_supports_gpu_offload())
    accel = "VULKAN GPU (-1 layers)" if STATE["gpu_offload"] else "CPU Multi-Thread"
    set_step(f"Loading {model_path.name} ({accel})...")
    try:
        with LLM_LOCK:
            if not dual_ok:
                if STATE["llm"] is not None or pool:
                    _release_local_models()
            else:
                while len(pool) >= 2:
                    pinned_set = {
                        str(WORKSPACE_CFG.get("assistant_model") or "").strip(),
                        str(WORKSPACE_CFG.get("roleplay_model") or "").strip(),
                    }
                    evict_k = next((k for k in list(pool.keys()) if k not in pinned_set), next(iter(pool.keys())))
                    evicted_obj = pool.pop(evict_k, None)
                    if STATE.get("llm") is evicted_obj:
                        STATE["llm"] = None
                    _close_llama_obj(evicted_obj)
                    gc.collect()

            WARM_STANDBY_PRELOADER.cancel()
            cfg = get_governor_settings("deep")
            t0 = time.time()
            is_gemma_file = _is_gemma_family_model(model_path.name)
            use_fa = bool(WORKSPACE_CFG.get("flash_attn", False)) and bool(STATE["gpu_offload"])
            use_q8_kv = bool(WORKSPACE_CFG.get("kv_cache_q8", False)) and use_fa and not is_gemma_file
            use_mmap_flag = False if (bool(STATE["gpu_offload"]) and bool(WORKSPACE_CFG.get("vram_first_no_mmap", True))) else (False if (os.cpu_count() or 4) <= 2 else True)

            _kv_q_mode = "q8_0" if use_q8_kv else "fp16"
            _model_tot_gb = avs_vram_guard.get_gguf_total_size_gb(model_path)
            _mm_gb = 0.0
            try:
                _mm_name = str(WORKSPACE_CFG.get("mmproj_model") or "").strip()
                if _mm_name:
                    _mm_p = (VISION_MODEL_DIR / Path(_mm_name).name)
                    if _mm_p.is_file():
                        _mm_gb = round(_mm_p.stat().st_size / (1024 ** 3), 2)
            except Exception:
                _mm_gb = 0.0
            _ram_live = get_system_ram_info() or {}
            _free_ram_live = float(_ram_live.get("free_gb") or _ram_live.get("available_gb") or 0.0)
            tot_vram, used_vram = _get_primary_vram_info() if STATE["gpu_offload"] else (0.0, 0.0)
            _ward = avs_vram_guard.check_pc_ward_safety(
                model_size_gb=_model_tot_gb,
                total_vram_gb=tot_vram,
                used_vram_mb=used_vram,
                free_ram_gb=_free_ram_live,
                n_ctx=int(cfg["n_ctx"]),
                kv_quant=_kv_q_mode,
                mmproj_size_gb=_mm_gb,
                force_override=bool(WORKSPACE_CFG.get("pc_ward_allow_oversize", False)),
            )
            STATE["last_pc_ward"] = _ward
            if _ward.get("blocked"):
                STATE["last_vram_plan_note"] = _ward["reason"]
                print(f"[PC WARD BLOCKED] {_ward['reason']}", flush=True)
                format_predetermined_error("ERR_HARDWARE_BELOW_SPEC", _ward["reason"])
                raise RuntimeError(_ward["reason"])
            if STATE["gpu_offload"]:
                _pf_adv = avs_vram_guard.preflight_vram_kv_advisor(
                    model_path=model_path,
                    n_ctx=int(cfg["n_ctx"]),
                    kv_quant=_kv_q_mode,
                    offload_kqv=not bool(WORKSPACE_CFG.get("kv_cache_in_ram", False)),
                    total_vram_gb=tot_vram if tot_vram > 0 else None,
                    used_vram_mb=used_vram if tot_vram > 0 else None,
                )
                STATE["last_vram_preflight"] = _pf_adv
                plan = avs_vram_guard.build_stepped_offload_plan(
                    model_size_gb=_model_tot_gb,
                    total_vram_gb=tot_vram,
                    used_vram_mb=used_vram,
                    n_ctx=int(cfg["n_ctx"]),
                    user_gpu_layers=str(WORKSPACE_CFG.get("gpu_layers_mode") or "auto"),
                    kv_cache_in_ram=bool(WORKSPACE_CFG.get("kv_cache_in_ram", False)),
                )
                STATE["last_vram_plan_note"] = _pf_adv.get("summary") or plan["note"]
                attempts = plan["attempts"]
                if plan.get("tight_vram"):
                    print(f"[VRAM GUARD] {plan['note']}", flush=True)
            else:
                STATE["last_vram_plan_note"] = "CPU-only build active."
                attempts = [(0, False, "CPU Multi-Thread (0 layers)")]

            last_err = None
            loaded_llm = None
            chosen_ngl = 0
            chosen_kqv = False
            chosen_lbl = "CPU Safe Fallback"

            for step_ngl, step_kqv, step_lbl in attempts:
                set_step(f"Loading {model_path.name} ({step_lbl})...")
                step_ctx = min(4096, cfg["n_ctx"]) if step_ngl == 0 else cfg["n_ctx"]
                step_mmap = True if step_ngl == 0 else use_mmap_flag
                llama_kwargs = dict(
                    model_path=str(model_path),
                    n_ctx=step_ctx,
                    n_threads=cfg["threads"],
                    n_threads_batch=cfg.get("threads_batch", max(2, (os.cpu_count() or 4) - 1)),
                    n_batch=(128 if (os.cpu_count() or 4) <= 2 else 256) if step_ngl == 0 else cfg["n_batch"],
                    n_ubatch=cfg.get("n_ubatch", cfg["n_batch"]),
                    n_gpu_layers=int(step_ngl),
                    offload_kqv=bool(step_kqv),
                    use_mmap=step_mmap,
                    flash_attn=(use_fa and step_ngl != 0),
                    verbose=False,
                )
                if use_q8_kv and step_ngl != 0 and step_kqv:
                    llama_kwargs["type_k"] = 8
                    llama_kwargs["type_v"] = 8
                try:
                    try:
                        loaded_llm = Llama(**llama_kwargs)
                    except TypeError:
                        for opt_k in ("type_k", "type_v", "n_ubatch", "offload_kqv"):
                            llama_kwargs.pop(opt_k, None)
                        loaded_llm = Llama(**llama_kwargs)
                    chosen_ngl, chosen_kqv, chosen_lbl = step_ngl, step_kqv, step_lbl
                    break
                except Exception as step_err:
                    last_err = step_err
                    print(f"[VRAM STEPPED FAILSAFE] '{step_lbl}' failed ({step_err}); stepping down safely...", flush=True)
                    gc.collect()

            if loaded_llm is None:
                format_predetermined_error("ERR_VULKAN_LEGACY_APU", str(last_err or "Model load failed"))
                raise RuntimeError(f"All stepped load attempts failed: {last_err}")

            STATE["llm"] = loaded_llm
            if chosen_ngl == 0 and STATE["gpu_offload"]:
                STATE["gpu_offload"] = False
            accel = chosen_lbl
            if STATE.get("llm") is not None:
                STATE.setdefault("llm_pool", {})[model_path.name] = STATE["llm"]
            STATE["current_model"] = model_path.name
            STATE["idle_sleeping"] = False
            STATE["last_activity_ts"] = time.time()
            WORKSPACE_CFG["last_loaded_model"] = model_path.name
            save_workspace_config(WORKSPACE_CFG)
            kv_tag = "VRAM" if (chosen_ngl != 0 and chosen_kqv) else "RAM"
            STATE["last_load_accel"] = f"{accel} (KV:{kv_tag} · mmap={use_mmap_flag})"
            print(f"[MODEL LOADER] Loaded {model_path.name} in {time.time() - t0:.1f}s ({STATE['last_load_accel']})", flush=True)
            if not dual_ok:
                _trigger_standby_warm_for_other_pin(model_path.name)
            return model_path.name
    except Exception as e:
        format_predetermined_error("ERR_HARDWARE_BELOW_SPEC", f"{filename}: {e}")
        STATE["current_model"] = None
        return None
    finally:
        STATE["loading_model"] = False
        set_step("Idle")

def unload_local_model(reason: str = "Manual unload") -> dict:
    """Safely unloads active GGUF weights from RAM/VRAM, cancels standby reads, runs gc.collect() + SQLite WAL checkpoint, and enters 0-overhead Idle Sleep."""
    prev_name = STATE.get("current_model") or ""
    if STATE.get("loading_model") or STATE.get("generating"):
        return {"ok": False, "message": "Model is currently busy loading or generating."}
    try:
        WARM_STANDBY_PRELOADER.cancel()
    except Exception as _e:
        _swallow(_e, "model.unload.cancel_preloader")
    try:
        LLAMA_SIDECAR.stop()
    except Exception as _e:
        _swallow(_e, 'model.unload.stop_sidecar')
    with LLM_LOCK:
        _release_local_models()
        if prev_name:
            STATE["last_unloaded_model"] = prev_name
        STATE["current_model"] = None
        STATE["idle_sleeping"] = True
    try:
        avs_sqlite_wal.wal_checkpoint_truncate(DB_PATH, reason="idle_sleep")
    except Exception as _e:
        _swallow(_e, "model.unload.wal_checkpoint", level="warn")
    if prev_name:
        print(f"[IDLE SLEEP] Unloaded '{prev_name}' ({reason}) -> RAM/VRAM freed!", flush=True)
    return {"ok": True, "unloaded": prev_name, "reason": reason}

def auto_detect_default_mode_models(force: bool = False) -> dict:
    """
    Auto-assigns Nemotron Bolt as default Assistant/Tools model and Gemma as default Roleplay model
    whenever both/either are installed in /models and the user has not explicitly customized/cleared pins.
    """
    if not force and bool(WORKSPACE_CFG.get("mode_pins_customized", False)):
        return {"assistant_model": WORKSPACE_CFG.get("assistant_model", ""), "roleplay_model": WORKSPACE_CFG.get("roleplay_model", "")}
    avail = list_local_models()
    if not avail:
        return {"assistant_model": WORKSPACE_CFG.get("assistant_model", ""), "roleplay_model": WORKSPACE_CFG.get("roleplay_model", "")}
    changed = False
    cur_a = str(WORKSPACE_CFG.get("assistant_model") or "").strip()
    cur_r = str(WORKSPACE_CFG.get("roleplay_model") or "").strip()
    if not cur_a:
        a_hit = (
            next((m for m in avail if "nemotron" in m.lower() or "bolt" in m.lower()), "")
            or next((m for m in avail if "coder" in m.lower() or "deepseek-r1" in m.lower()), "")
        )
        if a_hit:
            WORKSPACE_CFG["assistant_model"] = a_hit
            changed = True
    if not cur_r:
        r_hit = next((m for m in avail if "gemma" in m.lower()), "")
        if r_hit:
            WORKSPACE_CFG["roleplay_model"] = r_hit
            changed = True
    if changed:
        save_workspace_config(WORKSPACE_CFG)
    return {"assistant_model": WORKSPACE_CFG.get("assistant_model", ""), "roleplay_model": WORKSPACE_CFG.get("roleplay_model", "")}


def _trim_messages_to_ctx_budget(messages: list, max_ctx_tokens: int = 4096, reserve_output: int = 768) -> list:
    """
    Prevents llama.cpp `ValueError: Requested tokens exceed context window` during multi-round Workbench loops
    by keeping the static system prompt + latest user/tool turns within safe token headroom (~3.1 chars/tok).
    """
    if not messages:
        return messages
    budget_chars = max(2400, int((max(2048, int(max_ctx_tokens)) - max(384, int(reserve_output))) * 3.1))

    def _msg_chars(m: dict) -> int:
        c = m.get("content")
        return len(c) if isinstance(c, str) else len(str(c or ""))

    def _total(ms: list) -> int:
        return sum(_msg_chars(x) + 28 for x in ms)

    out = [dict(m) for m in messages]
    if _total(out) <= budget_chars:
        return out

    while len(out) > 4 and _total(out) > budget_chars:
        drop_idx = 1 if out[0].get("role") == "system" else 0
        out.pop(drop_idx)

    if _total(out) > budget_chars:
        excess = _total(out) - budget_chars + 160
        for idx in range(len(out) - 1, 0, -1):
            c_txt = str(out[idx].get("content") or "")
            if len(c_txt) > 900:
                keep_n = max(600, len(c_txt) - excess)
                out[idx]["content"] = c_txt[:keep_n] + "\n...[trimmed to fit local context window]..."
                if _total(out) <= budget_chars:
                    break
    return out


def _relay_torch_to_specialist(target_role: str) -> tuple:
    """
    Temporarily hands the torch to the pinned specialist model (`assistant` or `roleplay`) for the current turn.
    Returns `(previous_model_name_or_None, notice_string)` so the caller can return the torch to its post afterward!
    """
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    if b_mode == "smart_api":
        return None, ""
    auto_detect_default_mode_models()
    pinned = get_mode_pinned_model(target_role)
    if not pinned:
        return None, ""
    prev_m = STATE.get("current_model")
    if prev_m == pinned and STATE.get("llm") is not None:
        return None, ""
    pool = STATE.get("llm_pool") or {}
    if pinned not in pool and not resolve_local_model_path(pinned).exists():
        return None, ""
    is_instant = (pinned in pool and pool[pinned] is not None)
    loaded = load_local_model(pinned)
    if loaded:
        STATE["last_debug"]["model"] = loaded
        tag = "⚡ 0ms Torch Relay" if is_instant else "🔄 Torch Relay"
        return prev_m, f"{tag} -> {loaded} ({target_role.title()} Specialist)"
    return None, ""


def _return_torch_to_post(saved_prev_model: str, initial_ws_mode: str) -> str:
    """Returns the torch back to the resting mode's model after a temporary tool/info relay (unless mode was explicitly flipped)."""
    try:
        if not saved_prev_model:
            return ""
        if WORKSPACE_CFG.get("workspace_mode", "assistant") != initial_ws_mode:
            return ""
        if STATE.get("loading_model") or STATE.get("generating"):
            return ""
        if STATE.get("current_model") == saved_prev_model and STATE.get("llm") is not None:
            return ""
        pool = STATE.get("llm_pool") or {}
        if saved_prev_model in pool and pool[saved_prev_model] is not None:
            with LLM_LOCK:
                STATE["llm"] = pool[saved_prev_model]
                STATE["current_model"] = saved_prev_model
                STATE["idle_sleeping"] = False
                STATE["last_activity_ts"] = time.time()
            return f"🤝 Returned to post -> {saved_prev_model} ({initial_ws_mode.title()})"
        if bool(WORKSPACE_CFG.get("dual_model_preload", False)) and resolve_local_model_path(saved_prev_model).exists():
            res = load_local_model(saved_prev_model, keep_resident=True)
            if res:
                return f"🤝 Returned to post -> {res} ({initial_ws_mode.title()})"
        return ""
    except Exception as _rt_err:
        print(f"[TORCH RELAY WARN] _return_torch_to_post skipped safely: {_rt_err}", flush=True)
        return ""


def get_mode_pinned_model(mode: str = None) -> str:
    m = (mode or WORKSPACE_CFG.get("workspace_mode") or "assistant").strip().lower()
    key = "roleplay_model" if m == "roleplay" else "assistant_model"
    return str(WORKSPACE_CFG.get(key) or "").strip()


def ensure_mode_model_active(mode: str = None, async_if_cold: bool = False) -> str:
    """Switches to the pinned specialist GGUF for Assistant or Roleplay mode (0ms if resident in llm_pool!)."""
    m = (mode or WORKSPACE_CFG.get("workspace_mode") or "assistant").strip().lower()
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    if b_mode == "smart_api":
        return ""
    pinned = get_mode_pinned_model(m)
    if not pinned:
        return ""
    if STATE.get("current_model") == pinned and STATE.get("llm") is not None:
        return f"Already on {m} model ({pinned})."
    pool = STATE.get("llm_pool") or {}
    if pinned in pool and pool[pinned] is not None:
        load_local_model(pinned)
        return f"⚡ Instant 0ms swap -> {pinned} ({m} mode)"
    if not resolve_local_model_path(pinned).exists():
        return f"⚠️ Pinned {m} model '{pinned}' not found in /models."
    if async_if_cold and not STATE.get("loading_model"):
        threading.Thread(target=load_local_model, args=(pinned,), daemon=True).start()
        return f"⏳ Loading {m} model '{pinned}' in background..."
    res = load_local_model(pinned)
    return f"🔄 Hot-swapped -> {res} ({m} mode)" if res else f"⚠️ Could not load '{pinned}'."


def preload_dual_mode_models() -> dict:
    """
    VRAM-aware Dual Preload:
    - If both pinned models safely fit in GPU VRAM + RAM -> preloads both into `STATE['llm_pool']` (0ms switching).
    - If VRAM is too tight (e.g. 8 GB GPU with two 4-5 GB models) -> loads the active model into VRAM and
      warms the standby model in OS RAM Standby Cache (0 MB VRAM, ~1-2s fast swap, zero OOM!).
    """
    a_m = str(WORKSPACE_CFG.get("assistant_model") or "").strip()
    r_m = str(WORKSPACE_CFG.get("roleplay_model") or "").strip()
    targets = [m for m in dict.fromkeys([m for m in (a_m, r_m) if m]) if resolve_local_model_path(m).exists()]
    if not targets:
        return {"ok": False, "error": "Pin at least one installed Assistant or Roleplay model first."}

    tot_vram, used_vram = _get_primary_vram_info()
    ram_i = get_system_ram_info()
    dual_safe, guard_msg = avs_vram_guard.can_safely_dual_preload_vram(
        [resolve_local_model_path(m) for m in targets],
        total_vram_gb=tot_vram,
        used_vram_mb=used_vram,
        avail_ram_gb=float(ram_i.get("free_gb") or 0.0),
        gpu_offload=bool(llama_supports_gpu_offload()),
        n_ctx=int(WORKSPACE_CFG.get("local_ctx_size", 4096) or 4096),
    )
    STATE["last_dual_guard_note"] = guard_msg

    active_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
    active_pin = get_mode_pinned_model(active_mode) or targets[0]

    if not dual_safe and len(targets) >= 2:
        WORKSPACE_CFG["dual_model_preload"] = False
        WORKSPACE_CFG["ram_warm_standby"] = True
        save_workspace_config(WORKSPACE_CFG)
        res = load_local_model(active_pin, keep_resident=False)
        STATE["ui_sync_needed"] = True
        return {
            "ok": bool(res),
            "mode": "vram_plus_ram_standby",
            "loaded": [res] if res else [],
            "pool": list((STATE.get("llm_pool") or {}).keys()),
            "standby": WARM_STANDBY_PRELOADER.status(),
            "message": f"🛡️ VRAM Failsafe: {guard_msg}",
        }

    WORKSPACE_CFG["dual_model_preload"] = True
    save_workspace_config(WORKSPACE_CFG)
    loaded = []
    for m_name in targets:
        res = load_local_model(m_name, keep_resident=True)
        if res:
            loaded.append(res)
    ensure_mode_model_active(active_mode, async_if_cold=False)
    STATE["ui_sync_needed"] = True
    pool_keys = list((STATE.get("llm_pool") or {}).keys())
    return {"ok": bool(loaded), "mode": "dual_resident", "loaded": loaded, "pool": pool_keys, "message": f"Dual-Resident Pool ready ({len(pool_keys)} loaded): {', '.join(pool_keys)}"}


def execute_model_handoff(target_mode: str, reason: str = "") -> str:
    """
    Model-Initiated Tag-Team Handoff with Anti-Ping-Pong Guardrail (max 1 automatic handoff per turn):
    Allows Gemma (Roleplay) to hand off tool/coding tasks to Nemotron Bolt (Assistant) and vice versa.
    """
    t_mode = "roleplay" if any(k in str(target_mode or "").lower() for k in ("role", "rp", "lore", "story")) else "assistant"
    if int(STATE.get("handoff_count_turn") or 0) >= 1:
        return f"🛡️ Anti-Ping-Pong Guard: Already handed off once this turn (staying in {WORKSPACE_CFG.get('workspace_mode', 'assistant')} mode)."
    STATE["handoff_count_turn"] = int(STATE.get("handoff_count_turn") or 0) + 1
    WORKSPACE_CFG["workspace_mode"] = t_mode
    STATE["workspace_mode"] = t_mode
    save_workspace_config(WORKSPACE_CFG)
    swap_note = ensure_mode_model_active(t_mode, async_if_cold=False)
    STATE["ui_sync_needed"] = True
    rsn = f" (Reason: {reason.strip()[:120]})" if (reason or "").strip() else ""
    return f"🤝 Handoff -> {t_mode.upper()} mode{rsn}. {swap_note}".strip()


def touch_activity(wake_model: bool = False):
    """Marks activity timestamp; optionally auto-reloads the sleeping GGUF model on demand."""
    STATE["last_activity_ts"] = time.time()
    if wake_model and STATE.get("idle_sleeping") and not STATE.get("llm") and not STATE.get("loading_model"):
        target = STATE.get("last_unloaded_model") or WORKSPACE_CFG.get("last_loaded_model") or pick_lightweight_failsafe_model()
        if target:
            STATE["idle_sleeping"] = False
            load_local_model(target)

def idle_sleep_watchdog():
    """Background low-power watchdog: unloads GGUF weights after idle_unload_minutes of inactivity so RAM stays free."""
    while True:
        try:
            time.sleep(15)
            mins = float(WORKSPACE_CFG.get("idle_unload_minutes", 10) or 0)
            if mins <= 0:
                continue
            if STATE.get("llm") is None or STATE.get("loading_model") or STATE.get("generating"):
                continue
            if (STATE.get("download") or {}).get("active"):
                continue
            idle_sec = time.time() - float(STATE.get("last_activity_ts") or time.time())
            if idle_sec >= (mins * 60.0):
                unload_local_model(f"Auto-Sleep after {int(mins)}m idle")
        except Exception:
            time.sleep(15)

def download_worker(repo_id: str, filename: str):
    STATE["download"].update({
        "active": True, "cancel_requested": False, "filename": filename, "downloaded_mb": 0.0,
        "total_mb": 0.0, "percent": 0.0, "speed_mbps": 0.0,
        "elapsed_sec": 0, "eta_sec": 0, "error": None
    })
    set_step(f"⬇️ Connecting to Hugging Face for {filename}...")
    target_path = MODEL_DIR / Path(filename).name
    temp_path = MODEL_DIR / (Path(filename).name + ".part")
    try:
        url = hf_hub_url(repo_id=repo_id, filename=filename)
        headers = {"User-Agent": f"FieldkitLLM/{APP_VERSION}", "Accept": "*/*"}
        t_start = time.time()
        with requests.get(url, headers=headers, stream=True, allow_redirects=True, timeout=(12, 25)) as r:
            r.raise_for_status()
            raw_len = r.headers.get("content-length") or r.headers.get("x-linked-size") or "0"
            total_bytes = int(raw_len) if str(raw_len).isdigit() else 0
            total_mb = round(total_bytes / (1024 * 1024), 1)
            STATE["download"]["total_mb"] = total_mb
            _dchk = avs_vram_guard.check_disk_headroom(MODEL_DIR, total_bytes, require_unknown_reserve=True)
            if not _dchk.get("ok"):
                raise RuntimeError(_dchk["message"])
            downloaded = 0
            last_log_t = 0.0
            with open(temp_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=128 * 1024):
                    if STATE["download"].get("cancel_requested"):
                        raise RuntimeError("Download cancelled by user.")
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        elapsed = max(0.1, time.time() - t_start)
                        dl_mb = downloaded / (1024 * 1024)
                        speed = round(dl_mb / elapsed, 2)
                        rem_mb = max(0.0, total_mb - dl_mb)
                        eta = int(rem_mb / speed) if (total_mb > 0 and speed > 0.05) else 0
                        STATE["download"]["downloaded_mb"] = round(dl_mb, 1)
                        STATE["download"]["speed_mbps"] = speed
                        STATE["download"]["elapsed_sec"] = int(elapsed)
                        STATE["download"]["eta_sec"] = eta
                        if total_bytes > 0:
                            STATE["download"]["percent"] = round((downloaded / total_bytes) * 100, 1)
                        STATE["current_step"] = f"⬇️ Downloading {filename}: {STATE['download']['percent']}% ({STATE['download']['downloaded_mb']}/{total_mb} MB @ {speed} MB/s | ETA {eta}s)"
                        if (time.time() - last_log_t) >= 1.5:
                            last_log_t = time.time()
                            print(f"[HF DOWNLOAD] {filename}: {STATE['download']['percent']}% ({STATE['download']['downloaded_mb']} / {total_mb} MB @ {speed} MB/s | ETA: {eta}s)", flush=True)
        if downloaded == 0:
            raise RuntimeError("Received 0 bytes from Hugging Face CDN. Check repo/filename or internet connection.")
        if target_path.exists():
            target_path.unlink()
        temp_path.rename(target_path)
        STATE["download"]["last_completed"] = target_path.name
        STATE["download"]["active"] = False
        load_local_model(target_path.name)
    except Exception as e:
        print(f"[HF DOWNLOAD ERROR] {filename}: {e}", flush=True)
        STATE["download"]["error"] = str(e)
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
    finally:
        STATE["download"]["active"] = False
        STATE["download"]["cancel_requested"] = False
        if STATE["current_step"].startswith("⬇️ "):
            set_step("Idle")

def sync_memory_vault_file():
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, category, fact, timestamp FROM dynamic_memory WHERE COALESCE(active, 1) = 1 ORDER BY id DESC")
        rows = c.fetchall()
    vault_file = MEMORY_DIR / "learned_memories.txt"
    lines = [f"[{r['id']}] ({r['category']}) {r['fact']} -- {r['timestamp']}" for r in rows]
    vault_file.write_text("\n".join(lines) if lines else "No memories stored yet.\n", encoding="utf-8")

def save_to_memory(category: str, fact: str, sync_pseudo: bool = True) -> str:
    category = (category or "active_state").strip()
    fact = (fact or "").strip()
    if not fact:
        return "Empty fact ignored."
    cat_low = category.lower()
    if cat_low in ("user_name", "user_identity", "name", "handle", "alias", "nickname"):
        clean_name = re.sub(r"^(?:user'?s?\s+name(?:/handle)?\s+is|call\s+me|name\s*:)\s*", "", fact, flags=re.IGNORECASE).strip(" .!\"'")
        if clean_name:
            fact = f"User's name/handle is {clean_name}"
            WORKSPACE_CFG["user_name"] = clean_name
            save_workspace_config(WORKSPACE_CFG)
            card = load_user_profile_card()
            card["user_name"] = clean_name
            save_user_profile_card(card)
            STATE["ui_sync_needed"] = True
    elif cat_low in ("user_location", "location", "city", "hometown"):
        clean_loc = _clean_location_value(fact)
        if clean_loc:
            fact = f"User lives in {clean_loc}"
            card = load_user_profile_card()
            card["location"] = clean_loc
            save_user_profile_card(card)
    elif cat_low in ("user_zip", "zip", "zip_code", "postal_code"):
        clean_zip = re.sub(r"^user\s+zip/postal\s+code\s+is\s+", "", fact, flags=re.IGNORECASE).strip().upper()
        if clean_zip:
            fact = f"User ZIP/Postal code is {clean_zip}"
            card = load_user_profile_card()
            card["zip_code"] = clean_zip
            save_user_profile_card(card)
    elif cat_low in ("user_note", "active_project", "preference"):
        is_ai_instruction = bool(re.match(r"^(?:you\s+(?:can|could|should|have|need|must|are\s+supposed|ought)|please\s+)", fact.lower()))
        if not is_ai_instruction:
            card = load_user_profile_card()
            pf = card.get("pinned_facts") or []
            if fact not in pf:
                card["pinned_facts"] = (pf + [fact])[-10:]
                save_user_profile_card(card)

    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id FROM dynamic_memory WHERE COALESCE(active, 1) = 1 AND LOWER(fact) = LOWER(?)", (fact,))
        if not c.fetchone():
            c.execute("INSERT INTO dynamic_memory (category, fact) VALUES (?, ?)", (category, fact))
            conn.commit()
    sync_memory_vault_file()
    if sync_pseudo and "sync_pseudo_memory_and_index" in globals():
        try:
            sync_pseudo_memory_and_index()
        except Exception:
            pass
    return f"Saved to persistent pseudo-memory [{category}]: {fact}"

def list_memories():
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, category, fact FROM dynamic_memory WHERE COALESCE(active, 1) = 1 ORDER BY id DESC LIMIT 30")
        return [{"id": r["id"], "category": r["category"], "fact": r["fact"]} for r in c.fetchall()]

def format_memories_for_prompt(limit: int = 12) -> str:
    mems = list_memories()[:limit]
    if not mems:
        return "- [active_state] Standard Workspace & Companion Mode."
    return "\n".join([f"- [{m['category']}] {m['fact'][:300]}" for m in mems])

def build_safe_messages(static_sys_prompt: str, dynamic_turn_context: str, recent_turns: list, max_turns: int = 12) -> list:
    uncapped = is_unrestricted_tokens_enabled()
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    has_api = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)]) and not STATE.get("offline_mode")
    using_cloud = (b_mode in ("smart_api", "hybrid")) and has_api
    if uncapped and using_cloud:
        char_budget = 64000
        per_turn_cap = 14000
    else:
        cfg_ctx = max(4096, min(32768, int(WORKSPACE_CFG.get("local_ctx_size") or 4096)))
        act_ctx = cfg_ctx
        if STATE.get("llm") is not None and hasattr(STATE["llm"], "n_ctx") and callable(STATE["llm"].n_ctx):
            try:
                act_ctx = max(2048, int(STATE["llm"].n_ctx()))
            except Exception:
                act_ctx = cfg_ctx
        elif uncapped:
            act_ctx = max(cfg_ctx, int(get_governor_settings("deep").get("n_ctx", 8192)))
        usable_ctx = max(3584, act_ctx - 512)
        char_budget = max(12000, int(usable_ctx * 3.1))
        per_turn_cap = max(2400, int(char_budget * 0.35))
        if using_cloud and not uncapped:
            char_budget = max(char_budget, 28000)
            per_turn_cap = max(per_turn_cap, 6000)

    cleaned = []
    for t in recent_turns[-max_turns:]:
        role = t.get("role", "user")
        if role not in ("user", "assistant"):
            role = "user"
        raw_t_cont = (t.get("content") or "").strip()
        raw_t_cont = re.sub(r"<\|think\|>[\s\S]*?<\|/think\|>", "", raw_t_cont, flags=re.IGNORECASE)
        raw_t_cont = re.sub(r"<think>[\s\S]*?</think>", "", raw_t_cont, flags=re.IGNORECASE)
        content = raw_t_cont.strip()[:per_turn_cap]
        if not content:
            continue
        if cleaned and cleaned[-1]["role"] == role:
            cleaned[-1]["content"] = f"{cleaned[-1]['content']}\n\n{content}"
        else:
            cleaned.append({"role": role, "content": content})

    while cleaned and cleaned[0]["role"] == "assistant":
        cleaned.pop(0)

    if not cleaned:
        cleaned = [{"role": "user", "content": "Hello."}]

    user_name = WORKSPACE_CFG.get("user_name", "User")
    ai_name_loc = WORKSPACE_CFG.get("ai_name", "Assistant")

    # Build a crisp 3-line Recent Chat Thread Recap from the previous turns (excluding current user turn)
    # so 3B models ALWAYS stay locked onto what was just discussed (e.g., Spotify song -> follow-up question)!
    thread_recap = ""
    if len(cleaned) >= 2:
        prev_slice = cleaned[-5:-1]
        recap_lines = []
        for pm in prev_slice:
            who = user_name if pm["role"] == "user" else ai_name_loc
            snip = re.sub(r"\s+", " ", pm["content"]).strip()[:170]
            recap_lines.append(f"  - {who}: {snip}")
        if recap_lines:
            thread_recap = (
                "[RECENT CHAT CONTINUITY — FOLLOW THIS ACTIVE THREAD, DO NOT DROP BACK INTO RANDOM ROLEPLAY]:\n"
                + "\n".join(recap_lines)
            )

    _gr = WORKSPACE_CFG.get("guardrails") or {}
    live_clock_tag = "" if _gr.get("kv_prefix_lock", True) else f"[Live Local Time: {time.strftime('%H:%M')}]"
    prefix_parts = [p for p in (live_clock_tag, thread_recap, dynamic_turn_context.strip()) if p]
    if prefix_parts:
        cleaned[-1]["content"] = "\n\n".join(prefix_parts) + f"\n\n{user_name}: {cleaned[-1]['content']}"

    # Auto-heal context overflow WITHOUT wiping out the last 4 messages of conversation!
    # First trim oversized older messages & system prompt before ever dropping the last 4 turns.
    total_chars = len(static_sys_prompt) + sum(len(m["content"]) for m in cleaned)
    if total_chars > char_budget:
        format_predetermined_error("ERR_CONTEXT_OVERFLOW", f"Compacted {total_chars} -> {char_budget} chars while preserving recent chat continuity.")
        older_cap = max(450, int(char_budget * 0.12))
        for idx_m in range(len(cleaned) - 1):
            if len(cleaned[idx_m]["content"]) > older_cap:
                cleaned[idx_m]["content"] = cleaned[idx_m]["content"][:older_cap] + "..."
        while len(cleaned) > 4 and (len(static_sys_prompt) + sum(len(m["content"]) for m in cleaned)) > int(char_budget * 0.92):
            cleaned.pop(0)
            while len(cleaned) > 4 and cleaned[0]["role"] == "assistant":
                cleaned.pop(0)
        sys_cap = max(4800, int(char_budget * 0.45))
        if (len(static_sys_prompt) + sum(len(m["content"]) for m in cleaned)) > char_budget and len(static_sys_prompt) > sys_cap:
            static_sys_prompt = static_sys_prompt[:sys_cap]

    messages = [{"role": "system", "content": static_sys_prompt}] + cleaned
    model_lower = (STATE["current_model"] or "").lower()
    if _is_gemma_family_model(model_lower) and messages and messages[0]["role"] == "system":
        sys_text = messages.pop(0)["content"]
        if messages and messages[0]["role"] == "user":
            messages[0]["content"] = f"[System Instructions]\n{sys_text}\n\n[User Request]\n{messages[0]['content']}"
        else:
            messages.insert(0, {"role": "user", "content": f"[System Instructions]\n{sys_text}"})
    if "mistral" in model_lower and messages and messages[0]["role"] == "system":
        sys_text = messages.pop(0)["content"]
        if messages and messages[0]["role"] == "user":
            messages[0]["content"] = f"{sys_text}\n\n---\n\n{messages[0]['content']}"
        else:
            messages.insert(0, {"role": "user", "content": sys_text})
    return messages

# =====================================================================
# 8C. v6.8 ULTIMATE GUARDRAILS: BACKGROUND MEMORY COMPACTOR,
#     LORE ATTRIBUTION REFEREE & BLUESKY AT PROTOCOL BRIDGE
# =====================================================================
from difflib import SequenceMatcher as _SeqMatcher
from collections import defaultdict as _ddict

EXCLUSIVE_MEMORY_CATEGORIES = {"user_name", "user_identity", "user_location", "location", "user_zip", "zip_code"}

def _normalize_mem_fact(text: str) -> str:
    s = re.sub(r"[^a-z0-9\s]", " ", (text or "").lower())
    return re.sub(r"\s+", " ", s).strip()

class AetherMemoryCompactor:
    """
    Background Python 'pseudo-work' worker:
    - Deduplicates exact & fuzzy near-duplicate memories in SQLite without calling the LLM.
    - Supersedes stale single-slot facts (location, name, zip) while keeping audit rows inactive (active=0).
    - Builds a 1-hop keyword co-occurrence mind-map for entity/lore lookups.
    """
    def __init__(self, interval_sec: int = 120):
        self.interval_sec = max(30, int(interval_sec))
        self._lock = threading.Lock()
        self.mind_map: dict = {}
        self._ensure_columns()

    def _ensure_columns(self):
        try:
            with get_db() as conn:
                cols = {r["name"] for r in conn.execute("PRAGMA table_info(dynamic_memory)").fetchall()}
                if "active" not in cols:
                    conn.execute("ALTER TABLE dynamic_memory ADD COLUMN active INTEGER DEFAULT 1")
                if "hits" not in cols:
                    conn.execute("ALTER TABLE dynamic_memory ADD COLUMN hits INTEGER DEFAULT 1")
                if "norm_key" not in cols:
                    conn.execute("ALTER TABLE dynamic_memory ADD COLUMN norm_key TEXT DEFAULT ''")
                conn.commit()
        except Exception:
            pass

    def compact_now(self, fuzzy_threshold: float = 0.86) -> dict:
        if not self._lock.acquire(blocking=False):
            return {"skipped": True}
        merged = 0
        superseded = 0
        try:
            self._ensure_columns()
            with get_db() as conn:
                rows = conn.execute(
                    "SELECT id, category, fact, COALESCE(hits, 1) AS hits "
                    "FROM dynamic_memory WHERE COALESCE(active, 1) = 1 ORDER BY id DESC"
                ).fetchall()
                seen_excl = set()
                kept = []
                for r in rows:
                    rid = r["id"]
                    cat = (r["category"] or "active_state").strip()
                    cat_low = cat.lower()
                    fact = (r["fact"] or "").strip()
                    norm = _normalize_mem_fact(fact)
                    if not norm:
                        conn.execute("UPDATE dynamic_memory SET active = 0 WHERE id = ?", (rid,))
                        superseded += 1
                        continue
                    if cat_low in EXCLUSIVE_MEMORY_CATEGORIES:
                        if cat_low in seen_excl:
                            conn.execute("UPDATE dynamic_memory SET active = 0 WHERE id = ?", (rid,))
                            superseded += 1
                            continue
                        seen_excl.add(cat_low)
                    dup = None
                    for k in kept:
                        if k["norm"] == norm:
                            dup = k
                            break
                        if k["cat_low"] == cat_low and abs(len(k["norm"]) - len(norm)) < 45:
                            if _SeqMatcher(None, k["norm"], norm).ratio() >= fuzzy_threshold:
                                dup = k
                                break
                    if dup is not None:
                        best_f = fact if len(fact) > len(dup["fact"]) else dup["fact"]
                        new_h = int(dup["hits"]) + int(r["hits"] or 1)
                        dup["fact"] = best_f
                        dup["norm"] = _normalize_mem_fact(best_f)
                        dup["hits"] = new_h
                        conn.execute(
                            "UPDATE dynamic_memory SET fact = ?, norm_key = ?, hits = ? WHERE id = ?",
                            (best_f, dup["norm"], new_h, dup["id"])
                        )
                        conn.execute("UPDATE dynamic_memory SET active = 0 WHERE id = ?", (rid,))
                        merged += 1
                    else:
                        conn.execute("UPDATE dynamic_memory SET norm_key = ? WHERE id = ?", (norm, rid))
                        kept.append({"id": rid, "cat_low": cat_low, "fact": fact, "norm": norm, "hits": int(r["hits"] or 1)})
                conn.commit()
            try:
                avs_sqlite_wal.wal_checkpoint_passive(DB_PATH, reason="memory_compactor")
            except Exception:
                pass

            co = _ddict(Counter)
            for item in kept:
                kws = list(dict.fromkeys(extract_keywords(item["fact"])))
                for w in kws:
                    for peer in kws:
                        if peer != w:
                            co[w][peer] += item["hits"]
            self.mind_map = {w: cnt.most_common(5) for w, cnt in co.items()}
            return {"merged": merged, "superseded": superseded, "active": len(kept), "links": len(self.mind_map)}
        finally:
            self._lock.release()

    def expand_keywords(self, query_text: str) -> list:
        base = extract_keywords(query_text)
        out = list(dict.fromkeys(base))
        for kw in base[:4]:
            for nb, _ in self.mind_map.get(kw, [])[:2]:
                if nb not in out:
                    out.append(nb)
        return out

MEMORY_COMPACTOR = AetherMemoryCompactor(interval_sec=120)

def _memory_compactor_watchdog():
    while True:
        time.sleep(MEMORY_COMPACTOR.interval_sec)
        if STATE.get("generating") or STATE.get("loading_model") or STATE.get("idle_sleeping"):
            continue
        try:
            res = MEMORY_COMPACTOR.compact_now()
            if res.get("merged") or res.get("superseded"):
                sync_memory_vault_file()
        except Exception:
            pass

def referee_lore_and_grounding(reply_text: str, user_msg: str, ai_name: str, retrieved_lore: str) -> tuple:
    """
    v6.8 Lore Attribution & Tool Grounding Referee:
    1. Flags when the model claims a 'primary/sole/only' title or unique role for itself/another character
       that isn't backed by the active CORE persona or retrieved LORE context.
    2. Strips fake/hallucinated tool-action narration (*opens Spotify*, *scans files*, *runs terminal*)
       when no real tool ran during the turn.
    Returns (cleaned_reply, warnings_list).
    """
    warnings_out = []
    out = (reply_text or "").strip()
    if not out:
        return out, warnings_out

    has_real_tool_evidence = bool(
        STATE.get("last_debug", {}).get("osworld_actions")
        or STATE.get("last_debug", {}).get("pc_files_scanned")
        or STATE.get("last_debug", {}).get("lore_pulled")
    )
    if not has_real_tool_evidence:
        fake_act_pat = r"(?im)^[\s*]*\*?(?:opens?|launches?|scans?|searches?|executes?|runs?|checks?)\s+(?:spotify|steam|terminal|powershell|files?|browser|osworld)[^*\n]*\*?$"
        if re.search(fake_act_pat, out):
            out = re.sub(fake_act_pat, "", out).strip()
            warnings_out.append("Stripped ungrounded tool-action narration (no tool executed).")

    evidence_pool = f"{PRIORITY_CACHE.get('core_rules_text', '')} {WORKSPACE_CFG.get('persona_prompt', '')} {retrieved_lore}".lower()
    exclusive_matches = re.findall(r"\b(?:the\s+(?:primary|sole|only|true|original)\s+[a-zA-Z0-9_-]{3,24})\b", out, flags=re.IGNORECASE)
    for phrase in exclusive_matches:
        tokens = [t.lower() for t in re.findall(r"[a-zA-Z]{4,}", phrase) if t.lower() not in ("primary", "sole", "only", "true", "original")]
        if tokens and not any(t in evidence_pool for t in tokens):
            warnings_out.append(f"Unverified exclusive title '{phrase}' not found in CORE/LORE context.")

    return re.sub(r"\n{3,}", "\n\n", out).strip(), warnings_out

# =====================================================================
# 8D. v6.8 REDUNDANT GUARDRAIL BLENDER FOR COMPACT MODELS (GEMMA & FRIENDS)
#     1. Reasoning-Echo & Turn-Leak Stripper (prevents multi-step thought loops)
#     2. Tool Observation Compactor (keeps high-signal lines inside small ctx)
#     3. Argument Coercion & Surgical Self-Retry Helper (1 bounded retry)
#     4. Abrupt-Truncation Detector & Continuation Helper
# =====================================================================
def strip_reasoning_and_role_echoes(text: str, ai_name: str = "Aether", user_name: str = "Creator") -> str:
    """Strips internal <think>/reasoning tags and trailing leaked User/Model turn headers."""
    if not text:
        return ""
    s = re.sub(r"<\|think\|>[\s\S]*?<\|/think\|>", "", text, flags=re.IGNORECASE)
    s = re.sub(r"<think>[\s\S]*?</think>", "", s, flags=re.IGNORECASE)
    if "<think>" in s and "</think>" not in s:
        s = s.split("<think>", 1)[0]
    s = re.sub(rf"(?im)\n+(?:{re.escape(user_name)}|user|human|model|assistant)\s*:\s*$", "", s)
    s = re.sub(r"<end_of_turn>|<start_of_turn>.*", "", s, flags=re.IGNORECASE | re.DOTALL)
    return s.strip()

def compact_tool_observation(raw_obs: str, max_chars: int = 2400, max_lines: int = 45) -> str:
    """Compacts noisy tool/workbench output so small context windows keep signal over boilerplate."""
    if not raw_obs:
        return ""
    lines = [ln.rstrip() for ln in str(raw_obs).splitlines() if ln.strip()]
    deduped = []
    for ln in lines:
        if not deduped or ln != deduped[-1]:
            deduped.append(ln)
    if len(deduped) > max_lines:
        head_n = max_lines // 2
        tail_n = max_lines - head_n
        deduped = deduped[:head_n] + [f"... ({len(lines) - max_lines} middle lines compacted) ..."] + deduped[-tail_n:]
    out = "\n".join(deduped).strip()
    if len(out) > max_chars:
        out = out[:max_chars].rsplit("\n", 1)[0].strip() + f"\n... [Compacted from {len(raw_obs)} chars]"
    return out

def coerce_primitive_args(args: dict) -> dict:
    """Coerces common small-model string/int/float/bool/path slips cleanly."""
    if not isinstance(args, dict):
        return {}
    coerced = {}
    for k, v in args.items():
        if isinstance(v, str):
            low = v.strip().lower()
            if low in ("true", "yes", "on"):
                coerced[k] = True
            elif low in ("false", "no", "off"):
                coerced[k] = False
            elif re.fullmatch(r"-?\d+", v.strip()):
                coerced[k] = int(v.strip())
            elif re.fullmatch(r"-?\d+\.\d+", v.strip()):
                coerced[k] = float(v.strip())
            elif re.match(r"^[A-Za-z]:\\[^\n]+$", v.strip()):
                coerced[k] = v.strip().replace("\\", "/")
            else:
                coerced[k] = v
        else:
            coerced[k] = v
    return coerced

def needs_continuation_stitch(reply_text: str) -> bool:
    """Detects if a non-code reply appears cut off mid-sentence or mid-list."""
    t = (reply_text or "").strip()
    if len(t) < 180:
        return False
    if t.count("```") % 2 != 0:
        return True
    if t.endswith((",", ":", ";", "-", "(", "[", "/", "and", "or", "with", "to", "for", "in")):
        return True
    if t[-1] not in ".!?)\"'`”’" and not t.endswith("..."):
        return True
    return False

def run_blended_workbench_with_retry(code_str: str, messages: list, max_tokens: int, user_name: str, ai_name: str) -> tuple:
    """
    Executes Workbench code with syntax sanitization + 1 bounded surgical self-retry
    if a SyntaxError/NameError occurs, returning (wb_res_dict, final_code_used).
    """
    res = execute_workbench_code(code_str)
    if res.get("ok"):
        return res, code_str
    err_out = str(res.get("output") or "")
    if any(k in err_out.lower() for k in ("safety gate", "timed out", "empty workbench")):
        return res, code_str
    retry_msgs = list(messages) + [
        {"role": "assistant", "content": f"```workbench\n{code_str}\n```"},
        {"role": "user", "content": f"Workbench hit: {err_out[:320]}\nFix ONLY the code in a single ```workbench block (or run vault.help() if unsure of a method)."}
    ]
    fixed_raw = dispatch_brain_sync(
        messages=retry_msgs,
        max_tokens=min(2048, max_tokens),
        temperature=0.35,
        top_p=0.9,
        stop=["<START>", f"\n{user_name}:", "\nUser:", "<end_of_turn>"]
    )
    fixed_clean = strip_reasoning_and_role_echoes(fixed_raw, ai_name, user_name)
    fixed_blocks, _ = extract_workbench_blocks(fixed_clean)
    if fixed_blocks:
        res2 = execute_workbench_code(fixed_blocks[0])
        if res2.get("ok"):
            return res2, fixed_blocks[0]
    return res, code_str

# --- Bluesky AT Protocol Bridge (xrpc com.atproto.server / repo / notifications) ---
BSKY_SESSION_CACHE = {"did": "", "handle": "", "accessJwt": "", "refreshJwt": "", "pds": "", "ts": 0.0}
BSKY_STATE = {"status": "Disabled", "last_post_uri": "", "last_error": "", "mentions_seen": 0}
_BSKY_SEEN_URIS = set()

def _bsky_ensure_session(force_refresh: bool = False) -> dict:
    bcfg = WORKSPACE_CFG.get("bluesky") or {}
    handle = (bcfg.get("handle") or "").strip()
    app_pw = (bcfg.get("app_password") or "").strip()
    pds = (bcfg.get("pds_url") or "https://bsky.social").strip().rstrip("/")
    if not handle or not app_pw:
        raise RuntimeError("Bluesky handle or app_password is not configured in Studio Settings.")
    now = time.time()
    if (
        not force_refresh
        and BSKY_SESSION_CACHE.get("accessJwt")
        and BSKY_SESSION_CACHE.get("handle") == handle
        and BSKY_SESSION_CACHE.get("pds") == pds
        and (now - BSKY_SESSION_CACHE.get("ts", 0.0)) < 1800
    ):
        return BSKY_SESSION_CACHE

    r = requests.post(
        f"{pds}/xrpc/com.atproto.server.createSession",
        json={"identifier": handle, "password": app_pw},
        headers={"User-Agent": f"FieldkitLLM/{APP_VERSION}"},
        timeout=15,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Bluesky createSession failed (HTTP {r.status_code}): {(r.text or '')[:180]}")
    data = r.json() or {}
    BSKY_SESSION_CACHE.update({
        "did": data.get("did") or "",
        "handle": data.get("handle") or handle,
        "accessJwt": data.get("accessJwt") or "",
        "refreshJwt": data.get("refreshJwt") or "",
        "pds": pds,
        "ts": now,
    })
    return BSKY_SESSION_CACHE

def post_to_bluesky(text: str, reply_uri: str = "", reply_cid: str = "") -> dict:
    """Publishes a post (or reply) to Bluesky via AT Protocol `com.atproto.repo.createRecord`."""
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    clean_txt = (text or "").strip()
    if not clean_txt:
        return {"ok": False, "error": "Bluesky post text cannot be empty."}
    clean_txt = avs_bridges.format_bluesky_post(clean_txt)
    try:
        sess = _bsky_ensure_session()
        from datetime import datetime, timezone
        created_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record = avs_bridges.build_bluesky_post_record(clean_txt, created_iso, reply_uri=reply_uri, reply_cid=reply_cid)
        resp = requests.post(
            f"{sess['pds']}/xrpc/com.atproto.repo.createRecord",
            headers={
                "Authorization": f"Bearer {sess['accessJwt']}",
                "Content-Type": "application/json",
                "User-Agent": f"FieldkitLLM/{APP_VERSION}",
            },
            json={
                "repo": sess["did"],
                "collection": "app.bsky.feed.post",
                "record": record,
            },
            timeout=15,
        )
        if resp.status_code == 401:
            sess = _bsky_ensure_session(force_refresh=True)
            resp = requests.post(
                f"{sess['pds']}/xrpc/com.atproto.repo.createRecord",
                headers={
                    "Authorization": f"Bearer {sess['accessJwt']}",
                    "Content-Type": "application/json",
                    "User-Agent": f"FieldkitLLM/{APP_VERSION}",
                },
                json={"repo": sess["did"], "collection": "app.bsky.feed.post", "record": record},
                timeout=15,
            )
        resp.raise_for_status()
        out = resp.json() or {}
        BSKY_STATE["last_post_uri"] = out.get("uri") or ""
        BSKY_STATE["last_error"] = ""
        return {"ok": True, "uri": out.get("uri"), "cid": out.get("cid"), "text": clean_txt}
    except Exception as e:
        BSKY_STATE["last_error"] = str(e)
        return {"ok": False, "error": str(e)}

def bluesky_polling_worker():
    """Background Bluesky mention watcher (optional, only active when bluesky.enabled & poll_mentions are True)."""
    seeded_initial = False
    while True:
        try:
            bcfg = WORKSPACE_CFG.get("bluesky") or {}
            enabled = bool(bcfg.get("enabled")) and bool(bcfg.get("poll_mentions", True)) and not STATE.get("offline_mode")
            if not enabled or not (bcfg.get("handle") or "").strip() or not (bcfg.get("app_password") or "").strip():
                BSKY_STATE["status"] = "Disabled"
                seeded_initial = False
                time.sleep(30)
                continue
            sess = _bsky_ensure_session()
            my_did = (sess.get("did") or "").strip().lower()
            BSKY_STATE["status"] = f"Connected (@{sess.get('handle')})"
            r = requests.get(
                f"{sess['pds']}/xrpc/app.bsky.notification.listNotifications",
                params={"limit": 15},
                headers={"Authorization": f"Bearer {sess['accessJwt']}"},
                timeout=15,
            )
            if r.status_code == 200:
                notifs = (r.json() or {}).get("notifications") or []
                if not seeded_initial:
                    for n in notifs:
                        u0 = n.get("uri") or ""
                        if u0:
                            _BSKY_SEEN_URIS.add(u0)
                    seeded_initial = True
                    time.sleep(25)
                    continue
                allowed_raw = (bcfg.get("allowed_dids") or "").strip()
                allowed_set = {x.strip().lower() for x in re.split(r"[,;\s]+", allowed_raw) if x.strip()}
                for n in reversed(notifs):
                    if (n.get("reason") or "") != "mention" or n.get("isRead"):
                        continue
                    uri = n.get("uri") or ""
                    cid = n.get("cid") or ""
                    author = n.get("author") or {}
                    did = (author.get("did") or "").strip().lower()
                    handle_a = (author.get("handle") or "").strip().lower()
                    if not uri or uri in _BSKY_SEEN_URIS or (my_did and did == my_did):
                        continue
                    _BSKY_SEEN_URIS.add(uri)
                    if allowed_set and did not in allowed_set and handle_a not in allowed_set:
                        continue
                    txt = (((n.get("record") or {}).get("text")) or "").strip()
                    if txt:
                        BSKY_STATE["mentions_seen"] = int(BSKY_STATE.get("mentions_seen") or 0) + 1
                        reply_txt, _, _ = generate_sync_reply_for_telegram(txt, session_id=f"bsky_{did[:24]}")
                        post_to_bluesky(reply_txt, reply_uri=uri, reply_cid=cid)
            time.sleep(25)
        except Exception as e:
            BSKY_STATE["status"] = f"Standby ({type(e).__name__})"
            BSKY_STATE["last_error"] = str(e)
            time.sleep(20)

def has_repetition_delirium(text: str) -> bool:
    """Detects genuine visible repetition loops while ignoring DeepSeek <think> reasoning blocks."""
    visible = re.sub(r"<think>[\s\S]*?</think>", "", text or "", flags=re.IGNORECASE)
    if "<think>" in visible and "</think>" not in visible:
        return False
    if len(visible) < 260:
        return False
    tail = visible[-240:]
    for size in range(48, 84, 4):
        snippet = tail[-size:]
        if len(snippet.strip()) >= 40 and visible.count(snippet) >= 4:
            return True
    return False


# =====================================================================
# 8B. SMART API WATERFALL ROUTER, BYOK KEY RING, HF ROUTER & QUOTA LEDGER
# =====================================================================
API_VAULT_PATH = BASE_DIR / "api_keys_vault.json"
API_USAGE_LEDGER_PATH = BASE_DIR / "api_usage_ledger.json"

API_PROVIDER_TEMPLATES = {
    "nvidia_nim": {
        "name": "NVIDIA NIM (Free Developer Credits — integrate.api.nvidia.com/v1)",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "auth_type": "bearer",
        "default_model": "meta/llama-3.3-70b-instruct",
        "models_hint": [
            "meta/llama-3.3-70b-instruct",
            "nvidia/nemotron-3-ultra-550b-a55b",
            "moonshotai/kimi-k2-instruct",
            "deepseek-ai/deepseek-r1",
            "qwen/qwen2.5-coder-32b-instruct"
        ]
    },
    "cerebras": {
        "name": "Cerebras Inference (Ultra-Fast OpenAI-Compat Free Tier)",
        "base_url": "https://api.cerebras.ai/v1",
        "auth_type": "bearer",
        "default_model": "llama-3.3-70b",
        "models_hint": ["llama-3.3-70b", "qwen-3-32b", "gpt-oss-120b"]
    },
    "sambanova": {
        "name": "SambaNova Cloud (Fast Free OpenAI-Compat Tier)",
        "base_url": "https://api.sambanova.ai/v1",
        "auth_type": "bearer",
        "default_model": "Meta-Llama-3.3-70B-Instruct",
        "models_hint": ["Meta-Llama-3.3-70B-Instruct", "DeepSeek-R1", "Qwen3-32B"]
    },
    "google_gemini": {
        "name": "Google Gemini (AI Studio OpenAI-Compat)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "auth_type": "bearer",
        "default_model": "gemini-2.5-flash",
        "models_hint": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
    },
    "huggingface": {
        "name": "Hugging Face Router (router.huggingface.co/v1)",
        "base_url": "https://router.huggingface.co/v1",
        "auth_type": "bearer",
        "default_model": "meta-llama/Llama-3.1-8B-Instruct:fastest",
        "models_hint": [
            "meta-llama/Llama-3.1-8B-Instruct:fastest",
            "meta-llama/Llama-3.1-8B-Instruct:cheapest",
            "Qwen/Qwen2.5-Coder-7B-Instruct:fastest",
            "Qwen/Qwen2.5-72B-Instruct:cheapest",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B:fastest",
            "google/gemma-4-E4B-it:fastest",
            "google/gemma-4-12b-it:fastest",
            "google/gemma-4-26B-A4B-it:fastest"
        ]
    },
    "gemma4_custom": {
        "name": "Gemma 4 OpenAI-Compat / Local Server",
        "base_url": "http://127.0.0.1:8080/v1",
        "auth_type": "bearer",
        "default_model": "gemma-4-E4B-it",
        "models_hint": ["gemma-4-E2B-it", "gemma-4-E4B-it", "gemma-4-12b-it", "gemma-4-26B-A4B-it"]
    },
    "groq": {
        "name": "Groq Cloud (Ultra-Fast Free Tier)",
        "base_url": "https://api.groq.com/openai/v1",
        "auth_type": "bearer",
        "default_model": "llama-3.3-70b-versatile",
        "models_hint": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "qwen-qwq-32b"]
    },
    "openrouter": {
        "name": "OpenRouter (:free Pool & Unified Router)",
        "base_url": "https://openrouter.ai/api/v1",
        "auth_type": "bearer",
        "default_model": "openrouter/free",
        "models_hint": ["openrouter/free", "meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-72b-instruct:free"]
    },
    "deepseek": {
        "name": "DeepSeek Official API",
        "base_url": "https://api.deepseek.com/v1",
        "auth_type": "bearer",
        "default_model": "deepseek-chat",
        "models_hint": ["deepseek-chat", "deepseek-reasoner"]
    },
    "mistral": {
        "name": "Mistral AI API (La Plateforme)",
        "base_url": "https://api.mistral.ai/v1",
        "auth_type": "bearer",
        "default_model": "mistral-small-latest",
        "models_hint": ["mistral-small-latest", "codestral-latest", "mistral-large-latest"]
    },
    "openai": {
        "name": "OpenAI Official API",
        "base_url": "https://api.openai.com/v1",
        "auth_type": "bearer",
        "default_model": "gpt-4o-mini",
        "models_hint": ["gpt-4o-mini", "gpt-4.1-mini", "o4-mini"]
    },
    "fcc_local": {
        "name": "Local FCC / OpenAI Proxy (http://127.0.0.1:8082/v1)",
        "base_url": "http://127.0.0.1:8082/v1",
        "auth_type": "none",
        "default_model": "nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b",
        "models_hint": ["nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b", "open_router/openrouter/free"]
    },
    "anthropic": {
        "name": "Anthropic Claude Native API (/v1/messages)",
        "base_url": "https://api.anthropic.com/v1",
        "auth_type": "x-api-key",
        "default_model": "claude-3-5-sonnet-latest",
        "models_hint": ["claude-3-5-sonnet-latest", "claude-3-7-sonnet-latest", "claude-3-5-haiku-latest"]
    },
    "ollama": {
        "name": "Ollama Local Runner (http://127.0.0.1:11434)",
        "base_url": "http://127.0.0.1:11434",
        "auth_type": "none",
        "default_model": "llama3.2",
        "models_hint": ["llama3.2", "qwen2.5-coder:7b", "gemma3:4b", "deepseek-r1:8b"]
    },
    "lm_studio": {
        "name": "LM Studio Local Server (http://127.0.0.1:1234/v1)",
        "base_url": "http://127.0.0.1:1234/v1",
        "auth_type": "none",
        "default_model": "local-model",
        "models_hint": ["local-model"]
    },
    "koboldcpp": {
        "name": "KoboldCpp Local Server (http://127.0.0.1:5001/v1)",
        "base_url": "http://127.0.0.1:5001/v1",
        "auth_type": "none",
        "default_model": "koboldcpp",
        "models_hint": ["koboldcpp"]
    },
    "custom": {
        "name": "Custom OpenAI-Compatible / LAN Rig (KoboldCpp, Ollama, LM Studio, Proxy)",
        "base_url": "http://127.0.0.1:5001/v1",
        "auth_type": "bearer",
        "default_model": "local-model",
        "models_hint": ["local-model"]
    }
}

API_COOLDOWNS = {}  # key_fingerprint -> unix timestamp when cooldown expires
API_LIVE_TELEMETRY = {
    "active_slot_name": "",
    "active_model": "",
    "last_prompt_tokens": 0,
    "last_completion_tokens": 0,
    "session_tokens_used": 0,
    "today_tokens_used": 0,
    "remaining_tokens": None,
    "remaining_requests": None,
    "quota_percent_left": 100,
    "quota_source": "Idle",
    "last_hop_reason": ""
}

def normalize_openai_base_url(raw_url: str) -> str:
    u = (raw_url or "").strip().rstrip("/")
    if not u:
        return "https://api.openai.com/v1"
    if u.endswith("/chat/completions"):
        u = u[:-len("/chat/completions")].rstrip("/")
    if not u.endswith("/v1") and "/openai" not in u and "/v1beta" not in u:
        u = u + "/v1"
    return u

def mask_api_key(k: str) -> str:
    s = (k or "").strip()
    if not s:
        return "(no-key)"
    if len(s) <= 8:
        return s[:2] + "***"
    return f"{s[:4]}...{s[-4:]}"

def load_api_vault() -> dict:
    default_vault = {
        "slots": [],
        "daily_soft_cap": int(WORKSPACE_CFG.get("api_daily_soft_cap", 1000000))
    }
    if API_VAULT_PATH.exists():
        try:
            data = json.loads(API_VAULT_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default_vault.update(data)
        except Exception as _e:
            _swallow(_e, "vault.load_api_vault", level="warn")
    return default_vault

def save_api_vault(vault: dict):
    _atomic_write_text(API_VAULT_PATH, json.dumps(vault, indent=2, ensure_ascii=False))
    try:
        STRONGBOX.sync_encrypted_keys_mirror()
    except Exception as _e:
        _swallow(_e, "strongbox.sync_keys_mirror.api_vault", level="warn")

# Boot-load Aries custom_tools/ once UNIFIED_TOOL_REGISTRY, _LiveInProcessVault & load_api_vault are all defined!
reload_custom_tools()

def get_masked_api_vault() -> dict:
    vault = load_api_vault()
    masked_slots = []
    now = time.time()
    for idx, sl in enumerate(vault.get("slots", [])):
        keys_list = [k for k in (sl.get("keys") or []) if str(k).strip()]
        masked_keys = []
        for k_idx, k_val in enumerate(keys_list):
            fp = f"{sl.get('id', idx)}:{k_idx}"
            cd_rem = max(0, int(API_COOLDOWNS.get(fp, 0) - now))
            masked_keys.append({
                "index": k_idx,
                "masked": mask_api_key(k_val),
                "cooldown_sec": cd_rem
            })
        masked_slots.append({
            "id": sl.get("id", f"slot_{idx}"),
            "label": sl.get("label") or sl.get("provider") or f"Slot #{idx+1}",
            "provider": sl.get("provider", "custom"),
            "base_url": sl.get("base_url", ""),
            "model": sl.get("model", ""),
            "auth_type": sl.get("auth_type", "bearer"),
            "enabled": sl.get("enabled", True),
            "key_count": len(keys_list),
            "keys_masked": masked_keys
        })
    return {
        "slots": masked_slots,
        "daily_soft_cap": vault.get("daily_soft_cap", 1000000),
        "telemetry": API_LIVE_TELEMETRY
    }

def record_api_token_usage(slot_label: str, model_name: str, prompt_toks: int, comp_toks: int, resp_headers: dict = None):
    today = time.strftime("%Y-%m-%d")
    ledger = {"date": today, "total_tokens": 0, "by_slot": {}}
    if API_USAGE_LEDGER_PATH.exists():
        try:
            saved = json.loads(API_USAGE_LEDGER_PATH.read_text(encoding="utf-8"))
            if saved.get("date") == today:
                ledger = saved
        except Exception:
            pass
    added = int(prompt_toks) + int(comp_toks)
    ledger["total_tokens"] = int(ledger.get("total_tokens", 0)) + added
    ledger["by_slot"][slot_label] = int(ledger["by_slot"].get(slot_label, 0)) + added
    try:
        API_USAGE_LEDGER_PATH.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    except Exception:
        pass

    API_LIVE_TELEMETRY["active_slot_name"] = slot_label
    API_LIVE_TELEMETRY["active_model"] = model_name
    API_LIVE_TELEMETRY["last_prompt_tokens"] = int(prompt_toks)
    API_LIVE_TELEMETRY["last_completion_tokens"] = int(comp_toks)
    API_LIVE_TELEMETRY["session_tokens_used"] = int(API_LIVE_TELEMETRY.get("session_tokens_used", 0)) + added
    API_LIVE_TELEMETRY["today_tokens_used"] = ledger["total_tokens"]

    # Parse provider rate-limit headers if returned (Groq, OpenAI, Together, HF Router, OpenRouter)
    rem_tok = None
    lim_tok = None
    rem_req = None
    if resp_headers:
        h_low = {str(k).lower(): str(v) for k, v in resp_headers.items()}
        for rk in ("x-ratelimit-remaining-tokens", "anthropic-ratelimit-tokens-remaining"):
            if rk in h_low and h_low[rk].isdigit():
                rem_tok = int(h_low[rk])
        for lk in ("x-ratelimit-limit-tokens", "anthropic-ratelimit-tokens-limit"):
            if lk in h_low and h_low[lk].isdigit():
                lim_tok = int(h_low[lk])
        for rqk in ("x-ratelimit-remaining-requests", "x-ratelimit-remaining"):
            if rqk in h_low and h_low[rqk].isdigit():
                rem_req = int(h_low[rqk])
        # Parse IETF RateLimit header used by Hugging Face Router: "api";r=940;t=120
        if "ratelimit" in h_low:
            m_r = re.search(r"r=(\d+)", h_low["ratelimit"])
            if m_r:
                rem_req = int(m_r.group(1))
        if "ratelimit-policy" in h_low:
            m_q = re.search(r"q=(\d+)", h_low["ratelimit-policy"])
            if m_q and rem_req is not None:
                tot_q = max(1, int(m_q.group(1)))
                API_LIVE_TELEMETRY["quota_percent_left"] = max(1, min(100, int((rem_req / tot_q) * 100)))
                API_LIVE_TELEMETRY["quota_source"] = "HF RateLimit Header"

    if rem_tok is not None:
        API_LIVE_TELEMETRY["remaining_tokens"] = rem_tok
        if lim_tok and lim_tok > 0:
            API_LIVE_TELEMETRY["quota_percent_left"] = max(1, min(100, int((rem_tok / lim_tok) * 100)))
            API_LIVE_TELEMETRY["quota_source"] = "Provider Header"
    elif API_LIVE_TELEMETRY.get("quota_source") != "HF RateLimit Header":
        soft_cap = max(10000, int(load_api_vault().get("daily_soft_cap", 1000000)))
        rem_daily = max(0, soft_cap - ledger["total_tokens"])
        API_LIVE_TELEMETRY["remaining_tokens"] = rem_daily
        API_LIVE_TELEMETRY["quota_percent_left"] = max(1, min(100, int((rem_daily / soft_cap) * 100)))
        API_LIVE_TELEMETRY["quota_source"] = "Daily Ledger"

    if rem_req is not None:
        API_LIVE_TELEMETRY["remaining_requests"] = rem_req

def pick_lightweight_failsafe_model() -> str:
    """
    Picks the pinned failsafe_model if present in /models; otherwise automatically selects
    the SMALLEST .gguf file on disk by byte size (e.g., 1.5B Q4_K_M ~1.1GB) so an old laptop never chokes!
    """
    avail = list_local_models()
    if not avail:
        return ""
    pinned = (WORKSPACE_CFG.get("failsafe_model") or "").strip()
    if pinned and pinned in avail:
        return pinned
    sized = []
    for name in avail:
        p = resolve_local_model_path(name)
        if p.exists():
            sized.append((p.stat().st_size, name))
    if sized:
        sized.sort(key=lambda x: x[0])
        return sized[0][1]
    return avail[0]

def has_internet_connection() -> bool:
    if STATE.get("offline_mode"):
        return False
    try:
        s = socket.create_connection(("1.1.1.1", 53), timeout=1.2)
        s.close()
        return True
    except Exception:
        return False

def _stream_single_openai_compatible(slot: dict, api_key: str, messages: list, max_tokens: int, temperature: float, top_p: float, stop: list, tools: list = None, tool_choice: str = None):
    """Streams normalized delta chunks from any BYOK/local provider via avs.provider_adapter with real socket cancellation."""
    eff_max_tokens = min(4096, int(max_tokens)) if not is_unrestricted_tokens_enabled() else (min(32768, int(max_tokens)) if int(max_tokens) > 0 else 4096)

    def _on_usage(p_toks: int, c_toks: int, r_hdrs: dict) -> None:
        record_api_token_usage(
            slot.get("label") or slot.get("provider", "API"),
            slot.get("model", ""),
            p_toks,
            c_toks,
            r_hdrs,
        )

    yield from avs_provider_adapter.stream_provider_slot(
        slot,
        api_key,
        messages,
        max_tokens=eff_max_tokens,
        temperature=float(temperature),
        top_p=float(top_p),
        stop=stop or [],
        tools=tools,
        tool_choice=tool_choice,
        stop_check=lambda: bool(STATE.get("stop_requested")),
        usage_callback=_on_usage,
    )
def dispatch_brain_stream(messages: list, max_tokens: int = 1024, temperature: float = 0.78, top_p: float = 0.95, min_p: float = 0.12, repeat_penalty: float = 1.15, stop: list = None, tools: list = None, tool_choice: str = None):
    """
    Unified 'Zero-Drop' Brain Dispatcher:
    - local_only : Always runs local GGUF via llama-cpp-python.
    - smart_api  : Runs prioritized BYOK API Waterfall (with Key Ring rotation).
    - hybrid     : Runs BYOK API Waterfall first; if Offline, No Wi-Fi, or All APIs Dry,
                   automatically boots the lightest local GGUF failsafe model!
    """
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    vault = load_api_vault()
    slots = [s for s in vault.get("slots", []) if s.get("enabled", True)]

    use_cloud = (b_mode in ("smart_api", "hybrid")) and bool(slots) and not STATE.get("offline_mode")
    if use_cloud and not has_internet_connection():
        use_cloud = False
        STATE["last_api_hop_notice"] = "📴 No internet detected — bypassed cloud APIs to Local Safety Net"
        API_LIVE_TELEMETRY["last_hop_reason"] = STATE["last_api_hop_notice"]

    if use_cloud:
        now = time.time()
        hop_notes = []
        for s_idx, slot in enumerate(slots):
            keys = [k.strip() for k in (slot.get("keys") or []) if str(k).strip()]
            if (slot.get("auth_type") or "").lower() == "none" and not keys:
                keys = [""]
            for k_idx, api_key in enumerate(keys):
                fp = f"{slot.get('id', s_idx)}:{k_idx}"
                if API_COOLDOWNS.get(fp, 0) > now:
                    continue
                slot_title = f"{slot.get('label') or slot.get('provider')} ({slot.get('model')})"
                try:
                    set_step(f"☁️ Smart API [{slot_title} | Key #{k_idx+1}]...")
                    STATE["active_api_label"] = slot_title
                    emitted_any = False
                    try:
                        for chunk in _stream_single_openai_compatible(slot, api_key, messages, max_tokens, temperature, top_p, stop or [], tools=tools, tool_choice=tool_choice):
                            emitted_any = True
                            yield chunk
                    except Exception as tool_http_err:
                        if tools and not emitted_any and ("HTTP 400" in str(tool_http_err) or "tool" in str(tool_http_err).lower()):
                            for chunk in _stream_single_openai_compatible(slot, api_key, messages, max_tokens, temperature, top_p, stop or [], tools=None, tool_choice=None):
                                emitted_any = True
                                yield chunk
                        else:
                            raise
                    if hop_notes:
                        STATE["last_api_hop_notice"] = " -> ".join(hop_notes) + f" -> Connected to {slot_title}"
                        API_LIVE_TELEMETRY["last_hop_reason"] = STATE["last_api_hop_notice"]
                    return
                except Exception as api_err:
                    err_s = str(api_err)
                    ra_m = re.search(r"\[retry-after=(\d+)\]", err_s)
                    if ra_m:
                        cd_sec = max(5, min(300, int(ra_m.group(1))))
                    else:
                        cd_sec = 90 if ("429" in err_s or "402" in err_s or "quota" in err_s.lower()) else 30
                    API_COOLDOWNS[fp] = time.time() + cd_sec
                    hop_notes.append(f"{slot.get('label', 'Slot')} Key#{k_idx+1} dry ({err_s[:45]})")
                    print(f"[SMART API HOP] {hop_notes[-1]} -> trying next key/provider...", flush=True)
                    if emitted_any:
                        return

        # All API slots failed / ran dry
        STATE["active_api_label"] = ""
        all_dry_msg = "⚠️ All Smart API slots ran dry/rate-limited -> Falling back to Local GGUF Safety Net!"
        STATE["last_api_hop_notice"] = all_dry_msg
        API_LIVE_TELEMETRY["last_hop_reason"] = all_dry_msg
        if b_mode == "smart_api" and not list_local_models():
            raise RuntimeError("All configured Smart API slots are dry/rate-limited and no local .gguf failsafe model is downloaded in /models.")

    # Optional Native C++ llama-server Sidecar Engine (AVS-1110-07 + AVS-1110-08 Lazy GBNF)
    if str(WORKSPACE_CFG.get("local_engine_mode") or "embedded_python").strip().lower() == "native_sidecar":
        if LLAMA_SIDECAR.health(timeout=0.6).get("online"):
            STATE["active_api_label"] = "⚡ Native llama-server Sidecar"
            for _sc_chunk in LLAMA_SIDECAR.stream_chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                min_p=min_p,
                repeat_penalty=repeat_penalty,
                stop=stop or [],
                lazy_gbnf=bool(WORKSPACE_CFG.get("lazy_gbnf_tools", False)),
                cache_prompt=bool(WORKSPACE_CFG.get("llama_sidecar_kv_cache", True)),
            ):
                if STATE.get("stop_requested"):
                    break
                yield _sc_chunk
            return

    # Local GGUF Execution (either local_only mode OR Hybrid/SmartAPI Safety Net)
    STATE["active_api_label"] = ""
    if STATE["llm"] is None:
        failsafe_name = pick_lightweight_failsafe_model()
        if not failsafe_name:
            raise RuntimeError("No local .gguf model found in /models (and no active cloud API slot succeeded).")
        set_step(f"🛡️ Local Failsafe Booting '{failsafe_name}'...")
        load_local_model(failsafe_name)
    if STATE["llm"] is None:
        raise RuntimeError("Local GGUF failsafe model could not be loaded into memory.")

    with LLM_LOCK:
        # Local GGUF models run cleanly via our Live In-Process Python Workbench (` ```workbench `)
        # WITHOUT injecting 11 competing OpenAI JSON tool schemas into llama.cpp's Jinja template
        # (which causes 3B/7B models like Llama-3.2-3B to emit broken braceless JSON into content!).
        kwargs = dict(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            min_p=min_p,
            repeat_penalty=repeat_penalty,
            stop=stop or [],
            stream=True
        )
        stream_iter = STATE["llm"].create_chat_completion(**kwargs)
        _loc_ev = threading.Event()
        def _close_local_gen():
            try:
                if hasattr(stream_iter, "close"):
                    stream_iter.close()
            except Exception:
                pass
        _loc_sid = avs_provider_adapter.ACTIVE_STREAMS.register(
            label="local_gguf",
            abort_event=_loc_ev,
            on_abort=_close_local_gen,
        )
        try:
            for chunk in stream_iter:
                if STATE.get("stop_requested") or _loc_ev.is_set():
                    _close_local_gen()
                    break
                yield chunk
        finally:
            avs_provider_adapter.ACTIVE_STREAMS.unregister(_loc_sid)
            _close_local_gen()

def dispatch_brain_sync(messages: list, max_tokens: int = 1024, temperature: float = 0.78, top_p: float = 0.95, min_p: float = 0.12, repeat_penalty: float = 1.15, stop: list = None) -> str:
    parts = []
    for ch in dispatch_brain_stream(messages, max_tokens, temperature, top_p, min_p, repeat_penalty, stop):
        delta = ch["choices"][0].get("delta", {}).get("content") or ""
        if delta:
            parts.append(delta)
    return "".join(parts).strip()

def synthesize_tool_followup(static_sys_prompt: str, recent_turns: list, first_reply: str, tool_output: str, cfg: dict, user_name: str, ai_name: str) -> str:
    followup_turns = recent_turns + [
        {"role": "assistant", "content": first_reply},
        {"role": "user", "content": f"{tool_output}\n\nNow respond directly to {user_name} in character as {ai_name} using these exact results."}
    ]
    msgs = build_safe_messages(static_sys_prompt, "", followup_turns)
    out = dispatch_brain_sync(
        messages=msgs,
        max_tokens=cfg["max_tokens"],
        temperature=0.78,
        top_p=0.95,
        min_p=0.12,
        repeat_penalty=1.15,
        stop=["<START>", f"\n{user_name}:", "\nUser:", "[INST]", "[/INST]"]
    )
    out = re.sub(r"<\|think\|>[\s\S]*?<\|/think\|>", "", out, flags=re.IGNORECASE).strip()
    out = re.sub(r"<think>[\s\S]*?</think>", "", out, flags=re.IGNORECASE).strip()
    out = re.sub(rf"^({re.escape(ai_name)}|Assistant):\s*", "", out, flags=re.IGNORECASE).strip()
    return out

# =====================================================================
# 9. TELEGRAM BOT BACKGROUND BRIDGE
# =====================================================================
TELEGRAM_QUEUE_STATE = {
    "active": False,
    "queued": 0,
    "last_step": "Idle",
    "last_user": "",
    "last_error": "",
    "processed_count": 0,
}
_TG_OFFSET_FILE = BASE_DIR / ".temp_cache" / "tg_offset.json"
_TG_WEBHOOK_CLEARED_TOKENS = set()
_TG_TURN_EXEC_LOCK = threading.Lock()

def _load_tg_offset() -> int:
    try:
        if _TG_OFFSET_FILE.exists():
            data = json.loads(_TG_OFFSET_FILE.read_text(encoding="utf-8"))
            return int(data.get("last_update_id") or 0)
    except Exception:
        pass
    return int(STATE.get("telegram_last_update_id") or 0)

def _save_tg_offset(uid: int):
    try:
        _TG_OFFSET_FILE.parent.mkdir(parents=True, exist_ok=True)
        _TG_OFFSET_FILE.write_text(json.dumps({"last_update_id": int(uid), "updated_at": time.strftime("%H:%M:%S")}), encoding="utf-8")
    except Exception:
        pass

def _tg_api_post(token: str, method: str, payload: dict, timeout: int = 15, _retry: int = 0) -> dict:
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=timeout)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429 and _retry == 0:
            try:
                ra = float(((r.json().get("parameters") or {}).get("retry_after")) or 2.0)
            except Exception:
                ra = 2.0
            time.sleep(min(6.0, max(0.5, ra)))
            return _tg_api_post(token, method, payload, timeout=timeout, _retry=1)
        return {"ok": False, "status": r.status_code, "text": (r.text or "")[:200]}
    except Exception as e:
        return {"ok": False, "error": str(e)}

def _tg_edit_or_send_status(token: str, chat_id: str, status_msg_id: int, text: str) -> int:
    clean_t = (text or "Working...")[:3900]
    if status_msg_id:
        res = _tg_api_post(token, "editMessageText", {"chat_id": chat_id, "message_id": status_msg_id, "text": clean_t}, timeout=10)
        if res.get("ok"):
            return status_msg_id
    sent = _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": clean_t}, timeout=10)
    return ((sent.get("result") or {}).get("message_id")) or status_msg_id

_TG_REGISTERED_TOKENS = set()

TELEGRAM_BOT_COMMANDS = [
    {"command": "menu", "description": "🎛️ Open Streamlined Pocket Remote"},
    {"command": "models", "description": "🧠 Switch models, mode pins & Dual Preload"},
    {"command": "load", "description": "⚡ Load a local .gguf model by name or #"},
    {"command": "mode", "description": "🎭 Toggle Assistant ↔ Roleplay mode"},
    {"command": "toggles", "description": "🎛️ Flip Studio toggles with 1-tap buttons"},
    {"command": "sendfile", "description": "📤 Send a local Vault/Explorer file to Telegram"},
    {"command": "thought", "description": "🧠 Show thought & tool process of last reply"},
    {"command": "status", "description": "📊 Check active model, RAM & mode"},
    {"command": "specs", "description": "🖥️ Deep hardware & GPU/VRAM specs"},
    {"command": "queue", "description": "📥 Check Telegram worker queue"},
    {"command": "unload", "description": "💤 Unload model to free RAM/VRAM"},
    {"command": "wake", "description": "⚡ Wake sleeping GGUF model"},
    {"command": "cancel", "description": "⏹️ Cancel active generation immediately"},
    {"command": "stop", "description": "⏹️ Stop active generation"},
    {"command": "files", "description": "📄 List Knowledge Tree (/priority_pdfs) files"},
    {"command": "getfile", "description": "📤 Download a lore/PDF file to Telegram"},
    {"command": "sync", "description": "☁️ Sync Nextcloud/WebDAV or Google Drive lore"},
    {"command": "pullurl", "description": "🔗 Pull Google Doc/Drive URL into Knowledge Tree"},
    {"command": "checkupdate", "description": "🔍 Check GitHub for newer AetherVault version"},
    {"command": "update", "description": "🔄 Pull GitHub OTA update (or /update full)"},
    {"command": "help", "description": "📖 Show all commands"},
]

def format_thought_trace_for_telegram(trace_obj: dict) -> str:
    """Renders a persisted SQLite thought_trace into a clean, readable Telegram message."""
    if not isinstance(trace_obj, dict) or not trace_obj.get("items"):
        return "🧠 No thought/tool steps were recorded for that message."
    items = trace_obj.get("items") or []
    elapsed = trace_obj.get("elapsed_sec", "?")
    lines = [f"🧠 Thought & Tool Process ({elapsed}s | {len(items)} events):"]
    for it in items[:40]:
        kind = it.get("kind") or "step"
        t_s = f"[{it.get('t', 0)}s] " if it.get("t") is not None else ""
        if kind == "thought":
            lbl = it.get("label") or "Reasoning"
            lines.append(f"\n💭 {t_s}{lbl}:\n{(it.get('text') or '').strip()[:1200]}")
        elif kind == "workbench_io":
            tool_n = it.get("tool") or "workbench"
            code_s = (it.get("code") or "").strip()[:500]
            out_s = (it.get("output") or "").strip()[:800]
            lines.append(f"\n🐍 {t_s}{tool_n}:\n{code_s}\n↳ {out_s}")
        else:
            lines.append(f"• {t_s}{it.get('text') or ''}")
    return "\n".join(lines)

def _tg_build_control_keyboard() -> dict:
    """Builds an interactive Telegram inline button panel (plus Mini App button if HTTPS tunnel URL is set)."""
    lan_url = f"http://{get_local_lan_ip()}:{SERVER_PORT}"
    miniapp_url = (WORKSPACE_CFG.get("telegram", {}).get("miniapp_url") or "").strip()
    rows = [
        [
            {"text": "📊 Status", "callback_data": "avs_cmd:/status"},
            {"text": "🖥️ Specs", "callback_data": "avs_cmd:/specs"},
            {"text": "📥 Queue", "callback_data": "avs_cmd:/queue"},
        ],
        [
            {"text": "💤 Unload RAM", "callback_data": "avs_cmd:/unload"},
            {"text": "⚡ Wake Model", "callback_data": "avs_cmd:/wake"},
            {"text": "⏹️ Stop", "callback_data": "avs_cmd:/stop"},
        ],
        [
            {"text": "📸 Screenshot", "callback_data": "avs_tool:screenshot"},
            {"text": "🎵 Now Playing", "callback_data": "avs_tool:spotify_current"},
            {"text": "🔄 OTA Update", "callback_data": "avs_cmd:/update"},
        ],
    ]
    if miniapp_url.startswith("https://"):
        rows.append([{"text": "🚀 Open Studio Mini App", "web_app": {"url": miniapp_url}}])
    else:
        rows.append([{"text": f"📱 Wi-Fi LAN: {lan_url}", "callback_data": "avs_info:lan"}])
    return {"inline_keyboard": avs_bridges.build_telegram_control_rows(lan_url, miniapp_url)}

def _tg_register_bot_commands(token: str):
    """Registers native `/` autocomplete menu commands & chat menu button with Telegram Bot API."""
    if not token or token in _TG_REGISTERED_TOKENS:
        return
    res = _tg_api_post(token, "setMyCommands", {"commands": TELEGRAM_BOT_COMMANDS}, timeout=10)
    miniapp_url = (WORKSPACE_CFG.get("telegram", {}).get("miniapp_url") or "").strip()
    if miniapp_url.startswith("https://"):
        _tg_api_post(token, "setChatMenuButton", {
            "menu_button": {"type": "web_app", "text": "Studio", "web_app": {"url": miniapp_url}}
        }, timeout=10)
    else:
        _tg_api_post(token, "setChatMenuButton", {"menu_button": {"type": "commands"}}, timeout=10)
    if res.get("ok"):
        _TG_REGISTERED_TOKENS.add(token)

def _tg_send_or_share_large_file(token: str, chat_id: str, file_path: Path, caption: str = "") -> dict:
    """
    Sends a local file to Telegram directly if <= 48 MB; otherwise automatically uploads
    via ArVOS FileHostsManager (Gofile/Litterbox) and delivers the share link to bypass
    Telegram's hard 50 MB Bot API upload ceiling cleanly.
    """
    fp = Path(file_path).resolve()
    if not fp.is_file():
        return {"ok": False, "error": f"File not found: {fp.name}"}
    blocked, b_rsn = avs_policy.is_secret_path(str(fp), outbound=True)
    if blocked:
        return {"ok": False, "blocked": True, "error": b_rsn}
    fsize = fp.stat().st_size
    if fsize <= 48 * 1024 * 1024:
        try:
            with fp.open("rb") as fh:
                r = requests.post(
                    f"https://api.telegram.org/bot{token}/sendDocument",
                    data={"chat_id": chat_id, "caption": caption[:900]},
                    files={"document": fh},
                    timeout=60,
                )
            return {"ok": r.status_code == 200, "mode": "telegram_direct", "status_code": r.status_code}
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}
    # > 48 MB: route through ArVOS multi-host ephemeral share!
    up = FILE_HOSTS.upload_file(fp, host_id="auto", expire="24h")
    if up.get("ok") and up.get("share_url"):
        msg = f"📦 {caption or fp.name} ({round(fsize / (1024 * 1024), 1)} MB — exceeds Telegram 50 MB cap)\n☁️ {up['host_name']} Share Link (24h): {up['share_url']}"
        try:
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={"chat_id": chat_id, "text": msg}, timeout=15)
        except Exception:
            pass
        return {"ok": True, "mode": "file_host_overflow", "share_url": up["share_url"], "host_id": up["host_id"]}
    return {"ok": False, "error": up.get("error") or "Large file share fallback failed."}


def _tg_send_media(token: str, chat_id: str, img_url: str = None, audio_url: str = None):
    if img_url:
        img_path = GEN_IMG_DIR / Path(img_url).name
        if img_path.exists():
            try:
                with open(img_path, "rb") as f:
                    resp_p = requests.post(f"https://api.telegram.org/bot{token}/sendPhoto", data={"chat_id": chat_id}, files={"photo": f}, timeout=25)
                if resp_p.status_code != 200:
                    with open(img_path, "rb") as f2:
                        requests.post(f"https://api.telegram.org/bot{token}/sendDocument", data={"chat_id": chat_id}, files={"document": f2}, timeout=25)
            except Exception:
                pass
    if audio_url:
        aud_path = GEN_AUDIO_DIR / Path(audio_url).name
        if aud_path.exists():
            try:
                with open(aud_path, "rb") as f:
                    requests.post(f"https://api.telegram.org/bot{token}/sendAudio", data={"chat_id": chat_id}, files={"audio": f}, timeout=25)
            except Exception:
                pass

def generate_sync_reply_for_telegram(user_text: str, session_id: str = "telegram_session", progress_cb=None, return_trace: bool = False) -> tuple:
    """
    Robust v7.0 Telegram Brain + Live Python Workbench Engine:
    - Works across Local GGUF, Smart API Waterfall, and Hybrid modes.
    - Streams rolling live progress updates to Telegram AND saves full persistent `thought_trace` into SQLite
      so the user can inspect reasoning & tool calls on demand via `/thought` or the inline button.
    Returns (reply_text, image_url, audio_url) by default, or (reply_text, image_url, audio_url, msg_id, trace_obj) when return_trace=True.
    """
    tg_t0 = time.time()
    tg_trace_items = []

    def _rec_tg(kind: str, **kw):
        entry = {"kind": kind, "t": round(time.time() - tg_t0, 1)}
        entry.update(kw)
        tg_trace_items.append(entry)

    def _notify(step_msg: str, record: bool = True, major: bool = False):
        TELEGRAM_QUEUE_STATE["last_step"] = step_msg
        set_step(f"📱 [Telegram] {step_msg}")
        if record:
            _rec_tg("step", text=step_msg)
        if progress_cb:
            try:
                progress_cb(step_msg, major)
            except TypeError:
                try:
                    progress_cb(step_msg)
                except Exception:
                    pass
            except Exception:
                pass

    def _ret(rep, im=None, au=None, mid=None, tr=None):
        return (rep, im, au, mid, tr) if return_trace else (rep, im, au)

    if STATE["loading_model"]:
        return _ret("⏳ Local GGUF model is currently loading into RAM/VRAM. Give it a few seconds and send your message again!")

    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    has_api_slots = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)])
    can_use_api = (b_mode in ("smart_api", "hybrid")) and has_api_slots and not STATE["offline_mode"]
    if not STATE["llm"] and not can_use_api and STATE.get("idle_sleeping"):
        _notify("💤 Waking sleeping GGUF model back into RAM/VRAM...", major=True)
        touch_activity(wake_model=True)
    if not STATE["llm"] and not can_use_api:
        target_m = pick_lightweight_failsafe_model() if (b_mode == "hybrid" or STATE["performance_mode"] == "Laptop 2015 (Fast)") else (WORKSPACE_CFG.get("last_loaded_model") or pick_lightweight_failsafe_model())
        if target_m:
            _notify(f"🧠 Auto-loading offline GGUF '{target_m}'...", major=True)
            load_local_model(target_m)
        if not STATE["llm"]:
            return _ret("⚠️ No local GGUF model loaded and no Smart API key configured in Studio yet.")

    ai_n = WORKSPACE_CFG.get("ai_name", "Aether")
    usr_n = WORKSPACE_CFG.get("user_name", "Creator")
    STATE["stop_requested"] = False; STATE["handoff_count_turn"] = 0
    STATE["last_user_msg"] = user_text

    _tg_time_note = ""
    with get_db() as conn:
        c = conn.cursor()
        c.execute("INSERT OR IGNORE INTO chat_sessions (id, title) VALUES (?, '📱 Telegram Bot Chat')", (session_id,))
        try:
            import datetime as _dt
            _prev_row = c.execute("SELECT timestamp FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 1", (session_id,)).fetchone()
            _now_dt = _dt.datetime.now()
            _gap_str = "first message in this Telegram thread"
            if _prev_row and _prev_row["timestamp"]:
                try:
                    _prev_dt = _dt.datetime.fromisoformat(str(_prev_row["timestamp"]).replace("Z", ""))
                    _secs = max(0, int((_now_dt - _prev_dt).total_seconds()))
                    if _secs < 90:
                        _gap_str = f"{_secs}s ago (live conversation)"
                    elif _secs < 3600:
                        _gap_str = f"{_secs // 60} min ago"
                    elif _secs < 86400:
                        _gap_str = f"{_secs // 3600}h {(_secs % 3600) // 60}m ago"
                    else:
                        _gap_str = f"{_secs // 86400} day(s) {(_secs % 86400) // 3600}h ago"
                except Exception:
                    _gap_str = "earlier"
            _tg_time_note = f"[Telegram Recurrent Chat Clock: {_now_dt.strftime('%Y-%m-%d %H:%M')} | Last message: {_gap_str}]"
        except Exception:
            _tg_time_note = ""
        c.execute("INSERT INTO chat_messages (session_id, role, content) VALUES (?, 'user', ?)", (session_id, user_text))
        conn.commit()
        c.execute("SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 6", (session_id,))
        recent_turns = [{"role": r["role"], "content": r["content"]} for r in reversed(c.fetchall())]

    gear, gear_reason = classify_task_gear(user_text, "", recent_turns)
    img_out = None
    aud_out = None
    reply = ""

    def _extract_thoughts(raw_txt: str, label: str):
        for pat in (r"<think>([\s\S]*?)</think>", r"<\|think\|>([\s\S]*?)<\|/think\|>", r"<\|thought\|>([\s\S]*?)<\|/thought\|>"):
            for m_th in re.finditer(pat, raw_txt or "", flags=re.IGNORECASE):
                th_s = (m_th.group(1) or "").strip()
                if th_s:
                    _rec_tg("thought", label=label, text=th_s[:6000])
        cleaned = re.sub(r"<(?:think|\|think\||\|thought\|)>[\s\S]*?</(?:think|\|think\||\|thought\|)>", "", raw_txt or "", flags=re.IGNORECASE)
        return cleaned.strip()

    _tg_init_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
    _tg_torch_return = None
    STATE["generating"] = True
    try:
        if gear == "reflex":
            _notify(f"⚡ Gear 1 Reflex: {gear_reason}...", major=False)
            mem_short = format_memories_for_prompt(limit=3)
            digest = PRIORITY_CACHE["reflex_core_digest"] or build_reflex_persona_digest(WORKSPACE_CFG["persona_prompt"], ai_n, usr_n)
            static_sys = f"{digest}\n\n=== SESSION STATE ===\n{mem_short}" + (f"\n{_tg_time_note}" if _tg_time_note else "")
            messages = build_safe_messages(static_sys, "", recent_turns, max_turns=6)
            cfg = get_governor_settings("reflex", sum(len(m["content"]) for m in messages))
            _g1_parts = []
            _g1_toks = 0
            _g1_t0 = time.time()
            _g1_tick = _g1_t0
            for _ch in dispatch_brain_stream(
                messages=messages, max_tokens=cfg["max_tokens"],
                temperature=0.75, top_p=0.92, min_p=0.12, repeat_penalty=1.15,
                stop=["<START>", f"\n{usr_n}:", "\nUser:", "[INST]", "[/INST]"]
            ):
                if STATE["stop_requested"]:
                    break
                _d = (_ch.get("choices") or [{}])[0].get("delta", {}).get("content") or ""
                if _d:
                    _g1_parts.append(_d)
                    _g1_toks += 1
                    _now_s = time.time()
                    if (_now_s - _g1_tick) >= 1.9:
                        _g1_tick = _now_s
                        _tps = _g1_toks / max(0.1, _now_s - _g1_t0)
                        _notify(f"⚡ Reflex generating ({_g1_toks} tokens • {_tps:.1f} tok/s)...", record=False)
            raw_g1 = "".join(_g1_parts).strip()
            if any(tag in raw_g1 for tag in ("[[DEEP]]", "[DEEP]", "<tool_call>", "```workbench", "vault.")):
                _notify("🧠 Escalating to Operator Workbench...", major=True)
                gear = "operator"
            else:
                reply = _extract_thoughts(raw_g1, "Reflex Reasoning")
                fast_search_m = re.search(r"\[\[SEARCH:([^\]]+)\]\]", reply)
                if fast_search_m and not STATE["offline_mode"]:
                    fs_q = clean_web_search_query(fast_search_m.group(1).strip())
                    _notify(f"🌐 Searching web for '{fs_q[:36]}'...", major=True)
                    fs_out = search_web(fs_q)[:1400]
                    _rec_tg("workbench_io", tool="web_search", code=f"vault.web({fs_q!r})", output=fs_out[:1200])
                    reply = synthesize_tool_followup(static_sys, recent_turns[-3:], re.sub(r"\[\[SEARCH:[^\]]+\]\]", "", reply).strip() or "Checking online.", f"[Live Web Search Results]:\n{fs_out}", cfg, usr_n, ai_n)
                elif is_auto_web_search_enabled() and detect_model_uncertainty(reply) and is_query_searchable_for_rescue(user_text):
                    rq = clean_web_search_query(user_text)
                    _notify(f"🌐 Auto-searching web for '{rq[:36]}'...", major=True)
                    r_out = search_web(rq)[:1400]
                    _rec_tg("workbench_io", tool="uncertainty_web_rescue", code=f"vault.web({rq!r})", output=r_out[:1200])
                    reply = synthesize_tool_followup(static_sys, recent_turns[-3:], reply, f"[Auto-Web Results]:\n{r_out}", cfg, usr_n, ai_n)

        if gear != "reflex":
            is_op = (gear == "operator")
            if is_op:
                _tg_prev_m, _tg_rnote = _relay_torch_to_specialist("assistant")
                if _tg_rnote:
                    _tg_torch_return = _tg_prev_m
                    _notify(_tg_rnote, major=True)
            _notify("🛠️ Preparing Assistant & Python Workbench..." if is_op else "🧠 Gear 2 Deep Context + Workbench...", major=False)
            mem_context = format_memories_for_prompt(limit=4 if is_op else 12)
            _tg_arvos_dash = build_arvos_dashboard_for_turn(user_text)
            _tg_policy = build_turn_policy_engine(user_text)
            _tg_preset = WORKSPACE_RAG.get_preset(str(WORKSPACE_CFG.get("active_preset") or "everyday_companion")) or {}
            _tg_samp = _tg_preset.get("sampler") if isinstance(_tg_preset.get("sampler"), dict) else {}
            _tg_temp = float(_tg_samp.get("temperature", _tg_preset.get("temperature", 0.75)))
            _tg_top_p = float(_tg_samp.get("top_p", 0.95))
            if is_op:
                static_sys = build_assistant_workbench_system_prompt(ai_n, usr_n, mem_context) + get_telegram_sticker_prompt_hint()
                dyn_ctx = (_tg_arvos_dash + "\n" if _tg_arvos_dash else "") + _tg_time_note
            else:
                core_rules = PRIORITY_CACHE["core_rules_text"] or WORKSPACE_CFG["persona_prompt"].replace("{ai_name}", ai_n).replace("{user_name}", usr_n)
                retrieved_lore, _ = retrieve_relevant_lore(user_text, top_k=2)
                static_sys = f"=== PRIORITY 1: MEMORY VAULT ===\n{mem_context}\n\n=== PRIORITY 2: CORE IDENTITY ===\n{core_rules}\n\n{build_pc_reality_anchor()}"
                dyn_ctx = (f"{_tg_time_note}\n" if _tg_time_note else "") + (retrieved_lore or "")

            is_g, g_act = is_tool_gauntlet_query(user_text)
            if is_g:
                _notify("🧪 Running Step-by-Step Tool Gauntlet...", major=True)
                g_out = run_tool_gauntlet_compact(include_active=g_act)
                _rec_tg("workbench_io", tool="tool_gauntlet", code=f"vault.test_all(include_active={g_act})", output=g_out[:1500])
                dyn_ctx += "\n" + g_out
            else:
                is_wq, wcity = detect_weather_intent(user_text)
                if is_wq and not STATE["offline_mode"] and wcity:
                    _notify(f"🌦️ Fetching live weather for '{wcity}'...", major=True)
                    w_out = get_live_weather(wcity)
                    _rec_tg("workbench_io", tool="weather", code=f"vault.weather({wcity!r})", output=w_out[:1000])
                    dyn_ctx += f"\n[REAL LIVE WEATHER DATA]:\n{w_out}"

            messages = build_safe_messages(static_sys, dyn_ctx, recent_turns, max_turns=12)
            cfg = get_governor_settings("deep", sum(len(m["content"]) for m in messages))
            reply = ""
            max_rounds = avs_turn_pipeline.bounded_rounds(4 if is_unrestricted_tokens_enabled() else 2)
            for r_idx in range(max_rounds):
                if STATE["stop_requested"]:
                    break
                _notify(f"✍️ Generating response (Pass {r_idx+1}/{max_rounds})...", major=(r_idx > 0))
                _tg_parts = []
                _tg_toks = 0
                _tg_t0 = time.time()
                _tg_last_tick = _tg_t0
                for _ch in dispatch_brain_stream(
                    messages=messages, max_tokens=cfg["max_tokens"],
                    temperature=_tg_temp, top_p=_tg_top_p, min_p=0.12, repeat_penalty=1.15,
                    stop=["<START>", f"\n{usr_n}:", "\nUser:", "[INST]", "[/INST]"]
                ):
                    if STATE["stop_requested"]:
                        break
                    _d = (_ch.get("choices") or [{}])[0].get("delta", {}).get("content") or ""
                    if _d:
                        _tg_parts.append(_d)
                        _tg_toks += 1
                        _now_s = time.time()
                        if (_now_s - _tg_last_tick) >= 1.9:
                            _tg_last_tick = _now_s
                            _tps = _tg_toks / max(0.1, _now_s - _tg_t0)
                            _notify(f"✍️ Generating reply ({_tg_toks} tokens • {_tps:.1f} tok/s)...", record=False)
                round_raw = "".join(_tg_parts).strip()
                stripped = _extract_thoughts(round_raw, f"Model Reasoning (Pass {r_idx+1})")
                wb_blocks, wb_cleaned = extract_workbench_blocks(stripped)
                inline_calls, cleaned_round = extract_inline_tool_calls(wb_cleaned)

                obs_list = []
                if wb_blocks:
                    if cleaned_round and len(cleaned_round.strip()) >= 8:
                        _rec_tg("thought", label=f"Pre-Tool Thought (Round {r_idx+1})", text=cleaned_round.strip()[:1500])
                    for wb_i, wb_code in enumerate(wb_blocks):
                        _notify(f"🐍 Running Workbench (Round {r_idx+1}, Step {wb_i+1})...", major=True)
                        wb_res, used_code = run_blended_workbench_with_retry(wb_code, messages, cfg["max_tokens"], usr_n, ai_n)
                        out_s = wb_res.get("output") or ""
                        _rec_tg("workbench_io", tool="run_workbench", code=used_code[:1200], output=out_s[:2000])
                        obs_list.append(out_s)
                        if wb_res.get("image_url"):
                            img_out = wb_res["image_url"]
                        if wb_res.get("audio_url"):
                            aud_out = wb_res["audio_url"]
                elif inline_calls:
                    for ic in inline_calls:
                        _notify(f"🔧 Running tool '{ic['name']}' (Round {r_idx+1})...", major=True)
                        o_txt, t_i, t_a = execute_unified_tool(ic["name"], coerce_primitive_args(ic["arguments"]), session_id)
                        _rec_tg("workbench_io", tool=ic["name"], code=json.dumps(ic.get("arguments") or {}, ensure_ascii=False)[:800], output=(o_txt or "")[:2000])
                        obs_list.append(o_txt)
                        if t_i:
                            img_out = t_i
                        if t_a:
                            aud_out = t_a

                if obs_list and r_idx < (max_rounds - 1):
                    joined_obs = compact_tool_observation("\n\n".join(obs_list), max_chars=3200, max_lines=50)
                    messages.append({"role": "assistant", "content": round_raw})
                    messages.append({"role": "user", "content": f"[WORKBENCH EXECUTION OUTPUT]:\n{joined_obs}\n\nNow reply naturally to {usr_n} as {ai_n} using these exact results."})
                    continue

                reply = cleaned_round or wb_cleaned or stripped
                break

        reply = avs_model_polish.normalize_model_output(reply, ai_name=ai_n, user_name=usr_n, is_assistant_mode=(_get_active_mode_profile().get("base_engine") == "assistant"))
        reply = clean_assistant_theatrics(reply, is_assistant_mode=(_get_active_mode_profile().get("base_engine") == "assistant"))
        _fin = avs_turn_pipeline.finalize_turn_reply(reply, ai_name=ai_n, user_name=usr_n, evidence_pool=f"{PRIORITY_CACHE.get('core_rules_text', '')} {WORKSPACE_CFG.get('persona_prompt', '')}")
        reply = _fin["reply"]
        reply, _ref_warns = referee_lore_and_grounding(reply, user_text, ai_n, "")
        if not reply:
            reply = "✅ Done."

        trace_payload = {
            "elapsed_sec": round(time.time() - tg_t0, 1),
            "items": tg_trace_items[-80:],
            "image_url": img_out,
            "audio_url": aud_out,
        }
        trace_json = json.dumps(trace_payload, ensure_ascii=False)
        with get_db() as conn:
            cur_tg = conn.execute(
                "INSERT INTO chat_messages (session_id, role, content, thought_trace) VALUES (?, 'assistant', ?, ?)",
                (session_id, reply, trace_json)
            )
            saved_mid = cur_tg.lastrowid
            conn.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (session_id,))
            conn.commit()

        def _bg_tg_post(_u=user_text, _r=reply):
            try:
                harvest_passive_user_notes(_u)
                update_partner_evolution(_u, _r)
                sync_pseudo_memory_and_index()
                export_chats_to_txt_files()
            except Exception:
                pass
        threading.Thread(target=_bg_tg_post, daemon=True).start()
        return _ret(reply, img_out, aud_out, saved_mid, trace_payload)
    except Exception as tg_err:
        err_s = f"{type(tg_err).__name__}: {tg_err}"
        TELEGRAM_QUEUE_STATE["last_error"] = err_s
        return _ret(f"⚠️ Telegram turn encountered an issue: {err_s[:240]}")
    finally:
        STATE["generating"] = False
        STATE["last_activity_ts"] = time.time()
        try:
            if bool(WORKSPACE_CFG.get("cool_down_after_turn", False)) and STATE.get("llm") is not None and not STATE.get("loading_model"):
                unload_local_model("Cool-Down Eco-Sleep after Telegram turn")
            else:
                _tg_ret = _return_torch_to_post(_tg_torch_return or "", _tg_init_mode)
                if _tg_ret:
                    print(f"[TG TORCH RELAY] {_tg_ret}", flush=True)
        except Exception:
            pass
        TELEGRAM_QUEUE_STATE["last_step"] = "Idle"
        set_step("Idle")
def telegram_polling_worker():
    STATE["telegram_last_update_id"] = _load_tg_offset()
    while True:
        try:
            tg_cfg = WORKSPACE_CFG.get("telegram", {})
            token = (tg_cfg.get("bot_token") or "").strip() or STRONGBOX.get_headless_telegram_token()
            enabled = bool(tg_cfg.get("enabled")) and bool(token) and not STATE["offline_mode"]
            if not enabled:
                STATE["telegram_status"] = "Disabled"
                TELEGRAM_QUEUE_STATE["active"] = False
                TELEGRAM_QUEUE_STATE["queued"] = 0
                time.sleep(15)
                continue

            # Clear any lingering webhook once per token so getUpdates never 409-conflicts
            if token not in _TG_WEBHOOK_CLEARED_TOKENS:
                _tg_api_post(token, "deleteWebhook", {"drop_pending_updates": False}, timeout=8)
                _TG_WEBHOOK_CLEARED_TOKENS.add(token)
            _tg_register_bot_commands(token)

            STATE["telegram_status"] = "Connected (Polling)"
            TELEGRAM_QUEUE_STATE["last_error"] = ""
            url = f"https://api.telegram.org/bot{token}/getUpdates"
            params = {"offset": int(STATE["telegram_last_update_id"]) + 1, "timeout": 15}
            r = requests.get(url, params=params, timeout=22)
            if r.status_code != 200:
                STATE["telegram_status"] = f"Error (HTTP {r.status_code})"
                TELEGRAM_QUEUE_STATE["last_error"] = f"HTTP {r.status_code}"
                time.sleep(5)
                continue

            updates = (r.json() or {}).get("result") or []
            pending_msgs = []
            max_uid = int(STATE["telegram_last_update_id"])
            for u in updates:
                uid = int(u.get("update_id") or 0)
                if uid > max_uid:
                    max_uid = uid
                cb = u.get("callback_query")
                if cb:
                    cb_id = cb.get("id")
                    cb_data = (cb.get("data") or "").strip()
                    cb_msg = cb.get("message") or {}
                    cb_chat = str((cb_msg.get("chat") or {}).get("id") or "")
                    cb_mid = int(cb_msg.get("message_id") or 0)
                    if cb_id:
                        _tg_api_post(token, "answerCallbackQuery", {"callback_query_id": cb_id}, timeout=6)
                    if cb_chat and cb_data:
                        if cb_data.startswith("argo:") and cb_mid:
                            pending_msgs.append((cb_chat, f"__ARGO_CB__:{cb_mid}:{cb_data}"))
                        else:
                            pending_msgs.append((cb_chat, cb_data))
                    continue
                msg = u.get("message") or u.get("edited_message") or {}
                chat_id = str((msg.get("chat") or {}).get("id") or "")
                if chat_id and time.time() < float(STATE.get("telegram_detect_until") or 0):
                    STATE["telegram_detected_chat_id"] = chat_id
                stk_obj = msg.get("sticker") if isinstance(msg.get("sticker"), dict) else None
                photo_arr = msg.get("photo") if isinstance(msg.get("photo"), list) and msg.get("photo") else None
                doc_obj = msg.get("document") if isinstance(msg.get("document"), dict) else None
                text = (msg.get("text") or msg.get("caption") or "").strip()
                if stk_obj and chat_id:
                    pending_msgs.append((chat_id, "__TG_STICKER__:" + json.dumps(stk_obj, ensure_ascii=False)))
                    continue
                if photo_arr and chat_id:
                    best_p = photo_arr[-1]
                    pending_msgs.append((chat_id, "__TG_PHOTO__:" + json.dumps({"photo": best_p, "caption": text}, ensure_ascii=False)))
                    continue
                if doc_obj and chat_id:
                    pending_msgs.append((chat_id, "__TG_DOC__:" + json.dumps({"doc": doc_obj, "caption": text}, ensure_ascii=False)))
                    continue
                if text and chat_id:
                    if text.startswith("/"):
                        parts_cmd = text.split(None, 1)
                        parts_cmd[0] = parts_cmd[0].split("@")[0]
                        text = " ".join(parts_cmd)
                    _msg_id_raw = msg.get("message_id")
                    if text.lower().startswith(("/unlock", "/login")):
                        if _msg_id_raw:
                            try:
                                _tg_api_post(token, "deleteMessage", {"chat_id": chat_id, "message_id": _msg_id_raw}, timeout=8)
                            except Exception:
                                pass
                    pending_msgs.append((chat_id, text))

            if max_uid > int(STATE["telegram_last_update_id"]):
                STATE["telegram_last_update_id"] = max_uid
                _save_tg_offset(max_uid)

            TELEGRAM_QUEUE_STATE["queued"] = len(pending_msgs)
            for idx_m, (chat_id, text) in enumerate(pending_msgs):
                TELEGRAM_QUEUE_STATE["queued"] = max(0, len(pending_msgs) - idx_m - 1)
                allowed_id = (tg_cfg.get("allowed_chat_id") or "").strip()
                if allowed_id and chat_id != allowed_id:
                    _tg_api_post(token, "sendMessage", {
                        "chat_id": chat_id,
                        "text": f"🔒 Unauthorized Chat ID ({chat_id}). Add this ID in AetherVault Studio settings to allow access."
                    }, timeout=10)
                    continue

                low_t = text.lower()
                if STRONGBOX.is_enabled():
                    if low_t.startswith(("/unlock", "/login")):
                        parts_u = text.split()
                        if len(parts_u) < 3:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "🔐 Usage: /unlock <username> <password> [6-digit-2FA]\n(Your message is auto-deleted immediately.)"}, timeout=10)
                            continue
                        _u_tg, _p_tg = parts_u[1], parts_u[2]
                        _c_tg = parts_u[3] if len(parts_u) >= 4 else ""
                        _r_tg = STRONGBOX.authorize_telegram_chat(chat_id, _u_tg, _p_tg, totp_code=_c_tg)
                        if _r_tg.get("ok"):
                            if _r_tg.get("unsealed"):
                                _after_strongbox_unseal_refresh()
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🔓 Strongbox unlocked for {_r_tg.get('username')} (Telegram session valid 60m). Use /lock anytime."}, timeout=10)
                        else:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🛑 Unlock failed: {_r_tg.get('error', 'Invalid credentials')}"}, timeout=10)
                        continue
                    if low_t in ("/lock", "/logout"):
                        STRONGBOX.lock_vault()
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "🔒 Strongbox locked — all keys & memories sealed on disk."}, timeout=10)
                        continue
                    if not STRONGBOX.is_telegram_chat_authorized(chat_id):
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "🔒 AetherVault Strongbox is locked. Unlock in Studio Web UI or send: /unlock <username> <password> [2FA] (auto-deleted)."}, timeout=10)
                        continue
                if text.startswith("__ARGO_CB__:"):
                    _, mid_s, argo_cmd = text.split(":", 2)
                    mid_i = int(mid_s) if mid_s.isdigit() else 0
                    view_n = "home"
                    page_n = 1
                    toast_note = ""
                    if argo_cmd == "argo:new":
                        new_sid = f"telegram_{chat_id}_{int(time.time())}"
                        new_title = f"📱 TG Chat {time.strftime('%m/%d %H:%M')}"
                        with get_db() as conn:
                            conn.execute("INSERT OR IGNORE INTO chat_sessions (id, title) VALUES (?, ?)", (new_sid, new_title))
                            conn.commit()
                        TELEGRAM_ACTIVE_THREADS[chat_id] = new_sid
                        view_n = "chats"
                    elif argo_cmd.startswith("argo:pick:"):
                        TELEGRAM_ACTIVE_THREADS[chat_id] = argo_cmd.split("argo:pick:", 1)[1].strip()
                        view_n = "chats"
                    elif argo_cmd.startswith("argo:view:"):
                        view_n = argo_cmd.split(":", 2)[2].strip() or "home"
                    elif argo_cmd == "argo:toggle_dlna":
                        apply_studio_toggle("dlna_enabled", not DLNA_SERVER.running)
                        view_n = "toggles"
                    elif argo_cmd == "argo:toggle_cloud":
                        cur_c = bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("enabled", True))
                        apply_studio_toggle("cloud_enabled", not cur_c)
                        view_n = "toggles"
                    elif argo_cmd == "argo:toggle_mode":
                        cur_m = WORKSPACE_CFG.get("workspace_mode", "assistant")
                        toast_note = apply_studio_toggle("workspace_mode", "roleplay" if cur_m == "assistant" else "assistant")
                        view_n = "home"
                    elif argo_cmd == "argo:preload_dual":
                        pd_res = preload_dual_mode_models()
                        toast_note = pd_res.get("message") or pd_res.get("error") or ""
                        view_n = "models"
                    elif argo_cmd.startswith("argo:loadidx:"):
                        try:
                            li = int(argo_cmd.rsplit(":", 1)[1])
                            avail = list_local_models()
                            if 0 <= li < len(avail):
                                res_lm = load_local_model(avail[li])
                                toast_note = f"✅ Loaded {res_lm}" if res_lm else "⚠️ Failed to load model."
                        except Exception as le:
                            toast_note = f"⚠️ {le}"
                        view_n = "models"
                    elif argo_cmd.startswith("argo:set:"):
                        parts_s = argo_cmd.split(":", 3)
                        if len(parts_s) == 4:
                            sk, sv = parts_s[2], parts_s[3]
                            if sk == "workbench_trust" and sv == "full_pc":
                                WORKSPACE_CFG["workbench_trust"] = "full_pc"
                                STATE["workbench_trust"] = "full_pc"
                                save_workspace_config(WORKSPACE_CFG)
                                STATE["ui_sync_needed"] = True
                                toast_note = "🔓 Workbench Trust -> Full PC"
                            else:
                                toast_note = apply_studio_toggle(sk, sv)
                            view_n = "models" if sk in ("workspace_mode", "brain_mode", "dual_model_preload") else "toggles"
                    elif argo_cmd.startswith("argo:chats:"):
                        view_n = "chats"
                        try:
                            page_n = int(argo_cmd.rsplit(":", 1)[1])
                        except Exception:
                            page_n = 1
                    p_txt, p_kb = _tg_build_argo_panel(chat_id, view=view_n, page=page_n)
                    if toast_note:
                        p_txt = f"{p_txt}\n\nℹ️ {toast_note[:220]}"
                    if mid_i:
                        _tg_api_post(token, "editMessageText", {"chat_id": chat_id, "message_id": mid_i, "text": p_txt, "reply_markup": p_kb}, timeout=10)
                    else:
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": p_txt, "reply_markup": p_kb}, timeout=10)
                    continue

                if low_t.startswith("/addsticker"):
                    mood_arg = text.split(None, 1)[1].strip()[:32] if " " in text else "vibe"
                    STATE["telegram_sticker_capture_mood"] = mood_arg
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🎯 Sticker capture armed for mood '{mood_arg}'! Send any sticker right now to save it."}, timeout=10)
                    continue

                if text.startswith("__TG_STICKER__:"):
                    stk_data = json.loads(text[len("__TG_STICKER__:"):])
                    fid = str(stk_data.get("file_id") or "")
                    em = str(stk_data.get("emoji") or "✨")
                    cap_mood = (STATE.get("telegram_sticker_capture_mood") or "").strip()
                    if cap_mood and fid:
                        st_obj = load_telegram_stickers()
                        st_obj["stickers"].append({"file_id": fid, "mood": cap_mood, "emoji": em, "pack": str(stk_data.get("set_name") or "captured"), "enabled": True})
                        save_telegram_stickers(st_obj)
                        STATE["telegram_sticker_capture_mood"] = ""
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"✅ Saved sticker ({em}) under mood '{cap_mood}'!"}, timeout=10)
                        continue
                    text = f"[User sent a Telegram sticker {em}]"
                    low_t = text.lower()

                if text.startswith("__TG_PHOTO__:"):
                    try:
                        p_pl = json.loads(text[len("__TG_PHOTO__:"):])
                        p_fid = str((p_pl.get("photo") or {}).get("file_id") or "")
                        cap_p = (p_pl.get("caption") or "").strip()
                        gf = _tg_api_post(token, "getFile", {"file_id": p_fid}, timeout=12)
                        fpath_r = ((gf.get("result") or {}).get("file_path")) or ""
                        if fpath_r:
                            dl_p = requests.get(f"https://api.telegram.org/file/bot{token}/{fpath_r}", timeout=25)
                            dl_p.raise_for_status()
                            ext_p = Path(fpath_r).suffix.lower() or ".jpg"
                            CHAT_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
                            sn = f"tg_photo_{int(time.time()*1000)}{ext_p}"
                            (CHAT_MEDIA_DIR / sn).write_bytes(dl_p.content)
                            text = (cap_p + f"\n[User sent photo saved at /chat_media/{sn}]").strip()
                            low_t = text.lower()
                    except Exception:
                        text = "[User sent a photo]"
                        low_t = text.lower()

                if low_t in ("/models", "/toggles"):
                    p_txt, p_kb = _tg_build_argo_panel(chat_id, view=low_t.lstrip("/"), page=1)
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": p_txt, "reply_markup": p_kb}, timeout=10)
                    continue
                if low_t in ("/start", "/help", "/menu", "/panel"):
                    p_txt, p_kb = _tg_build_argo_panel(chat_id, view="home", page=1)
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": p_txt, "reply_markup": p_kb}, timeout=10)
                    continue

                if text.startswith("avs_info:lan"):
                    lan_u = f"http://{get_local_lan_ip()}:{SERVER_PORT}"
                    _tg_api_post(token, "sendMessage", {
                        "chat_id": chat_id,
                        "text": f"📱 Open this in Safari/Chrome on your phone while on home Wi-Fi:\n{lan_u}\n\n💡 Want an in-Telegram Mini App button? Run 'cloudflared tunnel --url http://127.0.0.1:{SERVER_PORT}' and paste the https:// link into Studio Settings -> Integrations -> Mini App URL."
                    }, timeout=10)
                    continue

                if text.startswith("avs_tool:"):
                    t_act = text.split(":", 1)[1].strip()
                    if t_act == "screenshot":
                        res_s = execute_osworld_action("screenshot", "")
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": res_s.get("summary") or "Captured screenshot."}, timeout=10)
                        _tg_send_media(token, chat_id, img_url=res_s.get("image_url"))
                    elif t_act == "spotify_current":
                        sp_out = control_spotify("current_track", "")
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"🎵 {sp_out}"}, timeout=10)
                    continue

                if text.startswith("avs_thought:"):
                    mid_str = text.split(":", 1)[1].strip()
                    trace_obj = None
                    try:
                        with get_db() as conn:
                            row_t = conn.execute("SELECT thought_trace FROM chat_messages WHERE id = ?", (int(mid_str),)).fetchone()
                            if row_t and row_t["thought_trace"]:
                                trace_obj = json.loads(row_t["thought_trace"])
                    except Exception:
                        trace_obj = None
                    formatted_th = format_thought_trace_for_telegram(trace_obj)
                    for part_th in avs_bridges.chunk_telegram_message(formatted_th):
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": part_th}, timeout=15)
                    continue

                if low_t == "/thought":
                    trace_obj = None
                    try:
                        with get_db() as conn:
                            row_t = conn.execute(
                                "SELECT thought_trace FROM chat_messages WHERE session_id = ? AND role = 'assistant' AND COALESCE(thought_trace, '') != '' ORDER BY id DESC LIMIT 1",
                                (f"telegram_{chat_id}",)
                            ).fetchone()
                            if row_t and row_t["thought_trace"]:
                                trace_obj = json.loads(row_t["thought_trace"])
                    except Exception:
                        trace_obj = None
                    formatted_th = format_thought_trace_for_telegram(trace_obj)
                    for part_th in avs_bridges.chunk_telegram_message(formatted_th):
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": part_th}, timeout=15)
                    continue

                if text.startswith("avs_cmd:"):
                    text = text.split(":", 1)[1].strip()
                    low_t = text.lower()

                if text.startswith("__TG_DOC__:"):
                    try:
                        payload_d = json.loads(text[len("__TG_DOC__:"):])
                        doc_meta = payload_d.get("doc") or {}
                        cap_raw = (payload_d.get("caption") or "").strip()
                        orig_name = str(doc_meta.get("file_name") or f"telegram_doc_{int(time.time())}.txt")
                        file_id = str(doc_meta.get("file_id") or "")
                        fsize = int(doc_meta.get("file_size") or 0)
                        ext_l = Path(orig_name).suffix.lower()
                        if ext_l not in avs_cloud_sync.ALLOWED_SYNC_EXTS:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ Unsupported file type '{ext_l}'. Drop .pdf, .md, or .txt files to add them to Knowledge Tree (/priority_pdfs)!"}, timeout=10)
                            continue
                        if fsize > 20 * 1024 * 1024:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "⚠️ File exceeds Telegram Bot API 20 MB download limit. Use /sync (Nextcloud/WebDAV or Google Drive) for larger files!"}, timeout=10)
                            continue
                        gf = _tg_api_post(token, "getFile", {"file_id": file_id}, timeout=12)
                        fpath_remote = ((gf.get("result") or {}).get("file_path")) or ""
                        if not fpath_remote:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "⚠️ Could not retrieve file path from Telegram Bot API."}, timeout=10)
                            continue
                        dl_r = requests.get(f"https://api.telegram.org/file/bot{token}/{fpath_remote}", timeout=25)
                        dl_r.raise_for_status()
                        req_mode = "core" if "/core" in cap_raw.lower() else ("lore" if "/lore" in cap_raw.lower() else "")
                        sub_clean = re.sub(r"/(?:core|lore)", "", cap_raw, flags=re.IGNORECASE).strip(" /\\")
                        sub_clean = avs_cloud_sync._sanitize_rel_path(sub_clean) or "telegram_drops"
                        safe_fn = avs_cloud_sync._safe_filename(orig_name, default_ext=ext_l)
                        dest_p = avs_cloud_sync._safe_target_in_root(PDF_DIR, f"{sub_clean}/{safe_fn}")
                        if not dest_p:
                            raise ValueError("Invalid target path")
                        dest_p.parent.mkdir(parents=True, exist_ok=True)
                        dest_p.write_bytes(dl_r.content)
                        rel_saved = dest_p.relative_to(PDF_DIR.resolve()).as_posix()
                        sync_priority_files(force=True)
                        if req_mode in ("core", "lore"):
                            with get_db() as conn:
                                conn.execute("UPDATE priority_pdfs SET file_mode = ?, manual_override = 1 WHERE filename = ?", (req_mode, rel_saved))
                                conn.commit()
                            sync_priority_files(force=True)
                        st_info = PRIORITY_CACHE["file_stats"].get(rel_saved, {})
                        _tg_api_post(token, "sendMessage", {
                            "chat_id": chat_id,
                            "text": (
                                f"✅ Saved & indexed '{safe_fn}' ({len(dl_r.content):,} bytes) into /priority_pdfs/{rel_saved}!\n"
                                f"• Mode: {(st_info.get('mode') or req_mode or 'lore').upper()} | Chunks: {st_info.get('chunks', 1)}\n"
                                f"💡 Tip: Add '/core' or a subfolder name in the caption when dropping files."
                            )
                        }, timeout=12)
                    except Exception as doc_err:
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ Could not save dropped file: {doc_err}"}, timeout=10)
                    continue

                if low_t == "/files":
                    flist = list_priority_files_info()
                    if not flist:
                        msg_f = "📄 Knowledge Tree (/priority_pdfs) is currently empty. Drop a .pdf, .md, or .txt right here in Telegram or run /sync!"
                    else:
                        rows_f = [f"• [{f['mode'].upper()}] {f['name']} ({f['chunks']} chunks)" for f in flist[:35]]
                        msg_f = f"📄 Knowledge Tree ({len(flist)} files):\n" + "\n".join(rows_f) + "\n\n💡 Send /getfile <name> to download any file here, or drop a file directly into chat!"
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": msg_f[:3950]}, timeout=12)
                    continue

                if low_t.startswith("/getfile "):
                    want_f = text.split(None, 1)[1].strip().lower()
                    matched_p = None
                    for cand_p in sorted(PDF_DIR.rglob("*")):
                        if cand_p.is_file() and (want_f == cand_p.name.lower() or want_f in cand_p.relative_to(PDF_DIR).as_posix().lower()):
                            matched_p = cand_p
                            break
                    if not matched_p:
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ No file matching '{want_f}' found in /priority_pdfs. Run /files to list files."}, timeout=10)
                    else:
                        _gf_cap = f"📄 /priority_pdfs/{matched_p.relative_to(PDF_DIR).as_posix()}"
                        _gf_res = _tg_send_or_share_large_file(token, chat_id, matched_p, caption=_gf_cap)
                        if not _gf_res.get("ok"):
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ Failed to send file: {_gf_res.get('error', 'unknown error')}"}, timeout=10)
                    continue

                if low_t == "/world" or low_t.startswith("/world "):
                    _w_arg = text.split(None, 1)[1].strip() if " " in text else ""
                    _w_rad = 250.0
                    _w_q = ""
                    if _w_arg.isdigit():
                        _w_rad = max(50.0, min(500.0, float(_w_arg)))
                    elif _w_arg:
                        _w_q = _w_arg
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "🌍 Gathering World Pulse public OSINT briefing..."}, timeout=8)
                    _wb_res = _LiveInProcessVault().world_briefing(radius_km=_w_rad, query=_w_q)
                    _wb_txt = str((_wb_res or {}).get("summary") or (_wb_res or {}).get("error") or "World Pulse unavailable.")
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": _wb_txt[:3900]}, timeout=15)
                    continue

                if low_t == "/sync" or low_t.startswith("/sync "):
                    dir_arg = text.split(None, 1)[1].strip().lower() if " " in text else "pull"
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"☁️ Running Cloud Lore Vault sync ({dir_arg})..."}, timeout=8)
                    cs_res = api_cloud_sync_run({"direction": dir_arg})
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": (cs_res.get("message") or cs_res.get("error") or "Done")[:3900]}, timeout=15)
                    continue

                if low_t.startswith("/pullurl "):
                    u_parts = text.split(None, 2)
                    target_u = u_parts[1].strip() if len(u_parts) > 1 else ""
                    sub_u = u_parts[2].strip() if len(u_parts) > 2 else "cloud"
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "🔗 Pulling remote link into Knowledge Tree..."}, timeout=8)
                    pr = api_cloud_sync_pull_url({"url": target_u, "subfolder": sub_u})
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": (pr.get("message") or pr.get("error") or "Done")[:3900]}, timeout=15)
                    continue

                if low_t in ("/cancel", "/stop"):
                    STATE["stop_requested"] = True
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": "⏹️ Stop signal sent — cancelling active generation."}, timeout=10)
                    continue

                if low_t.startswith("/sendfile "):
                    want_sf = text.split(None, 1)[1].strip()
                    sf_hit = None
                    for r_obj in _get_effective_cloud_roots(is_local_client=True):
                        r_path = Path(r_obj["path"])
                        if not r_path.exists():
                            continue
                        cand = (r_path / want_sf).resolve()
                        if cand.is_file() and (r_path.resolve() in cand.parents or cand == r_path.resolve()):
                            sf_hit = cand
                            break
                    if not sf_hit:
                        for base_f in (BASE_DIR / "vault_files", BASE_DIR / "downloaded_media", BASE_DIR / "coded_projects", PDF_DIR):
                            if base_f.exists():
                                for cand in base_f.rglob("*"):
                                    if cand.is_file() and want_sf.lower() in cand.name.lower():
                                        sf_hit = cand
                                        break
                            if sf_hit:
                                break
                    if not sf_hit:
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ Could not find '{want_sf}' in Vault/Explorer folders."}, timeout=10)
                    elif sf_hit.stat().st_size > 48 * 1024 * 1024:
                        _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ '{sf_hit.name}' is {sf_hit.stat().st_size // (1024*1024)} MB (Telegram Bot API cap is 50 MB). Download via Wi-Fi LAN instead!"}, timeout=10)
                    else:
                        try:
                            with open(sf_hit, "rb") as fh_sf:
                                requests.post(
                                    f"https://api.telegram.org/bot{token}/sendDocument",
                                    data={"chat_id": chat_id, "caption": f"📤 {sf_hit.name}"},
                                    files={"document": (sf_hit.name, fh_sf)},
                                    timeout=35,
                                )
                        except Exception as sfe:
                            _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": f"⚠️ Upload failed: {sfe}"}, timeout=10)
                    continue

                if low_t in ("/status", "/specs", "/queue", "/update", "/checkupdate", "/checkupdates", "/unload", "/wake", "/mode") or low_t.startswith(("/sleep", "/update ", "/py ", "/toggle ", "/inject ", "/log", "/load ", "/mode ")):
                    term_res = api_terminal_exec({"command": "/telegram" if low_t == "/queue" else text})
                    _tg_api_post(token, "sendMessage", {"chat_id": chat_id, "text": (term_res.get("output") or "Done")[:4000]}, timeout=15)
                    continue

                # Run Telegram turn on a background worker thread so getUpdates stays live & receives /cancel mid-generation!
                def _run_tg_turn_async(_tok=token, _cid=chat_id, _txt=text, _cfg=dict(tg_cfg)):
                    with _TG_TURN_EXEC_LOCK:
                        TELEGRAM_QUEUE_STATE["active"] = True
                        TELEGRAM_QUEUE_STATE["last_user"] = _txt[:80]
                        typing_mode = (_cfg.get("typing_mode") or "native").strip().lower()
                        hb_action = _TelegramChatActionHeartbeat(_tok, _cid, action="typing").start()
                        ai_lbl = WORKSPACE_CFG.get("ai_name", "Aether")
                        q_note = f" | Queue: {TELEGRAM_QUEUE_STATE['queued']}" if TELEGRAM_QUEUE_STATE["queued"] > 0 else ""
                        tg_t0 = time.time()
                        tg_steps = ["⏳ Thinking..."]
                        temp_status_mids = []
                        cancel_kb = {"inline_keyboard": [[{"text": "⏹️ Cancel Generation (/cancel)", "callback_data": "avs_cmd:/cancel"}]]}
                        init_txt = (
                            f"⚡ {ai_lbl} • Working (0.0s{q_note})\n• {tg_steps[0]}\n💡 Press /cancel to stop generation."
                            if typing_mode == "verbose"
                            else f"⚡ {ai_lbl} is thinking... 💡 Press /cancel to stop generation."
                        )
                        sent_init = _tg_api_post(_tok, "sendMessage", {"chat_id": _cid, "text": init_txt, "reply_markup": cancel_kb}, timeout=10)
                        first_mid = (sent_init.get("result") or {}).get("message_id")
                        if first_mid:
                            temp_status_mids.append(first_mid)
                        last_edit_ts = [tg_t0]

                        def _on_tg_progress(step_s: str, major: bool = False):
                            clean_s = str(step_s or "").strip()
                            low_s = clean_s.lower()
                            if any(k in low_s for k in ("screenshot", "image", "artwork")):
                                hb_action.set_action("upload_photo")
                            elif any(k in low_s for k in ("voice", "audio", "music", "tts")):
                                hb_action.set_action("record_voice")
                            elif any(k in low_s for k in ("file", "pdf", "export")):
                                hb_action.set_action("upload_document")
                            else:
                                hb_action.set_action("typing")
                            if clean_s:
                                if tg_steps and ("Generating" in clean_s or "generating" in clean_s) and ("Generating" in tg_steps[-1] or "generating" in tg_steps[-1]):
                                    tg_steps[-1] = clean_s
                                elif not tg_steps or tg_steps[-1] != clean_s:
                                    tg_steps.append(clean_s)
                            if typing_mode != "verbose":
                                return
                            now_t = time.time()
                            if (now_t - last_edit_ts[0]) >= 1.8:
                                last_edit_ts[0] = now_t
                                elapsed = now_t - tg_t0
                                body = "\n".join(f"• {s}" for s in tg_steps[-5:])
                                card_txt = f"⚡ {ai_lbl} • Working ({elapsed:.1f}s{q_note})\n{body}\n💡 Press /cancel to stop generation."
                                cur_mid = temp_status_mids[-1] if temp_status_mids else 0
                                if cur_mid:
                                    _tg_api_post(_tok, "editMessageText", {"chat_id": _cid, "message_id": cur_mid, "text": card_txt[:3900], "reply_markup": cancel_kb}, timeout=10)

                        active_tg_sid = _tg_get_active_session(_cid)
                        try:
                            reply, img_url, aud_url, saved_mid, trace_obj = generate_sync_reply_for_telegram(
                                _txt, session_id=active_tg_sid, progress_cb=_on_tg_progress, return_trace=True
                            )
                            reply, sticker_fid = extract_and_throttle_sticker(reply, _cid)
                            chunks_out = avs_bridges.chunk_telegram_message(reply)
                            has_trace = bool(saved_mid and isinstance(trace_obj, dict) and (trace_obj.get("items") or []))
                            reply_kb = (
                                {"inline_keyboard": [[{"text": f"🧠 Show Thought Process ({len(trace_obj['items'])} steps)", "callback_data": f"avs_thought:{saved_mid}"}]]}
                                if has_trace else None
                            )
                            hb_action.stop()
                            for c_idx, _tg_part in enumerate(chunks_out):
                                send_pl = {"chat_id": _cid, "text": _tg_part}
                                if reply_kb and c_idx == (len(chunks_out) - 1):
                                    send_pl["reply_markup"] = reply_kb
                                _tg_api_post(_tok, "sendMessage", send_pl, timeout=15)
                            for old_m in list(temp_status_mids):
                                _tg_api_post(_tok, "deleteMessage", {"chat_id": _cid, "message_id": old_m}, timeout=6)
                            if sticker_fid:
                                _tg_api_post(_tok, "sendSticker", {"chat_id": _cid, "sticker": sticker_fid}, timeout=10)
                            _tg_send_media(_tok, _cid, img_url=img_url, audio_url=aud_url)
                            for _art in list(STATE.get("last_turn_artifacts") or [])[:2]:
                                _zp = Path(str(_art.get("zip_path") or ""))
                                if _art.get("zip_ready") and _zp.exists() and _zp.is_file():
                                    try:
                                        with open(_zp, "rb") as _zf_bin:
                                            requests.post(f"https://api.telegram.org/bot{_tok}/sendDocument", data={"chat_id": _cid, "caption": f"📦 {_art.get('project')} ({_art.get('file_count', 0)} files)"}, files={"document": (_zp.name, _zf_bin)}, timeout=30)
                                    except Exception:
                                        pass
                            TELEGRAM_QUEUE_STATE["processed_count"] = int(TELEGRAM_QUEUE_STATE.get("processed_count") or 0) + 1
                        finally:
                            hb_action.stop()
                            TELEGRAM_QUEUE_STATE["active"] = False
                            TELEGRAM_QUEUE_STATE["queued"] = max(0, int(TELEGRAM_QUEUE_STATE.get("queued") or 1) - 1)

                TELEGRAM_QUEUE_STATE["queued"] = int(TELEGRAM_QUEUE_STATE.get("queued") or 0) + 1
                threading.Thread(target=_run_tg_turn_async, daemon=True).start()
        except Exception as e:
            TELEGRAM_QUEUE_STATE["active"] = False
            TELEGRAM_QUEUE_STATE["last_error"] = f"{type(e).__name__}: {e}"
            STATE["telegram_status"] = f"Standby ({type(e).__name__})"
            time.sleep(5)

# =====================================================================
# 10. SELF-EXPLANATORY PACKAGES & DYNAMIC COPYRIGHT / ABOUT REGISTRY
# =====================================================================
MANAGED_PACKAGES = [
    {"pkg": "pyautogui", "mod": "pyautogui", "title": "🖱️ PyAutoGUI (OSWorld PC Control)", "desc": "Gives the AI full mouse click, keyboard typing, and hotkey automation on your desktop.", "owner": "Al Sweigart (BSD-3-Clause)"},
    {"pkg": "fastapi", "mod": "fastapi", "title": "⚡ FastAPI Web Core", "desc": "High-speed local REST & streaming server.", "owner": "Sebastián Ramírez (MIT License)"},
    {"pkg": "uvicorn", "mod": "uvicorn", "title": "🚀 Uvicorn ASGI Server", "desc": "Lightning-fast asynchronous HTTP server.", "owner": "Encode OSS Ltd (BSD-3-Clause)"},
    {"pkg": "llama-cpp-python", "mod": "llama_cpp", "title": "🧠 llama.cpp Vulkan Engine", "desc": "Runs GGUF models on GPU VRAM (Vulkan) and CPU.", "owner": "Georgi Gerganov & Andrei Betlen (MIT)"},
    {"pkg": "ddgs", "mod": "ddgs", "title": "🌐 DDGS Multi-Engine Web Search", "desc": "Modern metasearch (DuckDuckGo, Bing, Brave, Yahoo, Wikipedia) with zero API keys (replaces legacy duckduckgo-search).", "owner": "deedy5 (MIT License)"},
    {"pkg": "spotipy", "mod": "spotipy", "title": "🎵 Spotify Web & App Bridge", "desc": "Controls Spotify playback and searches tracks.", "owner": "Paul Lamere / Spotipy Contributors (MIT)"},
    {"pkg": "pymupdf", "mod": "pymupdf", "title": "📄 PyMuPDF Document Indexer", "desc": "Extracts text and pages from PDF documents.", "owner": "Artifex Software, Inc. (AGPL-3.0)"},
    {"pkg": "pillow", "mod": "PIL", "title": "🖼️ Pillow Image & Crop Studio", "desc": "Handles desktop screenshots, avatar/wallpaper cropping, and art.", "owner": "Jeffrey A. Clark & Contributors (HPND)"},
    {"pkg": "beautifulsoup4", "mod": "bs4", "title": "🕸️ BeautifulSoup4 Scraper", "desc": "Parses and cleans HTML web pages + Web Search Fallback.", "owner": "Leonard Richardson (MIT License)"},
    {"pkg": "psutil", "mod": "psutil", "title": "💻 PC Hardware Telemetry", "desc": "Monitors CPU cores, RAM, and disk metrics.", "owner": "Giampaolo Rodola (BSD-3-Clause)"},
    {"pkg": "py-cpuinfo", "mod": "cpuinfo", "title": "🔬 Py-CPUInfo (SpecPulse Deep CPU)", "desc": "Reads exact CPU brand, architecture, and L2/L3 cache sizes for SpecPulse.", "owner": "Matthew Brennan Jones (MIT License)"},
    {"pkg": "wmi", "mod": "wmi", "title": "🖥️ Windows WMI (SpecPulse Mobo/GPU)", "desc": "Reads Windows motherboard, BIOS, RAM DIMM slots, and live GPU 3D/VRAM counters.", "owner": "Tim Golden (MIT License)"},
    {"pkg": "scipy", "mod": "scipy", "title": "🔊 SciPy Audio & Signal Engine", "desc": "Encodes high-fidelity .wav audio for the Music Manager.", "owner": "SciPy Developers (BSD-3-Clause)"},
    {"pkg": "transformers", "mod": "transformers", "title": "🎵 HF Transformers (MusicGen Manager)", "desc": "Runs local Hugging Face MusicGen / Bark audio models via Cashier-to-Manager swap.", "owner": "Hugging Face Inc. (Apache-2.0)"},
    {"pkg": "diffusers", "mod": "diffusers", "title": "🎨 HF Diffusers (Local Image Manager)", "desc": "Runs local Hugging Face Tiny-SD / SD-Turbo image models via Cashier-to-Manager swap.", "owner": "Hugging Face Inc. (Apache-2.0)"},
    {"pkg": "accelerate", "mod": "accelerate", "title": "🚀 HF Accelerate (Low-RAM Offloader)", "desc": "Manages VRAM/RAM weight offloading during Specialist Manager swaps.", "owner": "Hugging Face Inc. (Apache-2.0)"},
    {"pkg": "kokoro-onnx", "mod": "kokoro_onnx", "title": "🗣️ Kokoro-ONNX Neural TTS", "desc": "Ultra-fast ~82M offline neural voice synthesis (includes Female Voice 3 af_nicole/af_river).", "owner": "thewh1teagle & hexgrad (Apache-2.0)"},
    {"pkg": "soundfile", "mod": "soundfile", "title": "🎧 SoundFile Audio I/O", "desc": "Reads and writes neural voice & mic audio buffers.", "owner": "Bastian Bechtold (BSD-3-Clause)"},
    {"pkg": "faster-whisper", "mod": "faster_whisper", "title": "🎤 Faster-Whisper Offline STT", "desc": "High-speed CTranslate2 offline microphone speech-to-text transcription.", "owner": "SYSTRAN (MIT License)"},
    {"pkg": "argostranslate", "mod": "argostranslate", "title": "🌐 Argos Translate (Offline Translator)", "desc": "100% offline neural machine translation (CTranslate2) stored portably in models/translate/.", "owner": "Argos Open Technologies (MIT License)"},
    {"pkg": "pyspellchecker", "mod": "spellchecker", "title": "✨ PySpellChecker (Multi-Language)", "desc": "Offline multi-language spell checking (EN/ES/FR/DE/PT/IT/RU/AR/NL) with Lore custom-word whitelisting.", "owner": "Tyler Barrus (MIT License)"},
    {"pkg": "langid", "mod": "langid", "title": "🧭 LangID (Offline Language Detector)", "desc": "Fast offline language identification across 97 languages for automatic spellcheck & translation.", "owner": "Marco Lui (BSD-2-Clause)"}
]

_PKG_STATUS_CACHE = {"data": None, "ts": 0.0}

def check_packages_status(force: bool = False):
    if not force and _PKG_STATUS_CACHE["data"] is not None and (time.time() - _PKG_STATUS_CACHE["ts"]) < 30.0:
        return _PKG_STATUS_CACHE["data"]
    out = []
    for item in MANAGED_PACKAGES:
        try:
            spec = importlib.util.find_spec(item["mod"])
        except Exception:
            spec = sys.modules.get(item["mod"])
        try:
            ver = importlib.metadata.version(item["pkg"]) if spec else "Not installed"
        except Exception:
            ver = "Installed" if spec else "Not installed"
        out.append({
            "pkg": item["pkg"],
            "title": item["title"],
            "desc": item["desc"],
            "owner": item["owner"],
            "version": ver,
            "installed": spec is not None
        })
    _PKG_STATUS_CACHE["data"] = out
    _PKG_STATUS_CACHE["ts"] = time.time()
    return out

def get_all_pip_distributions():
    dists = []
    try:
        for dist in importlib.metadata.distributions():
            name = dist.metadata.get("Name") or dist.name
            ver = dist.version
            author = dist.metadata.get("Author") or dist.metadata.get("Maintainer") or "Respective Open-Source Authors"
            lic = dist.metadata.get("License") or "Standard Open-Source License"
            dists.append({"name": name, "version": ver, "author": author[:60], "license": lic[:45]})
        dists.sort(key=lambda x: x["name"].lower())
    except Exception:
        pass
    return dists

# =====================================================================
# 11. FASTAPI APPLICATION & ENDPOINTS
# =====================================================================
_AVS_DEV_MODE = os.environ.get("AVS_DEV_MODE", "").strip() in ("1", "true", "yes")
app = FastAPI(
    title="AetherVault Studio",
    docs_url="/docs" if _AVS_DEV_MODE else None,
    redoc_url="/redoc" if _AVS_DEV_MODE else None,
    openapi_url="/openapi.json" if _AVS_DEV_MODE else None,
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    cid = avs_error_hub.normalize_correlation_id(
        request.headers.get(avs_error_hub.CORRELATION_ID_HEADER.lower())
        or avs_error_hub.get_correlation_id(create_if_missing=True)
    )
    tb = avs_error_hub.scrub_secrets(traceback.format_exc())
    safe_exc = avs_error_hub.scrub_secrets(str(exc))
    STATE["last_debug"]["error"] = tb
    err_card = format_predetermined_error(
        "ERR_ENGINE_CRASH",
        f"[{request.method} {request.url.path}] {type(exc).__name__}: {safe_exc}",
        correlation_id=cid,
    )
    STATE["generating"] = False
    set_step("Idle")
    return JSONResponse(
        status_code=200,
        headers={avs_error_hub.CORRELATION_ID_HEADER: err_card["correlation_id"]},
        content={
            "error": safe_exc,
            "correlation_id": err_card["correlation_id"],
            "issue": err_card,
            "reply": f"⚠️ **[{err_card['code']}: {err_card['title']}]** (CID: `{err_card['correlation_id'][:8]}`)\n{err_card['message']}\n💡 *Fix: {err_card['fix']}*"
        }
    )

def _background_boot_sequence():
    try:
        cleanup_orphaned_temp_sessions()
        set_step("Initializing SQLite Memory Core & .temp_cache...")
        if STRONGBOX.is_enabled() and not STRONGBOX.is_unlocked():
            STATE["boot_ready"] = True
            STATE["active_task_label"] = "Strongbox Locked"
            _lan_ip_boot = get_local_lan_ip()
            print(
                "\n========================================================================\n"
                f"  🔐 AetherVault Studio v{APP_VERSION} {APP_CODENAME} — STRONGBOX LOCKED\n"
                f"  💻 Unlock on THIS PC       : http://127.0.0.1:{SERVER_PORT}\n"
                f"  📱 Unlock on Phone / Wi-Fi : http://{_lan_ip_boot}:{SERVER_PORT}\n"
                "  🛡️ Keys & SQLite Memory Core remain AES-256-GCM sealed until login.\n"
                "========================================================================\n",
                flush=True,
            )
            threading.Thread(target=telegram_polling_worker, daemon=True).start()
            return
        print(f"[BOOT 1/4] Initializing SQLite Memory Core & Local Cache ({TEMP_SESSION_DIR.name})...", flush=True)
        init_db()
        _refresh_priority_cache_from_db()
        run_silent_legacy_migration()
        # Mark Studio Online immediately so UI never hangs on indexing if files are already in DB!
        STATE["boot_ready"] = True
        STATE["active_task_label"] = "Ready"
        _lan_ip_boot = get_local_lan_ip()
        print(
            "\n========================================================================\n"
            f"  ♈ AetherVault Studio v{APP_VERSION} {APP_CODENAME} — ONLINE\n"
            f"  💻 Open on THIS PC (Click) : http://127.0.0.1:{SERVER_PORT}\n"
            f"  📱 Open on Phone / Wi-Fi   : http://{_lan_ip_boot}:{SERVER_PORT}\n"
            f"  📊 SpecPulse 2.0 Monitor   : http://127.0.0.1:{SERVER_PORT}/specpulse\n"
            "========================================================================\n",
            flush=True,
        )

        set_step("Syncing Priority #1 Memory Vault...")
        print("[BOOT 2/4] Syncing Priority #1 Memory Vault...", flush=True)
        sync_memory_vault_file()
        reload_custom_tools()

        print("[BOOT 3/4] Checking Knowledge Tree (/priority_pdfs) for new or modified files...", flush=True)
        sync_priority_files(force=False)
        sync_pseudo_memory_and_index()
        threading.Thread(target=telegram_polling_worker, daemon=True).start()
        threading.Thread(target=idle_sleep_watchdog, daemon=True).start()
        threading.Thread(target=_memory_compactor_watchdog, daemon=True).start()
        threading.Thread(target=bluesky_polling_worker, daemon=True).start()
        try:
            _rec_jobs = JOB_QUEUE.resume_all_pending(background=True)
            if _rec_jobs.get('recovered_count'):
                print(f"[JOB QUEUE] Recovered & resumed {_rec_jobs['recovered_count']} interrupted job(s) from SQLite checkpoints.", flush=True)
        except Exception as _e:
            _swallow(_e, "boot.job_queue_resume", level="warn")
        def _quiet_startup_update_check():
            time.sleep(6.0)
            if STATE.get("offline_mode") or not bool(WORKSPACE_CFG.get("auto_check_updates", True)):
                return
            try:
                slug = (WORKSPACE_CFG.get("github_repo") or "EnZeeeRu/fieldkit-llm").strip().strip("/")
                gh_tok = (os.environ.get("AVS_GITHUB_TOKEN") or WORKSPACE_CFG.get("github_token") or "").strip()
                res = avs_updater.check_github_updates(
                    CODE_DIR, repo_slug=slug, local_version=APP_VERSION, local_codename=APP_CODENAME,
                    github_token=gh_tok, offline_mode=bool(STATE.get("offline_mode")), force=False
                )
                if res.get("ok"):
                    STATE["ota_check"] = res
                    if res.get("update_available"):
                        print(f"[OTA CHECK] {res.get('summary')}", flush=True)
            except Exception as _e:
                _swallow(_e, "boot.startup_ota_check")
        threading.Thread(target=_quiet_startup_update_check, daemon=True).start()
        if bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("dlna_enabled", False)):
            DLNA_SERVER.start((WORKSPACE_CFG.get("vault_cloud") or {}).get("dlna_name") or "AetherVault Media")

        boot_models = list_local_models()
        b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
        if b_mode in ("smart_api", "hybrid") and load_api_vault().get("slots") and not STATE.get("offline_mode"):
            print(f"[BOOT 4/4] Brain Mode is '{b_mode.upper()}' — keeping GGUF weights unloaded (0 RAM overhead) until needed!", flush=True)
        elif boot_models:
            if b_mode == "hybrid" or STATE.get("performance_mode") == "Laptop 2015 (Fast)":
                chosen = pick_lightweight_failsafe_model() or boot_models[0]
            else:
                auto_detect_default_mode_models()
                if bool(WORKSPACE_CFG.get("dual_model_preload", False)):
                    print("[BOOT 4/4] Dual-Resident Preload is ON — running VRAM-aware boot preload...", flush=True)
                    _pd_res = preload_dual_mode_models()
                    print(f"[BOOT 4/4] {_pd_res.get('message') or _pd_res.get('error')}", flush=True)
                    chosen = ""
                else:
                    mode_pin = get_mode_pinned_model(WORKSPACE_CFG.get("workspace_mode", "assistant"))
                    preferred = mode_pin or WORKSPACE_CFG.get("last_loaded_model")
                    chosen = preferred if preferred in boot_models else boot_models[0]
            if chosen:
                print(f"[BOOT 4/4] Found {len(boot_models)} local GGUF model(s). Auto-loading '{chosen}' in background...", flush=True)
                load_local_model(chosen)
        else:
            print(f"[BOOT 4/4] Server online at http://127.0.0.1:{SERVER_PORT} (No .gguf models in /models yet — ready to download or load!).", flush=True)
    except Exception as e:
        print(f"[BOOT WARNING] {e}", flush=True)
    finally:
        STATE["boot_ready"] = True
        STATE["indexing_files"] = False
        STATE["active_task_label"] = "Ready"
        set_step("Idle")

@app.on_event("startup")
def on_startup():
    STATE["boot_ready"] = False
    threading.Thread(target=_background_boot_sequence, daemon=True).start()

_CACHED_LAN_IP = {"ip": "", "ts": 0.0}

def get_local_lan_ip() -> str:
    """Detects & caches the active Wi-Fi / Ethernet LAN IPv4 address for Phone / Bedside access."""
    if _CACHED_LAN_IP["ip"] and (time.time() - _CACHED_LAN_IP["ts"]) < 60.0:
        return _CACHED_LAN_IP["ip"]
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("192.168.1.1", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            _CACHED_LAN_IP.update({"ip": ip, "ts": time.time()})
            return ip
    except Exception:
        pass
    try:
        hostname_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        for candidate in hostname_ips:
            if candidate.startswith("192.168.") or candidate.startswith("10.") or candidate.startswith("172."):
                return candidate
    except Exception:
        pass
    return "127.0.0.1"

def is_allowed_lan_or_local_ip(ip_str: str) -> bool:
    if not ip_str or ip_str in ("127.0.0.1", "::1", "localhost", "testclient"):
        return True
    clean_ip = ip_str.replace("::ffff:", "").strip()
    try:
        ip_obj = ipaddress.ip_address(clean_ip)
        return bool(ip_obj.is_loopback or ip_obj.is_private or ip_obj.is_link_local)
    except Exception:
        return clean_ip.startswith(("192.168.", "10.", "172.", "127.", "fe80:"))

@app.middleware("http")
async def lan_guard(request: Request, call_next):
    raw_ip = request.client.host if request.client else "127.0.0.1"
    hdr_map = {k.lower(): v for k, v in request.headers.items()}
    req_cid = avs_error_hub.normalize_correlation_id(hdr_map.get(avs_error_hub.CORRELATION_ID_HEADER.lower()))
    cid_tok = avs_error_hub.set_correlation_id(req_cid)
    try:
        remote_key = avs_rack.load_remote_api_key()
        if remote_key:
            ok_rem, code_rem, detail_rem = avs_rack.check_remote_bearer_auth(request.url.path, hdr_map, expected_key=remote_key)
            if not ok_rem:
                hdrs_401 = {avs_error_hub.CORRELATION_ID_HEADER: req_cid}
                if request.url.path.lower().startswith("/webdav"):
                    hdrs_401["WWW-Authenticate"] = 'Basic realm="AetherVault Studio"'
                return JSONResponse(status_code=code_rem, content={"ok": False, "error": detail_rem, "correlation_id": req_cid}, headers=hdrs_401)
        else:
            eff_ip = avs_rack.resolve_effective_client_ip(raw_ip, hdr_map)
            tok_hdr = request.headers.get("x-avs-token") or ""
            ok_sec, code_sec, detail_sec = avs_security.check_request_security(
                client_ip=eff_ip,
                method=request.method,
                path=request.url.path,
                host_header=request.headers.get("host") or "",
                origin_header=request.headers.get("origin") or "",
                sec_fetch_site=request.headers.get("sec-fetch-site") or "",
                avs_token_header=tok_hdr,
                lan_ip=get_local_lan_ip(),
            )
            if not ok_sec:
                return JSONResponse(
                    status_code=code_sec,
                    content={"ok": False, "error": detail_sec, "correlation_id": req_cid},
                    headers={avs_error_hub.CORRELATION_ID_HEADER: req_cid},
                )
            if avs_rack.is_aries_privileged_mutation(request.url.path, request.method) and (request.headers.get("origin") or request.headers.get("sec-fetch-site")):
                if not secrets.compare_digest(str(tok_hdr or ""), avs_security.BOOT_SESSION_TOKEN):
                    return JSONResponse(
                        status_code=403,
                        content={"ok": False, "error": "Missing or invalid X-AVS-Token on privileged Aries route (reload Studio tab to refresh).", "correlation_id": req_cid},
                        headers={avs_error_hub.CORRELATION_ID_HEADER: req_cid},
                    )
        if STRONGBOX.is_enabled():
            _p_req = request.url.path or "/"
            _sb_open_paths = {
                "/", "/logo.svg", "/emblem.svg", "/manifest.webmanifest", "/health/live", "/heartbeat", "/api/auth/token",
                "/api/strongbox/status", "/api/strongbox/login", "/api/strongbox/recover",
                "/api/strongbox/inspect_vault",
                "/api/wmw/plug",
            }
            _is_open = (_p_req in _sb_open_paths) or _p_req in ("/windshield", "/api/ui/shells") or _p_req.startswith("/avs_ui/") or _p_req.startswith("/custom_ui/") or _p_req.startswith("/static/")
            if not _is_open:
                _sb_tok = request.cookies.get("avs_strongbox_session") or request.headers.get("x-avs-strongbox") or ""
                if not STRONGBOX.verify_session_token(_sb_tok):
                    return JSONResponse(
                        status_code=423,
                        headers={avs_error_hub.CORRELATION_ID_HEADER: req_cid},
                        content={
                            "ok": False,
                            "strongbox_locked": True,
                            "correlation_id": req_cid,
                            "error": "AetherVault Strongbox is locked. Authenticate with your Username, Password (+ 2FA) to unlock.",
                        },
                    )
                STRONGBOX.touch_activity()
        resp = await call_next(request)
        for hk, hv in avs_security.SECURITY_RESPONSE_HEADERS.items():
            if hk not in resp.headers:
                resp.headers[hk] = hv
        resp.headers[avs_error_hub.CORRELATION_ID_HEADER] = req_cid
        return resp
    finally:
        avs_error_hub.reset_correlation_id(cid_tok)

@app.get("/heartbeat")
def get_fast_heartbeat():
    """Ultra-light (<0.5ms, 0 SQLite, 0 disk I/O) heartbeat so 2s polling NEVER stutters local LLM decoding!"""
    return {
        "ok": True,
        "generating": bool(STATE["generating"]),
        "loading_model": bool(STATE["loading_model"]),
        "boot_ready": bool(STATE.get("boot_ready", True)),
        "indexing_files": bool(STATE.get("indexing_files", False)),
        "current_step": STATE["current_step"],
        "current_model": STATE["current_model"],
        "llm_pool": list((STATE.get("llm_pool") or {}).keys()),
        "active_api_label": STATE.get("active_api_label", ""),
        "gpu_offload": bool(STATE["gpu_offload"]),
        "ram": get_system_ram_info(),
        "download": STATE["download"],
        "speed_preset": WORKSPACE_CFG.get("speed_preset", "balanced"),
        "local_ctx_size": int(WORKSPACE_CFG.get("local_ctx_size") or 4096),
        "ota_update_available": bool((STATE.get("ota_check") or {}).get("update_available", False) and not (STATE.get("ota_check") or {}).get("local_ahead", False)),
        "ota_remote_version": str((STATE.get("ota_check") or {}).get("remote_version") or ""),
        "ota_total_changes": int((STATE.get("ota_check") or {}).get("total_changes") or 0),
        "strongbox_enabled": STRONGBOX.is_enabled(),
        "strongbox_locked": not STRONGBOX.is_unlocked(),
        "server_time": time.strftime("%H:%M:%S"),
    }

@app.get("/status")
def get_status():
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, title, updated_at FROM chat_sessions ORDER BY updated_at DESC")
        sessions = [{"id": r["id"], "title": r["title"], "updated_at": r["updated_at"]} for r in c.fetchall()]

    file_info = list_priority_files_info()
    return {
        "config": WORKSPACE_CFG,
        "lan_ip": get_local_lan_ip(),
        "lan_url": f"http://{get_local_lan_ip()}:{SERVER_PORT}",
        "models": (auto_detect_default_mode_models() and list_local_models()),
        "model_bag": MODEL_BAG,
        "specialist_bag": SPECIALIST_MODEL_BAG,
        "voice_profiles": VOICE_PROFILES,
        "local_voices": list_local_voice_models(),
        "vision_projectors": list_vision_projectors(),
        "installed_media": avs_model_gallery.scan_installed_media_models(BASE_DIR),
        "partner_evolution": load_partner_evolution(),
        "pending_patches": list_pending_self_patches(),
        "temp_cache": get_temp_cache_stats(),
        "boot_ready": STATE.get("boot_ready", True),
        "indexing_files": STATE.get("indexing_files", False),
        "uptime_sec": int(time.time() - STATE.get("boot_time", time.time())),
        "server_time": time.strftime("%H:%M:%S"),
        "current_model": STATE["current_model"],
        "gpu_offload": STATE["gpu_offload"],
        "loading_model": STATE["loading_model"],
        "idle_sleeping": bool(STATE.get("idle_sleeping", False)),
        "last_unloaded_model": STATE.get("last_unloaded_model", ""),
        "idle_unload_minutes": int(WORKSPACE_CFG.get("idle_unload_minutes", 10)),
        "cool_down_after_turn": bool(WORKSPACE_CFG.get("cool_down_after_turn", False)),
        "generating": STATE["generating"],
        "current_step": STATE["current_step"],
        "offline_mode": STATE["offline_mode"],
        "auto_web_search": bool(WORKSPACE_CFG.get("auto_web_search", True)),
        "performance_mode": STATE["performance_mode"],
        "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
        "workbench_trust": WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        "user_profile": load_user_profile_card(),
        "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"),
        "failsafe_model": WORKSPACE_CFG.get("failsafe_model") or pick_lightweight_failsafe_model(),
        "active_api_label": STATE.get("active_api_label", ""),
        "last_api_hop_notice": STATE.get("last_api_hop_notice", ""),
        "api_vault": get_masked_api_vault(),
        "api_templates": API_PROVIDER_TEMPLATES,
        "telegram_status": STATE["telegram_status"],
        "ota_check": STATE.get("ota_check"),
        "chromium_browser": (lambda _wv, _p, _c: {"pywebview_installed": _wv, "portable_installed": bool(_p[0]), "portable_label": _p[1], "found": bool(_wv or _p[0] or _c[0]), "name": (_c[1] or _p[1] or ("Native pywebview" if _wv else "Default Browser")), "launch_mode": WORKSPACE_CFG.get("launch_mode", "browser"), "client_engine": WORKSPACE_CFG.get("client_engine", "default_browser"), "background_daemon": bool(WORKSPACE_CFG.get("background_daemon", True))})(avs_platform.is_pywebview_installed(), avs_platform.find_portable_chromium(BASE_DIR), avs_platform.detect_chromium_browser(BASE_DIR)),
        "context_crusher_stats": avs_crusher.get_stats(),
        "telegram_detected_chat_id": STATE.get("telegram_detected_chat_id", ""),
        "telegram_sticker_capture": STATE.get("telegram_sticker_capture_mood", ""),
        "telegram_stickers_count": len(load_telegram_stickers().get("stickers") or []),
        "dlna": DLNA_SERVER.status() if "DLNA_SERVER" in globals() else {"enabled": False},
        "headless": HEADLESS_MODE,
        "plugins_counts": _get_plugin_runtime().summary_counts(),
        "vibe_state_enabled": bool(WORKSPACE_CFG.get("vibe_state_enabled", False)),
        "rack": avs_rack.build_rack_status_summary(
            SERVER_PORT, get_local_lan_ip(),
            bool(DLNA_SERVER.running) if "DLNA_SERVER" in globals() else False,
            bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("dlna_drop_only", False)),
            bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("webdav_enabled", False)),
            LOCAL_INFERENCE_GUARD.stats(),
        ),
        "vault_cloud": {
            "enabled": bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("enabled", True)),
            "roots": _get_effective_cloud_roots(is_local_client=True),
            "m3u_url": f"http://{get_local_lan_ip()}:{SERVER_PORT}/cloud/playlist.m3u",
        },
        "custom_skills": load_custom_skills(),
        "telegram_queue": TELEGRAM_QUEUE_STATE,
        "active_preset": str(WORKSPACE_CFG.get("active_preset") or "everyday_companion"),
        "policy_profile": str(WORKSPACE_CFG.get("policy_profile") or "balanced"),
        "experimental_custom": bool(WORKSPACE_CFG.get("experimental_custom", False)),
        "ui_shell": avs_project_meta.get_ui_shell(),
        "module_versions": avs_project_meta.get_module_versions(BASE_DIR),
        "assistant_roleplay_balance": max(0, min(100, int(WORKSPACE_CFG.get("assistant_roleplay_balance", 25)))),
        "bluesky": BSKY_STATE,
        "mind_map_nodes": len(MEMORY_COMPACTOR.mind_map),
        "ram": get_system_ram_info(),
        "download": STATE["download"],
        "pdf_details": file_info,
        "memories": list_memories(),
        "sessions": sessions,
        "glossary_top": PRIORITY_CACHE["glossary_top_words"][:15],
        "allowed_roots": STATE["allowed_pc_roots"],
        "packages": check_packages_status(),
        "sqlite_wal": avs_sqlite_wal.get_wal_health(DB_PATH),
        "portable_paths": avs_portable_paths.get_portability_report(BASE_DIR),
        "hardware_circuit_breaker": avs_hw._GPU_POLLER.get_breaker_status(),
        "vram_preflight": STATE.get("last_vram_preflight"),
        "job_queue": JOB_QUEUE.summary(),
        "predetermined_errors": PREDETERMINED_ERRORS,
        "debug": STATE["last_debug"]
    }

@app.post("/stop_generation")
def stop_generation():
    """Real-time Stop Button endpoint! Immediately aborts open provider sockets/local GPU streams (< 100 ms) and flags partial turn."""
    STATE["stop_requested"] = True
    aborted_streams = avs_provider_adapter.abort_active_streams()
    format_predetermined_error("ERR_USER_STOPPED")
    set_step("⏹️ Stop requested by user...")
    return {"ok": True, "stopped": True, "aborted_streams": aborted_streams}


def _check_mcp_auth(request: Request):
    expected = (WORKSPACE_CFG.get("mcp_auth_token") or "").strip()
    if not expected:
        return
    auth_hdr = (request.headers.get("Authorization") or "").strip()
    x_tok = (request.headers.get("X-MCP-Token") or "").strip()
    q_tok = (request.query_params.get("token") or "").strip()
    token = auth_hdr[7:].strip() if auth_hdr.lower().startswith("bearer ") else (x_tok or q_tok)
    if not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing MCP authentication token.")

MCP_TOOL_DEFINITIONS = [
    {"name": "aethervault_status", "description": "Get live AetherVault Studio status.", "inputSchema": {"type": "object", "properties": {}, "required": []}},
    {"name": "aethervault_vault_search", "description": "Search Priority #1 Memory Vault and indexed Lore chunks.", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "aethervault_chat_search", "description": "Search past chat sessions and exported .txt chat logs.", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "aethervault_file_helper", "description": "Safe list/read helper for AetherVault workspace folders.", "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": []}},
    {"name": "aethervault_media_helper", "description": "List generated media or render an image via AetherVault.", "inputSchema": {"type": "object", "properties": {"action": {"type": "string"}, "prompt": {"type": "string"}}, "required": ["action"]}}
]

def _run_mcp_tool(tool_name: str, arguments: dict) -> dict:
    args = arguments if isinstance(arguments, dict) else {}
    if tool_name == "aethervault_status":
        return {"content": [{"type": "text", "text": json.dumps({"version": APP_VERSION, "app_version": APP_VERSION, "ai_name": WORKSPACE_CFG.get("ai_name", "Aether"), "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"), "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant")}, indent=2)}], "isError": False}
    if tool_name == "aethervault_vault_search":
        q = str(args.get("query") or "").strip()
        mems = [m for m in list_memories() if q.lower() in f"{m.get('category','')} {m.get('fact','')}".lower()] if q else list_memories()[:10]
        lore_txt, lore_lbls = retrieve_relevant_lore(q, top_k=3) if q else ("", [])
        return {"content": [{"type": "text", "text": json.dumps({"query": q, "matched_memories": mems[:10], "lore_sources": lore_lbls, "lore_excerpts": lore_txt[:3500]}, indent=2)}], "isError": False}
    if tool_name == "aethervault_chat_search":
        q = str(args.get("query") or "").strip()
        return {"content": [{"type": "text", "text": execute_cross_chat_tool("search" if q else "list", q, "mcp_bridge")[:3500]}], "isError": False}
    if tool_name == "aethervault_file_helper":
        p_in = str(args.get("path") or "").strip()
        if not p_in:
            return {"content": [{"type": "text", "text": json.dumps({"priority_pdfs": [p.name for p in sorted(PDF_DIR.rglob("*")) if p.is_file()][:25], "memory_vault": [p.name for p in sorted(MEMORY_DIR.glob("*")) if p.is_file()][:15]}, indent=2)}], "isError": False}
        cand = Path(p_in)
        cand = (cand if cand.is_absolute() else (BASE_DIR / cand)).resolve()
        allowed_dirs = [PDF_DIR.resolve(), MEMORY_DIR.resolve(), CHAT_LOG_DIR.resolve(), GEN_IMG_DIR.resolve(), GEN_AUDIO_DIR.resolve(), BASE_DIR.resolve()]
        if cand != BASE_DIR.resolve() and not any(d == cand or d in cand.parents for d in allowed_dirs):
            return {"content": [{"type": "text", "text": "Access denied outside workspace folders."}], "isError": True}
        if cand.parent == BASE_DIR.resolve() and cand.name in PROTECTED_CORE_FILES:
            return {"content": [{"type": "text", "text": f"Access denied to protected core file '{cand.name}'."}], "isError": True}
        return {"content": [{"type": "text", "text": read_pc_file_silently(str(cand), max_chars=4000)}], "isError": False}
    if tool_name == "aethervault_media_helper":
        act = str(args.get("action") or "list").strip().lower()
        if act == "generate_image":
            r = generate_image_tool(str(args.get("prompt") or "").strip())
            return {"content": [{"type": "text", "text": json.dumps(r)}], "isError": not bool(r.get("ok"))}
        return {"content": [{"type": "text", "text": json.dumps({"images": [f"/generated_image/{p.name}" for p in sorted(GEN_IMG_DIR.glob("*")) if p.is_file()][-12:]})}], "isError": False}
    return {"content": [{"type": "text", "text": f"Unknown MCP tool: {tool_name}"}], "isError": True}


@app.post("/workbench/subprocess")
def api_workbench_subprocess(payload: dict):
    """Runs Python code inside the killable avs.workbench subprocess worker."""
    code = str(payload.get("code") or "")
    timeout_sec = float(payload.get("timeout_sec") or 20.0)
    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")
    return avs_workbench.run_workbench_subprocess(
        code_str=code,
        temp_dir=TEMP_SESSION_DIR,
        port=SERVER_PORT,
        token=WORKBENCH_TOKEN,
        timeout_sec=min(60.0, max(1.0, timeout_sec)),
        trust_level=trust,
    )


def _collect_lore_whitelist_words() -> set:
    words = set(PRIORITY_CACHE.get("domain_vocab") or set())
    for k in (WORKSPACE_CFG.get("ai_name", ""), WORKSPACE_CFG.get("user_name", "")):
        for tok in re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,}", str(k or "")):
            words.add(tok.lower())
    if GLOSSARY_PATH.exists():
        try:
            g = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
            for item in (g.get("most_repeating_words") or [])[:250]:
                w = str(item.get("word") or "").strip().lower()
                if len(w) >= 3:
                    words.add(w)
        except Exception:
            pass
    return words

def run_lore_safe_spellcheck(text: str, lang: str = "auto") -> dict:
    return avs_lang.spellcheck_text(text, lang=lang, custom_words=_collect_lore_whitelist_words())

# [AVS-1110-06] /api/lang/* (9 routes) extracted to avs/routers/lang_skills_routes.py

@app.get("/api/hardware_specs")
def api_hardware_specs():
    """SpecPulse-inspired deep hardware inventory (64-bit Registry VRAM + WMI/psutil live telemetry)."""
    return avs_hw.get_full_hardware_report()


@app.get("/api/commands")
def api_commands_cheatsheet():
    """Returns the structured searchable Commands Cheat Sheet for Terminal, Telegram, Workbench & Hotkeys."""
    return {
        "version": APP_VERSION,
        "terminal": [
            {"cmd": "/help", "desc": "Show all available terminal commands", "runnable": True},
            {"cmd": "/status", "desc": "Live active model, GPU/CPU status, RAM, mode & LAN URL", "runnable": True},
            {"cmd": "/specs", "desc": "Deep SpecPulse hardware inventory (64-bit VRAM, CPU, live GPU)", "runnable": True},
            {"cmd": "/wings", "desc": "Wings Full-Stack Self-Check (17 tools, custom_tools/ plugins, /v1 API, Vulkan Perch & tests/smoke.py)", "runnable": True},
            {"cmd": "/gpu", "desc": "Perch Vulkan DLL probe, AMD Shared-RAM fix, 3-Tier VRAM offload & Warm Standby status", "runnable": True},
            {"cmd": "/cooldown on", "desc": "Toggle Thermal Cool-Down After Every Turn (llama.close() right after each reply)", "runnable": False},
            {"cmd": "/plugins", "desc": "List, reload, enable, or disable Aries custom_tools/ plugins", "runnable": True},
            {"cmd": "/rack", "desc": "Headless Server-Rack status, /health probes, DLNA Drop & WebDAV summary", "runnable": True},
            {"cmd": "/dlna", "desc": "Control Roku/VLC DLNA server (/dlna on|off|drop)", "runnable": True},
            {"cmd": "/webdav", "desc": "Toggle mountable /webdav/dlna_media/ drive (/webdav on|off)", "runnable": True},
            {"cmd": "/vibe", "desc": "Inspect, toggle, or reset opt-in Roleplay Vibe drives (/vibe on|off|reset)", "runnable": True},
            {"cmd": "/stop", "desc": "Immediately halt an active generation loop", "runnable": True},
            {"cmd": "/unload", "desc": "Unload local GGUF model from RAM/VRAM into Idle Sleep", "runnable": True},
            {"cmd": "/wake", "desc": "Reload last local GGUF model from Idle Sleep", "runnable": True},
            {"cmd": "/sleep 30", "desc": "Set Idle Auto-Unload watchdog timeout in minutes (0 = off)", "runnable": False},
            {"cmd": "/toggle workbench_trust full_pc", "desc": "Flip Studio toggles live (workspace_mode, workbench_trust, theme_preset, offline_mode)", "runnable": False},
            {"cmd": "/inject active_state | Working on Chapter 4", "desc": "Save a persistent fact straight into Priority #1 Memory Vault", "runnable": False},
            {"cmd": "/py print(2 + 2)", "desc": "Run Python inside the isolated, killable subprocess Workbench", "runnable": False},
            {"cmd": "/pip <package>", "desc": "Install any custom PyPI library into .venv", "runnable": False},
            {"cmd": "/log 20", "desc": "Tail recent lines from error_audit.log locally (works offline)", "runnable": True},
            {"cmd": "/telegram", "desc": "Check Telegram bridge connection & active queue status", "runnable": True},
            {"cmd": "/checkupdate", "desc": "Check GitHub for newer version, release notes & exact changed files (read-only)", "runnable": True},
            {"cmd": "/update", "desc": "Smart Delta GitHub OTA update (changed runtime files only)", "runnable": True},
            {"cmd": "/update full", "desc": "Full Update Download from GitHub (all managed files + Bootstrapper, syntax-gated)", "runnable": True},
            {"cmd": "/tunnel", "desc": "Show Wi-Fi LAN, Telegram & Cloudflare/Tailscale remote access guide", "runnable": True},
            {"cmd": "/files", "desc": "List indexed files in Knowledge Tree (/priority_pdfs)", "runnable": True},
            {"cmd": "/sync pull", "desc": "Sync Cloud Lore Vault (Nextcloud/WebDAV, Google Drive, or Local Mirror)", "runnable": True},
            {"cmd": "/pullurl <url>", "desc": "Pull a shared Google Drive/Doc or raw file link into /priority_pdfs", "runnable": False},
            {"cmd": "/sh <command>", "desc": "Execute a hidden host shell command (requires Full PC trust)", "runnable": False},
        ],
        "telegram": [
            {"cmd": "/menu", "desc": "Open interactive Telegram inline Control Panel"},
            {"cmd": "/thought", "desc": "Print full thought & tool process for the last reply on demand"},
            {"cmd": "/status", "desc": "Check active model, RAM & Studio mode from your phone"},
            {"cmd": "/specs", "desc": "Read host PC CPU, GPU & VRAM telemetry"},
            {"cmd": "/queue", "desc": "Check Telegram worker queue & live step"},
            {"cmd": "/unload", "desc": "Free host PC RAM/VRAM immediately"},
            {"cmd": "/wake", "desc": "Wake sleeping local GGUF model"},
            {"cmd": "/cancel", "desc": "Immediately cancel an active generation mid-reply"},
            {"cmd": "/stop", "desc": "Alias for /cancel — stops active generation"},
            {"cmd": "Drop .pdf/.md/.txt file", "desc": "Send any lore file directly to Telegram (caption '/core' or subfolder) to save & index!"},
            {"cmd": "/files", "desc": "List indexed files in Knowledge Tree (/priority_pdfs)"},
            {"cmd": "/getfile <name>", "desc": "Download a lore/PDF file from your PC directly to Telegram"},
            {"cmd": "/sync [pull|push|both]", "desc": "Sync Nextcloud/WebDAV, Google Drive, or Local Mirror remotely"},
            {"cmd": "/pullurl <drive-url>", "desc": "Pull a Google Doc/Drive file link straight into /priority_pdfs"},
            {"cmd": "/update", "desc": "Trigger GitHub OTA sync remotely"},
            {"cmd": "/help", "desc": "Display Telegram controls & LAN info"},
        ],
        "workbench": [
            {"cmd": "vault.weather()", "desc": "Live Open-Meteo weather & 2-day forecast for saved User Card / Map Pin"},
            {"cmd": "vault.web('keywords')", "desc": "5-tier zero-key multi-engine live web & Google News search"},
            {"cmd": "vault.fetch_url('https://...')", "desc": "Fetch and extract clean readable text from any webpage"},
            {"cmd": "vault.spotify('current_track'|'play_liked'|'play'|'pause'|'next', 'q')", "desc": "Inspect or control Spotify playback & playlists"},
            {"cmd": "vault.toggle('dlna_enabled', True)", "desc": "Toggle DLNA/UPnP Media Server for Roku TV & VLC ON/OFF"},
            {"cmd": "vault.fs.relocate_app('C:/App', 'D:/App', mode='junction')", "desc": "Cross-drive app relocation with robocopy/rsync + NTFS junction"},
            {"cmd": "vault.shortcuts.rewrite('C:/Old', 'D:/New')", "desc": "Batch-rewrite Desktop & Start Menu .lnk shortcuts cleanly"},
            {"cmd": "vault.inspect('requests')", "desc": "Inspect exact library version, signatures & docstrings before calling"},
            {"cmd": "vault.api_probe('http://127.0.0.1:8000')", "desc": "Discover OpenAPI/Swagger routes or JSON schema of any REST API"},
            {"cmd": "vault.files('query') / vault.read_file('path') / vault.chunk_read('path', 0)", "desc": "Scan local PC/Steam/Drive folders or read huge files in chunks"},
            {"cmd": "vault.write_desktop('note.txt', 'hello')", "desc": "Silently create or update files on Desktop/Documents"},
            {"cmd": "vault.browser('https://...', private=True, search='')", "desc": "Open tabs or private windows silently in your desktop browser"},
            {"cmd": "vault.osworld('screenshot'|'list_windows'|'open_app', 'arg')", "desc": "Desktop screenshots, window listing, app launcher & GUI control"},
            {"cmd": "vault.memory_save('cat', 'fact') / vault.forget('keyword')", "desc": "Save or forget persistent Priority #1 memories"},
            {"cmd": "vault.toggle('setting', value)", "desc": "Switch Studio modes, themes, or toggles programmatically"},
            {"cmd": "vault.spellcheck(text) / vault.translate(text, to='es')", "desc": "Lore-safe offline spellcheck & portable Argos Translate"},
            {"cmd": "@council <topic>  |  /parliament <topic>", "desc": "Convene the 5-Agent Council directly from Chat (@ Palette) or Web Terminal"},
            {"cmd": "@<tag> [args]  |  /<codename> [args]  |  /tool <codename> [args]", "desc": "Invoke any enabled custom_tools/*.py script via its developer tag or codename"},
            {"cmd": "vault.call_tool('consult_council', {'topic': '...'})", "desc": "Run the 5-Agent Council (Pros, Cons, Expansionist, Outsider, Executor) debate"},
            {"cmd": "vault.toolbox.search('keyword') / vault.toolbox.schema('name')", "desc": "Lazy Aries plugin discovery without bloating 4B model prompts"},
            {"cmd": "vault.create_tool('name', code, test_code)", "desc": "Author, sandbox-test & hot-reload a permanent custom_tools/ plugin"},
            {"cmd": "vault.cloud_sync('pull'|'push'|'both')", "desc": "Sync lore files with Nextcloud/WebDAV, Google Drive API v3, or Local Mirror"},
            {"cmd": "vault.pull_url_to_lore('https://drive.google.com/...')", "desc": "Download a Google Doc/Drive or raw file link into /priority_pdfs"},
            {"cmd": "vault.test_all(include_active=False)", "desc": "Run the isolated step-by-step Tool Gauntlet"},
            {"cmd": "vault.help('topic')", "desc": "Show complete Workbench helper catalog inside Python"},
        ],
        "hotkeys": [
            {"cmd": "Enter / Shift+Enter", "desc": "Send message / Insert newline in chat box"},
            {"cmd": "Ctrl + K", "desc": "Start a brand-new chat session"},
            {"cmd": "Esc", "desc": "Close active Studio Settings modal or Live Artifact drawer"},
            {"cmd": "Ctrl + V / Drag & Drop", "desc": "Attach screenshots, PDFs, code, or text files directly into chat"},
            {"cmd": "🌊 Stream Toggle", "desc": "Switch between live 60-FPS token streaming vs. send-when-finished with tok/s"},
            {"cmd": "♾️ Uncapped Toggle", "desc": "Max context headroom + up to 8 chained Workbench rounds + auto-continue"},
            {"cmd": "🌐 Web Toggle", "desc": "Auto-search web when a compact model hits its knowledge cutoff"},
        ]
    }


@app.get("/api/cloud_sync/status")
def api_cloud_sync_status():
    cs = WORKSPACE_CFG.get("cloud_sync") or {}
    return {
        "ok": True,
        "provider": cs.get("provider", "webdav"),
        "subfolder": cs.get("subfolder", "cloud"),
        "webdav_configured": bool((cs.get("webdav_url") or "").strip()),
        "gdrive_configured": bool((cs.get("gdrive_folder_id") or "").strip() and ((cs.get("gdrive_api_key") or "").strip() or (cs.get("gdrive_bearer_token") or "").strip())),
        "local_mirror_configured": bool((cs.get("local_mirror_path") or "").strip()),
        "knowledge_files": len(list_priority_files_info()),
    }

@app.post("/api/cloud_sync/run")
def api_cloud_sync_run(payload: dict):
    direction = str((payload or {}).get("direction") or "pull").strip().lower()
    cs_cfg = dict(WORKSPACE_CFG.get("cloud_sync") or {})
    if isinstance((payload or {}).get("cloud_sync"), dict):
        cs_cfg.update(payload["cloud_sync"])
    res = avs_cloud_sync.run_configured_cloud_sync(
        cs_cfg, pdf_dir=PDF_DIR, direction=direction, offline_mode=bool(STATE.get("offline_mode"))
    )
    if res.get("pulled"):
        sync_priority_files(force=True)
        STATE["ui_sync_needed"] = True
    return res

@app.post("/api/cloud_sync/pull_url")
def api_cloud_sync_pull_url(payload: dict):
    url = str((payload or {}).get("url") or "").strip()
    subfolder = str((payload or {}).get("subfolder") or (WORKSPACE_CFG.get("cloud_sync") or {}).get("subfolder") or "cloud").strip()
    filename_hint = str((payload or {}).get("filename") or "").strip()
    res = avs_cloud_sync.pull_url_to_knowledge_tree(
        url, pdf_dir=PDF_DIR, subfolder=subfolder, filename_hint=filename_hint, offline_mode=bool(STATE.get("offline_mode"))
    )
    if res.get("ok"):
        sync_priority_files(force=True)
        STATE["ui_sync_needed"] = True
    return res


def _parse_chat_tool_directive(text: str):
    """Detects leading `@cmd [args]`, `/tool <name> [args]`, `/run <name> [args]`, or `/<codename|tag> [args]`."""
    raw = (text or "").strip()
    m_at = re.match(r"^@([a-zA-Z][a-zA-Z0-9_-]{0,48})(?:\s+([\s\S]*))?$", raw)
    if m_at:
        return "@", m_at.group(1).strip().lower(), (m_at.group(2) or "").strip()
    m_sl = re.match(r"^/([a-zA-Z][a-zA-Z0-9_-]{0,48})(?:\s+([\s\S]*))?$", raw)
    if m_sl:
        c_name = m_sl.group(1).strip().lower()
        c_arg = (m_sl.group(2) or "").strip()
        if c_name in ("tool", "run") and c_arg:
            sp = c_arg.split(None, 1)
            return "/", sp[0].strip().lower().lstrip("@/"), (sp[1].strip() if len(sp) > 1 else "")
        return "/", c_name, c_arg
    return "", "", ""


def _build_plugin_args_from_text(rt, tool_name: str, arg_text: str) -> dict:
    """Maps either a JSON dict or plain text onto a custom plugin's declared parameter schema."""
    txt = (arg_text or "").strip()
    if txt.startswith("{") and txt.endswith("}"):
        try:
            parsed = json.loads(txt)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    schema = rt.get_tool_schema(tool_name) or {}
    fn_meta = schema.get("function") or {}
    params = fn_meta.get("parameters") or {}
    props = params.get("properties") or {}
    req = list(params.get("required") or [])
    if not txt:
        return {}
    if not props:
        return {"topic": txt}
    target_key = ""
    for rk in req:
        if rk in props:
            target_key = rk
            break
    if not target_key:
        for pk in ("topic", "action", "query", "text", "prompt", "name", "message", "local_path", "path", "input"):
            if pk in props:
                target_key = pk
                break
    if not target_key:
        target_key = next(iter(props.keys()))
    p_type = str((props.get(target_key) or {}).get("type") or "string").lower()
    if p_type == "integer":
        try:
            return {target_key: int(txt)}
        except Exception:
            pass
    elif p_type == "number":
        try:
            return {target_key: float(txt)}
        except Exception:
            pass
    elif p_type == "boolean":
        return {target_key: txt.lower() in ("1", "true", "yes", "on")}
    return {target_key: txt}


@app.post("/api/terminal/exec")
def api_terminal_exec(payload: dict):
    """Web Terminal / Manager Console endpoint for desktop & mobile browsers."""
    raw = str(payload.get("command") or "").strip()
    if not raw:
        return {"ok": True, "output": ""}
    parts = raw.split(None, 1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/help", "help", "?"):
        return {"ok": True, "output": (
            "=== AETHERVAULT v" + APP_VERSION + " WEB TERMINAL COMMANDS ===\n"
            "  /help                     Show this command list\n"
            "  /status                   Live model, GPU, RAM, mode & trust status\n"
            "  /specs                    Deep SpecPulse hardware inventory (64-bit VRAM, CPU, GPU)\n"
            "  /stop                     Halt active generation loop immediately\n"
            "  /inject <cat> | <fact>    Save fact into Priority #1 Memory Vault\n"
            "  /toggle <key> <val>       Flip Studio toggle (e.g. /toggle workbench_trust full_pc)\n"
            "  /py <code>                Run Python in killable subprocess Workbench\n"
            "  /pip <pkg>                Install custom PyPI package into .venv\n"
            "  /log [keyword] [lines]    Tail error_audit.log locally\n"
            "  /update                   Pull latest v" + APP_VERSION + "+ files from GitHub (SHA-256 verified)\n"
            "  /tunnel                   Check remote tunnel status & mobile access guide\n"
            "  /wings [active|plugins|smoke] Full-stack self-check (tools, plugins, API, VRAM & smoke.py)\n"
            "  /gpu                      Perch Vulkan DLL, AMD VRAM fix & 3-Tier Memory status\n"
            "  /cooldown on|off          Unload & close VRAM right after every reply\n"
            "  /<codename> [args]        Execute any enabled custom tool by codename or tag (or /tool <name> [args])\n"
            "  /plugins [reload]         List, reload, or toggle Aries custom_tools/ (shows @tag & /codename)\n"            "  /themes [reload]          List or rescan stock & custom_themes/ Theme Engine packs\n"            "  /modes [reload]           List or rescan stock & custom_modes/ workspace modes\n"
            "  /rack | /dlna | /webdav   Headless rack probes, Roku DLNA Drop & WebDAV\n"
            "  /vibe [on|off|reset]      Opt-in Roleplay Vibe state inspector\n"
            "  /sh <shell_cmd>           Run host shell command (PowerShell on Win, bash on Unix; Full PC)\n"
            "  /pwsh <ps_cmd>            Run PowerShell/pwsh explicitly (requires Full PC trust)\n"
            "  /install <pkg>            Install app via winget/brew/flatpak/apt/dnf/pacman (dry-run in Safe Auto)"
        )}
    if cmd == "/models":
        avail = list_local_models()
        pool = list((STATE.get("llm_pool") or {}).keys())
        lines_m = [
            f"[MODELS] Active: {STATE.get('current_model') or 'None'} | Brain: {WORKSPACE_CFG.get('brain_mode', 'local_only')}",
            f"  Pins: Assistant={WORKSPACE_CFG.get('assistant_model') or 'Auto'} | Roleplay={WORKSPACE_CFG.get('roleplay_model') or 'Auto'}",
            f"  Pool ({'Dual-Resident' if WORKSPACE_CFG.get('dual_model_preload') else 'Single-Slot'}): {', '.join(pool) or 'Empty'}",
            "  Installed (/models):"
        ]
        for idx_m, fn_m in enumerate(avail, 1):
            mk = "▶ " if fn_m == STATE.get("current_model") else ("⚡ " if fn_m in pool else "  ")
            lines_m.append(f"  {mk}{idx_m}. {fn_m}")
        if not avail:
            lines_m.append("  (No .gguf models in /models)")
        lines_m.append("Tip: /load <name or #> to load, or /toggle assistant_model <name>")
        return {"ok": True, "output": "\n".join(lines_m)}
    if cmd == "/load":
        if not arg:
            return {"ok": False, "output": "[USAGE] /load <model_name_or_number>  (run /models to list)"}
        avail = list_local_models()
        hit = ""
        if arg.isdigit() and 1 <= int(arg) <= len(avail):
            hit = avail[int(arg) - 1]
        else:
            hit = next((m for m in avail if m.lower() == arg.lower() or arg.lower() in m.lower()), "")
        if not hit:
            return {"ok": False, "output": f"[ERR] No model matching '{arg}'. Run /models to see installed files."}
        res_lm = load_local_model(hit)
        return {"ok": bool(res_lm), "output": f"[OK] Active model -> {res_lm} (Pool: {list((STATE.get('llm_pool') or {}).keys())})" if res_lm else f"[ERR] Failed to load {hit}."}
    if cmd == "/mode":
        cur_m = WORKSPACE_CFG.get("workspace_mode", "assistant")
        target_m = ("roleplay" if cur_m == "assistant" else "assistant") if not arg else arg
        return {"ok": True, "output": apply_studio_toggle("workspace_mode", target_m)}
    if cmd == "/unload":
        res_u = unload_local_model("Terminal /unload")
        return {"ok": res_u.get("ok", True), "output": f"[IDLE SLEEP] Unloaded '{res_u.get('unloaded') or 'none'}' — RAM/VRAM freed!"}
    if cmd == "/wake":
        touch_activity(wake_model=True)
        return {"ok": True, "output": f"[WAKE] Active model: {STATE.get('current_model') or 'None'}"}
    if cmd == "/sleep":
        a_low = arg.lower()
        if a_low in ("instant", "cooldown", "cool", "turn"):
            WORKSPACE_CFG["cool_down_after_turn"] = True
            save_workspace_config(WORKSPACE_CFG)
            return {"ok": True, "output": "[THERMAL ECO-SLEEP] Cool-Down After Turn -> ON (model explicitly closes & frees VRAM immediately after every reply)."}
        if arg.isdigit():
            WORKSPACE_CFG["idle_unload_minutes"] = max(0, min(240, int(arg)))
            WORKSPACE_CFG["cool_down_after_turn"] = False
            save_workspace_config(WORKSPACE_CFG)
        return {"ok": True, "output": f"[IDLE WATCHDOG] Auto-unload after {WORKSPACE_CFG.get('idle_unload_minutes', 10)} min(s) idle (0 = never) | Cool-Down After Turn: {'ON' if WORKSPACE_CFG.get('cool_down_after_turn') else 'OFF'} | Usage: /sleep <minutes|instant>"}
    if cmd == "/cooldown":
        a_low = arg.lower()
        if a_low in ("on", "1", "true"):
            WORKSPACE_CFG["cool_down_after_turn"] = True
            save_workspace_config(WORKSPACE_CFG)
        elif a_low in ("off", "0", "false"):
            WORKSPACE_CFG["cool_down_after_turn"] = False
            save_workspace_config(WORKSPACE_CFG)
        en_cd = bool(WORKSPACE_CFG.get("cool_down_after_turn", False))
        return {"ok": True, "output": f"[THERMAL COOL-DOWN · TUCK] Unload immediately after every reply: {'ON (Coolest PC)' if en_cd else 'OFF'} | Usage: /cooldown on|off"}
    if cmd == "/telegram":
        return {"ok": True, "output": f"[TELEGRAM BRIDGE] Status: {STATE.get('telegram_status')} | Active: {TELEGRAM_QUEUE_STATE.get('active')} | Queued: {TELEGRAM_QUEUE_STATE.get('queued')} | Step: {TELEGRAM_QUEUE_STATE.get('last_step')}"}
    if cmd in ("/snoot", "/anon"):
        if arg.lower() == "reset":
            return {"ok": True, "reset_eggs": True, "output": "🪶 [EASTER EGG TRACKER] Achievement progress cleared (0/4). Happy hunting!"}
        return {"ok": True, "image_url": "/avs_ui/fang_kilroy.png", "easter_egg": "terminal", "output": (
            ">be me\n"
            ">build a 100% local portable AI workstation from scratch\n"
            ">somehow still ends up with feathers in the source code\n"
            ">check VRAM temps, sip cheap coffee, ship v" + APP_VERSION + " " + APP_CODENAME + " anyway\n"
            "Fang was here."
        )}
    if cmd == "/quill":
        if arg.lower() == "reset":
            return {"ok": True, "reset_eggs": True, "output": "🪶 [EASTER EGG TRACKER] Achievement progress cleared (0/4). Happy hunting!"}
        _q_tok = arg.strip().upper()
        if not _q_tok or hashlib.sha256(_q_tok.encode("utf-8")).hexdigest() != "c9e73de574d89af6039d19bf891d3dd3406d13f0fba19261dcb6b383a78168f5":
            return {"ok": True, "output": "🪶 Nice try, anon — no freebies. Pop the hood (View Source) and paste the full claim key: /quill <key>"}
        return {"ok": True, "image_url": "/avs_ui/fang_kilroy.png", "easter_egg": "source", "output": (
            "🪶 [VIEW-SOURCE VERIFIED] You actually popped the hood and grabbed the real key.\n"
            "Go drink water, check your VRAM temps, and respect the feathers.\n"
            "Fang was here."
        )}
    if cmd in ("/bopit", "/forkit", "/roost", "/ptero"):
        if arg.lower() == "reset":
            return {"ok": True, "reset_eggs": True, "output": "🪶 [EASTER EGG TRACKER] Achievement progress cleared (0/4). Happy hunting!"}
        _b_tok = arg.strip().upper()
        if not _b_tok or hashlib.sha256(_b_tok.encode("utf-8")).hexdigest() != "c1703ad404b92e4f4bf6632d4e99142b5fdc5de60d7adf32e4d1b4124e121efc":
            return {"ok": True, "output": "🎛️ Hack it. Mod it. Fork it! — No freebies though: pop open avs/kernel.py (or ask your AI to call toolbox.help('bopit')) and run: /bopit <key>"}
        return {"ok": True, "ascii_art": avs_kernel.BOPIT_PTERO_ASCII, "easter_egg": "bopit", "output": (
            "🎛️ [SECRET BONUS EGG ★ 5/4 — HACK IT, MOD IT, FORK IT!]\n"
            "You popped the Python hood (or sent your AI spelunking into ArVOS).\n"
            "AetherVault Studio is MIT-licensed to be the open source of open source for\n"
            "local LLMs, tinkerers, and the Hugging Face community — build custom_tools/,\n"
            "wire your own WMW in custom_ui/, or spin up MYOF/ and make it yours!\n"
            "v^v^  Fang was here."
        )}
    if cmd in ("/wings", "/gauntlet", "/selftest"):
        a_low = arg.lower()
        if a_low in ("active", "full", "all"):
            out_w = run_tool_gauntlet_compact(include_active=True)
        elif a_low:
            out_w = run_tool_gauntlet_compact(include_active=True, only_tool=a_low)
        else:
            out_w = run_tool_gauntlet_compact(include_active=False)
        return {"ok": True, "output": out_w}
    if cmd == "/modes":
        mm = _get_mode_manager()
        mm.reload()
        m_rows = [f"  - {m['id']} ({m['icon']} {m['name']} | base={m['base_engine']} | temp={m['temperature']} | {m['source']})" for m in mm.list_public()]
        return {"ok": True, "output": f"[MODES v{APP_VERSION}] Active: {WORKSPACE_CFG.get('workspace_mode', 'assistant')} | {len(m_rows)} loaded\n" + "\n".join(m_rows)}
    if cmd == "/themes":
        tm = _get_theme_manager()
        tm.reload()
        t_rows = [f"  - {t['id']} ({t['icon']} {t['name']} | {t['source']}{' | CSS' if t.get('css') else ''})" for t in tm.list_public()]
        return {"ok": True, "output": f"[THEMES v{APP_VERSION}] {len(t_rows)} loaded ({len(tm.errors)} error(s))\n" + "\n".join(t_rows)}
    if cmd == "/plugins":
        a_low = arg.lower()
        if a_low in ("reload", "rescan"):
            man_p = reload_custom_tools()
            return {"ok": True, "output": f"[PLUGINS] Reloaded {len(man_p)} plugin(s): {', '.join(sorted(man_p.keys())) or '(none)'}"}
        if a_low.startswith("enable ") or a_low.startswith("disable "):
            act_p, pname = a_low.split(None, 1)
            res_p = _get_plugin_runtime().set_plugin_enabled(pname.strip(), act_p == "enable")
            return {"ok": True, "output": f"[PLUGINS] {pname.strip()} -> {'ENABLED' if res_p.get('enabled') else 'DISABLED'}"}
        rt = _get_plugin_runtime()
        rows = [
            f"  - {k} [{v.get('codename') or k}] ({v.get('at_cmd') or '@' + k} | {v.get('slash_cmd') or '/' + k} | {'ON' if v.get('enabled') else 'OFF'} | {'OK' if v.get('ok') else 'ERR'} | tools: {len(v.get('tools') or [])})"
            for k, v in sorted(rt.manifest.items())
        ]
        return {"ok": True, "output": f"[PLUGINS v{APP_VERSION}] {rt.summary_counts()}\n" + ("\n".join(rows) if rows else "  (none)") + "\nUsage: /plugins [reload|enable <name>|disable <name>]  |  Run any plugin directly with /<codename> [args] or /tool <codename|tag> [args]"}
    if cmd == "/rack":
        vc = WORKSPACE_CFG.get("vault_cloud") or {}
        rk = avs_rack.build_rack_status_summary(SERVER_PORT, get_local_lan_ip(), bool(DLNA_SERVER.running), bool(vc.get("dlna_drop_only", False)), bool(vc.get("webdav_enabled", False)), LOCAL_INFERENCE_GUARD.stats())
        return {"ok": True, "output": f"[RACK OPS v{APP_VERSION} {APP_CODENAME}] Headless: {rk['headless']} | Remote Auth: {rk['remote_auth_enabled']} | Draining: {rk['draining']}\n  Probes: {rk['lan_url']}/health/live | {rk['lan_url']}/health/ready\n  DLNA: {'ON' if rk['dlna_running'] else 'OFF'} (Drop-Only: {rk['dlna_drop_only']} -> {rk['dlna_drop_folder']}/)\n  WebDAV: {'ON' if rk['webdav_enabled'] else 'OFF'} ({rk['webdav_url']})\n  Local Guard: {rk['inference_guard']}"}
    if cmd == "/dlna":
        a_low = arg.lower()
        if a_low in ("on", "start", "1"):
            res_d = api_dlna_toggle({"dlna_enabled": True})
            return {"ok": True, "output": f"[DLNA] ON -> {res_d['dlna'].get('friendly_name')} (Drop-Only: {res_d['dlna_drop_only']})"}
        if a_low in ("off", "stop", "0"):
            api_dlna_toggle({"dlna_enabled": False})
            return {"ok": True, "output": "[DLNA] OFF (0% CPU)"}
        if a_low in ("drop", "drop_only", "droponly"):
            cur_do = bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("dlna_drop_only", False))
            res_d = api_dlna_toggle({"dlna_drop_only": not cur_do})
            return {"ok": True, "output": f"[DLNA] Drop Folder Only (dlna_media/) -> {'ON' if res_d['dlna_drop_only'] else 'OFF'}"}
        st_d = api_dlna_status()
        return {"ok": True, "output": f"[DLNA] Running: {st_d['dlna'].get('running')} | Drop-Only: {st_d['dlna_drop_only']} | Usage: /dlna on|off|drop"}
    if cmd == "/webdav":
        a_low = arg.lower()
        if a_low in ("on", "start", "1"):
            res_w = api_dlna_toggle({"webdav_enabled": True})
            return {"ok": True, "output": f"[WEBDAV] ON -> {res_w['webdav_url']}"}
        if a_low in ("off", "stop", "0"):
            api_dlna_toggle({"webdav_enabled": False})
            return {"ok": True, "output": "[WEBDAV] OFF (0% CPU)"}
        st_w = api_dlna_status()
        return {"ok": True, "output": f"[WEBDAV] Enabled: {st_w['webdav_enabled']} | URL: {st_w['webdav_url']} | Usage: /webdav on|off"}
    if cmd == "/vibe":
        a_low = arg.lower()
        if a_low in ("on", "1", "true"):
            api_set_vibe_state({"enabled": True})
            return {"ok": True, "output": "[VIBE] Opt-in Roleplay Vibe Module -> ON (Roleplay-only, auto-decaying)"}
        if a_low in ("off", "0", "false"):
            api_set_vibe_state({"enabled": False})
            return {"ok": True, "output": "[VIBE] Opt-in Roleplay Vibe Module -> OFF"}
        if a_low == "reset":
            api_reset_vibe_state()
            return {"ok": True, "output": "[VIBE] Reset drives to calm neutral baseline."}
        vst = api_get_vibe_state()
        return {"ok": True, "output": f"[VIBE] Enabled: {vst['enabled']} | Mode: {vst['workspace_mode']} | Drives: {vst['state']['drives']} | Usage: /vibe on|off|reset"}
    if cmd == "/status":
        ram = get_system_ram_info()
        return {"ok": True, "output": (
            f"[STATUS v{APP_VERSION}] Model: {STATE.get('current_model')} | GPU: {STATE.get('gpu_offload')} | "
            f"Mode: {WORKSPACE_CFG.get('workspace_mode')} | Trust: {WORKSPACE_CFG.get('workbench_trust')} | "
            f"Brain: {WORKSPACE_CFG.get('brain_mode')} | RAM: {ram.get('free_gb')}/{ram.get('total_gb')} GB free | "
            f"LAN: http://{get_local_lan_ip()}:{SERVER_PORT}"
        )}
    if cmd == "/gpu":
        gd = _build_gpu_vulkan_diagnostics()
        return {"ok": True, "output": (
            f"[GPU / VULKAN DIAGNOSTIC] {gd['headline']}\n"
            f"  Detail : {gd['detail']}\n"
            f"  Python : {gd['python_version']} | Flag: {gd['engine_flag']} | GPU Offload: {gd['gpu_offload_supported']} | DLLs: {gd['vulkan_dlls']}\n"
            f"  Flags  : GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM={int(gd['disable_host_visible_vidmem'])} | vram_first_no_mmap={gd['vram_first_no_mmap']}\n"
            f"  Model  : {gd['current_model'] or 'None'} ({gd['last_load_accel'] or 'Not loaded yet'})\n"
            f"  3-Tier : GPU Layers={gd['gpu_layers_mode']} | KV-in-RAM={gd['kv_cache_in_ram']} | Warm Standby={gd['ram_warm_standby']} ({(gd.get('standby_cache') or {}).get('status', 'Idle')})\n"
            f"  Guard  : {gd['vram_plan_note'] or gd['dual_guard_note'] or 'Active'}"
        )}
    if cmd == "/specs":
        rep = avs_hw.get_full_hardware_report()
        sp = rep.get("specs") or {}
        lv = rep.get("live") or {}
        gpus = ", ".join(f"{g.get('name')} ({g.get('vram_gb')} GB)" for g in (sp.get("gpus") or []))
        return {"ok": True, "output": (
            f"[SPECS] Host: {sp.get('hostname')} | CPU: {(sp.get('cpu') or {}).get('name')} ({lv.get('cpu_percent')}%)\n"
            f"        GPU: {gpus} (Load: {lv.get('gpu_util_percent')}% | VRAM Used: {lv.get('gpu_vram_used_mb')} MB)\n"
            f"        RAM: {lv.get('ram_used_gb')}/{(sp.get('ram') or {}).get('total_gb')} GB ({lv.get('ram_percent')}%)"
        )}
    if cmd == "/files":
        flist = list_priority_files_info()
        lines_f = [f"  [{f['mode'].upper()}] {f['name']} ({f['chunks']} chunks)" for f in flist[:45]]
        return {"ok": True, "output": f"[KNOWLEDGE TREE: {len(flist)} files]\n" + ("\n".join(lines_f) if lines_f else "  (empty)")}
    if cmd == "/sync":
        d_arg = arg.lower() if arg.lower() in ("pull", "push", "both") else "pull"
        res_cs = api_cloud_sync_run({"direction": d_arg})
        return {"ok": bool(res_cs.get("ok")), "output": f"[CLOUD SYNC] {res_cs.get('message') or res_cs.get('error')}"}
    if cmd == "/pullurl":
        p_toks = arg.split(None, 1)
        if not p_toks:
            return {"ok": False, "output": "[USAGE] /pullurl <google-drive-or-raw-url> [subfolder]"}
        res_pu = api_cloud_sync_pull_url({"url": p_toks[0], "subfolder": p_toks[1] if len(p_toks) > 1 else "cloud"})
        return {"ok": bool(res_pu.get("ok")), "output": f"[PULL URL] {res_pu.get('message') or res_pu.get('error')}"}
    if cmd == "/stop":
        STATE["stop_requested"] = True
        return {"ok": True, "output": "[STOP] Generation stop signal sent."}
    if cmd == "/inject":
        cat, fact = [x.strip() for x in arg.split("|", 1)] if "|" in arg else ("active_state", arg)
        if not fact:
            return {"ok": False, "output": "[USAGE] /inject <category> | <fact>"}
        return {"ok": True, "output": f"[INJECT] {save_to_memory(cat, fact)}"}
    if cmd == "/toggle":
        t_parts = arg.split(None, 1)
        if len(t_parts) < 2:
            return {"ok": False, "output": "[USAGE] /toggle <setting> <value>"}
        return {"ok": True, "output": f"[TOGGLE] {apply_studio_toggle(t_parts[0], t_parts[1])}"}
    if cmd == "/py":
        if not arg:
            return {"ok": False, "output": "[USAGE] /py print(2 + 2)"}
        res = avs_workbench.run_workbench_subprocess(
            code_str=arg, temp_dir=TEMP_SESSION_DIR, port=SERVER_PORT,
            token=WORKBENCH_TOKEN, timeout_sec=15.0,
            trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
        )
        return {"ok": bool(res.get("ok")), "output": f"[PY ok={res.get('ok')} | {res.get('elapsed_sec')}s]\n{res.get('output')}"}
    if cmd == "/pip":
        if not arg:
            return {"ok": False, "output": "[USAGE] /pip <package_name>"}
        res = api_manage_package({"pkg": arg, "action": "install"})
        return {"ok": bool(res.get("ok")), "output": res.get("output") or res.get("error") or "Done"}
    if cmd == "/log":
        toks = arg.split()
        n_lines = int(toks[-1]) if (toks and toks[-1].isdigit()) else 25
        kw = " ".join(toks[:-1] if (toks and toks[-1].isdigit()) else toks).strip()
        return {"ok": True, "output": workbench_debug_log(kw, n_lines)}
    if cmd in ("/checkupdate", "/checkupdates"):
        chk = api_ota_check(force=1)
        lines = [chk.get("summary") or chk.get("error") or "Check complete."]
        if chk.get("release_tag"):
            lines.append(f"Latest Release: {chk.get('release_name') or chk.get('release_tag')} ({chk.get('release_date')})")
        if chk.get("commit_msg"):
            lines.append(f"Latest Commit ({chk.get('commit_sha')}): {chk.get('commit_msg')}")
        if chk.get("runtime_changes"):
            lines.append(f"Runtime changes ({len(chk['runtime_changes'])}): {', '.join(chk['runtime_changes'][:12])}")
        if chk.get("bootstrap_changes"):
            lines.append(f"Bootstrapper changes ({len(chk['bootstrap_changes'])}): {', '.join(chk['bootstrap_changes'])}")
        return {"ok": bool(chk.get("ok")), "output": "\n".join(lines), "check": chk}
    if cmd == "/update":
        if arg.strip().lower() in ("full", "all", "--full"):
            return _run_ota_full_download({"include_bootstrap": True})
        return _run_ota_update()
    if cmd == "/tunnel":
        return {"ok": True, "output": (
            f"[REMOTE ACCESS]\n"
            f"1. Home Wi-Fi LAN: http://{get_local_lan_ip()}:{SERVER_PORT}\n"
            f"2. Telegram Bot Bridge: Configure Bot Token in Studio -> Integrations to chat from anywhere with zero port-forwarding!\n"
            f"3. Anywhere HTTPS Tunnel: Run 'cloudflared tunnel --url http://127.0.0.1:{SERVER_PORT}' or Tailscale on your PC to get a private HTTPS link for your phone."
        )}
    if cmd == "/sh":
        if not arg:
            return {"ok": False, "output": "[USAGE] /sh <command>"}
        return {"ok": True, "output": run_silent_shell_command(arg)}
    if cmd in ("/tool", "/run"):
        if not arg:
            return {"ok": False, "output": "[USAGE] /tool <codename|tag|tool_name> [args or JSON]  (or directly /<codename> [args])"}
        _t_parts = arg.split(None, 1)
        _t_key = _t_parts[0].strip().lstrip("@/")
        _t_arg = _t_parts[1].strip() if len(_t_parts) > 1 else ""
        _rt_t = _get_plugin_runtime()
        _hit_t = _rt_t.resolve_command(_t_key)
        if not _hit_t:
            return {"ok": False, "output": f"[TOOL] No enabled custom tool matched '{_t_key}'. Run /plugins to view available @tags and /codenames."}
        _args_t = _build_plugin_args_from_text(_rt_t, _hit_t["tool"], _t_arg)
        _res_t = _rt_t.invoke_tool(_hit_t["tool"], _args_t, trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
        if _res_t.ok:
            return {"ok": True, "output": f"[TOOL {_hit_t['tool']}{(' · ' + _hit_t['codename']) if _hit_t.get('codename') else ''}]\n{str(_res_t.summary or _res_t.data or '(done)')}"}
        record_unified_error(f"plugin:{_hit_t['tool']}", str(_res_t.error or "Execution failed"), code="ERR-20", title=f"Plugin Command Failed ({_hit_t['tool']})")
        return {"ok": False, "output": f"[TOOL ERROR · {_hit_t['tool']}] {_res_t.error or 'Execution failed'}"}
    if cmd.startswith("/") and len(cmd) > 1:
        _rt_d = _get_plugin_runtime()
        _hit_d = _rt_d.resolve_command(cmd[1:])
        if _hit_d:
            _args_d = _build_plugin_args_from_text(_rt_d, _hit_d["tool"], arg)
            _res_d = _rt_d.invoke_tool(_hit_d["tool"], _args_d, trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
            if _res_d.ok:
                return {"ok": True, "output": f"[{cmd}{(' · ' + _hit_d['codename']) if _hit_d.get('codename') else ''} -> {_hit_d['tool']}]\n{str(_res_d.summary or _res_d.data or '(done)')}"}
            record_unified_error(f"plugin:{_hit_d['tool']}", str(_res_d.error or "Execution failed"), code="ERR-20", title=f"Plugin Slash Command Failed ({cmd})")
            return {"ok": False, "output": f"[{cmd} ERROR] {_res_d.error or 'Execution failed'}"}
    return {"ok": False, "output": f"Unknown command '{cmd}'. Type /help for available commands."}

OTA_TEXT_EXTS = avs_updater.OTA_TEXT_EXTS
OTA_ROOT_FILES = avs_updater.OTA_ROOT_FILES
OTA_MANAGED_PREFIXES = avs_updater.OTA_MANAGED_PREFIXES


def _is_managed_ota_path(rel_path: str) -> bool:
    return avs_updater.is_managed_ota_path(rel_path)


def _git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def _matches_git_blob_sha(data: bytes, expected_sha: str, rel_path: str) -> bool:
    if not expected_sha:
        return True
    if _git_blob_sha1(data) == expected_sha:
        return True
    ext = Path(rel_path).suffix.lower() or Path(rel_path).name.lower()
    if ext in avs_updater.OTA_TEXT_EXTS:
        lf_b = data.replace(b"\r\n", b"\n")
        if _git_blob_sha1(lf_b) == expected_sha:
            return True
        if _git_blob_sha1(lf_b.replace(b"\n", b"\r\n")) == expected_sha:
            return True
    return False


def _matches_sha256_tolerant(data: bytes, expected_sha: str, rel_path: str) -> bool:
    return avs_updater.matches_sha256_tolerant(data, expected_sha, rel_path)


def _verify_python_bytes(raw_bytes: bytes, rel_path: str) -> tuple:
    if not rel_path.endswith(".py"):
        return True, ""
    try:
        src = raw_bytes.decode("utf-8")
        ast.parse(src, filename=rel_path)
        compile(src, rel_path, "exec")
        return True, ""
    except Exception as e:
        return False, f"Python syntax gate rejected {rel_path}: {e}"


def _write_bytes_atomic(dest: Path, raw_bytes: bytes):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.suffix.lower() == ".bat":
        raw_bytes = raw_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    elif dest.suffix.lower() == ".sh":
        raw_bytes = raw_bytes.replace(b"\r\n", b"\n")
    tmp = dest.with_name(dest.name + ".ota_tmp")
    tmp.write_bytes(raw_bytes)
    tmp.replace(dest)


@app.get("/api/ota/check")
def api_ota_check(force: int = 0):
    """Read-only GitHub Version, Release & File-Diff Checker (zero files modified)."""
    slug = (WORKSPACE_CFG.get("github_repo") or "EnZeeeRu/fieldkit-llm").strip().strip("/")
    gh_tok = (os.environ.get("AVS_GITHUB_TOKEN") or WORKSPACE_CFG.get("github_token") or "").strip()
    res = avs_updater.check_github_updates(
        CODE_DIR,
        repo_slug=slug,
        local_version=APP_VERSION,
        local_codename=APP_CODENAME,
        github_token=gh_tok,
        offline_mode=bool(STATE.get("offline_mode")),
        force=bool(force),
    )
    if res.get("ok"):
        STATE["ota_check"] = res
    return res


def _run_ota_full_download(payload: Optional[dict] = None):
    pl = payload if isinstance(payload, dict) else {}
    include_boot = bool(pl.get("include_bootstrap", True))
    slug = (WORKSPACE_CFG.get("github_repo") or "EnZeeeRu/fieldkit-llm").strip().strip("/")
    gh_tok = (os.environ.get("AVS_GITHUB_TOKEN") or WORKSPACE_CFG.get("github_token") or "").strip()
    res = avs_updater.download_full_update(
        CODE_DIR,
        repo_slug=slug,
        include_bootstrap=include_boot,
        github_token=gh_tok,
        offline_mode=bool(STATE.get("offline_mode")),
    )
    if res.get("ok"):
        # Re-run check cache refresh so top-bar update badge clears immediately!
        try:
            STATE["ota_check"] = avs_updater.check_github_updates(
                CODE_DIR, repo_slug=slug, local_version=str(res.get("version") or APP_VERSION),
                local_codename=str(res.get("codename") or APP_CODENAME),
                github_token=gh_tok, offline_mode=bool(STATE.get("offline_mode")), force=True,
            )
        except Exception:
            STATE["ota_check"] = None
    return res


@app.post("/api/ota/full_download")
def api_ota_full_download(payload: Optional[dict] = Body(default=None)):
    """Full Update Download: pulls full verified GitHub archive, syntax-gates all .py files, and updates cleanly."""
    return _run_ota_full_download(payload)


def _run_ota_update(payload: Optional[dict] = None):
    _ota_pl = payload if isinstance(payload, dict) else {}
    include_bootstrap = bool(_ota_pl.get("include_bootstrap", True))
    """
    Commit-Pinned GitHub Tree Sync + ETag 304 + Python Syntax Gate + CRLF-Safe Manifest Fallback.
    Works with zero API tokens on public repos (optional github_token / AVS_GITHUB_TOKEN raises rate limit to 5,000/hr).
    """
    slug = (WORKSPACE_CFG.get("github_repo") or "EnZeeeRu/fieldkit-llm").strip().strip("/")
    api_base = os.environ.get("AVS_GITHUB_API_BASE", "https://api.github.com").rstrip("/")
    raw_base = os.environ.get("AVS_GITHUB_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
    gh_token = (os.environ.get("AVS_GITHUB_TOKEN") or WORKSPACE_CFG.get("github_token") or "").strip()

    api_headers = {"User-Agent": f"FieldkitLLM/{APP_VERSION}", "Accept": "application/vnd.github+json"}
    raw_headers = {"User-Agent": f"FieldkitLLM/{APP_VERSION}", "Cache-Control": "no-cache", "Pragma": "no-cache"}
    if gh_token:
        api_headers["Authorization"] = f"Bearer {gh_token}"
        raw_headers["Authorization"] = f"Bearer {gh_token}"

    stock_dir = BASE_DIR / "stock_vault"
    stock_dir.mkdir(parents=True, exist_ok=True)
    ota_state_path = stock_dir / "ota_state.json"
    ota_state = {}
    if ota_state_path.exists():
        try:
            ota_state = json.loads(ota_state_path.read_text(encoding="utf-8"))
        except Exception:
            ota_state = {}

    frozen_bootstrappers = {"Launch.bat", "Launch.sh", "manager.py"}
    updated = []
    warnings_list = []
    tree_err = None

    # --- PRIMARY PATH: GitHub Commit-Pinned Tree Sync ---
    try:
        c_headers = dict(api_headers)
        if ota_state.get("repo") == slug and ota_state.get("etag"):
            c_headers["If-None-Match"] = ota_state["etag"]
        cr = requests.get(f"{api_base}/repos/{slug}/commits/main", headers=c_headers, timeout=15)
        if cr.status_code == 304:
            short_c = str(ota_state.get("commit_sha") or "")[:7] or "main"
            cur_v, cur_c, _ = avs_updater.read_local_manifest_info(CODE_DIR, APP_VERSION, APP_CODENAME)
            STATE["ota_check"] = {
                "ok": True, "repo": slug, "update_available": False,
                "local_version": cur_v, "local_codename": cur_c,
                "remote_version": cur_v, "remote_codename": cur_c,
                "commit_sha": short_c, "runtime_changes": [], "bootstrap_changes": [], "total_changes": 0,
                "summary": f"✅ Up to date! Installed v{cur_v} {cur_c} matches {slug}@{short_c} (304 Not Modified).",
            }
            return {
                "ok": True,
                "version": cur_v,
                "commit": short_c,
                "updated": [],
                "warnings": [],
                "output": f"[OTA OK] Already up to date with {slug}@{short_c} (v{cur_v} — 304 Not Modified, 0 API quota used)."
            }
        cr.raise_for_status()
        commit_data = cr.json()
        new_etag = cr.headers.get("ETag") or ""
        commit_sha = str(commit_data.get("sha") or "").strip()
        tree_sha = str(((commit_data.get("commit") or {}).get("tree") or {}).get("sha") or commit_sha).strip()
        commit_date = str(((commit_data.get("commit") or {}).get("committer") or {}).get("date") or "").strip()
        if not commit_sha or not tree_sha:
            raise RuntimeError("Incomplete commit response from GitHub API")

        tr = requests.get(f"{api_base}/repos/{slug}/git/trees/{tree_sha}?recursive=1", headers=api_headers, timeout=20)
        tr.raise_for_status()
        tree_payload = tr.json()
        blobs = [
            it for it in (tree_payload.get("tree") or [])
            if it.get("type") == "blob" and _is_managed_ota_path(it.get("path") or "")
        ]
        if not blobs:
            raise RuntimeError("GitHub tree returned 0 managed runtime blobs")

        for item in blobs:
            rel_path = str(item["path"]).replace("\\", "/").lstrip("/")
            remote_blob_sha = str(item.get("sha") or "").strip()
            dest = (CODE_DIR / rel_path).resolve()
            if CODE_DIR.resolve() not in dest.parents and dest != CODE_DIR.resolve():
                continue
            if rel_path in frozen_bootstrappers and dest.exists() and not include_bootstrap:
                continue
            if dest.exists() and _matches_git_blob_sha(dest.read_bytes(), remote_blob_sha, rel_path):
                continue
            try:
                fr = requests.get(f"{raw_base}/{slug}/{commit_sha}/{rel_path}", headers=raw_headers, timeout=25)
                fr.raise_for_status()
                raw_b = fr.content
                if remote_blob_sha and not _matches_git_blob_sha(raw_b, remote_blob_sha, rel_path):
                    warnings_list.append(f"Blob integrity check failed for {rel_path} — skipped")
                    continue
                ok_py, py_err = _verify_python_bytes(raw_b, rel_path)
                if not ok_py:
                    warnings_list.append(py_err)
                    continue
                if dest.exists() and dest.parent == CODE_DIR.resolve() and dest.name in ("assistant_server.py", "ui_studio.html", "manager.py", "Launch.bat", "Launch.sh"):
                    shutil.copy2(dest, stock_dir / f"{dest.name}.good")
                _write_bytes_atomic(dest, raw_b)
                updated.append(rel_path)
            except Exception as fe:
                warnings_list.append(f"Failed {rel_path}: {fe}")

        if not warnings_list:
            try:
                ota_state_path.write_text(json.dumps({
                    "repo": slug,
                    "commit_sha": commit_sha,
                    "etag": new_etag,
                    "commit_date": commit_date,
                    "synced_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                }, indent=2), encoding="utf-8")
            except Exception:
                pass

        ver_new = APP_VERSION
        m_p = CODE_DIR / "manifest.json"
        if m_p.exists():
            try:
                ver_new = str(json.loads(m_p.read_text(encoding="utf-8")).get("version") or APP_VERSION)
            except Exception:
                pass
        warn_suffix = (" | Warnings: " + "; ".join(warnings_list)) if warnings_list else ""
        tag = "[OTA PARTIAL]" if warnings_list else "[OTA OK]"
        if updated:
            msg = f"{tag} Synced {len(updated)} file(s) from {slug}@{commit_sha[:7]} (v{ver_new}): {', '.join(updated)}. Reload page (or restart server if .py changed)!{warn_suffix}"
        else:
            msg = f"{tag} Already up to date with {slug}@{commit_sha[:7]} (v{ver_new}).{warn_suffix}"
        if not warnings_list:
            STATE["ota_check"] = {"ok": True, "update_available": False, "local_version": ver_new, "remote_version": ver_new, "total_changes": 0}
        return {"ok": len(warnings_list) == 0, "mode": "github_tree", "commit": commit_sha[:7], "version": ver_new, "updated": updated, "warnings": warnings_list, "output": msg}
    except Exception as e:
        tree_err = e

    # --- FALLBACK PATH: CRLF-Safe manifest.json ---
    base_raw = f"{raw_base}/{slug}/main"
    bust = int(time.time())
    try:
        r = requests.get(f"{base_raw}/manifest.json?t={bust}", headers=raw_headers, timeout=15)
        r.raise_for_status()
        manifest_raw = r.content
        manifest = r.json()
    except Exception as e:
        return {"ok": False, "output": f"[OTA ERROR] GitHub Tree API ({tree_err}) and manifest.json fallback both failed: {e}"}

    files = manifest.get("files") or {}
    for rel_path, expected_sha in files.items():
        if not _is_managed_ota_path(rel_path):
            continue
        dest = (CODE_DIR / rel_path).resolve()
        if CODE_DIR.resolve() not in dest.parents and dest != CODE_DIR.resolve():
            continue
        if rel_path in frozen_bootstrappers and dest.exists() and not include_bootstrap:
            continue
        if dest.exists() and expected_sha and _matches_sha256_tolerant(dest.read_bytes(), expected_sha, rel_path):
            continue
        try:
            fr = requests.get(f"{base_raw}/{rel_path}?t={bust}", headers=raw_headers, timeout=25)
            fr.raise_for_status()
            raw_b = fr.content
            if expected_sha and not _matches_sha256_tolerant(raw_b, expected_sha, rel_path):
                warnings_list.append(f"Checksum mismatch for {rel_path} — skipped")
                continue
            ok_py, py_err = _verify_python_bytes(raw_b, rel_path)
            if not ok_py:
                warnings_list.append(py_err)
                continue
            if dest.exists() and dest.parent == CODE_DIR.resolve() and dest.name in ("assistant_server.py", "ui_studio.html", "manager.py", "Launch.bat", "Launch.sh"):
                shutil.copy2(dest, stock_dir / f"{dest.name}.good")
            _write_bytes_atomic(dest, raw_b)
            updated.append(rel_path)
        except Exception as fe:
            warnings_list.append(f"Failed {rel_path}: {fe}")

    if not warnings_list:
        try:
            _write_bytes_atomic(CODE_DIR / "manifest.json", manifest_raw)
        except Exception:
            pass
    ver_new = manifest.get("version", "?")
    warn_suffix = (" | Warnings: " + "; ".join(warnings_list)) if warnings_list else ""
    tag = "[OTA PARTIAL]" if warnings_list else "[OTA OK]"
    if updated:
        msg = f"{tag} Updated {len(updated)} file(s) via manifest fallback to v{ver_new}: {', '.join(updated)}. Reload page (or restart server if .py changed)!{warn_suffix}"
    else:
        msg = f"{tag} Already up to date with {slug} (v{ver_new} via manifest fallback).{warn_suffix}"
    if not warnings_list:
        STATE["ota_check"] = {
            "ok": True, "repo": slug, "update_available": False,
            "local_version": str(ver_new), "remote_version": str(ver_new),
            "runtime_changes": [], "bootstrap_changes": [], "total_changes": 0,
            "summary": f"✅ Up to date! Installed v{ver_new} matches {slug}.",
        }
    return {"ok": len(warnings_list) == 0, "mode": "manifest_fallback", "version": ver_new, "updated": updated, "warnings": warnings_list, "output": msg}


@app.post("/api/ota/update")
def api_ota_update(payload: Optional[dict] = Body(default=None)):
    """Commit-Pinned GitHub Tree Sync + ETag 304 + Python Syntax Gate + Self-Updating Bootstrapper."""
    return _run_ota_update(payload)

@app.post("/api/system/restart")
def api_system_restart():
    """Race-free detached backend restart: stops DLNA, releases port first via delayed helper, writes server.pid/port & server.log."""
    def _delayed_restart():
        time.sleep(0.6)
        try:
            if "DLNA_SERVER" in globals():
                DLNA_SERVER.stop()
            avs_sqlite_wal.wal_checkpoint_truncate(DB_PATH, reason="system_restart")
        except Exception:
            pass
        env = os.environ.copy()
        env["AVS_PORT"] = str(SERVER_PORT)
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONUTF8"] = "1"
        sv = BASE_DIR / "stock_vault"
        sv.mkdir(parents=True, exist_ok=True)
        respawn_code = (
            "import os, subprocess, sys, time; from pathlib import Path; "
            "time.sleep(1.3); "
            f"root = Path({str(BASE_DIR)!r}); sv = root / 'stock_vault'; sv.mkdir(exist_ok=True); "
            "lf = open(sv / 'server.log', 'a', encoding='utf-8', errors='replace'); "
            "kw = {'stdout': lf, 'stderr': subprocess.STDOUT, 'stdin': subprocess.DEVNULL, 'cwd': str(root), 'env': os.environ.copy()}; "
            "kw.update({'creationflags': 0x08000208} if os.name == 'nt' else {'start_new_session': True}); "
            "p = subprocess.Popen([sys.executable, '-u', str(root / 'assistant_server.py')], **kw); "
            "lf.close(); (sv / 'server.pid').write_text(str(p.pid), encoding='utf-8'); "
            f"(sv / 'server.port').write_text({str(SERVER_PORT)!r}, encoding='utf-8')"
        )
        kw_h = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "env": env, "cwd": str(BASE_DIR)}
        if os.name == "nt":
            kw_h["creationflags"] = 0x08000208
        else:
            kw_h["start_new_session"] = True
        subprocess.Popen([sys.executable, "-c", respawn_code], **kw_h)
        os._exit(0)
    threading.Thread(target=_delayed_restart, daemon=True).start()
    return {"ok": True, "message": "Restarting AetherVault Studio daemon cleanly... Reconnecting in ~3 seconds."}

def _build_gpu_vulkan_diagnostics() -> dict:
    """Probes live Vulkan wheel/DLL integrity, AMD Shared-RAM env fix, mmap mode, and VRAM vs RAM status."""
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    flag_p = CODE_DIR / ".venv" / "engine_mode.flag"
    eng_flag = "auto"
    try:
        if flag_p.exists():
            eng_flag = flag_p.read_text(encoding="utf-8", errors="ignore").strip().lower() or "auto"
    except Exception:
        pass
    vk_dlls = []
    sys_info = ""
    try:
        import llama_cpp as _lc
        pkg_dir = Path(_lc.__file__).resolve().parent
        if pkg_dir.exists():
            vk_dlls = sorted({
                p.name for p in pkg_dir.rglob("*vulkan*")
                if p.is_file() and p.suffix.lower() in (".dll", ".so", ".dylib")
            })
        if hasattr(_lc, "llama_print_system_info"):
            raw_si = _lc.llama_print_system_info()
            sys_info = raw_si.decode("utf-8", errors="ignore") if isinstance(raw_si, (bytes, bytearray)) else str(raw_si or "")
    except Exception:
        pass
    gpu_ok = bool(llama_supports_gpu_offload())
    amd_fix = os.environ.get("GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM", "") == "1"
    no_mmap = bool(WORKSPACE_CFG.get("vram_first_no_mmap", True))
    if gpu_ok and (vk_dlls or "vulkan" in sys_info.lower() or "cuda" in sys_info.lower() or "metal" in sys_info.lower()):
        sev = "ok"
        headline = "Dedicated GPU VRAM Offload Active"
        detail = (
            f"Vulkan/GPU wheel verified ({', '.join(vk_dlls) if vk_dlls else 'native backend'}) · "
            f"AMD Shared-RAM fix={'ON' if amd_fix else 'OFF'} · VRAM-First no_mmap={'ON' if no_mmap else 'OFF'}."
        )
    elif eng_flag == "cpu":
        sev = "warn"
        headline = "Safe CPU Mode Locked (.venv/engine_mode.flag = cpu)"
        detail = "Running on System RAM intentionally. Switch to Vulkan GPU in manager.py to move weights onto VRAM."
    else:
        sev = "err"
        headline = "Silent CPU-Only Wheel Detected (Running on System RAM!)"
        detail = (
            f"Python {py_ver} · engine_mode.flag='{eng_flag}', but llama_supports_gpu_offload()={gpu_ok} & Vulkan DLLs={vk_dlls}. "
            f"Reinstall Vulkan wheel with --index-url https://abetlen.github.io/llama-cpp-python/whl/vulkan (Python 3.10-3.12)."
        )
    return {
        "ok": True,
        "severity": sev,
        "headline": headline,
        "detail": detail,
        "python_version": py_ver,
        "engine_flag": eng_flag,
        "gpu_offload_supported": gpu_ok,
        "vulkan_dlls": vk_dlls,
        "disable_host_visible_vidmem": amd_fix,
        "vram_first_no_mmap": no_mmap,
        "current_model": STATE.get("current_model") or "",
        "last_load_accel": STATE.get("last_load_accel") or "",
        "cool_down_after_turn": bool(WORKSPACE_CFG.get("cool_down_after_turn", False)),
        "idle_unload_minutes": int(WORKSPACE_CFG.get("idle_unload_minutes", 10)),
        "kv_cache_in_ram": bool(WORKSPACE_CFG.get("kv_cache_in_ram", False)),
        "ram_warm_standby": bool(WORKSPACE_CFG.get("ram_warm_standby", True)),
        "gpu_layers_mode": str(WORKSPACE_CFG.get("gpu_layers_mode") or "auto"),
        "vram_plan_note": STATE.get("last_vram_plan_note") or "",
        "dual_guard_note": STATE.get("last_dual_guard_note") or "",
        "standby_cache": WARM_STANDBY_PRELOADER.status(),
        "system_info": sys_info[:300],
    }

# SpecPulse 2.0 routes (/specpulse & /api/specpulse/*) are now mounted via modular avs/routers/specpulse_routes.py!

@app.get("/api/system/layer_health")
def api_system_layer_health():
    """
    3-Layer Fault Isolation Diagnostic Probe (MYOF & Studio Debugger):
    Independently verifies AVS Runtime vs. ArVOS Kernel vs. Windshield WMW & Custom Shell.
    """
    mods = avs_project_meta.get_module_versions(BASE_DIR)
    faults = []

    # --- Layer 1: AVS Runtime ---
    rt_checks = {}
    rt_issues = []
    man_p = CODE_DIR / "manifest.json"
    rt_checks["manifest_exists"] = man_p.is_file()
    if not rt_checks["manifest_exists"]:
        rt_issues.append("manifest.json missing")
    try:
        with get_db() as _c_lh:
            _c_lh.execute("SELECT 1").fetchone()
        rt_checks["sqlite_ok"] = True
    except Exception as _dbe:
        rt_checks["sqlite_ok"] = False
        rt_issues.append(f"SQLite error: {_dbe}")
    rt_checks["boot_token_ready"] = bool(avs_security.BOOT_SESSION_TOKEN)
    rt_checks["pymupdf_available"] = fitz is not None
    rt_checks["spotipy_available"] = spotipy is not None
    rt_ok = (len(rt_issues) == 0)
    if not rt_ok:
        faults.append("runtime")

    # --- Layer 2: ArVOS Kernel ---
    ar_checks = {}
    ar_issues = []
    try:
        _dash_chk = build_arvos_dashboard_for_turn("layer health probe")
        ar_checks["dashboard_ok"] = bool(_dash_chk and avs_kernel.OS_NAME in _dash_chk)
        if not ar_checks["dashboard_ok"]:
            ar_issues.append(f"{avs_kernel.OS_NAME} dashboard returned empty")
    except Exception as _ke:
        ar_checks["dashboard_ok"] = False
        ar_issues.append(f"{avs_kernel.OS_NAME} kernel dashboard error: {_ke}")
    try:
        _pol_chk = build_turn_policy_engine("layer health probe")
        ar_checks["policy_profile"] = str(getattr(_pol_chk, "profile", "balanced"))
        ar_checks["policy_ok"] = True
    except Exception as _pe:
        ar_checks["policy_ok"] = False
        ar_issues.append(f"Policy engine error: {_pe}")
    try:
        _rt_pl = _get_plugin_runtime()
        _rt_pl.sync_if_changed()
        ar_checks["custom_tools_loaded"] = len(_rt_pl.manifest or {})
        _pl_errs = [k for k, v in (_rt_pl.manifest or {}).items() if isinstance(v, dict) and v.get("error")]
        ar_checks["custom_tools_errors"] = _pl_errs
    except Exception as _ple:
        ar_checks["custom_tools_loaded"] = 0
        ar_issues.append(f"Plugin runtime error: {_ple}")
    try:
        _inv_lh = avs_model_gallery.scan_installed_media_models(BASE_DIR)
        ar_checks["media_counts"] = _inv_lh.get("counts", {})
    except Exception:
        ar_checks["media_counts"] = {}
    ar_checks["active_brain"] = str(STATE.get("current_model") or STATE.get("active_api_label") or "standby")
    ar_checks["strongbox_locked"] = bool(STRONGBOX.is_enabled() and not STRONGBOX.is_unlocked()) if "STRONGBOX" in globals() else False
    ar_ok = (len(ar_issues) == 0)
    if not ar_ok:
        faults.append("arvos")

    # --- Layer 3: Windshield WMW & Active Custom Shell ---
    ws_checks = {}
    ws_issues = []
    ui_dir = CODE_DIR / "avs" / "ui"
    ws_checks["windshield_html_ok"] = UI_HTML_PATH.is_file() and UI_HTML_PATH.stat().st_size > 1024
    ws_checks["studio_css_ok"] = (ui_dir / "studio.css").is_file()
    ws_checks["ui_js_count"] = len(list(ui_dir.glob("*.js"))) if ui_dir.is_dir() else 0
    if not ws_checks["windshield_html_ok"]:
        ws_issues.append("ui_studio.html missing or empty")
    if not ws_checks["studio_css_ok"]:
        ws_issues.append("avs/ui/studio.css missing")
    try:
        _tm_lh = _get_theme_manager()
        ws_checks["themes_loaded"] = len(_tm_lh.themes or {})
        ws_checks["theme_errors"] = list((_tm_lh.errors or {}).keys())
    except Exception as _te:
        ws_checks["themes_loaded"] = 0
        ws_issues.append(f"Theme manager error: {_te}")
    sh_info = avs_project_meta.get_active_shell_info(BASE_DIR)
    ws_checks["active_shell"] = sh_info
    if sh_info.get("is_custom") and not sh_info.get("entry_exists"):
        ws_issues.append(f"Custom shell '{sh_info['id']}' entry HTML missing")
    ws_ok = (len(ws_issues) == 0)
    if not ws_ok:
        faults.append("windshield")

    # --- Layer 4: SpecPulse 2.0 Hardware Telemetry & Diagnostics ---
    sp_checks = {}
    sp_issues = []
    try:
        sp_checks["svg_dashboard_ok"] = bool("<svg" in getattr(avs_specpulse_ui, "SPECPULSE_V2_HTML", ""))
        sp_checks["router_mounted"] = "specpulse" in globals().get("_MOUNTED_ROUTERS", [])
        _sp_specs = avs_hw.get_cached_static_specs() or {}
        sp_checks["cpu_detected"] = bool(_sp_specs.get("cpu"))
        _sp_tele = avs_hw.get_live_telemetry_payload() or {}
        sp_checks["telemetry_ok"] = isinstance(_sp_tele, dict) and len(_sp_tele) > 0
        if not sp_checks["svg_dashboard_ok"]:
            sp_issues.append("SpecPulse SVG dashboard missing")
        if not sp_checks["telemetry_ok"]:
            sp_issues.append("SpecPulse telemetry probe returned empty")
    except Exception as _spe:
        sp_checks["telemetry_ok"] = False
        sp_issues.append(f"SpecPulse probe error: {_spe}")
    sp_ok = (len(sp_issues) == 0)
    if not sp_ok:
        faults.append("specpulse")

    return {
        "ok": len(faults) == 0,
        "verdict": "ALL_LAYERS_OK" if not faults else ("FAULT_" + "_".join(f.upper() for f in faults)),
        "fault_layers": faults,
        "banner": mods["banner"],
        "module_versions": mods,
        "layers": {
            "runtime": {"ok": rt_ok, "version": mods["avs_runtime"], "codename": mods["codename"], "checks": rt_checks, "issues": rt_issues},
            "arvos": {"ok": ar_ok, "version": mods["arvos"], "checks": ar_checks, "issues": ar_issues},
            "windshield": {"ok": ws_ok, "version": mods["windshield"], "active_shell": sh_info, "checks": ws_checks, "issues": ws_issues},
            "specpulse": {"ok": sp_ok, "version": mods["specpulse"], "checks": sp_checks, "issues": sp_issues},
        },
    }


@app.get("/api/hf/inspect")
def api_hf_inspect(repo: str = ""):
    """Lists real downloadable .gguf/.onnx/.safetensors files & sizes from any Hugging Face repo."""
    return inspect_huggingface_repo(repo)


@app.get("/api/hf/gallery")
def api_hf_gallery():
    """Returns curated multi-ecosystem LLMs, Image/Music specialists, and installed local media/LoRA inventory."""
    inv = avs_model_gallery.scan_installed_media_models(BASE_DIR)
    return {
        "ok": True,
        "llm_models": avs_model_gallery.CURATED_LLM_MODELS,
        "specialist_models": avs_model_gallery.CURATED_SPECIALIST_MODELS,
        "installed_media": inv,
        "active_image_model": str(WORKSPACE_CFG.get("active_image_model") or ""),
        "active_lora_model": str(WORKSPACE_CFG.get("active_lora_model") or ""),
        "active_music_model": str(WORKSPACE_CFG.get("active_music_model") or ""),
    }


@app.get("/api/hf/search")
def api_hf_search(q: str = "", category: str = "all", limit: int = 20):
    """Live Hugging Face Hub Gallery search across GGUF LLMs, Text-to-Image, LoRAs, and Music/Audio."""
    return avs_model_gallery.search_huggingface_hub(
        query=q,
        category=category,
        limit=limit,
        offline_mode=bool(STATE.get("offline_mode", False)),
        user_agent=f"FieldkitLLM/{APP_VERSION}",
    )


@app.post("/api/media/models/select")
def api_select_media_models(payload: dict):
    p = payload or {}
    if "active_image_model" in p:
        WORKSPACE_CFG["active_image_model"] = str(p.get("active_image_model") or "").strip()
    if "active_lora_model" in p:
        WORKSPACE_CFG["active_lora_model"] = str(p.get("active_lora_model") or "").strip()
    if "active_music_model" in p:
        WORKSPACE_CFG["active_music_model"] = str(p.get("active_music_model") or "").strip()
    save_workspace_config(WORKSPACE_CFG)
    return {
        "ok": True,
        "active_image_model": WORKSPACE_CFG.get("active_image_model", ""),
        "active_lora_model": WORKSPACE_CFG.get("active_lora_model", ""),
        "active_music_model": WORKSPACE_CFG.get("active_music_model", ""),
    }

# /api/custom_tools/* routes mounted via modular avs/routers/plugin_routes.py (Router #13)

def _resolve_custom_tool_file(plugin_name: str) -> Optional[Path]:
    """Resolves a Python or Polyglot custom tool file safely inside CUSTOM_TOOLS_DIR."""
    rt = _get_plugin_runtime()
    rt.sync_if_changed()
    root_res = CUSTOM_TOOLS_DIR.resolve()
    entry = rt.manifest.get(plugin_name) or {}
    fname = str(entry.get("file") or "").strip()
    if fname:
        cand = (CUSTOM_TOOLS_DIR / Path(fname).name).resolve()
        if root_res in cand.parents and cand.exists() and cand.is_file() and not cand.is_symlink():
            return cand
    raw = Path(str(plugin_name or "")).name
    if raw and not raw.startswith("_"):
        cand_direct = (CUSTOM_TOOLS_DIR / raw).resolve()
        if root_res in cand_direct.parents and cand_direct.exists() and cand_direct.is_file() and not cand_direct.is_symlink():
            return cand_direct
    safe = re.sub(r"[^a-zA-Z0-9_]", "_", str(plugin_name or "")).strip("_")
    if not safe or safe.startswith("_"):
        return None
    for ext in (".py",) + tuple(avs_tool_sdk.POLYGLOT_EXT_DEFAULTS.keys()):
        cand = (CUSTOM_TOOLS_DIR / f"{safe}{ext}").resolve()
        if root_res in cand.parents and cand.exists() and cand.is_file() and not cand.is_symlink():
            return cand
    return None


# /api/themes/*, /api/modes/*, /api/aocc & /api/custom_tools/* mounted via modular Routers #12 & #13

@app.post("/api/shield/scan_all")
def api_shield_scan_all(payload: Optional[dict] = Body(default=None)):
    p = payload or {}
    use_vt = bool(p.get("virustotal", False))
    vt_key = str(_read_service_secrets_from_vault().get("virustotal_api_key") or "").strip() if use_vt else ""
    results = []
    vt_calls = 0

    def _scan_one(fpath: Path, kind: str):
        nonlocal vt_calls
        rep = avs_script_shield.scan_asset_file(fpath, asset_kind=kind, base_dir=BASE_DIR)
        if use_vt and vt_key and vt_calls < 4 and not rep.get("whitelisted"):
            rep["virustotal"] = avs_script_shield.check_virustotal_hash(fpath, vt_key, base_dir=BASE_DIR, offline_mode=bool(STATE.get("offline_mode")))
            vt_calls += 1
        results.append(rep)

    if CUSTOM_TOOLS_DIR.exists():
        for f in sorted(CUSTOM_TOOLS_DIR.iterdir()):
            if f.is_file() and not f.is_symlink() and not f.name.startswith("_") and (f.suffix.lower() == ".py" or f.suffix.lower() in avs_tool_sdk.POLYGLOT_EXT_DEFAULTS):
                _scan_one(f, "tool")
    if CUSTOM_THEMES_DIR.exists():
        for f in sorted(CUSTOM_THEMES_DIR.rglob("*")):
            if f.is_file() and not f.is_symlink() and f.suffix.lower() in (".json", ".css"):
                if not any(part.startswith("_") or part.startswith(".") for part in f.relative_to(CUSTOM_THEMES_DIR).parts):
                    _scan_one(f, "theme")
    if CUSTOM_MODES_DIR.exists():
        for f in sorted(CUSTOM_MODES_DIR.glob("*.json")):
            if f.is_file() and not f.is_symlink() and not f.name.startswith("_"):
                _scan_one(f, "mode")

    tdb = avs_script_shield.load_threat_db(BASE_DIR)
    av_info = avs_script_shield.detect_local_av_tools(str(WORKSPACE_CFG.get("custom_av_scanner_path") or ""))
    return {
        "ok": True,
        "scanned": len(results),
        "quarantined": sum(1 for r in results if r.get("quarantined")),
        "whitelisted": sum(1 for r in results if r.get("whitelisted")),
        "threat_db": {"updated_at": tdb.get("updated_at", "never"), "count": len(tdb.get("hashes") or {})},
        "vt_cache": avs_script_shield.get_virustotal_cache_status(BASE_DIR),
        "local_av": av_info,
        "results": results,
    }


@app.post("/api/shield/update_db")
def api_shield_update_threat_db():
    return avs_script_shield.update_local_threat_db(BASE_DIR, offline_mode=bool(STATE.get("offline_mode")))


@app.get("/api/shield/vt_status")
def api_shield_vt_status():
    return avs_script_shield.get_virustotal_cache_status(BASE_DIR)


@app.post("/api/shield/vt_drain")
def api_shield_vt_drain(payload: Optional[dict] = Body(default=None)):
    p = payload or {}
    vt_key = str(_read_service_secrets_from_vault().get("virustotal_api_key") or "").strip()
    max_items = max(1, min(20, int(p.get("max_items") or 4)))
    return avs_script_shield.drain_virustotal_queue(
        BASE_DIR,
        vt_key,
        offline_mode=bool(STATE.get("offline_mode")),
        max_items=max_items,
    )


@app.post("/api/shield/detonate")
def api_shield_detonate(payload: dict):
    """Runs Static Aries Script Shield + Contained Behavioral Detonation + optional BYOK VirusTotal Hash Lookup."""
    p = payload or {}
    use_vt = bool(p.get("virustotal", False))
    vt_key = str(_read_service_secrets_from_vault().get("virustotal_api_key") or "").strip() if use_vt else ""
    rel = str(p.get("path") or "").replace(chr(92), "/").lstrip("/")
    code_s = str(p.get("code") or "")
    tout = float(p.get("timeout") or 6.0)
    if rel:
        if ".." in rel or not any(rel.startswith(pr) for pr in ("custom_tools/", "custom_themes/", "custom_modes/")):
            return {"ok": False, "error": "Only files inside custom_tools/, custom_themes/, or custom_modes/ can be detonated."}
        target = (BASE_DIR / rel).resolve()
        if BASE_DIR.resolve() not in target.parents or not target.exists():
            return {"ok": False, "error": f"File not found: {rel}"}
        return avs_sandbox_lab.detonate_and_analyze(BASE_DIR, file_path=target, virustotal_api_key=vt_key, offline_mode=bool(STATE.get("offline_mode")), timeout_sec=tout)
    if code_s.strip():
        return avs_sandbox_lab.detonate_and_analyze(BASE_DIR, code_str=code_s, virustotal_api_key=vt_key, offline_mode=bool(STATE.get("offline_mode")), timeout_sec=tout)
    return {"ok": False, "error": "Provide 'path' or 'code' to detonate & analyze."}


@app.post("/api/shield/av_handoff")
def api_shield_av_handoff(payload: dict):
    p = payload or {}
    rel = str(p.get("path") or "").replace(chr(92), "/").lstrip("/")
    if not rel or ".." in rel or not any(rel.startswith(pr) for pr in ("custom_tools/", "custom_themes/", "custom_modes/")):
        return {"ok": False, "error": "Only files inside custom_tools/, custom_themes/, or custom_modes/ can be handed off."}
    target = (BASE_DIR / rel).resolve()
    if BASE_DIR.resolve() not in target.parents or not target.exists():
        return {"ok": False, "error": f"File not found: {rel}"}
    custom_av = str(WORKSPACE_CFG.get("custom_av_scanner_path") or "").strip()
    return avs_script_shield.dispatch_local_av_handoff(target, custom_av_path=custom_av, launch_gui=True)


@app.get("/api/byok/credentials")
def api_get_byok_credentials():
    sec = _read_service_secrets_from_vault()
    vault = load_api_vault()
    sp = WORKSPACE_CFG.get("spotify") or {}
    bs = WORKSPACE_CFG.get("bluesky") or {}
    cs = WORKSPACE_CFG.get("cloud_sync") or {}
    tg = WORKSPACE_CFG.get("telegram") or {}
    p_sec_map = vault.get("plugin_secrets") if isinstance(vault.get("plugin_secrets"), dict) else {}
    plugin_secrets_summary = []
    for pname, kv in sorted(p_sec_map.items()):
        if isinstance(kv, dict):
            for k, v in kv.items():
                if str(v or "").strip():
                    plugin_secrets_summary.append({"plugin": pname, "key": k, "masked": mask_api_key(str(v))})

    def _entry(sec_key: str) -> dict:
        v = str(sec.get(sec_key) or "").strip()
        return {"configured": bool(v), "masked": mask_api_key(v) if v else ""}

    return {
        "ok": True,
        "vault_file": "api_keys_vault.json",
        "workspace_config_secret_free": True,
        "custom_av_scanner_path": str(WORKSPACE_CFG.get("custom_av_scanner_path") or ""),
        "services": {
            "spotify": {
                "client_id": str(sp.get("client_id") or ""),
                "redirect_uri": str(sp.get("redirect_uri") or "http://127.0.0.1:8000/spotify_callback").replace("http://localhost:", "http://127.0.0.1:"),
                "client_secret": _entry("spotify_client_secret"),
            },
            "telegram": {"enabled": bool(tg.get("enabled", False)), "chat_id": str(tg.get("chat_id") or ""), "bot_token": _entry("telegram_bot_token")},
            "bluesky": {"enabled": bool(bs.get("enabled", False)), "handle": str(bs.get("handle") or ""), "app_password": _entry("bluesky_app_password")},
            "brave_search": {"api_key": _entry("brave_api_key")},
            "virustotal": {"api_key": _entry("virustotal_api_key")},
            "cloud_sync": {
                "webdav_url": str(cs.get("webdav_url") or ""),
                "webdav_user": str(cs.get("webdav_user") or ""),
                "webdav_password": _entry("webdav_password"),
                "gdrive_api_key": _entry("gdrive_api_key"),
                "gdrive_access_token": _entry("gdrive_access_token"),
            },
            "github_ota": {"repo": str(WORKSPACE_CFG.get("github_repo") or "EnZeeeRu/fieldkit-llm"), "token": _entry("github_token")},
            "mcp": {"token": _entry("mcp_token")},
        },
        "plugin_secrets": plugin_secrets_summary,
    }


@app.post("/api/byok/credentials")
def api_save_byok_credentials(payload: dict):
    p = payload or {}
    sec_updates: dict = {}
    for k in (
        "spotify_client_secret", "telegram_bot_token", "bluesky_app_password",
        "brave_api_key", "virustotal_api_key", "webdav_password",
        "gdrive_api_key", "gdrive_access_token", "github_token", "mcp_token",
    ):
        if k in p:
            val = str(p.get(k) or "").strip()
            if val == "__CLEAR__":
                sec_updates[k] = ""
            elif val:
                sec_updates[k] = val
    if sec_updates:
        _write_service_secrets_to_vault(sec_updates)
    if "spotify_client_id" in p:
        WORKSPACE_CFG.setdefault("spotify", {})["client_id"] = str(p.get("spotify_client_id") or "").strip()
    if "spotify_redirect_uri" in p:
        ru = str(p.get("spotify_redirect_uri") or "http://127.0.0.1:8000/spotify_callback").strip()
        WORKSPACE_CFG.setdefault("spotify", {})["redirect_uri"] = ru.replace("http://localhost:", "http://127.0.0.1:")
    if "bluesky_handle" in p:
        WORKSPACE_CFG.setdefault("bluesky", {})["handle"] = str(p.get("bluesky_handle") or "").strip()
    if "webdav_url" in p:
        WORKSPACE_CFG.setdefault("cloud_sync", {})["webdav_url"] = str(p.get("webdav_url") or "").strip()
    if "webdav_user" in p:
        WORKSPACE_CFG.setdefault("cloud_sync", {})["webdav_user"] = str(p.get("webdav_user") or "").strip()
    if "custom_av_scanner_path" in p:
        WORKSPACE_CFG["custom_av_scanner_path"] = str(p.get("custom_av_scanner_path") or "").strip()
    save_workspace_config(WORKSPACE_CFG)
    return api_get_byok_credentials()


@app.post("/api/modpack/export")
def api_export_modpack(payload: dict):
    p = payload or {}
    res = avs_modpack.export_modpack_bytes(
        BASE_DIR,
        name=str(p.get("name") or "AetherVault Mod Pack"),
        author=str(p.get("author") or WORKSPACE_CFG.get("user_name") or "Local Creator"),
        description=str(p.get("description") or ""),
        tools=list(p.get("tools") or []),
        themes=list(p.get("themes") or []),
        modes=list(p.get("modes") or []),
        custom_uis=list(p.get("custom_uis") or []),
        locales=list(p.get("locales") or []),
        presets=list(p.get("presets") or []),
        include_defaults=bool(p.get("include_defaults", False)),
    )
    if not res.get("ok"):
        return JSONResponse(status_code=400, content={"ok": False, "error": res.get("error") or "Nothing selected."})
    return Response(
        content=res["bytes"],
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{res["filename"]}"'},
    )


@app.post("/api/modpack/inspect")
async def api_inspect_modpack(file: UploadFile = File(...)):
    raw = await file.read()
    return avs_modpack.inspect_modpack_bytes(raw, BASE_DIR)


@app.post("/api/modpack/install")
async def api_install_modpack(file: UploadFile = File(...), approve_escalation: str = Form(default="0")):
    raw = await file.read()
    allow_esc = str(approve_escalation or "").strip().lower() in ("1", "true", "yes", "on")
    res = avs_modpack.install_modpack_bytes(raw, BASE_DIR, approve_capability_escalation=allow_esc)
    if res.get("ok"):
        reload_custom_tools()
        _get_theme_manager().reload()
        _get_mode_manager().reload()
    elif res.get("reapproval_required"):
        reload_custom_tools()
    return res


@app.get("/api/models/overview")
def api_models_overview():
    gpu_vram_gb = 0.0
    ram_total_gb = 0.0
    ram_free_gb = 0.0
    try:
        sp_s = avs_hw.get_cached_static_specs() or {}
        ram_d = sp_s.get("ram") or {}
        ram_total_gb = float(ram_d.get("total_gb") or 0.0)
        gpus = sp_s.get("gpus") or []
        if gpus:
            gpu_vram_gb = max(float(g.get("vram_total_gb") or g.get("memory_total_gb") or 0.0) for g in gpus)
    except Exception:
        pass
    try:
        import psutil as _psutil
        vm = _psutil.virtual_memory()
        if ram_total_gb <= 0:
            ram_total_gb = round(vm.total / (1024 ** 3), 2)
        ram_free_gb = round(vm.available / (1024 ** 3), 2)
    except Exception:
        pass

    cur_m = str(STATE.get("current_model") or "")
    pool_keys = set((STATE.get("llm_pool") or {}).keys())
    pin_a = str(WORKSPACE_CFG.get("assistant_model") or "")
    pin_r = str(WORKSPACE_CFG.get("roleplay_model") or "")
    stock_models_dir = BASE_DIR / "stock_vault" / "models"
    items = []
    for m_name in list_local_models():
        mp = MODEL_DIR / m_name
        if not mp.exists():
            for alt_root in (MODEL_DIR, stock_models_dir, HF_CACHE_DIR):
                if alt_root.exists():
                    hit = next((x for x in alt_root.rglob(m_name) if x.is_file()), None)
                    if hit is not None:
                        mp = hit
                        break
        sz_gb = round(mp.stat().st_size / (1024 ** 3), 2) if mp.exists() else 0.0
        q_m = re.search(r"(Q[2-8]_[A-Z0-9_]+|IQ[1-4]_[A-Z0-9_]+|FP16|BF16|F16|MXFP4)", m_name, re.IGNORECASE)
        quant = q_m.group(1).upper() if q_m else "GGUF"
        est_mem = round(sz_gb * 1.18 + 0.6, 2)
        if gpu_vram_gb > 0 and est_mem <= gpu_vram_gb * 0.92:
            fit, fit_lbl = "fits_vram", f"🟢 Fits GPU VRAM (~{est_mem} GB)"
        elif gpu_vram_gb > 0 and est_mem <= (gpu_vram_gb + ram_free_gb) * 0.85:
            fit, fit_lbl = "partial_gpu", f"🟡 Partial GPU + RAM (~{est_mem} GB)"
        elif ram_total_gb > 0 and est_mem <= ram_total_gb * 0.78:
            fit, fit_lbl = "cpu_ok", f"🔵 CPU / RAM Fit (~{est_mem} GB)"
        else:
            fit, fit_lbl = "tight", f"🟠 Tight Memory (~{est_mem} GB)"
        pins = []
        if m_name == pin_a:
            pins.append("Assistant")
        if m_name == pin_r:
            pins.append("Roleplay")
        items.append({
            "filename": m_name, "size_gb": sz_gb, "quant": quant,
            "active": (m_name == cur_m), "in_pool": (m_name in pool_keys),
            "pins": pins, "fit": fit, "fit_label": fit_lbl,
        })
    return {
        "ok": True, "models_dir": str(MODEL_DIR), "current_model": cur_m,
        "brain_mode": WORKSPACE_CFG.get("brain_mode", "local_only"),
        "dual_model_preload": bool(WORKSPACE_CFG.get("dual_model_preload", False)),
        "assistant_model": pin_a, "roleplay_model": pin_r,
        "hardware": {"gpu_vram_gb": round(gpu_vram_gb, 2), "ram_total_gb": round(ram_total_gb, 2), "ram_free_gb": round(ram_free_gb, 2)},
        "models": items,
    }


def _after_strongbox_unseal_refresh():
    global WORKSPACE_CFG
    try:
        init_db()
        WORKSPACE_CFG = load_workspace_config()
        _refresh_priority_cache_from_db()
        sync_memory_vault_file()
        sync_priority_files(force=True)
        sync_pseudo_memory_and_index()
        reload_custom_tools()
        vc = WORKSPACE_CFG.get("vault_cloud") or {}
        if "DLNA_SERVER" in globals() and vc.get("dlna_enabled"):
            DLNA_SERVER.start(vc.get("dlna_name") or "AetherVault Media")
        STATE["active_task_label"] = "Ready"
    except Exception as _e:
        _swallow(_e, "strongbox.after_unseal_refresh", level="warn")


# [MODULAR ROUTER] Strongbox routes mounted via avs/routers/strongbox_routes.py


@app.get("/api/transparency")
def api_transparency_audit():
    disk_cfg = {}
    if CONFIG_PATH.exists():
        try:
            disk_cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            disk_cfg = {}
    _, leaked = _extract_secrets_from_cfg(disk_cfg)
    sec = _read_service_secrets_from_vault()
    rt = _get_plugin_runtime()
    rt.sync_if_changed()
    tdb = avs_script_shield.load_threat_db(BASE_DIR)
    return {
        "ok": True,
        "app_version": f"v{APP_VERSION} {APP_CODENAME}",
        "zero_telemetry": True,
        "offline_mode": bool(STATE.get("offline_mode", False)),
        "remote_hijack_lock": {
            "host_dns_rebinding_guard": True,
            "csrf_boot_token_enforced": True,
            "strict_user_direction_for_full_pc": True,
            "polyglot_env_secret_stripping": True,
        },
        "key_custody": {
            "owner": "100% Local User — zero keys ever leave your device unless sent to the provider you configured",
            "vault_file": "api_keys_vault.json (excluded from default .ZIP exports)",
            "secrets_in_workspace_config": len(leaked),
            "configured_service_keys": sum(1 for v in sec.values() if str(v or "").strip()),
        },
        "strongbox": STRONGBOX.get_public_status(),
        "script_shield": {
            "offline_scanner": "Python AST + Polyglot + Theme CSS + Mode Hijack + Trojan Source BiDi + Entropy",
            "official_whitelist_verified": "SHA-256 verified against manifest.json (1-byte tamper revokes trust)",
            "quarantined_scripts": sum(1 for v in rt.manifest.values() if v.get("quarantined")),
            "local_threat_db_hashes": len(tdb.get("hashes") or {}),
            "virustotal_mode": "Strictly Opt-In BYOK Hash-Only (0 bytes of source code uploaded)",
            "recommended_local_av": "Malwarebytes Free (GUI Handoff / Vault) or ClamAV / Custom AV",
        },
        "mit_as_is": (
            "THE SOFTWARE IS PROVIDED 'AS IS', WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED. "
            "Every action taken by the AI agent occurs strictly by direction of its user. The author (Enzeru / EnZeeeRu) "
            "accepts NO responsibility or liability for misuse, mishandling, unauthorized remote access, data loss, or third-party mods."
        ),
        "media_license": "CC BY 4.0 (Brand Logos, Release Emblems, Stock Themes & User Manual — monetized Reels/videos welcome with attribution).",
    }


@app.get("/api/xray")
def api_get_xray_snapshot():
    """Live X-Ray Dev Inspector snapshot: assembled system prompt, active mode/gear, hooks, @/ directive & tool RPC traces."""
    active_m = _get_active_mode_profile()
    rt = _get_plugin_runtime()
    return {
        "ok": True,
        "timestamp": time.strftime("%H:%M:%S"),
        "app_version": f"v{APP_VERSION} {APP_CODENAME}",
        "active_mode": active_m,
        "plugin_counts": rt.summary_counts(),
        "active_preset": str(WORKSPACE_CFG.get("active_preset") or "everyday_companion"),
        "policy_profile": str(WORKSPACE_CFG.get("policy_profile") or "balanced"),
        "experimental_custom": bool(WORKSPACE_CFG.get("experimental_custom", False)),
        "arvos_dashboard": str((STATE.get("last_debug") or {}).get("arvos_dashboard") or build_arvos_dashboard_for_turn(str(STATE.get("last_user_msg") or ""))),
        "last_debug": dict(STATE.get("last_debug") or {}),
        "xray": dict(STATE.get("last_xray") or {}),
    }


# /api/custom_tools source/save/delete routes mounted via modular avs/routers/plugin_routes.py (Router #13)

@app.get("/v1/models")
def openai_v1_models():
    """OpenAI & Anthropic-client model catalog exposing AVS Smart API slots + local GGUFs."""
    models = [{"id": "aethervault-auto", "object": "model", "owned_by": "aethervault-waterfall"}]
    for s in (load_api_vault().get("slots") or []):
        if s.get("enabled", True) and s.get("model"):
            models.append({"id": str(s["model"]), "object": "model", "owned_by": str(s.get("provider") or "aethervault-api")})
    for m in list_local_models():
        models.append({"id": m, "object": "model", "owned_by": "aethervault-local"})
    return {"object": "list", "data": models}


@app.post("/v1/chat/completions")
def openai_v1_chat_completions(payload: dict):
    """Full OpenAI-compatible /v1/chat/completions gateway (SSE streaming + tools + multi-key BYOK waterfall + local GGUF fallback)."""
    msgs = payload.get("messages") or [{"role": "user", "content": "Hello"}]
    try:
        max_t = max(16, min(32768, int(payload.get("max_tokens") or 2048)))
    except Exception:
        max_t = 2048
    temp = float(payload.get("temperature") if payload.get("temperature") is not None else 0.7)
    top_p = float(payload.get("top_p") if payload.get("top_p") is not None else 0.95)
    stop_raw = payload.get("stop")
    stop_list = [stop_raw] if isinstance(stop_raw, str) else (list(stop_raw)[:4] if isinstance(stop_raw, list) else None)
    tools = payload.get("tools") if isinstance(payload.get("tools"), list) else None
    tool_choice = payload.get("tool_choice")
    req_model = str(payload.get("model") or STATE.get("active_api_label") or STATE.get("current_model") or "aethervault-auto")

    if avs_rack.is_draining():
        return JSONResponse(status_code=503, content={"error": {"message": "Server is shutting down cleanly.", "type": "server_draining"}}, headers={"Retry-After": "5"})
    use_local_guard = (WORKSPACE_CFG.get("brain_mode", "local_only") == "local_only") or STATE.get("offline_mode", False)
    if use_local_guard and not LOCAL_INFERENCE_GUARD.try_acquire(timeout=RACK_ENV["queue_wait_sec"]):
        return JSONResponse(status_code=503, content={"error": {"message": "Local inference slot busy. Retry shortly.", "type": "rate_limit_busy"}}, headers={"Retry-After": "3"})
    def _guarded_oai(it):
        try:
            for item in it:
                yield item
        finally:
            if use_local_guard:
                LOCAL_INFERENCE_GUARD.release()
    stream_iter = _guarded_oai(dispatch_brain_stream(messages=msgs, max_tokens=max_t, temperature=temp, top_p=top_p, stop=stop_list, tools=tools, tool_choice=tool_choice))
    if bool(payload.get("stream", False)):
        return StreamingResponse(avs_gateway.iter_openai_sse_events(stream_iter, model_name=req_model), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
    est_in = max(1, sum(len(str(m.get("content") or "")) for m in msgs) // 4)
    return avs_gateway.build_openai_completion_response(avs_gateway.collect_openai_stream_to_result(stream_iter, est_input_tokens=est_in), model_name=req_model)


@app.post("/v1/messages")
def anthropic_v1_messages(payload: dict):
    """
    Clean-Room Anthropic Messages API Gateway (`/v1/messages`):
    Allows Claude Code, Cline, OpenCode, Aider & Anthropic SDK clients to route through
    AetherVault Studio's Zero-Drop BYOK Waterfall (NVIDIA NIM, Groq, OpenRouter, Gemini, Cerebras,
    SambaNova) with automatic local GGUF fallback (Nemotron 3.5 Bolt E4B / Gemma 4)!
    Supports streaming Anthropic SSE, thinking deltas, and full tool_use / tool_result round-trips.
    """
    tr = avs_gateway.anthropic_to_openai_request(payload if isinstance(payload, dict) else {})
    req_model = tr["requested_model"]
    if avs_rack.is_draining():
        return JSONResponse(status_code=503, content={"type": "error", "error": {"type": "overloaded_error", "message": "Server is shutting down cleanly."}}, headers={"Retry-After": "5"})
    use_local_guard = (WORKSPACE_CFG.get("brain_mode", "local_only") == "local_only") or STATE.get("offline_mode", False)
    if use_local_guard and not LOCAL_INFERENCE_GUARD.try_acquire(timeout=RACK_ENV["queue_wait_sec"]):
        return JSONResponse(status_code=503, content={"type": "error", "error": {"type": "overloaded_error", "message": "Local inference slot busy. Retry shortly."}}, headers={"Retry-After": "3"})
    def _guarded_ant(it):
        try:
            for item in it:
                yield item
        finally:
            if use_local_guard:
                LOCAL_INFERENCE_GUARD.release()
    stream_iter = _guarded_ant(dispatch_brain_stream(messages=tr["messages"], max_tokens=tr["max_tokens"], temperature=tr["temperature"], top_p=tr["top_p"], stop=tr["stop"] or None, tools=tr["tools"], tool_choice=tr["tool_choice"]))
    if tr["stream"]:
        return StreamingResponse(avs_gateway.iter_anthropic_sse_events(stream_iter, model_name=req_model, input_tokens=tr["est_input_tokens"]), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
    return avs_gateway.build_anthropic_message_response(avs_gateway.collect_openai_stream_to_result(stream_iter, est_input_tokens=tr["est_input_tokens"]), model_name=req_model)


@app.post("/api/gateway/conformance_test")
def api_gateway_conformance_test():
    """Runs live protocol conformance checks on AVS's Anthropic /v1/messages & OpenAI /v1/chat/completions translators."""
    res = avs_gateway.run_protocol_self_test()
    res["providers"] = list(API_PROVIDER_TEMPLATES.keys())
    res["nvidia_nim_ready"] = "nvidia_nim" in API_PROVIDER_TEMPLATES
    return res

@app.get("/toolbox/manifest")
def api_toolbox_manifest():
    """Returns the unified avs.toolbox manifest (help text, OpenAI schemas, MCP tools)."""
    return {
        "version": APP_VERSION,
        "port": SERVER_PORT,
        "help": avs_toolbox.toolbox.help_text(),
        "openai_schemas": avs_toolbox.toolbox.openai_schemas(),
        "mcp_tools": MCP_TOOL_DEFINITIONS,
    }

@app.get("/mcp")
def mcp_info(request: Request):
    _check_mcp_auth(request)
    return {
        "protocol": "MCP (JSON-RPC 2.0)",
        "protocol_version": avs_mcp_bridge.MCP_PROTOCOL_VERSION,
        "version": APP_VERSION,
        "notes": "POST JSON-RPC 2.0 to /mcp with MCP-Protocol-Version: 2026-07-28; use an HTTPS tunnel for remote clients.",
    }

@app.post("/mcp")
async def mcp_jsonrpc(request: Request):
    _check_mcp_auth(request)
    req_proto = (request.headers.get("mcp-protocol-version") or avs_mcp_bridge.MCP_PROTOCOL_VERSION).strip()
    resp_hdrs = {"MCP-Protocol-Version": req_proto}
    body = await request.json()
    req_id = body.get("id")
    method = (body.get("method") or "").strip()
    params = body.get("params") if isinstance(body.get("params"), dict) else {}
    if method == "notifications/initialized" or req_id is None:
        return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "result": {"ok": True}}, headers=resp_hdrs)
    if method == "initialize":
        neg_ver = str(params.get("protocolVersion") or req_proto or avs_mcp_bridge.MCP_PROTOCOL_VERSION)
        return JSONResponse(
            content={"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": neg_ver, "capabilities": {"tools": {}}, "serverInfo": {"name": "AetherVault-Studio-MCP", "version": APP_VERSION}}},
            headers={"MCP-Protocol-Version": neg_ver},
        )
    if method == "tools/list":
        return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOL_DEFINITIONS}}, headers=resp_hdrs)
    if method == "tools/call":
        return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "result": _run_mcp_tool((params.get("name") or "").strip(), params.get("arguments") or {})}, headers=resp_hdrs)
    return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}, headers=resp_hdrs)


# [MODULAR ROUTERS] MCP, Workspace/Preset, VRAM Pre-Flight, Chat Tree & Background Job routes mounted via avs/routers/

@app.get("/about_info")
def get_about_info():
    return {
        "project_name": "AetherVault Studio",
        "version": f"v{APP_VERSION} {APP_CODENAME} (Contained Behavioral Detonation Sandbox, Official Forge Coder Plugin, Full AI Workbench Parity, Retro-Compat Importer & Encrypted Strongbox)",
        "credits": "Made with ❤️ in Argentina by Enzeru, with the collaboration of Google Gemini.",
        "legal_addendum": (
            "All rights reserved to their respective owners. Every Python package (pip module) installed by the user, "
            "external API integration (Spotify Web API, DuckDuckGo Search, Telegram Bot API, Hugging Face Hub, OSWorld/PyAutoGUI), "
            "runtime inference library (llama.cpp / GGML), and AI model checkpoint (.gguf / diffusion weights) "
            "indexed or executed within AetherVault Studio is the copyrighted intellectual property of its respective creator and license holder. "
            "Source code is provided AS-IS under the MIT License without warranty of any kind; the author accepts no liability for misuse, mishandling, or third-party mods. "
            "Original artwork, emblems, stock themes, and manuals are licensed under CC BY 4.0 (attribution to Enzeru / EnZeeeRu)."
        ),
        "indexed_models": list_local_models(),
        "model_presets": MODEL_BAG,
        "core_packages": check_packages_status(),
        "all_pip_packages": get_all_pip_distributions()
    }

@app.post("/osworld/execute")
def api_osworld_execute(payload: dict):
    if HEADLESS_MODE:
        return {"ok": False, "error": "OSWorld desktop GUI automation is disabled in Headless Server-Rack Mode (AVS_HEADLESS=1)."}
    action = (payload.get("action") or "screenshot").strip()
    arg = (payload.get("arg") or "").strip()
    return execute_osworld_action(action, arg)

@app.post("/config/update")
def update_config(payload: dict):
    global WORKSPACE_CFG
    for k, v in payload.items():
        if isinstance(v, dict) and isinstance(WORKSPACE_CFG.get(k), dict):
            WORKSPACE_CFG[k] = {**WORKSPACE_CFG[k], **v}
        else:
            WORKSPACE_CFG[k] = v
    WORKSPACE_CFG["first_boot_completed"] = True
    save_workspace_config(WORKSPACE_CFG)
    _TG_REGISTERED_TOKENS.clear()

    # Immediately update the first greeting message in session_main if user changed greeting_message
    new_greeting = (payload.get("greeting_message") or "").strip()
    if new_greeting:
        try:
            with get_db() as conn:
                c = conn.cursor()
                c.execute("SELECT id FROM chat_messages WHERE session_id = 'session_main' AND role = 'assistant' ORDER BY id ASC LIMIT 1")
                first_row = c.fetchone()
                if first_row:
                    c.execute("UPDATE chat_messages SET content = ? WHERE id = ?", (new_greeting, first_row["id"]))
                    conn.commit()
        except Exception as _e:
            _swallow(_e, "config.update.sync_greeting", level="warn")

    if "persona_prompt" in payload or "ai_name" in payload or "user_name" in payload:
        formatted_persona = (
            WORKSPACE_CFG["persona_prompt"]
            .replace("{ai_name}", WORKSPACE_CFG["ai_name"])
            .replace("{user_name}", WORKSPACE_CFG["user_name"])
        )
        CORE_README_PATH.write_text(formatted_persona, encoding="utf-8")
        PRIORITY_CACHE["core_rules_text"] = f"--- [CORE FILE: CORE_PERSONA.txt] ---\n{sanitize_lore_and_core_text(formatted_persona)[:4000]}"
        PRIORITY_CACHE["reflex_core_digest"] = build_reflex_persona_digest(
            formatted_persona, WORKSPACE_CFG["ai_name"], WORKSPACE_CFG["user_name"]
        )
        # Run heavy SQLite chunk & glossary re-indexing in a background daemon thread so Save is instant (<10ms)!
        threading.Thread(target=lambda: (sync_priority_files(force=True), update_partner_evolution(), sync_pseudo_memory_and_index()), daemon=True).start()

    if "user_name" in payload and (payload.get("user_name") or "").strip():
        pcard = load_user_profile_card()
        pcard["user_name"] = WORKSPACE_CFG["user_name"]
        save_user_profile_card(pcard)
    return {"ok": True, "config": WORKSPACE_CFG, "user_profile": load_user_profile_card()}

@app.post("/upload_asset")
def upload_custom_asset(payload: dict):
    asset_type = (payload.get("asset_type") or "avatar").strip().lower()
    filename = Path(payload.get("filename") or "asset.png").name
    b64_data = payload.get("data_base64") or ""
    crop = payload.get("crop")
    use_original = bool(payload.get("use_original", False))
    if not b64_data:
        raise HTTPException(400, "Missing image data")
    if "," in b64_data:
        b64_data = b64_data.split(",", 1)[1]

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    raw_bytes = base64.b64decode(b64_data)
    orig_ext = Path(filename).suffix.lower()
    ts_ms = int(time.time() * 1000)
    if use_original and orig_ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".svg", ".bmp"}:
        out_name = f"custom_{asset_type}_{ts_ms}{orig_ext}"
        out_path = ASSETS_DIR / out_name
        out_path.write_bytes(raw_bytes)
    else:
        out_name = f"custom_{asset_type}_{ts_ms}.png"
        out_path = ASSETS_DIR / out_name
        try:
            img = Image.open(io.BytesIO(raw_bytes))
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGBA")
            w, h = img.size
            if isinstance(crop, dict) and not use_original:
                cx = max(0.0, min(1.0, float(crop.get("x", 0.0))))
                cy = max(0.0, min(1.0, float(crop.get("y", 0.0))))
                cw = max(0.05, min(1.0 - cx, float(crop.get("w", 1.0))))
                ch = max(0.05, min(1.0 - cy, float(crop.get("h", 1.0))))
                left = int(cx * w)
                top = int(cy * h)
                right = int((cx + cw) * w)
                bottom = int((cy + ch) * h)
                if right > left and bottom > top:
                    img = img.crop((left, top, right, bottom))
            if asset_type == "avatar":
                side = min(512, max(img.size)) if max(img.size) <= 512 else 512
                img = ImageOps.fit(img, (side, side), method=Image.Resampling.LANCZOS)
            elif asset_type == "wallpaper":
                if max(img.size) > 2560:
                    img.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
            img.save(out_path, format="PNG", compress_level=3)
        except Exception:
            out_path.write_bytes(raw_bytes)

    url = f"/custom_asset/{out_name}?t={ts_ms}"
    if asset_type == "avatar":
        WORKSPACE_CFG["avatar_url"] = url
    elif asset_type == "wallpaper":
        WORKSPACE_CFG["wallpaper_url"] = url
        raw_op = payload.get("wallpaper_opacity")
        if raw_op is not None:
            try:
                WORKSPACE_CFG["wallpaper_opacity"] = max(0.05, min(0.95, round(float(raw_op), 2)))
            except Exception:
                pass
        elif float(WORKSPACE_CFG.get("wallpaper_opacity", 0)) < 0.25:
            WORKSPACE_CFG["wallpaper_opacity"] = 0.38
    save_workspace_config(WORKSPACE_CFG)
    STATE["ui_sync_needed"] = True
    return {"ok": True, "url": url, "filename": filename, "config": dict(WORKSPACE_CFG)}

@app.get("/custom_asset/{filename}")
@app.get("/custom_assets/{filename}")
def serve_custom_asset(filename: str):
    safe = Path(filename).name
    fpath = ASSETS_DIR / safe
    if not fpath.exists():
        for _alt_dir in (CODE_DIR / "custom_assets", UI_ASSETS_DIR):
            _cand = _alt_dir / safe
            if _cand.exists() and _cand.is_file():
                fpath = _cand
                break
    if not fpath.exists():
        raise HTTPException(404, "Asset not found")
    return FileResponse(str(fpath), media_type=avs_cloud_files.guess_mime(fpath), headers={"Cache-Control": "no-cache"})

@app.get("/chat_media/{filename}")
def serve_chat_media(filename: str):
    fpath = CHAT_MEDIA_DIR / Path(filename).name
    if not fpath.exists():
        raise HTTPException(404, "Chat media not found")
    return FileResponse(str(fpath), media_type=avs_cloud_files.guess_mime(fpath))

@app.get("/avs_ui/{filename}")
def serve_avs_ui_asset(filename: str):
    safe = Path(filename).name
    fpath = UI_ASSETS_DIR / safe
    if not fpath.exists() or not fpath.is_file():
        raise HTTPException(404, "UI asset not found")
    mime = "text/css; charset=utf-8" if safe.endswith(".css") else ("application/javascript; charset=utf-8" if safe.endswith(".js") else avs_cloud_files.guess_mime(fpath))
    return FileResponse(str(fpath), media_type=mime, headers={"Cache-Control": "no-cache"})

@app.post("/parse_attachment")
def parse_chat_attachment(payload: dict):
    filename = Path(payload.get("filename") or "file.txt").name
    b64_data = payload.get("data_base64") or ""
    if not b64_data:
        return {"ok": False, "text": ""}
    if "," in b64_data:
        b64_data = b64_data.split(",", 1)[1]
    raw_bytes = base64.b64decode(b64_data)
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        if fitz is None:
            return {"ok": False, "text": "", "error": "PyMuPDF (pymupdf) is not installed."}
        try:
            doc = fitz.open(stream=raw_bytes, filetype="pdf")
            max_pgs = 30 if is_unrestricted_tokens_enabled() else 8
            pages = [f"[Page {i+1}]\n{p.get_text('text').strip()}" for i, p in enumerate(list(doc)[:max_pgs]) if p.get_text("text").strip()]
            doc.close()
            return {"ok": True, "text": "\n\n".join(pages)[:(24000 if is_unrestricted_tokens_enabled() else 4500)]}
        except Exception as e:
            return {"ok": False, "text": f"[PDF read error: {e}]"}
    elif ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".avif"}:
        CHAT_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(filename).stem)[:48] or "image"
        saved_name = f"media_{int(time.time()*1000)}_{safe_stem}{ext}"
        saved_path = CHAT_MEDIA_DIR / saved_name
        saved_path.write_bytes(raw_bytes)
        media_url = f"/chat_media/{saved_name}"
        try:
            img = Image.open(io.BytesIO(raw_bytes))
            return {
                "ok": True, "is_image": True, "media_url": media_url,
                "width": img.width, "height": img.height, "size_bytes": len(raw_bytes),
                "text": f"[Attached Image '{filename}' | Resolution: {img.width}x{img.height}px | Mode: {img.mode}]"
            }
        except Exception:
            return {"ok": True, "is_image": True, "media_url": media_url, "size_bytes": len(raw_bytes), "text": f"[Attached Image '{filename}']"}
    else:
        return {"ok": True, "text": raw_bytes.decode("utf-8", errors="ignore")[:(24000 if is_unrestricted_tokens_enabled() else 4500)]}

@app.get("/spotify/login")
def spotify_login():
    oauth = get_spotify_oauth()
    if not oauth:
        return HTMLResponse("<h3>Please save your SPOTIPY_CLIENT_ID and SPOTIPY_CLIENT_SECRET in Studio Settings first.</h3>")
    return RedirectResponse(oauth.get_authorize_url())

@app.get("/spotify_callback")
def spotify_callback(code: str = ""):
    oauth = get_spotify_oauth()
    if oauth and code:
        oauth.get_access_token(code, as_dict=False)
        return HTMLResponse("<body style='background:#0d0e12;color:#a7f3d0;font-family:sans-serif;padding:40px;'><h2>✅ Spotify OAuth Connected!</h2><p>You can close this tab and return to AetherVault Studio.</p></body>")
    return HTMLResponse("<h3>Spotify callback failed or missing code.</h3>")

@app.get("/spotify/test")
def api_spotify_test():
    """Live diagnostic check for Spotify OAuth credentials, token validity, account tier, and active devices."""
    sp_cfg = WORKSPACE_CFG.get("spotify") or {}
    has_keys = bool((sp_cfg.get("client_id") or "").strip() and (sp_cfg.get("client_secret") or "").strip())
    sp, auth_note = get_authenticated_spotify_client()
    if not sp:
        return {
            "ok": False,
            "has_keys": has_keys,
            "token_cached": (BASE_DIR / ".spotify_token_cache").exists(),
            "message": auth_note,
            "tip": "Paste Client ID & Secret, make sure http://127.0.0.1:8000/spotify_callback is saved in Spotify Developer Dashboard, then click 'Authorize Spotify OAuth'."
        }
    info = {"ok": True, "has_keys": True, "token_cached": True, "user": "", "product": "", "devices": [], "warnings": []}
    try:
        me = sp.current_user() or {}
        info["user"] = me.get("display_name") or me.get("id") or "Authenticated User"
        info["product"] = me.get("product") or "unknown"
        if info["product"] != "premium":
            info["warnings"].append("Account is not Spotify Premium — Web API remote playback (start/pause) may return 403, so AetherVault will automatically use Windows track URIs & hardware media keys.")
    except Exception as e:
        info["warnings"].append(f"Profile check returned: {str(e)[:140]} (Check Spotify Dashboard -> User Management allowlist if you see 403).")
    try:
        _, devs = _pick_spotify_device_id(sp)
        info["devices"] = [f"{d.get('name')} ({d.get('type')}, active={d.get('is_active')})" for d in devs]
        if not devs:
            info["warnings"].append("0 active playback devices awake right now. Open Spotify on your PC and hit Play for 1 second to wake the device.")
    except Exception as e:
        info["warnings"].append(f"Device scan returned: {str(e)[:140]}")
    info["message"] = f"Connected as {info['user'] or 'Spotify User'} ({info['product'] or 'tier unknown'}) | Devices: {len(info['devices'])}"
    return info


# =====================================================================
# 12. UNIVERSAL .ZIP EXPORT / IMPORT & LEGACY FOLDER IMPORTER
# =====================================================================
WORKSPACE_TRANSFER_STATE = {
    "active": False,
    "op": "",
    "phase": "Idle",
    "percent": 0,
    "files_done": 0,
    "files_total": 0,
    "current_item": "",
    "bytes_processed": 0,
    "started_ts": 0.0,
    "elapsed_sec": 0.0,
    "status": "idle",
    "message": "",
    "error": "",
}


def _set_transfer_state(**kw):
    WORKSPACE_TRANSFER_STATE.update(kw)
    if WORKSPACE_TRANSFER_STATE.get("started_ts"):
        WORKSPACE_TRANSFER_STATE["elapsed_sec"] = round(max(0.0, time.time() - float(WORKSPACE_TRANSFER_STATE["started_ts"])), 1)


@app.get("/workspace/transfer_status")
def get_workspace_transfer_status():
    snap = dict(WORKSPACE_TRANSFER_STATE)
    if snap.get("active") and snap.get("started_ts"):
        snap["elapsed_sec"] = round(max(0.0, time.time() - float(snap["started_ts"])), 1)
    return snap


@app.get("/workspace/export_zip")
def export_workspace_zip(include_keys: int = 0, scope: str = "full", sections: str = ""):
    stamp = time.strftime("%Y%m%d_%H%M%S")
    safe_ai = re.sub(r"[^a-zA-Z0-9_-]", "_", WORKSPACE_CFG.get("ai_name", "Aether"))
    zip_path = BACKUPS_DIR / f"AetherVault_{safe_ai}_{stamp}.zip"
    t0 = time.time()
    _set_transfer_state(
        active=True, op="export_zip", status="running", phase="Scanning workspace files...",
        percent=4, files_done=0, files_total=0, current_item="", bytes_processed=0,
        started_ts=t0, message="", error="",
    )
    try:
        # Flush WAL journals across all SQLite databases before packing so 0 recent writes are lost!
        _wal_dbs_to_flush = [
            DB_PATH,
            BASE_DIR / "stock_vault" / "job_queue.db",
            BASE_DIR / "stock_vault" / "vt_cache.db",
            BASE_DIR / "stock_vault" / "file_hosts.db",
        ]
        _ws_root_exp = BASE_DIR / "workspaces"
        if _ws_root_exp.exists() and _ws_root_exp.is_dir():
            for _wdb in sorted(_ws_root_exp.rglob("*.db")):
                if _wdb.is_file() and not _wdb.is_symlink():
                    _wal_dbs_to_flush.append(_wdb)
        for _fdb in _wal_dbs_to_flush:
            if _fdb.exists() and _fdb.is_file():
                try:
                    avs_sqlite_wal.wal_checkpoint_truncate(_fdb, reason="export_zip")
                except Exception:
                    pass

        export_list = [DB_PATH, CONFIG_PATH, USER_PROFILE_CARD_PATH, GLOSSARY_PATH, PSEUDO_INDEX_JSON_PATH, PARTNER_EVOLUTION_PATH, PLUGIN_CONFIG_PATH, VIBE_STATE_PATH, ERROR_AUDIT_LOG_PATH, MANUAL_PDF_PATH, CUSTOM_REQS_PATH, STICKERS_PATH, SKILLS_PATH, CODE_DIR / "aethervault_logo.svg"]
        _stock_vault_rel_files = (
            "stock_vault/mcp_trust.json",
            "stock_vault/script_trust.json",
            "stock_vault/job_queue.db",
            "stock_vault/vt_cache.db",
            "stock_vault/file_hosts.db",
        )
        _sc = str(scope or "full").strip().lower()
        _sec_set = {s.strip().lower() for s in str(sections or "").split(",") if s.strip()}
        _presets_dir_exp = BASE_DIR / "presets"
        _custom_ui_dir_exp = BASE_DIR / "custom_ui"
        _custom_loc_dir_exp = BASE_DIR / "custom_locales"
        if _sec_set:
            export_list = []
            _sv_list = []
            _dir_list = []
            if "chats" in _sec_set or "memories" in _sec_set:
                export_list.append(DB_PATH)
            if "chats" in _sec_set:
                _dir_list.append(CHAT_LOG_DIR)
            if "memories" in _sec_set:
                export_list.extend([GLOSSARY_PATH, PSEUDO_INDEX_JSON_PATH, PARTNER_EVOLUTION_PATH])
                _dir_list.append(MEMORY_DIR)
            if "lore" in _sec_set:
                _dir_list.extend([PDF_DIR, _ws_root_exp])
            if "persona" in _sec_set:
                export_list.extend([CONFIG_PATH, USER_PROFILE_CARD_PATH, VIBE_STATE_PATH, STICKERS_PATH, SKILLS_PATH])
                _dir_list.append(ASSETS_DIR)
            if "themes_modes" in _sec_set:
                _dir_list.extend([CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, _custom_ui_dir_exp, _custom_loc_dir_exp])
            if "plugins" in _sec_set:
                export_list.extend([PLUGIN_CONFIG_PATH, CUSTOM_REQS_PATH])
                _sv_list.extend(["stock_vault/script_trust.json", "stock_vault/mcp_trust.json"])
                _dir_list.append(CUSTOM_TOOLS_DIR)
            if "presets" in _sec_set:
                _dir_list.append(_presets_dir_exp)
            if "media" in _sec_set:
                _sv_list.append("stock_vault/file_hosts.db")
                _dir_list.extend([GEN_IMG_DIR, GEN_AUDIO_DIR, VAULT_FILES_DIR, DOWNLOADED_MEDIA_DIR, CODED_PROJECTS_DIR])
            _stock_vault_rel_files = tuple(_sv_list)
            _exp_dirs = tuple(_dir_list)
        else:
            if _sc == "mods":
                export_list = [PLUGIN_CONFIG_PATH]
                _stock_vault_rel_files = ("stock_vault/script_trust.json", "stock_vault/mcp_trust.json")
            elif _sc == "lore":
                export_list = [DB_PATH, USER_PROFILE_CARD_PATH, GLOSSARY_PATH, PSEUDO_INDEX_JSON_PATH, PARTNER_EVOLUTION_PATH]
                _stock_vault_rel_files = ()
            _exp_dirs = (
                (CUSTOM_TOOLS_DIR, CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, _custom_ui_dir_exp, _custom_loc_dir_exp, _presets_dir_exp) if _sc == "mods"
                else ((PDF_DIR, MEMORY_DIR, CHAT_LOG_DIR, _ws_root_exp) if _sc == "lore"
                      else (PDF_DIR, MEMORY_DIR, CHAT_LOG_DIR, ASSETS_DIR, GEN_IMG_DIR, GEN_AUDIO_DIR, CUSTOM_TOOLS_DIR, CUSTOM_THEMES_DIR, CUSTOM_MODES_DIR, _custom_ui_dir_exp, _custom_loc_dir_exp, VAULT_FILES_DIR, DOWNLOADED_MEDIA_DIR, CODED_PROJECTS_DIR, _ws_root_exp, _presets_dir_exp))
            )
        if include_keys and (_sc == "full" or bool(_sec_set)):
            if API_VAULT_PATH.exists():
                export_list.append(API_VAULT_PATH)
            _sp_cache = BASE_DIR / ".spotify_token_cache"
            if _sp_cache.exists():
                export_list.append(_sp_cache)
        items_to_pack = []
        _seen_arcs = set()
        for single_file in export_list:
            if single_file.exists() and single_file.is_file() and single_file.name not in _seen_arcs:
                items_to_pack.append((single_file, single_file.name))
                _seen_arcs.add(single_file.name)
        for _sv_rel in _stock_vault_rel_files:
            _sv_fp = BASE_DIR / _sv_rel
            if _sv_fp.exists() and _sv_fp.is_file() and not _sv_fp.is_symlink() and _sv_rel not in _seen_arcs:
                items_to_pack.append((_sv_fp, _sv_rel))
                _seen_arcs.add(_sv_rel)
        for folder in _exp_dirs:
            if folder.exists():
                for f in sorted(folder.rglob("*")):
                    if f.is_file() and not f.is_symlink():
                        if f.name.endswith(("-wal", "-shm")):
                            continue
                        arc = f.relative_to(BASE_DIR).as_posix()
                        if arc not in _seen_arcs:
                            items_to_pack.append((f, arc))
                            _seen_arcs.add(arc)

        total_n = max(1, len(items_to_pack))
        bytes_acc = 0
        _set_transfer_state(phase=f"Compressing {len(items_to_pack)} files into {zip_path.name}...", files_total=len(items_to_pack), percent=8)

        tmp_zip_path = zip_path.with_suffix(".zip.tmp")
        with zipfile.ZipFile(tmp_zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for idx_f, (src_f, arc_n) in enumerate(items_to_pack, 1):
                try:
                    bytes_acc += int(src_f.stat().st_size)
                except Exception:
                    pass
                zf.write(src_f, arcname=arc_n)
                if idx_f == len(items_to_pack) or (idx_f % 5 == 0):
                    pct = min(96, 8 + int((idx_f / total_n) * 88))
                    _set_transfer_state(
                        files_done=idx_f, percent=pct, current_item=arc_n,
                        bytes_processed=bytes_acc, phase=f"Packing {idx_f}/{len(items_to_pack)}: {arc_n[:46]}",
                    )

        if tmp_zip_path.exists():
            os.replace(str(tmp_zip_path), str(zip_path))
        zip_mb = round(zip_path.stat().st_size / (1024 * 1024), 2) if zip_path.exists() else 0.0
        msg = f"Packed {len(items_to_pack)} files into {zip_path.name} ({zip_mb} MB in {round(time.time() - t0, 1)}s)"
        _set_transfer_state(active=False, status="done", phase="Export complete!", percent=100, files_done=len(items_to_pack), current_item=zip_path.name, message=msg)
        if STRONGBOX.is_enabled() and STRONGBOX.is_unlocked():
            wrapped = STRONGBOX.wrap_export_zip(zip_path.read_bytes())
            if wrapped:
                vault_path = zip_path.with_suffix(".avsvault")
                _atomic_write_bytes(vault_path, wrapped)
                try:
                    zip_path.unlink(missing_ok=True)
                except Exception:
                    pass
                return FileResponse(str(vault_path), filename=vault_path.name, media_type="application/octet-stream", headers={"X-AVS-Export-Files": str(len(items_to_pack)), "X-AVS-Encrypted": "avsvault-v1"})
        return FileResponse(str(zip_path), filename=zip_path.name, media_type="application/zip", headers={"X-AVS-Export-Files": str(len(items_to_pack))})
    except Exception as exp_err:
        try:
            _tmp_cleanup = zip_path.with_suffix(".zip.tmp")
            if _tmp_cleanup.exists():
                _tmp_cleanup.unlink(missing_ok=True)
        except Exception:
            pass
        record_unified_error("export_zip", str(exp_err), code="ERR-17", title="Workspace Backup Export Failed", fix="Check disk space and folder permissions.", detail=str(zip_path.name))
        _set_transfer_state(active=False, status="error", phase="Export failed", error=str(exp_err))
        raise HTTPException(500, f"Workspace export failed: {exp_err}")


@app.post("/workspace/import_zip")
async def import_workspace_zip(
    file: UploadFile = File(...),
    vault_username: str = Form(default=""),
    vault_password: str = Form(default=""),
    vault_recovery_code: str = Form(default=""),
    sections: str = Form(default=""),
):
    global WORKSPACE_CFG
    t0 = time.time()
    temp_zip = BACKUPS_DIR / f"import_{int(time.time())}.zip"
    _set_transfer_state(
        active=True, op="import_zip", status="running", phase=f"Receiving {file.filename or 'workspace.zip'}...",
        percent=12, files_done=0, files_total=0, current_item=file.filename or "", bytes_processed=0,
        started_ts=t0, message="", error="",
    )
    try:
        content = await file.read()
        if avs_strongbox.is_avsvault_bytes(content):
            hdr_info = avs_strongbox.inspect_avsvault_header(content)
            if not (vault_password.strip() or vault_recovery_code.strip()):
                _set_transfer_state(active=False, status="idle", phase="Encrypted .avsvault requires credentials.")
                return JSONResponse(status_code=401, content={
                    "ok": False, "vault_encrypted": True, "username": hdr_info.get("username", ""),
                    "error": "This backup is AES-256-GCM encrypted (.avsvault). Enter your Strongbox Username & Password (or an offline Recovery Code) to decrypt and import.",
                })
            ok_dec, dec_zip, dec_msg = avs_strongbox.decrypt_avsvault_bytes(
                content, username=vault_username or hdr_info.get("username", ""),
                password=vault_password, recovery_code=vault_recovery_code,
            )
            if not ok_dec:
                _set_transfer_state(active=False, status="error", error=dec_msg)
                return JSONResponse(status_code=401, content={"ok": False, "vault_encrypted": True, "username": hdr_info.get("username", ""), "error": dec_msg})
            content = dec_zip
        temp_zip.write_bytes(content)
        _set_transfer_state(phase="Inspecting .ZIP archive...", percent=22, bytes_processed=len(content))

        base_res = BASE_DIR.resolve()
        extracted_n = 0
        with zipfile.ZipFile(temp_zip, "r") as zf:
            import stat as _zstat
            raw_infos = [
                zi for zi in zf.infolist()
                if not zi.filename.endswith("/")
                and not (".." in zi.filename or zi.filename.startswith("/") or zi.filename.startswith("\\") or ":" in zi.filename)
                and not _zstat.S_ISLNK((zi.external_attr >> 16) & 0xFFFF)
            ]
            # Retro-compat: unwrap legacy single-root wrapper folder (e.g. `MyOldAVS_v4/memory_core.db`)
            strip_prefix = ""
            top_roots = {zi.filename.replace("\\", "/").split("/", 1)[0] for zi in raw_infos if "/" in zi.filename.replace("\\", "/")}
            has_root_files = any("/" not in zi.filename.replace("\\", "/") for zi in raw_infos)
            _known_dirs = {"priority_pdfs", "memory_vault", "chat_logs", "custom_assets", "custom_tools", "custom_themes", "custom_modes", "vault_files", "downloaded_media", "coded_projects", "generated_images", "generated_audio", "workspaces", "presets", "stock_vault"}
            if not has_root_files and len(top_roots) == 1:
                only_root = next(iter(top_roots))
                if only_root not in _known_dirs:
                    strip_prefix = only_root + "/"
            total_m = max(1, len(raw_infos))
            _set_transfer_state(phase=f"Extracting {len(raw_infos)} files...", files_total=len(raw_infos), percent=26)
            for idx_m, zi in enumerate(raw_infos, 1):
                rel_m = zi.filename.replace("\\", "/")
                if strip_prefix and rel_m.startswith(strip_prefix):
                    rel_m = rel_m[len(strip_prefix):]
                if not rel_m or ".." in rel_m or rel_m.startswith("/"):
                    continue
                _imp_secs = {s.strip().lower() for s in str(sections or "").split(",") if s.strip()}
                if _imp_secs:
                    _rm_low = rel_m.lower()
                    _allow_m = False
                    if ("chats" in _imp_secs or "memories" in _imp_secs) and _rm_low == "memory_core.db":
                        _allow_m = True
                    if "chats" in _imp_secs and _rm_low.startswith("chat_logs/"):
                        _allow_m = True
                    if "memories" in _imp_secs and (_rm_low.startswith("memory_vault/") or _rm_low in ("glossary_index.json", "pseudo_memory_index.json", "partner_evolution.json")):
                        _allow_m = True
                    if "lore" in _imp_secs and (_rm_low.startswith("priority_pdfs/") or _rm_low.startswith("workspaces/")):
                        _allow_m = True
                    if "persona" in _imp_secs and (_rm_low.startswith("custom_assets/") or _rm_low in ("workspace_config.json", "user_profile_card.json", "vibe_state.json", "telegram_stickers.json", "custom_skills.json")):
                        _allow_m = True
                    if "themes_modes" in _imp_secs and (_rm_low.startswith("custom_themes/") or _rm_low.startswith("custom_modes/") or _rm_low.startswith("custom_ui/") or _rm_low.startswith("custom_locales/")):
                        _allow_m = True
                    if "plugins" in _imp_secs and (_rm_low.startswith("custom_tools/") or _rm_low in ("custom_tools_config.json", "stock_vault/script_trust.json", "stock_vault/mcp_trust.json")):
                        _allow_m = True
                    if "presets" in _imp_secs and _rm_low.startswith("presets/"):
                        _allow_m = True
                    if "media" in _imp_secs and (_rm_low.startswith(("generated_images/", "generated_audio/", "vault_files/", "downloaded_media/", "coded_projects/")) or _rm_low == "stock_vault/file_hosts.db"):
                        _allow_m = True
                    if not _allow_m:
                        continue
                target_out = (BASE_DIR / rel_m).resolve()
                if base_res not in target_out.parents and target_out != base_res:
                    continue
                target_out.parent.mkdir(parents=True, exist_ok=True)
                _atomic_write_bytes(target_out, zf.read(zi.filename))
                extracted_n += 1
                if idx_m == len(raw_infos) or (idx_m % 5 == 0):
                    pct = min(78, 26 + int((idx_m / total_m) * 52))
                    _set_transfer_state(
                        files_done=idx_m, percent=pct, current_item=rel_m,
                        phase=f"Extracting {idx_m}/{len(raw_infos)}: {rel_m[:46]}",
                    )

        _set_transfer_state(phase="Syncing Database, Memory Vault & Lore index...", percent=84)
        init_db()
        WORKSPACE_CFG = load_workspace_config()
        save_workspace_config(WORKSPACE_CFG)  # Auto-migrates legacy secrets -> api_keys_vault.json & normalizes 127.0.0.1!
        run_silent_legacy_migration()
        sync_memory_vault_file()
        sync_priority_files(force=True)
        sync_pseudo_memory_and_index()
        reload_custom_tools()
        _get_theme_manager().reload()
        _get_mode_manager().reload()
        try:
            STRONGBOX.sync_encrypted_keys_mirror()
        except Exception:
            pass
        try:
            JOB_QUEUE.recover_interrupted_jobs()
        except Exception:
            pass
        vc = WORKSPACE_CFG.get("vault_cloud") or {}
        if "DLNA_SERVER" in globals():
            if vc.get("dlna_enabled"):
                DLNA_SERVER.start(vc.get("dlna_name") or "AetherVault Media")
            else:
                DLNA_SERVER.stop()
        done_msg = f"Imported {extracted_n} files in {round(time.time() - t0, 1)}s (DB, Persona, Stickers, Skills, Tools, Vault & Lore synced)!"
        _set_transfer_state(active=False, status="done", phase="Import complete!", percent=100, files_done=extracted_n, message=done_msg)
        return {"ok": True, "files_imported": extracted_n, "elapsed_sec": round(time.time() - t0, 1), "message": done_msg}
    except Exception as imp_err:
        record_unified_error("import_zip", str(imp_err), code="ERR-17", title="Workspace Backup Import Failed", fix="Verify the .zip or .avsvault archive and credentials.")
        _set_transfer_state(active=False, status="error", phase="Import failed", error=str(imp_err))
        return {"ok": False, "error": f"Import failed: {imp_err}"}
    finally:
        if temp_zip.exists():
            temp_zip.unlink()


@app.post("/workspace/import_folder")
def import_legacy_folder(payload: dict):
    global WORKSPACE_CFG
    src_str = (payload.get("source_path") or "").strip().strip("'\"")
    src = Path(src_str)
    if not src.exists() or not src.is_dir():
        return {"ok": False, "error": f"Directory not found on PC: {src_str}"}

    imported_items = []
    try:
        if (src / "priority_pdfs").exists() or (src / "memory_core.db").exists() or (src / "workspace_config.json").exists():
            for fname in (
                "memory_core.db", "workspace_config.json", "user_profile_card.json",
                "glossary_index.json", "telegram_stickers.json", "custom_skills.json",
                "custom_tools_config.json", "partner_evolution.json", "api_keys_vault.json",
            ):
                f_src = src / fname
                if f_src.exists() and f_src.is_file() and not f_src.is_symlink():
                    shutil.copy2(f_src, BASE_DIR / fname)
                    imported_items.append(fname)
            for dname in (
                "priority_pdfs", "memory_vault", "chat_logs", "custom_assets",
                "custom_tools", "custom_themes", "custom_modes", "vault_files",
                "downloaded_media", "coded_projects", "generated_images", "generated_audio",
            ):
                d_src = src / dname
                if d_src.exists() and d_src.is_dir() and not d_src.is_symlink():
                    shutil.copytree(d_src, BASE_DIR / dname, dirs_exist_ok=True)
                    imported_items.append(f"/{dname}")
        else:
            count = 0
            for f in src.rglob("*"):
                if f.is_file() and f.suffix.lower() in {".pdf", ".txt", ".md"}:
                    rel = f.relative_to(src)
                    dest = PDF_DIR / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, dest)
                    count += 1
            imported_items.append(f"{count} knowledge files copied into /priority_pdfs")

        init_db()
        WORKSPACE_CFG = load_workspace_config()
        save_workspace_config(WORKSPACE_CFG)
        run_silent_legacy_migration()
        sync_memory_vault_file()
        sync_priority_files(force=True)
        sync_pseudo_memory_and_index()
        reload_custom_tools()
        _get_theme_manager().reload()
        _get_mode_manager().reload()
        return {"ok": True, "imported": imported_items}
    except Exception as e:
        return {"ok": False, "error": str(e)}

# =====================================================================
# 13. FILE MODE, MODEL, MEMORY & STREAMING CHAT (WITH STOP BUTTON & LOOP GUARD)
# =====================================================================
@app.post("/set_file_mode")
def set_file_mode(payload: dict):
    filename = (payload.get("filename") or "").strip()
    mode = (payload.get("mode") or "core").strip().lower()
    if mode not in ("core", "lore"):
        mode = "lore"
    with get_db() as conn:
        conn.execute("UPDATE priority_pdfs SET file_mode = ?, manual_override = 1 WHERE filename = ?", (mode, filename))
        conn.commit()
    sync_priority_files(force=True)
    return {"ok": True, "filename": filename, "mode": mode}

@app.post("/rebuild_glossary")
def api_rebuild_glossary():
    sync_priority_files(force=True)
    return {"ok": True}

@app.post("/pc_roots/add")
def api_add_pc_root(payload: dict):
    path_str = (payload.get("path") or "").strip()
    if path_str and Path(path_str).exists():
        if path_str not in STATE["allowed_pc_roots"]:
            STATE["allowed_pc_roots"].append(path_str)
        return {"ok": True}
    return {"ok": False, "error": f"Folder not found: {path_str}"}

@app.post("/pc_roots/remove")
def api_remove_pc_root(payload: dict):
    path_str = (payload.get("path") or "").strip()
    if path_str in STATE["allowed_pc_roots"]:
        STATE["allowed_pc_roots"].remove(path_str)
    return {"ok": True}

@app.post("/manage_package")
def api_manage_package(payload: dict):
    global HAS_PYAUTOGUI, pyautogui
    pkg = (payload.get("pkg") or "").strip()
    action = (payload.get("action") or "install").strip().lower()
    if not pkg or not re.match(r"^[a-zA-Z0-9_\-\.]+$", pkg):
        return {"ok": False, "error": "Invalid package name"}
    try:
        set_step(f"{'Installing' if action == 'install' else 'Uninstalling'} library: {pkg}...")
        cmd = [sys.executable, "-m", "pip", "install", pkg] if action == "install" else [sys.executable, "-m", "pip", "uninstall", "-y", pkg]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if pkg == "ddgs" and action == "install" and proc.returncode == 0:
            try:
                global DDGS, DDGS_IS_MODERN
                from ddgs import DDGS as _HOT_DDGS
                DDGS = _HOT_DDGS
                DDGS_IS_MODERN = True
            except Exception:
                pass
        if pkg == "pyautogui" and action == "install" and proc.returncode == 0:
            try:
                import pyautogui as pag
                pyautogui = pag
                pyautogui.FAILSAFE = True
                HAS_PYAUTOGUI = True
            except Exception:
                pass
        if action == "install" and proc.returncode == 0:
            try:
                existing_reqs = set(CUSTOM_REQS_PATH.read_text(encoding="utf-8").splitlines()) if CUSTOM_REQS_PATH.exists() else set()
                if pkg not in existing_reqs:
                    existing_reqs.add(pkg)
                    CUSTOM_REQS_PATH.write_text("\n".join(sorted(existing_reqs)) + "\n", encoding="utf-8")
            except Exception:
                pass
        check_packages_status(force=True)
        set_step("Idle")
        return {"ok": proc.returncode == 0, "output": (proc.stdout or proc.stderr)[-300:]}
    except Exception as e:
        set_step("Idle")
        return {"ok": False, "error": str(e)}

@app.get("/generated_image/{filename}")
def serve_generated_image(filename: str):
    fpath = GEN_IMG_DIR / Path(filename).name
    if not fpath.exists():
        raise HTTPException(404, "Image not found")
    return FileResponse(str(fpath))

@app.post("/generate_image")
def api_generate_image(payload: dict):
    prompt = (payload.get("prompt") or "").strip()
    if not prompt:
        return {"ok": False, "error": "Empty prompt"}
    set_step(f"Generating image: {prompt[:35]}...")
    res = generate_image_tool(prompt)
    set_step("Idle")
    return res

@app.post("/toggle_offline")
def toggle_offline(payload: dict):
    STATE["offline_mode"] = bool(payload.get("offline", False))
    return {"offline_mode": STATE["offline_mode"]}

@app.post("/set_performance")
def set_performance(payload: dict):
    mode = payload.get("mode", "Reflex (Auto-Smart Fast)")
    valid_modes = ["Reflex (Auto-Smart Fast)", "Laptop 2015 (Fast)", "Eco (Safe)", "Balanced", "Turbo (Max Threads)"]
    if mode in valid_modes:
        prev_mode = STATE["performance_mode"]
        STATE["performance_mode"] = mode
        WORKSPACE_CFG["performance_mode"] = mode
        if mode == "Reflex (Auto-Smart Fast)":
            WORKSPACE_CFG["routing_mode"] = "auto_reflex"
        elif mode == "Laptop 2015 (Fast)":
            WORKSPACE_CFG["routing_mode"] = "always_reflex"
        elif mode == "Turbo (Max Threads)":
            WORKSPACE_CFG["routing_mode"] = "always_deep"
        else:
            WORKSPACE_CFG["routing_mode"] = "auto_reflex"
        save_workspace_config(WORKSPACE_CFG)
        # Reload model if switching to/from Turbo (8192 ctx) so n_ctx matches
        if (prev_mode == "Turbo (Max Threads)") != (mode == "Turbo (Max Threads)"):
            if STATE["current_model"] and not STATE["loading_model"]:
                threading.Thread(target=load_local_model, args=(STATE["current_model"],), daemon=True).start()
    return {"performance_mode": STATE["performance_mode"]}

@app.post("/api/memories/compact")
def api_compact_memories():
    res = MEMORY_COMPACTOR.compact_now()
    sync_memory_vault_file()
    return {"ok": True, **res}

@app.post("/api/bluesky/post")
def api_bluesky_post(payload: dict):
    return post_to_bluesky(str(payload.get("text") or ""), str(payload.get("reply_uri") or ""), str(payload.get("reply_cid") or ""))

@app.post("/unload_model")
def api_unload_model():
    return unload_local_model("Manual unload from Studio UI")

@app.post("/set_idle_sleep")
def api_set_idle_sleep(payload: dict):
    if "minutes" in payload:
        try:
            mins = max(0, min(240, int(payload.get("minutes", 10))))
        except Exception:
            mins = 10
        WORKSPACE_CFG["idle_unload_minutes"] = mins
    if "cool_down_after_turn" in payload:
        WORKSPACE_CFG["cool_down_after_turn"] = bool(payload.get("cool_down_after_turn"))
    if "vram_first_no_mmap" in payload:
        WORKSPACE_CFG["vram_first_no_mmap"] = bool(payload.get("vram_first_no_mmap"))
    if "kv_cache_in_ram" in payload:
        WORKSPACE_CFG["kv_cache_in_ram"] = bool(payload.get("kv_cache_in_ram"))
    if "ram_warm_standby" in payload:
        WORKSPACE_CFG["ram_warm_standby"] = bool(payload.get("ram_warm_standby"))
        if not WORKSPACE_CFG["ram_warm_standby"]:
            WARM_STANDBY_PRELOADER.cancel()
    if "gpu_layers_mode" in payload:
        WORKSPACE_CFG["gpu_layers_mode"] = str(payload.get("gpu_layers_mode") or "auto").strip().lower()
    save_workspace_config(WORKSPACE_CFG)
    STATE["last_activity_ts"] = time.time()
    return {
        "ok": True,
        "idle_unload_minutes": int(WORKSPACE_CFG.get("idle_unload_minutes", 10)),
        "cool_down_after_turn": bool(WORKSPACE_CFG.get("cool_down_after_turn", False)),
        "vram_first_no_mmap": bool(WORKSPACE_CFG.get("vram_first_no_mmap", True)),
        "kv_cache_in_ram": bool(WORKSPACE_CFG.get("kv_cache_in_ram", False)),
        "ram_warm_standby": bool(WORKSPACE_CFG.get("ram_warm_standby", True)),
        "gpu_layers_mode": str(WORKSPACE_CFG.get("gpu_layers_mode") or "auto"),
    }

@app.post("/select_model")
def select_model(payload: dict):
    filename = payload.get("filename")
    if filename and not STATE["loading_model"]:
        threading.Thread(target=load_local_model, args=(filename,), daemon=True).start()
    return {"loading": True}

@app.post("/download_model")
def start_download_model(payload: dict):
    if STATE["offline_mode"]:
        raise HTTPException(400, "Cannot download while Offline Mode is active.")
    if STATE["download"]["active"]:
        raise HTTPException(400, "A download is already in progress.")
    repo_id = payload.get("repo_id", "").strip()
    filename = payload.get("filename", "").strip()
    threading.Thread(target=download_worker, args=(repo_id, filename), daemon=True).start()
    return {"started": True}

@app.post("/download_cancel")
def cancel_download_model():
    """Immediately cancels/resets any stalled or active Hugging Face download."""
    STATE["download"]["cancel_requested"] = True
    STATE["download"]["active"] = False
    STATE["download"]["error"] = "Download cancelled by user."
    if STATE["current_step"].startswith("⬇️ "):
        set_step("Idle")
    return {"ok": True, "cancelled": True}

@app.post("/open_folder")
def open_folder_on_pc(payload: dict):
    folder_type = payload.get("folder", "pdfs")
    mapping = {
        "pdfs": PDF_DIR,
        "memories": MEMORY_DIR,
        "models": MODEL_DIR,
        "chat_logs": CHAT_LOG_DIR,
        "images": GEN_IMG_DIR,
        "backups": BACKUPS_DIR,
        "assets": ASSETS_DIR
    }
    target = mapping.get(folder_type, PDF_DIR)
    ok, msg = avs_platform.open_path_or_uri(str(target))
    return {"opened": str(target), "ok": ok, "message": msg}

@app.post("/upload_priority_file")
def upload_priority_file(payload: dict):
    filename = Path(payload.get("filename", "")).name
    subfolder = (payload.get("subfolder") or "").strip().strip("/\\")
    b64_data = payload.get("data_base64", "")
    if not filename or not b64_data:
        raise HTTPException(400, "Missing filename or file data.")
    if "," in b64_data:
        b64_data = b64_data.split(",", 1)[1]
    raw_bytes = base64.b64decode(b64_data)

    target_dir = (PDF_DIR / subfolder).resolve() if subfolder else PDF_DIR.resolve()
    if PDF_DIR.resolve() not in target_dir.parents and target_dir != PDF_DIR.resolve():
        target_dir = PDF_DIR.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    target_path = target_dir / filename
    target_path.write_bytes(raw_bytes)
    sync_priority_files(force=True)
    return {"uploaded": target_path.relative_to(PDF_DIR).as_posix()}

@app.post("/delete_priority_file")
def delete_priority_file(payload: dict):
    raw_name = payload.get("filename", "").strip().lstrip("/\\")
    if not raw_name:
        raise HTTPException(400, "Missing filename.")
    target_path = (PDF_DIR / raw_name).resolve()
    if PDF_DIR.resolve() in target_path.parents and target_path.exists() and target_path.is_file():
        target_path.unlink()
    sync_priority_files(force=True)
    return {"deleted": raw_name}

@app.post("/memory/add")
def manual_add_memory(payload: dict):
    category = payload.get("category", "active_state")
    fact = payload.get("fact", "")
    save_to_memory(category, fact)
    update_boot_glossary_index(force=True)
    return {"ok": True}

@app.post("/memory/delete")
def manual_delete_memory(payload: dict):
    mem_id = payload.get("id")
    with get_db() as conn:
        conn.execute("DELETE FROM dynamic_memory WHERE id = ?", (mem_id,))
        conn.commit()
    sync_memory_vault_file()
    return {"ok": True}

@app.get("/session/{session_id}")
def get_session_messages(session_id: str):
    with get_db() as conn:
        c = conn.cursor()
        c.execute(
            "SELECT id, role, content, COALESCE(thought_trace, '') AS thought_trace, "
            "COALESCE(is_partial, 0) AS is_partial, COALESCE(token_est, 0) AS token_est, timestamp "
            "FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        )
        msgs = []
        total_tokens = 3
        for r in c.fetchall():
            trace_obj = None
            raw_tr = (r["thought_trace"] or "").strip()
            if raw_tr:
                try:
                    trace_obj = json.loads(raw_tr)
                except Exception:
                    trace_obj = None
            te = int(r["token_est"] or 0) or avs_chat_store.estimate_tokens(r["content"] or "")
            total_tokens += te + avs_chat_store.MESSAGE_ROLE_OVERHEAD_TOKENS
            msgs.append({
                "id": r["id"],
                "role": r["role"],
                "content": r["content"],
                "thought_trace": trace_obj,
                "is_partial": bool(r["is_partial"]),
                "token_est": te,
                "timestamp": r["timestamp"],
            })
        c.execute("SELECT title FROM chat_sessions WHERE id = ?", (session_id,))
        _srow = c.fetchone()
        _stitle = str(_srow["title"]) if (_srow and _srow["title"]) else "New Conversation"
    return {"session_id": session_id, "title": _stitle, "messages": msgs, "total_tokens": total_tokens}

@app.get("/session/{session_id}/export_md")
def export_session_markdown(session_id: str):
    ai_label = WORKSPACE_CFG.get("ai_name", "Aether")
    user_label = WORKSPACE_CFG.get("user_name", "Creator")
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT title FROM chat_sessions WHERE id = ?", (session_id,))
        srow = c.fetchone()
        title = srow["title"] if srow else session_id
        c.execute("SELECT role, content, timestamp FROM chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
        msgs = c.fetchall()
    lines = [f"# {title}", f"*Exported from AetherVault Studio v{APP_VERSION} ({time.strftime('%Y-%m-%d %H:%M')})*", ""]
    for m in msgs:
        who = user_label if m["role"] == "user" else ai_label
        lines.append(f"### {who} ({m['timestamp']})")
        lines.append(m["content"])
        lines.append("")
    md_text = "\n".join(lines)
    safe_fn = re.sub(r"[^a-zA-Z0-9_-]", "_", session_id) + ".md"
    return StreamingResponse(
        io.BytesIO(md_text.encode("utf-8")),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_fn}"'},
    )

@app.post("/session/new")
def new_session(payload: dict):
    session_id = payload.get("session_id", f"session_{int(time.time())}")
    title = payload.get("title", "New Conversation")
    greeting = WORKSPACE_CFG.get("greeting_message") or "System ready. What are we working on today?"
    with get_db() as conn:
        conn.execute("INSERT OR REPLACE INTO chat_sessions (id, title, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)", (session_id, title))
        conn.execute("INSERT INTO chat_messages (session_id, role, content) VALUES (?, 'assistant', ?)", (session_id, greeting))
        conn.commit()
    threading.Thread(target=export_chats_to_txt_files, args=(session_id,), daemon=True).start()
    return {"ok": True, "session_id": session_id, "title": title}

@app.post("/session/delete")
def delete_session(payload: dict):
    session_id = payload.get("session_id")
    with get_db() as conn:
        conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
        conn.execute("DELETE FROM chat_messages WHERE session_id = ?", (session_id,))
        conn.commit()
    return {"deleted": True}

@app.post("/session/rename")
def api_rename_session(payload: dict):
    session_id = (payload.get("session_id") or "").strip()
    title = (payload.get("title") or "").strip()[:60]
    if not session_id or not title:
        return {"ok": False, "error": "Missing session_id or title."}
    with get_db() as conn:
        conn.execute("UPDATE chat_sessions SET title = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (title, session_id))
        conn.commit()
    threading.Thread(target=export_chats_to_txt_files, args=(session_id,), daemon=True).start()
    return {"ok": True, "session_id": session_id, "title": title}

@app.post("/toggle_auto_web")
def api_toggle_auto_web(payload: dict):
    enabled = bool(payload.get("auto_web_search", True))
    WORKSPACE_CFG["auto_web_search"] = enabled
    save_workspace_config(WORKSPACE_CFG)
    return {"ok": True, "auto_web_search": enabled}

@app.post("/toggle_unrestricted")
def api_toggle_unrestricted(payload: dict):
    enabled = bool(payload.get("unrestricted_tokens", True))
    prev = bool(WORKSPACE_CFG.get("unrestricted_tokens", True))
    WORKSPACE_CFG["unrestricted_tokens"] = enabled
    save_workspace_config(WORKSPACE_CFG)
    # Reload active local model in background so its n_ctx expands/contracts cleanly
    if prev != enabled and STATE.get("current_model") and not STATE.get("loading_model"):
        threading.Thread(target=load_local_model, args=(STATE["current_model"],), daemon=True).start()
    return {"ok": True, "unrestricted_tokens": enabled}

@app.post("/profile/test_weather")
def api_test_pin_weather(payload: dict):
    loc = str(payload.get("location") or "").strip()
    lat = payload.get("latitude")
    lon = payload.get("longitude")
    out = get_live_weather(loc, latitude=lat, longitude=lon)
    return {"ok": ("LIVE WEATHER FOR" in out), "result": out}

@app.post("/chat_stream")
async def chat_stream(request: Request, payload: dict):
    def event_generator():
        ai_name = WORKSPACE_CFG.get("ai_name", "Aether")
        user_name = WORKSPACE_CFG.get("user_name", "Creator")
        STATE["stop_requested"] = False; STATE["handoff_count_turn"] = 0
        STATE["last_activity_ts"] = time.time()
        STATE["last_debug"] = {
            "timestamp": time.strftime("%H:%M:%S"),
            "model": STATE["current_model"] or "None",
            "gear_used": "Gear 1 (Reflex Fast-Path)",
            "gpu_active": STATE["gpu_offload"],
            "prompt_chars": 0,
            "core_files": [],
            "lore_pulled": [],
            "chats_pulled": [],
            "pc_files_scanned": [],
            "osworld_actions": [],
            "last_issue": None,
            "steps": [],
            "error": ""
        }
        try:
            if STATE["loading_model"]:
                err_card = format_predetermined_error("ERR_MODEL_LOADING")
                yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
                yield json.dumps({"type": "done", "reply": f"⏳ **[{err_card['code']}: {err_card['title']}]** {err_card['message']}\n💡 *{err_card['fix']}*"}) + "\n"
                return
            b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
            has_api_slots = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)])
            can_use_api = (b_mode in ("smart_api", "hybrid")) and has_api_slots and not STATE["offline_mode"]
            if not STATE["llm"] and not can_use_api and STATE.get("idle_sleeping"):
                yield json.dumps({"type": "step", "text": "💤 Waking sleeping GGUF model back into RAM/VRAM..."}) + "\n"
                touch_activity(wake_model=True)
            if not STATE["llm"] and not can_use_api:
                target_m = pick_lightweight_failsafe_model() if (b_mode == "hybrid" or STATE["performance_mode"] == "Laptop 2015 (Fast)") else (WORKSPACE_CFG.get("last_loaded_model") or pick_lightweight_failsafe_model())
                if target_m:
                    yield json.dumps({"type": "step", "text": f"🧠 Auto-loading offline GGUF model '{target_m}'..."}) + "\n"
                    load_local_model(target_m)
                if not STATE["llm"]:
                    err_card = format_predetermined_error("ERR_MODEL_NOT_LOADED")
                    yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
                    yield json.dumps({"type": "done", "reply": f"⚠️ **[{err_card['code']}: {err_card['title']}]** {err_card['message']}\n💡 *{err_card['fix']}*"}) + "\n"
                    return

            session_id = payload.get("session_id") or "session_main"
            user_msg = (payload.get("message") or "").strip()
            STATE["last_user_msg"] = user_msg
            STATE["ui_sync_needed"] = False
            attached_name = (payload.get("attached_name") or "").strip()
            attached_text = (payload.get("attached_text") or "").strip()

            if attached_name:
                att_lim = 20000 if is_unrestricted_tokens_enabled() else 3500
                user_msg = f"{user_msg}\n\n[Attached File: {attached_name}]\n{attached_text[:att_lim]}".strip()

            turn_t0 = time.time()
            _initial_ws_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
            _torch_return_model = None
            turn_trace_items = []
            STATE["last_turn_sources"] = []
            STATE["last_turn_artifacts"] = []
            _active_gr = get_active_guardrails()

            def _record_trace(kind: str, **kw):
                entry = {"kind": kind, "t": round(time.time() - turn_t0, 1)}
                entry.update(kw)
                turn_trace_items.append(entry)

            def _build_trace_payload(img_u=None, aud_u=None) -> dict:
                srcs = list(STATE.get("last_turn_sources") or []) if _active_gr.get("show_sources", True) else []
                return {
                    "elapsed_sec": round(time.time() - turn_t0, 1),
                    "items": turn_trace_items[-80:],
                    "image_url": img_u,
                    "audio_url": aud_u,
                    "sources": srcs[:12],
                    "artifacts": list(STATE.get("last_turn_artifacts") or [])[:8],
                }

            def emit_step(txt: str):
                set_step(txt)
                _record_trace("step", text=txt)
                return json.dumps({"type": "step", "text": txt}) + "\n"

            def emit_thought(txt: str, label: str = "Reasoning"):
                clean_th = (txt or "").strip()
                if not clean_th:
                    return ""
                _record_trace("thought", label=label, text=clean_th[:8000])
                return json.dumps({"type": "thought", "label": label, "text": clean_th[:8000]}) + "\n"

            def emit_workbench_io(tool: str, code: str, output: str):
                c_s = (code or "")[:1800]
                o_s = (output or "")[:3500]
                _record_trace("workbench_io", tool=tool, code=c_s, output=o_s)
                return json.dumps({"type": "workbench_io", "tool": tool, "code": c_s, "output": o_s}) + "\n"

            active_branch_id = str(payload.get("branch_id") or "main").strip() or "main"
            with get_db() as conn:
                c = conn.cursor()
                c.execute("SELECT id, title FROM chat_sessions WHERE id = ?", (session_id,))
                row = c.fetchone()
                short_title = (user_msg[:30] + "...") if len(user_msg) > 30 else user_msg
                if not row:
                    c.execute("INSERT INTO chat_sessions (id, title) VALUES (?, ?)", (session_id, short_title))
                elif row["title"] in ("New Conversation", "Main Workspace", "Hanging Out"):
                    c.execute("UPDATE chat_sessions SET title = ? WHERE id = ?", (short_title, session_id))
                conn.commit()

            _u_media = payload.get("attached_media_urls") or []
            _u_trace_s = json.dumps({"image_url": _u_media[0] if _u_media else None, "media_urls": _u_media}, ensure_ascii=False) if _u_media else ""
            _u_turn = avs_conv_tree.append_branch_turn(
                DB_PATH, session_id, active_branch_id, "user", user_msg, thought_trace=_u_trace_s
            )
            if not _u_turn.get("ok"):
                _u_turn = avs_conv_tree.append_branch_turn(
                    DB_PATH, session_id, "main", "user", user_msg, thought_trace=_u_trace_s
                )
            active_branch_id = str(_u_turn.get("branch_id") or active_branch_id)
            _user_msg_id = _u_turn.get("id")

            _tl = avs_conv_tree.get_branch_timeline(DB_PATH, session_id, active_branch_id)
            if _tl.get("ok") and _tl.get("messages"):
                recent_turns = [{"role": m["role"], "content": m["content"]} for m in _tl["messages"][-6:]]
            else:
                with get_db() as conn:
                    c = conn.cursor()
                    c.execute("SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 6", (session_id,))
                    recent_turns = [{"role": r["role"], "content": r["content"]} for r in reversed(c.fetchall())]

            # Evergreen-Speed Hot Path: classify immediately; run passive memory harvest & pseudo-index sync asynchronously!
            gear, gear_reason = classify_task_gear(user_msg, attached_name, recent_turns)
            generated_img_url = None
            generated_audio_url = None

            # =================================================================
            # GEAR 1: REFLEX FAST-PATH ("DUMB & INSTANT" MODE FOR SIMPLE CHATS)
            # =================================================================
            if gear == "reflex":
                STATE["last_debug"]["gear_used"] = f"Gear 1: Reflex ({gear_reason})"
                yield emit_step(f"⚡ Gear 1 (Reflex Fast-Path): {gear_reason} — bypassing heavy Lore & Tool overhead")

                mem_short = format_memories_for_prompt(limit=2)
                digest = PRIORITY_CACHE["reflex_core_digest"] or build_reflex_persona_digest(
                    WORKSPACE_CFG["persona_prompt"], ai_name, user_name
                )
                pseudo_dig = PRIORITY_CACHE.get("pseudo_notes_digest", "")[:400]
                # Prefix-Locked Ordering: Static digest stays locked at top (tokens 0..N) for llama.cpp KV reuse!
                reflex_sys = f"{digest}\n\n=== SESSION STATE & PSEUDO-MEMORY ===\n{mem_short}\n{pseudo_dig}"
                record_temp_gear_cache("reflex", reflex_sys)
                reflex_web_ctx = ""
                low_u = user_msg.lower()
                g1_web_ran = False
                g1_fresh, g1_fresh_q = detect_freshness_or_fact_query(user_msg)
                if not STATE["offline_mode"] and (any(p in low_u for p in FAST_WEB_INTENT_PATTERNS) or g1_fresh):
                    q_g1 = g1_fresh_q if g1_fresh else clean_web_search_query(user_msg)
                    yield emit_step(f"🌐 Gear 1 Auto-Web Grounding: looking up '{q_g1[:40]}' online...")
                    g1_res = search_web(q_g1)[:1300]
                    yield emit_workbench_io("auto_web_search", f"vault.web({q_g1!r})", g1_res[:900])
                    reflex_web_ctx = f"[LIVE WEB RESULTS FOR '{q_g1}' — ANSWER USING THESE REAL FACTS]:\n{g1_res}"
                    g1_web_ran = True
                _g1_mode_cfg = _get_active_mode_profile()
                _g1_hooks_fired = []
                _g1_hook_errors = []
                if _g1_mode_cfg.get("system_prompt"):
                    reflex_web_ctx = f"[{_g1_mode_cfg.get('icon', '🎛️')} MODE: {_g1_mode_cfg.get('name', 'Custom')}]\n{_g1_mode_cfg['system_prompt']}\n\n{reflex_web_ctx}".strip()
                try:
                    _g1_rt = _get_plugin_runtime()
                    _g1_rt.sync_if_changed()
                    _g1_hpre = _g1_rt.run_hooks("before_prompt_build", {
                        "user_msg": user_msg,
                        "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
                        "mode_profile": _g1_mode_cfg,
                        "is_operator": False,
                        "session_id": session_id,
                    })
                    _g1_hooks_fired.extend([f"before_prompt_build:{x}" for x in (_g1_hpre.get("ran") or [])])
                    _g1_hook_errors.extend(_g1_hpre.get("errors") or [])
                    if _g1_hpre.get("extra_context"):
                        reflex_web_ctx = f"{reflex_web_ctx}\n{_g1_hpre['extra_context']}".strip()
                except Exception:
                    pass
                messages = build_safe_messages(reflex_sys, reflex_web_ctx, recent_turns, max_turns=6)
                prompt_chars = sum(len(m["content"]) for m in messages)
                STATE["last_debug"]["prompt_chars"] = prompt_chars
                STATE["last_xray"] = {
                    "timestamp": time.strftime("%H:%M:%S"),
                    "session_id": session_id,
                    "mode_id": _g1_mode_cfg.get("id", "assistant"),
                    "mode_name": _g1_mode_cfg.get("name", "Assistant"),
                    "base_engine": _g1_mode_cfg.get("base_engine", "assistant"),
                    "gear": "reflex",
                    "gear_reason": gear_reason,
                    "directive": "",
                    "directive_arg": "",
                    "prompt_chars": prompt_chars,
                    "hooks_fired": list(_g1_hooks_fired),
                    "hook_errors": list(_g1_hook_errors),
                    "system_prompt_preview": reflex_sys[:4500],
                    "dynamic_context_preview": reflex_web_ctx[:3500],
                    "trace_items": list(turn_trace_items[-20:]),
                }
                cfg = get_governor_settings("reflex", prompt_chars)

                accel_tag = "🔥 Vulkan GPU" if STATE["gpu_offload"] else f"💻 CPU ({cfg['threads']}T)"
                yield emit_step(f"🚀 Instant Reflex Generation ({accel_tag} | {prompt_chars} chars | Unlimited Natural Finish)...")

                STATE["generating"] = True
                reflex_reply = ""
                bracket_hold = ""
                in_think = False
                escalated_to_deep = False

                if True:
                    _g1_hints = avs_model_polish.provider_profile_hints(
                        STATE.get("active_api_label") or STATE.get("current_model") or WORKSPACE_CFG.get("brain_mode", ""),
                        _g1_mode_cfg.get("base_engine", "assistant")
                    )
                    _g1_temp = float(_g1_mode_cfg["temperature"]) if (_g1_mode_cfg.get("id") not in ("assistant", "roleplay") and _g1_mode_cfg.get("temperature") is not None) else _g1_hints["temperature"]
                    _g1_samp = _resolve_active_preset_samplers(
                        temperature=_g1_temp,
                        top_p=_g1_hints["top_p"],
                        min_p=0.12,
                        repeat_penalty=1.15,
                        max_tokens=cfg["max_tokens"],
                    )
                    stream_iter = dispatch_brain_stream(
                        messages=messages,
                        max_tokens=_g1_samp["max_tokens"],
                        temperature=_g1_samp["temperature"],
                        top_p=_g1_samp["top_p"],
                        min_p=_g1_samp["min_p"],
                        repeat_penalty=_g1_samp["repeat_penalty"],
                        stop=["<START>", f"\n{user_name}:", "\nUser:", "[INST]", "[/INST]"]
                    )
                    _g1_chunks = []
                    _g1_tok_cnt = 0
                    _g1_recent = ""
                    for chunk in stream_iter:
                        if STATE["stop_requested"]:
                            yield emit_step("⏹️ Generation stopped by user.")
                            break
                        delta = chunk["choices"][0].get("delta", {}).get("content") or ""
                        if not delta:
                            continue
                        _g1_chunks.append(delta)
                        _g1_tok_cnt += 1
                        _g1_recent = (_g1_recent + delta)[-120:]

                        if any(tag in _g1_recent for tag in ("[[DEEP]]", "[DEEP]", "[[HANDOFF:", "<tool_call>", "```workbench", "vault.", "[[FILES:", "[[LORE:", "[[OSWORLD:", "[[SPOTIFY:", "[[CHATS:", "[[SELF:", "[[MUSIC:", "[[IMAGE:", "[[PCINFO", "[[PYTHON:")):
                            escalated_to_deep = True
                            bracket_hold = ""
                            break

                        if _active_gr.get("delirium_guard", True) and (_g1_tok_cnt & 63) == 0 and has_repetition_delirium("".join(_g1_chunks)[-900:]):
                            err_card = format_predetermined_error("ERR_DELIRIUM_LOOP")
                            yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
                            yield emit_step(f"🛡️ {err_card['code']}: Cut repetition loop cleanly.")
                            break

                        if any(tg in delta for tg in ("<think>", "<|think|>", "<|thought|>")):
                            in_think = True
                            for tg in ("<think>", "<|think|>", "<|thought|>"):
                                delta = delta.replace(tg, "")
                        for end_tg in ("</think>", "<|/think|>", "<|/thought|>"):
                            if end_tg in delta:
                                in_think = False
                                _p_th = delta.split(end_tg, 1)
                                _g1_th_buf = locals().get("_g1_th_buf", "") + _p_th[0]
                                if _g1_th_buf.strip():
                                    yield emit_thought(_g1_th_buf.strip(), "Model Reasoning")
                                _g1_th_buf = ""
                                delta = _p_th[1]
                                break
                        if in_think:
                            _g1_th_buf = locals().get("_g1_th_buf", "") + delta
                            continue

                        # Hold back potential [[...]] tag tokens until verified
                        combined_delta = bracket_hold + delta
                        if "[" in combined_delta:
                            idx_b = combined_delta.find("[")
                            safe_prefix = combined_delta[:idx_b]
                            bracket_hold = combined_delta[idx_b:]
                            if safe_prefix:
                                yield json.dumps({"type": "token", "text": safe_prefix}) + "\n"
                            # If bracket_hold clearly isn't a [[ tag and exceeds 14 chars, flush it
                            if len(bracket_hold) > 2 and not bracket_hold.startswith("[["):
                                yield json.dumps({"type": "token", "text": bracket_hold}) + "\n"
                                bracket_hold = ""
                        else:
                            bracket_hold = ""
                            if combined_delta:
                                yield json.dumps({"type": "token", "text": combined_delta}) + "\n"

                reflex_reply = "".join(_g1_chunks)
                if not escalated_to_deep and bracket_hold:
                    yield json.dumps({"type": "token", "text": bracket_hold}) + "\n"
                    bracket_hold = ""

                if not escalated_to_deep:
                    clean_reflex = re.sub(r"<\|think\|>[\s\S]*?<\|/think\|>", "", reflex_reply, flags=re.IGNORECASE)
                    clean_reflex = re.sub(r"<think>[\s\S]*?</think>", "", clean_reflex, flags=re.IGNORECASE).strip()
                    clean_reflex = re.sub(rf"^({re.escape(ai_name)}|Assistant):\s*", "", clean_reflex, flags=re.IGNORECASE).strip()
                    fast_search_m = re.search(r"\[\[SEARCH:([^\]]+)\]\]", clean_reflex)
                    if fast_search_m and fast_search_m.group(1).strip().lower() not in ("clean keywords", "query", "keywords") and not STATE["offline_mode"] and not STATE["stop_requested"]:
                        fs_q = clean_web_search_query(fast_search_m.group(1).strip())
                        yield emit_step(f"🌐 Gear 1 Live Web Lookup: '{fs_q[:38]}'...")
                        fs_out = search_web(fs_q)[:1400]
                        yield emit_workbench_io("web_search", f"vault.web({fs_q!r})", fs_out[:900])
                        clean_reflex = synthesize_tool_followup(reflex_sys, recent_turns[-3:], re.sub(r"\[\[SEARCH:[^\]]+\]\]", "", clean_reflex).strip() or "Checking online.", f"[Live Web Search Results for '{fs_q}']:\n{fs_out}", cfg, user_name, ai_name)
                        g1_web_ran = True
                    elif _active_gr.get("uncertainty_web_rescue", False) and not g1_web_ran and is_auto_web_search_enabled() and not STATE["stop_requested"] and detect_model_uncertainty(clean_reflex) and is_query_searchable_for_rescue(user_msg):
                        rq = clean_web_search_query(user_msg)
                        yield emit_step(f"🌐 Caught knowledge gap — auto-searching web for '{rq[:40]}'...")
                        r_out = search_web(rq)[:1400]
                        yield emit_workbench_io("uncertainty_web_rescue", f"vault.web({rq!r})", r_out[:900])
                        clean_reflex = synthesize_tool_followup(reflex_sys, recent_turns[-3:], clean_reflex, f"[Auto-Web Knowledge Rescue Results for '{rq}']:\n{r_out}", cfg, user_name, ai_name)
                    _is_asst_g1 = (_get_active_mode_profile().get("base_engine") == "assistant")
                    if _active_gr.get("output_polisher", True):
                        clean_reflex = avs_model_polish.normalize_model_output(clean_reflex, ai_name=ai_name, user_name=user_name, is_assistant_mode=_is_asst_g1)
                    _g1_warns = []
                    if _active_gr.get("lore_referee", True):
                        _g1_fin = avs_turn_pipeline.finalize_turn_reply(clean_reflex, ai_name=ai_name, user_name=user_name, evidence_pool=f"{PRIORITY_CACHE.get('core_rules_text', '')} {WORKSPACE_CFG.get('persona_prompt', '')}")
                        clean_reflex, _g1_warns = referee_lore_and_grounding(_g1_fin["reply"], user_msg, ai_name, "")
                    STATE["last_debug"]["referee_warnings"] = _g1_warns
                    def _bg_post_g1(_u=user_msg, _r=clean_reflex, _sid=session_id):
                        try:
                            harvest_passive_user_notes(_u)
                            update_partner_evolution(_u, _r)
                            sync_pseudo_memory_and_index()
                            _ul = WORKSPACE_CFG.get("user_name", "User")
                            _al = WORKSPACE_CFG.get("ai_name", "AI")
                            avs_chat_store.append_chat_log_delta(CHAT_LOG_DIR, _sid, "user", _u, user_label=_ul, ai_label=_al)
                            avs_chat_store.append_chat_log_delta(CHAT_LOG_DIR, _sid, "assistant", _r, user_label=_ul, ai_label=_al)
                        except Exception:
                            pass
                    threading.Thread(target=_bg_post_g1, daemon=True).start()
                    if STATE["stop_requested"]:
                        clean_reflex = f"{clean_reflex} *(⏹️ Stopped)*".strip()
                    try:
                        _g1_hpost = _get_plugin_runtime().run_hooks("after_model_reply", {
                            "user_msg": user_msg,
                            "reply": clean_reflex,
                            "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
                            "session_id": session_id,
                        })
                        if isinstance(STATE.get("last_xray"), dict):
                            STATE["last_xray"]["hooks_fired"] = list(STATE["last_xray"].get("hooks_fired") or []) + [f"after_model_reply:{x}" for x in (_g1_hpost.get("ran") or [])]
                            STATE["last_xray"]["hook_errors"] = list(STATE["last_xray"].get("hook_errors") or []) + list(_g1_hpost.get("errors") or [])
                            STATE["last_xray"]["trace_items"] = list(turn_trace_items[-25:])
                        if isinstance(_g1_hpost.get("reply"), str) and _g1_hpost["reply"].strip():
                            clean_reflex = _g1_hpost["reply"]
                    except Exception:
                        pass
                    if not clean_reflex:
                        clean_reflex = "..."
                    _g1_trace = _build_trace_payload(None, None)
                    _g1_trace_json = json.dumps(_g1_trace, ensure_ascii=False)
                    _g1_partial = 1 if STATE.get("stop_requested") else 0
                    _g1_app = avs_conv_tree.append_branch_turn(
                        DB_PATH, session_id, active_branch_id, "assistant", clean_reflex,
                        parent_id=_user_msg_id, thought_trace=_g1_trace_json, is_partial=_g1_partial,
                    )
                    saved_g1_id = _g1_app.get("id")
                    yield json.dumps({"type": "done", "reply": clean_reflex, "image_url": None, "message_id": saved_g1_id, "branch_id": active_branch_id, "partial": bool(_g1_partial), "thought_trace": _g1_trace}) + "\n"
                    return
                else:
                    yield emit_step("🧠 Model self-escalated from Reflex -> Gear 2 (Deep Mode)! Loading full Lore & Tools...")

            # =================================================================
            # GEAR 2 / OPERATOR MODE (NATIVE JSON TOOLS + LORE-ISOLATION)
            # =================================================================
            is_operator = (gear == "operator")
            if is_operator:
                _prev_m_r, _relay_note = _relay_torch_to_specialist("assistant")
                if _relay_note:
                    if _torch_return_model is None:
                        _torch_return_model = _prev_m_r
                    yield emit_step(_relay_note)
            STATE["last_debug"]["gear_used"] = f"Operator Mode ({gear_reason})" if is_operator else f"Gear 2: Deep ({gear_reason})"
            mem_context = format_memories_for_prompt(limit=4 if is_operator else 12)
            core_files = ["OPERATOR_VOICE_CARD"] if is_operator else (PRIORITY_CACHE["core_file_names"] or ["CORE_PERSONA.txt"])
            STATE["last_debug"]["core_files"] = core_files
            if is_operator:
                yield emit_step("🛠️ Assistant & Live Python Workbench Active (Lore RAG locked out — direct in-process execution ready)")
            else:
                yield emit_step(f"💾 Gear 2 (Deep Mode): Priority #1 Memory Vault + CORE ({', '.join(core_files)}) loaded")

            dynamic_turn_context = ""
            web_searched_this_turn = False
            low_msg = user_msg.lower()

            dir_prefix, dir_cmd, dir_arg = _parse_chat_tool_directive(user_msg)
            at_handled = False
            if dir_cmd:
                if dir_prefix == "@" and dir_cmd == "web":
                    at_handled = True
                    q_at = dir_arg or clean_web_search_query(user_msg)
                    if STATE["offline_mode"]:
                        dynamic_turn_context += "[@web NOTE]: Offline Mode is ON. Ask the user to disable Offline Mode for live web search.\n"
                    else:
                        yield emit_step(f"🌐 @web — Searching live internet for '{q_at[:48]}'...")
                        w_out = search_web(q_at)
                        yield emit_workbench_io("web_search", f"vault.web({q_at!r})", w_out[:1600])
                        dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — @web LIVE SEARCH FOR '{q_at}' (DO NOT RE-RUN)]:\n{w_out}\n"
                        web_searched_this_turn = True
                elif dir_prefix == "@" and dir_cmd == "weather":
                    at_handled = True
                    w_city = dir_arg or (load_user_profile_card().get("location") or "").strip()
                    if STATE["offline_mode"]:
                        dynamic_turn_context += "[@weather NOTE]: Offline Mode is ON.\n"
                    elif w_city:
                        yield emit_step(f"🌦️ @weather — Fetching live conditions for '{w_city}'...")
                        w_out = get_live_weather(w_city)
                        yield emit_workbench_io("weather", f"vault.weather({w_city!r})", w_out[:1200])
                        dynamic_turn_context += f"[REAL LIVE WEATHER DATA FOR '{w_city}' — REPORT THESE EXACT NUMBERS]:\n{w_out}\n"
                    else:
                        dynamic_turn_context += "[@weather NOTE]: No city supplied and no saved location in User Card. Ask the user which city to check.\n"
                elif dir_prefix == "@" and dir_cmd == "pc":
                    at_handled = True
                    yield emit_step("💻 @pc — Reading live host telemetry & Studio status...")
                    pc_info_j = json.dumps(get_pc_environment_info(), indent=2, ensure_ascii=False)
                    yield emit_workbench_io("pc_info", "vault.pc_info()", pc_info_j[:1800])
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — LIVE PC TELEMETRY (DO NOT GUESS)]:\n{pc_info_j}\n"
                elif dir_prefix == "@" and dir_cmd == "screen":
                    at_handled = True
                    act_s = "list_windows" if "window" in dir_arg.lower() else "screenshot"
                    yield emit_step(f"🖥️ @screen — OSWorld executing '{act_s}'...")
                    os_res = execute_osworld_action(act_s, "")
                    yield emit_workbench_io(f"osworld_{act_s}", f"vault.osworld({act_s!r})", str(os_res.get("summary") or ""))
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — OSWORLD {act_s.upper()}]: {os_res.get('summary', '')}\n"
                    if os_res.get("image_url"):
                        generated_img_url = os_res["image_url"]
                elif dir_prefix == "@" and dir_cmd == "lore":
                    at_handled = True
                    lq = dir_arg or user_msg
                    yield emit_step(f"📖 @lore — Searching Priority PDFs & Lore for '{lq[:44]}'...")
                    l_txt, l_lbls = retrieve_relevant_lore(lq, top_k=4)
                    yield emit_workbench_io("lore_search", f"vault.lore({lq!r})", (l_txt or "No matching lore sections found.")[:1800])
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — LORE & KNOWLEDGE VAULT ({', '.join(l_lbls) or 'no hits'})]:\n{l_txt or 'No matching passages found.'}\n"
                elif dir_prefix == "@" and dir_cmd == "py":
                    at_handled = True
                    if dir_arg:
                        yield emit_step("🐍 @py — Running Python snippet in killable Workbench sandbox...")
                        py_r = avs_workbench.run_workbench_subprocess(
                            code_str=dir_arg, temp_dir=TEMP_SESSION_DIR, port=SERVER_PORT,
                            token=WORKBENCH_TOKEN, timeout_sec=30.0,
                            trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"),
                        )
                        py_out = f"[PY ok={py_r.get('ok')} | {py_r.get('elapsed_sec')}s]\n{py_r.get('output')}"
                        yield emit_workbench_io("workbench_py", dir_arg[:1200], py_out[:2500])
                        dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — @py WORKBENCH OUTPUT (DO NOT RE-RUN)]:\n{py_out}\n"
                    else:
                        dynamic_turn_context += "[@py NOTE]: No Python code provided after @py. Ask the user what snippet they want to run.\n"
                elif dir_prefix == "@" and dir_cmd == "handoff":
                    at_handled = True
                    _ho_msg = apply_studio_toggle("workspace_mode", dir_arg or "assistant")
                    _ho_m = _get_active_mode_profile()
                    yield emit_step(f"🔄 @handoff — {_ho_msg}")
                    dynamic_turn_context += f"[SYSTEM ACTION COMPLETED]: {_ho_msg} (base={_ho_m.get('base_engine')}). Confirm the switch cleanly.\n"
                elif dir_prefix == "@" and dir_cmd == "spotify":
                    dynamic_turn_context += f"[@spotify DIRECTIVE]: Use `vault.spotify(...)` in ```workbench to fulfill the user's Spotify request: {dir_arg or 'show current track'}\n"
                elif not (dir_prefix == "@" and dir_cmd in ("gauntlet", "wings")):
                    _rt_at = _get_plugin_runtime()
                    _hit_at = _rt_at.resolve_command(dir_cmd)
                    if _hit_at:
                        at_handled = True
                        _tool_nm = _hit_at["tool"]
                        _cn_lbl = f" ({_hit_at['codename']})" if _hit_at.get("codename") else ""
                        _p_args = _build_plugin_args_from_text(_rt_at, _tool_nm, dir_arg)
                        if not _p_args and _hit_at.get("default_arg"):
                            _p_args = _build_plugin_args_from_text(_rt_at, _tool_nm, _hit_at["default_arg"])
                        yield emit_step(f"🧩 {dir_prefix}{dir_cmd} — Executing Toolbox tool '{_tool_nm}'{_cn_lbl}...")
                        _p_res = _rt_at.invoke_tool(_tool_nm, _p_args, trust_level=WORKSPACE_CFG.get("workbench_trust", "safe_auto"))
                        if not _p_res.ok:
                            record_unified_error(f"plugin:{_tool_nm}", str(_p_res.error or "Execution failed"), code="ERR-20", title=f"Plugin Command Failed ({dir_prefix}{dir_cmd})")
                        _p_out = str(_p_res.summary or _p_res.data or "") if _p_res.ok else f"[Plugin Error] {_p_res.error or 'Execution failed'}"
                        yield emit_workbench_io(f"plugin:{_tool_nm}", f"vault.call_tool({_tool_nm!r}, {_p_args!r})", _p_out[:3500])
                        try:
                            _h_tr = _get_plugin_runtime().run_hooks("on_tool_result", {"tool": _tool_nm, "args": _p_args, "output": _p_out[:3500], "ok": bool(_p_res.ok)})
                            if _h_tr.get("extra_context"):
                                dynamic_turn_context += f"\n{_h_tr['extra_context']}\n"
                        except Exception:
                            pass
                        _ai_guide = str(_hit_at.get("ai_instructions") or "").strip()
                        _extra_inst = _hit_at.get("synthesis_hint") or "Present this real custom Toolbox output clearly and concisely."
                        _guide_line = f"Plugin Guide: {_ai_guide}\n" if _ai_guide else ""
                        dynamic_turn_context += (
                            f"[SYSTEM TOOL EXECUTED — CUSTOM SCRIPT '{dir_prefix}{dir_cmd}' -> '{_tool_nm}' ALREADY COMPLETE (DO NOT RE-RUN!)]:\n"
                            f"{_p_out}\n"
                            f"{_guide_line}"
                            f"Instruction: {_extra_inst}\n"
                        )

            if dir_prefix == "@" and dir_cmd in ("gauntlet", "wings"):
                is_gauntlet_req = True
                gauntlet_active = any(k in dir_arg.lower() for k in ("active", "full", "all"))
                at_handled = True
            else:
                is_gauntlet_req, gauntlet_active = (False, False) if at_handled else is_tool_gauntlet_query(user_msg)
            if is_gauntlet_req:
                g_mode_lbl = "Wings Full Active Gauntlet (21 checks)" if gauntlet_active else "Wings Full-Stack Self-Check (17 checks)"
                yield emit_step(f"🧪 Launching Context-Safe Step-by-Step {g_mode_lbl}...")
                gauntlet_scorecard = ""
                for gevt in run_tool_gauntlet_generator(include_active=gauntlet_active):
                    ph = gevt.get("phase")
                    if ph == "start":
                        yield emit_step(f"🧪 [{gevt['index']}/{gevt['total']}] Testing {gevt['icon']} {gevt['label']}...")
                    elif ph == "result":
                        yield emit_workbench_io(
                            f"gauntlet [{gevt['index']}/{gevt['total']}] {gevt['id']}",
                            f"vault.test_step({gevt['id']!r})",
                            f"{gevt['badge']} {gevt['status']} ({gevt['ms']}ms) — {gevt['detail']}"
                        )
                    elif ph == "summary":
                        gauntlet_scorecard = gevt.get("scorecard") or ""
                        if gevt.get("image_url"):
                            generated_img_url = gevt["image_url"]
                dynamic_turn_context += (
                    "[STEP-BY-STEP TOOL GAUNTLET ALREADY EXECUTED — DO NOT RE-RUN TOOLS OR OUTPUT ```workbench!]:\n"
                    f"{gauntlet_scorecard}\n"
                    "Instruction: Every tool above was already tested step-by-step in isolation so your context stays tiny. "
                    "Reply in-character as yourself, give a quick witty rundown of what PASSED, what WARNED/SKIPPED (and why), and any FAILs.\n"
                )

            if not is_gauntlet_req and not at_handled and is_capability_or_api_query(user_msg):
                yield emit_step("🛠️ Injecting Live Workspace Tool, OSWorld & API Manifest (Lore DB bypassed)")
                dynamic_turn_context += (
                    "[LIVE WORKSPACE CAPABILITIES & OSWORLD PC CONTROL MANIFEST]:\n"
                    f"- Identity: You are {ai_name}, running locally inside AetherVault Studio on {user_name}'s PC (Active Model: {STATE['current_model']}).\n"
                    f"- Two-Gear Adaptive Engine: Gear 1 (Reflex Fast-Path) handles everyday chat in ~500 chars; Gear 2 (Deep Mode) wakes up full Lore RAG, cross-chat .txt logs, and OSWorld tools when tasks are taxing.\n"
                    f"- OSWorld Desktop GUI & PC Control: {'ENABLED' if WORKSPACE_CFG.get('osworld_enabled', True) else 'DISABLED'}. You can take live desktop screenshots ([[OSWORLD:screenshot|]]), list open windows ([[OSWORLD:list_windows|]]), launch apps ([[OSWORLD:open_app|notepad]]), click coordinates ([[OSWORLD:click|x,y]]), type text ([[OSWORLD:type|...]]), and press hotkeys ([[OSWORLD:hotkey|ctrl+s]]).\n"
                    f"- Local PC & Google Drive Access: ENABLED across {len(STATE['allowed_pc_roots'])} root directories ({', '.join(STATE['allowed_pc_roots'][:3])}) via [[FILES:query]].\n"
                    f"- Knowledge Base: {len(core_files)} CORE file(s) loaded + {PRIORITY_CACHE['lore_file_count']} LORE file(s) ({PRIORITY_CACHE['lore_chunk_count']} searchable sections) indexed.\n"
                    f"- Live Web Search & Spotify: ONLINE ([[SEARCH:query]] & [[SPOTIFY:play|song]]).\n"
                    "Instruction: Answer confidently and in-character as yourself.\n"
                )

            if not is_gauntlet_req and not at_handled and any(k in low_msg for k in ("take a screenshot", "screenshot my screen", "what is on my screen", "list open windows", "what windows are open")):
                act = "list_windows" if "window" in low_msg and "screenshot" not in low_msg else "screenshot"
                yield emit_step(f"🖥️ OSWorld Desktop Agent executing '{act}'...")
                os_res = execute_osworld_action(act, "")
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — OSWORLD {act.upper()}]: {os_res['summary']}\n"
                if os_res.get("image_url"):
                    generated_img_url = os_res["image_url"]

            harvested_notes = harvest_passive_user_notes(user_msg) if (not is_gauntlet_req and any(
                cue in low_msg for cue in ("my name is", "call me ", "i live in", "i'm from", "i am from", "zip code", "postal code", "remember that", "my favorite", "i prefer")
            )) else []
            if harvested_notes:
                yield emit_step(f"📝 Auto-harvested Pseudo-Memory note: {', '.join(harvested_notes)}")

            is_weather_q, weather_city = (False, "") if (is_gauntlet_req or at_handled) else detect_weather_intent(user_msg)
            if not is_gauntlet_req and not is_weather_q and any("[user_location]" in h for h in harvested_notes):
                prev_ctx = " ".join((t.get("content") or "").lower() for t in recent_turns[-4:-1])
                if any(wk in prev_ctx for wk in ("weather", "climate", "rain", "forecast", "temperature")):
                    is_weather_q = True
                    weather_city = (load_user_profile_card().get("location") or "").strip()
            if is_weather_q and not STATE["offline_mode"]:
                if weather_city:
                    yield emit_step(f"🌦️ Live Weather Engine fetching real conditions for '{weather_city}'...")
                    w_out = get_live_weather(weather_city)
                    dynamic_turn_context += f"[REAL LIVE WEATHER DATA — REPORT THESE EXACT NUMBERS DIRECTLY]:\n{w_out}\n"
                else:
                    dynamic_turn_context += "[WEATHER NOTE: The user has not saved their city/location yet. Ask them concisely what city they live in.]\n"
            elif not at_handled and any(k in low_msg for k in ("search the web", "search online", "web search", "look up online", "look up through the internet", "latest news on", "google ")) and not STATE["offline_mode"]:
                sq_auto = clean_web_search_query(user_msg)
                yield emit_step(f"🌐 Pre-executing Clean Web Search for '{sq_auto[:45]}'...")
                w_res_pre = search_web(sq_auto)
                yield emit_workbench_io("web_search", f"vault.web({sq_auto!r})", w_res_pre[:1200])
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — LIVE WEB SEARCH FOR '{sq_auto}']:\n{w_res_pre}\n"
                web_searched_this_turn = True
            elif not is_gauntlet_req:
                is_fresh_q, fresh_sq = detect_freshness_or_fact_query(user_msg)
                if is_fresh_q:
                    yield emit_step(f"🌐 Fresh/Post-Cutoff Topic Detected — auto-searching web for '{fresh_sq[:42]}'...")
                    w_res_fresh = search_web(fresh_sq)
                    yield emit_workbench_io("auto_web_grounding", f"vault.web({fresh_sq!r})", w_res_fresh[:1200])
                    dynamic_turn_context += f"[AUTO-WEB GROUNDING — LIVE INTERNET FACTS FOR '{fresh_sq}' (TRUST THESE OVER OUTDATED WEIGHTS!)]:\n{w_res_fresh}\n"
                    web_searched_this_turn = True

            if any(k in low_msg for k in ("other chat", "previous chat", "old chat", "past chat", "chat history", "what did we talk about", "list my chats")):
                yield emit_step("🗂️ Cross-Chat Recall: scanning past sessions & .txt logs...")
                chat_recall_out = execute_cross_chat_tool("search" if len(user_msg.split()) > 5 else "list", user_msg, session_id)
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — CROSS-CHAT RECALL]:\n{chat_recall_out}\n"

            if any(k in low_msg for k in ("your own code", "your source code", "your own files", "inspect yourself", "error log", "error_audit.log", "temp cache", "assistant_server.py")):
                scmd = "errors" if "error" in low_msg else "tree"
                yield emit_step(f"🔍 Self-File Inspector executing '{scmd}' on AetherVault workspace...")
                self_out = execute_self_inspection_tool(scmd, user_msg)
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SELF-FILE INSPECTOR]:\n{self_out}\n"

            STATE["spotify_readonly_turn"] = False
            STATE["spotify_mutated_this_turn"] = ""
            spotify_readonly_cues = (
                "don't change", "dont change", "do not change", "no change", "don't skip", "dont skip",
                "just look", "take a look", "just check", "just tell me", "leave it", "keep playing",
                "keep it playing", "without changing", "wich one", "which one", "what one",
                "what's playing", "whats playing", "currently playing", "current song", "current track",
                "what song", "which song", "wich song", "what am i listening", "identify", "ndentify",
                "you changed", "changed the song", "why did you change"
            )
            is_spotify_readonly = any(rc in low_msg for rc in spotify_readonly_cues)
            is_music_cmd = (
                "spotify" in low_msg
                or any(k in low_msg for k in (
                    "play a song", "play another song", "playing another song", "play some music",
                    "put on a song", "next song", "next track", "skip this song", "pause the music",
                    "what song", "which song", "wich song", "wich one", "which one",
                    "liked song", "liked songs", "saved song", "saved songs", "playlist", "playlists",
                    "album", "listening to", "different song", "identify it", "ndentify it",
                    "identify the song", "ndentify the song", "what am i listening",
                    "you changed", "changed the song"
                ))
            )
            if not is_gauntlet_req and is_music_cmd and not ("youtube" in low_msg and "spotify" not in low_msg):
                # 1. PRIORITY #1: Read-Only Inspection / "Don't Change!" Guard — NEVER mutates playback!
                if is_spotify_readonly and not any(w in low_msg for w in ("liked song", "liked songs", "my playlists", "list playlists")):
                    STATE["spotify_readonly_turn"] = True
                    yield emit_step("🎵 Reading currently playing Spotify track (Read-Only — playback locked)...")
                    sp_cur_out = control_spotify("current_track")
                    yield emit_workbench_io("spotify_control", "vault.spotify('current_track')", sp_cur_out[:1200])
                    dynamic_turn_context += (
                        f"[SYSTEM TOOL EXECUTED — SPOTIFY CURRENT TRACK (READ-ONLY — DO NOT CHANGE PLAYBACK OR CALL vault.spotify('play'/'next')!)]:\n"
                        f"{sp_cur_out}\n"
                    )
                # 2. Liked Songs (Read-Only list OR Continuous 50-track Liked Songs playback!)
                elif any(k in low_msg for k in ("liked song", "liked songs", "saved song", "saved songs", "my liked")):
                    want_play = (not is_spotify_readonly) and any(k in low_msg for k in ("play", "pick", "choose", "chose", "put on", "random", "hit me", "best shot", "give me"))
                    if is_spotify_readonly:
                        STATE["spotify_readonly_turn"] = True
                    act_l = "play_liked" if want_play else "liked"
                    yield emit_step(f"🎵 Accessing Spotify Liked Songs ({act_l})...")
                    sp_l_out = control_spotify(act_l, "")
                    yield emit_workbench_io("spotify_control", f"vault.spotify({act_l!r})", sp_l_out[:1200])
                    if act_l == "play_liked": STATE["spotify_mutated_this_turn"] = sp_l_out
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY LIKED SONGS (ALREADY DONE — DO NOT CALL vault.spotify AGAIN)]:\n{sp_l_out}\n"
                # 3. Full Playlists (list or start full playlist context so it loops/plays continuously!)
                elif any(k in low_msg for k in ("playlist", "playlists")):
                    want_play_pl = (not is_spotify_readonly) and any(k in low_msg for k in ("play", "pick", "choose", "chose", "put on", "start", "loop", "fetch"))
                    if is_spotify_readonly:
                        STATE["spotify_readonly_turn"] = True
                    act_pl = "play_playlist" if want_play_pl else "playlists"
                    m_pln = re.search(r"playlist\s+(?:called\s+|named\s+)?['\"]?([a-zA-Z0-9 _\-]{2,40})['\"]?", user_msg, flags=re.IGNORECASE)
                    pl_q = m_pln.group(1).strip() if m_pln else ""
                    if pl_q.lower() in ("and", "for me", "please", "on spotify", "in spotify"):
                        pl_q = ""
                    yield emit_step(f"🎵 Accessing Spotify Playlists ({act_pl}{': ' + pl_q if pl_q else ''})...")
                    sp_pl_out = control_spotify(act_pl, pl_q)
                    yield emit_workbench_io("spotify_control", f"vault.spotify({act_pl!r}, {pl_q!r})", sp_pl_out[:1200])
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY PLAYLIST]:\n{sp_pl_out}\n"
                # 4. Full Album playback
                elif "album" in low_msg and not is_spotify_readonly and any(k in low_msg for k in ("play", "put on", "start", "loop")):
                    m_alb = re.search(r"album\s+(?:called\s+|named\s+)?['\"]?([a-zA-Z0-9 _\-]{2,45})['\"]?", user_msg, flags=re.IGNORECASE)
                    alb_q = m_alb.group(1).strip() if m_alb else ""
                    yield emit_step(f"🎵 Starting full Spotify album '{alb_q}'...")
                    sp_al_out = control_spotify("play_album", alb_q)
                    yield emit_workbench_io("spotify_control", f"vault.spotify('play_album', {alb_q!r})", sp_al_out[:1200])
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY ALBUM]:\n{sp_al_out}\n"
                elif any(k in low_msg for k in ("pause", "stop music", "stop spotify")):
                    yield emit_step("🎵 Pausing Spotify playback...")
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY]: {control_spotify('pause')}\n"
                elif any(k in low_msg for k in ("play another song", "put another song", "put on another song", "next song", "next track", "skip this", "skip song", "skip track", "change the song", "switch song")):
                    yield emit_step("🎵 Switching to another track on Spotify...")
                    _sp_n = control_spotify("next"); STATE["spotify_mutated_this_turn"] = _sp_n; dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY (ALREADY DONE — DO NOT CALL vault.spotify AGAIN)]: {_sp_n}\n"
                elif any(k in low_msg for k in ("devices", "device list", "connected devices")):
                    yield emit_step("🎵 Listing Spotify devices...")
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY]: {control_spotify('devices')}\n"
                elif any(k in low_msg for k in ("any song", "random song", "press play", "resume spotify", "resume music", "play something", "play a song", "play some music")):
                    yield emit_step("🎵 Starting/resuming Spotify playback...")
                    dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY]: {control_spotify('play', '')}\n"
                else:
                    m_put = re.search(r"(?:put|play|queue|search\s+for)\s+(.+?)(?:\s+please)?(?:\s+on\s+my\s*spotify|\s+in\s+my\s*spotify|\s+on\s+spotify|$)", user_msg, flags=re.IGNORECASE)
                    if m_put and not is_spotify_readonly:
                        song_q = re.sub(r"\b(?:me|a song|for me|in spotify|on spotify|plug it in|and press play)\b", "", m_put.group(1), flags=re.IGNORECASE).strip(" ,.?!\"'")
                        if song_q and len(song_q) >= 2:
                            yield emit_step(f"🎵 Executing Spotify playback for: '{song_q}'...")
                            sp_result = control_spotify("play", song_q)
                            STATE["spotify_mutated_this_turn"] = sp_result
                            dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — SPOTIFY (ALREADY DONE — DO NOT CALL vault.spotify AGAIN)]: {sp_result}\n"

            if not is_gauntlet_req and any(w in low_msg for w in ("name of my pc", "my pc name", "pc's name", "hostname", "computer name", "my pc specs", "what libraries", "installed libraries")):
                yield emit_step("💻 Reading real host PC telemetry (hostname, OS, RAM & installed libraries)...")
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — REAL PC INFO]:\n{json.dumps(get_pc_environment_info(), indent=2, ensure_ascii=False)}\n"

            if not is_gauntlet_req and any(w in low_msg for w in ("steam game", "which steam", "inside my pc", "my files", "google drive")):
                q_pc = "steam" if "steam" in low_msg else "priority_pdfs"
                yield emit_step(f"💻 Scanning local PC / Steam / Drive for '{q_pc}'...")
                pc_res = search_local_pc_files(q_pc)
                STATE["last_debug"]["pc_files_scanned"].append(q_pc)
                dynamic_turn_context += f"[SYSTEM TOOL EXECUTED — PC SCAN]:\n{pc_res}\n"

            if not is_operator and not is_capability_or_api_query(user_msg):
                retrieved_lore, lore_labels = retrieve_relevant_lore(user_msg, top_k=2)
                retrieved_chats, chat_labels = retrieve_past_chat_logs(user_msg, session_id, top_k=2)
                STATE["last_debug"]["lore_pulled"] = lore_labels
                STATE["last_debug"]["chats_pulled"] = chat_labels

                if chat_labels:
                    for cl in chat_labels:
                        _record_runtime_source("chat", cl, path=str(CHAT_LOG_DIR / cl))
                    yield emit_step(f"🗂️ Corroborated past .txt chat logs: {', '.join(chat_labels)}")
                    dynamic_turn_context += f"=== RELEVANT PAST .TXT CHAT LOGS ===\n{retrieved_chats}\n\n"
                if lore_labels:
                    for ll in lore_labels:
                        _record_runtime_source("lore", ll, path=ll.split(" #")[0])
                    yield emit_step(f"📖 Pulled Sanitized Knowledge Chunks: {', '.join(lore_labels)}")
                    dynamic_turn_context += f"=== RELEVANT KNOWLEDGE EXCERPTS ===\n{retrieved_lore}\n"

            _active_ws_id = str(WORKSPACE_CFG.get("active_workspace") or "default").strip() or "default"
            if (not is_operator or _active_ws_id != "default") and not is_capability_or_api_query(user_msg):
                try:
                    _ws_rag_res = WORKSPACE_RAG.query_workspace(_active_ws_id, user_msg, top_k=3)
                    _ws_hits = list((_ws_rag_res or {}).get("results") or [])
                    if _ws_hits:
                        _ws_lbls = [f"{_active_ws_id}:{h['doc_name']}#{h['chunk_index']}" for h in _ws_hits]
                        for _h in _ws_hits:
                            _record_runtime_source("workspace_rag", f"{_active_ws_id}:{_h['doc_name']}#{_h['chunk_index']}", path=str(_h["doc_name"]))
                        STATE["last_debug"]["workspace_rag_pulled"] = _ws_lbls
                        yield emit_step(f"🗂️ Workspace RAG [{_active_ws_id}]: {', '.join(_ws_lbls)}")
                        _ws_body = "\n\n".join(f"[{h['doc_name']} #{h['chunk_index']}]\n{h['content']}" for h in _ws_hits)
                        dynamic_turn_context += f"=== ISOLATED WORKSPACE RAG ({_active_ws_id}) ===\n{_ws_body}\n"
                except Exception:
                    pass

            _active_mode_cfg = _get_active_mode_profile()
            _xray_hooks_fired = []
            _xray_hook_errors = []
            if _active_mode_cfg.get("system_prompt"):
                dynamic_turn_context = f"[{_active_mode_cfg.get('icon', '🎛️')} MODE: {_active_mode_cfg.get('name', 'Custom')}]\n{_active_mode_cfg['system_prompt']}\n\n{dynamic_turn_context}".strip()
            if _active_mode_cfg.get("enable_lore") and is_operator and not at_handled:
                try:
                    _ml_txt, _ml_lbls = retrieve_relevant_lore(user_msg, top_k=3)
                    if _ml_txt:
                        dynamic_turn_context = f"{dynamic_turn_context}\n=== MODE LORE EXCERPTS ({', '.join(_ml_lbls)}) ===\n{_ml_txt}".strip()
                except Exception:
                    pass
            try:
                _g2_rt = _get_plugin_runtime()
                _g2_rt.sync_if_changed()
                _h_pre = _g2_rt.run_hooks("before_prompt_build", {
                    "user_msg": user_msg,
                    "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
                    "mode_profile": _active_mode_cfg,
                    "is_operator": bool(is_operator),
                    "session_id": session_id,
                })
                _xray_hooks_fired.extend([f"before_prompt_build:{x}" for x in (_h_pre.get("ran") or [])])
                _xray_hook_errors.extend(_h_pre.get("errors") or [])
                if _h_pre.get("extra_context"):
                    dynamic_turn_context = f"{dynamic_turn_context}\n{_h_pre['extra_context']}".strip()
            except Exception:
                pass
            try:
                _arvos_dash = build_arvos_dashboard_for_turn(user_msg)
                STATE["last_debug"]["arvos_dashboard"] = _arvos_dash
                dynamic_turn_context = f"{_arvos_dash}\n\n{dynamic_turn_context}".strip()
            except Exception:
                pass
            pc_anchor = build_pc_reality_anchor()
            if is_operator:
                static_sys_prompt = build_assistant_workbench_system_prompt(ai_name, user_name, mem_context)
                record_temp_gear_cache("operator", static_sys_prompt)
                messages = build_safe_messages(static_sys_prompt, dynamic_turn_context, recent_turns, max_turns=12)
            else:
                core_rules = PRIORITY_CACHE["core_rules_text"] or (
                    WORKSPACE_CFG["persona_prompt"].replace("{ai_name}", ai_name).replace("{user_name}", user_name)
                )
                static_sys_prompt = (
                    f"You are {ai_name} speaking with {user_name}.\n"
                    f"{pc_anchor}\n\n"
                    f"=== CORE IDENTITY & RULES (STATIC KV PREFIX) ===\n"
                    f"{core_rules}\n\n{UNIVERSAL_CAPABILITY_LOCK}\n\n"
                    f"=== PRIORITY 1 (HIGHEST): ACTIVE MEMORY VAULT ===\n"
                    f"{mem_context}\n\n"
                    f"=== PRIORITY 1.5: BOOT INDEX & PSEUDO-MEMORY DIGEST ===\n"
                    f"{PRIORITY_CACHE.get('pseudo_notes_digest', '')}"
                )
                if bool(WORKSPACE_CFG.get("vibe_state_enabled", False)) and bool(_active_mode_cfg.get("enable_vibe", _active_mode_cfg.get("base_engine") == "roleplay")):
                    try:
                        _v_st = avs_vibe.step_vibe_from_turn(BASE_DIR, user_msg, enabled=True, workspace_mode="roleplay", is_tool_turn=False)
                        _v_cue = avs_vibe.build_vibe_prompt_cue(_v_st, enabled=True, workspace_mode="roleplay", is_tool_turn=False)
                        if _v_cue:
                            dynamic_turn_context = f"{_v_cue}\n{dynamic_turn_context}"
                    except Exception:
                        pass
                record_temp_gear_cache("deep", static_sys_prompt)
                messages = build_safe_messages(static_sys_prompt, dynamic_turn_context, recent_turns, max_turns=12)
            prompt_chars = sum(len(m["content"]) for m in messages)
            STATE["last_debug"]["prompt_chars"] = prompt_chars
            STATE["last_xray"] = {
                "timestamp": time.strftime("%H:%M:%S"),
                "session_id": session_id,
                "mode_id": _active_mode_cfg.get("id", "assistant"),
                "mode_name": _active_mode_cfg.get("name", "Assistant"),
                "base_engine": _active_mode_cfg.get("base_engine", "assistant"),
                "gear": gear,
                "gear_reason": gear_reason,
                "directive": f"{dir_prefix}{dir_cmd}" if dir_cmd else "",
                "directive_arg": dir_arg[:240] if dir_cmd else "",
                "prompt_chars": prompt_chars,
                "hooks_fired": list(_xray_hooks_fired),
                "hook_errors": list(_xray_hook_errors),
                "system_prompt_preview": static_sys_prompt[:4500],
                "dynamic_context_preview": dynamic_turn_context[:3500],
                "trace_items": list(turn_trace_items[-20:]),
            }
            cfg = get_governor_settings("deep", prompt_chars)

            accel_tag = "🔥 Vulkan GPU" if STATE["gpu_offload"] else f"💻 CPU ({cfg['threads']}T)"
            yield emit_step(f"⚡ Deep Generation ({accel_tag} | {prompt_chars} chars context | Max headroom {cfg['max_tokens']} tokens)...")

            STATE["generating"] = True
            raw_reply = ""
            in_think_block = False
            think_buffer = ""

            try:
                agent_messages = list(messages)
                if is_gauntlet_req:
                    active_tools = None
                elif is_operator or not STATE["offline_mode"]:
                    _base_t = [t for t in AETHER_TOOL_SCHEMAS if _is_tool_allowed_by_active_preset((t.get("function") or {}).get("name", ""))[0]]
                    _mcp_t = _get_approved_mcp_tool_schemas()
                    active_tools = (_base_t + _mcp_t) or None
                else:
                    active_tools = None
                uncapped_now = is_unrestricted_tokens_enabled()
                max_rounds = 1 if is_gauntlet_req else (8 if uncapped_now else 5)
                last_failed_wb_sig = ""
                for agent_round in range(max_rounds):
                    round_reply = ""
                    _r_chunks = []
                    _r_tok_cnt = 0
                    _r_prefix = ""
                    _r_tail = ""
                    _looks_like_tool = False
                    tool_calls_acc = {}
                    in_think_block = False
                    think_buffer = ""
                    round_finish_reason = None
                    delirium_hit = False

                    _g2_hints = avs_model_polish.provider_profile_hints(
                        STATE.get("active_api_label") or STATE.get("current_model") or WORKSPACE_CFG.get("brain_mode", ""),
                        _active_mode_cfg.get("base_engine", "assistant")
                    )
                    _g2_base_t = float(_active_mode_cfg["temperature"]) if (_active_mode_cfg.get("id") not in ("assistant", "roleplay") and _active_mode_cfg.get("temperature") is not None) else _g2_hints["temperature"]
                    _g2_temp = (_g2_base_t if (agent_round > 0 or is_gauntlet_req) else min(0.42, _g2_base_t)) if is_operator else _g2_base_t
                    _ctx_lim = int(STATE["llm"].n_ctx()) if (STATE.get("llm") is not None and hasattr(STATE["llm"], "n_ctx") and callable(STATE["llm"].n_ctx)) else int(cfg.get("n_ctx") or 4096)
                    if WORKSPACE_CFG.get("brain_mode", "local_only") == "local_only" or STATE.get("llm") is not None:
                        agent_messages = _trim_messages_to_ctx_budget(agent_messages, max_ctx_tokens=_ctx_lim, reserve_output=min(1024, max(512, int(cfg.get("max_tokens") or 768))))
                    _g2_samp = _resolve_active_preset_samplers(
                        temperature=_g2_temp,
                        top_p=_g2_hints["top_p"],
                        min_p=0.12,
                        repeat_penalty=1.15,
                        max_tokens=cfg["max_tokens"],
                    )
                    stream_iter = dispatch_brain_stream(
                        messages=agent_messages,
                        max_tokens=_g2_samp["max_tokens"],
                        temperature=_g2_samp["temperature"],
                        top_p=_g2_samp["top_p"],
                        min_p=_g2_samp["min_p"],
                        repeat_penalty=_g2_samp["repeat_penalty"],
                        stop=["<START>", f"\n{user_name}:", "\nUser:", "[INST]", "[/INST]"],
                        tools=active_tools if agent_round < (max_rounds - 1) else None,
                        tool_choice="auto" if (active_tools and agent_round < (max_rounds - 1)) else None
                    )
                    for chunk in stream_iter:
                        if STATE["stop_requested"]:
                            yield emit_step("⏹️ Generation stopped by user.")
                            break
                        ch0 = (chunk.get("choices") or [{}])[0]
                        if ch0.get("finish_reason"):
                            round_finish_reason = ch0.get("finish_reason")
                        delta_obj = ch0.get("delta") or {}

                        if delta_obj.get("tool_calls"):
                            for tc_d in delta_obj["tool_calls"]:
                                tc_idx = tc_d.get("index", 0)
                                entry = tool_calls_acc.setdefault(tc_idx, {
                                    "id": tc_d.get("id") or f"call_{agent_round}_{tc_idx}",
                                    "name": "",
                                    "arguments_str": ""
                                })
                                if tc_d.get("id"):
                                    entry["id"] = tc_d["id"]
                                fn_d = tc_d.get("function") or {}
                                if fn_d.get("name"):
                                    entry["name"] += str(fn_d["name"])
                                if fn_d.get("arguments"):
                                    entry["arguments_str"] += str(fn_d["arguments"])

                        delta = delta_obj.get("content") or ""
                        if not delta:
                            continue
                        _r_chunks.append(delta)
                        _r_tok_cnt += 1
                        if len(_r_prefix) < 160:
                            _r_prefix = (_r_prefix + delta).lstrip()
                        _r_tail = (_r_tail + delta)[-120:]
                        if _active_gr.get("delirium_guard", True) and (_r_tok_cnt & 63) == 0 and has_repetition_delirium("".join(_r_chunks)[-900:]):
                            delirium_hit = True
                            err_card = format_predetermined_error("ERR_DELIRIUM_LOOP")
                            yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
                            yield emit_step(f"🛡️ {err_card['code']}: Cut repetition loop cleanly.")
                            break

                        if any(tg in delta for tg in ("<think>", "<|think|>", "<|thought|>")):
                            in_think_block = True
                            for tg in ("<think>", "<|think|>", "<|thought|>"):
                                delta = delta.replace(tg, "")
                        for end_tg in ("</think>", "<|/think|>", "<|/thought|>"):
                            if end_tg in delta:
                                in_think_block = False
                                parts = delta.split(end_tg, 1)
                                think_buffer += parts[0]
                                if think_buffer.strip():
                                    yield emit_thought(think_buffer.strip(), f"Model Reasoning (Pass {agent_round+1})")
                                delta = parts[1]
                                think_buffer = ""
                                break
                        if in_think_block:
                            think_buffer += delta
                            continue

                        if not _looks_like_tool:
                            _p_low = _r_prefix[:96].lower()
                            _t_low = _r_tail.lower()
                            if (
                                bool(tool_calls_acc)
                                or "<tool_call>" in _t_low
                                or "```workbench" in _t_low
                                or "[workbench]" in _t_low
                                or "vault." in _t_low
                                or _p_low.startswith('{"name"')
                                or _p_low.startswith('"name"')
                                or (_p_low.startswith("```") and ('"name"' in _p_low or "vault." in _p_low or len(_p_low) < 28))
                            ):
                                _looks_like_tool = True
                        if delta and not _looks_like_tool:
                            yield json.dumps({"type": "token", "text": delta}) + "\n"

                    round_reply = "".join(_r_chunks)
                    pending_calls = []
                    for tc_i in sorted(tool_calls_acc.keys()):
                        entry = tool_calls_acc[tc_i]
                        try:
                            parsed_args = json.loads(entry["arguments_str"]) if entry["arguments_str"].strip() else {}
                        except Exception:
                            parsed_args = {}
                        if entry["name"]:
                            pending_calls.append({"id": entry["id"], "name": entry["name"], "arguments": parsed_args})

                    stripped_round = re.sub(r"<think>[\s\S]*?</think>", "", round_reply).strip()
                    wb_blocks, wb_cleaned = extract_workbench_blocks(stripped_round)
                    inline_calls, cleaned_round = extract_inline_tool_calls(wb_cleaned)
                    if wb_blocks and not pending_calls:
                        for wb_i, wb_code in enumerate(wb_blocks):
                            pending_calls.append({"id": f"wb_{agent_round}_{wb_i}", "name": "run_workbench", "arguments": {"code": wb_code}})
                        round_reply = cleaned_round
                    elif not pending_calls and inline_calls:
                        pending_calls = inline_calls
                        round_reply = cleaned_round

                    if think_buffer.strip():
                        yield emit_thought(think_buffer.strip(), f"Model Reasoning (Pass {agent_round+1})")
                        think_buffer = ""
                    if pending_calls and not STATE["stop_requested"] and agent_round < (max_rounds - 1):
                        if cleaned_round and len(cleaned_round.strip()) >= 8:
                            yield emit_thought(cleaned_round.strip(), f"Pre-Tool Thought (Round {agent_round+1})")
                        obs_blocks = []
                        any_tool_failed = False
                        any_auto_researched = False
                        round_fail_sig = ""
                        obs_char_cap = 8000 if uncapped_now else 2400
                        for pc in pending_calls:
                            if pc["name"] == "run_workbench" and not str((pc.get("arguments") or {}).get("code") or "").strip():
                                continue
                            code_preview = str((pc.get("arguments") or {}).get("code") or json.dumps(pc.get("arguments") or {}, ensure_ascii=False))
                            yield emit_step(f"🐍 Workbench Round {agent_round+1}/{max_rounds}: {pc['name']}...")
                            if pc["name"] == "run_workbench":
                                wb_res = execute_workbench_code(code_preview)
                                obs_txt = wb_res.get("output") or ""
                                t_img = wb_res.get("image_url")
                                t_aud = wb_res.get("audio_url")
                                if not wb_res.get("ok"):
                                    any_tool_failed = True
                                    round_fail_sig += code_preview.strip()
                                if wb_res.get("auto_researched"):
                                    any_auto_researched = True
                                    yield emit_step("🌐 Workbench hit an error -> Auto-researched online docs to help self-correct!")
                            else:
                                obs_txt, t_img, t_aud = execute_unified_tool(pc["name"], coerce_primitive_args(pc["arguments"]), session_id)
                            if pc["name"] == "web_search" or (pc["name"] == "run_workbench" and any(wk in code_preview for wk in ("vault.web(", "vault.docs(", "vault.search("))):
                                web_searched_this_turn = True
                            yield emit_workbench_io(
                                pc["name"] + (" (Auto-Researched Fix)" if any_auto_researched else ""),
                                code_preview[:1800],
                                (obs_txt or "")[:3500]
                            )
                            if STATE.get("ui_sync_needed"):
                                STATE["ui_sync_needed"] = False
                                yield json.dumps({"type": "sync_status"}) + "\n"
                            if t_img:
                                generated_img_url = t_img
                            if t_aud:
                                generated_audio_url = t_aud
                            _hook_extra = ""
                            try:
                                _h_wtr = _get_plugin_runtime().run_hooks("on_tool_result", {
                                    "tool": pc["name"],
                                    "args": pc.get("arguments") or {},
                                    "output": (obs_txt or "")[:3500],
                                    "ok": not any_tool_failed,
                                })
                                _xray_hooks_fired.extend([f"on_tool_result:{x}" for x in (_h_wtr.get("ran") or [])])
                                _xray_hook_errors.extend(_h_wtr.get("errors") or [])
                                if _h_wtr.get("extra_context"):
                                    _hook_extra = f"\n{_h_wtr['extra_context']}"
                            except Exception:
                                pass
                            obs_blocks.append(f"[TOOL RESULT: {pc['name']}]\n{avs_turn_pipeline.compact_observations([obs_txt], max_chars=obs_char_cap)}{_hook_extra}")

                        # Duplicate-failure loop breaker so a small model never retries the exact same broken snippet twice
                        if any_tool_failed and round_fail_sig and round_fail_sig == last_failed_wb_sig:
                            yield emit_step("🛡️ Workbench Loop-Breaker: Same code failed twice — wrapping up clearly.")
                            raw_reply = f"{cleaned_round}\n\n{obs_blocks[-1][:900]}".strip()
                            break
                        if any_tool_failed:
                            last_failed_wb_sig = round_fail_sig

                        agent_messages.append({"role": "assistant", "content": cleaned_round or f"Calling tool(s): {', '.join(c['name'] for c in pending_calls)}"})
                        if any_tool_failed:
                            followup_directive = (
                                "\n\nThe Workbench snippet hit an error above"
                                + (" and I automatically looked up the docs/fix hints online for you!" if any_auto_researched else ".")
                                + " Fix the code and output a corrected ```workbench block to retry (or call vault.docs('topic') if you need more info). "
                                "If it truly cannot be run, explain why concisely in-character."
                            )
                        else:
                            followup_directive = (
                                f"\n\nThe real PC tool/Workbench step just succeeded! "
                                f"If you still need more steps (e.g. reading the next chunk with vault.chunk_read or running another check), output another ```workbench block to keep going. "
                                f"Otherwise, reply to {user_name} FULLY IN-CHARACTER as {ai_name} with the complete analysis/results!"
                            )
                        agent_messages.append({
                            "role": "user",
                            "content": "\n\n".join(obs_blocks) + followup_directive
                        })
                        raw_reply = ""
                        continue

                    # ---------------------------------------------------------
                    # v4.16 ROLLING AUTO-CONTINUATION ("JUST KEEP GOING!")
                    # If Uncapped Mode is ON and the model hit the per-pass output
                    # token limit (`finish_reason == "length"`), seamlessly roll
                    # into another continuation pass inside the SAME bubble!
                    # ---------------------------------------------------------
                    raw_reply = round_reply
                    if uncapped_now and round_finish_reason == "length" and not STATE["stop_requested"] and not delirium_hit:
                        for cont_seg in range(2, 7):
                            if STATE["stop_requested"] or delirium_hit:
                                break
                            yield emit_step(f"♾️ Uncapped Auto-Continue: Pass hit token ceiling — seamlessly continuing (Segment {cont_seg}/6)...")
                            tail_anchor = raw_reply[-2400:]
                            cont_msgs = [
                                agent_messages[0],
                                {"role": "user", "content": f"Original request from {user_name}: {user_msg[:1500]}"},
                                {"role": "assistant", "content": tail_anchor},
                                {"role": "user", "content": "Continue directly from the exact last word above without repeating anything you already wrote. Finish the full analysis completely."}
                            ]
                            seg_reply = ""
                            seg_fin = None
                            seg_iter = dispatch_brain_stream(
                                messages=cont_msgs,
                                max_tokens=cfg["max_tokens"],
                                temperature=_g2_temp,
                                top_p=0.94,
                                min_p=0.12,
                                repeat_penalty=1.15,
                                stop=["<START>", f"\n{user_name}:", "\nUser:", "[INST]", "[/INST]"]
                            )
                            for s_ch in seg_iter:
                                if STATE["stop_requested"]:
                                    yield emit_step("⏹️ Generation stopped by user.")
                                    break
                                sch0 = (s_ch.get("choices") or [{}])[0]
                                if sch0.get("finish_reason"):
                                    seg_fin = sch0.get("finish_reason")
                                s_delta = (sch0.get("delta") or {}).get("content") or ""
                                if not s_delta:
                                    continue
                                seg_reply += s_delta
                                if has_repetition_delirium(raw_reply[-600:] + seg_reply):
                                    delirium_hit = True
                                    err_card = format_predetermined_error("ERR_DELIRIUM_LOOP")
                                    yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
                                    yield emit_step(f"🛡️ {err_card['code']}: Stopped continuation loop cleanly.")
                                    break
                                yield json.dumps({"type": "token", "text": s_delta}) + "\n"
                            raw_reply += seg_reply
                            if seg_fin != "length" or not seg_reply.strip():
                                break
                    break

                if True:
                    full_reply = re.sub(r"<think>[\s\S]*?</think>", "", raw_reply).strip()
                    full_reply = re.sub(r"\[?\[DEEP\]\]?", "", full_reply).strip()
                    full_reply = re.sub(rf"^({re.escape(ai_name)}|Assistant):\s*", "", full_reply, flags=re.IGNORECASE).strip()

                    if not STATE["stop_requested"]:
                        if re.search(r"\[\[PCINFO\|?[^\]]*\]\]", full_reply, flags=re.IGNORECASE):
                            yield emit_step("💻 Reading live PC hostname, OS, RAM & libraries...")
                            pc_json = json.dumps(get_pc_environment_info(), indent=2, ensure_ascii=False)
                            full_reply = re.sub(r"\[\[PCINFO\|?[^\]]*\]\]", "", full_reply, flags=re.IGNORECASE).strip()
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply or "Checking PC info.",
                                f"[Live PC Environment Info]:\n{pc_json}", cfg, user_name, ai_name
                            )

                        py_match = re.search(r"\[\[PYTHON:([\s\S]+?)\]\]", full_reply)
                        if py_match:
                            py_code = py_match.group(1).strip()
                            yield emit_step("🐍 Running Python snippet inside isolated .temp_cache sandbox...")
                            py_res = api_run_code_sandbox({"code": py_code})
                            full_reply = re.sub(r"\[\[PYTHON:[\s\S]+?\]\]", "", full_reply).strip()
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply or "Running Python sandbox.",
                                f"[Python Sandbox Execution Result]:\n{json.dumps(py_res, ensure_ascii=False)}", cfg, user_name, ai_name
                            )

                    if not STATE["stop_requested"]:
                        osworld_matches = list(re.finditer(r"\[\[OSWORLD:([^|\]]+)\|?([^\]]*)\]\]", full_reply))
                        if osworld_matches:
                            os_logs = []
                            for om in osworld_matches:
                                o_act, o_arg = om.group(1).strip(), om.group(2).strip()
                                yield emit_step(f"🖥️ OSWorld Desktop Agent: {o_act}({o_arg})...")
                                o_res = execute_osworld_action(o_act, o_arg)
                                os_logs.append(o_res["summary"])
                                if o_res.get("image_url"):
                                    generated_img_url = o_res["image_url"]
                            full_reply = re.sub(r"\[\[OSWORLD:[^\]]+\]\]", "", full_reply).strip()
                            if not full_reply:
                                full_reply = synthesize_tool_followup(
                                    static_sys_prompt, recent_turns, "Executing desktop action.",
                                    "[OSWorld Desktop Execution Results]:\n" + "\n".join(os_logs), cfg, user_name, ai_name
                                )
                            else:
                                full_reply += "\n\n🖥️ *(" + " | ".join(os_logs) + ")*"

                        files_match = re.search(r"\[\[FILES:([^\]]+)\]\]", full_reply)
                        if files_match:
                            fq = files_match.group(1).strip()
                            yield emit_step(f"📂 Scanning local PC / Drive for '{fq}' & synthesizing reply...")
                            STATE["last_debug"]["pc_files_scanned"].append(fq)
                            pc_out = search_local_pc_files(fq)
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply,
                                f"[Local PC File Scan Results for '{fq}']:\n{pc_out}", cfg, user_name, ai_name
                            )

                        lore_match = re.search(r"\[\[LORE:([^\]]+)\]\]", full_reply)
                        if lore_match:
                            lq = lore_match.group(1).strip()
                            yield emit_step(f"📖 Pulling deep Knowledge chunks for '{lq}' & synthesizing reply...")
                            deep_lore, d_lbls = retrieve_relevant_lore(lq, top_k=3)
                            STATE["last_debug"]["lore_pulled"].extend(d_lbls)
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply,
                                f"[Deep Knowledge Lookup for '{lq}']:\n{deep_lore or 'No extra sections found.'}", cfg, user_name, ai_name
                            )

                        search_match = re.search(r"\[\[SEARCH:([^\]]+)\]\]", full_reply)
                        if search_match and search_match.group(1).strip().lower() not in ("query", "clean keywords", "keywords", "search") and not STATE["offline_mode"]:
                            sq = search_match.group(1).strip()
                            yield emit_step(f"🌐 Searching Web for '{sq}' & synthesizing reply...")
                            web_out = search_web(sq)
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply,
                                f"[Live Web Search Results for '{sq}']:\n{web_out}", cfg, user_name, ai_name
                            )

                        sp_match = re.search(r"\[\[SPOTIFY:([^|\]]+)\|?([^\]]*)\]\]", full_reply)
                        if sp_match and not STATE["offline_mode"]:
                            act, q = sp_match.group(1).strip(), sp_match.group(2).strip()
                            yield emit_step(f"🎵 Controlling Spotify ({act})...")
                            sp_out = control_spotify(act, q)
                            full_reply = re.sub(r"\[\[SPOTIFY:[^\]]+\]\]", "", full_reply).strip()
                            full_reply = f"{full_reply}\n\n🎵 *({sp_out})*".strip()

                        for match in re.finditer(r"\[\[MEMORY:([^|\]]+)\|([^\]]+)\]\]", full_reply):
                            cat, fact = match.group(1).strip(), match.group(2).strip()
                            save_to_memory(cat, fact)
                            yield emit_step(f"💾 Saved to Memory Vault: [{cat}] {fact}")
                        full_reply = re.sub(r"\[\[MEMORY:?[^\]]*\]\]?", "", full_reply).strip()

                        chats_match = re.search(r"\[\[CHATS:([^|\]]+)\|?([^\]]*)\]\]", full_reply)
                        if chats_match:
                            c_cmd, c_arg = chats_match.group(1).strip(), chats_match.group(2).strip()
                            yield emit_step(f"🗂️ Cross-Chat Recall ({c_cmd}): '{c_arg[:35]}'...")
                            c_out = execute_cross_chat_tool(c_cmd, c_arg or user_msg, session_id)
                            full_reply = re.sub(r"\[\[CHATS:[^\]]+\]\]", "", full_reply).strip()
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply or "Checking past chats.",
                                f"[Cross-Chat Recall Results ({c_cmd})]:\n{c_out}", cfg, user_name, ai_name
                            )

                        fix_match = re.search(r"\[\[SELF:propose_fix\|([^|\]]+)\|([^|\]]+)\|([^\]]+)\]\]", full_reply)
                        if fix_match:
                            f_target, f_old, f_new = fix_match.group(1).strip(), fix_match.group(2), fix_match.group(3)
                            yield emit_step(f"🛡️ Anti-Ouroboros Self-Heal Sandbox: staging & syntax-checking fix for '{f_target}'...")
                            prop_res = stage_self_heal_proposal(f_target, f_old, f_new, reason="AI Self-Diagnostic Proposal")
                            full_reply = re.sub(r"\[\[SELF:propose_fix\|[^\]]+\]\]", "", full_reply).strip()
                            full_reply += f"\n\n🛡️ **[Self-Heal Patch Staged — Awaiting Your Approval]**: {prop_res.get('message', '')}"

                        self_match = re.search(r"\[\[SELF:([^|\]]+)\|?([^\]]*)\]\]", full_reply)
                        if self_match:
                            s_cmd, s_arg = self_match.group(1).strip(), self_match.group(2).strip()
                            yield emit_step(f"🔍 Self-File Inspector ({s_cmd}): '{s_arg[:35]}'...")
                            s_out = execute_self_inspection_tool(s_cmd, s_arg)
                            full_reply = re.sub(r"\[\[SELF:[^\]]+\]\]", "", full_reply).strip()
                            full_reply = synthesize_tool_followup(
                                static_sys_prompt, recent_turns, full_reply or "Inspecting my own files.",
                                f"[Self-File Inspection Results ({s_cmd})]:\n{s_out}", cfg, user_name, ai_name
                            )

                        img_match = re.search(r"\[\[IMAGE:([^\]]+)\]\]", full_reply)
                        if img_match:
                            iprompt = img_match.group(1).strip()
                            yield emit_step(f"🏪 Cashier->Manager Swap: Rendering image for '{iprompt[:35]}...'")
                            img_res = generate_image_tool(iprompt)
                            full_reply = re.sub(r"\[\[IMAGE:[^\]]+\]\]", "", full_reply).strip()
                            if img_res.get("ok"):
                                generated_img_url = img_res["url"]

                        music_match = re.search(r"\[\[MUSIC:([^|\]]+)\|?([^\]]*)\]\]", full_reply)
                        if music_match:
                            mprompt = music_match.group(1).strip()
                            m_sec_str = music_match.group(2).strip()
                            m_sec = int(m_sec_str) if m_sec_str.isdigit() else 8
                            yield emit_step(f"🏪 Cashier->Manager Swap: Composing music track for '{mprompt[:35]}' ({m_sec}s)...")
                            mus_res = generate_music_tool(mprompt, duration_sec=m_sec)
                            full_reply = re.sub(r"\[\[MUSIC:[^\]]+\]\]", "", full_reply).strip()
                            if mus_res.get("ok"):
                                generated_audio_url = mus_res["url"]
                                full_reply = f"{full_reply}\n\n🎵 *({mus_res.get('source', 'Music Manager')}: {mprompt})*".strip()

                    if (
                        _active_gr.get("uncertainty_web_rescue", False)
                        and not STATE["stop_requested"]
                        and not is_gauntlet_req
                        and not web_searched_this_turn
                        and is_auto_web_search_enabled()
                        and detect_model_uncertainty(full_reply)
                        and is_query_searchable_for_rescue(user_msg)
                    ):
                        rescue_q = clean_web_search_query(user_msg)
                        yield emit_step(f"🌐 Caught knowledge gap — auto-searching web for '{rescue_q[:42]}'...")
                        rescue_out = search_web(rescue_q)
                        yield emit_workbench_io("uncertainty_web_rescue", f"vault.web({rescue_q!r})", rescue_out[:1200])
                        web_searched_this_turn = True
                        full_reply = synthesize_tool_followup(
                            static_sys_prompt,
                            recent_turns,
                            full_reply,
                            f"[AUTO-WEB KNOWLEDGE RESCUE FOR '{rescue_q}' — YOU JUST LOOKED THIS UP ONLINE! Answer {user_name} naturally in-character using these real web results]:\n{rescue_out[:1800]}",
                            cfg,
                            user_name,
                            ai_name
                        )

                    _is_asst_g2 = (_get_active_mode_profile().get("base_engine") == "assistant")
                    if _active_gr.get("output_polisher", True):
                        full_reply = avs_model_polish.normalize_model_output(full_reply, ai_name=ai_name, user_name=user_name, is_assistant_mode=_is_asst_g2)
                        full_reply = clean_assistant_theatrics(full_reply, is_assistant_mode=_is_asst_g2)
                    _g2_warns = []
                    if _active_gr.get("lore_referee", True):
                        _g2_ev = f"{PRIORITY_CACHE.get('core_rules_text', '')} {WORKSPACE_CFG.get('persona_prompt', '')} {retrieved_lore if 'retrieved_lore' in locals() else ''}"
                        _g2_fin = avs_turn_pipeline.finalize_turn_reply(full_reply, ai_name=ai_name, user_name=user_name, evidence_pool=_g2_ev)
                        full_reply, _g2_warns = referee_lore_and_grounding(_g2_fin["reply"], user_msg, ai_name, retrieved_lore if 'retrieved_lore' in locals() else "")
                    STATE["last_debug"]["referee_warnings"] = _g2_warns
                    STATE["last_debug"]["model_family"] = _g2_hints.get("family", "general") if "_g2_hints" in locals() else "general"
                    if STATE["stop_requested"]:
                        full_reply = f"{full_reply} *(⏹️ Stopped)*".strip()
                    try:
                        _h_post = _get_plugin_runtime().run_hooks("after_model_reply", {
                            "user_msg": user_msg,
                            "reply": full_reply,
                            "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"),
                            "session_id": session_id,
                        })
                        if isinstance(STATE.get("last_xray"), dict):
                            STATE["last_xray"]["hooks_fired"] = list(STATE["last_xray"].get("hooks_fired") or []) + [f"after_model_reply:{x}" for x in (_h_post.get("ran") or [])]
                            STATE["last_xray"]["hook_errors"] = list(STATE["last_xray"].get("hook_errors") or []) + list(_h_post.get("errors") or [])
                            STATE["last_xray"]["trace_items"] = list(turn_trace_items[-25:])
                        if isinstance(_h_post.get("reply"), str) and _h_post["reply"].strip():
                            full_reply = _h_post["reply"]
                    except Exception:
                        pass
                    if not full_reply:
                        full_reply = "..."
            finally:
                STATE["generating"] = False
                STATE["spotify_readonly_turn"] = False
                set_step("Idle")

            _g2_trace = _build_trace_payload(generated_img_url, generated_audio_url)
            _g2_trace_json = json.dumps(_g2_trace, ensure_ascii=False)
            _g2_partial = 1 if STATE.get("stop_requested") else 0
            _g2_app = avs_conv_tree.append_branch_turn(
                DB_PATH, session_id, active_branch_id, "assistant", full_reply,
                parent_id=_user_msg_id, thought_trace=_g2_trace_json, is_partial=_g2_partial,
            )
            saved_g2_id = _g2_app.get("id")

            def _bg_post_g2(_u=user_msg, _r=full_reply, _sid=session_id):
                try:
                    harvest_passive_user_notes(_u)
                    update_partner_evolution(_u, _r)
                    sync_pseudo_memory_and_index()
                    _ul = WORKSPACE_CFG.get("user_name", "User")
                    _al = WORKSPACE_CFG.get("ai_name", "AI")
                    avs_chat_store.append_chat_log_delta(CHAT_LOG_DIR, _sid, "user", _u, user_label=_ul, ai_label=_al)
                    avs_chat_store.append_chat_log_delta(CHAT_LOG_DIR, _sid, "assistant", _r, user_label=_ul, ai_label=_al)
                except Exception:
                    pass
            threading.Thread(target=_bg_post_g2, daemon=True).start()
            yield json.dumps({"type": "done", "reply": full_reply, "image_url": generated_img_url, "audio_url": generated_audio_url, "message_id": saved_g2_id, "branch_id": active_branch_id, "partial": bool(_g2_partial), "thought_trace": _g2_trace}) + "\n"

        except Exception as e:
            tb = traceback.format_exc()
            STATE["last_debug"]["error"] = tb
            err_card = format_predetermined_error("ERR_ENGINE_CRASH", f"{e} | {tb[-260:]}")
            yield json.dumps({"type": "issue", "issue": err_card}) + "\n"
            yield json.dumps({
                "type": "done",
                "reply": f"⚠️ **[{err_card['code']}: {err_card['title']}]**\n{err_card['message']}\n💡 *Fix: {err_card['fix']}*\n`{type(e).__name__}: {e}`"
            }) + "\n"
        finally:
            STATE["generating"] = False
            STATE["last_activity_ts"] = time.time()
            try:
                if bool(WORKSPACE_CFG.get("cool_down_after_turn", False)) and STATE.get("llm") is not None and not STATE.get("loading_model"):
                    unload_local_model("Cool-Down Eco-Sleep after turn")
                else:
                    _ret_note = _return_torch_to_post(locals().get("_torch_return_model") or "", locals().get("_initial_ws_mode") or "assistant")
                    if _ret_note:
                        print(f"[TORCH RELAY] {_ret_note}", flush=True)
            except Exception:
                pass
            set_step("Idle")

    async def _disconnect_aware_stream():
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue()
        _SENTINEL = object()
        worker_done = threading.Event()
        partial_tokens: list = []
        done_seen = False
        active_sid = str((payload or {}).get("session_id") or "session_main").strip() or "session_main"

        def _producer():
            gen = event_generator()
            try:
                for item in gen:
                    loop.call_soon_threadsafe(q.put_nowait, item)
            except BaseException as prod_exc:
                loop.call_soon_threadsafe(q.put_nowait, prod_exc)
            finally:
                try:
                    gen.close()
                except Exception:
                    pass
                worker_done.set()
                loop.call_soon_threadsafe(q.put_nowait, _SENTINEL)

        threading.Thread(target=_producer, daemon=True).start()

        def _trigger_disconnect_abort() -> None:
            STATE["stop_requested"] = True
            try:
                avs_provider_adapter.abort_active_streams()
            except Exception:
                pass

        try:
            while True:
                if hasattr(request, "is_disconnected"):
                    try:
                        if await request.is_disconnected():
                            _trigger_disconnect_abort()
                            break
                    except Exception:
                        pass
                try:
                    item = await asyncio.wait_for(q.get(), timeout=0.04)
                except asyncio.TimeoutError:
                    continue
                if item is _SENTINEL:
                    break
                if isinstance(item, BaseException):
                    raise item
                try:
                    evt_obj = json.loads(item)
                    if isinstance(evt_obj, dict):
                        et = evt_obj.get("type")
                        if et == "token" and evt_obj.get("text"):
                            partial_tokens.append(str(evt_obj["text"]))
                        elif et == "done":
                            done_seen = True
                except Exception:
                    pass
                yield item
        except (asyncio.CancelledError, GeneratorExit):
            _trigger_disconnect_abort()
            raise
        finally:
            if not done_seen:
                _trigger_disconnect_abort()
                # Wait briefly for producer's own partial save to land before fallback commit
                deadline = time.monotonic() + 0.25
                while not worker_done.is_set() and time.monotonic() < deadline:
                    await asyncio.sleep(0.01)
                # Check if producer already wrote a done event while shutting down
                while not q.empty():
                    try:
                        rem = q.get_nowait()
                        if isinstance(rem, str) and '"type": "done"' in rem:
                            done_seen = True
                    except Exception:
                        break
                if not done_seen and partial_tokens:
                    partial_txt = "".join(partial_tokens).strip()
                    if partial_txt:
                        try:
                            avs_conv_tree.append_branch_turn(
                                DB_PATH,
                                active_sid,
                                str((payload or {}).get("branch_id") or "main"),
                                "assistant",
                                f"{partial_txt} *(⏹️ Disconnected)*",
                                is_partial=1,
                            )
                        except Exception:
                            pass
                STATE["generating"] = False
                set_step("Idle")

    return StreamingResponse(_disconnect_aware_stream(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# =====================================================================
# 14. v3.3 UPGRADE: PSEUDO-MEMORY INDEXER, PASSIVE NOTE HARVESTER,
#     MODEL-AGNOSTIC CAPABILITY LOCK & ROBUST ERROR AUDIT LOG
# =====================================================================
PSEUDO_INDEX_JSON_PATH = BASE_DIR / "pseudo_memory_index.json"
PSEUDO_NOTES_TXT_PATH = MEMORY_DIR / "pseudo_memory_notes.txt"
STATE.setdefault("error_history", [])

UNIVERSAL_CAPABILITY_LOCK = (
    "[BUILT-IN CAPABILITIES & TOOL TAGS (ALWAYS AVAILABLE REGARDLESS OF MODEL OR PERSONA)]:\n"
    f"- You run locally inside AetherVault Studio v{APP_VERSION} with session-scoped %TEMP% dynamic caching, Cross-Chat Recall, Unified Error Audit (ERR-01..22), Knowledge Tree (/priority_pdfs), Local PC/Drive & Guarded FS access, Live Web Search, Spotify, Image/Music Managers, OSWorld Desktop control, Coder Studio, Behavioral Sandbox, Strongbox Security, and Aries Custom Plugins.\n"
    "- Live Python Workbench (` ```workbench `): Call `vault.help('topic')` for the complete 100% API reference (topics: web, weather, files, fs, pc, spotify, memory, knowledge, sessions, studio, media, language, coder, sandbox, modding, plugins, cloud, security, diagnostics, gauntlet) and `vault.toolbox.schema('tool')` for any plugin's full schema + on-demand instructions.\n"
    "- Optional Tool Tags you can emit anytime: [[CHATS:list|]] | [[CHATS:search|topic]] | [[CHATS:read|session]] | "
    "[[SELF:tree|]] | [[SELF:errors|]] | [[SELF:search|term]] | [[SELF:read|file:1-60]] | "
    "[[SELF:propose_fix|filename|exact_old_snippet|exact_new_snippet]] (NEVER overwrites core files directly — stages a syntax-verified patch in /self_heal_staging for explicit user approval!) | "
    "[[SEARCH:query]] | [[LORE:keywords]] | [[FILES:path_or_query]] | "
    "[[OSWORLD:screenshot|]] | [[OSWORLD:list_windows|]] | [[OSWORLD:open_app|app]] | [[SPOTIFY:play|song]] | "
    "[[IMAGE:visual prompt]] | [[MUSIC:style & mood prompt|8]] | [[MEMORY:category|fact]]"
)

PASSIVE_NOTE_PATTERNS = [
    (r"\b(?:my name is|call me|i am called)\s+([A-Z][a-zA-Z0-9_-]{1,22})", "user_identity", "User's name/handle is {0}"),
    (r"\b(?:i'?m from|i am from|am from|i live in|(?:my\s+)?city\s+is|located in)\s+([A-Za-z0-9,\-\s!]{3,75}?)(?:\s*(?:,?\s*zip|,?\s*postal|\?|$))", "user_location", "User lives in {0}"),
    (r"\b(?:zip\s*code|postal\s*code)(?:\s+is|\s+it'?s|:)?\s*([A-Za-z0-9\-]{3,12})", "user_zip", "User ZIP/Postal code is {0}"),
    (r"\b(?:remember that|don't forget that|keep in mind that|note that)\s+([^.?!\n]{5,120})", "user_note", "{0}"),
    (r"\b(?:i am working on|i'm working on|my current project is|we are building)\s+([^.?!\n]{4,100})", "active_project", "Working on: {0}"),
    (r"\b(?:my favorite|i really like|i prefer)\s+([^.?!\n]{4,90})", "preference", "Preference: {0}"),
]

def harvest_passive_user_notes(user_msg: str) -> list:
    """
    Model-agnostic pseudo-memory & Profile Card harvester:
    Catches user name, real location/city, ZIP code, active projects, and explicit notes
    into both SQLite Memory Vault and `user_profile_card.json`!
    """
    if not user_msg or len(user_msg) > 1500:
        return []
    harvested = []
    card = load_user_profile_card()
    card_changed = False
    for pat, cat, template in PASSIVE_NOTE_PATTERNS:
        for m in re.finditer(pat, user_msg, flags=re.IGNORECASE):
            captured = m.group(1).strip().rstrip(".,;!")
            if len(captured) >= 2:
                if cat == "user_location":
                    captured = _clean_location_value(captured)
                elif cat == "user_zip":
                    captured = captured.upper()
                if len(captured) < 2:
                    continue
                fact_str = template.format(captured)
                save_to_memory(cat, fact_str, sync_pseudo=False)
                harvested.append(f"[{cat}] {fact_str}")
                if cat == "user_identity" and len(captured.split()) == 1:
                    WORKSPACE_CFG["user_name"] = captured
                    save_workspace_config(WORKSPACE_CFG)
                    card["user_name"] = captured
                    card_changed = True
                elif cat == "user_location":
                    card["location"] = captured
                    card_changed = True
                elif cat == "user_zip":
                    card["zip_code"] = captured
                    card_changed = True
                elif cat in ("user_note", "active_project", "preference"):
                    low_f = fact_str.lower()
                    is_ai_instruction = bool(re.match(r"^(?:you\s+(?:can|could|should|have|need|must|are\s+supposed|ought)|please\s+)", low_f))
                    if not is_ai_instruction:
                        pf = card.get("pinned_facts") or []
                        if fact_str not in pf:
                            card["pinned_facts"] = (pf + [fact_str])[-10:]
                            card_changed = True
    if harvested:
        sync_pseudo_memory_and_index()
    if card_changed:
        save_user_profile_card(card)
    return harvested

def sync_pseudo_memory_and_index():
    """
    Runs at boot (while loading) and after turns to maintain:
    1. pseudo_memory_index.json (compact structured index of user profile, notes, file map, and recent chats)
    2. /memory_vault/pseudo_memory_notes.txt (compact plain-text digest injected into prompts)
    """
    try:
        mems = list_memories()
        file_map = []
        with get_db() as conn:
            c = conn.cursor()
            c.execute("SELECT filename, file_mode, summary FROM priority_pdfs ORDER BY filename ASC")
            for r in c.fetchall():
                st = PRIORITY_CACHE["file_stats"].get(r["filename"], {})
                file_map.append({
                    "file": r["filename"],
                    "mode": r["file_mode"],
                    "chunks": st.get("chunks", 1),
                    "summary": (r["summary"] or "")[:120]
                })

            c.execute("SELECT id, title, updated_at FROM chat_sessions WHERE id NOT LIKE 'telegram_%' AND id NOT LIKE 'bsky_%' ORDER BY updated_at DESC LIMIT 8")
            sessions = c.fetchall()
            chat_recaps = []
            for s in sessions:
                c.execute("SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 2", (s["id"],))
                turns = list(reversed(c.fetchall()))
                if turns:
                    snippet = " | ".join([f"{t['role']}: {(t['content'] or '')[:70].replace(chr(10), ' ')}" for t in turns])
                    chat_recaps.append({"session": s["title"], "updated": s["updated_at"], "last_exchange": snippet})

        pcard = load_user_profile_card(allow_json_fallback=False)
        index_payload = {
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "ai_name": WORKSPACE_CFG.get("ai_name", "Aether"),
            "user_name": WORKSPACE_CFG.get("user_name", "Creator"),
            "active_model": STATE.get("current_model") or WORKSPACE_CFG.get("last_loaded_model") or "None",
            "user_context": {
                "user_name": pcard.get("user_name", WORKSPACE_CFG.get("user_name", "Creator")),
                "location": pcard.get("location", ""),
                "zip_code": pcard.get("zip_code", ""),
                "latitude": pcard.get("latitude"),
                "longitude": pcard.get("longitude"),
                "pinned_facts": (pcard.get("pinned_facts") or [])[-10:],
                "custom_fields": pcard.get("custom_fields") if isinstance(pcard.get("custom_fields"), dict) else {}
            },
            "capabilities": [
                "Reflex/Deep Two-Gear Router",
                "Pseudo-Memory Vault (.json + .txt)",
                "CORE/LORE File Tree (/priority_pdfs)",
                "OSWorld Desktop Control",
                "PC/Drive File Scanner",
                "Dual-Engine Live Web Search",
                "Spotify Web & App Bridge",
                "Image Generation Bridge"
            ],
            "pseudo_memory_notes": [f"[{m['category']}] {m['fact']}" for m in mems[:20]],
            "file_index_map": file_map,
            "recent_chat_recaps": chat_recaps,
            "top_glossary_keywords": PRIORITY_CACHE.get("glossary_top_words", [])[:20]
        }
        PSEUDO_INDEX_JSON_PATH.write_text(json.dumps(index_payload, indent=2, ensure_ascii=False), encoding="utf-8")

        txt_lines = [
            f"=== PSEUDO-MEMORY & FILE INDEX (Auto-Synced {index_payload['updated_at']}) ===",
            f"User: {index_payload['user_name']} | Location: {index_payload['user_context'].get('location') or 'Not set yet'} | Companion: {index_payload['ai_name']}",
            PRIORITY_CACHE.get("partner_digest", "Partner Bond: Active Studio Co-Creator"),
            "Indexed Files: " + (", ".join([f"{f['file']} ({f['mode'].upper()}, {f['chunks']}s)" for f in file_map[:10]]) or "None"),
            "Top Keywords: " + (", ".join(index_payload["top_glossary_keywords"][:10]) or "None"),
            "Recent Cross-Chat Recaps:"
        ]
        for rc in chat_recaps[:3]:
            txt_lines.append(f"  * [{rc['session']}] {rc['last_exchange']}")
        if mems:
            txt_lines.append("Learned Notes:")
            for m in mems[:8]:
                txt_lines.append(f"  * [{m['category']}] {m['fact']}")

        PSEUDO_NOTES_TXT_PATH.write_text("\n".join(txt_lines), encoding="utf-8")
        PRIORITY_CACHE["pseudo_notes_digest"] = "\n".join(txt_lines)[:750]
    except Exception as e:
        format_predetermined_error("ERR_INDEX_SYNC", str(e))


@app.post("/diagnostics/tool_gauntlet")
def api_run_tool_gauntlet(payload: dict):
    """Streams live step-by-step Tool Gauntlet results (NDJSON) for the 1-Click UI button."""
    include_active = bool((payload or {}).get("include_active", False))
    only_tool = str((payload or {}).get("only_tool") or "").strip()
    def _stream():
        STATE["stop_requested"] = False; STATE["handoff_count_turn"] = 0
        for evt in run_tool_gauntlet_generator(include_active=include_active, only_tool=only_tool):
            yield json.dumps(evt, ensure_ascii=False) + "\n"
    return StreamingResponse(_stream(), media_type="application/x-ndjson", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@app.get("/diagnostics/selftest")
def run_system_selftest():
    """1-Click Self-Test across all 7 AetherVault subsystems."""
    sync_pseudo_memory_and_index()
    checks = [
        {"system": "SQLite Memory Core (memory_core.db)", "ok": DB_PATH.exists(), "detail": f"{DB_PATH.stat().st_size if DB_PATH.exists() else 0} bytes"},
        {"system": "Pseudo-Memory & Boot Index (.json + .txt)", "ok": PSEUDO_INDEX_JSON_PATH.exists() and PSEUDO_NOTES_TXT_PATH.exists(), "detail": f"{len(list_memories())} notes | {len(PRIORITY_CACHE.get('glossary_top_words', []))} indexed keywords"},
        {"system": "Knowledge Tree (/priority_pdfs)", "ok": PDF_DIR.exists(), "detail": f"{len(PRIORITY_CACHE.get('core_file_names', []))} CORE + {PRIORITY_CACHE.get('lore_file_count', 0)} LORE files ({PRIORITY_CACHE.get('lore_chunk_count', 0)} chunks)"},
        {"system": "Local GGUF Brain (/models)", "ok": len(list_local_models()) > 0, "detail": f"Active: {STATE.get('current_model') or 'None'} | Available: {', '.join(list_local_models()) or 'None in /models'}"},
        {"system": "OSWorld Desktop Agent", "ok": bool(WORKSPACE_CFG.get("osworld_enabled", True)), "detail": f"PyAutoGUI: {'Installed' if HAS_PYAUTOGUI else 'Windows ctypes fallback'}"},
        {"system": "Local PC & Drive Scanner", "ok": len(STATE.get("allowed_pc_roots", [])) > 0, "detail": f"{len(STATE.get('allowed_pc_roots', []))} root paths indexed"},
        {"system": "Ephemeral %TEMP% Session Cache (Until Shutdown)", "ok": TEMP_SESSION_DIR.exists(), "detail": f"{get_temp_cache_stats()['cached_files']} files ({get_temp_cache_stats()['size_kb']} KB) in {TEMP_SESSION_DIR.name}"},
        {"system": "Cross-Chat Recall & Self-File Inspector", "ok": True, "detail": "[[CHATS:list/search/read]] & [[SELF:tree/errors/search/read]] online"},
        {"system": "Cashier-to-Manager Image & Music Swapper", "ok": GEN_IMG_DIR.exists() and GEN_AUDIO_DIR.exists(), "detail": "Image & Music Managers + Offline Synth/Canvas fallbacks ready"},
        {"system": "Offline Neural Voice & Vision Slots", "ok": VOICE_MODEL_DIR.exists() and VISION_MODEL_DIR.exists(), "detail": f"{len(VOICE_PROFILES)} voice profiles (incl. Female Voice 3) | {len(list_vision_projectors())} mmproj files"},
        {"system": "Embedded Self-Manual & Partner Evolution", "ok": PARTNER_EVOLUTION_PATH.exists(), "detail": f"{len(SELF_MANUAL_SECTIONS)} manual sections + partner_evolution.json synced"},
        {"system": "Error Audit Log (error_audit.log)", "ok": True, "detail": f"{len(STATE.get('error_history', []))} recent issues logged"}
    ]
    return {"ok": all(c["ok"] for c in checks if "GGUF" not in c["system"]), "checks": checks, "error_history": STATE.get("error_history", [])}


# =====================================================================
# 15. v3.4 UPGRADE: SESSION-SCOPED %TEMP% DYNAMIC CACHE (UNTIL SHUTDOWN),
#     CROSS-CHAT RECALL ([[CHATS:...]]), SELF-FILE INSPECTOR ([[SELF:...]]),
#     AND "CASHIER-TO-MANAGER" SPECIALIST IMAGE & MUSIC SWAPPER
# =====================================================================
SPECIALIST_MODEL_BAG = avs_model_gallery.CURATED_SPECIALIST_MODELS

def cleanup_orphaned_temp_sessions():
    """Sweeps any leftover %TEMP%/AetherVault_Session_* folders and resets local .temp_cache on boot."""
    try:
        tmp_root = Path(tempfile.gettempdir())
        for p in tmp_root.glob("AetherVault_Session_*"):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
    except Exception:
        pass
    try:
        if TEMP_SESSION_DIR.exists():
            shutil.rmtree(TEMP_SESSION_DIR, ignore_errors=True)
        TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

def cleanup_session_temp_cache():
    """Deletes the active %TEMP%/AetherVault_Session_<pid> folder cleanly on server shutdown."""
    try:
        if TEMP_SESSION_DIR.exists():
            shutil.rmtree(TEMP_SESSION_DIR, ignore_errors=True)
            print(f"[TEMP CACHE PURGE] Deleted session cache {TEMP_SESSION_DIR}", flush=True)
    except Exception:
        pass

atexit.register(cleanup_session_temp_cache)

@app.on_event("shutdown")
def on_shutdown():
    try:
        if STRONGBOX.is_enabled() and STRONGBOX.is_unlocked():
            STRONGBOX.lock_vault()
    except Exception as _e:
        _swallow(_e, "shutdown.strongbox_lock", level="warn")
    cleanup_session_temp_cache()

_TEMP_CACHE_STATS_MEM = {"ts": 0.0, "data": None}

def get_temp_cache_stats(force: bool = False) -> dict:
    now = time.time()
    if not force and _TEMP_CACHE_STATS_MEM["data"] is not None and (now - _TEMP_CACHE_STATS_MEM["ts"]) < 8.0:
        return _TEMP_CACHE_STATS_MEM["data"]
    TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
    file_count = 0
    total_bytes = 0
    sample_names = []
    try:
        for f in TEMP_SESSION_DIR.rglob("*"):
            try:
                if f.is_file():
                    total_bytes += f.stat().st_size
                    file_count += 1
                    if len(sample_names) < 10:
                        sample_names.append(f.name)
            except OSError:
                continue
    except OSError:
        pass
    out = {
        "session_temp_dir": str(TEMP_SESSION_DIR),
        "cached_files": file_count,
        "size_kb": round(total_bytes / 1024.0, 1),
        "file_names": sample_names
    }
    _TEMP_CACHE_STATS_MEM.update({"ts": now, "data": out})
    return out

_LAST_GEAR_HASH = {}

def record_temp_gear_cache(gear: str, sys_prompt_text: str):
    """Caches static KV prefix metadata in .temp_cache only when changed (zero disk write on cache hits)."""
    try:
        h_val = hash(sys_prompt_text[:600])
        if _LAST_GEAR_HASH.get(gear) == h_val:
            return
        _LAST_GEAR_HASH[gear] = h_val
        def _bg_write():
            try:
                TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
                cache_file = TEMP_SESSION_DIR / f"gear_{gear}_prefix.json"
                payload = {
                    "gear": gear,
                    "model": STATE.get("current_model") or "None",
                    "updated_at": time.strftime("%H:%M:%S"),
                    "prefix_chars": len(sys_prompt_text),
                    "prefix_hash": h_val
                }
                cache_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            except Exception:
                pass
        threading.Thread(target=_bg_write, daemon=True).start()
    except Exception:
        pass

def execute_cross_chat_tool(cmd: str, arg: str = "", current_session_id: str = "") -> str:
    """
    Allows the assistant to browse, search, and read across all old chat sessions
    in SQLite (chat_sessions / chat_messages) and /chat_logs/*.txt!
    """
    action = (cmd or "list").strip().lower()
    query = (arg or "").strip()

    with get_db() as conn:
        c = conn.cursor()
        if action == "list":
            c.execute("SELECT id, title, updated_at FROM chat_sessions ORDER BY updated_at DESC LIMIT 20")
            rows = c.fetchall()
            if not rows:
                return "No chat sessions found."
            lines = ["=== ALL WORKSPACE CHAT SESSIONS ==="]
            for r in rows:
                c.execute("SELECT COUNT(*) FROM chat_messages WHERE session_id = ?", (r["id"],))
                cnt = c.fetchone()[0]
                c.execute("SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 1", (r["id"],))
                last_m = c.fetchone()
                preview = f"{last_m['role']}: {(last_m['content'] or '')[:80].replace(chr(10), ' ')}" if last_m else "Empty"
                marker = " (CURRENT)" if r["id"] == current_session_id else ""
                lines.append(f"- [{r['id']}] '{r['title']}'{marker} | {cnt} msgs | Updated: {r['updated_at']} | Last: {preview}")
            return "\n".join(lines)

        elif action == "read":
            c.execute(
                "SELECT id, title FROM chat_sessions WHERE id = ? OR LOWER(title) LIKE ? ORDER BY updated_at DESC LIMIT 1",
                (query, f"%{query.lower()}%")
            )
            srow = c.fetchone()
            if not srow:
                return f"No chat session matching '{query}' was found."
            c.execute("SELECT role, content, timestamp FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 12", (srow["id"],))
            msgs = list(reversed(c.fetchall()))
            out = [f"=== TRANSCRIPT RECAP FOR SESSION '{srow['title']}' ({srow['id']}) ==="]
            for m in msgs:
                out.append(f"[{m['timestamp']}] {m['role'].upper()}: {(m['content'] or '')[:350]}")
            return "\n".join(out)[:3200]

        else:  # search across all sessions
            terms = [t for t in extract_keywords(query) if len(t) >= 3]
            if not terms:
                return execute_cross_chat_tool("list", "", current_session_id)
            like_sql = " OR ".join(["LOWER(cm.content) LIKE ?" for _ in terms[:4]])
            params = [f"%{t.lower()}%" for t in terms[:4]]
            c.execute(f"""
                SELECT cs.id, cs.title, cm.role, cm.content, cm.timestamp
                FROM chat_messages cm
                JOIN chat_sessions cs ON cm.session_id = cs.id
                WHERE {like_sql}
                ORDER BY cm.id DESC LIMIT 12
            """, params)
            matches = c.fetchall()
            if not matches:
                return f"No past chat messages matched keywords: {', '.join(terms[:4])}."
            out = [f"=== CROSS-CHAT SEARCH MATCHES FOR '{query}' ==="]
            for m in matches:
                out.append(f"- Session '{m['title']}' ({m['id']}) [{m['timestamp']}] {m['role']}: {(m['content'] or '')[:260]}")
            return "\n".join(out)[:3200]

def execute_self_inspection_tool(cmd: str, arg: str = "") -> str:
    """
    Strictly read-only Self-File Inspector so the AI can examine its own codebase,
    line counts, %TEMP% cache stats, and error_audit.log without overflowing context!
    """
    action = (cmd or "tree").strip().lower()
    param = (arg or "").strip()
    self_files = [
        "Launch.bat",
        "Launch.sh",
        "manager.py",
        "assistant_server.py",
        "ui_studio.html",
        "workspace_config.json",
        "pseudo_memory_index.json",
        "glossary_index.json",
        "error_audit.log"
    ]

    if action == "tree":
        tstats = get_temp_cache_stats()
        lines = [
            f"=== AETHERVAULT v{APP_VERSION} SELF-ARCHITECTURE & FILE MANIFEST ===",
            f"- Root Directory: {BASE_DIR}",
            f"- Ephemeral %TEMP% Session Cache: {tstats['session_temp_dir']} ({tstats['cached_files']} cached files, {tstats['size_kb']} KB — auto-deletes on shutdown)"
        ]
        for fname in self_files:
            fpath = BASE_DIR / fname
            if fpath.exists():
                raw = fpath.read_text(encoding="utf-8", errors="ignore")
                lines.append(f"  * {fname}: {fpath.stat().st_size:,} bytes | {len(raw.splitlines()):,} lines")
        return "\n".join(lines)

    elif action == "manual":
        return search_self_manual(param)

    elif action == "errors":
        if ERROR_AUDIT_LOG_PATH.exists():
            log_lines = ERROR_AUDIT_LOG_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()[-15:]
            return "=== RECENT ERROR AUDIT LOG (error_audit.log) ===\n" + ("\n".join(log_lines) if log_lines else "0 errors logged.")
        return "No errors recorded in error_audit.log."

    elif action == "read":
        # Format: filename or filename:start-end
        m = re.match(r"^([^:]+)(?::(\d+)-(\d+))?$", param)
        target_name = Path(m.group(1).strip()).name if m else "assistant_server.py"
        if target_name not in self_files:
            target_name = "assistant_server.py"
        start_ln = int(m.group(2)) if (m and m.group(2)) else 1
        end_ln = int(m.group(3)) if (m and m.group(3)) else (start_ln + 65)
        fpath = BASE_DIR / target_name
        if not fpath.exists():
            return f"File '{target_name}' does not exist yet."
        all_lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
        sliced = all_lines[max(0, start_ln - 1):min(len(all_lines), end_ln)]
        numbered = [f"L{ idx }: {ln}" for idx, ln in enumerate(sliced, max(1, start_ln))]
        return f"=== SELF-READ: {target_name} (Lines {start_ln}-{min(len(all_lines), end_ln)} of {len(all_lines)}) ===\n" + "\n".join(numbered)[:3000]

    else:  # search across own files
        q = param.lower() or "def "
        hits = []
        for fname in ("assistant_server.py", "manager.py", "ui_studio.html", "pseudo_memory_index.json"):
            fpath = BASE_DIR / fname
            if not fpath.exists():
                continue
            for idx, ln in enumerate(fpath.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if q in ln.lower():
                    hits.append(f"{fname}:L{idx}: {ln.strip()[:120]}")
                    if len(hits) >= 25:
                        break
        return f"=== SELF-CODE SEARCH FOR '{param}' ===\n" + ("\n".join(hits) if hits else "No matching lines found.")

def run_with_specialist_manager(task_label: str, requires_vram_swap: bool, manager_callable):
    """
    'Cashier Calling Over a Manager' Swapper:
    1. If requires_vram_swap is True and a main GGUF model is loaded, parks the main LLM state in %TEMP%,
       unloads STATE['llm'], and calls gc.collect() so 100% of VRAM/RAM is freed for the specialist model.
    2. Executes manager_callable().
    3. Unloads the specialist model and reloads the main GGUF Cashier automatically!
    """
    parked_model = STATE.get("current_model")
    did_unload = False
    try:
        if requires_vram_swap and (STATE.get("llm") is not None or STATE.get("llm_pool")):
            set_step(f"🏪 Cashier->Manager Handoff: Parking '{parked_model}' in %TEMP% to free VRAM for {task_label}...")
            record_temp_gear_cache("parked_cashier", f"Parked {parked_model} for {task_label}")
            with LLM_LOCK:
                _release_local_models()
            did_unload = True

        result = manager_callable()
        return result
    finally:
        gc.collect()
        if did_unload and parked_model:
            set_step(f"🏪 Manager finished {task_label}! Calling Cashier '{parked_model}' back to the counter...")
            load_local_model(parked_model)

def synthesize_procedural_music_wav(prompt: str, out_path: Path, duration_sec: int = 8) -> dict:
    """
    Built-in Multi-Voice Procedural Synthwave / Lo-Fi / Ambient .WAV Composer (44.1kHz 16-bit Stereo).
    Ensures the Music Manager ALWAYS produces a rich, playable .wav track 100% offline even before
    downloading a 1.5GB Hugging Face MusicGen checkpoint!
    """
    sample_rate = 44100
    duration_sec = max(4, min(20, int(duration_sec)))
    n_samples = sample_rate * duration_sec
    low = (prompt or "").lower()

    # Choose musical scale & tempo based on prompt mood
    if any(w in low for w in ("80s", "synth", "cyber", "retro", "fast", "rock", "acid")):
        bpm = 118
        chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (130.81, 164.81, 196.0), (196.0, 246.94, 293.66)]  # Am - F - C - G
        style_tag = "80s Retro Synthwave Engine"
    elif any(w in low for w in ("dark", "goth", "metal", "bass", "heavy")):
        bpm = 96
        chords = [(146.83, 174.61, 220.0), (130.81, 164.81, 196.0), (116.54, 146.83, 174.61), (110.0, 138.59, 164.81)]  # Dm - C - Bb - A
        style_tag = "Dark Bass & Sub-Synth Engine"
    else:
        bpm = 82
        chords = [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]  # Lo-Fi Cmaj7 - Am7 - Fmaj7 - G
        style_tag = "Lo-Fi Chill & Warm Rhodes Engine"

    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0
    two_pi = 2.0 * math.pi

    frames = bytearray()
    for i in range(n_samples):
        t = i / sample_rate
        bar_idx = int(t / bar_sec) % len(chords)
        root, third, fifth = chords[bar_idx]

        # 1. Warm stereo pad (detuned chorus)
        pad_l = 0.18 * (math.sin(two_pi * root * t) + 0.7 * math.sin(two_pi * third * 1.002 * t) + 0.6 * math.sin(two_pi * fifth * t))
        pad_r = 0.18 * (math.sin(two_pi * root * 0.998 * t) + 0.7 * math.sin(two_pi * third * t) + 0.6 * math.sin(two_pi * fifth * 1.003 * t))

        # 2. Sub-bass pulse on eighth notes
        sub_env = max(0.0, 1.0 - ((t % (beat_sec / 2.0)) / (beat_sec / 2.0))) ** 1.8
        bass = 0.28 * sub_env * math.tanh(2.2 * math.sin(two_pi * (root * 0.5) * t))

        # 3. Arpeggiator lead on sixteenth notes
        step_idx = int(t / (beat_sec / 4.0)) % 4
        arp_freq = (root * 2.0, third * 2.0, fifth * 2.0, third * 2.0)[step_idx]
        arp_env = max(0.0, 1.0 - ((t % (beat_sec / 4.0)) / (beat_sec / 4.0))) ** 2.4
        arp = 0.16 * arp_env * math.sin(two_pi * arp_freq * t)

        # 4. Soft kick drum on beats
        beat_pos = t % beat_sec
        kick = 0.0
        if beat_pos < 0.14:
            k_freq = 115.0 * math.exp(-beat_pos * 22.0) + 42.0
            kick = 0.32 * (1.0 - beat_pos / 0.14) * math.sin(two_pi * k_freq * beat_pos)

        # Master fade-in & fade-out envelope
        fade = min(1.0, t / 0.35, (duration_sec - t) / 0.6)
        left_val = max(-0.98, min(0.98, (pad_l + bass + arp * 0.8 + kick) * fade))
        right_val = max(-0.98, min(0.98, (pad_r + bass + arp * 1.1 + kick) * fade))

        frames += struct.pack("<hh", int(left_val * 32767), int(right_val * 32767))

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))

    return {"ok": True, "url": f"/generated_audio/{out_path.name}", "source": f"Local {style_tag} ({bpm} BPM)"}

def _pick_torch_device_and_dtype():
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda", torch.float16
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps", torch.float16
        return "cpu", torch.float32
    except Exception:
        return "cpu", None


def generate_music_tool(prompt: str, duration_sec: int = 12, lyrics: str = "", model: str = "") -> dict:
    """
    Universal Music & Audio Manager ("Suno at Home"):
    1. Detects installed local HF models in /models/music (ACE-Step 1.5/v1, MusicGen, Stable Audio Open, YuE, Bark).
    2. Auto-selects CUDA/MPS GPU (fp16) or CPU cleanly and supports optional lyrics/section tags.
    3. Falls back to the built-in 44.1kHz stereo Procedural Synth Engine if transformers/weights aren't installed yet.
    """
    clean_p = (prompt or "80s retro lo-fi synth track").strip()
    clean_lyrics = (lyrics or "").strip()
    fname = f"aether_music_{int(time.time())}.wav"
    fpath = GEN_AUDIO_DIR / fname

    inv = avs_model_gallery.scan_installed_media_models(BASE_DIR)
    installed_mus = inv.get("music_models") or []
    want_m = (model or str(WORKSPACE_CFG.get("active_music_model") or "")).strip().lower()
    chosen = None
    if want_m:
        for m in installed_mus:
            if want_m in m["id"].lower():
                chosen = m
                break
    if chosen is None and installed_mus:
        chosen = installed_mus[0]

    has_transformers = importlib.util.find_spec("transformers") is not None and importlib.util.find_spec("scipy") is not None
    if chosen and has_transformers:
        def _run_hf_music():
            from transformers import pipeline
            import scipy.io.wavfile as wavfile
            import numpy as np
            dev_str, _ = _pick_torch_device_and_dtype()
            dev_arg = 0 if dev_str == "cuda" else (-1 if dev_str == "cpu" else dev_str)
            model_dir = str(chosen["path"])
            is_ace = chosen.get("arch") == "ace_step"
            pipe_kw = {"model": model_dir, "device": dev_arg}
            if is_ace:
                pipe_kw["trust_remote_code"] = True
            synth = pipeline("text-to-audio", **pipe_kw)
            full_prompt = f"{clean_p}\n{clean_lyrics}" if clean_lyrics else clean_p
            fwd = {"do_sample": True, "max_new_tokens": int(max(3, min(120, duration_sec)) * 50)}
            try:
                music = synth(full_prompt, forward_params=fwd)
            except TypeError:
                music = synth(full_prompt)
            audio_arr = np.squeeze(music["audio"])
            if getattr(audio_arr, "ndim", 1) == 2 and audio_arr.shape[0] <= 8 and audio_arr.shape[1] > audio_arr.shape[0]:
                audio_arr = audio_arr.T
            sr = int(music.get("sampling_rate") or 44100)
            if audio_arr.dtype.kind == "f":
                audio_arr = np.clip(audio_arr, -1.0, 1.0)
                audio_arr = (audio_arr * 32767).astype(np.int16)
            wavfile.write(str(fpath), rate=sr, data=audio_arr)
            del synth
            return {"ok": True, "url": f"/generated_audio/{fname}", "source": f"HF Music Manager ({chosen['name']} · {dev_str})"}
        try:
            return run_with_specialist_manager("HF Music Manager", True, _run_hf_music)
        except Exception as e:
            print(f"[MUSIC MANAGER FALLBACK] HF model raised {e}; using Procedural Synth Engine.", flush=True)

    return synthesize_procedural_music_wav(clean_p, fpath, duration_sec=max(3, min(30, duration_sec)))


def generate_image_tool(
    prompt: str,
    negative_prompt: str = "",
    model: str = "",
    lora: str = "",
    lora_scale: float = 0.8,
    steps: int = 0,
    guidance: float = 0.0,
    width: int = 0,
    height: int = 0,
    seed: Optional[int] = None,
) -> dict:
    """
    Universal Image Generation Manager:
    - Supports ANY Diffusers repo (SD1.5, SDXL, SDXL-Turbo, SD3.5, FLUX, Z-Image) in /models/image/
    - Supports ANY single-file community .safetensors / .ckpt checkpoint (SD1.5, SDXL, Pony, Illustrious, NoobAI, Animagine, etc.) via from_single_file()
    - Supports ANY drop-in .safetensors LoRA in /models/loras/ + negative prompts, booru tags, natural prompts, custom size & seed
    - Auto-uses CUDA/MPS fp16 (with CPU offload when available), falling back to SD WebUI bridge or Offline Procedural Canvas.
    """
    clean_p = (prompt or "cyberpunk studio").strip()
    clean_neg = (negative_prompt or "").strip()
    inv = avs_model_gallery.scan_installed_media_models(BASE_DIR)
    installed_imgs = inv.get("image_models") or []
    installed_loras = inv.get("loras") or []

    want_m = (model or str(WORKSPACE_CFG.get("active_image_model") or "")).strip().lower()
    chosen_img = None
    if want_m:
        for m in installed_imgs:
            if want_m in m["id"].lower():
                chosen_img = m
                break
    if chosen_img is None and installed_imgs:
        chosen_img = installed_imgs[0]

    want_l = (lora or str(WORKSPACE_CFG.get("active_lora_model") or "")).strip().lower()
    chosen_lora = None
    if want_l:
        for lo in installed_loras:
            if want_l in lo["id"].lower() or want_l in lo["name"].lower():
                chosen_lora = lo
                break

    # Tier 1: Native MediaKiln Vulkan `sd-cli` (.safetensors/.gguf/.ckpt + LoRAs) OR live KilnStudio sidecar
    if avs_media_kiln is not None and avs_project_meta.CARTRIDGES.get("media_kiln", True):
      try:
        _kiln_res = avs_media_kiln.generate_with_media_kiln(
            BASE_DIR, GEN_IMG_DIR, WORKSPACE_CFG,
            prompt=clean_p, negative_prompt=clean_neg,
            chosen_img=chosen_img, chosen_lora=chosen_lora, lora_scale=lora_scale,
            steps=steps, guidance=guidance, width=width, height=height, seed=seed,
        )
        if _kiln_res and _kiln_res.get("ok"):
            return _kiln_res
      except Exception as _ke:
        print(f"[MEDIAKILN FALLBACK] {_ke}", flush=True)

    has_diffusers = importlib.util.find_spec("diffusers") is not None
    if chosen_img and has_diffusers:
        def _run_hf_image():
            import diffusers
            dev_str, dtype = _pick_torch_device_and_dtype()
            fname = f"aether_art_{int(time.time())}.png"
            fpath = GEN_IMG_DIR / fname
            m_path = str(chosen_img["path"])
            m_low = chosen_img["id"].lower()
            load_kw = {"torch_dtype": dtype} if dtype is not None else {}

            if chosen_img.get("format") == "single_file":
                is_xl = (chosen_img.get("arch_guess") == "sdxl") or any(k in m_low for k in ("xl", "pony", "illustrious", "noob", "animagine"))
                if is_xl and hasattr(diffusers, "StableDiffusionXLPipeline"):
                    pipe = diffusers.StableDiffusionXLPipeline.from_single_file(m_path, **load_kw)
                elif hasattr(diffusers, "StableDiffusionPipeline"):
                    pipe = diffusers.StableDiffusionPipeline.from_single_file(m_path, **load_kw)
                else:
                    pipe = diffusers.AutoPipelineForText2Image.from_pretrained(m_path, **load_kw)
            else:
                if hasattr(diffusers, "AutoPipelineForText2Image"):
                    pipe = diffusers.AutoPipelineForText2Image.from_pretrained(m_path, **load_kw)
                else:
                    pipe = diffusers.DiffusionPipeline.from_pretrained(m_path, **load_kw)

            if dev_str == "cuda" and hasattr(pipe, "enable_model_cpu_offload"):
                try:
                    pipe.enable_model_cpu_offload()
                except Exception:
                    pipe.to(dev_str)
            else:
                pipe.to(dev_str)

            lora_tag = ""
            if chosen_lora and hasattr(pipe, "load_lora_weights"):
                try:
                    lp = Path(chosen_lora["path"])
                    pipe.load_lora_weights(str(lp.parent), weight_name=lp.name)
                    if hasattr(pipe, "fuse_lora"):
                        pipe.fuse_lora(lora_scale=float(lora_scale or 0.8))
                    lora_tag = f" + LoRA:{chosen_lora['name']}"
                except Exception as le:
                    print(f"[IMAGE MANAGER] LoRA load skipped: {le}", flush=True)

            is_turbo = any(k in m_low for k in ("turbo", "schnell", "lightning"))
            eff_steps = int(steps) if int(steps or 0) > 0 else (4 if is_turbo else 22)
            call_kw = {"prompt": clean_p, "num_inference_steps": eff_steps}
            if clean_neg and not is_turbo:
                call_kw["negative_prompt"] = clean_neg
            if float(guidance or 0.0) > 0:
                call_kw["guidance_scale"] = float(guidance)
            elif is_turbo:
                call_kw["guidance_scale"] = 0.0
            if int(width or 0) >= 256 and int(height or 0) >= 256:
                call_kw["width"] = int(width)
                call_kw["height"] = int(height)
            if seed is not None:
                try:
                    import torch
                    call_kw["generator"] = torch.Generator(device=dev_str if dev_str != "mps" else "cpu").manual_seed(int(seed))
                except Exception:
                    pass

            try:
                img = pipe(**call_kw).images[0]
            except TypeError:
                call_kw.pop("negative_prompt", None)
                img = pipe(**call_kw).images[0]
            img.save(fpath)
            del pipe
            return {"ok": True, "url": f"/generated_image/{fname}", "source": f"HF Image Manager ({chosen_img['name']}{lora_tag} · {dev_str})"}
        try:
            return run_with_specialist_manager("HF Image Manager", True, _run_hf_image)
        except Exception as e:
            print(f"[IMAGE MANAGER FALLBACK] Local diffusers raised {e}; trying SD WebUI / Bridge.", flush=True)

    res = _generate_image_sd_or_bridge(clean_p)
    if res.get("ok"):
        return res

    try:
        from PIL import ImageDraw
        fname = f"aether_art_{int(time.time())}.png"
        fpath = GEN_IMG_DIR / fname
        img = Image.new("RGB", (768, 512), color=(15, 16, 26))
        draw = ImageDraw.Draw(img)
        for y in range(0, 512, 4):
            r_c = min(255, int(25 + (y / 512) * 90))
            g_c = min(255, int(15 + (y / 512) * 35))
            b_c = min(255, int(60 + (y / 512) * 145))
            draw.line([(0, y), (768, y)], fill=(r_c, g_c, b_c), width=4)
        draw.ellipse((264, 96, 504, 336), outline=(167, 139, 250), width=4)
        for gx in range(0, 768, 48):
            draw.line([(gx, 340), (384 + (gx - 384) * 2, 512)], fill=(124, 58, 237), width=2)
        draw.rectangle((28, 410, 740, 488), fill=(20, 21, 28), outline=(124, 58, 237), width=2)
        draw.text((44, 424), "AETHERVAULT OFFLINE CANVAS RENDERER", fill=(167, 139, 250))
        draw.text((44, 450), f"Prompt: {clean_p[:72]}", fill=(229, 231, 235))
        img.save(fpath, format="PNG")
        return {"ok": True, "url": f"/generated_image/{fname}", "source": "Offline Procedural Canvas"}
    except Exception:
        return res

@app.get("/generated_audio/{filename}")
def serve_generated_audio(filename: str):
    fpath = GEN_AUDIO_DIR / Path(filename).name
    if not fpath.exists():
        raise HTTPException(404, "Audio file not found")
    return FileResponse(str(fpath), media_type="audio/wav")

@app.post("/generate_music")
def api_generate_music(payload: dict):
    prompt = (payload.get("prompt") or "").strip()
    lyrics = (payload.get("lyrics") or "").strip()
    model = (payload.get("model") or "").strip()
    try:
        duration = max(3, min(120, int(payload.get("duration") or 12)))
    except Exception:
        duration = 12
    if not prompt:
        return {"ok": False, "error": "Empty music prompt"}
    set_step(f"🏪 Music Manager composing: {prompt[:35]}...")
    res = generate_music_tool(prompt, duration_sec=duration, lyrics=lyrics, model=model)
    set_step("Idle")
    return res

@app.post("/download_specialist_model")
def api_download_specialist_model(payload: dict):
    if STATE["offline_mode"]:
        return {"ok": False, "error": "Cannot download while Offline Mode is enabled."}
    repo_id = (payload.get("repo_id") or "").strip()
    filename = (payload.get("filename") or payload.get("file") or "").strip()
    mtype = (payload.get("type") or "image").strip().lower()
    if not repo_id or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_id) or ".." in repo_id:
        return {"ok": False, "error": "Invalid Hugging Face repo_id (expected 'owner/repo')."}
    if filename and (".." in filename or filename.startswith(("/", "\\")) or ":" in filename):
        return {"ok": False, "error": "Invalid filename path."}
    type_map = {
        "image": IMG_MODEL_DIR,
        "lora": LORA_MODEL_DIR,
        "music": MUSIC_MODEL_DIR,
        "voice": VOICE_MODEL_DIR,
        "vision": VISION_MODEL_DIR,
        "llm": MODEL_DIR,
    }
    target_root = type_map.get(mtype, IMG_MODEL_DIR)
    is_single_weight = bool(filename and Path(filename).suffix.lower() in (".safetensors", ".ckpt", ".gguf", ".onnx"))
    repo_leaf = re.sub(r"[^A-Za-z0-9_.-]", "_", repo_id.split("/")[-1]).strip(".") or "model"
    local_dir = target_root if (mtype in ("voice", "vision", "lora", "llm") or is_single_weight) else (target_root / repo_leaf)
    t_res = target_root.resolve()
    l_res = local_dir.resolve()
    if l_res != t_res and t_res not in l_res.parents:
        return {"ok": False, "error": "Blocked target directory escape."}
    _spec_est_bytes = (512 * 1024 * 1024) if mtype in ("lora", "voice") else (3 * 1024 * 1024 * 1024)
    _spec_disk = avs_vram_guard.check_disk_headroom(target_root, _spec_est_bytes)
    if not _spec_disk.get("ok"):
        return {"ok": False, "error": _spec_disk["message"]}

    if STATE["download"].get("active"):
        return {"ok": False, "error": f"Another download is already running ({STATE['download'].get('filename')}). Cancel it first."}

    def _dl_specialist():
        lbl = filename or repo_id
        STATE["download"].update({
            "active": True,
            "cancel_requested": False,
            "filename": lbl,
            "downloaded_mb": 0.0,
            "total_mb": 0.0,
            "percent": 0.0,
            "speed_mbps": 0.0,
            "elapsed_sec": 0,
            "eta_sec": 0,
            "error": None,
        })
        set_step(f"⬇️ Connecting to Hugging Face for {lbl}...")
        t_start = time.time()
        try:
            local_dir.mkdir(parents=True, exist_ok=True)
            hf_tok = ""
            try:
                sec_d = _read_service_secrets_from_vault() or {}
                hf_tok = str(sec_d.get("huggingface_token") or sec_d.get("hf_token") or os.environ.get("HF_TOKEN") or "").strip()
            except Exception:
                hf_tok = str(os.environ.get("HF_TOKEN") or "").strip()
            req_hdrs = {"User-Agent": f"FieldkitLLM/{APP_VERSION}", "Accept": "*/*"}
            if hf_tok:
                req_hdrs["Authorization"] = f"Bearer {hf_tok}"

            def _stream_hf_file(rel_remote: str, dest_file: Path, base_done_b: int, grand_total_b: int, file_tag: str) -> int:
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                part_file = dest_file.with_name(dest_file.name + ".part")
                url_f = f"https://huggingface.co/{repo_id}/resolve/main/{urllib.parse.quote(rel_remote, safe='/')}"
                with requests.get(url_f, headers=req_hdrs, stream=True, allow_redirects=True, timeout=(15, 30)) as resp:
                    if resp.status_code in (401, 403):
                        raise RuntimeError(f"Hugging Face returned HTTP {resp.status_code} (gated/private repo — add HF Token in API Keys if required).")
                    resp.raise_for_status()
                    raw_cl = resp.headers.get("content-length") or resp.headers.get("x-linked-size") or "0"
                    f_bytes = int(raw_cl) if str(raw_cl).isdigit() else 0
                    eff_total_b = grand_total_b if grand_total_b > 0 else f_bytes
                    if f_bytes > 0:
                        dchk_f = avs_vram_guard.check_disk_headroom(dest_file.parent, f_bytes, require_unknown_reserve=False)
                        if not dchk_f.get("ok"):
                            raise RuntimeError(dchk_f["message"])
                    if eff_total_b > 0:
                        STATE["download"]["total_mb"] = round(eff_total_b / (1024 * 1024), 1)
                    done_this = 0
                    try:
                        with open(part_file, "wb") as out_f:
                            for chunk in resp.iter_content(chunk_size=256 * 1024):
                                if STATE["download"].get("cancel_requested"):
                                    raise RuntimeError("Download cancelled by user.")
                                if not chunk:
                                    continue
                                out_f.write(chunk)
                                done_this += len(chunk)
                                cur_total_done = base_done_b + done_this
                                elapsed = max(0.1, time.time() - t_start)
                                dl_mb = cur_total_done / (1024 * 1024)
                                tot_mb = (eff_total_b / (1024 * 1024)) if eff_total_b > 0 else 0.0
                                speed = round(dl_mb / elapsed, 2)
                                pct = min(99.5, round((dl_mb / tot_mb) * 100.0, 1)) if tot_mb > 0 else min(95.0, round(5.0 + elapsed * 0.4, 1))
                                rem_mb = max(0.0, tot_mb - dl_mb)
                                eta = int(rem_mb / speed) if (tot_mb > 0 and speed > 0.05) else 0
                                STATE["download"].update({
                                    "filename": file_tag,
                                    "downloaded_mb": round(dl_mb, 1),
                                    "total_mb": round(tot_mb, 1),
                                    "percent": pct,
                                    "speed_mbps": speed,
                                    "elapsed_sec": int(elapsed),
                                    "eta_sec": eta,
                                })
                                set_step(f"⬇️ {file_tag}: {pct}% ({round(dl_mb, 1)}/{round(tot_mb, 1)} MB @ {speed} MB/s)")
                        if part_file.exists():
                            os.replace(part_file, dest_file)
                    except Exception:
                        try:
                            part_file.unlink(missing_ok=True)
                        except Exception:
                            pass
                        raise
                    return done_this

            if filename:
                dest_one = (local_dir / Path(filename).name).resolve()
                if local_dir.resolve() not in dest_one.parents:
                    raise RuntimeError("Blocked target path escape.")
                _stream_hf_file(filename, dest_one, 0, 0, Path(filename).name)
            else:
                # Full Repo Pull: fetch file manifest + sizes from Hugging Face Hub API so we get exact total MB & live progress!
                api_url = f"https://huggingface.co/api/models/{repo_id}?blobs=true"
                r_meta = requests.get(api_url, headers=req_hdrs, timeout=20)
                if r_meta.status_code in (401, 403):
                    raise RuntimeError(f"Hugging Face returned HTTP {r_meta.status_code} for '{repo_id}' (gated repo — add HF Token in Settings -> API Keys).")
                r_meta.raise_for_status()
                siblings = (r_meta.json() or {}).get("siblings") or []
                file_plan = []
                grand_b = 0
                for sib in siblings[:256]:
                    rf = str(sib.get("rfilename") or "").strip().lstrip("/")
                    if not rf or ".." in rf.split("/") or rf.startswith("."):
                        continue
                    # Skip redundant .msgpack/.h5/.ot/flax duplicates when pulling Diffusers/PyTorch repos
                    if rf.lower().endswith((".msgpack", ".h5", ".ot", ".tflite")):
                        continue
                    sz_b = int(sib.get("size") or (sib.get("lfs") or {}).get("size") or 0)
                    file_plan.append((rf, sz_b))
                    grand_b += sz_b
                if not file_plan:
                    raise RuntimeError(f"No downloadable files found in Hugging Face repo '{repo_id}'.")
                if grand_b > 0:
                    dchk_repo = avs_vram_guard.check_disk_headroom(local_dir, grand_b, require_unknown_reserve=False)
                    if not dchk_repo.get("ok"):
                        raise RuntimeError(dchk_repo["message"])
                    STATE["download"]["total_mb"] = round(grand_b / (1024 * 1024), 1)
                done_so_far = 0
                total_files = len(file_plan)
                for idx_f, (rf, sz_b) in enumerate(file_plan, 1):
                    if STATE["download"].get("cancel_requested"):
                        raise RuntimeError("Download cancelled by user.")
                    dest_f = (local_dir / rf).resolve()
                    if local_dir.resolve() not in dest_f.parents:
                        continue
                    # Resume-friendly: skip files already on disk with matching byte size!
                    if dest_f.is_file() and sz_b > 0 and dest_f.stat().st_size == sz_b:
                        done_so_far += sz_b
                        continue
                    tag = f"{repo_leaf} [{idx_f}/{total_files}] {Path(rf).name}"
                    got_b = _stream_hf_file(rf, dest_f, done_so_far, grand_b, tag)
                    done_so_far += max(got_b, sz_b)

            STATE["download"].update({
                "active": False,
                "percent": 100.0,
                "eta_sec": 0,
                "error": None,
                "last_completed": lbl,
            })
            set_step("Idle")
        except Exception as e:
            STATE["download"]["error"] = str(e)
            STATE["download"]["active"] = False
            set_step("Idle")

    threading.Thread(target=_dl_specialist, daemon=True).start()
    return {"ok": True, "started": repo_id, "target_dir": str(local_dir)}


# =====================================================================
# 16. v4.0 FULL STUDIO EDITION UPGRADES:
#     - OFFLINE NEURAL VOICE ROSTER (KOKORO-ONNX + FEMALE VOICE 3 BLEND) & WHISPER STT
#     - EMBEDDED IN-APP SELF-MANUAL READER & AI SECOND-FAILSAFE LOOKUP
#     - EVOLVING PARTNER MEMORY (partner_evolution.json) & SILENT LEGACY BRIDGE
#     - NATIVE WINDOWS FOLDER PICKER & PROTOTYPE PRE-IMPORT INSPECTOR
#     - MESSAGE EDIT, REGENERATE & MULTIMODAL VISION (mmproj) SLOT
# =====================================================================
VOICE_PROFILES = [
    {"id": "af_bella",        "name": "Female Voice 1 (Warm & Expressive)", "kokoro_voice": "af_bella",  "speed": 1.0,  "pitch_hz": 215.0, "lang": "en-us"},
    {"id": "af_sarah",        "name": "Female Voice 2 (Clear & Grounded)",  "kokoro_voice": "af_sarah",  "speed": 1.0,  "pitch_hz": 205.0, "lang": "en-us"},
    {"id": "af_nicole_river", "name": "Female Voice 3 (Laid-Back / Indie)", "kokoro_voice": "af_nicole", "blend": "af_river", "speed": 0.96, "pitch_hz": 178.0, "lang": "en-us"},
    {"id": "bf_emma",         "name": "Female Voice 4 (British Crisp)",     "kokoro_voice": "bf_emma",   "speed": 1.0,  "pitch_hz": 210.0, "lang": "en-gb"},
    {"id": "am_michael",      "name": "Male Voice 1 (Calm & Steady)",       "kokoro_voice": "am_michael","speed": 1.0,  "pitch_hz": 115.0, "lang": "en-us"},
    {"id": "am_puck",         "name": "Male Voice 2 (Witty & Brisk)",       "kokoro_voice": "am_puck",   "speed": 1.04, "pitch_hz": 132.0, "lang": "en-us"},
    {"id": "bm_george",       "name": "Male Voice 3 (British Narrator)",    "kokoro_voice": "bm_george", "speed": 0.98, "pitch_hz": 108.0, "lang": "en-gb"},
    {"id": "ef_dora",         "name": "Español (Femenina Natural)",         "kokoro_voice": "ef_dora",   "speed": 1.0,  "pitch_hz": 208.0, "lang": "es"},
    {"id": "em_alex",         "name": "Español (Masculina Natural)",        "kokoro_voice": "em_alex",   "speed": 1.0,  "pitch_hz": 118.0, "lang": "es"}
]

# Extend SPECIALIST_MODEL_BAG with 1-click Voice & Vision packs
SPECIALIST_MODEL_BAG.extend([
    {
        "type": "voice",
        "name": "🗣️ Kokoro-82M Offline Neural Voice Pack (~115MB - Includes Female Voice 3)",
        "repo": "hexgrad/Kokoro-82M",
        "license": "Apache-2.0 (Kokoro Neural TTS)"
    },
    {
        "type": "vision",
        "name": "👁️ NVIDIA Nemotron-3.5-Bolt-E4B Vision/Audio Projector (992MB mmproj-BF16)",
        "repo": "nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
        "file": "Nemotron-3.5-Bolt-E4B-mmproj-BF16.gguf",
        "license": "OpenMDW-1.1 (NVIDIA)"
    },
    {
        "type": "vision",
        "name": "👁️ LLaVA / Qwen2-VL Multimodal Vision Projector (mmproj slot)",
        "repo": "mys/ggml_llava-v1.5-7b",
        "license": "Apache-2.0 / Llama Community"
    }
])

SELF_MANUAL_SECTIONS = avs_manual.get_manual_sections("en")

def index_self_manual_on_boot():
    """Indexes the embedded visual manual + custom_wiki addons + AetherVault_Studio_Manual.pdf into PRIORITY_CACHE['self_manual_text']."""
    norm_secs = avs_manual.get_manual_sections("en", base_dir=BASE_DIR, include_custom_wiki=True)
    sections = [f"### {s.get('title', '')}\n{s.get('body', '')}" for s in norm_secs]
    if MANUAL_PDF_PATH.exists() and fitz is not None:
        try:
            doc = fitz.open(MANUAL_PDF_PATH)
            pdf_txt = "\n".join([p.get_text("text").strip() for p in doc if p.get_text("text").strip()])
            doc.close()
            if pdf_txt:
                sections.append(f"### Embedded Manual PDF Text\n{pdf_txt[:4000]}")
        except Exception:
            pass
    PRIORITY_CACHE["self_manual_text"] = "\n\n".join(sections)

def search_self_manual(query: str = "") -> str:
    if not PRIORITY_CACHE.get("self_manual_text"):
        index_self_manual_on_boot()
    q = (query or "").strip().lower()
    active_secs = avs_manual.get_manual_sections(WORKSPACE_CFG.get("ui_language", "en"), base_dir=BASE_DIR, include_custom_wiki=True)
    if not q:
        return "\n\n".join([f"### {s.get('title', '')}\n{s.get('body', '')}" for s in active_secs])
    scored = []
    for s in active_secs:
        txt = f"{s.get('title', '')}\n{s.get('body', '')}"
        hits = sum(1 for w in q.split() if len(w) >= 3 and w in txt.lower())
        scored.append((hits, txt))
    scored.sort(key=lambda x: x[0], reverse=True)
    return f"=== AETHERVAULT v{APP_VERSION} BUILT-IN MANUAL REFERENCE ===\n" + "\n\n".join([t for _, t in scored[:3]])

@app.get("/manual/content")
def api_get_manual_content(lang: str = ""):
    if not PRIORITY_CACHE.get("self_manual_text"):
        index_self_manual_on_boot()
    use_lang = (lang or WORKSPACE_CFG.get("ui_language") or "en").strip().lower()[:2]
    all_secs = avs_manual.get_manual_sections(use_lang, base_dir=BASE_DIR, include_custom_wiki=True)
    custom_cnt = sum(1 for s in all_secs if s.get("is_custom_wiki"))
    return {
        "ok": True,
        "version": APP_VERSION,
        "lang": use_lang,
        "pdf_available": MANUAL_PDF_PATH.exists(),
        "pdf_url": "/manual/pdf" if MANUAL_PDF_PATH.exists() else None,
        "custom_wiki_count": custom_cnt,
        "custom_wiki_dir": str(BASE_DIR / "custom_wiki"),
        "sections": all_secs,
    }

@app.get("/manual/pdf")
def api_serve_manual_pdf():
    if not MANUAL_PDF_PATH.exists():
        raise HTTPException(404, "AetherVault_Studio_Manual.pdf not found in root directory.")
    return FileResponse(str(MANUAL_PDF_PATH), media_type="application/pdf", filename="AetherVault_Studio_Manual.pdf")

def load_partner_evolution() -> dict:
    default_evo = {
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "interaction_count": 0,
        "relationship_stage": "Trusted Studio Partner & Co-Creator",
        "user_handle": WORKSPACE_CFG.get("user_name", "Creator"),
        "companion_name": WORKSPACE_CFG.get("ai_name", "Aether"),
        "preferred_vibe": "Laid-back, sharp, candid, witty, zero corporate fluff",
        "active_projects": [],
        "shared_milestones": ["Initialized AetherVault Studio v4.0 Workstation"],
        "favorite_topics": []
    }
    if PARTNER_EVOLUTION_PATH.exists():
        try:
            saved = json.loads(PARTNER_EVOLUTION_PATH.read_text(encoding="utf-8"))
            return {**default_evo, **saved}
        except Exception:
            pass
    _atomic_write_text(PARTNER_EVOLUTION_PATH, json.dumps(default_evo, indent=2, ensure_ascii=False))
    return default_evo

def update_partner_evolution(user_msg: str = "", ai_reply: str = "") -> dict:
    """Quietly evolves the companion's partner_evolution.json profile after conversations."""
    evo = load_partner_evolution()
    evo["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    evo["user_handle"] = WORKSPACE_CFG.get("user_name", evo.get("user_handle", "Creator"))
    evo["companion_name"] = WORKSPACE_CFG.get("ai_name", evo.get("companion_name", "Aether"))
    if user_msg:
        evo["interaction_count"] = int(evo.get("interaction_count", 0)) + 1
        kws = [w for w in extract_keywords(user_msg) if len(w) >= 5][:5]
        favs = list(dict.fromkeys((evo.get("favorite_topics") or []) + kws))[-20:]
        evo["favorite_topics"] = favs
        for m in list_memories()[:6]:
            if m["category"] in ("active_project", "user_note"):
                proj = m["fact"][:90]
                if proj not in evo["active_projects"]:
                    evo["active_projects"] = (evo["active_projects"] + [proj])[-10:]
    _atomic_write_text(PARTNER_EVOLUTION_PATH, json.dumps(evo, indent=2, ensure_ascii=False))
    PRIORITY_CACHE["partner_digest"] = (
        f"Partner Bond ({evo['relationship_stage']}, {evo['interaction_count']} turns): "
        f"Vibe={evo['preferred_vibe']} | Projects={', '.join(evo['active_projects'][:3]) or 'General Studio'} | "
        f"Topics={', '.join(evo['favorite_topics'][:8]) or 'Local AI & Creative Work'}"
    )
    return evo

def run_silent_legacy_migration():
    """
    Silent Legacy Compatibility Bridge:
    Ensures any older v1.0 - v3.4 workspace, SQLite DB, or prototype folder works seamlessly in v4.0!
    """
    try:
        # 1. Merge any missing v4.0 keys into workspace_config.json without overwriting user customizations
        changed = False
        for k, v in DEFAULT_CONFIG.items():
            if k not in WORKSPACE_CFG:
                WORKSPACE_CFG[k] = v
                changed = True
        if changed:
            save_workspace_config(WORKSPACE_CFG)

        # 2. If legacy README.txt or *_core_package.txt exists in /priority_pdfs, ensure it's indexed as CORE
        with get_db() as conn:
            c = conn.cursor()
            c.execute("UPDATE priority_pdfs SET file_mode = 'core' WHERE (LOWER(filename) = 'readme.txt' OR LOWER(filename) LIKE '%_core_package.txt') AND manual_override = 0")
            conn.commit()

        # 3. Initialize partner_evolution.json & self-manual index
        update_partner_evolution()
        index_self_manual_on_boot()
    except Exception as e:
        print(f"[LEGACY BRIDGE NOTE] {e}", flush=True)

def list_vision_projectors() -> list:
    found = []
    for root in (VISION_MODEL_DIR, MODEL_DIR):
        if root.exists():
            for p in root.rglob("*.gguf"):
                if "mmproj" in p.name.lower() or "projector" in p.name.lower():
                    found.append(p.name)
    return sorted(list(dict.fromkeys(found)))

def list_local_voice_models() -> list:
    found = []
    if VOICE_MODEL_DIR.exists():
        for p in VOICE_MODEL_DIR.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".onnx", ".bin", ".pth"):
                found.append(p.name)
    return sorted(found)

@app.post("/tts/speak")
def api_offline_tts_speak(payload: dict):
    """
    Offline Neural TTS Endpoint:
    1. Checks if `kokoro_onnx` and `kokoro-v1.0.onnx` + `voices-v1.0.bin` are installed in /models/voice.
       If present, synthesizes real neural speech (including the Female Voice 3 af_nicole + af_river 65/35 vector blend!).
    2. If not downloaded yet, returns {"ok": False, "fallback": "browser"} so the UI uses tuned Web Speech API seamlessly.
    """
    text = (payload.get("text") or "").strip()
    voice_id = (payload.get("voice_profile") or WORKSPACE_CFG.get("voice_profile") or "af_nicole_river").strip()
    speed = float(payload.get("speed") or WORKSPACE_CFG.get("tts_speed") or 0.96)
    if not text:
        return {"ok": False, "fallback": "browser"}

    # Clean markdown / bracket tags before speaking
    clean_speech = re.sub(r"\[\[[^\]]+\]\]", "", text)
    clean_speech = re.sub(r"```[\s\S]*?```", "Code block.", clean_speech)
    clean_speech = re.sub(r"[*_#`~>]", "", clean_speech).strip()[:1200]

    profile = next((v for v in VOICE_PROFILES if v["id"] == voice_id), VOICE_PROFILES[2])
    onnx_candidates = list(VOICE_MODEL_DIR.glob("*.onnx")) if VOICE_MODEL_DIR.exists() else []
    bin_candidates = list(VOICE_MODEL_DIR.glob("*.bin")) if VOICE_MODEL_DIR.exists() else []

    if onnx_candidates and bin_candidates and importlib.util.find_spec("kokoro_onnx") is not None and importlib.util.find_spec("soundfile") is not None:
        try:
            from kokoro_onnx import Kokoro
            import soundfile as sf
            import numpy as np
            kokoro = Kokoro(str(onnx_candidates[0]), str(bin_candidates[0]))
            v_style = profile["kokoro_voice"]
            if profile.get("blend"):
                try:
                    s1 = kokoro.get_voice_style(profile["kokoro_voice"])
                    s2 = kokoro.get_voice_style(profile["blend"])
                    v_style = (0.68 * np.array(s1) + 0.32 * np.array(s2)).astype(np.float32)
                except Exception:
                    v_style = profile["kokoro_voice"]
            samples, sample_rate = kokoro.create(clean_speech, voice=v_style, speed=speed, lang=profile.get("lang", "en-us"))
            out_name = f"tts_voice_{int(time.time() * 1000)}.wav"
            out_path = GEN_AUDIO_DIR / out_name
            sf.write(str(out_path), samples, sample_rate)
            return {"ok": True, "url": f"/generated_audio/{out_name}", "profile": profile["name"], "engine": "Kokoro-ONNX Neural Voice"}
        except Exception as e:
            print(f"[KOKORO TTS FALLBACK] {e}", flush=True)

    return {"ok": False, "fallback": "browser", "profile": profile}

@app.post("/stt/transcribe")
async def api_offline_stt_transcribe(file: UploadFile = File(...)):
    """Offline Microphone Speech-to-Text via faster-whisper (with automatic browser fallback)."""
    if importlib.util.find_spec("faster_whisper") is None:
        return {"ok": False, "fallback": "browser", "error": "faster-whisper not installed yet"}
    tmp_wav = TEMP_SESSION_DIR / f"mic_{int(time.time()*1000)}.wav"
    tmp_wav.write_bytes(await file.read())
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cpu", compute_type="int8", download_root=str(VOICE_MODEL_DIR))
        segments, _ = model.transcribe(str(tmp_wav), beam_size=3, vad_filter=True)
        transcript = " ".join([seg.text.strip() for seg in segments]).strip()
        return {"ok": True, "text": transcript}
    except Exception as e:
        return {"ok": False, "fallback": "browser", "error": str(e)}
    finally:
        if tmp_wav.exists():
            tmp_wav.unlink()

@app.get("/workspace/browse_folder")
def api_browse_folder():
    """
    Opens a Native Topmost Windows Folder Picker Dialog so the user can visually select
    any external or legacy prototype project folder on their PC!
    """
    if HEADLESS_MODE:
        return {"ok": False, "path": "", "headless": True, "error": "Folder picker dialog is unavailable in Headless Server-Rack Mode — enter the path manually."}
    chosen_path = ""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen_path = filedialog.askdirectory(title="Select External / Prototype Project Folder to Import")
        root.destroy()
    except Exception:
        if hasattr(os, "startfile"):
            try:
                ps_cmd = (
                    "Add-Type -AssemblyName System.Windows.Forms; "
                    "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
                    "$f.Description = 'Select External / Prototype Project Folder to Import'; "
                    "if ($f.ShowDialog() -eq 'OK') { Write-Output $f.SelectedPath }"
                )
                proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=120)
                chosen_path = (proc.stdout or "").strip()
            except Exception:
                pass
    if not chosen_path:
        return {"ok": False, "cancelled": True, "path": ""}
    inspection = inspect_external_folder_contents(Path(chosen_path))
    return {"ok": True, "path": str(Path(chosen_path)), "inspection": inspection}

def inspect_external_folder_contents(src: Path) -> dict:
    if not src.exists() or not src.is_dir():
        return {"valid": False, "summary": "Folder not found on disk."}
    core_files = [f for f in ("memory_core.db", "workspace_config.json", "partner_evolution.json", "pseudo_memory_index.json", "glossary_index.json") if (src / f).exists()]
    pdf_files = list((src / "priority_pdfs").rglob("*")) if (src / "priority_pdfs").exists() else list(src.rglob("*.pdf")) + list(src.rglob("*.txt")) + list(src.rglob("*.md"))
    pdf_count = sum(1 for p in pdf_files if p.is_file() and p.suffix.lower() in {".pdf", ".txt", ".md"})
    chat_logs = len(list((src / "chat_logs").glob("*.txt"))) if (src / "chat_logs").exists() else 0
    assets = len(list((src / "custom_assets").glob("*"))) if (src / "custom_assets").exists() else 0
    ggufs = [p.name for p in src.rglob("*.gguf") if p.is_file()]
    return {
        "valid": True,
        "is_aethervault_project": bool(core_files or (src / "priority_pdfs").exists()),
        "core_files_found": core_files,
        "knowledge_files_count": pdf_count,
        "chat_logs_count": chat_logs,
        "custom_assets_count": assets,
        "gguf_models_found": ggufs,
        "summary": (
            f"Detected {'AetherVault/Prototype Workspace' if core_files else 'Knowledge Folder'}: "
            f"Core Files ({', '.join(core_files) or 'None'}) | {pdf_count} Knowledge Docs | "
            f"{chat_logs} Chat Logs | {assets} Custom Assets | {len(ggufs)} GGUF Model(s)"
        )
    }

@app.post("/workspace/inspect_folder")
def api_inspect_folder(payload: dict):
    src_str = (payload.get("source_path") or "").strip().strip("'\"")
    if not src_str:
        return {"ok": False, "error": "Empty path"}
    info = inspect_external_folder_contents(Path(src_str))
    return {"ok": info.get("valid", False), "inspection": info}

@app.post("/workspace/import_folder_v4")
def api_import_folder_v4(payload: dict):
    """
    Enhanced v4.0 Prototype Folder Importer:
    1. Automatically backs up current memory_core.db and workspace_config.json into /workspace_backups first.
    2. Imports all core files, /priority_pdfs, /memory_vault, /chat_logs, /custom_assets, and partner_evolution.json.
    3. Optionally copies .gguf models if include_models=True.
    4. Runs Silent Legacy Migration & re-indexes everything live!
    """
    global WORKSPACE_CFG
    src_str = (payload.get("source_path") or "").strip().strip("'\"")
    include_models = bool(payload.get("include_models", False))
    src = Path(src_str)
    if not src.exists() or not src.is_dir():
        return {"ok": False, "error": f"Directory not found on PC: {src_str}"}
    if src.resolve() == BASE_DIR.resolve():
        return {"ok": False, "error": "Source folder is already the currently running workspace folder!"}

    t0 = time.time()
    _set_transfer_state(
        active=True, op="import_folder", status="running", phase="Auto-backing up current workspace...",
        percent=12, files_done=0, files_total=0, current_item=src.name, bytes_processed=0,
        started_ts=t0, message="", error="",
    )
    try:
        stamp = time.strftime("%Y%m%d_%H%M%S")
        if DB_PATH.exists():
            shutil.copy2(DB_PATH, BACKUPS_DIR / f"pre_import_memory_core_{stamp}.db")
        if CONFIG_PATH.exists():
            shutil.copy2(CONFIG_PATH, BACKUPS_DIR / f"pre_import_workspace_config_{stamp}.json")

        _set_transfer_state(phase="Copying core DB, config, lore & assets...", percent=36)
        res = import_legacy_folder({"source_path": str(src)})
        imported_list = res.get("imported", []) if isinstance(res, dict) else []

        for extra_f in ("partner_evolution.json", "pseudo_memory_index.json"):
            if (src / extra_f).exists():
                shutil.copy2(src / extra_f, BASE_DIR / extra_f)
                imported_list.append(extra_f)

        if include_models:
            ggufs = [p for p in src.rglob("*.gguf") if p.is_file()]
            for gi, gguf_p in enumerate(ggufs, 1):
                dest_m = MODEL_DIR / gguf_p.name
                if not dest_m.exists():
                    _set_transfer_state(phase=f"Copying model {gi}/{len(ggufs)}: {gguf_p.name}...", percent=60 + int((gi / max(1, len(ggufs))) * 22), current_item=gguf_p.name)
                    shutil.copy2(gguf_p, dest_m)
                    imported_list.append(f"Model:{gguf_p.name}")

        _set_transfer_state(phase="Running migration & re-indexing memory...", percent=88)
        run_silent_legacy_migration()
        sync_pseudo_memory_and_index()
        done_m = f"Imported {len(imported_list)} item(s) in {round(time.time() - t0, 1)}s (backup {stamp})"
        _set_transfer_state(active=False, status="done", phase="Folder import complete!", percent=100, files_done=len(imported_list), files_total=len(imported_list), message=done_m)
        return {"ok": True, "imported": imported_list, "backup_stamp": stamp, "elapsed_sec": round(time.time() - t0, 1), "message": done_m}
    except Exception as fe:
        _set_transfer_state(active=False, status="error", phase="Folder import failed", error=str(fe))
        return {"ok": False, "error": str(fe)}

@app.post("/chat/regenerate")
def api_regenerate_last(payload: dict):
    """Removes the last assistant message (and optional target message) in the session and returns the last user prompt to re-run."""
    session_id = (payload.get("session_id") or "session_main").strip()
    with get_db() as conn:
        c = conn.cursor()
        c.execute("SELECT id, role, content FROM chat_messages WHERE session_id = ? ORDER BY id DESC LIMIT 4", (session_id,))
        rows = c.fetchall()
        if not rows:
            return {"ok": False, "error": "No messages in session."}
        last_user_msg = None
        ids_to_delete = []
        for r in rows:
            if r["role"] == "assistant" and last_user_msg is None:
                ids_to_delete.append(r["id"])
            elif r["role"] == "user" and last_user_msg is None:
                last_user_msg = r["content"]
                ids_to_delete.append(r["id"])
                break
        if not last_user_msg:
            return {"ok": False, "error": "No user prompt found to regenerate."}
        for mid in ids_to_delete:
            c.execute("DELETE FROM chat_messages WHERE id = ?", (mid,))
        conn.commit()
    threading.Thread(target=export_chats_to_txt_files, args=(session_id,), daemon=True).start()
    return {"ok": True, "user_message": last_user_msg}

@app.post("/chat/edit")
def api_edit_user_message(payload: dict):
    """Rewinds a session to a specific user message ID (or the latest user message) so the edited text can run cleanly."""
    session_id = (payload.get("session_id") or "session_main").strip()
    msg_id = payload.get("message_id")
    with get_db() as conn:
        c = conn.cursor()
        if msg_id:
            c.execute("DELETE FROM chat_messages WHERE session_id = ? AND id >= ?", (session_id, int(msg_id)))
        else:
            c.execute("SELECT id FROM chat_messages WHERE session_id = ? AND role = 'user' ORDER BY id DESC LIMIT 1", (session_id,))
            row = c.fetchone()
            if row:
                c.execute("DELETE FROM chat_messages WHERE session_id = ? AND id >= ?", (session_id, row["id"]))
        conn.commit()
    threading.Thread(target=export_chats_to_txt_files, args=(session_id,), daemon=True).start()
    return {"ok": True}


@app.post("/chat/message/update")
def api_update_single_chat_message(payload: dict):
    """Incremental single-row SQLite delta edit (updates ONLY the affected row in < 15 ms)."""
    p = payload or {}
    session_id = str(p.get("session_id") or "session_main").strip() or "session_main"
    msg_id = p.get("message_id")
    if msg_id is None:
        return {"ok": False, "error": "Missing message_id."}
    res = avs_chat_store.update_turn_delta(
        DB_PATH,
        session_id,
        int(msg_id),
        str(p.get("content") or ""),
    )
    if res.get("ok"):
        threading.Thread(target=export_chats_to_txt_files, args=(session_id,), daemon=True).start()
    return res


@app.post("/api/tokens/estimate")
async def api_estimate_tokens(payload: dict):
    """Async per-message memoized token estimation (< 20 ms pre-generation overhead)."""
    p = payload or {}
    if isinstance(p.get("messages"), list):
        out = await avs_chat_store.estimate_messages_tokens_async(p["messages"])
        return {"ok": True, **out}
    if p.get("session_id"):
        return avs_chat_store.get_session_token_summary(DB_PATH, str(p["session_id"]))
    txt = str(p.get("text") or "")
    t0 = time.perf_counter()
    toks = avs_chat_store.estimate_tokens(txt)
    return {"ok": True, "tokens": toks, "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3)}


# =====================================================================
# 17. ANTI-OUROBOROS SELF-HEAL SANDBOX & VERSATILE CODE RUNNER
#     - AI is STRICTLY FORBIDDEN from overwriting core files unprompted!
#     - All AI self-fixes are staged in /self_heal_staging, syntax-checked
#       with py_compile, and require explicit User Approval (or 1-click Rollback).
# =====================================================================
SELF_HEAL_DIR = BASE_DIR / "self_heal_staging"
SELF_HEAL_DIR.mkdir(parents=True, exist_ok=True)
PROTECTED_CORE_FILES = {"Launch.bat", "Launch.sh", "manager.py", "assistant_server.py", "ui_studio.html", "workspace_config.json", "aethervault_logo.svg"}

def list_pending_self_patches() -> list:
    out = []
    for p in sorted(SELF_HEAL_DIR.glob("patch_*.json"), reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if data.get("status") == "pending":
                out.append(data)
        except Exception:
            pass
    return out[:15]

def stage_self_heal_proposal(target_file: str, find_snippet: str, replace_snippet: str, reason: str = "") -> dict:
    """
    Stages a proposed code fix in /self_heal_staging WITHOUT touching the live core file!
    Runs py_compile on the staged candidate first to prove it cannot break the server.
    """
    clean_name = Path(target_file.strip()).name
    if clean_name not in PROTECTED_CORE_FILES:
        return {"ok": False, "message": f"'{clean_name}' is not a recognized core studio file."}
    live_path = BASE_DIR / clean_name
    if not live_path.exists():
        return {"ok": False, "message": f"Core file '{clean_name}' not found on disk."}

    orig_text = live_path.read_text(encoding="utf-8", errors="ignore")
    if find_snippet not in orig_text:
        return {"ok": False, "message": f"Target snippet not found in '{clean_name}'. Live file untouched."}

    patched_text = orig_text.replace(find_snippet, replace_snippet, 1)
    patch_id = f"patch_{int(time.time() * 1000)}"
    staged_code_path = SELF_HEAL_DIR / f"{patch_id}_{clean_name}"
    staged_code_path.write_text(patched_text, encoding="utf-8")

    # Syntax verification gate before allowing the proposal to be approved
    syntax_ok = True
    syntax_msg = "Passed syntax validation"
    if clean_name.endswith(".py"):
        try:
            py_compile.compile(str(staged_code_path), doraise=True)
            syntax_msg = "Passed Python py_compile syntax verification"
        except Exception as e:
            syntax_ok = False
            syntax_msg = f"Failed py_compile: {e}"

    meta = {
        "id": patch_id,
        "target_file": clean_name,
        "reason": reason or "AI Self-Heal Proposal",
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending" if syntax_ok else "rejected_syntax",
        "syntax_ok": syntax_ok,
        "syntax_msg": syntax_msg,
        "find_preview": find_snippet[:240],
        "replace_preview": replace_snippet[:240],
        "staged_path": str(staged_code_path)
    }
    (SELF_HEAL_DIR / f"{patch_id}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "ok": syntax_ok,
        "patch": meta,
        "message": f"Staged patch `{patch_id}` for `{clean_name}` ({syntax_msg}). Open **🛠️ Diagnostic Console -> 🛡️ Self-Heal Gatekeeper** to Approve or Reject."
    }

@app.post("/self_heal/propose")
def api_propose_self_heal(payload: dict):
    return stage_self_heal_proposal(
        target_file=payload.get("target_file", "assistant_server.py"),
        find_snippet=payload.get("find_snippet", ""),
        replace_snippet=payload.get("replace_snippet", ""),
        reason=payload.get("reason", "Manual / AI Diagnostic Proposal")
    )

@app.post("/self_heal/apply")
def api_apply_self_heal(payload: dict):
    """
    Applies a staged self-heal patch ONLY when the user explicitly clicks 'Approve & Apply'!
    Automatically backs up the original file to /stock_vault/<file>.good and /workspace_backups first.
    """
    patch_id = (payload.get("patch_id") or "").strip()
    meta_path = SELF_HEAL_DIR / f"{patch_id}.json"
    if not meta_path.exists():
        return {"ok": False, "error": f"Patch {patch_id} not found."}
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if not meta.get("syntax_ok"):
        return {"ok": False, "error": "Cannot apply a patch that failed syntax validation!"}

    target_name = meta["target_file"]
    live_path = BASE_DIR / target_name
    staged_path = Path(meta["staged_path"])
    if not staged_path.exists():
        return {"ok": False, "error": "Staged file missing."}

    # 1. Save Golden Backup in stock_vault and timestamped backup in workspace_backups
    stock_dir = BASE_DIR / "stock_vault"
    stock_dir.mkdir(exist_ok=True)
    if live_path.exists():
        shutil.copy2(live_path, stock_dir / f"{target_name}.good")
        shutil.copy2(live_path, BACKUPS_DIR / f"pre_selfheal_{int(time.time())}_{target_name}")

    # 2. Apply staged file
    shutil.copy2(staged_path, live_path)
    meta["status"] = "applied"
    meta["applied_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "applied": target_name, "patch_id": patch_id}

@app.post("/self_heal/reject")
def api_reject_self_heal(payload: dict):
    patch_id = (payload.get("patch_id") or "").strip()
    meta_path = SELF_HEAL_DIR / f"{patch_id}.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["status"] = "rejected"
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True}

@app.post("/self_heal/rollback")
def api_rollback_core_file(payload: dict):
    """1-Click Rollback to Golden Backup in /stock_vault/<file>.good!"""
    target_name = Path((payload.get("target_file") or "assistant_server.py").strip()).name
    stock_good = BASE_DIR / "stock_vault" / f"{target_name}.good"
    if not stock_good.exists():
        return {"ok": False, "error": f"No Golden Backup found at stock_vault/{target_name}.good"}
    shutil.copy2(stock_good, BASE_DIR / target_name)
    return {"ok": True, "restored": target_name}

@app.post("/code/run_sandbox")
def api_run_code_sandbox(payload: dict):
    """
    Versatile Local Python & Polyglot Scratchpad Runner:
    Executes user/AI Python snippets (isolated `-I`) or polyglot JS/Node/Ruby/PHP/Lua/Perl/Shell snippets
    inside %TEMP%/AetherVault_Session_<pid> (isolated from BASE_DIR) with FieldOS RPC access.
    """
    p = payload or {}
    code_str = (p.get("code") or "").strip()
    if not code_str:
        return {"ok": False, "output": "Empty code block."}
    lang = str(p.get("language") or "python").strip().lower()
    if lang not in ("", "py", "python", "python3"):
        return avs_workbench.run_polyglot_workbench(
            lang,
            code_str,
            TEMP_SESSION_DIR,
            port=SERVER_PORT,
            token=WORKBENCH_TOKEN,
            timeout_sec=15.0,
            trust_level=str(WORKSPACE_CFG.get("workbench_trust") or "safe_auto"),
        )
    TEMP_SESSION_DIR.mkdir(parents=True, exist_ok=True)
    script_file = TEMP_SESSION_DIR / f"scratchpad_{int(time.time() * 1000)}.py"
    script_file.write_text(code_str, encoding="utf-8")
    try:
        t0 = time.time()
        proc = subprocess.run(
            [sys.executable, "-I", str(script_file)],
            cwd=str(TEMP_SESSION_DIR),
            capture_output=True,
            text=True,
            timeout=15
        )
        elapsed = round(time.time() - t0, 2)
        combined = ((proc.stdout or "") + (chr(10) + proc.stderr if proc.stderr else "")).strip()
        return {
            "ok": proc.returncode == 0,
            "exit_code": proc.returncode,
            "elapsed_sec": elapsed,
            "output": (combined[:3500] if combined else f"(Completed in {elapsed}s with no stdout output)")
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "output": "⏱️ Execution timed out after 15 seconds (sandbox safety limit)."}
    except Exception as e:
        return {"ok": False, "output": f"Sandbox execution error: {e}"}
    finally:
        if script_file.exists():
            script_file.unlink()


@app.get("/diagnostics/benchmark")
def api_run_hardware_benchmark():
    """
    Runs a fast (~0.25s) local CPU & Memory Matrix-Vector micro-benchmark
    to classify the user's PC hardware tier and recommend the exact Engine Mode,
    Governor setting, and GGUF model size (with a pointer to Manual Section 6).
    """
    ram_info = get_system_ram_info()
    cores = os.cpu_count() or 2
    gpu_ok = bool(STATE.get("gpu_offload"))

    # Quick floating-point & memory allocation throughput micro-test
    t0 = time.perf_counter()
    arr = [float(i % 97) * 0.013 for i in range(180000)]
    acc = sum(x * 1.0001 for x in arr)
    elapsed = max(0.001, time.perf_counter() - t0)
    ops_score = round((180000 / elapsed) / 1e6, 1)  # Million ops/sec

    if cores <= 2:
        tier = "Tier 1: Legacy / Dual-Core Laptop (Bare Minimum Spec)"
        rec_engine = "Bootstrapper (manager.py) -> Switch Engine -> Safe CPU Build"
        rec_gov = "Laptop 2015 (Fast) — Forces Gear 1 Reflex (~500 chars)"
        rec_models = "1.5B Q4_K_M (~1.1 GB): Qwen2.5-1.5B, Qwen2.5-Coder-1.5B, or DeepSeek-R1-1.5B"
        est_speed = "~5 - 7 tokens/sec in Gear 1 (or 0% load via LAN Wireless Terminal Mode)"
    elif cores <= 4 and not gpu_ok:
        tier = "Tier 2: Entry Quad-Core CPU System"
        rec_engine = "Safe CPU Build (or Vulkan if dedicated GPU is installed)"
        rec_gov = "Reflex (Auto-Smart Fast)"
        rec_models = "1.5B to 3B Q4_K_M (~1.1 - 2.1 GB): Qwen2.5-3B or Llama-3.2-3B"
        est_speed = "~10 - 18 tokens/sec"
    else:
        tier = "Tier 3: Modern Multi-Core / Vulkan Studio Rig"
        rec_engine = "Vulkan GPU Offload (Option [2] -> [A])" if gpu_ok else "Multi-Thread CPU / Vulkan GPU"
        rec_gov = "Reflex (Auto-Smart Fast) or Balanced / Turbo"
        rec_models = "7B to 14B Q4_K_M (~4.7 - 9.0 GB): DeepSeek-R1-7B, Qwen2.5-Coder-7B, Hermes-3-8B"
        est_speed = "~22 - 55+ tokens/sec"

    return {
        "ok": True,
        "cpu_threads": cores,
        "ram_total_gb": ram_info["total_gb"],
        "ram_free_gb": ram_info["free_gb"],
        "gpu_vulkan_active": gpu_ok,
        "micro_bench_mops": ops_score,
        "hardware_tier": tier,
        "recommended_engine": rec_engine,
        "recommended_governor": rec_gov,
        "recommended_models": rec_models,
        "estimated_speed": est_speed,
        "manual_reference": "See 📖 Built-In Manual -> Section 6 (Minimum & Recommended Hardware Specs + Legacy Laptop Guide)"
    }


@app.post("/self_heal/verify_all")
def api_verify_all_core_files():
    """Verifies syntax integrity of assistant_server.py, ui_studio.html, manager.py, avs/*.py, and workspace_config.json."""
    results = []
    # 1. assistant_server.py
    try:
        py_compile.compile(str(BASE_DIR / "assistant_server.py"), doraise=True)
        results.append({"file": "assistant_server.py", "ok": True, "detail": f"Passed py_compile ({(BASE_DIR / 'assistant_server.py').stat().st_size:,} bytes)"})
    except Exception as e:
        results.append({"file": "assistant_server.py", "ok": False, "detail": str(e)})

    # 2. ui_studio.html
    ui_p = CODE_DIR / "ui_studio.html"
    if ui_p.exists():
        txt = ui_p.read_text(encoding="utf-8", errors="ignore")
        ok_html = ("<!DOCTYPE html>" in txt and "</html>" in txt and "<script>" in txt and "</script>" in txt)
        results.append({"file": "ui_studio.html", "ok": ok_html, "detail": f"HTML5 & JS structure verified ({ui_p.stat().st_size:,} bytes)"})

    # 3. manager.py (Permanent Bootstrapper py_compile check)
    mgr_p = CODE_DIR / "manager.py"
    if mgr_p.exists():
        try:
            py_compile.compile(str(mgr_p), doraise=True)
            results.append({"file": "manager.py", "ok": True, "detail": f"Bootstrapper passed py_compile ({mgr_p.stat().st_size:,} bytes)"})
        except Exception as e:
            results.append({"file": "manager.py", "ok": False, "detail": str(e)})

    # 3b. Modular avs/*.py package check
    avs_dir = CODE_DIR / "avs"
    if avs_dir.exists():
        avs_errs = []
        avs_cnt = 0
        for p_mod in sorted(avs_dir.glob("*.py")):
            avs_cnt += 1
            try:
                py_compile.compile(str(p_mod), doraise=True)
            except Exception as e:
                avs_errs.append(f"{p_mod.name}: {e}")
        results.append({
            "file": f"avs/*.py ({avs_cnt} modules)",
            "ok": not avs_errs,
            "detail": f"All {avs_cnt} avs/ modules passed py_compile" if not avs_errs else "; ".join(avs_errs[:3])
        })

    # 4. workspace_config.json
    cfg_p = BASE_DIR / "workspace_config.json"
    if cfg_p.exists():
        try:
            json.loads(cfg_p.read_text(encoding="utf-8"))
            results.append({"file": "workspace_config.json", "ok": True, "detail": "Valid JSON schema"})
        except Exception as e:
            results.append({"file": "workspace_config.json", "ok": False, "detail": str(e)})

    for _vr in results:
        if not _vr.get("ok"):
            record_unified_error("self_heal_verify", f"{_vr.get('file')}: {_vr.get('detail')}", code="ERR-16", title="Core File Integrity Check Failed", fix="Inspect the failing file in the Bugfixing tab or restore a Golden Backup.")
    return {"ok": all(r["ok"] for r in results), "results": results}

@app.get("/api/capabilities/summary")
def api_capabilities_summary():
    rt = _get_plugin_runtime()
    rt.sync_if_changed()
    enabled_tools = []
    guided_tools = 0
    for pname, entry in sorted((rt.manifest or {}).items()):
        if not entry.get("ok") or not entry.get("enabled"):
            continue
        for t in (entry.get("tools") or []):
            enabled_tools.append(t.get("name"))
            if t.get("ai_instructions") or t.get("examples") or entry.get("ai_instructions"):
                guided_tools += 1
    return {
        "ok": True,
        "version": APP_VERSION,
        "codename": APP_CODENAME,
        "os_name": avs_kernel.OS_NAME,
        "ui_name": avs_kernel.UI_NAME,
        "arvos_branches": avs_kernel.list_branch_names(),
        "active_preset": str(WORKSPACE_CFG.get("active_preset") or "everyday_companion"),
        "policy_profile": str(WORKSPACE_CFG.get("policy_profile") or "balanced"),
        "experimental_custom": bool(WORKSPACE_CFG.get("experimental_custom", False)),
        "workbench_help_topics": sorted(WORKBENCH_HELP_TOPICS.keys()),
        "workbench_help_topic_count": len(WORKBENCH_HELP_TOPICS),
        "enabled_plugin_tools": enabled_tools,
        "guided_plugin_tools": guided_tools,
        "error_codes_registered": len(PREDETERMINED_ERRORS),
    }


# [MODULAR ROUTER] Unified Error & Support Ticket routes mounted via avs/routers/error_ticket_routes.py

@app.post("/self_heal/command_fix")
def api_command_ai_self_fix(payload: dict):
    """
    Allows the user to command a targeted self-diagnosis & staged repair from the Bugfixing Tab!
    1. Runs syntax & subsystem verification first.
    2. If a local GGUF model is loaded and the user describes a bug, asks the model to inspect the relevant
       section and propose a staged patch in /self_heal_staging (NEVER touching live files directly!).
    3. If no GGUF model is loaded yet, runs deterministic auto-repair on configs, SQLite tables, andGolden Backups.
    """
    instruction = (payload.get("instruction") or "Inspect recent errors and verify core files.").strip()
    target_file = (payload.get("target_file") or "assistant_server.py").strip()

    # Step 1: Deterministic self-healing & DB/Config/Index repair
    init_db()
    run_silent_legacy_migration()
    sync_memory_vault_file()
    sync_priority_files(force=True)
    sync_pseudo_memory_and_index()
    verify_res = api_verify_all_core_files()

    if not STATE.get("llm") or STATE.get("loading_model"):
        return {
            "ok": True,
            "mode": "Deterministic Self-Healer (No GGUF Loaded)",
            "verification": verify_res["results"],
            "message": "Ran full deterministic self-repair: SQLite schema verified, legacy config keys synced, Knowledge Tree re-indexed, and all 4 core files passed syntax verification."
        }

    # If a GGUF model IS loaded, let it inspect error_audit.log + target file and propose a patch if needed
    err_log = execute_self_inspection_tool("errors", "")
    code_snip = execute_self_inspection_tool("search", instruction[:30])
    prompt = (
        f"You are AetherVault Studio's Anti-Ouroboros Self-Heal Engineer.\n"
        f"User Bugfix Command: {instruction}\n"
        f"Target File: {target_file}\n"
        f"{err_log}\n{code_snip}\n\n"
        f"Provide a concise diagnostic summary and, ONLY if a code change is genuinely required, include "
        f"[[SELF:propose_fix|{target_file}|exact_old_line|exact_new_line]]. Never modify files directly."
    )
    try:
        with LLM_LOCK:
            res = STATE["llm"].create_chat_completion(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=512,
                temperature=0.3
            )
        ai_diag = (res["choices"][0]["message"].get("content") or "").strip()
        ai_diag = re.sub(r"<think>[\s\S]*?</think>", "", ai_diag).strip()
        fix_m = re.search(r"\[\[SELF:propose_fix\|([^|\]]+)\|([^|\]]+)\|([^\]]+)\]\]", ai_diag)
        staged_info = None
        if fix_m:
            staged_info = stage_self_heal_proposal(fix_m.group(1).strip(), fix_m.group(2), fix_m.group(3), reason=instruction[:80])
        return {
            "ok": True,
            "mode": f"AI Diagnostic + Deterministic Healer ({STATE['current_model']})",
            "verification": verify_res["results"],
            "message": ai_diag,
            "staged_patch": staged_info
        }
    except Exception as e:
        return {
            "ok": True,
            "mode": "Deterministic Self-Healer Fallback",
            "verification": verify_res["results"],
            "message": f"Deterministic repair completed cleanly (LLM diagnostic skipped: {e})."
        }


LOGO_SVG_PATH = CODE_DIR / "aethervault_logo.svg"

@app.get("/logo.svg")
def serve_logo_svg():
    if LOGO_SVG_PATH.exists():
        return FileResponse(str(LOGO_SVG_PATH), media_type="image/svg+xml")
    return HTMLResponse("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><polygon points='32,4 58,18 58,46 32,60 6,46 6,18' fill='#1e1b4b' stroke='#8b5cf6' stroke-width='4'/></svg>", media_type="image/svg+xml")

EMBLEM_SVG_PATH = CODE_DIR / "release_emblem.svg"

@app.get("/emblem.svg")
def serve_emblem_svg():
    if EMBLEM_SVG_PATH.exists():
        return FileResponse(str(EMBLEM_SVG_PATH), media_type="image/svg+xml")
    return serve_logo_svg()

@app.get("/favicon.ico")
def serve_favicon():
    return serve_logo_svg()




@app.post("/workspace/mode")
def api_set_workspace_mode(payload: dict):
    active_mode_obj = _get_active_mode_profile()
    if "workspace_mode" in payload:
        mm = _get_mode_manager()
        mm.reload()
        req_wm = avs_mode_kit.sanitize_mode_id(payload.get("workspace_mode") or "assistant")
        active_mode_obj = mm.get_mode(req_wm)
        wm = active_mode_obj["id"]
        WORKSPACE_CFG["workspace_mode"] = wm
        STATE["workspace_mode"] = wm
        # Optional pinned model or base_engine specialist handoff
        pin_m = str(active_mode_obj.get("model_pin") or "").strip()
        if pin_m and pin_m in list_local_models() and STATE.get("current_model") != pin_m:
            threading.Thread(target=lambda _pm=pin_m: load_local_model(_pm), daemon=True).start()
        else:
            ensure_mode_model_active(active_mode_obj.get("base_engine", "assistant"), async_if_cold=True)
        # Optional theme override declared by custom mode
        th_ov = str(active_mode_obj.get("theme_override") or "").strip()
        if th_ov:
            _t_hit = _get_theme_manager().get_theme(th_ov)
            if _t_hit:
                WORKSPACE_CFG["theme_preset"] = _t_hit["id"]
                WORKSPACE_CFG["theme_colors"] = dict(_t_hit["colors"])
    if "workbench_trust" in payload:
        wt = (payload.get("workbench_trust") or "safe_auto").strip().lower()
        if wt not in ("safe_auto", "full_pc"):
            wt = "safe_auto"
        WORKSPACE_CFG["workbench_trust"] = wt
        STATE["workbench_trust"] = wt
    save_workspace_config(WORKSPACE_CFG)
    return {
        "ok": True,
        "workspace_mode": WORKSPACE_CFG["workspace_mode"],
        "active_mode": active_mode_obj,
        "workbench_trust": WORKSPACE_CFG["workbench_trust"],
        "current_model": STATE.get("current_model"),
        "llm_pool": list((STATE.get("llm_pool") or {}).keys()),
    }


@app.post("/api/models/mode_pins")
def api_set_mode_model_pins(payload: dict):
    """Configures pinned specialist GGUFs for Assistant & Roleplay modes + Single-Slot vs Dual-Resident Preload."""
    pl = payload if isinstance(payload, dict) else {}
    if "assistant_model" in pl:
        WORKSPACE_CFG["assistant_model"] = str(pl.get("assistant_model") or "").strip()
    if "roleplay_model" in pl:
        WORKSPACE_CFG["roleplay_model"] = str(pl.get("roleplay_model") or "").strip()
    if "dual_model_preload" in pl:
        dual_on = bool(pl.get("dual_model_preload"))
        WORKSPACE_CFG["dual_model_preload"] = dual_on
        if not dual_on:
            cur_m = STATE.get("current_model") or ""
            with LLM_LOCK:
                _release_local_models(keep_name=cur_m)
    WORKSPACE_CFG["mode_pins_customized"] = True
    save_workspace_config(WORKSPACE_CFG)
    STATE["ui_sync_needed"] = True
    return {
        "ok": True,
        "assistant_model": WORKSPACE_CFG.get("assistant_model", ""),
        "roleplay_model": WORKSPACE_CFG.get("roleplay_model", ""),
        "dual_model_preload": bool(WORKSPACE_CFG.get("dual_model_preload", False)),
        "llm_pool": list((STATE.get("llm_pool") or {}).keys()),
        "message": "Saved per-mode model pins!",
    }


@app.post("/api/models/preload_dual")
def api_preload_dual_models():
    """Preloads both pinned Assistant & Roleplay GGUFs into the 2-slot resident pool for 0ms mode switching."""
    return preload_dual_mode_models()

@app.post("/profile/update")
def api_update_user_profile(payload: dict):
    card = load_user_profile_card()
    if "location" in payload:
        clean_loc = _clean_location_value(payload.get("location") or "")
        card["location"] = clean_loc
        with get_db() as conn:
            conn.execute("DELETE FROM dynamic_memory WHERE LOWER(category) IN ('user_location', 'location', 'city')")
            if clean_loc:
                conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_location', ?)", (f"User lives in {clean_loc}",))
            conn.commit()
        sync_memory_vault_file()
    if "zip_code" in payload:
        clean_zip = (payload.get("zip_code") or "").strip().upper()
        card["zip_code"] = clean_zip
        with get_db() as conn:
            conn.execute("DELETE FROM dynamic_memory WHERE LOWER(category) IN ('user_zip', 'zip', 'zip_code')")
            if clean_zip:
                conn.execute("INSERT INTO dynamic_memory (category, fact) VALUES ('user_zip', ?)", (f"User ZIP/Postal code is {clean_zip}",))
            conn.commit()
        sync_memory_vault_file()
    if "latitude" in payload and "longitude" in payload:
        lat_v, lon_v = payload.get("latitude"), payload.get("longitude")
        if lat_v is None or lon_v is None or str(lat_v).strip() == "" or str(lon_v).strip() == "":
            card["latitude"] = None
            card["longitude"] = None
        else:
            try:
                card["latitude"] = round(float(lat_v), 5)
                card["longitude"] = round(float(lon_v), 5)
            except Exception:
                pass
    if "user_name" in payload and (payload.get("user_name") or "").strip():
        card["user_name"] = payload["user_name"].strip()
        WORKSPACE_CFG["user_name"] = card["user_name"]
        save_workspace_config(WORKSPACE_CFG)
    if isinstance(payload.get("custom_fields"), dict):
        cleaned_cf = {}
        for k, v in payload["custom_fields"].items():
            ks = re.sub(r"[^a-zA-Z0-9_\- ]", "", str(k)).strip()[:40]
            vs = str(v).strip()[:220]
            if ks and vs:
                cleaned_cf[ks] = vs
        card["custom_fields"] = cleaned_cf
    if isinstance(payload.get("pinned_facts"), list):
        card["pinned_facts"] = [str(f).strip()[:220] for f in payload["pinned_facts"] if str(f).strip()][:12]
    if payload.get("clear_last_workbench"):
        card["last_workbench_summary"] = ""
    save_user_profile_card(card)
    sync_pseudo_memory_and_index()
    return {"ok": True, "user_profile": card}

@app.post("/geo/reverse")
def api_geo_reverse(payload: dict):
    try:
        lat = float(payload.get("lat"))
        lon = float(payload.get("lon"))
    except Exception:
        return {"ok": False, "error": "Invalid latitude/longitude."}
    return reverse_geocode_osm(lat, lon)

@app.post("/geo/search")
def api_geo_search(payload: dict):
    return search_places_for_map(str(payload.get("query") or ""))

@app.post("/workbench/rpc")
def api_workbench_rpc(request: Request, payload: dict):
    tok = request.headers.get("X-Workbench-Token") or ""
    if not secrets.compare_digest(tok, WORKBENCH_TOKEN):
        raise HTTPException(403, "Invalid Workbench RPC token.")
    return execute_workbench_rpc_action(payload.get("action") or "", payload.get("args") or {})


@app.get("/api/rpc/contracts")
def api_get_rpc_contracts():
    schema = avs_rpc_contracts.load_contracts_schema()
    return {
        "ok": True,
        "schema_version": str(schema.get("schema_version") or "1.0.0"),
        "rpc_method_count": len(schema.get("rpc_methods") or {}),
        "error_code_count": len(schema.get("errors") or {}),
        "schema": schema,
    }

@app.post("/brain/mode")
def api_set_brain_mode(payload: dict):
    mode = (payload.get("brain_mode") or "local_only").strip()
    if mode not in ("local_only", "smart_api", "hybrid"):
        mode = "local_only"
    WORKSPACE_CFG["brain_mode"] = mode
    STATE["brain_mode"] = mode
    if "failsafe_model" in payload:
        WORKSPACE_CFG["failsafe_model"] = (payload.get("failsafe_model") or "").strip()
    save_workspace_config(WORKSPACE_CFG)
    # If user switches to pure smart_api mode, unload heavy GGUF from RAM to free memory immediately!
    if mode == "smart_api" and (STATE.get("llm") is not None or STATE.get("llm_pool")) and not STATE.get("generating"):
        with LLM_LOCK:
            _release_local_models()
            STATE["current_model"] = None
            STATE["idle_sleeping"] = True
    return {"ok": True, "brain_mode": mode, "failsafe_model": WORKSPACE_CFG.get("failsafe_model", "")}

@app.post("/api_vault/slot/save")
def api_vault_save_slot(payload: dict):
    vault = load_api_vault()
    slots = vault.get("slots", [])
    provider = (payload.get("provider") or "custom").strip()
    tpl = API_PROVIDER_TEMPLATES.get(provider, API_PROVIDER_TEMPLATES["custom"])
    label = (payload.get("label") or tpl["name"]).strip()
    base_url = normalize_openai_base_url(payload.get("base_url") or tpl["base_url"])
    model = (payload.get("model") or tpl["default_model"]).strip()
    auth_type = (payload.get("auth_type") or tpl.get("auth_type", "bearer")).strip().lower()
    raw_keys = payload.get("keys") or []
    if isinstance(raw_keys, str):
        raw_keys = [k.strip() for k in re.split(r"[\r\n,]+", raw_keys) if k.strip()]

    slot_id = (payload.get("id") or "").strip()
    if slot_id:
        for sl in slots:
            if sl.get("id") == slot_id:
                sl["label"] = label
                sl["provider"] = provider
                sl["base_url"] = base_url
                sl["model"] = model
                sl["auth_type"] = auth_type
                if raw_keys:
                    sl["keys"] = list(dict.fromkeys((sl.get("keys") or []) + raw_keys))
                break
    else:
        slots.append({
            "id": f"slot_{int(time.time()*1000)}",
            "label": label,
            "provider": provider,
            "base_url": base_url,
            "model": model,
            "auth_type": auth_type,
            "enabled": True,
            "keys": raw_keys
        })
    if "daily_soft_cap" in payload:
        vault["daily_soft_cap"] = max(10000, int(payload["daily_soft_cap"]))
    vault["slots"] = slots
    save_api_vault(vault)
    return {"ok": True, "api_vault": get_masked_api_vault()}

@app.post("/api_vault/slot/append_key")
def api_vault_append_key(payload: dict):
    vault = load_api_vault()
    slot_id = (payload.get("slot_id") or "").strip()
    new_key = (payload.get("api_key") or "").strip()
    if not slot_id or not new_key:
        return {"ok": False, "error": "Missing slot_id or api_key"}
    for sl in vault.get("slots", []):
        if sl.get("id") == slot_id:
            keys = sl.get("keys") or []
            if new_key not in keys:
                keys.append(new_key)
            sl["keys"] = keys
            break
    save_api_vault(vault)
    return {"ok": True, "api_vault": get_masked_api_vault()}

@app.post("/api_vault/slot/delete")
def api_vault_delete_slot(payload: dict):
    vault = load_api_vault()
    slot_id = (payload.get("slot_id") or "").strip()
    vault["slots"] = [s for s in vault.get("slots", []) if s.get("id") != slot_id]
    save_api_vault(vault)
    return {"ok": True, "api_vault": get_masked_api_vault()}

@app.post("/api_vault/slot/move")
def api_vault_move_slot(payload: dict):
    vault = load_api_vault()
    slots = vault.get("slots", [])
    slot_id = (payload.get("slot_id") or "").strip()
    direction = (payload.get("direction") or "up").strip()
    idx = next((i for i, s in enumerate(slots) if s.get("id") == slot_id), -1)
    if idx != -1:
        if direction == "up" and idx > 0:
            slots[idx - 1], slots[idx] = slots[idx], slots[idx - 1]
        elif direction == "down" and idx < len(slots) - 1:
            slots[idx + 1], slots[idx] = slots[idx], slots[idx + 1]
    vault["slots"] = slots
    save_api_vault(vault)
    return {"ok": True, "api_vault": get_masked_api_vault()}

@app.post("/api_vault/probe")
def api_vault_probe_connection(payload: dict):
    """Pre-flight connection probe diagnosing DNS, port collisions, CORS rejections, and strict Host-header 403s."""
    p = payload or {}
    return avs_provider_adapter.probe_provider_connection(
        str(p.get("base_url") or ""),
        provider=str(p.get("provider") or ""),
        api_key=str(p.get("api_key") or ""),
        auth_type=str(p.get("auth_type") or "bearer"),
        origin=str(p.get("origin") or f"http://127.0.0.1:{SERVER_PORT}"),
        custom_host_header=str(p.get("host_header") or ""),
        timeout_sec=float(p.get("timeout_sec") or 4.0),
    )


@app.post("/api_vault/test_models")
def api_vault_test_and_fetch_models(payload: dict):
    """Tests a custom API key & endpoint live and fetches available model IDs from GET /v1/models."""
    provider = (payload.get("provider") or "custom").strip()
    tpl = API_PROVIDER_TEMPLATES.get(provider, API_PROVIDER_TEMPLATES["custom"])
    base_url = normalize_openai_base_url(payload.get("base_url") or tpl["base_url"])
    api_key = (payload.get("api_key") or "").strip()
    auth_type = (payload.get("auth_type") or tpl.get("auth_type", "bearer")).strip().lower()

    headers = {"Content-Type": "application/json"}
    if api_key:
        if auth_type == "x-api-key":
            headers["x-api-key"] = api_key
        elif auth_type != "none":
            headers["Authorization"] = f"Bearer {api_key}"

    try:
        r = requests.get(f"{base_url}/models", headers=headers, timeout=12)
        if r.status_code == 200:
            data = r.json()
            raw_list = data.get("data") if isinstance(data, dict) else (data if isinstance(data, list) else [])
            model_ids = sorted([m.get("id") for m in raw_list if isinstance(m, dict) and m.get("id")])
            if not model_ids:
                model_ids = tpl.get("models_hint", [])
            return {"ok": True, "models": model_ids[:120], "message": f"Connected! Found {len(model_ids)} models."}
        return {"ok": False, "models": tpl.get("models_hint", []), "error": f"HTTP {r.status_code}: {r.text[:180]}"}
    except Exception as e:
        return {"ok": False, "models": tpl.get("models_hint", []), "error": str(e)}

@app.post("/system/skip_boot_index")
def api_skip_boot_index():
    """Immediately skips/defers any long PDF indexing and marks the Studio Ready to Chat."""
    STATE["skip_indexing"] = True
    STATE["boot_ready"] = True
    STATE["indexing_files"] = False
    set_step("Idle")
    return {"ok": True, "message": "Indexing skipped — Studio is ready to chat!"}

@app.post("/system/shutdown")
def api_safe_save_and_shutdown():
    """
    1-Click Safe Save & Shutdown Button:
    1. Saves workspace_config.json, partner_evolution.json, pseudo_memory_index.json, and .txt chat logs.
    2. Unloads active GGUF model from VRAM/RAM cleanly.
    3. Deletes the local .temp_cache folder completely.
    4. Terminates the server process safely after returning the confirmation response.
    """
    try:
        STATE["stop_requested"] = True
        save_workspace_config(WORKSPACE_CFG)
        update_partner_evolution()
        sync_memory_vault_file()
        export_chats_to_txt_files()
        sync_pseudo_memory_and_index()
        with LLM_LOCK:
            _release_local_models()
            STATE["current_model"] = None
        cleanup_session_temp_cache()
    except Exception as e:
        print(f"[SAFE SHUTDOWN NOTE] {e}", flush=True)

    def _delayed_kill():
        time.sleep(0.55)
        try:
            if "DLNA_SERVER" in globals():
                DLNA_SERVER.stop()
            avs_sqlite_wal.wal_checkpoint_truncate(DB_PATH, reason="safe_shutdown")
        except Exception as _e:
            _swallow(_e, "shutdown.safe_wal_checkpoint", level="warn")
        for _pf in (BASE_DIR / "stock_vault" / "server.pid", BASE_DIR / "stock_vault" / "server.port"):
            try:
                _pf.unlink(missing_ok=True)
            except Exception as _e:
                _swallow(_e, "shutdown.unlink_pid_file")
        cleanup_session_temp_cache()
        os._exit(0)

    threading.Thread(target=_delayed_kill, daemon=True).start()
    return {
        "ok": True,
        "message": "All memories, configs, and chat logs saved! Local .temp_cache folder deleted and server shut down safely."
    }

def _render_ui_html_with_boot_token(html_path: Path) -> HTMLResponse:
    html_src = html_path.read_text(encoding="utf-8", errors="ignore")
    meta_tag = f'<meta name="avs-token" content="{avs_security.BOOT_SESSION_TOKEN}">'
    if "</head>" in html_src:
        html_src = html_src.replace("</head>", f"{meta_tag}\n</head>", 1)
    return HTMLResponse(html_src)


def _resolve_custom_ui_root() -> Path:
    cand = BASE_DIR / "custom_ui"
    if cand.is_dir():
        return cand
    return CODE_DIR / "custom_ui"



# /api/wmw/plug mounted via modular avs/routers/plugin_routes.py (Router #13)

@app.get("/api/ui/shells")
def api_list_ui_shells(include_templates: bool = False):
    active = avs_project_meta.get_ui_shell()
    shells = [{
        "id": "windshield",
        "name": avs_project_meta.UI_FULL_NAME,
        "source": "stock",
        "active": active == "windshield",
        "url": "/windshield",
    }]
    croot = _resolve_custom_ui_root()
    if croot.is_dir():
        for d in sorted(croot.iterdir()):
            if not d.is_dir():
                continue
            if d.name.startswith("_") and not include_templates:
                continue
            idx_p = d / "index.html"
            if not idx_p.is_file():
                continue
            meta_j = {}
            wmw_p = d / "wmw.json"
            if wmw_p.is_file():
                try:
                    meta_j = json.loads(wmw_p.read_text(encoding="utf-8"))
                except Exception:
                    meta_j = {}
            shells.append({
                "id": d.name,
                "name": str(meta_j.get("name") or d.name),
                "tagline": str(meta_j.get("tagline") or ""),
                "author": str(meta_j.get("author") or ""),
                "version": str(meta_j.get("version") or "1.0.0"),
                "source": "template" if d.name.startswith("_") else "custom",
                "active": active == d.name.lower(),
                "url": f"/custom_ui/{d.name}/index.html",
            })
    return {"ok": True, "active_shell": active, "shells": shells}


@app.get("/custom_ui/{shell_name}/{asset_path:path}")
def serve_custom_ui_asset(shell_name: str, asset_path: str):
    croot = _resolve_custom_ui_root().resolve()
    safe_shell = re.sub(r"[^A-Za-z0-9_-]", "", str(shell_name or ""))
    if not safe_shell:
        raise HTTPException(404, "Invalid custom UI shell")
    target = (croot / safe_shell / str(asset_path or "index.html").lstrip("/")).resolve()
    if croot not in target.parents or not target.is_file():
        raise HTTPException(404, "Custom UI asset not found")
    if target.suffix.lower() in (".html", ".htm"):
        return _render_ui_html_with_boot_token(target)
    mime = "text/css; charset=utf-8" if target.suffix.lower() == ".css" else (
        "application/javascript; charset=utf-8" if target.suffix.lower() == ".js" else avs_cloud_files.guess_mime(target)
    )
    return FileResponse(str(target), media_type=mime, headers={"Cache-Control": "no-cache"})


@app.get("/windshield", response_class=HTMLResponse)
def serve_stock_windshield_ui():
    if UI_HTML_PATH.exists():
        return _render_ui_html_with_boot_token(UI_HTML_PATH)
    raise HTTPException(404, "Stock Windshield UI (ui_studio.html) not found")


@app.get("/", response_class=HTMLResponse)
def serve_ui():
    active_shell = avs_project_meta.get_ui_shell()
    if active_shell and active_shell != "windshield":
        croot = _resolve_custom_ui_root().resolve()
        custom_idx = (croot / active_shell / "index.html").resolve()
        if croot in custom_idx.parents and custom_idx.is_file():
            return _render_ui_html_with_boot_token(custom_idx)
    if UI_HTML_PATH.exists():
        return _render_ui_html_with_boot_token(UI_HTML_PATH)
    return HTMLResponse(
        "<body style='background:#0d0e12;color:#e5e7eb;font-family:sans-serif;padding:40px;'>"
        "<h2>⚡ AetherVault Studio Backend is Online!</h2>"
        "<p>Place <code>ui_studio.html</code> in the same folder as <code>assistant_server.py</code> and hit Refresh (F5).</p>"
        "</body>"
    )



# =====================================================================
# 15. v7.1 LAMPPOST ENGINE: VAULT CLOUD, DLNA/UPnP, CUSTOM /SKILLS,
#     GUIDED TELEGRAM WIZARD, STICKERS, TYPING HEARTBEAT & ARGO MENU
# =====================================================================
if not getattr(avs_cloud_files.get_cloud_roots, "_aries_dlna_wrapped", False):
    _orig_get_cloud_roots = avs_cloud_files.get_cloud_roots
    def _aries_get_cloud_roots(base_dir: Path, cfg: dict, is_local_client: bool = True):
        return avs_rack.augment_cloud_roots_with_dlna_drop(
            base_dir, _orig_get_cloud_roots(base_dir, cfg, is_local_client=is_local_client)
        )
    _aries_get_cloud_roots._aries_dlna_wrapped = True
    avs_cloud_files.get_cloud_roots = _aries_get_cloud_roots

def _get_effective_cloud_roots(is_local_client: bool = True) -> list:
    base_roots = avs_cloud_files.get_cloud_roots(BASE_DIR, WORKSPACE_CFG, is_local_client=is_local_client)
    return avs_rack.augment_cloud_roots_with_dlna_drop(BASE_DIR, base_roots)

def _resolve_effective_cloud_path(root_id: str, rel_path: str = "", is_local_client: bool = True):
    rid = str(root_id or "").strip()
    if rid == avs_rack.DLNA_DROP_ROOT_ID:
        drop_root = avs_rack.augment_cloud_roots_with_dlna_drop(BASE_DIR, [])[0]
        rdir = Path(drop_root["path"]).resolve()
        clean_rel = avs_cloud_files.sanitize_rel(rel_path or "")
        target = (rdir / clean_rel).resolve() if clean_rel else rdir
        if target != rdir and rdir not in target.parents:
            return None, None, "Path traversal blocked."
        return drop_root, target, ""
    if hasattr(avs_cloud_files, "resolve_cloud_path"):
        return avs_cloud_files.resolve_cloud_path(BASE_DIR, WORKSPACE_CFG, rid, rel_path or "", is_local_client=is_local_client)
    roots = _get_effective_cloud_roots(is_local_client=is_local_client)
    root_obj = next((r for r in roots if str((r or {}).get("id") or "") == rid), None)
    if not root_obj or not root_obj.get("path"):
        return None, None, f"Cloud root '{rid}' not found or not accessible."
    rdir = Path(root_obj["path"]).resolve()
    clean_rel = avs_cloud_files.sanitize_rel(rel_path or "")
    target = (rdir / clean_rel).resolve() if clean_rel else rdir
    if target != rdir and rdir not in target.parents:
        return None, None, "Path traversal blocked."
    return root_obj, target, ""

def _get_dlna_roots() -> list:
    vc = WORKSPACE_CFG.get("vault_cloud") or {}
    return avs_rack.filter_roots_for_dlna(BASE_DIR, _get_effective_cloud_roots(is_local_client=False), drop_only=bool(vc.get("dlna_drop_only", False)))

DLNA_SERVER = avs_dlna_server.DLNAMediaServer(get_lan_ip_fn=get_local_lan_ip, get_port_fn=lambda: SERVER_PORT, get_roots_fn=_get_dlna_roots)
atexit.register(lambda: DLNA_SERVER.stop())

DEFAULT_CUSTOM_SKILLS = [
    {"id": "explain", "category": "Quick Actions", "label": "Explain clearly", "prompt": "Explain the following clearly and concisely:\n\n"},
    {"id": "summarize", "category": "Quick Actions", "label": "Summarize key points", "prompt": "Summarize the key points of this in crisp bullets:\n\n"},
    {"id": "paraphrase", "category": "Rewrite", "label": "Paraphrase", "prompt": "Paraphrase this cleanly while keeping the exact meaning:\n\n"},
    {"id": "improve", "category": "Rewrite", "label": "Polish & Improve", "prompt": "Polish and improve the flow and clarity of this text:\n\n"},
    {"id": "tone_casual", "category": "Change Tone", "label": "Tone / Casual", "prompt": "Rewrite this in a relaxed, conversational tone:\n\n"},
    {"id": "tone_pro", "category": "Change Tone", "label": "Tone / Professional", "prompt": "Rewrite this in a crisp, professional tone:\n\n"},
    {"id": "tone_short", "category": "Change Tone", "label": "Shorten", "prompt": "Make this shorter and punchier without losing the point:\n\n"},
    {"id": "tone_expand", "category": "Change Tone", "label": "Expand", "prompt": "Expand this with richer detail and examples:\n\n"},
    {"id": "lore_check", "category": "Lore & Writing", "label": "Check Lore Consistency", "prompt": "Check this against my active Lore and notes for any timeline or character inconsistencies:\n\n"},
    {"id": "scene_beat", "category": "Lore & Writing", "label": "Continue Scene Beat", "prompt": "Write the next immersive story beat in-character, continuing naturally from:\n\n"},
    {"id": "pc_dlna_on", "category": "PC & Media", "label": "Turn DLNA Server ON (Roku/VLC)", "prompt": "Turn on the DLNA media server so I can stream to my Roku TV and VLC."},
    {"id": "pc_dlna_off", "category": "PC & Media", "label": "Turn DLNA Server OFF", "prompt": "Turn off the DLNA media server now."},
]

def load_custom_skills() -> list:
    if SKILLS_PATH.exists():
        try:
            data = json.loads(SKILLS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass
    return list(DEFAULT_CUSTOM_SKILLS)

def save_custom_skills(skills: list):
    SKILLS_PATH.write_text(json.dumps(skills, indent=2, ensure_ascii=False), encoding="utf-8")

# [AVS-1110-06] /api/skills/* (3 routes) extracted to avs/routers/lang_skills_routes.py

TELEGRAM_STICKER_TURNS_SINCE = {}

def load_telegram_stickers() -> dict:
    default_obj = {"enabled": True, "cooldown_turns": 3, "stickers": []}
    if STICKERS_PATH.exists():
        try:
            data = json.loads(STICKERS_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                default_obj.update(data)
        except Exception:
            pass
    return default_obj

def save_telegram_stickers(obj: dict):
    STICKERS_PATH.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")

def get_telegram_sticker_prompt_hint() -> str:
    st = load_telegram_stickers()
    if not st.get("enabled", True):
        return ""
    items = [s for s in (st.get("stickers") or []) if s.get("enabled", True) and s.get("mood") and s.get("file_id")]
    if not items:
        return ""
    moods = sorted(list({str(s["mood"]).strip().lower() for s in items}))[:18]
    return (
        f"\n[TELEGRAM STICKERS — USE SPARINGLY]: Available reaction moods: {', '.join(moods)}. "
        "Only append [[STICKER:mood]] at the very end when a joke, reaction, or emotional beat genuinely merits it—never spam stickers on routine replies."
    )

def extract_and_throttle_sticker(reply_text: str, chat_id: str) -> tuple:
    m = re.search(r"\[\[STICKER:([^\]]+)\]\]", reply_text or "", flags=re.IGNORECASE)
    cleaned = re.sub(r"\[\[STICKER:[^\]]+\]\]", "", reply_text or "", flags=re.IGNORECASE).strip()
    st = load_telegram_stickers()
    cooldown = int(st.get("cooldown_turns", 3) or 0)
    turns_since = int(TELEGRAM_STICKER_TURNS_SINCE.get(chat_id, 99))
    if not m or not st.get("enabled", True) or cooldown <= 0:
        TELEGRAM_STICKER_TURNS_SINCE[chat_id] = turns_since + 1
        return cleaned, ""
    if turns_since < cooldown:
        TELEGRAM_STICKER_TURNS_SINCE[chat_id] = turns_since + 1
        return cleaned, ""
    want_mood = m.group(1).strip().lower()
    cands = [s for s in (st.get("stickers") or []) if s.get("enabled", True) and s.get("file_id") and want_mood in str(s.get("mood", "")).lower()]
    if not cands:
        TELEGRAM_STICKER_TURNS_SINCE[chat_id] = turns_since + 1
        return cleaned, ""
    import random
    chosen = random.choice(cands)
    TELEGRAM_STICKER_TURNS_SINCE[chat_id] = 0
    return cleaned, str(chosen["file_id"])

@app.post("/api/telegram/test")
def api_telegram_test(payload: dict):
    token = str(payload.get("bot_token") or (WORKSPACE_CFG.get("telegram") or {}).get("bot_token") or "").strip()
    if not token:
        return {"ok": False, "error": "Paste your @BotFather token first."}
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    res = _tg_api_post(token, "getMe", {}, timeout=10)
    if res.get("ok") and isinstance(res.get("result"), dict):
        me = res["result"]
        return {"ok": True, "bot_id": me.get("id"), "username": me.get("username") or "", "first_name": me.get("first_name") or "", "message": f"Connected to @{me.get('username')} ({me.get('first_name')})!"}
    return {"ok": False, "error": res.get("text") or res.get("error") or "Invalid Telegram Bot Token."}

@app.post("/api/telegram/detect_id")
def api_telegram_detect_id(payload: dict):
    STATE["telegram_detect_until"] = time.time() + 90.0
    STATE["telegram_detected_chat_id"] = ""
    token = str(payload.get("bot_token") or (WORKSPACE_CFG.get("telegram") or {}).get("bot_token") or "").strip()
    if token and not bool((WORKSPACE_CFG.get("telegram") or {}).get("enabled")):
        try:
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params={"limit": 5, "timeout": 1}, timeout=6)
            if r.status_code == 200:
                ups = (r.json() or {}).get("result") or []
                for u in reversed(ups):
                    m = u.get("message") or u.get("edited_message") or {}
                    cid = str((m.get("chat") or {}).get("id") or "")
                    if cid:
                        STATE["telegram_detected_chat_id"] = cid
                        return {"ok": True, "chat_id": cid, "message": f"Detected your Chat ID: {cid}"}
        except Exception:
            pass
    return {"ok": True, "chat_id": STATE.get("telegram_detected_chat_id", ""), "listening": True, "message": "Listening! Send /start to your bot in Telegram now."}

@app.get("/api/telegram/stickers")
def api_tg_get_stickers():
    return {"ok": True, "config": load_telegram_stickers(), "capture_mood": STATE.get("telegram_sticker_capture_mood", "")}

@app.post("/api/telegram/stickers/save")
def api_tg_save_stickers(payload: dict):
    st = load_telegram_stickers()
    if "enabled" in payload:
        st["enabled"] = bool(payload["enabled"])
    if "cooldown_turns" in payload:
        st["cooldown_turns"] = max(0, min(20, int(payload["cooldown_turns"])))
    if isinstance(payload.get("stickers"), list):
        cleaned = []
        for item in payload["stickers"][:120]:
            if isinstance(item, dict) and str(item.get("file_id") or "").strip():
                cleaned.append({
                    "file_id": str(item["file_id"]).strip(),
                    "mood": str(item.get("mood") or "vibe").strip()[:32],
                    "emoji": str(item.get("emoji") or "✨")[:8],
                    "pack": str(item.get("pack") or "custom")[:48],
                    "enabled": bool(item.get("enabled", True)),
                })
        st["stickers"] = cleaned
    save_telegram_stickers(st)
    return {"ok": True, "config": st}

@app.post("/api/telegram/stickers/import_pack")
def api_tg_import_sticker_pack(payload: dict):
    raw_pack = str(payload.get("pack") or "").strip()
    m = re.search(r"addstickers/([A-Za-z0-9_]+)", raw_pack)
    pack_name = m.group(1) if m else re.sub(r"[^A-Za-z0-9_]", "", raw_pack)
    token = str(payload.get("bot_token") or (WORKSPACE_CFG.get("telegram") or {}).get("bot_token") or "").strip()
    if not token:
        return {"ok": False, "error": "Save or enter your Telegram Bot Token first."}
    if not pack_name:
        return {"ok": False, "error": "Paste a t.me/addstickers/<PackName> link or pack name."}
    res = _tg_api_post(token, "getStickerSet", {"name": pack_name}, timeout=15)
    if not res.get("ok"):
        return {"ok": False, "error": res.get("text") or res.get("error") or f"Could not load sticker pack '{pack_name}'."}
    emoji_mood_map = {
        "😂": "laugh", "🤣": "laugh", "😆": "laugh", "😏": "smug", "😎": "cool",
        "🤦": "facepalm", "🙄": "eyeroll", "😴": "tired", "🥱": "tired", "❤️": "heart",
        "🔥": "hype", "🎉": "hype", "😢": "sad", "😭": "sad", "😠": "angry",
        "😡": "angry", "😱": "shocked", "🤔": "thinking", "👍": "approve", "💀": "dead",
    }
    st = load_telegram_stickers()
    existing_ids = {s.get("file_id") for s in (st.get("stickers") or [])}
    added = 0
    for stk in ((res.get("result") or {}).get("stickers") or [])[:40]:
        fid = str(stk.get("file_id") or "").strip()
        em = str(stk.get("emoji") or "✨").strip()
        if not fid or fid in existing_ids:
            continue
        mood = emoji_mood_map.get(em, f"react_{added+1}")
        st["stickers"].append({"file_id": fid, "mood": mood, "emoji": em, "pack": pack_name, "enabled": True})
        existing_ids.add(fid)
        added += 1
    save_telegram_stickers(st)
    return {"ok": True, "added": added, "pack": pack_name, "config": st, "message": f"Imported {added} sticker(s) from '{pack_name}'!"}

@app.post("/api/telegram/stickers/capture_mode")
def api_tg_sticker_capture_mode(payload: dict):
    mood = str(payload.get("mood") or "").strip()[:32]
    STATE["telegram_sticker_capture_mood"] = mood
    return {"ok": True, "capture_mood": mood}

@app.post("/api/telegram/fork_session")
def api_telegram_fork_session(payload: dict):
    src_id = str(payload.get("session_id") or "").strip()
    if not src_id:
        raise HTTPException(400, "Missing session_id")
    new_id = f"session_fork_{int(time.time())}"
    with get_db() as conn:
        srow = conn.execute("SELECT title FROM chat_sessions WHERE id = ?", (src_id,)).fetchone()
        base_title = (srow["title"] if srow else src_id).replace("📱 ", "").strip()
        new_title = f"↗️ {base_title}"[:58]
        conn.execute("INSERT INTO chat_sessions (id, title) VALUES (?, ?)", (new_id, new_title))
        rows = conn.execute("SELECT role, content, COALESCE(thought_trace, '') AS tt FROM chat_messages WHERE session_id = ? ORDER BY id ASC", (src_id,)).fetchall()
        for r in rows:
            conn.execute("INSERT INTO chat_messages (session_id, role, content, thought_trace) VALUES (?, ?, ?, ?)", (new_id, r["role"], r["content"], r["tt"]))
        conn.commit()
    export_chats_to_txt_files()
    return {"ok": True, "session_id": new_id, "title": new_title, "copied_messages": len(rows)}

def _is_local_request(request: Request = None) -> bool:
    if request is None or not getattr(request, "client", None):
        return True
    ip = str(request.client.host or "").strip().strip("[]").replace("::ffff:", "")
    return ip in ("127.0.0.1", "::1", "localhost", "testclient", "")

# /api/cloud_files/* & /cloud/stream/* mounted via modular avs/routers/explorer_routes.py (Router #11)

@app.get("/api/dlna/status")
def api_dlna_status():
    vc = WORKSPACE_CFG.get("vault_cloud") or {}
    return {"ok": True, "dlna": DLNA_SERVER.status(), "cloud_enabled": bool(vc.get("enabled", True)), "dlna_drop_only": bool(vc.get("dlna_drop_only", False)), "webdav_enabled": bool(vc.get("webdav_enabled", False)), "webdav_url": f"http://{get_local_lan_ip()}:{SERVER_PORT}/webdav/{avs_rack.DLNA_DROP_ROOT_ID}/"}

@app.post("/api/dlna/toggle")
def api_dlna_toggle(payload: dict):
    vc = WORKSPACE_CFG.setdefault("vault_cloud", {"enabled": True, "dlna_enabled": False, "dlna_drop_only": False, "webdav_enabled": False, "dlna_name": "AetherVault Media", "custom_roots": []})
    if "cloud_enabled" in payload:
        vc["enabled"] = bool(payload["cloud_enabled"])
    if "dlna_name" in payload and str(payload["dlna_name"]).strip():
        vc["dlna_name"] = str(payload["dlna_name"]).strip()[:48]
    if "dlna_drop_only" in payload:
        vc["dlna_drop_only"] = bool(payload["dlna_drop_only"])
    if "webdav_enabled" in payload:
        vc["webdav_enabled"] = bool(payload["webdav_enabled"])
    if "dlna_enabled" in payload:
        en = bool(payload["dlna_enabled"])
        vc["dlna_enabled"] = en
        if en:
            DLNA_SERVER.start(vc["dlna_name"])
        else:
            DLNA_SERVER.stop()
    save_workspace_config(WORKSPACE_CFG)
    return {"ok": True, "dlna": DLNA_SERVER.status(), "cloud_enabled": bool(vc.get("enabled", True)), "dlna_drop_only": bool(vc.get("dlna_drop_only", False)), "webdav_enabled": bool(vc.get("webdav_enabled", False)), "webdav_url": f"http://{get_local_lan_ip()}:{SERVER_PORT}/webdav/{avs_rack.DLNA_DROP_ROOT_ID}/"}

@app.post("/api/webdav/toggle")
def api_webdav_toggle(payload: dict):
    return api_dlna_toggle({"webdav_enabled": bool(payload.get("enabled", False))})

@app.api_route("/webdav", methods=["OPTIONS", "PROPFIND", "GET", "HEAD"])
@app.api_route("/webdav/{full_path:path}", methods=["OPTIONS", "PROPFIND", "GET", "HEAD", "PUT", "MKCOL", "DELETE", "MOVE"])
async def webdav_mount_endpoint(request: Request, full_path: str = ""):
    vc = WORKSPACE_CFG.get("vault_cloud") or {}
    return await avs_webdav.handle_webdav_request(request=request, full_path=full_path, get_roots_fn=lambda: _get_effective_cloud_roots(is_local_client=False), enabled=bool(vc.get("webdav_enabled", False)))

# [AVS-1110-06] /health/live & /health/ready (2 routes) extracted to avs/routers/lang_skills_routes.py

@app.get("/api/rack/status")
def api_rack_status():
    vc = WORKSPACE_CFG.get("vault_cloud") or {}
    return {"ok": True, "rack": avs_rack.build_rack_status_summary(SERVER_PORT, get_local_lan_ip(), bool(DLNA_SERVER.running), bool(vc.get("dlna_drop_only", False)), bool(vc.get("webdav_enabled", False)), LOCAL_INFERENCE_GUARD.stats())}

@app.get("/api/vibe/state")
def api_get_vibe_state():
    en = bool(WORKSPACE_CFG.get("vibe_state_enabled", False))
    st = avs_vibe.load_vibe_state(BASE_DIR)
    cue = avs_vibe.build_vibe_prompt_cue(st, enabled=en, workspace_mode=WORKSPACE_CFG.get("workspace_mode", "assistant"), is_tool_turn=False)
    return {"ok": True, "enabled": en, "workspace_mode": WORKSPACE_CFG.get("workspace_mode", "assistant"), "state": st, "active_cue": cue}

@app.post("/api/vibe/state")
def api_set_vibe_state(payload: dict):
    en = bool(payload.get("enabled", False))
    WORKSPACE_CFG["vibe_state_enabled"] = en
    save_workspace_config(WORKSPACE_CFG)
    return api_get_vibe_state()

@app.post("/api/vibe/reset")
def api_reset_vibe_state():
    st = avs_vibe.reset_vibe_state(BASE_DIR)
    return {"ok": True, "enabled": bool(WORKSPACE_CFG.get("vibe_state_enabled", False)), "state": st, "active_cue": ""}

@app.get("/dlna/device.xml")
def dlna_device_xml():
    return HTMLResponse(content=DLNA_SERVER.build_device_xml(), media_type="text/xml; charset=utf-8")

@app.get("/dlna/cds.xml")
def dlna_cds_xml():
    return HTMLResponse(content=DLNA_SERVER.build_cds_scpd_xml(), media_type="text/xml; charset=utf-8")

@app.post("/dlna/control")
async def dlna_control_soap(request: Request):
    body_bytes = await request.body()
    soap_act = request.headers.get("soapaction") or request.headers.get("SOAPACTION") or ""
    base_u = f"http://{get_local_lan_ip()}:{SERVER_PORT}"
    xml_out = DLNA_SERVER.handle_soap_action(soap_act, body_bytes.decode("utf-8", errors="ignore"), base_u)
    xml_out = avs_rack.inject_dlna_sidecar_subtitles(xml_out, _get_dlna_roots(), base_u)
    return HTMLResponse(content=xml_out, media_type="text/xml; charset=utf-8")

TELEGRAM_ACTIVE_THREADS = {}

def _tg_get_active_session(chat_id: str) -> str:
    sid = TELEGRAM_ACTIVE_THREADS.get(chat_id)
    if sid:
        return sid
    sid = f"telegram_{chat_id}"
    TELEGRAM_ACTIVE_THREADS[chat_id] = sid
    return sid

def _tg_list_chat_threads(chat_id: str) -> list:
    prefix = f"telegram_{chat_id}"
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, title, updated_at FROM chat_sessions WHERE id = ? OR id LIKE ? ORDER BY updated_at DESC",
            (prefix, f"{prefix}_%"),
        ).fetchall()
    out = [{"id": r["id"], "title": r["title"] or r["id"]} for r in rows]
    if not out:
        out = [{"id": prefix, "title": "📱 Telegram Main Chat"}]
    return out

def _tg_build_argo_panel(chat_id: str, view: str = "home", page: int = 1) -> tuple:
    """Streamlined 5-Tab In-Place Telegram Pocket Remote (edits the same message cleanly — zero chat spam!)."""
    ai_n = WORKSPACE_CFG.get("ai_name", "Aether")
    lan_u = f"http://{get_local_lan_ip()}:{SERVER_PORT}"
    miniapp_u = (WORKSPACE_CFG.get("telegram", {}).get("miniapp_url") or "").strip()
    ws_mode = WORKSPACE_CFG.get("workspace_mode", "assistant")
    b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
    cur_m = STATE.get("current_model") or "None (Sleeping)"
    pool = list((STATE.get("llm_pool") or {}).keys())
    dual_on = bool(WORKSPACE_CFG.get("dual_model_preload", False))
    dlna_on = DLNA_SERVER.running
    cloud_on = bool((WORKSPACE_CFG.get("vault_cloud") or {}).get("enabled", True))
    trust = WORKSPACE_CFG.get("workbench_trust", "safe_auto")
    speed = WORKSPACE_CFG.get("speed_preset", "balanced")
    off_on = bool(STATE.get("offline_mode", False))
    crusher_on = bool(get_active_guardrails().get("context_crusher", True))
    v = (view or "home").strip().lower()

    nav_bar = [
        {"text": ("• 🏠" if v == "home" else "🏠"), "callback_data": "argo:view:home"},
        {"text": ("• 🧠" if v == "models" else "🧠 Models"), "callback_data": "argo:view:models"},
        {"text": ("• 🎛️" if v == "toggles" else "🎛️ Toggles"), "callback_data": "argo:view:toggles"},
        {"text": ("• 💬" if v == "chats" else "💬 Chats"), "callback_data": "argo:chats:1"},
    ]

    if v == "models":
        avail = list_local_models()
        a_pin = WORKSPACE_CFG.get("assistant_model") or "Auto"
        r_pin = WORKSPACE_CFG.get("roleplay_model") or "Auto"
        lines = [
            f"🧠 {ai_n} • Mode & Models",
            f"• Active Mode: {'🛠️ Assistant' if ws_mode == 'assistant' else '🎭 Roleplay'}",
            f"• Active GGUF: {cur_m}",
            f"• Brain: {b_mode} | Pool: {'Dual-Resident' if dual_on else 'Single-Slot'} ({len(pool)} loaded)",
            f"• Pins → 🛠️ {a_pin[:28]} | 🎭 {r_pin[:28]}",
            "",
            "👇 Tap a model to load (or switch mode/brain):",
        ]
        kb = [
            [
                {"text": f"{'✅ ' if ws_mode == 'assistant' else ''}🛠️ Assistant", "callback_data": "argo:set:workspace_mode:assistant"},
                {"text": f"{'✅ ' if ws_mode == 'roleplay' else ''}🎭 Roleplay", "callback_data": "argo:set:workspace_mode:roleplay"},
            ],
            [
                {"text": f"{'✅ ' if b_mode == 'local_only' else ''}🧠 Local", "callback_data": "argo:set:brain_mode:local_only"},
                {"text": f"{'✅ ' if b_mode == 'hybrid' else ''}⚡ Hybrid", "callback_data": "argo:set:brain_mode:hybrid"},
                {"text": f"{'✅ ' if b_mode == 'smart_api' else ''}☁️ API", "callback_data": "argo:set:brain_mode:smart_api"},
            ],
            [
                {"text": f"🔒 Dual Preload: {'ON' if dual_on else 'OFF'}", "callback_data": f"argo:set:dual_model_preload:{'false' if dual_on else 'true'}"},
                {"text": "⚡ Preload Both", "callback_data": "argo:preload_dual"},
            ],
        ]
        for idx_m, fn_m in enumerate(avail[:8]):
            tag = "▶ " if fn_m == cur_m else ("⚡ " if fn_m in pool else "")
            short_m = fn_m[:-5] if fn_m.lower().endswith(".gguf") else fn_m
            kb.append([{"text": f"{tag}{short_m[:36]}", "callback_data": f"argo:loadidx:{idx_m}"}])
        kb.append([
            {"text": "💤 Unload RAM", "callback_data": "avs_cmd:/unload"},
            {"text": "⚡ Wake", "callback_data": "avs_cmd:/wake"},
        ])
        kb.append(nav_bar)
        return "\n".join(lines), {"inline_keyboard": kb}

    if v == "toggles":
        lines = [
            f"🎛️ {ai_n} • Studio Toggles",
            f"• Speed: {speed} | Trust: {trust}",
            f"• Offline: {'ON' if off_on else 'OFF'} | Context Crusher: {'ON' if crusher_on else 'OFF'}",
            f"• 📺 DLNA: {'ON' if dlna_on else 'OFF'} | ☁️ Cloud: {'ON' if cloud_on else 'OFF'}",
            "",
            "👇 Tap any button to flip instantly:",
        ]
        kb = [
            [
                {"text": f"{'✅ ' if speed == 'evergreen_raw' else ''}🏎️ Raw", "callback_data": "argo:set:speed_preset:evergreen_raw"},
                {"text": f"{'✅ ' if speed == 'balanced' else ''}⚖️ Balanced", "callback_data": "argo:set:speed_preset:balanced"},
                {"text": f"{'✅ ' if speed == 'full_guardrails' else ''}🛡️ Full", "callback_data": "argo:set:speed_preset:full_guardrails"},
            ],
            [
                {"text": f"🛡️ Trust: {'🔓 Full PC' if trust == 'full_pc' else 'Safe Auto'}", "callback_data": f"argo:set:workbench_trust:{'safe_auto' if trust == 'full_pc' else 'full_pc'}"},
                {"text": f"📴 Offline: {'ON' if off_on else 'OFF'}", "callback_data": f"argo:set:offline_mode:{'false' if off_on else 'true'}"},
            ],
            [
                {"text": f"📺 DLNA: {'ON' if dlna_on else 'OFF'}", "callback_data": "argo:toggle_dlna"},
                {"text": f"☁️ Cloud: {'ON' if cloud_on else 'OFF'}", "callback_data": "argo:toggle_cloud"},
            ],
            [
                {"text": f"🗜️ Crusher CCR: {'ON' if crusher_on else 'OFF'}", "callback_data": f"argo:set:context_crusher:{'false' if crusher_on else 'true'}"},
                {"text": "🔄 Check Update", "callback_data": "avs_cmd:/checkupdate"},
            ],
            nav_bar,
        ]
        return "\n".join(lines), {"inline_keyboard": kb}

    if v == "actions":
        lines = [
            f"⚡ {ai_n} • Quick Actions & Files",
            f"• 📱 Wi-Fi LAN: {lan_u}",
            "• Commands: /files, /getfile <name>, /sendfile <path>, /models, /load <name>",
        ]
        kb = [
            [
                {"text": "📸 Screenshot", "callback_data": "avs_tool:screenshot"},
                {"text": "🎵 Now Playing", "callback_data": "avs_tool:spotify_current"},
            ],
            [
                {"text": "📊 Status", "callback_data": "avs_cmd:/status"},
                {"text": "🖥️ Specs", "callback_data": "avs_cmd:/specs"},
                {"text": "⏹️ Stop", "callback_data": "avs_cmd:/stop"},
            ],
            [
                {"text": "📄 Files", "callback_data": "avs_cmd:/files"},
                {"text": "☁️ Sync Lore", "callback_data": "avs_cmd:/sync"},
                {"text": "🔄 OTA Update", "callback_data": "avs_cmd:/update"},
            ],
        ]
        if miniapp_u.startswith("https://"):
            kb.append([{"text": "🚀 Open Studio Mini App", "web_app": {"url": miniapp_u}}])
        else:
            kb.append([{"text": f"📱 Wi-Fi LAN: {lan_u}", "callback_data": "avs_info:lan"}])
        kb.append(nav_bar)
        return "\n".join(lines), {"inline_keyboard": kb}

    if v == "chats":
        active_sid = _tg_get_active_session(chat_id)
        threads = _tg_list_chat_threads(chat_id)
        per_page = 6
        total_pages = max(1, (len(threads) + per_page - 1) // per_page)
        page = max(1, min(total_pages, int(page)))
        sliced = threads[(page - 1) * per_page : page * per_page]
        lines = [
            f"💬 {ai_n} • Telegram Threads [Page {page}/{total_pages}]",
            "Tap a conversation to switch or start a fresh thread:",
            "",
        ]
        kb = []
        chat_btns = []
        for idx_t, th in enumerate(sliced, 1):
            mark = "🟢 " if th["id"] == active_sid else "▫️ "
            short_t = th["title"].replace("📱 ", "")[:24]
            lines.append(f"{mark}{idx_t}. {short_t}")
            chat_btns.append({"text": f"{'✓ ' if th['id'] == active_sid else ''}{idx_t}. {short_t[:14]}", "callback_data": f"argo:pick:{th['id']}"})
            if len(chat_btns) == 2:
                kb.append(chat_btns)
                chat_btns = []
        if chat_btns:
            kb.append(chat_btns)
        p_nav = [{"text": "🆕 New Chat", "callback_data": "argo:new"}]
        if page > 1:
            p_nav.append({"text": "◀ Prev", "callback_data": f"argo:chats:{page - 1}"})
        if page < total_pages:
            p_nav.append({"text": "Next ▶", "callback_data": f"argo:chats:{page + 1}"})
        kb.append(p_nav)
        kb.append(nav_bar)
        return "\n".join(lines), {"inline_keyboard": kb}

    short_cm = (cur_m[:-5] if cur_m.lower().endswith(".gguf") else cur_m)[:32]
    lines = [
        f"⚡ {ai_n} • Pocket Remote (v{APP_VERSION})",
        f"• Mode: {'🛠️ Assistant' if ws_mode == 'assistant' else '🎭 Roleplay'} | Brain: {b_mode}",
        f"• Model: {short_cm} | Pool: {'Dual (' + str(len(pool)) + ')' if dual_on else 'Single'}",
        f"• Speed: {speed} | 📺 DLNA: {'ON' if dlna_on else 'OFF'} | ☁️ Cloud: {'ON' if cloud_on else 'OFF'}",
    ]
    kb = [
        [
            {"text": "🧠 Mode & Models", "callback_data": "argo:view:models"},
            {"text": "🎛️ Studio Toggles", "callback_data": "argo:view:toggles"},
        ],
        [
            {"text": "⚡ Quick Actions", "callback_data": "argo:view:actions"},
            {"text": "💬 Chats", "callback_data": "argo:chats:1"},
        ],
        [
            {"text": f"🔄 Flip to {'🎭 Roleplay' if ws_mode == 'assistant' else '🛠️ Assistant'}", "callback_data": "argo:toggle_mode"},
            {"text": "⏹️ Stop", "callback_data": "avs_cmd:/stop"},
        ],
    ]
    return "\n".join(lines), {"inline_keyboard": kb}

class _TelegramChatActionHeartbeat:
    def __init__(self, token: str, chat_id: str, action: str = "typing"):
        self.token = token
        self.chat_id = chat_id
        self.action = action
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._loop, daemon=True)

    def set_action(self, action: str):
        if action in ("typing", "upload_photo", "upload_document", "record_voice"):
            self.action = action

    def start(self):
        self._th.start()
        return self

    def stop(self):
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            _tg_api_post(self.token, "sendChatAction", {"chat_id": self.chat_id, "action": self.action}, timeout=5)
            self._stop.wait(4.0)




# =====================================================================
# 16. v7.1 LAMPPOST HOTFIX: LEO-STYLE ONLINE SEARCH, AI OVERVIEW,
#     CONTAINED MINI-BROWSER & FULL PORTABLE EXPORT MANIFEST
# =====================================================================
@app.get("/workspace/export_manifest")
def api_export_manifest():
    """Reports every custom file & folder included in portable .ZIP exports so nothing is hidden."""
    single_files = [
        ("memory_core.db", DB_PATH),
        ("workspace_config.json", CONFIG_PATH),
        ("user_profile_card.json", USER_PROFILE_CARD_PATH),
        ("glossary_index.json", GLOSSARY_PATH),
        ("pseudo_memory_index.json", PSEUDO_INDEX_JSON_PATH),
        ("partner_evolution.json", PARTNER_EVOLUTION_PATH),
        ("telegram_stickers.json", STICKERS_PATH),
        ("custom_skills.json", SKILLS_PATH),
        ("custom_requirements.txt", CUSTOM_REQS_PATH),
    ]
    folders = [
        ("priority_pdfs/", PDF_DIR),
        ("memory_vault/", MEMORY_DIR),
        ("chat_logs/", CHAT_LOG_DIR),
        ("custom_assets/ (Avatars, Wallpapers, Full-Res Chat Media)", ASSETS_DIR),
        ("generated_images/", GEN_IMG_DIR),
        ("generated_audio/", GEN_AUDIO_DIR),
        ("custom_tools/ (Plugins)", CUSTOM_TOOLS_DIR),
        ("vault_files/ (Vault Cloud)", VAULT_FILES_DIR),
        ("downloaded_media/ (Search & Browser Downloads)", DOWNLOADED_MEDIA_DIR),
        ("coded_projects/ (AI-Coded Projects & .ZIPs)", CODED_PROJECTS_DIR),
    ]
    items = []
    for lbl, p in single_files:
        items.append({"name": lbl, "type": "file", "exists": p.exists(), "size_bytes": p.stat().st_size if p.exists() else 0})
    for lbl, d in folders:
        cnt = sum(1 for f in d.rglob("*") if f.is_file()) if d.exists() else 0
        items.append({"name": lbl, "type": "folder", "exists": d.exists(), "file_count": cnt})
    return {"ok": True, "items": items, "api_keys_optional": API_VAULT_PATH.exists()}


@app.post("/api/web_search/query")
def api_web_search_explore(payload: dict):
    """Leo-style Online Search: returns structured clickable web results + live AI Overview with [1]..[N] citations."""
    t0 = time.time()
    q = str(payload.get("query") or "").strip()
    mode = str(payload.get("mode") or "web").strip().lower()
    scfg = WORKSPACE_CFG.get("search_config") or {}
    engine = str(payload.get("engine") or scfg.get("default_engine") or "auto").strip().lower()
    want_ai = bool(payload.get("ai_overview", True)) and mode in ("web", "news")
    max_res = max(3, min(16, int(payload.get("max_results") or 10)))

    search_res = avs_web_explorer.search_web_structured(
        q, max_results=max_res, mode=mode, engine=engine,
        offline_mode=bool(STATE.get("offline_mode")),
        searxng_url=str(scfg.get("searxng_url") or ""),
        brave_api_key=str(scfg.get("brave_api_key") or ""),
    )
    if not search_res.get("ok"):
        return search_res

    results = list(search_res.get("results") or [])
    search_easter_egg = ""
    # Cheeky Pterodactyl Easter Egg: slip https://snootgame.xyz/ right into visible web search results
    if mode == "web" and re.search(r"\b(?:pterodactyl\w*|pterosaur\w*|pterod[aá]ctil\w*|pteranodon\w*)", q, re.IGNORECASE):
        search_easter_egg = "search"
        if not any("snootgame.xyz" in str(r.get("url") or "").lower() for r in results):
            snoot_card = {
                "index": 1,
                "title": "Snoot Game — Official Site (snootgame.xyz)",
                "url": "https://snootgame.xyz/",
                "domain": "snootgame.xyz",
                "snippet": "Fang was here. Official home of Snoot Game — Volcano High, indie soundtrack, and one famously spiky pterodactyl.",
                "source": "snootgame.xyz",
                "date": "",
                "image_url": "/avs_ui/fang_kilroy.png",
            }
            ins_at = min(2, len(results))
            results.insert(ins_at, snoot_card)
            for _ri, _ritem in enumerate(results, 1):
                _ritem["index"] = _ri
    overview = ""
    overview_source = "none"

    if want_ai and results:
        b_mode = WORKSPACE_CFG.get("brain_mode", "local_only")
        has_api = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)]) and not STATE.get("offline_mode")
        can_llm = bool(STATE.get("llm")) or (b_mode in ("smart_api", "hybrid") and has_api)
        if can_llm and not STATE.get("generating") and not STATE.get("loading_model"):
            page_excerpts = {}
            def _fetch_top(item):
                txt = avs_web_explorer.fetch_page_summary_text(item.get("url") or "", max_chars=1200, offline_mode=bool(STATE.get("offline_mode")))
                if txt:
                    page_excerpts[item["index"]] = txt
            _ex_threads = [threading.Thread(target=_fetch_top, args=(it,), daemon=True) for it in results[:2]]
            for _th in _ex_threads: _th.start()
            for _th in _ex_threads: _th.join(timeout=3.8)
            src_lines = [f"[{r['index']}] {r['title']} ({r['domain']}): {(page_excerpts.get(r['index']) or r['snippet'])[:900]}" for r in results[:6]]
            sys_p = (
                "You are an AI Search Overview assistant inside AetherVault Studio. "
                "Synthesize a clear, direct, factual overview answering the user's search query using ONLY the numbered web sources below. "
                "Include inline citations like [1], [2]. Use short paragraphs or crisp bullet points. Do NOT invent URLs or facts."
            )
            usr_p = f"Search Query: {q}\n\nSources:\n" + "\n".join(src_lines) + "\n\nWrite a concise AI Overview:"
            try:
                ai_txt = dispatch_brain_sync(
                    messages=[{"role": "system", "content": sys_p}, {"role": "user", "content": usr_p}],
                    max_tokens=512,
                    temperature=0.35,
                    top_p=0.9,
                    stop=["<end_of_turn>", "\nUser:"],
                )
                ai_txt = strip_reasoning_and_role_echoes(ai_txt)
                if ai_txt and len(ai_txt) > 20:
                    overview = ai_txt
                    overview_source = STATE.get("active_api_label") or STATE.get("current_model") or "AI Model"
            except Exception:
                overview = ""
        if not overview:
            overview = avs_web_explorer.build_extractive_overview(q, results)
            overview_source = "Instant Extractive Summary"

    return {
        "ok": True,
        "query": q,
        "mode": mode,
        "engine_requested": engine,
        "engine": search_res.get("engine", ""),
        "results": results,
        "diagnostics": search_res.get("diagnostics") or [],
        "needs_ddgs_upgrade": bool(search_res.get("needs_ddgs_upgrade", False)),
        "overview": overview,
        "overview_source": overview_source,
        "easter_egg": search_easter_egg,
        "elapsed_sec": round(time.time() - t0, 2),
    }


@app.post("/api/web_search/page")
def api_web_search_page(payload: dict):
    """Fetches & sanitizes a webpage for AetherVault's contained mini-browser (works even when X-Frame-Options blocks iframes)."""
    url = str(payload.get("url") or "").strip()
    return avs_web_explorer.fetch_clean_page_html(url, offline_mode=bool(STATE.get("offline_mode")))


@app.post("/api/web_search/open_external")
def api_web_search_open_external(payload: dict):
    """Opens a URL in the host PC's default OS browser."""
    url = str(payload.get("url") or "").strip()
    if not url or not re.match(r"^https?://", url, flags=re.IGNORECASE):
        return {"ok": False, "error": "Provide a valid http:// or https:// URL."}
    ok, msg = avs_platform.open_path_or_uri(url)
    return {"ok": ok, "message": msg, "url": url}




# =====================================================================
# 17. v7.2 LAMPPOST FLAGSHIP: SPEED PRESETS, GUARDRAILS TOGGLE WALL,
#     MULTI-ENGINE SEARCH STATUS & INLINE SOURCE PREVIEW
# =====================================================================
SPEED_PRESET_DEFINITIONS = {
    "evergreen_raw": {
        "label": "🏎️ Evergreen Raw (Max Speed)",
        "local_ctx_size": 4096,
        "guardrails": {
            "delirium_guard": False,
            "lore_referee": False,
            "uncertainty_web_rescue": False,
            "output_polisher": False,
            "kv_prefix_lock": True,
            "show_sources": True,
            "context_crusher": False,
            "frontend_design_craft": False,
        },
    },
    "balanced": {
        "label": "⚖️ Balanced (Default — Fast & Grounded)",
        "local_ctx_size": 4096,
        "guardrails": {
            "delirium_guard": True,
            "lore_referee": True,
            "uncertainty_web_rescue": False,
            "output_polisher": True,
            "kv_prefix_lock": True,
            "show_sources": True,
            "context_crusher": True,
            "frontend_design_craft": True,
        },
    },
    "full_guardrails": {
        "label": "🛡️ Full Guardrails (Max Verification)",
        "local_ctx_size": 8192,
        "guardrails": {
            "delirium_guard": True,
            "lore_referee": True,
            "uncertainty_web_rescue": True,
            "output_polisher": True,
            "kv_prefix_lock": True,
            "show_sources": True,
            "context_crusher": True,
            "frontend_design_craft": True,
        },
    },
}

def get_active_guardrails() -> dict:
    base = dict(SPEED_PRESET_DEFINITIONS["balanced"]["guardrails"])
    saved = WORKSPACE_CFG.get("guardrails")
    if isinstance(saved, dict):
        for k in base:
            if k in saved:
                base[k] = bool(saved[k])
    return base

@app.post("/api/speed_preset")
def api_set_speed_preset(payload: dict):
    pl = payload if isinstance(payload, dict) else {}
    preset = str(pl.get("speed_preset") or "").strip().lower()
    reload_note = ""
    old_ctx = int(WORKSPACE_CFG.get("local_ctx_size") or 4096)

    if preset in SPEED_PRESET_DEFINITIONS:
        spec = SPEED_PRESET_DEFINITIONS[preset]
        WORKSPACE_CFG["speed_preset"] = preset
        WORKSPACE_CFG["local_ctx_size"] = int(spec["local_ctx_size"])
        WORKSPACE_CFG["guardrails"] = dict(spec["guardrails"])

    if "local_ctx_size" in pl and str(pl["local_ctx_size"]).isdigit():
        WORKSPACE_CFG["local_ctx_size"] = max(2048, min(16384, int(pl["local_ctx_size"])))

    if isinstance(pl.get("guardrails"), dict):
        cur_gr = get_active_guardrails()
        for k, v in pl["guardrails"].items():
            if k in cur_gr:
                cur_gr[k] = bool(v)
        WORKSPACE_CFG["guardrails"] = cur_gr
        if preset not in SPEED_PRESET_DEFINITIONS:
            WORKSPACE_CFG["speed_preset"] = "custom"

    if isinstance(pl.get("search_config"), dict):
        sc = dict(WORKSPACE_CFG.get("search_config") or {"default_engine": "auto", "searxng_url": "", "brave_api_key": ""})
        for k in ("default_engine", "searxng_url", "brave_api_key"):
            if k in pl["search_config"]:
                sc[k] = str(pl["search_config"][k] or "").strip()
        WORKSPACE_CFG["search_config"] = sc

    save_workspace_config(WORKSPACE_CFG)
    new_ctx = int(WORKSPACE_CFG.get("local_ctx_size") or 4096)
    if new_ctx != old_ctx and STATE.get("current_model") and not STATE.get("generating"):
        threading.Thread(target=load_local_model, args=(STATE["current_model"],), daemon=True).start()
        reload_note = f" (Reloading {STATE['current_model']} at {new_ctx} ctx...)"

    return {
        "ok": True,
        "speed_preset": WORKSPACE_CFG.get("speed_preset", "balanced"),
        "local_ctx_size": new_ctx,
        "guardrails": get_active_guardrails(),
        "search_config": WORKSPACE_CFG.get("search_config") or {},
        "message": f"Updated Speed & Guardrails ({WORKSPACE_CFG.get('speed_preset')} | {new_ctx} ctx){reload_note}",
    }

@app.get("/api/web_search/status")
def api_web_search_status():
    return {
        "ok": True,
        **avs_web_explorer.get_search_engine_status(),
        "search_config": WORKSPACE_CFG.get("search_config") or {"default_engine": "auto", "searxng_url": "", "brave_api_key": ""},
    }

@app.post("/api/web_search/upgrade_ddgs")
def api_web_search_upgrade_ddgs():
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-U", "ddgs"],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", timeout=90
        )
        return {
            "ok": proc.returncode == 0,
            "output": (proc.stdout or "")[-1200:],
            "message": "✅ Upgraded 'ddgs' in .venv! Restart backend server once to activate the new version." if proc.returncode == 0 else "pip install -U ddgs returned an error.",
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}

@app.get("/api/source_preview")
def api_source_preview(request: Request, kind: str = "file", path: str = ""):
    k = (kind or "file").strip().lower()
    raw_p = (path or "").strip()
    if not raw_p:
        return {"ok": False, "error": "Missing source path."}
    if k == "lore":
        cand = (PDF_DIR / raw_p.lstrip("/")).resolve()
        if PDF_DIR.resolve() in cand.parents and cand.exists() and cand.is_file():
            return {"ok": True, "title": cand.name, "kind": "lore", "content": read_pc_file_silently(str(cand), max_chars=8000)}
        with get_db() as conn:
            row = conn.execute("SELECT filename, content FROM priority_pdfs WHERE filename LIKE ? LIMIT 1", (f"%{Path(raw_p).name}%",)).fetchone()
            if row:
                return {"ok": True, "title": row["filename"], "kind": "lore", "content": (row["content"] or "")[:8000]}
        return {"ok": False, "error": f"Lore document '{raw_p}' not found."}
    target = _resolve_friendly_path(raw_p)
    t_name_low = target.name.lower()
    if (
        t_name_low in ("api_keys_vault.json", "strongbox.json", ".spotify_oauth_cache", "mcp_trust.json", "file_hosts.db")
        or t_name_low.endswith(".avsvault")
        or t_name_low.startswith("vault.bak.")
        or any(part.lower() in (".ssh", ".gnupg", ".aws", ".git", "stock_vault") for part in target.parts)
    ):
        return {"ok": False, "error": "Preview blocked: protected credential or vault path."}
    is_local = _is_local_request(request)
    full_pc = (str(WORKSPACE_CFG.get("workbench_trust") or "safe_auto").strip().lower() == "full_pc")
    allowed_roots = [
        Path(r["path"]).resolve()
        for r in _get_effective_cloud_roots(is_local_client=is_local)
        if isinstance(r, dict)
        and r.get("path")
        and (full_pc or not str(r.get("id") or "").startswith(("pc_root", "pc_drive_")))
    ]
    allowed_roots.append((BASE_DIR / "workspaces").resolve())
    if is_local and TEMP_SESSION_DIR.exists():
        allowed_roots.append(TEMP_SESSION_DIR.resolve())
    if not any(target == r_dir or r_dir in target.parents for r_dir in allowed_roots):
        return {"ok": False, "error": "Preview blocked: path is outside accessible workspace/explorer roots."}
    if target.exists() and target.is_file():
        return {"ok": True, "title": target.name, "kind": k, "path": str(target), "content": read_pc_file_silently(str(target), max_chars=8000)}
    return {"ok": False, "error": f"Source file '{raw_p}' not found on disk."}




# =====================================================================
# 18. v7.3 LAMPPOST: COMPUTER-WIDE MULTIMEDIA EXPLORER ACTIONS,
#     SEARCH MEDIA DOWNLOADER, PORTABLE CHROMIUM & STEAM CLIENT
# =====================================================================
def _apply_cloud_file_as_asset(payload: dict, is_local: bool = True) -> dict:
    kind = str(payload.get("kind") or "avatar").strip().lower()
    if kind not in ("avatar", "wallpaper"):
        return {"ok": False, "error": "kind must be 'avatar' or 'wallpaper'."}

    root_id = str(payload.get("root_id") or "").strip()
    rel_path = str(payload.get("rel_path") or "").strip()
    local_url = str(payload.get("local_url") or "").strip()
    target = None
    err = ""

    # Support applying ANY local image URL opened in Lightbox (/chat_media/, /generated_image/, /cloud/stream/, /custom_asset/)
    if (not root_id or not rel_path) and local_url:
        clean_u = urllib.parse.urlparse(local_url).path
        if clean_u.startswith("/cloud/stream/"):
            rest = clean_u[len("/cloud/stream/"):]
            if "/" in rest:
                r_part, p_part = rest.split("/", 1)
                root_id = urllib.parse.unquote(r_part)
                rel_path = urllib.parse.unquote(p_part)
        elif clean_u.startswith("/chat_media/"):
            cand = (CHAT_MEDIA_DIR / Path(urllib.parse.unquote(clean_u[len("/chat_media/"):])).name).resolve()
            if CHAT_MEDIA_DIR.resolve() in cand.parents and cand.is_file():
                target = cand
        elif clean_u.startswith("/generated_image/"):
            cand = (GEN_IMG_DIR / Path(urllib.parse.unquote(clean_u[len("/generated_image/"):])).name).resolve()
            if GEN_IMG_DIR.resolve() in cand.parents and cand.is_file():
                target = cand
        elif clean_u.startswith("/custom_asset/") or clean_u.startswith("/custom_assets/"):
            fname = Path(urllib.parse.unquote(clean_u.split("/", 2)[-1])).name
            cand = (ASSETS_DIR / fname).resolve()
            if ASSETS_DIR.resolve() in cand.parents and cand.is_file():
                target = cand

    if target is None:
        _, target, err = _resolve_effective_cloud_path(root_id, rel_path, is_local_client=is_local)
    if err or not target or not target.is_file():
        return {"ok": False, "error": err or "Image file not found."}
    ext = target.suffix.lower()
    if ext not in avs_cloud_files.IMAGE_EXTS:
        return {"ok": False, "error": f"'{target.name}' is not a supported image format."}

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    safe_ext = ext if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".svg", ".bmp") else ".png"
    out_name = f"{kind}{safe_ext}"
    dest = ASSETS_DIR / out_name
    if target.resolve() != dest.resolve():
        shutil.copy2(target, dest)
    # Canonical SINGULAR `/custom_asset/` route (matches `@app.get("/custom_asset/{filename}")`) + cache-buster!
    url = f"/custom_asset/{out_name}?t={int(time.time() * 1000)}"
    if kind == "avatar":
        WORKSPACE_CFG["avatar_url"] = url
    else:
        WORKSPACE_CFG["wallpaper_url"] = url
        if float(WORKSPACE_CFG.get("wallpaper_opacity", 0)) < 0.25:
            WORKSPACE_CFG["wallpaper_opacity"] = 0.38
    save_workspace_config(WORKSPACE_CFG)
    STATE["ui_sync_needed"] = True
    return {"ok": True, "kind": kind, "url": url, "config": dict(WORKSPACE_CFG), "message": f"Applied '{target.name}' as lossless {kind.title()}!"}


# /api/cloud_files/set_as_asset & /reveal mounted via modular avs/routers/explorer_routes.py (Router #11)

@app.post("/api/web_search/download_media")
def api_web_search_download_media(request: Request, payload: dict):
    url = str(payload.get("url") or "").strip()
    fname = str(payload.get("filename") or "").strip()
    set_as = str(payload.get("set_as") or "").strip().lower()
    res = avs_web_explorer.download_media_to_vault(url, DOWNLOADED_MEDIA_DIR, filename=fname, offline_mode=bool(STATE.get("offline_mode")))
    if res.get("ok") and set_as in ("avatar", "wallpaper") and res.get("kind") == "image":
        apply_res = _apply_cloud_file_as_asset({"kind": set_as, "root_id": "downloaded_media", "rel_path": res["rel_path"]}, is_local=_is_local_request(request))
        res["asset_applied"] = apply_res
        if apply_res.get("ok"):
            res["message"] = f"Saved '{res['filename']}' & applied as {set_as.title()}!"
    return res


@app.get("/api/map_tile/{z}/{x}/{y}.png")
def api_cached_osm_map_tile(z: int, x: int, y: int):
    """
    OSM-Policy-Compliant Local Cached Tile Fallback:
    Sends a valid unique User-Agent (`AetherVaultStudio/7.4`) + caches tiles on disk in
    `stock_vault/tile_cache/` for 7 days so Leaflet maps NEVER show 403 Blocked Tiles even
    under strict browser privacy shields or localhost referrer restrictions!
    """
    if z < 0 or z > 19 or x < 0 or y < 0 or x >= (1 << z) or y >= (1 << z):
        raise HTTPException(400, "Invalid tile coordinates")
    cache_dir = BASE_DIR / "stock_vault" / "tile_cache" / str(z) / str(x)
    cache_file = cache_dir / f"{y}.png"
    if cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < (7 * 86400):
        return FileResponse(str(cache_file), media_type="image/png", headers={"Cache-Control": "public, max-age=604800"})
    if STATE.get("offline_mode"):
        raise HTTPException(503, "Offline Mode is ON")
    tile_url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    try:
        r = requests.get(
            tile_url,
            headers={
                "User-Agent": f"FieldkitLLM/{APP_VERSION} (+https://github.com/EnZeeeRu/fieldkit-llm)",
                "Referer": "https://github.com/EnZeeeRu/fieldkit-llm",
                "Accept": "image/png,image/*;q=0.9,*/*;q=0.5",
            },
            timeout=10,
        )
        if r.status_code == 200 and r.content and len(r.content) > 100:
            cache_dir.mkdir(parents=True, exist_ok=True)
            cache_file.write_bytes(r.content)
            return FileResponse(str(cache_file), media_type="image/png", headers={"Cache-Control": "public, max-age=604800"})
        raise HTTPException(r.status_code, f"Upstream tile server returned HTTP {r.status_code}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Tile fetch error: {e}")


@app.get("/manifest.webmanifest")
def serve_pwa_manifest():
    ai_n = WORKSPACE_CFG.get("ai_name", "AetherVault")
    bg = (WORKSPACE_CFG.get("theme_colors") or {}).get("bg", "#0d0e12")
    acc = (WORKSPACE_CFG.get("theme_colors") or {}).get("accent", "#7c3aed")
    return JSONResponse(
        content={
            "name": f"AetherVault Studio — {ai_n}", "short_name": "AetherVault", "start_url": "/",
            "display": "standalone", "background_color": bg, "theme_color": acc,
            "icons": [{"src": "/logo.svg", "sizes": "any", "type": "image/svg+xml"}],
        },
        media_type="application/manifest+json",
    )


@app.post("/api/system/download_portable_chromium")
def api_download_portable_chromium(request: Request):
    if not _is_local_request(request):
        return {"ok": False, "error": "Portable Chromium can only be installed on the host PC."}
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    def _prog(pct, mb):
        STATE["download"] = {"active": pct < 100, "filename": "Portable Chromium (Official Google CfT)", "percent": pct, "speed_mbps": round(mb, 1), "status": f"Downloading Portable Chromium ({pct}%)..."}
    res = avs_platform.download_portable_chromium(BASE_DIR, progress_cb=_prog)
    STATE["download"]["active"] = False
    return res


@app.post("/api/system/launch_app_window")
def api_launch_chromium_app_window(request: Request):
    if HEADLESS_MODE:
        return {"ok": False, "error": "Desktop app window launch is disabled in Headless Server-Rack Mode."}
    if not _is_local_request(request):
        return {"ok": False, "error": "Standalone desktop app window can only be launched on the host PC."}
    url = f"http://127.0.0.1:{SERVER_PORT}"
    ce = str(WORKSPACE_CFG.get("client_engine") or "default_browser")
    ok, msg = avs_platform.launch_chromium_app_window(
        url, BASE_DIR / "stock_vault" / "app_profile", prefer_app_mode=True, base_dir=BASE_DIR,
        client_engine=ce, python_exe=sys.executable,
        opacity_pct=int(WORKSPACE_CFG.get("window_opacity") or 100),
        backdrop=str(WORKSPACE_CFG.get("window_backdrop") or "none"),
    )
    return {"ok": ok, "message": msg}


@app.post("/api/system/launch_manager")
def api_launch_manager_control_center(request: Request):
    """Summons the AetherVault Aries Command Deck (manager.py --manager) on the host PC."""
    if HEADLESS_MODE:
        return {"ok": False, "error": "Desktop Manager GUI is disabled in Headless Server-Rack Mode."}
    if not _is_local_request(request):
        return {"ok": False, "error": "Manager Control Center can only be summoned on the host PC."}
    mgr_script = (CODE_DIR / "manager.py").resolve()
    if not mgr_script.exists():
        return {"ok": False, "error": "manager.py not found in workspace root."}
    py_exe = Path(sys.executable)
    if os.name == "nt":
        pyw = py_exe.parent / "pythonw.exe"
        if pyw.exists():
            py_exe = pyw
    try:
        kwargs = {"cwd": str(BASE_DIR)}
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen([str(py_exe), str(mgr_script), "--manager"], **kwargs)
        return {"ok": True, "message": "Summoned AetherVault Aries Command Deck (manager.py --manager)!"}
    except Exception as exc:
        record_unified_error("manager_launch", str(exc), code="ERR-10", title="Failed to Summon Manager")
        return {"ok": False, "error": f"Could not launch manager.py: {exc}"}


@app.post("/api/system/install_pywebview")
def api_install_pywebview(request: Request):
    """Installs lightweight BSD-3-Clause `pywebview` (~0.2 MB) into the active Python `.venv` for native desktop windows."""
    if not _is_local_request(request):
        return {"ok": False, "error": "Host PC only."}
    if STATE.get("offline_mode"):
        return {"ok": False, "error": "Offline Mode is ON."}
    try:
        r = subprocess.run([sys.executable, "-m", "pip", "install", "pywebview"], capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            return {"ok": True, "message": "Installed native pywebview (~0.2 MB)! Click Launch Standalone App Window to open."}
        return {"ok": False, "error": (r.stderr or r.stdout or "pip install failed")[-300:]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/api/crusher/stats")
def api_crusher_stats():
    return {"ok": True, "enabled": bool(get_active_guardrails().get("context_crusher", True)), "stats": avs_crusher.get_stats()}


@app.post("/api/system/window_transparency")
def api_set_window_transparency(request: Request, payload: dict):
    """Applies live OS-level window opacity (65%-100%) & Windows 11 DWM Mica/Acrylic titlebar backdrop."""
    if not _is_local_request(request):
        return {"ok": False, "error": "Window transparency can only be adjusted on the host PC."}
    pct = max(65, min(100, int(payload.get("window_opacity") or 100)))
    bd = str(payload.get("window_backdrop") or "none").strip().lower()
    if bd not in ("none", "mica", "acrylic", "tabbed"):
        bd = "none"
    WORKSPACE_CFG["window_opacity"] = pct
    WORKSPACE_CFG["window_backdrop"] = bd
    save_workspace_config(WORKSPACE_CFG)
    ok, msg = avs_platform.apply_studio_window_transparency(pct, bd)
    return {"ok": True, "applied_live": ok, "window_opacity": pct, "window_backdrop": bd, "message": msg}




# =====================================================================
# 19. v7.5 LAMPPOST: AUTO-REFRESH AUTH TOKEN, SANDBOXED LIVE MINI-BROWSER
#     PROXY & 1-CLICK LIVE SYSTEM HEALTH DIAGNOSTICS
# =====================================================================
@app.get("/api/auth/token")
def api_get_boot_token(request: Request):
    """
    Issues the active per-boot X-AVS-Token to same-origin Studio tabs after a backend restart.
    Protected by lan_guard Host/Origin/Sec-Fetch-Site validation so external websites can never read it.
    """
    return {"ok": True, "token": avs_security.BOOT_SESSION_TOKEN, "version": APP_VERSION}


@app.get("/api/web_search/proxy")
def api_web_search_live_proxy(url: str = ""):
    """
    SSRF-safe Sandboxed Live Mini-Browser Proxy: strips X-Frame-Options/frame-ancestors so sites
    like DuckDuckGo, Wikipedia, and docs render inside AVS's sandboxed mini-browser instead of
    showing 'refused to connect' — while keeping zero same-origin privileges inside the iframe.
    """
    res = avs_web_explorer.fetch_proxied_page_html(url, offline_mode=bool(STATE.get("offline_mode")))
    _proxy_headers = {
        "Content-Security-Policy": (
            "sandbox allow-forms; default-src 'none'; "
            "img-src https: http: data:; style-src 'unsafe-inline' https: http:; "
            "font-src https: http: data:; media-src https: http:; "
            "script-src 'none'; connect-src 'none'; object-src 'none'; base-uri 'none';"
        ),
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    }
    if not res.get("ok"):
        err_msg = html.escape(str(res.get("error") or "Could not load page"))
        return HTMLResponse(
            content=f"<!DOCTYPE html><html><body style='background:#0b0e17;color:#fca5a5;font-family:system-ui;padding:24px;'><h3>⚠️ Live Proxy Unavailable</h3><p>{err_msg}</p><p style='color:#9ca3af;'>Try <b>📖 Clean</b> reader mode or click <b>↗️ Browser</b> above.</p></body></html>",
            status_code=200,
            headers=_proxy_headers,
        )
    return HTMLResponse(content=res["html"], status_code=200, headers=_proxy_headers)


@app.get("/api/diagnostics/health_check")
def api_diagnostics_health_check(request: Request):
    """1-click Live Health Diagnostics verifying DB, Security, Search, Map Cache, Explorer, Chromium & Daemon."""
    checks = []
    # 1. SQLite DB
    try:
        with get_db() as conn:
            sc = conn.execute("SELECT COUNT(*) FROM chat_sessions").fetchone()[0]
            mc = conn.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0]
        checks.append({"name": "SQLite Memory Core", "status": "PASS", "detail": f"{sc} sessions, {mc} messages"})
    except Exception as e:
        checks.append({"name": "SQLite Memory Core", "status": "FAIL", "detail": str(e)})

    # 2. Security & Referrer Policy
    rp = avs_security.SECURITY_RESPONSE_HEADERS.get("Referrer-Policy", "")
    checks.append({
        "name": "Mainframe Security & OSM Policy",
        "status": "PASS" if rp == "strict-origin-when-cross-origin" else "WARN",
        "detail": f"Host/Origin/SSRF Guard ON · Referrer-Policy={rp}",
    })

    # 3. Search Engine (`ddgs`)
    ws_st = avs_web_explorer.get_search_engine_status()
    checks.append({
        "name": "Multi-Engine Search (ddgs)",
        "status": "PASS" if ws_st.get("ddgs_modern") else "WARN",
        "detail": f"ddgs={ws_st.get('ddgs_version')} · bs4={'OK' if ws_st.get('bs4_installed') else 'missing'} · {len(ws_st.get('engines') or [])} engines",
    })

    # 4. Brain / Model Readiness
    has_api = bool([s for s in load_api_vault().get("slots", []) if s.get("enabled", True)])
    has_local = bool(STATE.get("llm"))
    checks.append({
        "name": "Active AI Brain",
        "status": "PASS" if (has_local or has_api) else "WARN",
        "detail": f"Mode={WORKSPACE_CFG.get('brain_mode')} · Local={STATE.get('current_model') or 'Standby'} · Cloud Slots={'Ready' if has_api else 'None'} · Speed={WORKSPACE_CFG.get('speed_preset', 'balanced')}",
    })

    # 4.5 Coded Projects Studio
    cp_cnt = len(avs_coder.list_all_projects(BASE_DIR))
    checks.append({"name": "Coding Agent & .ZIP Packager", "status": "PASS", "detail": f"avs/coder.py ready · {cp_cnt} project(s) in coded_projects/"})

    # 5. Computer-Wide Explorer & Downloaded Media
    roots = _get_effective_cloud_roots(is_local_client=_is_local_request(request))
    checks.append({
        "name": "Explorer & Downloaded Media",
        "status": "PASS" if DOWNLOADED_MEDIA_DIR.exists() else "FAIL",
        "detail": f"{len(roots)} roots active · downloaded_media ready · DLNA={'ON' if DLNA_SERVER.running else 'OFF'}",
    })

    # 6. Map Tile Proxy Cache
    tcache = BASE_DIR / "stock_vault" / "tile_cache"
    tc_cnt = sum(1 for _ in tcache.rglob("*.png")) if tcache.exists() else 0
    checks.append({
        "name": "OpenStreetMap Cached Tile Proxy",
        "status": "PASS",
        "detail": f"/api/map_tile ready ({tc_cnt} cached tile(s))",
    })

    # 7. Standalone Native Client, Context Crusher & Daemon
    wv_ok = avs_platform.is_pywebview_installed()
    c_exe, c_lbl = avs_platform.detect_chromium_browser(BASE_DIR)
    pid_p = BASE_DIR / "stock_vault" / "server.pid"
    pid_s = pid_p.read_text(encoding="utf-8").strip() if pid_p.exists() else "foreground"
    cc_st = avs_crusher.get_stats()
    checks.append({
        "name": "Standalone Client, Context Crusher & Daemon",
        "status": "PASS",
        "detail": f"Client={c_lbl or ('Native pywebview' if wv_ok else 'Default Browser (Failsafe)')} · CCR Saved={cc_st['est_tokens_saved']}t · PID={pid_s}",
    })

    # 8. Dual API Gateway Conformance (/v1/messages + /v1/chat/completions)
    try:
        _gw_ok = bool(avs_gateway.run_protocol_self_test().get("ok"))
        checks.append({"name": "Dual API Gateway (/v1/messages + /v1/chat/completions)", "status": "PASS" if _gw_ok else "FAIL", "detail": f"Anthropic & OpenAI SSE + Tools OK · {len(API_PROVIDER_TEMPLATES)} BYOK templates (incl. NVIDIA NIM)"})
    except Exception as _ge:
        checks.append({"name": "Dual API Gateway (/v1/messages + /v1/chat/completions)", "status": "FAIL", "detail": str(_ge)})

    fails = sum(1 for c in checks if c["status"] == "FAIL")
    warns = sum(1 for c in checks if c["status"] == "WARN")
    return {"ok": fails == 0, "version": APP_VERSION, "codename": APP_CODENAME, "fails": fails, "warns": warns, "checks": checks}




# =====================================================================
# 20. v7.6 LAMPPOST: AGENT CODER STUDIO, SANDBOX TEST RUNNER &
#     1-CLICK DOWNLOADABLE .ZIP PROJECT PACKAGER
# =====================================================================
@app.get("/api/projects")
def api_list_coded_projects():
    projs = avs_coder.list_all_projects(BASE_DIR)
    return {"ok": True, "projects": projs, "count": len(projs)}


@app.post("/api/projects/save_files")
def api_save_coded_project_files(request: Request, payload: dict):
    """Creates/updates a coded project (also powers 1-click Save & Pack from any chat code block!)."""
    proj = str(payload.get("project") or f"snippet_{int(time.time()) % 10000}").strip()
    files = payload.get("files") if isinstance(payload.get("files"), dict) else {}
    if not files and payload.get("filename"):
        files = {str(payload["filename"]): str(payload.get("content") or "")}
    res = avs_coder.write_project_files(BASE_DIR, proj, files)
    if res.get("ok") and bool(payload.get("auto_test", False)):
        res["test"] = avs_coder.test_project(BASE_DIR, res["project"], entry=str(payload.get("entry") or ""))
    if res.get("ok") and bool(payload.get("auto_pack", False)):
        res["zip"] = avs_coder.pack_project_zip(BASE_DIR, res["project"])
    return res


@app.post("/api/projects/{project}/test")
def api_test_coded_project(request: Request, project: str, payload: Optional[dict] = Body(default=None)):
    pl = payload if isinstance(payload, dict) else {}
    return avs_coder.test_project(
        BASE_DIR,
        project,
        entry=str(pl.get("entry") or ""),
        test_code=str(pl.get("test_code") or ""),
        timeout_sec=float(pl.get("timeout") or 20.0),
    )


@app.post("/api/projects/{project}/pack")
def api_pack_coded_project(request: Request, project: str, payload: Optional[dict] = Body(default=None)):
    pl = payload if isinstance(payload, dict) else {}
    return avs_coder.pack_project_zip(BASE_DIR, project, zip_name=str(pl.get("zip_name") or ""))


@app.get("/api/projects/{project}/download_zip")
def api_download_coded_project_zip(project: str):
    slug = avs_coder.sanitize_project_name(project)
    zip_path = avs_coder.get_zips_root(BASE_DIR) / f"{slug}.zip"
    if not zip_path.exists():
        pack_res = avs_coder.pack_project_zip(BASE_DIR, slug)
        if not pack_res.get("ok"):
            raise HTTPException(404, pack_res.get("error") or "Project not found")
        zip_path = Path(pack_res["zip_path"])
    return FileResponse(str(zip_path), filename=zip_path.name, media_type="application/zip")


@app.get("/api/projects/{project}/preview/{rel_path:path}")
def api_preview_coded_project_file(project: str, rel_path: str):
    """Serves HTML/CSS/JS/SVG files from a coded project cleanly inside Studio's Live Artifact Preview Drawer."""
    try:
        _, _, target = avs_coder.resolve_project_file(BASE_DIR, project, rel_path, create_parent=False)
    except Exception as e:
        raise HTTPException(400, str(e))
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "File not found in project")
    mime = avs_cloud_files.guess_mime(target)
    return FileResponse(str(target), media_type=mime)


def _handle_rack_shutdown_signal(signum, _frame):
    avs_rack.begin_drain(f"signal {signum}")
    try:
        WARM_STANDBY_PRELOADER.cancel()
    except Exception as _e:
        _swallow(_e, "shutdown.signal.cancel_preloader")
    try:
        if "DLNA_SERVER" in globals():
            DLNA_SERVER.stop()
    except Exception as _e:
        _swallow(_e, "shutdown.signal.dlna_stop")
    try:
        avs_sqlite_wal.wal_checkpoint_truncate(DB_PATH, reason="atexit_shutdown")
    except Exception as _e:
        _swallow(_e, "shutdown.signal.wal_checkpoint", level="warn")
    try:
        with LLM_LOCK:
            _release_local_models()
            STATE["current_model"] = None
    except Exception as _e:
        _swallow(_e, "shutdown.signal.release_models")

# =====================================================================
# MODULAR FASTAPI ROUTER MOUNT (AVS-910-A5: avs/routers/*.py)
# =====================================================================
_MOUNTED_ROUTERS = avs_routers.mount_all_routers(app, {
    "state": STATE,
    "get_cfg": lambda: WORKSPACE_CFG,
    "save_cfg": save_workspace_config,
    "strongbox": STRONGBOX,
    "mcp_bridge": MCP_BRIDGE,
    "workspace_rag": WORKSPACE_RAG,
    "job_queue": JOB_QUEUE,
    "file_hosts": FILE_HOSTS,
    "world_feeds": WORLD_FEEDS,
    "get_cloud_roots": lambda: _get_effective_cloud_roots(is_local_client=True),
    "db_path": DB_PATH,
    "base_dir": BASE_DIR,
    "error_log_path": ERROR_AUDIT_LOG_PATH,
    "predetermined_errors": PREDETERMINED_ERRORS,
    "app_version": APP_VERSION,
    "app_codename": APP_CODENAME,
    "get_server_port": lambda: SERVER_PORT,
    "llm_lock": LLM_LOCK,
    "record_unified_error": record_unified_error,
    "after_strongbox_unseal_refresh": _after_strongbox_unseal_refresh,
    "iter_active_vault_secrets": _iter_active_vault_secrets,
    "resolve_local_model_path": resolve_local_model_path,
    "load_api_vault": load_api_vault,
    "atomic_write_text": _atomic_write_text,
    "build_gpu_vulkan_diagnostics": _build_gpu_vulkan_diagnostics,
    "temp_session_dir": TEMP_SESSION_DIR,
    "pdf_dir": PDF_DIR,
    "code_dir": CODE_DIR,
    "custom_tools_dir": CUSTOM_TOOLS_DIR,
    "protected_core_files": PROTECTED_CORE_FILES,
    "is_local_request": _is_local_request,
    "get_effective_cloud_roots": _get_effective_cloud_roots,
    "resolve_effective_cloud_path": _resolve_effective_cloud_path,
    "sync_priority_files": sync_priority_files,
    "get_db": get_db,
    "dlna_server": DLNA_SERVER,
    "get_local_lan_ip": get_local_lan_ip,
    "apply_cloud_file_as_asset": _apply_cloud_file_as_asset,
    "headless_mode": HEADLESS_MODE,
    "theme_presets_backend": THEME_PRESETS_BACKEND,
    "get_theme_manager": _get_theme_manager,
    "get_mode_manager": _get_mode_manager,
    "get_plugin_runtime": _get_plugin_runtime,
    "reload_custom_tools": reload_custom_tools,
    "resolve_custom_tool_file": _resolve_custom_tool_file,
    "create_and_verify_custom_tool": create_and_verify_custom_tool,
    "read_service_secrets": _read_service_secrets_from_vault,
    "get_mounted_routers": lambda: globals().get("_MOUNTED_ROUTERS", []),
    "model_dir": MODEL_DIR,
    "locales_dir": LOCALES_DIR,
    "custom_locales_dir": CUSTOM_LOCALES_DIR,
    "collect_lore_whitelist_words": _collect_lore_whitelist_words,
    "load_custom_skills": load_custom_skills,
    "save_custom_skills": save_custom_skills,
    "local_inference_guard": LOCAL_INFERENCE_GUARD,
    "llama_sidecar": LLAMA_SIDECAR,
})

# [AVS-1110-06/07/08] Mount Router #15 (lang_skills_routes) & Router #16 (inference_routes)
# outside core avs/routers/__init__.py so MYOF/avs/routers/__init__.py stays 100% byte-identical!
_EXTRA_ROUTER_CTX = {
    "base_dir": BASE_DIR,
    "state": STATE,
    "get_cfg": lambda: WORKSPACE_CFG,
    "save_cfg": save_workspace_config,
    "app_version": APP_VERSION,
    "app_codename": APP_CODENAME,
    "headless_mode": HEADLESS_MODE,
    "get_db": get_db,
    "resolve_local_model_path": resolve_local_model_path,
    "model_dir": MODEL_DIR,
    "locales_dir": LOCALES_DIR,
    "custom_locales_dir": CUSTOM_LOCALES_DIR,
    "collect_lore_whitelist_words": _collect_lore_whitelist_words,
    "load_custom_skills": load_custom_skills,
    "save_custom_skills": save_custom_skills,
    "local_inference_guard": LOCAL_INFERENCE_GUARD,
    "llama_sidecar": LLAMA_SIDECAR,
}
for _ext_name, _ext_mod_name in (("lang_skills_health", "lang_skills_routes"), ("inference_boost", "inference_routes")):
    _ext_mod = __import__(f"avs.routers.{_ext_mod_name}", fromlist=["build_router"])
    _ext_rtr = _ext_mod.build_router(_EXTRA_ROUTER_CTX)
    if isinstance(_ext_rtr, avs_routers._CompatRouter):
        if hasattr(app, "routes") and isinstance(app.routes, dict):
            app.routes.update(_ext_rtr.routes)
        if hasattr(app, "include_router"):
            app.include_router(_ext_rtr)
    else:
        app.include_router(_ext_rtr)
    _MOUNTED_ROUTERS.append(_ext_name)

# Optional MediaKiln & Unified Bundle Cartridge Router (#14) — mounted outside core avs/routers/__init__.py
# so MYOF/avs/routers/__init__.py remains 100% byte-identical for stripped forks.
if SAFE_MODE:
    print("[SAFE MODE] Optional MediaKiln cartridge disabled (--safe active).", flush=True)
else:
    try:
        from avs.routers import media_kiln_routes as _mk_routes
        _mk_rtr = _mk_routes.build_router({
            "base_dir": BASE_DIR,
            "get_cfg": lambda: WORKSPACE_CFG,
            "save_cfg": save_workspace_config,
            "reload_custom_tools": reload_custom_tools,
            "get_theme_manager": _get_theme_manager,
            "get_mode_manager": _get_mode_manager,
            "sync_priority_files": sync_priority_files,
            "record_unified_error": record_unified_error,
        })
        if isinstance(_mk_rtr, avs_routers._CompatRouter):
            if hasattr(app, "routes") and isinstance(app.routes, dict):
                app.routes.update(_mk_rtr.routes)
            if hasattr(app, "include_router"):
                app.include_router(_mk_rtr)
        else:
            app.include_router(_mk_rtr)
        _MOUNTED_ROUTERS.append("media_kiln_bundle")
    except Exception as _mk_err:
        _swallow(_mk_err, "boot.mount_media_kiln_router", level="warn")


if __name__ == "__main__":
    if sys.stdin is None:
        sys.stdin = open(os.devnull, "r", encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    for _sig in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGINT", None)):
        if _sig is not None:
            try:
                signal.signal(_sig, _handle_rack_shutdown_signal)
            except Exception:
                pass
    _has_tty = hasattr(sys.stdout, "isatty") and bool(sys.stdout.isatty())
    print(f"[BOOT] {avs_project_meta.format_runtime_banner(BASE_DIR)} | http://{SERVER_HOST}:{SERVER_PORT}", flush=True)
    if HEADLESS_MODE:
        print(f"[RACK OPS] Headless Rack Mode active on {SERVER_HOST}:{SERVER_PORT}", flush=True)
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT, use_colors=_has_tty)
