# 🧭 Fieldkit LLM `v10.0.0 — Ether` Developer & Modding Reference
### *"Any Owl Can Build a Tool, Theme, Mode, or Mod Pack — Safely, Locally, and Without Forking Core Code"*

> 🦉 **Quick AI-Ready Blueprint:** Looking for the single copy-paste specification designed to be fed straight into an AI model (or followed step-by-step by non-programmers)? Open **[`AOCC.md`](AOCC.md)** (*Any Owl Can Code* — **MIT License**).  
> 📖 **Everyday User Manual:** See **[`Fieldkit_LLM_Manual.pdf`](Fieldkit_LLM_Manual.pdf)** (licensed under **CC BY 4.0**).

---

## 1. Sacred Territory vs. OTA-Managed Core

Fieldkit LLM separates **OTA-managed core code** from **sacred user/modder folders**:

| Folder / File | Managed By | Touched by `/update`? | Purpose |
| :--- | :--- | :--- | :--- |
| `assistant_server.py`, `ui_studio.html`, `fieldkit/*` (incl. `fieldkit/routers/*`, `fieldkit/schemas/*`, `fieldkit/ui/*`), `locales/*`, `tests/*`, `deploy/*`, `requirements.lock.txt` | OTA (`manifest.json`) | Yes (syntax-gated) | Core engine, stock themes (`fieldkit/themes/`), stock modes (`fieldkit/modes/`), security shields |
| `Launch.bat`, `Launch.sh`, `manager.py` | Steam Evergreen Bootstrapper | Opt-in / auto self-relaunch | Cross-platform graphical launcher, `.venv` USB auto-healer & hydrator |
| **`custom_tools/`** | **You / Modders** | **Never** *(except `_` starters & official `council.py`/`ftp_drop.py`)* | Python `@fieldkit_tool` plugins, **Polyglot scripts** (`.js`/`.sh`/`.ps1`/`.bat`/`.rb`/`.lua`), Lifecycle `HOOKS`, & sub-app subfolders |
| **`custom_themes/`** | **You / Modders** | **Never** *(except `_template_theme/`)* | Drop-in `.json` + Zero-Telemetry `.css` theme packs |
| **`custom_modes/`** | **You / Modders** | **Never** *(except `_template_mode.json`)* | Drop-in `.json` workspace modes (system directive, temp, Lore/Workbench/Vibe toggles, theme/model pins) |
| `api_keys_vault.json`, `strongbox.json`, `strongbox_*.enc`, `stock_vault/` | **Strictly Local User** | **Never** | Unified BYOK credentials vault, Strongbox AES-256-GCM sealed files, Script Shield trust pins & Golden `.good` rollbacks |

**Zero-Click Folder Auto-Watch (`sync_if_changed()`):** `PluginRuntimeManager`, `ThemeManager`, and `ModeManager` compute microsecond `(name, mtime_ns, size)` fingerprints before every turn and API read. Drop or edit any file in `custom_tools/`, `custom_themes/`, or `custom_modes/` and it goes live on the **very next message**—zero clicks, zero restarts.

---

## 2. Python Plugin SDK (`custom_tools/<name>.py`)

Files starting with `_` (such as [`_hello_world.py`](custom_tools/_hello_world.py) and [`_template_tool.py`](custom_tools/_template_tool.py)) are ignored by the auto-loader. Copy and remove the leading `_` to activate immediately.

### Complete Python Plugin Contract
```python
from __future__ import annotations
from typing import Any, Dict
from fieldkit.tool_sdk import fieldkit_tool, get_toolbox

# Optional: missing pip dependencies trigger a 1-click "📦 Install Deps" button in Toolbox!
PIP_REQUIRES = []

PLUGIN_META = {
    "title": "My Plugin",
    "codename": "Owl",            # Direct `/owl [args]` in Chat & Web Terminal
    "tag": "mytool",              # Direct `@mytool [args]` in Composer @ Palette
    "version": "1.0.0",
    "author": "Your Handle",
    "icon": "🦉",
    "category": "utility",
    "description": "Concise 1-sentence description for UI cards and AI routing.",
    "default_arg": "",
    "synthesis_hint": "",
}

# Tier 1 Declarative Config Popup (`Settings -> Toolbox -> Configure`)
# Field types: text | textarea | number | slider | toggle | select | model_picker | folder_picker | secret
# NOTE: "secret" fields are automatically stored masked in local `api_keys_vault.json` (and sealed by Strongbox!).
CONFIG_SCHEMA = [
    {"key": "prefix", "type": "text", "label": "Output Prefix", "default": "Owl"},
    {"key": "api_secret", "type": "secret", "label": "Optional Secret", "default": ""},
]

@fieldkit_tool(
    name="run_my_tool",
    description="What it does and when AVS should invoke it.",
    trust_tier="safe_auto",       # "safe_auto" (read-only/safe) or "full_pc" (OS/network/writes)
    aliases=("mytool", "owl"),
    category="utility",
    timeout=30,
    tag="mytool",
)
def run_my_tool(query: str = "World", vault: Any = None) -> Dict[str, Any]:
    v = vault or get_vault()
    cfg = v.plugin_config("my_plugin") if (v and hasattr(v, "plugin_config")) else {}
    msg = f"{cfg.get('prefix', 'Owl')}: {query}"
    return {"ok": True, "summary": msg, "result": msg}

def self_test() -> str:
    res = run_my_tool("ping")
    assert res.get("ok") and "ping" in res.get("summary", "")
    return "MY_PLUGIN_OK"
```

### Live `vault` Runtime API Inside Python Plugins
* `vault.plugin_config("<stem>")` — Merged defaults + saved user config (with runtime secret hydration from `api_keys_vault.json`).
* `vault.complete(prompt, system="", max_tokens=256, role="auto", model_hint="", temperature=0.72)` — Lock-safe sub-LLM inference through local GGUF pool or Smart API waterfall.
* `vault.emit_step("🛠️ Working...")` — Streams a live step pill to the Web UI trace and Telegram status bar.
* `vault.stop_requested()` — Returns `True` when the user clicks **⏹️ Stop**.
* `vault.brain_is_parallel_safe()` — `True` when Smart API / Hybrid permits concurrent `ThreadPoolExecutor` LLM calls.
* `vault.call_tool("tool_name", {...})` — Calls another registered Aries tool safely.
* `vault.toolbox.search("kw")` / `vault.toolbox.schema("name")` — Lazy discovery for small-context 4B models.

---

## 3. Polyglot Scripts (Any Language) & The Subfolder Sub-App Rule

`fieldkit/tool_sdk.py` supports non-Python scripts directly in `custom_tools/`:
* **Supported Extensions:** `.js`, `.mjs`, `.cjs`, `.ts`, `.sh`, `.ps1`, `.bat`, `.cmd`, `.rb`, `.lua`, `.pl` (see [`custom_tools/_polyglot_demo.js`](custom_tools/_polyglot_demo.js)).
* **Top-Level Only (Subfolders Reserved for Sub-Apps):** Auto-discovery **strictly scans top-level files** and rejects symlinks. Place supporting modules, assets, or binaries inside `custom_tools/<my_app>/` while exposing one top-level entrypoint file (`custom_tools/<my_app>.js` or `.py`).
* **Universal JSON Comment Header (`AVS_TOOL_START` … `AVS_TOOL_END`):**
  ```javascript
  /* AVS_TOOL_START
  {
    "title": "Polyglot Probe",
    "codename": "Probe",
    "tag": "probe",
    "interpreter": "node",
    "trust_tier": "safe_auto",
    "description": "Inspect media via Node.js.",
    "parameters": {"query": "string"}
  }
  AVS_TOOL_END */
  ```
* **Execution & Secret-Stripped Environment:** AVS passes JSON arguments via `stdin` and `AVS_TOOL_ARGS` with `shell=False` and **strips all `*SECRET*`, `*TOKEN*`, `*KEY*`, `*PASSWORD*`, and `SPOTIPY_*` environment variables** before spawning child interpreters. Return JSON `{"ok": true, "summary": "..."}` or plain text on `stdout`.

---

## 4. Plugin Lifecycle Hooks (`HOOKS`)

Any `custom_tools/*.py` file can declare an optional `HOOKS` dict executed inside isolated try/except envelopes across both Gear 1 Reflex and Gear 2 / Operator turns (visible live in the **`🩻 X-Ray`** drawer):

```python
def on_before_prompt(ctx: dict, vault=None) -> dict:
    # ctx: {"user_msg", "workspace_mode", "mode_profile", "is_operator", "session_id"}
    return {"extra_context": "Active tabletop HP: 18/20"}

def on_tool_result(ctx: dict, vault=None) -> dict:
    # ctx: {"tool", "args", "output", "ok"}
    return {}

def on_after_reply(ctx: dict, vault=None) -> dict:
    # ctx: {"user_msg", "reply", "workspace_mode", "session_id"}
    return {}  # Optional: return {"reply": modified_text}

HOOKS = {
    "before_prompt_build": on_before_prompt,
    "on_tool_result": on_tool_result,
    "after_model_reply": on_after_reply,
}
```

---

## 5. Modular Theme Engine (`fieldkit/themes/` & `custom_themes/`)

* Stock themes (12 total, including `retro_90s`, `retro_2000s`, `retro_2010s`) live in `fieldkit/themes/`.
* User themes hot-load from `custom_themes/<id>/theme.json` (+ optional `theme.css`) or via **Settings → 🎨 Theme Studio & Cropper**.
* **Zero-Telemetry CSS Guard (`fieldkit/theme_kit.py`):** Strips `@import`, external `http(s)://` `url()` calls, and HTML/script breakouts; automatically scopes top-level and `@media`/`@supports` selectors under `body[data-theme-fx="<id>"]` while preserving `@keyframes`.
* **CLI Validator:** `python -m fieldkit.theme_kit test custom_themes/<folder_or_json>` (checks schema, CSS guard & WCAG AA `>= 4.5:1` contrast).

---

## 6. Custom Workspace Modes (`fieldkit/modes/` & `custom_modes/`) & Live X-Ray Inspector

* Ships 4 stock modes (`assistant`, `roleplay`, `worldbuilder`, `architect`) plus unlimited `custom_modes/<id>.json` files editable visually in **Settings → 🧬 Persona, User Card & Modes → 🎛️ Mode Studio**.
* Each mode controls `base_engine` (`assistant` vs `roleplay`), `temperature`, `enable_workbench`, `enable_lore`, `enable_vibe`, `system_prompt`, `allowed_tools`, `model_pin`, and `theme_override`.
* **CLI Validator:** `python -m fieldkit.mode_kit test custom_modes/<mode>.json`.
* **Live X-Ray Inspector (`🩻 X-Ray` / `GET /api/xray`):** Shows the exact assembled system prompt, dynamic context & hook injections, active mode/gear, resolved `@tag`/`/codename` directive, and tool RPC traces for both Gear 1 Reflex and Gear 2 / Operator turns.

---

## 7. `.avspack.zip` Mod Packs (`fieldkit/modpack.py`)

Bundle selected Tools (+ matching `custom_tools/<stem>/` sub-app folders), Custom Themes, and Custom Modes into one `.avspack.zip` under **Settings → 📦 Mod Packs & .ZIP Backup**.
* **Pre-Install Permission Diff (`POST /api/modpack/inspect`):** Writes 0 bytes to disk; enforces Zip-Bomb limits (max 200 files, max 25 MB uncompressed, max 100:1 ratio), blocks POSIX symlinks, restricts unpack paths strictly to `custom_tools/`, `custom_themes/`, and `custom_modes/`, and runs **Script Shield** across every tool, theme, and mode before installing.

---

## 8. Security Architecture: Script Shield, BYOK Vault & Local Strongbox

1. **Script Shield (`fieldkit/script_shield.py`):**
   * **Layer 1 (Always-On Offline):** Scans tools (Python AST + Polyglot), themes (CSS/script breakout), and modes (prompt-hijack/key-exfiltration) plus Trojan Source BiDi/invisible Unicode & Shannon entropy checks.
   * **Cryptographic Official Whitelist:** Official shipped AVS tools (`council.py`, `ftp_drop.py`, `_hello_world.py`, `_template_tool.py`, `_polyglot_demo.js`) are verified against `manifest.json` SHA-256—any 1-byte modification immediately revokes whitelist status.
   * **Layer 2 (SHA-256 Quarantine & Local Threat DB):** CRITICAL third-party files quarantine in `stock_vault/script_trust.json` before `exec_module()` ever runs until the user reviews findings and approves that exact SHA-256 hash. Local `stock_vault/threat_hashes.json` can be refreshed on demand.
   * **Layer 3 (Opt-In BYOK VirusTotal Hash-Only + Portable AV Handoff):** `GET /api/v3/files/{sha256}` sends **0 bytes of code** (cached locally for the 4 req/min free tier, blocked in Offline Mode). Local removal hands off cleanly to **Malwarebytes Free** (GUI reveal) or **ClamAV** / custom user AV path—never forcing Windows Defender.
   * **CLI Scanner:** `python -m fieldkit.script_shield scan custom_tools/<file>`.
2. **Unified BYOK Credentials Vault (`api_keys_vault.json`):**
   * All service secrets (Cloud LLMs, Spotify `127.0.0.1`, Telegram, Bluesky, Brave, VirusTotal, WebDAV/GDrive, GitHub OTA, MCP, and plugin `secret` fields) are stored strictly in `api_keys_vault.json` (0 secrets written to `workspace_config.json`, excluded from default `.ZIP` exports).
3. **Encrypted Local Strongbox & 2FA (`fieldkit/strongbox.py`):**
   * Optional zero-backdoor envelope encryption: random 256-bit Master Vault Key (RAM-only while unlocked), wrapped with OWASP `scrypt` (`N=2^16, r=8, p=2`) + `AES-256-GCM` across Password Slot + 8 single-use offline Recovery Codes (`AVS-XXXX-XXXX-XXXX`).
   * Supports pure-stdlib RFC 6238 TOTP 2FA (Google Authenticator / Authy / Aegis / 1Password) with 100% offline SVG QR generation.
   * Flushes SQLite WAL (`PRAGMA wal_checkpoint(TRUNCATE)`) and seals `api_keys_vault.json` + `memory_core.db` + profile + Spotify cache on Lock, Idle Auto-Lock, or Safe Shutdown.
   * Enforces HTTP `423 Locked` across private APIs (`HttpOnly`, `SameSite=Strict` cookie) + unified Telegram `/unlock` (with `deleteMessage`) & `/lock`, and wraps exports into AES-256-GCM `.avsvault` archives portable across any fresh AVS install.
   * **CLI Self-Tests:** `python -m fieldkit.strongbox selftest` and `python -m fieldkit.sandbox_lab selftest`.

---

> [!WARNING]
> **Unlocked Session & USB Boundary:** While Strongbox is unlocked, live working files are readable locally until you lock or safely shut down. Sudden power cuts or unplugging a USB drive bypasses `on_shutdown()` sealing — always click **🔒 Lock** first.

> [!CAUTION]
> **Plain LAN HTTP & Telegram Transport:** Plain `http://` LAN access is for trusted private routers only (use HTTPS via `deploy/nginx.conf.example` or Tailscale on untrusted networks). Telegram `/unlock` traverses Telegram's servers even with `deleteMessage` — always enable **2FA TOTP**. Upfront notice per **MIT ("AS-IS")**: zero author liability.

## 9. Offline Verification & Testing Suite

Run every gate locally before sharing a mod or opening a PR:
```bash
python tests/smoke.py
python -m fieldkit.tool_sdk test custom_tools/<your_tool>.py
python -m fieldkit.theme_kit test custom_themes/<your_theme>
python -m fieldkit.mode_kit test custom_modes/<your_mode>.json
python -m fieldkit.script_shield scan custom_tools/<your_tool>
python -m fieldkit.strongbox selftest
python -m fieldkit.sandbox_lab selftest
```

> **Licensing:** Source code, `AOCC.md`, and `DEVELOPER_GUIDE.md` are **MIT License ("AS-IS", zero warranty/liability)**. Brand logos, emblems, stock themes, and `Fieldkit_LLM_Manual.pdf` are **CC BY 4.0** (free for monetized Reels/videos with attribution to **Enzeru / EnZeeeRu**).


## Unified Error Audit Hub (`v8.5.6`)
All 22 structured error codes (**`ERR-01`..`ERR-22`**) — `format_predetermined_error()`, global HTTP exceptions, **Tool Gauntlet** (`ERR-15`), **Self-Heal Verify** (`ERR-16`), **Workspace Export/Import** (`ERR-17`), **CLI Smoke Suite** (`ERR-18`), **Workbench** (`ERR-19` / `vault.report_error()`), **Plugin Runtime** (`ERR-20`), **Script Shield** (`ERR-21`), and **Strongbox** (`ERR-22`) — flow through `record_unified_error()` into `error_audit.log` (2 MB auto-rotation), `GET /api/errors/recent`, `STATE['error_history']` + `STATE['last_debug']['last_issue']`, and `HOOKS['on_error']` across enabled plugins.


## 100% Capability Discovery & On-Demand Plugin Guides (`v8.5.6`)
- Every public `_LiveInProcessVault` method is indexed in `WORKBENCH_HELP_TOPICS` (20 topics, 100% coverage verified by `tests/smoke.py`) and discoverable via `vault.help('topic')` + `GET /api/capabilities/summary`.
- Custom Python & Polyglot plugins support optional `ai_instructions` + `examples` (scanned by Script Shield for prompt-injection hijacks and loaded on demand via `vault.toolbox.schema('name')` or `@tag`/`/codename`).


---

## 10. Modular Architecture, Contracts, i18n & Ticketed Error Hub (`v11.2.4 Granite`)

```mermaid
flowchart TB
  REQ["Browser / LAN / CLI Request"] --> LG["lan_guard Middleware (Host / Origin / X-Fieldkit-Token / Strongbox 423 / UUID Correlation ID)"]
  LG --> CORE["assistant_server.py (Chat Stream, Status, Media, Polyglot Workbench)"]
  LG --> RTRS["fieldkit/routers/ (16 APIRouters · 354 Locked OpenAPI Routes)"]
  CORE --> SPEC["fieldkit/schemas/rpc_contracts.json (Single Source: 84 RPCs · 122 Tools · 22 ERR Codes)"]
  RTRS --> ENGS["Modular Engines (kernel · workbench · inference_boost · llama_sidecar · mcp_bridge · workspace_rag · vram_guard · error_hub)"]
  SPEC --> GEN["Generated Artifacts: fieldkit/ui/rpc_contracts.js + rpc_contracts.d.ts"]
  ENGS --> DB["SQLite WAL Vaults + Strongbox v2 AES-256-GCM + Scrubbed FK-TKT-* Logs"]
```

* **Modular FastAPI Routers (`fieldkit/routers/*.py`):** Domain endpoints are carved out of `assistant_server.py` into **16** focused `APIRouter` modules (`13` core routers + `3` modular/cartridge routers: `media_kiln_routes.py`, `lang_skills_routes.py`, `inference_routes.py`) mounted via `fieldkit.routers.mount_all_routers()` and conditional cartridge checks. `tests/test_backend_wiring.py` enforces zero duplicate routes, zero import cycles, and Power-of-10 compliance.
* **Single-Source RPC & Error Contracts (`fieldkit/rpc_contracts.py` & `fieldkit/schemas/`):** `rpc_contracts.json` is the canonical source for all **84** `/workbench/rpc` methods and **22** error codes (`ERR-01..ERR-22`). After editing contracts, run `python -m fieldkit.rpc_contracts generate` and `python -m fieldkit.rpc_contracts audit` (`issue_count == 0`).
* **Zero-CDN Modular Browser Cockpit (`fieldkit/ui/*.js`, `fieldkit/ui/icons.js`):** All Windshield `v1.1.0` UI modules live in zero-build vanilla JS IIFEs sharing `window.fkIcon`, `window.fkDomainBadge`, `window.ensureLeafletLoaded`, `window.AvsDom.escHtml`, `window.AvsTokenEstimator`, `window.AvsVisibilityPoller`, and `window.AvsCockpit`.
* **Drop-In Multi-Language Packs (`locales/` & `custom_locales/`):** Drop any `<code>.json` file into `custom_locales/` (or export a template via `GET /api/lang/template?code=pt`). Missing keys automatically fall back to `locales/en.json`, and `applyStudioLocale()` preserves inline `<svg>` icons inside localized buttons.
* **Unified Error Tickets (`FK-TKT-YYYYMMDD-XXXXXX` -> `enzeeeru@proton.me`):** Every `record_unified_error()` and bootstrapper crash stamps a Ticket ID tied to its UUID `correlation_id` and generates 100% secret-scrubbed support bundles via `GET /api/errors/ticket/{ticket_id}` and `POST /api/errors/ticket_bundle`.
* **Reproducible Cross-Platform Dependencies & Signed OTA (`requirements.lock.txt`, `fieldkit/updater.py`):** `manager.py` and `deploy/Dockerfile` pin packages via `requirements.lock.txt` across Windows, macOS, and Linux. `fieldkit/updater.py` supports optional Ed25519 detached `manifest.sig` signature verification (`python -m fieldkit.updater selftest`).

---

## 11. `v11.2.4 — Granite` Platform Architecture (FieldOS `v1.2.0` · Windshield `v1.1.0` · MYOF `v2.9.0`)

- **Manifesto & Agent Contracts:** See [`FIELDKIT_LLM_MANIFESTO.md`](FIELDKIT_LLM_MANIFESTO.md), [`ARCHITECTURE.md`](ARCHITECTURE.md), [`AGENTS.md`](AGENTS.md), and [`SECURITY.md`](SECURITY.md).
- **1-File Fork Identity (`fieldkit/project_meta.py`):** Centralizes `GITHUB_REPO`, `SUPPORT_EMAIL`, `UI_SHELL`, `CARTRIDGES`, `BUG_REPORT_RELAY_URL`, and `OTA_SIGNING_PUBKEY_B64` for instant MIT forks.
- **FieldOS `v1.2.0` Kernel, Polyglot Workbench & Lazy-GBNF (`fieldkit/kernel.py`, `fieldkit/workbench.py`, `fieldkit/inference_boost.py`, `fieldkit/policy.py`):** ~250-token post-prefix KV-safe Dashboard, 7 shallow driver branches (`45/45` 3-way parity), REPL auto-print on final expressions, polyglot execution (`Python`, `Node/JS/TS` via auto-generated zero-dep `vault.mjs`, `Bash`, `PowerShell`, `Ruby`, `PHP`, `Lua`, `Perl`), 3-dialect Lazy-GBNF tool calling, `register_branch()` extension API, and $S_1 \circ S_2$ compositional exfiltration taint tracking.
- **Multi-Host File Engine (`fieldkit/file_hosts.py` + `fieldkit/routers/file_hosts.py`):** 11 hosting providers (Gofile, Litterbox, Pixeldrain, storage.to, Filebin, BuzzHeavier, Catbox, tmpfiles, 1Fichier, pure-stdlib SigV4 S3, RFC 4918 WebDAV) backed by Strongbox-sealed `stock_vault/file_hosts.db` and `job_queue.py` streaming jobs.
- **World Eye `v2.0.0` & SpecPulse `v2.0.0`:** Offline 3D Vector Earth + lazy opt-in 2D Leaflet map + keyless `adsb.fi v3` flight radar (`/worldeye`), paired with living SVG hardware telemetry + PC Ward OOM/MoE/disk circuit breaker (`/specpulse`).
- **Custom WMW Starter SDK & MYOF `v2.9.0` (`custom_ui/_template_wmw/`, `MYOF/`, `scripts/myof_init.py`):** Zero-dependency `fieldos_client.js` + `UI_SHELL` switcher (with permanent `/windshield` fallback to stock UI).
- **One-Command Release Gate:** Run `python scripts/release_check.py` (runs Power-of-10 audit, `node --check`, `tests/smoke.py`, `tests/test_backend_wiring.py`, `tests/test_v10_integration.py`, `tests/test_v9_integration.py`, `tests/test_dirty_upgrade.py`, `MYOF/scripts/verify_my_fork.py`, and CRLF/LF checks).
