"""
fieldkit/wmw_socket.py — ArVOS Industrial WMW Socket & Plug Contract (v1.0.0, MIT License).
100% Python Standard Library.

Turns Fieldkit LLM's internal "exposed wires" into a single standardized, self-describing
industrial plug (`GET /api/wmw/plug`). Any frontend shell — stock Windshield, Hello-WMW,
or a custom React/Vue/Svelte/Vanilla studio — calls `arvos.plug()` once on boot to discover:
  - Active runtime tier (`full_avs` vs `myof_mini`) & independent module versions
  - Live capability pins (Local GGUF, HF Gallery, BYOK APIs, ArVOS Workbench, Custom Tools,
    SpecPulse 2.0, Theme Engine 2.0, Explorer 2.0, World Pulse, Strongbox, MCP, GitHub OTA)
  - Canonical HTTP / NDJSON / OpenAI / MCP endpoint pins
  - CSS Theme Token contract (`--bg`, `--sidebar`, `--panel`, `--accent`, `--accent-soft`, `--text`, `--border`)
  - Fork & GitHub OTA routing metadata (`GITHUB_REPO` vs `UPSTREAM_RUNTIME_REPO`)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from fieldkit import kernel as avs_kernel
from fieldkit import project_meta as avs_meta

WMW_SOCKET_VERSION = "1.0.0"

CANONICAL_ENDPOINTS: Dict[str, str] = {
    "plug": "GET /api/wmw/plug",
    "status": "GET /status",
    "layer_health": "GET /api/system/layer_health",
    "auth_token": "GET /api/auth/token",
    "chat_stream": "POST /chat_stream",
    "openai_v1": "POST /v1/chat/completions",
    "select_model": "POST /select_model",
    "unload_model": "POST /unload_model",
    "download_model": "POST /download_model",
    "brain_mode": "POST /brain/mode",
    "save_api_slot": "POST /api_vault/slot/save",
    "hf_gallery": "GET /api/hf/gallery",
    "hf_search": "GET /api/hf/search",
    "custom_tools": "GET /api/custom_tools",
    "ui_shells": "GET /api/ui/shells",
    "themes": "GET /api/themes",
    "presets": "GET /api/presets",
    "modes": "GET /api/modes",
    "persona_status": "GET /api/persona/status",
    "policy_profiles": "GET /api/policy/profiles",
    "specpulse_ui": "GET /specpulse",
    "specpulse_specs": "GET /api/specpulse/specs",
    "specpulse_telemetry": "GET /api/specpulse/telemetry",
    "specpulse_ward": "GET /api/specpulse/ward",
    "ota_check": "GET /api/ota/check",
    "ota_update": "POST /api/ota/update",
}


CORE_PILLARS: Dict[str, str] = {
    "arvos": "FieldOS — Backend Engine, Agent Kernel, Toolbox & Policy",
    "windshield": "Windshield — Frontend Cockpit, Theme Engine 2.0 & Industrial Plug",
    "specpulse": "SpecPulse — Hardware Telemetry & PC Ward OOM Safeguard",
}

CARTRIDGE_CATALOG: Dict[str, Dict[str, str]] = {
    "persona_core": {"name": "PersonaCore", "icon": "🎭", "role": "Custom Modes, Ruffle Roleplay Vibe & Memory Graph"},
    "crate_shelf":  {"name": "CrateShelf",  "icon": "📂", "role": "Modular File Explorer, Local Roots & Cloud Vault"},
    "world_eye":    {"name": "World Eye",   "icon": "🌍", "role": "Offline 3D Vector Earth & Keyless OSINT/Aviation Radar"},
    "media_kiln":   {"name": "MediaKiln",   "icon": "🔥", "role": "Embedded KilnStudio (Vulkan sd-cli, Tag Forger), Diffusers, Music & Voice"},
    "bridge_rack":  {"name": "BridgeRack",  "icon": "🔌", "role": "MCP 2026-07-28, Telegram Mirror, Bluesky & Coder Forge"},
}

CANONICAL_STREAM_EVENTS: List[str] = [
    "step",
    "token",
    "thought",
    "workbench_io",
    "issue",
    "done",
    "error",
]

CANONICAL_THEME_TOKENS: Dict[str, str] = {
    "--bg": "Main canvas background",
    "--sidebar": "Navigation rail / drawer background",
    "--panel": "Card, popover, and composer surface",
    "--accent": "Primary action & active highlight color",
    "--accent-soft": "Secondary highlight / badge tint",
    "--text": "Primary foreground copy",
    "--border": "Hairline surface border",
}

STOCK_MINI_THEMES: List[Dict[str, Any]] = [
    {
        "id": "ether_midnight",
        "name": "Ether Midnight (Default)",
        "icon": "🌌",
        "colors": {"bg": "#0b1020", "sidebar": "#0f172a", "panel": "#161e31", "accent": "#6366f1", "accent_soft": "#38bdf8", "text": "#e5e7eb", "border": "#26324d"},
    },
    {
        "id": "obsidian_violet",
        "name": "Aether Violet",
        "icon": "🔮",
        "colors": {"bg": "#0d0e12", "sidebar": "#14151c", "panel": "#1b1d27", "accent": "#7c3aed", "accent_soft": "#a78bfa", "text": "#e5e7eb", "border": "#2b2e3d"},
    },
    {
        "id": "emerald_matrix",
        "name": "Emerald Matrix (Bop-It)",
        "icon": "🟢",
        "colors": {"bg": "#060b08", "sidebar": "#0a120d", "panel": "#0f1c14", "accent": "#10b981", "accent_soft": "#57a64a", "text": "#d1fae5", "border": "#1e3a28"},
    },
    {
        "id": "daylight_studio",
        "name": "Daylight Studio",
        "icon": "☀️",
        "colors": {"bg": "#f8fafc", "sidebar": "#eef2f6", "panel": "#ffffff", "accent": "#2563eb", "accent_soft": "#0284c7", "text": "#0f172a", "border": "#cbd5e1"},
    },
]



def _build_cartridge_status_map(cartridges: Optional[Dict[str, bool]], is_full: bool) -> Dict[str, Dict[str, Any]]:
    src = cartridges if cartridges is not None else getattr(avs_meta, "CARTRIDGES", {})
    return {
        cid: {**cmeta, "enabled": bool(src.get(cid, is_full))}
        for cid, cmeta in CARTRIDGE_CATALOG.items()
    }


def build_wmw_plug_manifest(
    base_dir: Optional[Path] = None,
    *,
    runtime_tier: str = "full_avs",
    capabilities: Optional[Dict[str, bool]] = None,
    custom_tools: Optional[Iterable[str]] = None,
    active_branches: Optional[Iterable[str]] = None,
    cartridges: Optional[Dict[str, bool]] = None,
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Builds the standardized `GET /api/wmw/plug` Industrial Socket manifest."""
    root = Path(base_dir).resolve() if base_dir is not None else Path(__file__).resolve().parent.parent
    mods = avs_meta.get_module_versions(root)
    mods["wmw_socket"] = WMW_SOCKET_VERSION
    pub = avs_meta.get_public_project_meta(root)
    is_full = (runtime_tier == "full_avs")

    default_caps: Dict[str, bool] = {
        "local_gguf": True, "hf_gallery": True, "byok_api": True, "arvos_workbench": True,
        "custom_tools": True, "specpulse": True, "themes": True, "github_ota": True,
        "stock_windshield": (root / "ui_studio.html").is_file(),
        "explorer_2_0": is_full, "world_pulse": is_full, "strongbox": is_full,
        "mcp_bridge": is_full, "telegram_bridge": is_full, "image_music_gen": is_full,
    }
    if isinstance(capabilities, dict):
        for k, v in capabilities.items():
            default_caps[str(k)] = bool(v)

    branches = list(active_branches) if active_branches is not None else avs_kernel.list_branch_names()
    gh_repo = pub["github_repo"]
    up_repo = pub["upstream_runtime_repo"]
    is_fork = (gh_repo.lower() not in ("enzeeeru/fieldkit-llm", "enzeeeru/aethervault-studio")) or (pub["project_name"] != "Fieldkit LLM") or (pub["ui_shell"] != "windshield")

    out: Dict[str, Any] = {
        "ok": True,
        "socket_name": "FieldOS Industrial WMW Socket",
        "socket_version": WMW_SOCKET_VERSION,
        "runtime_tier": runtime_tier,
        "banner": mods["banner"],
        "modules": mods,
        "pillars": dict(CORE_PILLARS),
        "cartridges": _build_cartridge_status_map(cartridges, is_full),
        "capabilities": default_caps,
        "arvos_branches": branches,
        "custom_tools": sorted(str(t) for t in (custom_tools or [])),
        "endpoints": dict(CANONICAL_ENDPOINTS),
        "stream_events": list(CANONICAL_STREAM_EVENTS),
        "theme_tokens": dict(CANONICAL_THEME_TOKENS),
        "github": {
            "repo": gh_repo,
            "upstream_runtime_repo": up_repo,
            "issues_url": pub["github_issues_url"],
            "is_fork": is_fork,
            "license": pub["license"],
            "maintainer": pub["maintainer"],
        },
    }
    if isinstance(extra_meta, dict):
        out["extra"] = extra_meta
    return out


def run_self_test() -> str:
    plug = build_wmw_plug_manifest(runtime_tier="full_avs")
    assert plug["ok"] and plug["socket_version"] == WMW_SOCKET_VERSION
    assert "chat_stream" in plug["endpoints"] and "plug" in plug["endpoints"]
    assert "token" in plug["stream_events"] and "done" in plug["stream_events"]
    assert "--accent" in plug["theme_tokens"]
    return "WMW_SOCKET_SELFTEST_OK"
