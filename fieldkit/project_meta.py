"""
fieldkit/project_meta.py — Single-File Project, Module Versions & Fork Identity (Fieldkit LLM / FieldOS / Windshield).
100% Python Standard Library.

FORKING UNDER THE MIT LICENSE (MYOF — Make Your Own Fork):
  Edit the constants below ONCE to rebrand your fork, set your custom UI shell,
  re-point support emails / GitHub links, and optionally keep pulling the upstream
  AVS Runtime from EnZeeeRu/fieldkit-llm while preserving your own files.

Security invariant:
  These values live in hashed source code (never mutable workspace_config.json) so a
  prompt injection or untrusted script cannot hijack OTA updates or reroute bug reports.
  Self-hosters running Docker/Headless racks may still override via environment variables.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

# --- Brand & Product Trio ---
PROJECT_NAME = "Fieldkit LLM"
PROJECT_SHORT = "FK"
OS_NAME = "FieldOS"
OS_FULL_NAME = "FieldOS (Fieldkit OS)"
UI_NAME = "Windshield"
UI_FULL_NAME = "Windshield (WMW Visualizer — Where's My Windshield)"

# --- Independent Module Version Numbers (within AVS Runtime) ---
FIELDKIT_RUNTIME_VERSION = "12.1.0"
FIELDKIT_RUNTIME_CODENAME = "Relay"
ARVOS_VERSION = "1.2.0"
WINDSHIELD_VERSION = "1.1.0"
SPECPULSE_VERSION = "2.0.0"
WMW_SOCKET_VERSION = "1.0.0"
WORLD_EYE_VERSION = "2.0.0"
PERSONA_CORE_VERSION = "2.0.0"


# --- Optional Plug-In Cartridges (Flip False or delete files to strip cleanly!) ---
# 3 Core Pillars are ALWAYS active: ArVOS (Backend) · Windshield (Frontend) · SpecPulse (PC Ward)
CARTRIDGES: Dict[str, bool] = {
    "persona_core": True,       # PersonaCore — Custom Modes, Ruffle Vibe & Memory Graph
    "crate_shelf": True,        # CrateShelf — Modular File Explorer & Vault Cloud
    "world_eye": True,          # World Eye — 3D Vector Earth & Keyless OSINT Radar
    "media_kiln": True,       # MediaKiln — Local Image, Music & Voice Studio
    "bridge_rack": True,      # BridgeRack — MCP, Telegram, Bluesky & Coder Forge
}

# Active frontend shell served at `/`. Default is `"windshield"` (`ui_studio.html`).
# Set to a folder name inside `custom_ui/` (e.g. `"hello_wmw"`) to serve your own WMW!
UI_SHELL = "windshield"
PROJECT_ORG = "The FieldkitLLM Project"
MAINTAINER_NAME = "Enzeru (AKA EnZeeeRu)"
MAINTAINER_ROLE = "Creator & Current Maintainer"
MAINTAINER_HANDLE = "EnZeeeRu"
TARGET_MAJOR_VERSION = "12.0.0"
TARGET_MAJOR_CODENAME = "Relay"
LICENSE_NAME = "MIT (Source Code & Modules) / CC BY 4.0 (FieldkitLLM Brand, Artwork & Manuals)"
CC_LICENSE_PLAIN = "FieldkitLLM © 2026 by The FieldkitLLM Project is licensed under Creative Commons Attribution 4.0 International. To view a copy of this license, visit https://creativecommons.org/licenses/by/4.0/"
CC_LICENSE_HTML = (
    '<a href="https://github.com/EnZeeeRu/fieldkit-llm">FieldkitLLM</a> © 2026 by '
    '<a href="https://github.com/EnZeeeRu/fieldkit-llm">The FieldkitLLM Project</a> is licensed under '
    '<a href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0 International</a>'
    '<img src="https://mirrors.creativecommons.org/presskit/icons/cc.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;">'
    '<img src="https://mirrors.creativecommons.org/presskit/icons/by.svg" alt="" style="max-width: 1em;max-height:1em;margin-left: .2em;">'
)

# --- Live Source Code Repo, Upstream Runtime & Support Dispatch (edit here when forking!) ---
GITHUB_REPO = "EnZeeeRu/fieldkit-llm"
UPSTREAM_RUNTIME_REPO = "EnZeeeRu/fieldkit-llm"
SUPPORT_EMAIL = "enzeeeru@proton.me"

BUG_REPORT_RELAY_URL = ""
OTA_SIGNING_PUBKEY_B64 = ""


def get_github_repo() -> str:
    env_slug = str(os.environ.get("AVS_GITHUB_REPO") or "").strip().strip("/")
    return env_slug or GITHUB_REPO


def get_upstream_runtime_repo() -> str:
    env_slug = str(os.environ.get("AVS_UPSTREAM_RUNTIME_REPO") or "").strip().strip("/")
    return env_slug or UPSTREAM_RUNTIME_REPO or GITHUB_REPO


def get_support_email() -> str:
    env_mail = str(os.environ.get("AVS_SUPPORT_EMAIL") or "").strip()
    return env_mail or SUPPORT_EMAIL


def get_bug_report_relay_url() -> str:
    env_url = str(os.environ.get("AVS_BUG_RELAY_URL") or "").strip()
    return env_url or BUG_REPORT_RELAY_URL


def get_ota_signing_pubkey_b64() -> str:
    env_pk = str(os.environ.get("AVS_OTA_PUBKEY_B64") or "").strip()
    return env_pk or OTA_SIGNING_PUBKEY_B64


def get_ui_shell() -> str:
    env_shell = str(os.environ.get("AVS_UI_SHELL") or "").strip().lower()
    raw = env_shell or str(UI_SHELL or "windshield").strip().lower()
    clean = "".join(ch for ch in raw if ch.isalnum() or ch in ("_", "-"))
    return clean or "windshield"


def get_github_issues_url() -> str:
    slug = get_github_repo()
    return f"https://github.com/{slug}/issues/new"


def get_active_shell_info(base_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Reads active UI shell metadata (stock Windshield or custom_ui/<UI_SHELL>/wmw.json)."""
    shell_id = get_ui_shell()
    root = Path(base_dir).resolve() if base_dir is not None else Path(__file__).resolve().parent.parent
    if shell_id == "windshield":
        return {
            "id": "windshield",
            "name": UI_NAME,
            "version": WINDSHIELD_VERSION,
            "is_custom": False,
            "manifest_ok": True,
            "entry_exists": (root / "ui_studio.html").is_file(),
        }
    shell_dir = root / "custom_ui" / shell_id
    wmw_path = shell_dir / "wmw.json"
    info: Dict[str, Any] = {
        "id": shell_id,
        "name": UI_NAME if UI_NAME != "Windshield" else shell_id,
        "version": "1.0.0",
        "is_custom": True,
        "manifest_ok": False,
        "entry_exists": (shell_dir / "index.html").is_file(),
    }
    if wmw_path.is_file():
        try:
            obj = json.loads(wmw_path.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                info["name"] = str(obj.get("name") or info["name"]).strip()[:64]
                info["version"] = str(obj.get("version") or "1.0.0").strip()[:24]
                entry = str(obj.get("entry") or "index.html").strip().lstrip("/\\")
                info["entry_exists"] = (shell_dir / entry).is_file()
                info["manifest_ok"] = True
        except Exception:
            info["manifest_ok"] = False
    return info


def format_runtime_banner(base_dir: Optional[Path] = None) -> str:
    """Formats a crisp single-line multi-module runtime banner for boot logs, CLI & forks."""
    sh = get_active_shell_info(base_dir)
    if sh["is_custom"]:
        ui_part = f"Shell: {sh['name']} v{sh['version']} (Windshield v{WINDSHIELD_VERSION} standby)"
    else:
        ui_part = f"UI: {UI_NAME} v{WINDSHIELD_VERSION}"
    return f"{PROJECT_NAME} | Fieldkit Runtime v{FIELDKIT_RUNTIME_VERSION} ({FIELDKIT_RUNTIME_CODENAME}) | {OS_NAME} v{ARVOS_VERSION} | {ui_part} | SpecPulse v{SPECPULSE_VERSION}"


def get_module_versions(base_dir: Optional[Path] = None) -> Dict[str, Any]:
    sh = get_active_shell_info(base_dir)
    return {
        "project_name": PROJECT_NAME,
        "avs_runtime": FIELDKIT_RUNTIME_VERSION,
        "codename": FIELDKIT_RUNTIME_CODENAME,
        "arvos": ARVOS_VERSION,
        "windshield": WINDSHIELD_VERSION,
        "specpulse": SPECPULSE_VERSION,
        "wmw_socket": WMW_SOCKET_VERSION,
        "world_eye": WORLD_EYE_VERSION,
        "persona_core": PERSONA_CORE_VERSION,
        "active_shell_id": sh["id"],
        "active_shell_name": sh["name"],
        "active_shell_version": sh["version"],
        "is_custom_shell": sh["is_custom"],
        "banner": format_runtime_banner(base_dir),
    }


def get_public_project_meta(base_dir: Optional[Path] = None) -> Dict[str, str]:
    sh = get_active_shell_info(base_dir)
    return {
        "project_name": PROJECT_NAME,
        "project_short": PROJECT_SHORT,
        "os_name": OS_NAME,
        "ui_name": UI_NAME,
        "ui_shell": sh["id"],
        "active_shell_name": str(sh["name"]),
        "active_shell_version": str(sh["version"]),
        "avs_runtime_version": FIELDKIT_RUNTIME_VERSION,
        "arvos_version": ARVOS_VERSION,
        "windshield_version": WINDSHIELD_VERSION,
        "specpulse_version": SPECPULSE_VERSION,
        "runtime_banner": format_runtime_banner(base_dir),
        "project_org": PROJECT_ORG,
        "maintainer": MAINTAINER_HANDLE,
        "maintainer_name": MAINTAINER_NAME,
        "maintainer_role": MAINTAINER_ROLE,
        "target_release": f"{TARGET_MAJOR_VERSION} ({TARGET_MAJOR_CODENAME})",
        "license": LICENSE_NAME,
        "github_repo": get_github_repo(),
        "upstream_runtime_repo": get_upstream_runtime_repo(),
        "github_issues_url": get_github_issues_url(),
        "support_email": get_support_email(),
        "relay_configured": "true" if bool(get_bug_report_relay_url()) else "false",
    }


def run_self_test() -> str:
    meta = get_public_project_meta()
    mods = get_module_versions()
    assert meta["os_name"] == "FieldOS" and meta["ui_name"] == "Windshield" and meta["ui_shell"] == "windshield"
    assert mods["avs_runtime"] == FIELDKIT_RUNTIME_VERSION and mods["arvos"] == "1.2.0" and mods["windshield"] == "1.1.0" and mods["specpulse"] == "2.0.0"
    assert "FieldOS v1.2.0" in mods["banner"] and "Windshield v1.1.0" in mods["banner"] and "SpecPulse v2.0.0" in mods["banner"]
    assert "/" in meta["github_repo"] and "@" in meta["support_email"]
    assert meta["github_issues_url"].startswith("https://github.com/")
    return "PROJECT_META_SELFTEST_OK"
