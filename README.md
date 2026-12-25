<div align="center">
  <img src="fieldkit_logo.svg" alt="Fieldkit LLM Logo" width="126" />&nbsp;&nbsp;<img src="release_emblem.svg" alt="Fieldkit LLM Core Emblem" width="126" />

  <h1>Fieldkit LLM v12.2.0 — Relay (FieldOS · Windshield · Hardware Monitor · World Eye · MYOF)</h1>
  <p><strong>100% Portable, Zero-Telemetry Local AI Workstation, Polyglot Workbench, Vault Cloud &amp; DLNA Media Server, and Modular Fork Factory</strong></p>

  <p>
    <a href="https://github.com/EnZeeeRu/fieldkit-llm/releases">
      <img src="https://img.shields.io/badge/Release-v12.2.0%20Relay-ff6a00?style=for-the-badge&logo=github" alt="Release v12.2.0 Relay" />
    </a>
    <img src="https://img.shields.io/badge/Python-3.10%2B-38bdf8?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20Linux-64748b?style=for-the-badge" alt="Windows | macOS | Linux" />
    <a href="LICENSE"><img src="https://img.shields.io/badge/Code%20License-MIT-10b981?style=for-the-badge&logo=opensourceinitiative&logoColor=white" alt="MIT License" /></a>
    <a href="https://creativecommons.org/licenses/by/4.0/"><img src="https://img.shields.io/badge/Assets%20%26%20Docs-CC%20BY%204.0-ff6a00?style=for-the-badge&logo=creativecommons&logoColor=white" alt="CC BY 4.0" /></a>
  </p>

  <p>
    <a href="https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/Bootstrapper">
      <img src="https://img.shields.io/badge/Download%20Bootstrapper%20v12.2.0%20(3--File%20Launcher)-ff6a00?style=for-the-badge" alt="Download Bootstrapper v12.2.0" />
    </a>
    &nbsp;
    <a href="https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/MYOF">
      <img src="https://img.shields.io/badge/Download%20MYOF%20Mini--Runtime%20v2.9.1-d97706?style=for-the-badge" alt="Download MYOF Mini-Runtime v2.9.1" />
    </a>
    &nbsp;
    <a href="https://github.com/EnZeeeRu/fieldkit-llm/raw/main/Fieldkit_LLM_Manual.pdf">
      <img src="https://img.shields.io/badge/Download%20Manual%20(PDF)-0284c7?style=for-the-badge" alt="Download Manual PDF" />
    </a>
    &nbsp;
    <a href="AOCC.md">
      <img src="https://img.shields.io/badge/AOCC%20Modding%20Bible%20(MIT)-10b981?style=for-the-badge" alt="AOCC Any Owl Can Code (MIT)" />
    </a>
    &nbsp;
    <a href="FIELDKIT_LLM_MANIFESTO.md">
      <img src="https://img.shields.io/badge/Engineering%20Manifesto-475569?style=for-the-badge" alt="Fieldkit LLM Manifesto" />
    </a>
  </p>

  <p>
    <a href="#features">Features</a>
    &nbsp;•&nbsp;
    <a href="#architecture">Modular Architecture</a>
    &nbsp;•&nbsp;
    <a href="FIELDKIT_LLM_MANIFESTO.md">Manifesto</a>
    &nbsp;•&nbsp;
    <a href="MYOF/README.md">MYOF Fork Kit</a>
    &nbsp;•&nbsp;
    <a href="MYOF_MANUAL.md">MYOF Manual</a>
    &nbsp;•&nbsp;
    <a href="DEVELOPER_GUIDE.md">Plugin Dev Guide</a>
    &nbsp;•&nbsp;
    <a href="#specpulse">SpecPulse</a>
    &nbsp;•&nbsp;
    <a href="#quick-start">Quick Start</a>
    &nbsp;•&nbsp;
    <a href="#console-commands">Console Commands</a>
    &nbsp;•&nbsp;
    <a href="#changelog">Changelog</a>
    &nbsp;•&nbsp;
    <a href="#transparency">Privacy &amp; Transparency</a>
    &nbsp;•&nbsp;
    <a href="#license">License</a>
  </p>
</div>

---

### `v12.2.0 — Relay` (Full-Stack Audit, Smart API Visibility, Broken Wiring Fixes, Safe JSON & Accessibility Overhaul)

* **Smart API Waterfall & Failsafe Fixes (`fieldkit/provider_adapter.py`, `assistant_server.py`):** Gated `usage_callback()` behind `http_ok` across all 4 streaming adapters (`OpenAICompatAdapter`, `AnthropicAdapter`, `GeminiNativeAdapter`, `OllamaAdapter`) so failed HTTP requests no longer bill fake prompt tokens or overwrite live telemetry. Logged real HTTP status tags and error messages (up to 160 chars instead of 45) via `set_step()` on every hop, silent `tools=None` retry, and local failsafe fallback. Updated `last_debug["model"]` / `gpu_active` and the capability manifest after Smart API, sidecar, or local failsafe selection (eliminating bogus `Model: None`), removed the duplicate hardcoded `VULKAN GPU (-1 layers)` load log, logged real `step_mmap`, and switched `/api_vault/test_models` to `normalize_provider_base_url()`.
* **Broken Frontend Wiring Fixed (`fieldkit/ui/v9_workspace_mcp.js`, `fieldkit/ui/chat_core.js`, `fieldkit/kiln/ui_kiln.html`, `fieldkit/kiln/kiln_dispatch.py`):** Implemented the missing `saveMcpInboundScopeUI()`, `copyMcpClientSnippetUI()`, and `refreshMcpInboundStatusUI()` handlers for the Inbound `/mcp` 3-Tier Scope Switch card; fixed Double-Esc calling `/stop` (404) → `/stop_generation`; fixed KilnStudio ZIP export (`/api/kiln/export/zip`), added missing `txt_url` with single `img.stat()` caching, cleared stale inspector metadata on delete, stopped checkbox selection from re-fetching the entire gallery, and escaped all 20 `JSON.stringify` inline `onclick` attributes.
* **107 Unguarded `.json()` Calls Hardened (`fieldkit/ui/*.js`):** Guarded remaining raw `.json()` calls across 16 modular UI scripts via `window.fkSafeJson()` so non-JSON 403/423/500 responses never trigger unhandled promise rejections.
* **De-Obfuscation, Performance & Accessibility (`assistant_server.py`, `fieldkit/routers/plugin_routes.py`, `fieldkit/ui/loaders.css`, `ui_studio.html`):** Cleaned remaining user-facing `Wings`, `Aries`, `AetherVault`, `ArVOS`, and `Lazy GBNF` strings (decoupling `plugin_routes.py`'s `Fieldkit Script Shield` check safely), deduplicated `list_local_models()` and `get_local_lan_ip()` calls in `/status`, added keyboard `:focus-visible` outlines and light-theme inline contrast overrides (`uefi_light` / `daylight_studio`), and clarified topbar labels/tooltips (`Controls`, `Master Preset`, `Isolated Workspace`).

### `v12.1.2 — Relay` (Gauntlet Smoke Suite Fix, Traceback Tail & Backend Codename Cleanup)

* **Gauntlet `smoke_suite` Windows Fix (`tests/test_v9_integration.py`, `tests/test_dirty_upgrade.py`, `assistant_server.py`):** Expanded `shutil.ignore_patterns()` so isolated smoke copies never duplicate user media/PDF/asset/venv folders (`priority_pdfs`, `memory_vault`, `dlna_media`, `custom_assets`, `temp_cache`, `workspaces`, `presets`, `venv`, `*.safetensors`, etc.) into `%TEMP%` (fixing ~136s Windows stalls/failures), passed `PYTHONIOENCODING=utf-8` / `PYTHONUTF8=1` when running `tests/smoke.py`, and reported the last 2 error lines (actual exception + cause) instead of truncating the first 72 characters of `Traceback`.
* **Backend Gauntlet & Manual Codename Cleanup (`assistant_server.py`, `fieldkit/manual_assets.py`):** Renamed internal gauntlet step IDs/labels and terminal help text (`custom_plugins` / `api_gateway` / `vram_gpu` instead of `Talons`, `Roost`, `Perch`, `Wings`, `Aries`) and replaced `Lazy-GBNF` / `WINGS` / `Perch` in the in-app manual & generated PDF.

### `v12.1.1 — Relay` (Plain-English Labels, Theme Factory Fixes, Dynamic Loaders & Modern UI Polish)

* **Confusing Codename Cleanup (`ui_studio.html`, `locales/en.json`, `locales/es.json`, `README.md`):** Replaced internal jargon in visible UI labels and tooltips with plain-English names (`Web Search` instead of `Snoot`, `Run Self-Check` instead of `/wings` button label, `Low-VRAM Safe CPU VAE` instead of `Polaris-Safe`, `Strict Tool-Call Formatting` instead of `Lazy GBNF`, `UI Extensions` / `Files & Cloud` / `Hardware Monitor` descriptors), while preserving all underlying aliases (`/wings`, `/quill`, `aether_violet`). Fixed the duplicate `"FieldOS FieldOS"` label in the Manual modal.
* **Theme Factory End-to-End Fixes (`fieldkit/theme_kit.py`, `MYOF/fieldkit/theme_kit.py`, `ui_studio.html`):** Added pure-stdlib WCAG relative luminance & `contrast_ratio()` helpers and returned `contrast_bg` / `contrast_panel` from `export_custom_theme()` (fixing the `undefined:1` readout), preserved sanitized `svg_backdrop_markup` on reload so re-saving a custom theme never wipes its SVG backdrop, replaced the brittle CSS live-preview regex with a brace-depth scoper supporting `@media` and `@keyframes`, collected SVG sanitizer warnings, added `THEME_PRESETS` fallback in `applyThemePreset()`, and reset deleted custom themes to `fieldkit_slate` (Carbon Orange).
* **Selectable Dynamic Loading Animations (`fieldkit/ui/loaders.css`, `fieldkit/ui/chat_core.js`, `assistant_server.py`, `ui_studio.html`, `fieldkit/ui/search.js`):** Added 6 zero-CDN, GPU-composited (`opacity`/`transform`) animations with `prefers-reduced-motion` slowdowns and forced-colors support (`Horizon Beam` default, native `<progress>` `Orbital Ring` with `@property` + `mask-image` fallback, `Harmonic Dots`, `Signal Equalizer`, `Telemetry Matrix`, and `Editorial Shimmer`), plus a live interactive picker in **Settings -> Themes** persisted via `loading_animation`.
* **Layout, Non-JSON Guards & Modern UI Polish (`fieldkit/ui/studio.css`, `fieldkit/ui/loaders.css`, `fieldkit/ui/chat_core.js`, `fieldkit/ui/v10_hf_gallery.js`, `fieldkit/ui/file_hosts.js`, `fieldkit/ui/v9_lang_proofread.js`):** Docked the Right Studio HUD cleanly beside the chat on `>=1180px` laptop/desktop widths (no longer overlapping welcome cards or composer at `1280px`/`1366px`), shortened and capped the topbar busy indicator (`Busy...`) so adjacent chips never clip, added composer `:focus-within` glow + smooth message entry transitions, upgraded the chat message action bar to uniform monochrome SVG icons, and guarded `.json()` calls with `window.fkSafeJson()` across gallery, file-host, and proofreader modules.

### `v12.1.0 — Relay` (Live QA Hotfix, LAN Sync Wiring, SpecPulse Fix & UI Polish)

* **Critical Live-Test Fix (`assistant_server.py`, `tests/test_backend_wiring.py`):** Moved 11 missing `inference_routes.py` keys (`load_api_vault`, `save_api_vault`, `get_local_lan_ip`, `get_server_port`, `list_local_models`, `load_local_model`, `unload_local_model`, `load_failsafe_if_needed`, `get_system_ram_info`, `dispatch_brain_stream`, `llm_lock`) into `_EXTRA_ROUTER_CTX`, resolving `KeyError: 'load_api_vault'` on `/api/lan_server/*` & `/v1/*` rig routes, and added an automated regression gate.
* **Mini SpecPulse Live Telemetry Fix (`ui_studio.html`):** Fixed field-name mismatch (`cpu_total`, `gpu_util`, `ram_pct`, `per_core`) so Mini SpecPulse sparklines and badges update live instead of displaying `0%`.
* **LAN Pairing, Remote Access & Inbound `/mcp` UI (`ui_studio.html`, `fieldkit/ui/lan_server.js`):** Wired QR pairing badge, Tailscale/Cloudflare/ngrok/Nginx snippet buttons, `Check Sync` / `Pull Sync` actions, and the 3-Tier Inbound `/mcp` Scope Switch (`read_only` / `workspace_write` / `full_operator`, pause toggle, Copy Client JSON).
* **UI/UX & Legacy Polish (`ui_studio.html`, `fieldkit/ui/tokens.css`, `fieldkit/ui/chat_core.js`, `fieldkit/`):** Added `.fkvault` to workspace import file picker, fixed `obsidian_violet` theme preset buttons, scrubbed `AetherVault-MediaKiln` / `AetherVault Studio` runtime User-Agent & export strings, fixed `Escape` closing `@` palette / mobile drawer + clearing stuck backdrop above `960px` (Double-Esc only fires `/stop` while generating), added Carbon-Orange `accent-color` for native sliders/checkboxes, readable dark-theme links, elevated toast offset above composer, shortened Settings modal header, and updated plain-English labels (`Telegram`, `Reset to Carbon Orange`, `Script Shield`, `FieldOS agent`).

## Connect Fieldkit via MCP (Gemini, ChatGPT, Claude, Cursor, VS Code &amp; Any MCP Client)

Connect external AI apps to your local Fieldkit LLM workspace via the built-in Streamable HTTP `/mcp` server (`Settings -> Connections -> MCP Tools & Data Sources`):

* **Local Clients (`http://127.0.0.1:8000/mcp` — Claude Desktop, Gemini CLI, Cursor, VS Code):**
  ```json
  {
    "mcpServers": {
      "fieldkit": {
        "url": "http://127.0.0.1:8000/mcp",
        "headers": { "Authorization": "Bearer <YOUR_MCP_AUTH_TOKEN>" }
      }
    }
  }
  ```
* **Remote Web/Mobile Apps (Gemini Connected Apps, ChatGPT Custom MCP):** Expose port `8000` over HTTPS using Tailscale Funnel, Cloudflare Tunnel/Access, or ngrok. Fieldkit serves native OAuth 2.1 + PKCE S256 discovery (`/.well-known/oauth-protected-resource`, `/.well-known/oauth-authorization-server`, `/mcp/authorize`, `/mcp/token`) with a 3-Tier Scope Switch (`read_only` · `workspace_write` · `full_operator`).
* **Independent Project Notice:** Fieldkit LLM is an independent open-source project by **The FieldkitLLM Project** (`Enzeru (AKA EnZeeeRu)`), **Tuned for Gemma 4 (Tier-1 Reference)**, and is not affiliated with or endorsed by Google LLC. Code is **MIT** licensed; brand, artwork &amp; manuals are **CC BY 4.0**.

## Release Downloads (`GitHub Releases`)

| Package | Version | What's Inside | Direct Download |
| :--- | :---: | :--- | :--- |
| **3-File Bootstrapper** *(Full Fieldkit LLM)* | **`v11.2.4`** | `Launch.bat`, `Launch.sh`, `manager.py` — auto-hydrates the complete verified runtime from `main`, builds `.venv`, and self-updates via SHA-256 `manifest.json`. | [**Download Bootstrapper (`Fieldkit_LLM_Bootstrapper_v11.2.4.zip`)**](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/Bootstrapper) |
| **MYOF Mini-Runtime** *(Make Your Own Fork)* | **`v2.9.0`** | Self-contained `Hello-WMW` fork factory (`47` files), `myof_wizard.py`, `verify_my_fork.py`, `pack_bootstrapper.py`, selective module picker (`--modules`), SpecPulse `2.0`, World Eye `2.0`. | [**Download MYOF Starter (`Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`)**](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/MYOF) |

---

## What's New in `v11.2.4 — Granite` (`AVS v11.2.4` · `FieldOS v1.2.0` · `Windshield v1.1.0` · `SpecPulse v2.0.0` · `World Eye v2.0.0` · `MYOF v2.9.0`)

Fieldkit LLM `v11.2.4 — Granite` follows the permanent rules in [`FIELDKIT_LLM_MANIFESTO.md`](FIELDKIT_LLM_MANIFESTO.md) — **Offline-First Always, Zero Data Gathering, Portable, Built for Mid-Tier PCs, and Hackable from the Ground Up** — turning compact 2B–9B local models into capable, reliable daily assistants:

* 🟣 **AVS Runtime (`v11.2.4 Granite`) & Permanent 3-File Bootstrapper:** `16` modular FastAPI routers (`13` core + `3` modular/cartridge, `354` locked OpenAPI routes, `0` duplicates, `0` import cycles across `74` `fieldkit/` modules), hardened `/api/source_preview` secret/boundary isolation, headless X11 & Tkinter `TclError` CLI fallbacks, and dynamic `project_meta` defaults across `updater.py`, `error_hub.py`, and `world_feeds.py`.
* 🔵 **FieldOS (`v1.2.0`) — Polyglot Workbench & Small-LLM Parity:** Fixed subprocess `vault.py` shim gaps (`_rpc_long`, `web(engine, max_results)`, `generate_image`, `generate_music`, callable `vault.coder`), added REPL auto-print so small models omitting `print()` never lose tool output, shipped **Polyglot Workbench** (`Python`, `Node/JS/TS` with auto-generated zero-dep `vault.mjs` RPC bridge, `Bash`, `PowerShell`, `Ruby`, `PHP`, `Lua`, `Perl`), bridged **Lazy-GBNF** 3-dialect JSON tool calls & dotted FieldOS actions directly into `extract_inline_tool_calls()`, and protected code blocks & math in `fieldkit/model_polish.py`.
* 🟠 **Windshield (`v1.1.0`) — Zero-CDN Inline SVG UI & Offline Purity:** Eliminated eager third-party `unpkg.com` Leaflet loads and Google favicon tracking URLs (now opt-in lazy Leaflet with automatic offline 3D Vector Earth fallback + deterministic local SVG domain badges); replaced prototype chrome emojis across sidebar, HUD, composer, drawers, view headers, and all 13 Settings tabs with a cohesive inline `<svg>` symbol sprite (`fieldkit/ui/icons.js`), locale-safe SVG label preservation (`EN`/`ES`), and bottom-anchored non-overlapping toasts.
* 🟢 **SpecPulse (`v2.0.0` — PC Ward Safeguard) & World Eye (`v2.0.0`):** Living SVG hardware telemetry, Vulkan diagnostics, **PC Ward** OOM/split-GGUF/`mmproj`/disk circuit breaker (`python -m fieldkit.specpulse_ui`), plus offline 3D Vector Earth with UTC solar terminator, `adsb.fi v3` keyless flight enrichment, military radar, and NASA EONET hazards (`python -m fieldkit.world_eye_ui`).
* 🧩 **5 Optional Plug-In Cartridges (Toggle via `CARTRIDGES` in `fieldkit/project_meta.py`):** **`PersonaCore`** (Custom Modes, Ruffle Vibe & Memory Graph) · **`CrateShelf`** (Modular Explorer, `11`-Host Cloud Vault & DLNA) · **`World Eye v2.0.0`** · **`MediaKiln`** (Vulkan `sd-cli` + Offline Tag Forger + Music/Voice) · **`BridgeRack`** (MCP `2026-07-28`, Telegram, Bluesky & Coder Forge).
* 🔴 **NASA/JPL Power-of-10 Safety Gate & Encrypted Strongbox:** Automated `fieldkit/power10_guard.py` + `tests/test_backend_wiring.py` + `scripts/release_check.py` release gate enforcing zero recursion, bounded loops, concise functions, zero `eval`/`exec`/`shell=True`, `84/84` RPC schema parity, `122` built-in tools, Strongbox AES-256-GCM + 2FA, and dotfile-free `manifest.json`.
* 🛠️ **MYOF Fork Factory ([`MYOF/`](MYOF/README.md) · `v2.9.0` · `47` Files):** Self-contained `Hello-WMW` (*"Where's My Windshield?"*) starter with inline SVG header, `EnZeeeRu/fieldkit-llm` bootstrapper defaults, complete `media_kiln` cartridge file manifest, headless CLI fallback in `myof_manager.py --modules`, 60-second `myof_wizard.py`, 6-gate `verify_my_fork.py`, and `pack_bootstrapper.py`.

### Developer, Forking & AI Agent Documentation Map

| Signal | Document / Folder | Purpose |
| :---: | :--- | :--- |
| 🟣 | **[`FIELDKIT_LLM_MANIFESTO.md`](FIELDKIT_LLM_MANIFESTO.md)** | **Permanent Engineering Directives** — Offline-first, zero telemetry, portable, mid-tier PCs, hackable, lean deps |
| 🟣 | **[`MYOF/`](MYOF/README.md)** | **Self-Contained MYOF Fork Factory (`v2.9.0`)** — `Hello-WMW`, `myof_wizard.py`, `verify_my_fork.py`, `pack_bootstrapper.py`, `bootstrapper_sample/`, `SpecPulse 2.0` & `World Eye 2.0` |
| 🟣 | **[`MYOF_MANUAL.md`](MYOF_MANUAL.md)** | **Make Your Own Fork Manual** — **3-Pillar Forking Guide** (`FieldOS`, `Windshield`, `SpecPulse + PC Ward`, plus optional `World Eye` & cartridges), zero-to-hero GitHub walkthrough & AI Co-Pilot prompts |
| 🔵 | **[`AGENTS.md`](AGENTS.md)** & **[`llms.txt`](llms.txt)** | **Progressive AI Agent Kit** — compact operating contract & directory index built for local 4B–14B coder models and cloud coding assistants |
| 🔵 | **[`AOCC.md`](AOCC.md)** | *Any Owl Can Code* — MIT plugin SDK, polyglot tools, custom WMW shells, 5-color quick-route & Deprecated Door appendix |
| 🟠 | **[`ARCHITECTURE.md`](ARCHITECTURE.md)** | 6-module **AVS · FieldOS · Windshield · SpecPulse · World Eye · WMW Socket** map, `16` modular routers, `354` routes & `84` RPCs |
| 🔵 | **[`DEVELOPER_GUIDE.md`](DEVELOPER_GUIDE.md)** | Deep technical reference for Python/Polyglot tools, hooks, themes, modes & RPC contracts |
| 🔴 | **[`SECURITY.md`](SECURITY.md)** | Explicit threat model, Power-of-10 & deterministic boundaries, VM/container scope & vulnerability reporting |
| 🟣 | **[`fieldkit/project_meta.py`](fieldkit/project_meta.py)** & **[`fieldkit/wmw_socket.py`](fieldkit/wmw_socket.py)** | 1-file fork identity & standardized `GET /api/wmw/plug` Industrial Socket contract |

---

<a id="features"></a>
## Key Features (`v11.2.4 Granite`)

| Module | What It Does |
| :--- | :--- |
| **FieldOS Polyglot Workbench & Small-LLM Boost** | Executes Python (`vault.*` with REPL auto-print) and polyglot scripts (`Node/JS/TS` via zero-dep `vault.mjs`, `Bash`, `PowerShell`, `Ruby`, `PHP`, `Lua`, `Perl`) under two-tier Safe Auto / Full PC gating. Pairs Lazy-GBNF 3-dialect tool decoding (`fieldkit/inference_boost.py`), KV-safe static prefix locking, and optional native `llama-server` disk KV slot caching (`fieldkit/llama_sidecar.py`) so 2B–9B models stay fast and reliable. |
| **Windshield `v1.1.0` Zero-CDN SVG Cockpit** | Zero-build vanilla JS/CSS (`fieldkit/ui/`, `20` modules) with inline SVG icon sprite (`fieldkit/ui/icons.js`), Fieldkit Slate utilitarian default + `12` additional Theme Engine 2.0 skins, `Ctrl+K` Command Palette, Sandboxed Live Artifact Side-Pane, File Action Undo Timeline, 16-chapter EN/ES Visual Encyclopedia, and zero external CDN calls at startup. |
| **MCP `2026-07-28`, Isolated Workspaces & Presets** | Connects external HTTP/stdio MCP servers through **Aries Script Shield** (canonical SHA-256 anti-poisoning pins, strict `server_id::tool` namespaces, SSRF guard, OAuth 2.1/PKCE, zero LLM key passthrough). Physically isolated per-workspace SQLite WAL/FTS5 + sparse vector RAG (`workspaces/<id>/rag_index.db`) and secret-stripped exportable **Model Presets** (`presets/`). |
| **VRAM Pre-Flight, Branching Trees & Split-Chat Diff** | Pure-Python GGUF v2/v3 header & MoE parser + live VRAM/KV-cache fit advisor (`Q4_0`/`Q8_0`/`FP16`) with automatic cold-expert RAM offloading; parent-linked SQLite conversation forks (`< 15 ms` inline single-row edits) and concurrent side-by-side two-provider Split-Chat evaluation (`tok/s`, TTFT, latency & tool-call diff). |
| **MediaKiln Studio & Hugging Face Everything Box** | Dedicated local Vulkan `sd-cli` image generation + 0-MB-VRAM Offline Tag Forger + `27` curated open-source LLMs across `6` ecosystems + `.safetensors`/LoRA checkpoints + `7` local Music/Audio engines + offline Kokoro-ONNX / Faster-Whisper voice, with 1-click Free LLM VRAM handoff. |
| **Proofreader, Drop-In Locales & Ticketed Error Hub** | LanguageTool-style multi-language proofreader (offline EN/ES/PT/FR/DE + Lore dictionary + optional local LanguageTool server), pluggable `custom_locales/*.json` i18n, crash-resilient SQLite background job queue (`fieldkit/job_queue.py`), and 100% secret-scrubbed **`FK-TKT-*`** support ticket bundles (opt-in manual reporting, zero background telemetry). |
| **Aries Plugin SDK & 5-Agent Council** | Drop any `.py` or polyglot plugin into [`custom_tools/`](custom_tools/README.md) with `@fieldkit_tool`, declarative `CONFIG_SCHEMA` auto-popups, lazy 4B discovery, lock-safe `vault.complete()`, lifecycle `HOOKS`, and offline CLI sandbox verification (`python -m fieldkit.tool_sdk test`). |
| **CrateShelf Vault Cloud, 11 Remote Hosts & DLNA** | Built-in LAN multimedia explorer (`fieldkit/cloud_files.py`) with HTTP `206` byte-range streaming for iPhone/Android, `11`-host cloud drop/mount manager (`fieldkit/file_hosts.py`), toggleable `/webdav/` drive mounting, and a pure-Python **DLNA / UPnP** server (`fieldkit/dlna_server.py`) for Roku Media Player & VLC. |
| **World Eye `v2.0.0` & SpecPulse `v2.0.0` PC Ward** | Offline 3D Vector Earth + UTC solar terminator + opt-in 2D Leaflet map + keyless `adsb.fi v3` flight radar + military radar + NASA EONET natural hazards (`/worldeye`), paired with living SVG hardware telemetry and **PC Ward** OOM/disk circuit breaker (`/specpulse`). |
| **Telegram Read-Only Mirror, Bluesky & Cloud Lore Sync** | Guided 3-step Telegram setup (`Test & Connect` + `Detect My Chat ID`), separated Telegram Read-Only Mirror (+ Fork to Web Chat), native `sendChatAction` animations, emotion-mapped Stickers, Bluesky AT Protocol bridge, and Nextcloud/WebDAV/Google Drive lore sync. |
| **Encrypted Strongbox & Portable `.avspack.zip` Bundles** | Local AES-256-GCM + `scrypt` Strongbox with pure-Python QR 2FA, Panic Lock (`Ctrl+Shift+L`), 0-write Permission-Diff `.avspack.zip` Mod Pack & PersonaCore bundler, and atomic `.bak` rollback snapshots. |
| **Evergreen Zero-Drop Brain & 3-File OTA Bootstrapper** | Runs local `.gguf` models (**Gemma 4 E4B** default) or BYOK Cloud API waterfall (Gemini, Groq, HF Router, OpenRouter, DeepSeek, Mistral, OpenAI, Ollama/LAN rigs) with Idle Sleep RAM unloading, distributed as a self-updating 3-file Bootstrapper (`Launch.bat`, `Launch.sh`, `manager.py`). |

---

<a id="architecture"></a>
## Modular Architecture (`fieldkit/`)

```mermaid
flowchart LR
  subgraph B["1. Frozen 3-File Bootstrapper (Zero Setup)"]
    L1["Launch.bat / Launch.sh"] --> M["manager.py (GUI + CLI)"]
    M --> LOCK["requirements.lock.txt + .venv"]
  end
  subgraph R["2. Modular v11.2.4 Granite Runtime"]
    SRV["assistant_server.py (lan_guard + Strongbox 423)"]
    RTR["fieldkit/routers/ (16 APIRouters · 354 Routes)"]
    ENG["FieldOS v1.2.0 (Kernel · Polyglot Workbench · Lazy-GBNF · Policy · SpecPulse · World Eye · Kiln)"]
    CNT["rpc_contracts.json (84 RPCs · 122 Tools · 22 ERRs) + openapi_contract.json"]
    SRV --> RTR --> ENG --> CNT
  end
  subgraph U["3. Windshield v1.1.0 Zero-CDN SVG UI & Local Vaults"]
    UI["ui_studio.html + fieldkit/ui/ (20 Modules incl. icons.js) or custom_ui/<shell>/"]
    VLT["memory_core.db · workspaces/*/rag_index.db · presets/ · Strongbox v2"]
    MOD["custom_tools/ · custom_themes/ · custom_modes/ · custom_locales/ · custom_ui/"]
  end
  M -->|"SHA-256 + optional Ed25519 manifest.sig"| SRV
  UI <-->|"WMW Socket /api/wmw/plug + X-Fieldkit-Token"| SRV
  ENG <--> VLT
  ENG <--> MOD
```

Fieldkit LLM `v11.2.4 — Granite` cleanly separates its **3-File Bootstrapper** (`Launch.bat`, `Launch.sh`, `manager.py`) from its **Live Modular Runtime** (`assistant_server.py`, `ui_studio.html`, `fieldkit/ui/*`, and `74` cycle-free `fieldkit/` modules) and **MYOF Mini-Mainframe** (`MYOF/`, `v2.9.0`):

* **`fieldkit/routers/` (`16` Modular FastAPI Routers · `354` Locked Routes)** — `13` core routers (`strongbox_routes`, `mcp_routes`, `workspace_routes`, `vram_routes`, `tree_routes`, `jobs_routes`, `error_ticket_routes`, `file_hosts`, `world_routes`, `specpulse_routes`, `explorer_routes`, `theme_routes`, `plugin_routes`) + `3` modular/cartridge routers (`media_kiln_routes`, `lang_skills_routes`, `inference_routes`), backed by `fieldkit/schemas/openapi_contract.json` and `fieldkit/schemas/rpc_contracts.json` (`84` RPC actions, `122` built-in tools, `22` error codes).
* **`fieldkit/kernel.py`, `fieldkit/workbench.py`, `fieldkit/inference_boost.py`, `fieldkit/llama_sidecar.py`** — FieldOS `v1.2.0` shallow 7-branch kernel (`45/45` 3-way parity), Polyglot Workbench (`Python` + `Node/JS/TS` `vault.mjs` + `Bash`/`PowerShell`/`Ruby`/`PHP`/`Lua`/`Perl`), Lazy-GBNF 3-dialect tool decoding, and optional native `llama-server` sidecar with disk KV prompt caching.
* **`fieldkit/ui/` (`20` Zero-Build Modules) & `ui_studio.html`** — Windshield `v1.1.0` cockpit (`icons.js`, `studio.css`, `responsive.css`, `composer.js`, `artifacts.js`, `settings_core.js`, `v9_cockpit.js`, `v10_ux.js`, `v10_hf_gallery.js`, `world_pulse.js`, `search.js`, `cloud.js`, `media.js`, `telegram.js`, `plugins.js`, `error_tickets.js`, `rpc_contracts.js`) with zero external CDN requests on load.
* **`fieldkit/hardware_monitor.py`, `fieldkit/vram_guard.py`, `fieldkit/specpulse_ui.py` & `fieldkit/world_feeds.py`, `fieldkit/world_eye_ui.py`** — Standalone & embedded **SpecPulse `v2.0.0`** (Living SVG Hardware Rig + PC Ward OOM/MoE safeguard) and **World Eye `v2.0.0`** (Offline 3D Vector Earth + keyless aviation/OSINT radar).
* **`fieldkit/policy.py`, `fieldkit/strongbox.py`, `fieldkit/power10_guard.py`, `fieldkit/script_shield.py`, `fieldkit/file_undo.py`, `fieldkit/error_hub.py`** — Deterministic security policy, AES-256-GCM Strongbox + QR 2FA, NASA/JPL Power-of-10 static gate, Aries Script Shield, File Action Undo Timeline, and scrubbed `FK-TKT-*` support ticketing.
* **`fieldkit/mcp_bridge.py`, `fieldkit/workspace_rag.py`, `fieldkit/conversation_tree.py`, `fieldkit/job_queue.py`, `fieldkit/cloud_files.py`, `fieldkit/file_hosts.py`, `fieldkit/dlna_server.py`, `fieldkit/webdav.py`, `fieldkit/media_kiln.py`, `fieldkit/unified_bundle.py`** — MCP `2026-07-28`, per-workspace RAG, branching trees, crash-resilient jobs, CrateShelf + 11-host cloud + DLNA/WebDAV, MediaKiln Vulkan studio, and Unified `.avspack.zip` bundler.
* **[`custom_tools/`](custom_tools/README.md), [`custom_themes/`](custom_themes/README.md), [`custom_modes/`](custom_modes/), [`custom_locales/`](custom_locales/), [`custom_ui/`](custom_ui/README.md) & [`MYOF/`](MYOF/README.md)** — Zero-conflict user extension zones and the self-contained 47-file MYOF `v2.9.0` Fork Factory (`scripts/myof_init.py`, `scripts/release_check.py`).

---

<a id="specpulse"></a>
## SpecPulse 2.0 :: Living SVG Hardware Architecture &amp; VRAM Guard

Built directly into Fieldkit LLM as a **zero-overhead on-demand overlay** (pauses automatically via `document.hidden` for **0% background CPU/GPU** when closed):

* **Living Vector Hardware Rig (`fieldkit/specpulse_ui.py`):** Interactive PCB architecture with realistic SVG hardware — metallic CPU package with dynamic spinning cooler fan, dual counter-spinning axial GPU card with live GDDR VRAM bar, DDR RAM DIMMs, M.2 NVMe stick with activity LED, and animated CPU-to-component data buses (`PCIe x16`, `DDR`, `NVMe`, `GGUF`). Click any component to inspect specs.
* **Live Vulkan vs. System RAM Diagnostics &amp; 3-Tier VRAM Guard (`fieldkit/vram_guard.py`):** Automatically probes `ggml-vulkan.dll`, parses GGUF v2/v3 MoE headers, sets `GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1` on Windows AMD GPUs, defaults **VRAM-First (`use_mmap=False`)**, steps down partial GPU layers safely on tight 8 GB cards, and offers 1-click **Unload VRAM** (`llama.close()`) + **Copy Vulkan Fix**.
* **True 64-Bit GPU VRAM Reader &amp; Benchmark Reactor:** Reads `HardwareInformation.qwMemorySize` from Windows Registry (bypassing the 4 GB WMI cap) and benchmarks Single-Core, Multi-Core, RAM bandwidth, and 128 MB storage R/W inside `.temp_cache`.
* **Modular Router &amp; Standalone Mode (`SpecPulse v2.0.0`):** Mounted cleanly via `fieldkit/routers/specpulse_routes.py` and runnable completely standalone with zero LLM or FastAPI dependencies via `python -m fieldkit.specpulse_ui --port 8090 --open`.

---

<a id="quick-start"></a>
## Quick Start (Windows, macOS &amp; Linux / Unix)

1. Download the **3-File Bootstrapper** (`Fieldkit_LLM_Bootstrapper_v11.2.4.zip`) from the [**Bootstrapper Release**](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/Bootstrapper) — it automatically self-updates and hydrates the latest `main` runtime on launch (or grab the self-contained [**MYOF Mini-Runtime Starter (`Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`)**](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/MYOF) / browse [`MYOF/`](MYOF/README.md) to build your own fork).
2. Extract into any portable folder.
3. Launch using the command for your operating system:

| Platform | How to Start | Notes |
| :--- | :--- | :--- |
| **Windows** | Double-click **`Launch.bat`** | Auto-detects Python 3.10+ (or offers `winget` install) and opens the Bootstrapper &amp; Control Center. |
| **macOS** | Open Terminal and run:<br>`chmod +x Launch.sh && ./Launch.sh` | Auto-detects Python 3.10+ (or offers `brew install python@3.11`) and launches `manager.py`. |
| **Linux / Unix** | Open Terminal and run:<br>`chmod +x Launch.sh && ./Launch.sh` | Supports `apt`, `dnf`, `pacman`, and `zypper`. On headless servers/SSH, run `./Launch.sh --cli`. |

4. Click **1. Launch Fieldkit LLM Server**—`manager.py` auto-hydrates any missing runtime files from GitHub, builds `.venv`, and prints your ready-to-click URLs:
   * **This PC (Click to Open/Re-Open):** `http://127.0.0.1:8000`
   * **Phone / Tablet on Same Wi-Fi:** `http://<LAN_IP>:8000` *(also shown anytime via the **LAN** topbar chip &amp; QR code)*
5. Run `python scripts/release_check.py` (or `python tests/smoke.py` / Option `9` in `manager.py`) anytime to run the full automated integrity suite.

---

<a id="console-commands"></a>
## Bootstrapper, Web Terminal &amp; Telegram Commands

| Command | Action |
| :--- | :--- |
| `/help` / `Cmds` | Show searchable command cheat sheet (Terminal, Telegram, `vault.*`, Hotkeys) |
| `/status` / `/specs` / `/gpu` | Live model, GPU/CPU, RAM, LAN URL, SpecPulse specs, Vulkan DLL &amp; 3-Tier VRAM status |
| `/wings [active\|plugins\|smoke]` | Full-spectrum surgical self-check (tools, all `custom_tools/`, `/v1` API, Vulkan `Perch` &amp; `tests/smoke.py`) |
| `@<tag>` / `/<codename>` / `/tool <name>` | Invoke built-in commands (`@council`, `@web`, `@pc`, `@py`) or any enabled `custom_tools/` script via its developer `@tag` or `/codename` |
| `/modes [reload]` | List or hot-rescan stock (`fieldkit/modes/`) and custom (`custom_modes/`) workspace modes |
| `/themes [reload]` | List or hot-rescan stock (`fieldkit/themes/`) and custom (`custom_themes/`) Theme Engine packs |
| `/plugins [reload]` / `/rack` | Manage Aries [`custom_tools/`](custom_tools/README.md) plugins (showing `@tag` &amp; `/codename`) or check Headless Rack `/health` probes |
| `/dlna on\|off\|drop` / `/webdav on\|off` | Toggle Roku/VLC DLNA (`dlna_media/` Drop-Only) or mountable `/webdav/` drive |
| `/unload` / `/wake` / `/sleep N` / `/cooldown on\|off` | Explicitly `llama.close()` VRAM, wake GGUF, set idle timer, or unload after every turn |
| `/vibe on\|off\|reset` | Inspect, toggle, or reset the opt-in Roleplay Character-State / Vibe module |
| `/inject <cat> \| <fact>` | Save a fact directly into Priority #1 SQLite Memory Vault |
| `/toggle <key> <val>` | Flip Studio toggles live (`workspace_mode`, `workbench_trust`, `dlna_enabled`, `cloud_enabled`, `theme_preset`) |
| `/py <code>` / `/pip <pkg>` | Run isolated subprocess Python or install a PyPI library into `.venv` |
| `/files` / `/getfile` / `/sync` / `/pullurl` | Manage `/priority_pdfs`, sync Nextcloud/Google Drive, or pull a shared link |
| `/menu` / `/thought` / `/addsticker <mood>` | Open Argo-style Telegram Hub, view thought trace on demand, or capture a Telegram sticker |
| `/update` / `/restart` / `/log` | Commit-pinned GitHub OTA sync, clean server restart, or offline `error_audit.log` tail |

---

<a id="hack-and-mod"></a>
## Hack It, Mod It, Make It Yours

**Fieldkit LLM is built to be torn open, customized, modularized, and remixed.**  
Want a brand-new AI tool, a custom theme, a polyglot Workbench script, or a lifecycle hook that intercepts prompts and replies? You never need to fork core engine code to start modding:

* **Aries Toolbox (`custom_tools/`) &amp; Polyglot Workbench (`fieldkit/workbench.py`):** Drop any `.py` plugin with `@fieldkit_tool(...)`, optional `PLUGIN_META["tag"]` &amp; `codename`, `CONFIG_SCHEMA` auto-popups, and `HOOKS` (`before_prompt_build`, `after_model_reply`, `on_tool_result`) — or run polyglot JS/TS (`vault.mjs`), Bash, PowerShell, Ruby, PHP, Lua, and Perl right through the policy-gated Workbench. Test offline with `python -m fieldkit.tool_sdk test custom_tools/<your_tool>.py`.
* **Modular Theme Engine &amp; Theme Making Kit (`fieldkit/themes/` &amp; `custom_themes/`):** All `13` stock palettes and era styles live as clean JSON + CSS data packs. Drop `<my_theme>/theme.json` (+ optional `theme.css`) into [`custom_themes/`](custom_themes/README.md), validate contrast &amp; Zero-Telemetry CSS safety via `python -m fieldkit.theme_kit test custom_themes/<my_theme>`, or click **Export Look as Theme** right inside Settings!
* **Sacred User Territory &amp; Safe-Hacking Net:** OTA updates (`manifest.json`) strictly track core engine files and **never** overwrite your `custom_tools/`, `custom_themes/`, memory DB, or vaults—plus `stock_vault/*.good` Golden Rollbacks and `/wings` keep experiments reversible.
* **Custom Modes &amp; Live X-Ray Inspector (`fieldkit/mode_kit.py`, `custom_modes/`):** Break out of the 2-mode binary with drop-in JSON workspace modes (**Assistant**, **Roleplay &amp; Lore**, **Worldbuilder**, **Code &amp; Modder**, plus unlimited user modes via **Mode Studio**), and pop open **`X-Ray`** in the top bar to inspect assembled prompts, fired hooks, and tool RPC payloads live.
* **Theme Studio &amp; Toolset Forge (No Coding Required!):** Create, preview, test, and edit real `custom_themes/` packs and `custom_tools/` plugins visually right inside Settings — every file saved is plain JSON/CSS/Python you can remix further anytime.
* **`AOCC.md` (*Any Owl Can Code* — MIT License):** Feed [`AOCC.md`](AOCC.md) into Fieldkit LLM (or any AI model) — or follow it yourself — to generate custom tools, lifecycle hooks, and themes on the first try. Unlike the User Manual (**CC BY-NC 4.0**), **AOCC is MIT-licensed source code**, so anyone and any AI can freely copy, remix, and build with it! Also see [`DEVELOPER_GUIDE.md`](DEVELOPER_GUIDE.md), [`custom_tools/README.md`](custom_tools/README.md), and [`custom_themes/README.md`](custom_themes/README.md).

---

<a id="changelog"></a>
## Changelog

### `v11.2.4 — Granite` (SpecPulse Live GPU/CIM Telemetry, OAuth CSRF Fix, Kernel Aliases & Retrocompatibility)
* **SpecPulse Telemetry & Windows CIM Fallback (`fieldkit/hardware_monitor.py`, `fieldkit/specpulse_ui.py`):** Fixed `normalize_telemetry_payload()` mapping (`cpu_total`, `per_core`, `ram_pct`, `ram_free_gb`, `gpu_util`), added Task Manager-style per-engine GPU aggregation (`engtype_3d` / `compute` / `highprioritycompute` / `copy`), raised poll timeout (`1.2s → 5.0s`), and added zero-dep Windows PowerShell `Get-CimInstance` fallbacks for motherboard, BIOS, CPU brand/cache, RAM sticks, disks, and live GPU/VRAM.
* **OAuth Callback CSRF Fix (`fieldkit/security.py`):** Allowed cross-site `GET` redirects strictly on explicit OAuth callback paths (`/spotify_callback`, `/api/mcp/oauth/callback`, `/oauth/callback`, `/oauth/cb`) while keeping all other CSRF, Host, Origin, and `X-Fieldkit-Token` protections enforced.
* **Workbench & Kernel Self-Repair (`fieldkit/kernel.py`, `assistant_server.py`):** Added intuitive `toolbox` branch aliases (`pc`/`system_info`/`hardware` → `system`, `fs` → `files`, `lore` → `memory`, `web` → `search`), listed valid branch names in `[SELF-REPAIR HINT]`, intercepted `toolbox`/self-repair errors locally in `workbench_auto_research_error()` (no more bogus web searches), and relaxed Gauntlet timeouts (`self_toggle` `8s`, `smoke_suite` `180s`).
* **Models Tab & Manifesto (`ui_studio.html`, `FIELDKIT_LLM_MANIFESTO.md`):** Rewired `loadSpecificModelFromTab()` from nonexistent `loadSelectedModel()` to `selectModel()` and added **Directive 7: Strict Retrocompatibility Across Builds**.

### `v11.2.3 — Granite` (Fix Blank Sidebar / `esc()` JS Crash + 1-Click Workspace Auto-Reconciler)
* **Fixed Blank Chats / Memory Vault / Knowledge Tree (`fieldkit/ui/v9_cockpit.js`):** Fixed `ReferenceError: esc is not defined` inside `updateProminentLanChipUI()` (changed `esc(clean)` → `escHtml(clean)`). Previously, that threw on every `refreshStatus()` poll right after `applyThemeObject()` loaded your avatar, name, and wallpaper — aborting before `#pdf-list`, `#mem-list`, and `#session-list` ever rendered.
* **1-Click Workspace Auto-Scan &amp; Reconcile (`POST /workspace/auto_reconcile`, `ui_studio.html`):** Added a zero-GGUF directory scanner &amp; self-healer in **Settings → Backups &amp; Import → 5. Scan &amp; Auto-Reconcile Active Workspace**. Scans on-disk files, relocates stray legacy `persona/*` and `*_core_package.txt` files, recovers missing notes from `memory_vault/learned_memories.txt`, auto-links `custom_avatar_*` / `custom_wallpaper_*` assets, syncs `CORE_PERSONA.txt` into `persona_prompt`, migrates inline secrets to `api_keys_vault.json`, force re-indexes `priority_pdfs/`, and prints an inventory + optional missing-fields checklist.

### `v11.2.2 — Granite` (Legacy/AetherVault Import &amp; PersonaCore Path Fix + Version-Gated Ghost-Update Fix)
* **SQLite WAL-Safe Legacy Imports (`assistant_server.py`):** Added `_replace_sqlite_db_clean()` so overwriting `memory_core.db` (or `stock_vault/*.db` / `workspaces/*/*.db`) during `.zip` or folder import flushes and removes stale destination `-wal`/`-shm` journals first (and stages live source `-wal`/`-shm` journals cleanly via `PRAGMA wal_checkpoint(TRUNCATE)` without touching the source folder). Fixes imported chats, memories, and Lore rows being shadowed or reverted while profile pics and backgrounds updated immediately.
* **PersonaCore &amp; Legacy Path Parity (`fieldkit/unified_bundle.py`, `fieldkit/routers/media_kiln_routes.py`, `fieldkit/modpack.py`, `assistant_server.py`, `ui_studio.html`):** Added `persona_prompt`, `avatar_url`, `wallpaper_url`, `wallpaper_opacity`, `theme_preset`, `theme_colors`, `voice_profile`, and `tts_speed` to `SAFE_PERSONA_CFG_KEYS`; fixed avatar/wallpaper bundle export to handle both `/custom_asset/` and `/custom_assets/` (stripping `?t=` query params); accepted legacy `priority_pdfs/CORE_PERSONA.txt` &amp; `priority_pdfs/README.txt`; remapped `persona/*`, `media_kiln/tag_lists/*`, and root `README.txt` when importing `.avspack.zip` or older backups via Backup `.ZIP` Import; added `custom_ui`, `custom_locales`, `custom_wiki`, `tag_lists`, `persona`, and `media_kiln` to `_known_dirs` plus `custom_wiki/` and `tag_lists/` to full export/import; synced `CORE_PERSONA.txt`, `PRIORITY_CACHE`, and `session_main` greeting live after install; and refreshed dynamic themes/modes/plugins/kiln/modal persona fields immediately in the UI after import.
* **Zero Ghost Updates (`fieldkit/updater.py`, `manager.py`, `ui_studio.html`):** Made `update_available` strictly version-gated so same-version file-hash drift no longer triggers false `"Update available (8 file(s))"` banners or startup popups (each hotfix carries its own version bump; SHA-256 verification remains active during download/apply). Added exact changed filenames to genuine update dialogs and tucked same-version file diffs into a quiet collapsed `<details>` diagnostic block.

### `v11.2.1 — Granite` (Full Hotfix Audit, Small-LLM Tool Mastery, Launcher Hardening &amp; Brand Sanitization)
* **Small-LLM Tool &amp; Environment Mastery (`assistant_server.py`, `fieldkit/inference_boost.py`, `fieldkit/kernel.py`):** Fixed `toolbox.*` block extraction alongside `vault.*`, added relaxed single-quote/trailing-comma dict parsing, corrected `safe_auto` pre-import guidance (prevents `NameError: os`), added live `Python` / `Date` / `Trust` / `OSWorld` fields to `build_pc_reality_anchor()`, gated `FRONTEND_DESIGN_CRAFT_PROMPT` to UI turns (saving ~665 chars on non-UI prompts), fixed anti-stub ReAct synthesis so small models never parrot `"Calling tool(s): run_workbench"`, and routed Python `/code/run_sandbox` through `run_polyglot_workbench()` for REPL auto-print + RPC access.
* **Workbench &amp; Launcher Hardening (`fieldkit/workbench.py`, `Launch.sh`, `Launch.bat`, `MYOF/Launch.bat`, `fieldkit/updater.py`):** Expanded `vault.mjs` from 12 to 34 convenience RPC helpers; cleared all `shellcheck` warnings on `Launch.sh` with pure ASCII + `python3.13`; added `Python313`, console flag passthrough (`--boot-check-only`, `--help`, `-h`, `--version`, `--verify`), and apostrophe-safe PowerShell path handling to `Launch.bat`; skipped dotfiles &amp; `MYOF/` in emergency zipball unpackers while preserving existing `custom_*`/`tag_lists/`/`presets/`/`strongbox.vault`; removed `.github/` from OTA updates and made corrupt `manifest.json` abort safely.
* **Migration Polish &amp; QoL (`manager.py`, `ui_studio.html`, `fieldkit/ui/*.js`, `fieldkit/error_hub.py`, `custom_tools/*`):** Fixed broken `AetherVault-Studio` bug-report URL to `EnZeeeRu/fieldkit-llm`, updated `PROJECT_NAME` / `PROJECT_SHORT` identity hydration, rebranded `manager.py` Command Deck &amp; legacy `AetherVault Studio` / `Aries Script Shield` / `AetherVault Media` visible labels to `Fieldkit LLM` / `Script Shield` / `Fieldkit Media` (preserving internal filenames &amp; PDF/SVG paths), added live origin hydration for CLI/SDK/Spotify snippets, added `fieldkit_status` MCP alias alongside `aethervault_status`, added a 1-click **4 · Verify Tools (`@wings`)** welcome button, and guarded `/workspace/browse_folder` against headless/LAN hangs.

### `v11.2.0 — Granite` (Ground-Up Manifesto Audit, Polyglot Workbench, Small-LLM Parity, Zero-CDN SVG UI &amp; `MYOF v2.9.0`)
* **Zero-CDN Offline Purity &amp; Inline SVG Icon System (`fieldkit/ui/icons.js`, `ui_studio.html`, `fieldkit/ui/*`, `locales/*.json`):** Eliminated eager third-party `unpkg.com` Leaflet loads from `<head>` (now lazy opt-in `window.ensureLeafletLoaded()` with automatic offline 3D Vector Earth fallback) and removed Google favicon tracking URLs from `fieldkit/web_explorer.py` and `fieldkit/ui/search.js` (replaced with deterministic zero-network SVG domain badges). Shipped a cohesive ~50-symbol inline `<svg>` sprite across sidebar, HUD, composer, view toolbars, drawers, all 13 Settings tabs, and `MYOF/custom_ui/hello_wmw`, added SVG-preserving `applyStudioLocale()`, and moved `#persistent-toast-stack` to bottom-right so toasts never overlap modal close buttons.
* **Polyglot Workbench &amp; `vault.py` Shim Overhaul (`fieldkit/workbench.py`, `assistant_server.py`, `fieldkit/schemas/rpc_contracts.json`):** Defined the missing `_rpc_long(..., timeout=180.0)` helper in the subprocess shim, synced `web(query, engine, max_results)`, `generate_image`, `generate_music`, and callable `vault.coder` across `84/84` RPC contracts, added REPL auto-print on final expressions so small local models omitting `print()` still capture return values, and added `run_polyglot_workbench()` + auto-generated `vault.mjs` RPC bridge for Node/JS/TS, Bash, PowerShell, Ruby, PHP, Lua, and Perl.
* **Small Local LLM Parity (`fieldkit/inference_boost.py`, `fieldkit/model_polish.py`, `assistant_server.py`):** Expanded Lazy-GBNF grammar & validator to all 3 common local-LLM JSON tool dialects (`action/args`, `tool/arguments`, `name/arguments`), bridged Lazy-GBNF and FieldOS dotted actions (`search.web`, `files.list`, etc.) directly into `extract_inline_tool_calls()`, and hardened assistant-mode `*emote*` stripping in `model_polish.py` to protect fenced code blocks, `**bold**`, and math expressions (`a * b * c`).
* **Security, Headless Stability &amp; Dynamic Repo Identity (`assistant_server.py`, `manager.py`, `fieldkit/updater.py`, `fieldkit/error_hub.py`, `fieldkit/world_feeds.py`):** Hardened `GET /api/source_preview` with secret/vault denylist + Safe Auto/LAN root enforcement; caught headless X11 `XauthError` on `pyautogui` import and `TclError` on `manager.py` / `MYOF/myof_manager.py` GUIs; eliminated SQLite WAL last-handle benchmark flake in `fieldkit/chat_store.py`; fixed FastAPI `0.162+` router harness lookup in `tests/test_dirty_upgrade.py`; and replaced stale repo/version defaults with dynamic `project_meta` resolution.
* **MYOF Fork Factory `v2.9.0` (`MYOF/`):** Fixed stale upstream repo slug in `MYOF/bootstrapper_sample/bootstrapper.py`, expanded `CARTRIDGE_DEFS["media_kiln"]` to cover all Kiln modules/routes/assets, synced `MYOF/fieldkit/` byte-for-byte parity (`FieldOS v1.2.0`, `Windshield v1.1.0`), polished `Hello-WMW` with inline SVGs, and refreshed both GitHub Release ZIPs (`Fieldkit_LLM_Bootstrapper_v11.2.4.zip` &amp; `Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`).

### `v11.1.0 — Granite` (Fieldkit LLM Surface Rebrand, 16 Modular Routers, Native `llama-server` Sidecar, Lazy GBNF &amp; Pass 5/6 Hardening)
* **Zero-Cycle Modularity, 16 Routers (`354` Routes) &amp; Power-of-10 Gate:** Rebranded surface identity to Fieldkit LLM (`Fieldkit Slate` default theme + `FIELDKIT_LLM_MANIFESTO.md`), extracted `lang_skills_routes.py`, `inference_routes.py`, and `media_kiln_routes.py` alongside `13` core routers (`0` import cycles across `74` `fieldkit/` modules), shipped `fieldkit/llama_sidecar.py`, `fieldkit/inference_boost.py`, `fieldkit/file_undo.py`, `fieldkit/ui/artifacts.js`, `scripts/release_check.py`, and `scripts/myof_init.py`.
* **World Eye `v2.0.0`, MediaKiln Studio &amp; PC Ward Safeguard:** Shipped offline 3D Vector Earth with UTC solar terminator, `adsb.fi v3` keyless flight enrichment, NASA EONET hazards, MediaKiln Vulkan `sd-cli` + Offline Tag Forger, and PC Ward OOM/split-GGUF/`mmproj`/disk circuit breaker.

### ✨ `v10.2.3 — Ether` (FieldOS Industrial WMW Plug `v1.0.0`, "Where's My Windshield?" `Hello-WMW v2.2.0` & Permanent Bootstrapper Sync)
* **🔌 Industrial WMW Plug Contract (`fieldkit/wmw_socket.py`, `GET /api/wmw/plug`, `fieldos_client.js`):** Replaced loose internal routes with a standardized, self-describing Industrial Socket manifest exposing live capability pins, canonical endpoints, NDJSON stream events, CSS Theme Tokens, active FieldOS branches, and fork GitHub metadata identically across Full AVS and MYOF Mini-Runtime.
* **🪟 Full-Integration `Hello-WMW` (*"Where's My Windshield?"* · `MYOF/` `v2.2.0`):** Upgraded MYOF's barebones starter with an interactive **🔌 Industrial Plug & GitHub** inspector, live CSS Theme Token switcher, own-fork GitHub OTA checks (`myof_manager.py --update-fork`), `scripts/build_manifest.py` (1-command dotfile-free `manifest.json` generator), 34/34 FieldOS branch method parity, AST workbench guard, and SSRF/CSRF hardening.
* **🚀 Permanent Self-Updating Bootstrapper (`manager.py`) & GitHub Forking Playbook (`MYOF_MANUAL.md`):** Hardened fork-safe zipball hydration & dynamic fork support email in `manager.py`, refreshed `Fieldkit LLM_Studio_Bootstrapper_v10.2.3.zip`, and expanded `MYOF_MANUAL.md` with a complete step-by-step guide to hosting your own MIT fork on GitHub with your own permanent bootstrapper, `manifest.json`, and CI.
* **🎛️ Secret `★ 5/4` Bop-It Easter Egg (`fieldkit/kernel.py`, `/bopit`, `ui_studio.html`):** Added the 1:1 ASCII pterodactyl (*Hack it. Mod it. Fork it!*) with a dedicated VS-Code green zero-wrap terminal renderer and `toolbox.help('bopit')` builder secret.

### ✨ `v10.2.2 — Ether` (`FieldOS v1.1.0` Forking SDK Fixes & Real Models/Tools in `MYOF Mini-Runtime v2.1.0`)
* **🔧 Fixed FieldOS Custom-WMW Streaming Contract (`custom_ui/_template_wmw/fieldos_client.js`, `index.html`):** Fixed the `streamChat()` dual-signature bug (now cleanly accepts both `(sessionId, message, onEvent)` and `({session_id, message}, onEvent)`), fixed `_template_wmw/index.html` missing `ev.type === 'done'` replies, added auto `/api/auth/token` recovery, and added built-in `selectModel()`, `downloadModel()`, `setBrainMode()`, `saveApiSlot()`, `hfGallery()`, and `layerHealth()` SDK helpers.
* **🧠 Real Local GGUF, Hugging Face Downloads, BYOK Streaming & Basic FieldOS Tools in `MYOF/` (`v2.1.0`):** Upgraded `MYOF/myof_runtime.py` + `Hello WMW` with real `llama-cpp-python` `.gguf` loading, curated 27-model HF downloader, UI-configurable Ollama/llama-server/Gemini/Groq/OpenRouter SSE streaming, real policy-gated FieldOS tools (`toolbox.files`, `toolbox.search`, `toolbox.memory`, `toolbox.system`, `@web`, `@weather`, `@files`, `@mem`, `@specs`, `@hello`, plus ` ```workbench ` execution), and `.venv` auto-setup in `myof_manager.py` (`--install-gguf`, `--hydrate-avs`).

### ✨ `v10.2.1 — Ether` (Modular `SpecPulse v2.0.0` Router & Standalone Mode, 4-Layer Fault Isolation & Self-Contained MYOF Mini-Runtime)
* **📊 First-Class Modular `SpecPulse v2.0.0` (`fieldkit/routers/specpulse_routes.py`, `fieldkit/specpulse_ui.py`):** Unburied SpecPulse from hardcoded routes in `assistant_server.py` into a mountable 10th modular router, added a 100% stdlib standalone server (`python -m fieldkit.specpulse_ui --port 8090 --open`), and added `SpecPulse v2.0.0` to independent module versions, boot banners, and 4-layer `GET /api/system/layer_health` (`runtime · arvos · windshield · specpulse`).
* **🚀 Self-Contained MYOF Mini-Runtime Starter (`MYOF_MiniRuntime_Starter_v2.1.0.zip`):** Replaced the empty-shell example with its own clean `myof_manager.py` + `myof_runtime.py` + bundled `FieldOS v1.1.0` + `SpecPulse v2.0.0` + `Hello WMW` 4-layer debugger — works offline out of the box (even with zero pip packages via stdlib HTTP fallback!) and can optionally hydrate full AVS/Windshield via `--hydrate-avs`.

### ✨ `v10.2.0 — Ether` (Independent Module Versions: `FieldOS v1.1.0` · `Windshield v1.0.0`, `MYOF_MANUAL.md` & Hello-World Fork Kit)
* **🔢 Independent Module Versioning (`fieldkit/project_meta.py`, `fieldkit/kernel.py`, `manifest.json`, `/status`):** Separated module versions cleanly inside **AVS Runtime `v10.2.0`** — **`FieldOS v1.1.0`** (Agent OS Kernel) and **`Windshield v1.0.0`** (WMW UI Shell) now version independently and surface in `/status` (`module_versions`) and the studio HUD footer.
* **🛠️ MYOF (Make Your Own Fork) Exposed-Wires Manual & Minimal Hello-World Release (`MYOF_MANUAL.md`, `manager.py`):** Added `MYOF_MANUAL.md` documenting every exposed wire (`fieldkit/project_meta.py`, `custom_ui/`, `fieldos_client.js`, `custom_tools/`, `kernel.register_branch()`, `/v1`, `/mcp`), added fork-preserving runtime hydration (`UPSTREAM_RUNTIME_REPO` + `hydrate_myof_from_runtime_zip`) to `manager.py`, and shipped the standalone 10-file **`MYOF_HelloWorld_Example_v1.0.0.zip`** release asset alongside the 3-File Bootstrapper and Example AVS Runtime ZIP.
* **📜 Clear Dual Licensing (`LICENSE`, `MYOF_MANUAL.md`):** Kept all source code strictly under the **MIT License** (*"AS IS"*, no warranty/liability) and brand artwork + manuals under **CC BY-NC 4.0**.

### ✨ `v10.1.5 — Ether` (Streamlined Self-Explanatory UX & Dotfile-Free GitHub OTA Sync)
* **✨ Ether Welcome Stage & 3-Step Quick Start (`fieldkit/ui/composer.js`):** Replaced the legacy Lamppost welcome card with an **Fieldkit LLM · Ether** onboarding stage featuring a **1 → 2 → 3 Quick Start** bar and 4 clickable 1-click starter prompts (*Check My PC Specs*, *Search Today's News*, *Generate an Image*, *Compose a Lo-Fi Track*).
* **🧭 Streamlined Navigation & Plain-English Settings (`ui_studio.html`, `fieldkit/ui/studio.css`, `fieldkit/ui/v10_ux.js`):** Collapsed the 8-button left footer into **3 clear buttons** (**⚙️ Settings**, **📊 SpecPulse**, **⋯ Tools** popover) + Safe Shut Down; de-cluttered the right sidebar by tucking raw repo/file inputs into a collapsible manual drawer beneath a prominent **🤗 Open Hugging Face Everything Box →** button; regrouped Settings into **Everyday Setup**, **Keys & Backups**, and **Power Tools**; and replaced internal jargon (`Perch`, `Ruffle`, `Talons`, `Roost`, `Anti-Ouroboros`) with clear plain-English titles.
* **🔄 Dotfile-Free `manifest.json` Web-Upload Parity (`manifest.json`, `tests/smoke.py`):** Stopped tracking GitHub-only hidden dotfiles (`.gitignore`, `.gitattributes`, `.github/workflows/smoke.yml`) in `manifest.json` so GitHub web drag-and-drop uploads stay 100% hash-consistent with zero missing-file ghost OTA diffs.

### ✨ `v10.1.4 — Ether` (Zero-Clip Scrollable Upper HUD Rail `< / >`, Mobile Z-Index & iOS Polish, Pure-Python QR & Hardening)
* **🎮 Zero-Clip Scrollable Upper HUD Rail (`ui_studio.html`, `fieldkit/ui/studio.css`, `fieldkit/ui/v10_ux.js`):** Replaced the fixed center HUD group with a flex-safe `#hud-scroll-track` flanked by **`‹` / `›` step scroll buttons** (plus touch swipe & mouse-wheel horizontal scrolling) so every HUD control stays reachable on both PC and phone with zero clipping.
* **📱 Mobile Layering, Shortcuts & iOS Safari Polish (`fieldkit/ui/studio.css`, `ui_studio.html`, `fieldkit/ui/v10_ux.js`):** Fixed the mobile right drawer stacking above `#mobile-overlay` (`z-index: 55`), dropped `#avs-mobile-bottom-nav` to `z-index: 42` (below drawers/modals), resolved the `Ctrl+K` collision (Command Palette on `Ctrl+K`, New Chat on `Ctrl+Shift+O`, fixed `startNewChat()` target, `Escape` closes palette first), added phone touch-only `Enter` newlines, `16px` mobile inputs (zero iOS auto-zoom), and `100dvh` viewport heights.
* **🛡️ Offline Resilience, Real-FastAPI Test Parity & Security (`fieldkit/strongbox.py`, `assistant_server.py`, `fieldkit/routers/*.py`, `tests/`):** Added a 100% stdlib ISO/IEC 18004 pure-Python QR SVG fallback when `reportlab` is absent, guarded optional `fitz`/`spotipy`/`fastapi` router imports cleanly, fixed real-FastAPI `APIRoute` list handling in upgrade/integration tests, added path-traversal validation + startup `models/loras` mkdir on `/download_specialist_model`, fixed stereo WAV channel ordering in `generate_music_tool()`, and patched single-quote escaping in JS fallbacks.

### ✨ `v10.1.3 — Ether` (Hugging Face Everything Box: Multi-Ecosystem LLMs, Universal Image/LoRA Engine & Suno-Class Local Music)
* **🤗 Hugging Face Everything Box & Ecosystem Catalog (`fieldkit/model_gallery.py`, `fieldkit/ui/v10_hf_gallery.js`):** Expanded curated LLMs to **27 models across 6 ecosystems** (NVIDIA Nemotron 3.5 Bolt E2B/E4B & Lightning 30B-A3B, Google Gemma 4 E2B/E4B/12B/26B-A4B/31B QAT + High-Precision, Alibaba Qwen 3.5 & Coder, DeepSeek R1/Coder, Mistral/Devstral/Small-4, Meta Llama & Community RP) plus live Hugging Face Hub search (`/api/hf/search`, `/api/hf/gallery`, `/api/hf/inspect`) across GGUFs, Diffusers, single-file `.safetensors` checkpoints, LoRAs, and Music/Audio.
* **🎨 Universal Image & LoRA Engine (`assistant_server.py`):** Upgraded `generate_image_tool()` to run BOTH Diffusers repos (Tiny-SD, SD-Turbo, SDXL-Turbo, SDXL 1.0, SD 3.5 Medium, Z-Image Turbo, FLUX.1-schnell) **and** ANY drop-in single-file `.safetensors`/`.ckpt` community checkpoint (SD 1.5, SDXL, Pony, Illustrious, NoobAI, Animagine, etc.) via `from_single_file()`, plus drop-in `/models/loras/*.safetensors` LoRAs, negative prompts, seed, custom resolution, and automatic CUDA/MPS fp16 GPU acceleration.
* **🎵 Suno-Class Local Music Studio (`fieldkit/model_gallery.py`, `assistant_server.py`):** Expanded local Music/Audio library to 7 open-source engines (**ACE-Step 1.5**, ACE-Step v1 3.5B, MusicGen Small & Stereo-Large, Stable Audio Open, YuE-7B vocal songwriter, Suno Bark) with optional lyrics/section tags, up to 120s duration, and GPU auto-detection.
* **🧠 Universal FieldOS Model Adapter & Media Awareness (`fieldkit/model_polish.py`, `fieldkit/kernel.py`):** Auto-tunes sampling, `<|channel>thought` / `<think>` stripping, and prompt hints for every open-source model family, injects installed Image/LoRA/Music models directly into the live FieldOS Dashboard (`- Media Studio: ...`), and exposes `toolbox.media.models()`, upgraded `toolbox.media.image(...)`, and `toolbox.media.music(...)` (**82/82 RPCs, 0 parity issues**).

### ✨ `v10.1.2 — Ether` (Zero-Clip UEFI / Game HUD Top Bar, Gemini-Style Collapsible Right Sidebar & Theme HUD Polish)
* **🎮 3-Zone Zero-Clip UEFI / Game HUD Top Bar (`ui_studio.html`, `fieldkit/ui/studio.css`, `fieldkit/ui/v10_ux.js`):** Replaced the overflowing single-row topbar with a 3-zone BIOS/Game HUD (`Left`: live monospace CPU/RAM/GPU telemetry + LAN + Brain pill; `Center`: cleanly scrollable Master Preset, Mode, Workspace, X-Ray, Split, Theme; `Right`: permanently pinned `⌘K` + `🎛️ HUD` drawer toggle that never clips off-screen).
* **🪟 Gemini-Style Collapsible Right Sidebar (`fieldkit/ui/composer.js`, `ui_studio.html`):** Defaults collapsed on desktop for a calm full-bleed canvas, with a sticky `✕ Hide` header inside the drawer, a subtle floating right-edge `◂ HUD` pull tab, `Ctrl+\` toggle shortcut, and non-crushing overlay behavior on 1366px/1440px screens.
* **✨ Visual Artifact Cleanup & Theme HUD Sync (`fieldkit/themes/*.json`):** Fixed the 5-tab left nav grid (`repeat(5, 1fr)` so `World` no longer orphans onto row 2), moved notifications to top-right below the HUD so toasts never overlap the floating composer, replaced the stale footer `App Window` button with `📱 Phone QR`, and updated all 7 default themes with tailored dark/light/glass UEFI HUD tokens.

### ✨ `v10.1.1 — Ether` (Theme Engine 2.0, Claude/DeepSeek/Gemini PC & Mobile Polish, Customizable Backups & 100% OTA Parity)
* **🎨 Dynamic Theme Engine 2.0 & OWASP SVG Sanitizer (`fieldkit/theme_kit.py`, `fieldkit/themes/*`, `fieldkit/ui/v10_ux.js`):** Added SillyTavern-style Window Shapes (`editorial_pill`, `sharp_bevel`, `glossy_aero`, `flat_holo`, `neon_chamfer`), Chat Reading Layouts (`editorial` vs. `bubbles`), and a 100% stdlib OWASP SVG sanitizer (`<!DOCTYPE`/XXE, `<script>`, `<foreignObject>`, `on*`, external URL blockers). Shipped full **Vaporwave** (`vaporwave.css` + chamfered chrome + SVG synth-sun horizon) and **Frutiger Aero** (`frutiger_aero.css` + glossy aqua glass + SVG bokeh sky/bubbles) skins alongside upgraded **90s / 2000s / 2010s** era geometry.
* **📱 PC & Phone QoL Polish (`fieldkit/ui/v10_ux.js`, `fieldkit/ui/studio.css`):** Editorial reading canvas with hover-only message actions, code-block language + Copy/Wrap headers, floating `↓ Jump to latest` pill, `Ctrl+K` Spotlight Command Palette, **5-tab Mobile Thumb-Zone Bottom Nav Bar** (`viewport-fit=cover` + `visualViewport` keyboard-aware composer), and an integrated **Assistant ↔ Roleplay Balance Slider** (`0–100`) wired directly into the gear shift.
* **📦 Customizable Workspace Backups vs. Modular Mod Packs (`fieldkit/modpack.py`, `assistant_server.py`):** Separated Workspace customization exports/imports (8 granular checkboxes: Chats, Memories, Lore, Persona, Themes/Modes/WMW, Plugins, Presets, Media) from `.avspack.zip` Functionality Mod Packs (Tools, Themes, Modes, Custom WMW UIs, Locales, optional Presets, and an `include_defaults` failsafe toggle).
* **🛡️ Historical Corroboration & 100% OTA Parity (`fieldkit/updater.py`, `manager.py`, `fieldkit/kernel.py`, `fieldkit/workspace_rag.py`):** Synced both OTA allowlists to accept 100% of `manifest.json` files (zero skipped files on 3-file bootstrapper hydration), restored all 4 Compass 1-click UI actions (`applyRecommendedVramPlanUI`, `runBackgroundJobUI`, `cancelBackgroundJobUI`, `continueFromSplitBranchUI`), added `sampling` + `fallback_models` preset compatibility, and added a compact **Quick Routing (Similar Actions)** map in `fieldkit/kernel.py` for 4B–12B models.

### ✨ `v10.1.0 — Ether` (4-Sweep Bugfix, Explorer 2.0 Root Resolution & Telegram FieldOS Parity)
* Fixed Explorer 2.0 `☁️ Share Online` path resolution across all roots (`root_id` + `path`), added `Launch.bat` Python `3.12 → 3.11 → 3.10 → 3` preference + `--only-binary=llama-cpp-python` wheel guards, achieved `44/44` FieldOS kernel ↔ workbench parity (`81` RPCs, `0` issues), wired FieldOS Dashboard + active preset samplers + recurrent-chat clock into Telegram, and aligned `pc_operator` / `cloud_research` presets to `Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf`.

### ✨ `v10.0.0 — Ether` (FieldOS Agent OS, Windshield WMW, Explorer 2.0 Multi-Host, World Pulse OSINT & MIT Fork SDK)
* Formalized the 3-layer **AVS · FieldOS · Windshield** stack: ~250-token KV-safe FieldOS Dashboard + 7 shallow branches (`fieldkit/kernel.py`), deterministic Policy Engine + $S_1 \circ S_2$ compositional exfiltration taint guard (`fieldkit/policy.py`), 11-host Explorer 2.0 + Strongbox-sealed `file_hosts.db` (`fieldkit/file_hosts.py`), 0%-idle-CPU World Pulse 2D/3D OSINT map + Telegram `/world` (`fieldkit/world_feeds.py`), opt-in secret-scrubbed Bug Reporter (`deploy/bug_report_worker.js`), Custom WMW Fork SDK (`custom_ui/_template_wmw/`, `fieldos_client.js`, `UI_SHELL`, `kernel.register_branch()`), SillyTavern-style default-browser launch, and dual-model **Nemotron-3.5-Bolt-E4B** + **Gemma 4 E4B** support.

### 🧭 `v9.1.0 — Compass` (Full-Stack Wiring, Modular Routers & Cockpit UI, Proofreader, Drop-In i18n, Ticketed Error Hub & Cross-Platform Lockfile)
* **🧱 Modular Backend & Frontend Split (`fieldkit/routers/*.py`, `fieldkit/ui/v9_*.js`, `fieldkit/ui/error_tickets.js`):** Extracted 52 FastAPI routes into 7 focused `APIRouter` modules with zero route changes, extracted `AvsTokenEstimator` & new v9 panels into zero-build vanilla JS IIFEs, collapsed duplicate `@media (max-width: 960px)` CSS rules, and suspended background timers on hidden tabs (`AvsVisibilityPoller`).
* **🎫 Unified Error Log & Support Ticket Center (`fieldkit/error_hub.py`, `manager.py`, `fieldkit/ui/error_tickets.js`):** Every error across runtime, bootstrapper, and smoke tests stamps a deterministic **`FK-TKT-YYYYMMDD-XXXXXX`** Ticket ID linked to its UUID `correlation_id`. Generates 100% secret-scrubbed support bundles (zero keys, zero chat logs, zero workspace files) for opt-in manual reporting to **`enzeeeru@proton.me`**.
* **🛡️ Security, Atomic Writes, Backup & Disconnect Hardening (`assistant_server.py`, `fieldkit/strongbox.py`, `fieldkit/mcp_bridge.py`, `fieldkit/updater.py`, `manager.py`):** Upgraded all config/vault writes to `fsync` atomic swaps; switched auth comparisons to constant-time `secrets.compare_digest()`; added `fieldkit.security.is_safe_public_url()` SSRF guard to MCP HTTP; extended Strongbox & `/workspace/export_zip` to cover `workspaces/`, `presets/`, and `stock_vault/{mcp_trust.json,script_trust.json,job_queue.db,vt_cache.db}`; added `/chat_stream` `request.is_disconnected()` abort cleanup (`< 50 ms`); upgraded `manager.py`'s `is_runtime_hydrated()` to verify every manifest-tracked file; added optional Ed25519 detached `manifest.sig` verification in `fieldkit/updater.py`.
* **🎛️ Full Live Chat & Cockpit UI Wiring (`assistant_server.py`, `ui_studio.html`, `fieldkit/ui/v9_*.js`):** Wired native branching trees, isolated `WORKSPACE_RAG`, preset `allowed_tools_scope` + `active_samplers`, and approved `MCP_BRIDGE` tools into `/chat_stream` & `_LiveInProcessVault` (`70` RPC contracts, `110` built-in `vault.*` tools); added UI controls for Panic Lock (`Ctrl+Shift+L`), BYOK Pre-Flight Probe, VT Queue Drain, VRAM + KV Traffic Light, Live Async `AvsTokenEstimator` Context Meter, Background Jobs Pill, Workspaces/Presets/MCP Bridge, and Branch Fork / Inline Edit / Split-Chat Compare.
* **✍️ LanguageTool-Style Proofreader, Drop-In Locales & Cross-Platform Portability (`fieldkit/language_tools.py`, `custom_locales/`, `requirements.lock.txt`, `tests/test_v9_integration.py`, `tests/test_dirty_upgrade.py`):** Added offline EN/ES/PT/FR/DE spelling/grammar/style proofreader (+ Lore dictionary + optional local LanguageTool server), drop-in `custom_locales/*.json` auto-discovery & template export, optional Windows/macOS/Linux `FIELDKIT_ROOT/portable_browser/` detection (Helium / Ungoogled Chromium / Brave via `--user-data-dir`, zero DLL injection), pinned `requirements.lock.txt`, dual-mode FastAPI/ASGI integration suite, and dirty `v8.0/v8.5.5 -> v9.1.0` migration tests.

### 🧭 `v9.0.0 — Compass` (Ecosystem Leap: MCP `2026-07-28`, Isolated Workspaces, VRAM Pre-Flight, Branching Trees & Crash-Resilient Jobs)
* **🛡️ Hardened MCP `2026-07-28` Client Bridge (`fieldkit/mcp_bridge.py`):** Stateless HTTP + sandboxed stdio MCP client routed through Aries Script Shield with canonical SHA-256 anti-poisoning tool pinning, strict `server_id::tool` namespaces, OAuth 2.1/PKCE S256 + RFC 8707/RFC 9207/CIMD, zero LLM key passthrough, and un-truncated stdio launch gate.
* **🗂️ Isolated Per-Workspace RAG & Bundled Model Presets (`fieldkit/workspace_rag.py`):** Physically separate SQLite WAL/FTS5 + sparse vector RAG DB per workspace (`0` cross-workspace leakage) and secret-stripped exportable Model Presets.
* **🚦 Hardware Monitor -> VRAM + KV-Cache Pre-Flight Advisor (`fieldkit/vram_guard.py`):** Pure-stdlib GGUF v2/v3 header parser + exact `Q4_0`/`Q8_0`/`FP16` KV-cache math against live free VRAM with green/amber/red fit badges.
* **⑂ Branching Conversation Trees & Split-Chat Diff (`fieldkit/conversation_tree.py`) + ⚙️ Crash-Resilient Job Queue (`fieldkit/job_queue.py`):** Parent-linked SQLite forks with foreign-key enforcement, concurrent side-by-side two-provider evaluation, and per-item checkpointed SQLite jobs that survive `SIGKILL` crashes with `0` duplicate chunks.

### 🔧 `v8.6.0 — Foundation & Stability` (Process Guard, Single-Source Contracts, 6-Provider Adapter, VT Cache, Delta Chat & Portability)
* **⚙️ Zero-Orphan Process Guard (`fieldkit/process_guard.py`) & Single-Source RPC Contracts (`fieldkit/rpc_contracts.py`):** OS process-group/Job-Object worker reaping, 64 MB ring-buffered stdout/stderr, stdin-only polyglot runner, and generated `rpc_contracts.json` / `.js` / `.d.ts`.
* **🔌 6-Provider BYOK Adapter (`fieldkit/provider_adapter.py`), 🗄️ 48h SQLite VT Cache (`fieldkit/vt_cache.py`), ⚡ O(1) Delta Chat (`fieldkit/chat_store.py`) & 🧭 `${FIELDKIT_ROOT}` Portability (`fieldkit/portable_paths.py`):** Unified OpenAI/Anthropic/Gemini/Ollama/LM Studio/KoboldCpp streaming + `< 12 ms` socket abort, Host/CORS pre-flight probe, offline VT queue + `429` jitter backoff, `< 15 ms` single-row chat saves, hardware monitor circuit breaker, and offline folder-relocation portability.

### ♈ `v8.5.6 — Aries` (Explorer Multimedia Fix, Aries Command Deck Manager, Default Browser Launch, Narrow-Window UI Polish & Stdlib Smoke Fix)
* **🖼️ Critical Fix — Explorer Multimedia Thumbnails & Streaming (`assistant_server.py`):** Fixed an infinite recursion bug in `_resolve_effective_cloud_path()` that caused `RecursionError` on `/cloud/stream/{root_id}/{rel_path}` (restoring all Explorer image thumbnails, video/audio playback, uploads, renames, and `to_lore`) and added a permanent recursion guard to `tests/smoke.py`.
* **🧰 Remade Aries Command Deck Manager + Summon From Anywhere (`manager.py`, `assistant_server.py`, `ui_studio.html`):** Rebuilt `manager.py --manager` into a grouped Swiss-Army Command Deck (live Online/Standby status strip, Browser/LAN/App launchers, 1-click `tests/smoke.py` runner, live `error_audit.log` viewer, Vulkan/CPU `.venv` repair, GGUF downloader, Workspace Folder & `.ZIP` backup tools, and optional **Open Manager on Startup** toggle) — summonable anytime from the Studio bottom bar (**`🧰 Manager`** → `POST /api/system/launch_manager`) or the launch splash.
* **🌐 Default Browser Launch + Narrow-Window UI Fixes (`manager.py`, `assistant_server.py`, `ui_studio.html`):** Switched default launch mode to your **Default Web Browser** (keeping Standalone App Window optional), enforced single-line `nowrap`/ellipsis on `#top-status` chips, replaced the duplicate side-by-side mode badge with a compact **`🎛️ Modes`** button, and moved floating loading toasts off the right Control Sidebar so narrow/unmaximized windows stay crisp.
* **🧪 Stdlib-Safe `tests/smoke.py` (`fieldkit/webdav.py`):** Guarded top-level `fastapi` imports in `fieldkit/webdav.py` so `python tests/smoke.py` passes cleanly on both system Python and `.venv`.

### ♈ `v8.5.5 — Aries` (100% Built-In Tool Awareness, Safe On-Demand Plugin `ai_instructions`, Live Error Viewer & Shield Fix)
* **🧭 100% Built-In `vault.*` Capability Discovery (`assistant_server.py`):** Expanded `WORKBENCH_HELP_TOPICS` to 20 categories covering **100% of all 103 public `_LiveInProcessVault` methods**, added a compact 1-line Topic Index to the Operator system prompt + modernized `UNIVERSAL_CAPABILITY_LOCK`, and added `GET /api/capabilities/summary`.
* **📘 Safe On-Demand Custom Script Instructions (`fieldkit/tool_sdk.py`, `fieldkit/script_shield.py`, `custom_tools/`, `fieldkit/ui/plugins.js`, `ui_studio.html`):** Added optional `ai_instructions` (`<= 600` chars) and `examples` to `@fieldkit_tool`, `PLUGIN_META`, Polyglot `AVS_TOOL_START` headers, and Toolset Forge — loaded on demand via `vault.toolbox.schema('name')` (`[+guide]`) and `@tag`/`/codename` turns (zero base-prompt bloat), and scanned by **Aries Script Shield** against prompt-injection overrides.
* **🩹 Bug Fixes & Bugfixing Tab QoL (`assistant_server.py`, `fieldkit/ui/plugins.js`, `ui_studio.html`):** Wired `ERR-20` logging into all 5 plugin execution paths, fixed the Toolset Forge Secret-Backed blueprint label that previously triggered Script Shield on first save, updated the Bugfixing Registry heading to `ERR-01 to ERR-22`, and added **📋 View Live Error Log** + **📎 Copy Bug Report** buttons wired to `GET /api/errors/recent`.

### ♈ `v8.5.4 — Aries` (Unified Error Audit Hub, `on_error` Plugin Hook, Atomic Export Staging & UI Accessibility Polish)
* **🚨 Unified Error Reporting Hub (`assistant_server.py`, `fieldkit/tool_sdk.py`, `tests/smoke.py`):** Added `record_unified_error()` as the single hub for `error_audit.log`, `STATE["error_history"]`, and the newly activated **`on_error`** plugin lifecycle hook. Unified the full **`ERR-01`..`ERR-22`** diagnostic catalog (`ERR-15` Gauntlet, `ERR-16` Self-Heal Verify, `ERR-17` Export/Import, `ERR-18` Smoke Suite, `ERR-19` Workbench, `ERR-20` Plugin Runtime, `ERR-21` Script Shield, `ERR-22` Strongbox) plus `GET /api/errors/recent`, automatic 2 MB log rotation, `format_predetermined_error()`, global HTTP exception paths, and `vault.report_error(...)` into one thread-safe log without double-logging — and eliminated all duplicate top-level functions across the codebase.
* **🛡️ Atomic Export Staging & Write Helpers (`assistant_server.py`):** Added top-level `_atomic_write_bytes` / `_atomic_write_text` helpers and updated `export_workspace_zip()` to build into a `.zip.tmp` archive first, swap atomically via `os.replace`, and clean up temp files automatically if an export fails.
* **⌨️ UI Keyboard & ARIA Polish (`ui_studio.html`):** Extended the global `Escape` modal dismissal handler cleanly to cover `cloud-preview-modal` and `avs-asset-crop-modal` alongside existing modals/drawers, and added automatic `aria-label` hydration for icon/action buttons.

### ♈ `v8.5.2 — Aries` (Cross-Module Hardening, Full Polyglot Forge, Subprocess RPC Parity & Polished Docs)
* **🔒 Strongbox Lock Screen Hardening (`assistant_server.py`):** Removed `/workspace/import_zip` from unauthenticated lock-screen bypasses when Strongbox is active (preventing locked-vault overwrites over LAN; fresh installs with Strongbox disabled still import `.avsvault` directly) and opened `/manifest.webmanifest` for clean PWA loading.
* **🌐 Full Polyglot Support in Toolset Forge + Script Shield Save Gate (`assistant_server.py`, `fieldkit/ui/plugins.js`):** `/test`, `/source`, `/save`, and `DELETE /api/custom_tools/{name}` now resolve actual Python **and** Polyglot (`.js`, `.sh`, `.ps1`, `.bat`, `.rb`, `.lua`) filenames via `PluginRuntimeManager` — and `POST /api/custom_tools/save` enforces **Aries Script Shield** before writing any file. Fixed `POST /api/custom_tools/create` return flag (`"ok": True` on shield+sandbox pass).
* **⚡ Zero-Click `custom_tools/` Auto-Watch Everywhere:** Wired `PluginRuntimeManager.sync_if_changed()` into `classify_task_gear()` and Gear 1 / Gear 2 hooks so dropping any new script into `custom_tools/` activates `@tag`, `/codename`, `HOOKS`, and natural-language routing on the very next turn.
* **🤝 100% In-Process ↔ Subprocess Workbench RPC Parity + Full `on_tool_result` Hooks:** Mirrored all 15 `v8.5.1` AI-parity methods (`aocc`, `sandbox_run`, `sandbox_analyze`, `shield_scan`, `themes`, `create_theme`, `modes`, `create_mode`, `modpack_export`, `strongbox_status`, `strongbox_lock`, `transparency`, `xray`, `create_tool`, `reload_tools`) into both `execute_workbench_rpc_action` and `_ARIES_SHIM_APPENDIX`, fired `on_tool_result` hooks after Workbench/JSON tool calls, and preserved active custom mode temperature across Uncapped Auto-Continue passes.

### ♈ `v8.5.1 — Aries` (Contained Behavioral Detonation Sandbox, Official `Forge` Coder Plugin, Full AI Workbench Parity &amp; Retro-Compat Legacy Upgrader)
* **🧪 Contained Behavioral Detonation Sandbox (`fieldkit/sandbox_lab.py` + `POST /api/shield/detonate` + `🧪 Detonate` Button):** Executes scripts inside a disposable `.temp_cache/sandbox_<id>/` process with a **secret-stripped environment** and an active `sys.addaudithook` trap that intercepts, logs, and blocks outbound sockets/DNS, shell/process spawns, registry persistence, external file writes/deletes, and credential file reads—combining Static Script Shield + Behavioral Detonation + optional BYOK VirusTotal hash-only lookup into a unified verdict.
* **⚒️ Official Shipped `Forge` Coder &amp; Sandbox Plugin (`custom_tools/coder_forge.py` — `@coder` / `/forge`, `@maketool`, `@detonate`):** Gives both users and the AI agent direct access to run code in the contained sandbox, build &amp; self-verify new `custom_tools/` plugins via `AOCC.md`, and detonate/audit untrusted scripts. Cryptographically SHA-256 whitelisted against `manifest.json`.
* **🧠 Full AI Agent Workbench Parity (`_LiveInProcessVault`):** Added `vault.aocc()`, `vault.sandbox_run()`, `vault.sandbox_analyze()`, `vault.shield_scan()`, `vault.themes()`, `vault.create_theme()`, `vault.modes()`, `vault.create_mode()`, `vault.modpack_export()`, `vault.strongbox_status()`, `vault.strongbox_lock()`, `vault.transparency()`, and `vault.xray()` — plus upgraded `vault.create_tool()` with pre-flight Aries Script Shield + contained sandbox verification.
* **♻️ Retro-Compatible Legacy Workspace &amp; Export Upgrader (`v1.0 → v8.5.6`):** Upgraded `/workspace/import_zip` and `/workspace/import_folder` to unwrap legacy single-root `.zip` exports, reject symlinks, import all modern + legacy workspace files (`custom_tools/`, `custom_themes/`, `custom_modes/`, `vault_files/`, `downloaded_media/`, `coded_projects/`, stickers, skills, Strongbox files), migrate legacy plaintext secrets into `api_keys_vault.json`, normalize `127.0.0.1` Spotify URIs &amp; `/custom_asset/` paths, and reload everything live.

### ♈ `v8.5.0 — Aries` (Encrypted Local Strongbox, Offline Recovery Codes, RFC 6238 2FA Authenticator &amp; `.avsvault` Encrypted Backups)
* **🔐 Local Encrypted Strongbox (`fieldkit/strongbox.py`):** Optional zero-backdoor envelope encryption using **OWASP `scrypt` (`N=2^16, r=8, p=2`) + `AES-256-GCM`** (`cryptography` added to `manager.py` `CORE_PACKAGES`). Seals `api_keys_vault.json` → `strongbox_keys.enc` and `memory_core.db`, `user_profile_card.json`, `.spotify_token_cache` (plus optional `priority_pdfs/` &amp; `vault_files/`) → `strongbox_data.enc` on Lock, idle auto-lock, or safe shutdown, keeping the 256-bit Master Vault Key strictly in RAM while unlocked.
* **🧾 8 Single-Use Offline Recovery Codes &amp; RFC 6238 2FA Authenticator:** Generates 8 high-entropy offline recovery codes (`AVS-XXXX-XXXX-XXXX`, each permanently burned on use) and supports **Google Authenticator, Authy, Aegis, 1Password &amp; Microsoft Authenticator** with a **100% offline SVG QR code** (zero cloud QR calls) and 5-attempt progressive brute-force cooldown.
* **🌐 Unified PC, Mobile LAN &amp; Telegram Login + Encrypted `.avsvault` Exports:** Enforces HTTP `423 Locked` across private APIs until authenticated via `HttpOnly` `SameSite=Strict` session cookie (or Telegram `/unlock <user> <pass> [2FA]` with instant `deleteMessage` scrubbing &amp; `/lock`). Workspace exports automatically wrap into **AES-256-GCM `.avsvault` archives** that require your exact Username + Password (or Recovery Code) even when imported onto a brand-new, free AVS installation.

### ♈ `v8.4.0 — Aries` (Aries Script Shield, Live Mini SpecPulse HUD, Unified BYOK Vault, Polyglot Toolbox, `.avspack.zip` Mod Packs &amp; Categorized Settings)
* **🛡️ Aries Script Shield &amp; Portable 3-Layer Security (`fieldkit/script_shield.py`):** Offline Python AST + Polyglot + Theme CSS + Mode Prompt-Hijack + Trojan Source BiDi + Shannon entropy scanner covering **tools, themes, and modes** before anything executes. Official shipped AVS tools are cryptographically SHA-256 whitelisted against `manifest.json` (1-byte tamper revokes trust); critical third-party files quarantine until explicit SHA-256 user approval; includes local Threat Hash DB sync, strictly opt-in BYOK **VirusTotal API v3 hash-only lookups** (0 bytes of source code uploaded), and portable **Malwarebytes Free** / ClamAV / custom AV handoff (never forces Windows Defender!).
* **🌐 Polyglot Toolbox + Subfolder Sub-App Rule + `PIP_REQUIRES` (`fieldkit/tool_sdk.py`, `custom_tools/_polyglot_demo.js`):** Drop top-level `.js`, `.sh`, `.ps1`, `.bat`, `.rb`, or `.lua` tools using universal `AVS_TOOL_START` headers—executed with a **secret-stripped environment** (`shell=False`), strict top-level-only scanning (subfolders reserved for sub-apps), symlink rejection, and 1-click **`📦 Install Deps`** for Python `PIP_REQUIRES`.
* **📦 Modular `.avspack.zip` Mod Packs &amp; Selective Backups (`fieldkit/modpack.py`):** Bundle Tools (+ sub-app folders), Themes, and Modes into 1 shareable `.avspack.zip` with 0-write **Pre-Install Permission Diff**, Zip-Bomb &amp; Symlink Guards, plus Full / Custom Mods Only / Lore Only workspace `.ZIP` exports.
* **🔑 Unified BYOK &amp; Credentials Vault (`api_keys_vault.json`):** Automatically migrates Spotify (`127.0.0.1` loopback), Telegram, Bluesky, Brave Search, VirusTotal, Cloud WebDAV/Google Drive, GitHub OTA, and MCP tokens out of `workspace_config.json` into local `api_keys_vault.json` (excluded from default `.ZIP` backups along with `.spotify_token_cache`).
* **📊 Live Mini SpecPulse Sidebar Monitor, Dedicated `🧠 Local Models &amp; VRAM` Tab &amp; 5-Category Vertical Settings Rail (`ui_studio.html`):** Replaced the static 3-ring SVG HUD with a real-time scrolling **SpecPulse Canvas Monitor** (CPU/GPU/VRAM/RAM), decluttered the far-right sidebar, added hardware-fit badges in the dedicated Models Manager, and organized Settings into 5 intuitive categories + a live **Zero-Telemetry &amp; MIT AS-IS Transparency Panel**.
* **🎒 USB &amp; Cross-PC Portability Hardening (`manager.py`, `Launch.bat`):** Added 10ms `.venv` drive-relocation auto-healing, folder-contained `PIP_CACHE_DIR`, and `.temp_cache`-contained launcher staging.

### ♈ `v8.3.0 — Aries` (Steam-Style Evergreen Bootstrapper, Zero-Click Auto-Watch, Hello World AOCC Starter &amp; Full Audit Pass)
* **🚀 Steam-Style Evergreen 3-File Bootstrapper (`Launch.bat`, `Launch.sh`, `manager.py`):** Version-agnostic launcher built for a true zero-friction new-user experience—graphical Python 3.11 auto-installer (**PowerShell WinForms** on Windows, **`osascript` / `zenity` / `kdialog`** on macOS &amp; Linux), dark-glass Steam-style splash with live `0% → 100%` `.venv` &amp; package progress bar, automatic Vulkan GPU → Safe CPU `llama-cpp-python` setup, and seamless `manager.py` self-relaunch when GitHub updates include launcher improvements.
* **⚡ Zero-Click Folder Auto-Watch (`sync_if_changed()` across `fieldkit/tool_sdk.py`, `fieldkit/theme_kit.py`, `fieldkit/mode_kit.py`):** Drop any new `.py` tool into `custom_tools/`, theme pack into `custom_themes/`, or mode JSON into `custom_modes/` and AVS detects and hot-loads it automatically on the very next message—zero restarts, zero clicks.
* **🦉 30-Second AOCC Hello World Template (`custom_tools/_hello_world.py`):** Minimal 15-line starter template linked directly from MIT-licensed [`AOCC.md`](AOCC.md)—copy to `hello_world.py` and run `@hello` or `/hello` immediately.
* **📖 Manifest-First Release Notes &amp; Full 8-Bug Security/Runtime Audit:** Decoupled runtime "What's New" notes from GitHub's Bootstrapper release description (with Bootstrapper Tag-Match Guard), wired every Custom Mode parameter end-to-end (`temperature`, `enable_workbench`, `enable_vibe`, `allowed_tools`, `@handoff`, Gear 1 Reflex X-Ray &amp; Hooks), fixed `@media` CSS scoping in `fieldkit/theme_kit.py`, and added `X-Fieldkit-Token` CSRF protection across `/api/themes/` and `/api/modes/`.

### ♈ `v8.2.0 — Aries` (Custom Modes Engine, Visual Mode Studio, Live X-Ray Inspector &amp; Ghost-Update Shield v2)
* **🎛️ Modular Custom Modes &amp; Mode Studio (`fieldkit/mode_kit.py`, `fieldkit/modes/`, [`custom_modes/`](custom_modes/README.md)):** Upgraded workspace modes from a hardcoded 2-mode switch into a full data-driven engine shipping with **🛠️ Assistant**, **🎭 Roleplay &amp; Lore**, **📖 Worldbuilder**, and **🦉 Code &amp; Modder** plus unlimited hot-reloaded `custom_modes/*.json` modes—each with its own system directive, temperature, Lore RAG toggle, Workbench toggle, optional model pin, optional theme override, CLI validator (`python -m fieldkit.mode_kit test`), and visual **Mode Studio** UI.
* **🩻 Live X-Ray Dev Inspector (`GET /api/xray` + `🩻 X-Ray` Topbar Drawer):** Toggleable developer drawer displaying the exact assembled system prompt, active Mode &amp; Gear, fired `HOOKS`, resolved `@tag`/`/codename` directives, and raw tool/workbench RPC traces in real time.
* **🛡️ Ghost-Update Shield v2 (`fieldkit/updater.py`):** Fixed false-positive "ghost update" alerts when running a newer local/dev build ahead of GitHub `main` (`local_ahead` detection) or when only optional bootstrapper files differ while runtime files already match.

### ♈ `v8.1.0 — Aries` (Modular Theme Engine, Lifecycle Hooks v1, Hexagonal Identity &amp; CC BY 4.0)
* **🎨 Non-Hardcoded Theme Engine &amp; Theme Making Kit (`fieldkit/theme_kit.py`, `fieldkit/themes/`, [`custom_themes/`](custom_themes/README.md)):** Migrated all 12 built-in themes (including **💾 90s Web Classic**, **🌐 2000s Web 2.0 Portal**, and **🌀 2010s Flat / Holo**) out of hardcoded code into data packs; added live **🔄 Rescan Themes**, **💾 Export Look as Theme**, Zero-Telemetry CSS scoping/sanitization, and `python -m fieldkit.theme_kit test` WCAG contrast validation.
* **🪝 Plugin Lifecycle Hooks v1 &amp; Zero-Hardcoded Aries Toolbox (`fieldkit/tool_sdk.py`):** Any `custom_tools/*.py` plugin can now register `HOOKS` (`before_prompt_build`, `after_model_reply`, `on_tool_result`) plus `PLUGIN_META["tag"]`, `codename`, `synthesis_hint`, and `default_arg`—powering the live Operator Toolbox roster, Composer **`@` Command Palette** (with scrollable custom scripts submenu), and direct **`/<codename>`** / **`/tool`** execution in Chat &amp; Web Terminal.
* **⬡ Unified Hexagonal Vault Identity &amp; Creator-Friendly Licensing:** Refreshed `fieldkit_logo.svg` and rebuilt `release_emblem.svg` on the exact same 512×512 Hexagonal Vault Shield geometry; upgraded brand artwork, themes, and manuals to **CC BY 4.0** (free for monetized Reels, videos, and showcases with attribution) alongside an explicit **MIT "AS-IS"** open-source disclaimer.


### ♈ `v8.0.0 — Aries` (Current Major Release — Aries Plugin SDK, 5-Agent Council POC, Headless Rack Mode, DLNA Drop/WebDAV & Opt-In Vibe Module)
* **🧩 Aries Plugin SDK, `🧩 Plugins & Custom Tools` Tab & Tier 1 Config Popups (`fieldkit/tool_sdk.py`, `fieldkit/ui/plugins.js`, [`DEVELOPER_GUIDE.md`](DEVELOPER_GUIDE.md)):** Drop any `.py` plugin with `@fieldkit_tool(...)`, optional developer `PLUGIN_META["tag"]` &amp; `codename`, and declarative `CONFIG_SCHEMA` into [`custom_tools/`](custom_tools/README.md) to get automatic `UNIFIED_TOOL_REGISTRY` wiring, direct **`@` Command Palette** (scrollable **🧩 Custom Scripts** submenu) &amp; **`/<codename>`** execution in Chat + Web Terminal, lazy 4B discovery (`vault.toolbox.search/schema`), sub-LLM primitives (`vault.complete`, `vault.emit_step`, `vault.stop_requested`, `vault.plugin_config`), a 1-command CLI sandbox verifier (`python -m fieldkit.tool_sdk test`), and automatic **⚙️ Configure** popups (non-secrets in `custom_tools_config.json`, masked secrets in `api_keys_vault.json`).
* **🏛️ Flagship Pre-Cut Custom Tool — The Council (`🪶 Parliament`, [`custom_tools/council.py`](custom_tools/council.py)):** 5 orthogonal advisors (**Pros, Cons, Expansionist, Outsider, Executor**) running Stage 1 opening pitches + configurable Stage 2 cross-exam rounds (1–3) with rolling brief compression for 4B local GGUFs, parallel Smart API mode, optional 0ms dual-resident casting, live step streaming, and Stop awareness.
* **🖥️ Headless Server-Rack Mode, Dedicated DLNA Drop Folder & Toggleable WebDAV (`fieldkit/rack_ops.py`, `fieldkit/webdav.py`, `deploy/`):** `AVS_HEADLESS=1` / `--headless` cleanly disables desktop-only OS calls; adds `.env` overrides (`AVS_HOST`, `AVS_PORT`, `AVS_DATA_DIR`, `FIELDKIT_API_KEY_FILE`, `FIELDKIT_TRUSTED_PROXIES`), optional persistent Bearer auth, `X-Accel-Buffering: no`, `/health/live` & `/health/ready`, bounded `503 Retry-After` local inference guard, `SIGTERM` drain + WAL checkpoint, `dlna_media/` Cast & DLNA Drop folder + **🎯 Drop Folder Only** toggle + Roku `.srt`/`.vtt` `<sec:CaptionInfoEx>` subtitle tags, toggleable `/webdav/` drive mount, optional [`custom_tools/ftp_drop.py`](custom_tools/ftp_drop.py), and `deploy/` (`systemd`, non-root `Dockerfile`, Nginx).
* **📊 SpecPulse 2.0 Living SVG Hardware Architecture & AMD Vulkan VRAM-First Guard (`fieldkit/specpulse_ui.py`):** Upgraded `/specpulse` with detailed interactive SVG hardware components (CPU cooler with dynamic spinning fan, dual-fan dedicated graphics card with live GDDR VRAM bar, DDR RAM DIMMs, M.2 NVMe stick, animated CPU-to-component data buses, and live Vulkan vs. RAM offload diagnostics via `/api/specpulse/gpu_diag` & `/gpu`). Auto-sets `GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1` before importing `llama_cpp`, adds **🚀 VRAM-First (`use_mmap=False`)**, explicit `llama.close()` VRAM release, and **❄️ Cool-Down After Turn**.
* **🛡️ 3-Tier Memory Router & Hardware Failsafes (`fieldkit/vram_guard.py`):** Pre-flight **Stepped Partial GPU Offload** (`Auto Stepped Failsafe` steps down layers instead of crashing 7 GB models onto 100% CPU), optional **🧠 KV Cache in RAM** (`offload_kqv=False`) to save ~1–2 GB of VRAM on 8 GB cards, **VRAM-aware Dual-Preload** startup protection, and throttled **⚡ Warm Standby (SSD → OS Standby RAM Cache)** with a hard 70% RAM / 6 GB free safety ceiling.
* **♈ Opt-In Roleplay Character-State / Vibe Module (`fieldkit/vibe_state.py`):** OFF by default and strictly Roleplay-only (bypassed in Assistant/Tool mode). Tracks 4 capped numeric pacing drives (`energy`, `warmth`, `curiosity`, `tension`) with automatic homeostatic baseline decay every turn, live UI readout, and 1-click **Reset Vibe**.

#### Previous `v7.15.3 — Lamppost`
* **🔒 Lock-Safe Torch Return-to-Post (`assistant_server.py`):** Hardened `_return_torch_to_post()` with `LLM_LOCK` and exception isolation so returning from a specialist tool relay never corrupts `STATE['current_model']` or `STATE['llm']`.
* **🧹 Complete Pool Cleanup on Specialist VRAM Swap (`run_with_specialist_swap`):** Clears `STATE['llm_pool']` alongside `STATE['llm']` under `LLM_LOCK` whenever a specialist swap parks VRAM.
* **🛡️ HTTP Status & JSON Error Resilience (`fieldkit/ui/explorer_player.js`, `ui_studio.html`):** Checked `r.ok` on Explorer preview fetches and surfaced `detail` or clean text snippets on non-OK `XMLHttpRequest` responses.

#### Included from `v7.15.2 — Lamppost`
* **🔐 Fixed `.ZIP` Import `403 Missing X-Fieldkit-Token` (`ui_studio.html`):** The `v7.15` upload progress bar switched `.ZIP` import from `fetch()` to `XMLHttpRequest`, which bypassed the `window.fetch` session-token interceptor. Patched `XMLHttpRequest.prototype.open/send` alongside `window.fetch` so every same-origin `XMLHttpRequest` automatically attaches `X-Fieldkit-Token`.

#### Included from `v7.15.1 — Lamppost`
* **📐 Official Versioning & Delta-Patch Standard (`MAJOR.MINOR.PATCH`):**
  * **`MAJOR` (with Codename, e.g. `v7 — Lamppost`):** Big architectural reworks or generation leaps.
  * **`MINOR` (e.g. `v7.15`):** Feature updates and new capabilities.
  * **`PATCH` (e.g. `v7.15.1`):** Hotfixes, debugging, documentation/manual sync, and QoL improvements (shipped as surgical delta patches touching only modified files).
* **📖 Full Manual & PDF Sync (`fieldkit/manual_assets.py`, `Fieldkit_LLM_Manual.pdf`):** Added Section 11 (EN + ES) documenting Dual-Model Torch Relay, the 5-Tab Telegram Pocket Remote, Modular Multimedia Explorer & Crop Popup, Context Crusher CCR, Smart API `/v1/messages` Gateway, Live Backup Progress Bars, and the new versioning rules, and regenerated `Fieldkit_LLM_Manual.pdf`.

#### Included from `v7.15 — Lamppost`
* **📊 Live Transfer Progress Telemetry (`GET /workspace/transfer_status`, `ui_studio.html`):** Added live animated progress bars, phase labels, file counters (`N/M files`), final MB size, and elapsed timers to **Export Workspace .ZIP** (replaces blind browser redirect with tracked Blob download), **Import Workspace .ZIP** (real `XMLHttpRequest` upload percentage `0–45%` + live server extraction/indexing `45–100%`), and **Import Prototype Folder** (backup → copy → migrate progress).

#### Included from `v7.14 — Lamppost`
* **🤝 Automatic Torch Relay & Return-to-Post (`assistant_server.py`):** When chatting in **🎭 Roleplay** (Gemma 4) and a turn escalates to **Operator / Tool / Deep mode** (files, web search, code, or `[[DEEP]]` / `[[HANDOFF:assistant]]`), AVS now automatically hands the torch to your pinned **🛠️ Assistant** specialist (**Nemotron 3.5 Bolt E4B**, **0 ms** when dual-preloaded!) to execute the tools, and then **automatically returns the torch back to Gemma 4's post** once the turn finishes (unless mode was explicitly flipped).
* **⚡ Nemotron & Gemma Smart Auto-Defaults (`auto_detect_default_mode_models`):** Automatically assigns installed **Nemotron / Bolt** as the default **Assistant & Tools** model and **Gemma** as the default **Roleplay & Lore** model until customized.
* **🛡️ Multi-Round Context Window Overflow Guard (`_trim_messages_to_ctx_budget`):** Automatically trims older turns or oversized tool outputs before every Workbench round so local 4K/8K models never crash with `Requested tokens exceed context window`.

#### Included from `v7.13 — Lamppost`
* **🧠 Per-Mode Specialist Models & 2-Slot `llm_pool` (`assistant_server.py`, `ui_studio.html`):** Pin separate local GGUFs for **🛠️ Assistant & Tools** (e.g. Nemotron 3.5 Bolt E4B) and **🎭 Roleplay & Lore** (e.g. Gemma 4 E4B). Choose between **Single-Slot Hot-Swap** (default, VRAM-safe) or opt-in **Dual-Resident Preload** (`POST /api/models/preload_dual`, RAM-checked) to keep both models locked in memory for **0 ms** instant mode switching.
* **🤝 Model-Initiated Tag-Team Handoff (`vault.handoff`, `vault.load_model`, `vault.models`):** Active models can hand off tasks across Assistant ↔ Roleplay modes with a built-in **1-handoff-per-turn Anti-Ping-Pong Guardrail**.
* **✈️ Streamlined 5-Tab In-Place Telegram Pocket Remote (`/menu`, `/models`, `/load`, `/mode`, `/toggles`, `/sendfile`):** Replaces the flat button wall with an in-place editing (`editMessageText`) Pocket Remote featuring **🏠 Home**, **🧠 Mode & Models**, **🎛️ Studio Toggles**, **⚡ Quick Actions**, and **💬 Chats**, plus `/sendfile <path>` to pull local Vault/Explorer files straight into Telegram.
* **✨ UI Artifact Cleanup (`fieldkit/ui/studio.css`):** Replaced bright white OS scrollbars with thin theme-matched dark scrollbars, converted Settings `.modal-tabs` into a clean wrapped pill bar (eliminating the horizontal scrollbar artifact), and dark-themed Leaflet map zoom & attribution controls.

#### Included from `v7.12 — Lamppost`
* **✂️ Universal Interactive Crop & Position Popup (`#avs-asset-crop-modal`, `fieldkit/ui/media.js`, `POST /upload_asset`):** Clicking **👤 Set Avatar** or **🌄 Set Wallpaper** from **Explorer**, **Image Lightbox** (including Chat Media & Generated Images), or **Web Search** now pops open an interactive Crop & Position window with live drag-to-pan canvas preview, **Zoom / Crop Size**, **Horizontal/Vertical Pan (X/Y)**, **Live Wallpaper Opacity** slider, **✂️ Crop & Apply**, and **✨ Use Original (Lossless)** — routing every source cleanly through the battle-tested `POST /upload_asset` pipeline!

#### Included from `v7.11 — Lamppost`
* **🖼️ Fixed Broken `/custom_assets/` 404 Route on Set-as-Wallpaper & Set-as-PFP (`assistant_server.py`):** `_apply_cloud_file_as_asset()` previously returned plural `/custom_assets/...` while FastAPI served singular `/custom_asset/{filename}` — causing every Explorer, Lightbox, and Search avatar/wallpaper pick to 404. Fixed to emit canonical `/custom_asset/...`, added a plural `/custom_assets/{filename}` compatibility alias + `Cache-Control: no-cache` + MIME headers, and auto-healed any previously broken `/custom_assets/` URLs on config load.
* **✨ Universal Lightbox & Instant Visual Refresh (`fieldkit/ui/media.js`, `fieldkit/ui/search.js`, `ui_studio.html`):** Setting PFP/Wallpaper now works from **every** image source (Explorer, Search, Chat Media, Generated Images, Cropper), updates ALL chat-bubble avatars (including text-initial bubbles), prevents portrait aspect-ratio squishing via `ImageOps.fit`, raises default wallpaper opacity floor to `0.38` (slider up to `90%`), and syncs Settings Cropper previews immediately.

#### Included from `v7.10 — Lamppost`
* **💾 Modular Multimedia Explorer Revamp (`fieldkit/ui/explorer_player.js`, `fieldkit/ui/cloud.js`, `fieldkit/cloud_files.py`):** Fixed the unclosed `try {` JS parse bug that disabled `cloud.js` & `telegram.js`, and rebuilt Explorer as a modular multimedia studio: **Docked Persistent Audio Player Bar** (playlist auto-advance, seek, loop, volume), **Video Studio Modal** (HTTP 206 byte-range seeking, 0.75x–2x speed, Picture-in-Picture, Prev/Next video), **Gallery Lightbox** (keyboard `←`/`→` cycling, instant lossless **Set as Avatar** & **Set as Wallpaper** with immediate live UI update, Send to Chat), **Inline Text/Code Editor** (`POST /api/cloud_files/save_text`, Anti-Ouroboros guarded), **Sorting** (`Name`, `Newest`, `Largest`, `Media Type`), **Inline Rename**, **Up/Refresh**, and live media count badges.
* **✈️ Telegram Mirror Fixed & Enhanced (`fieldkit/ui/telegram.js`):** Fixed JS parsing, added automatic fresh `/status` fetch on open + **🔄 Refresh** button + live **Bot Connected/Configured** status pill, plus inline audio/image playback in mirrored threads.
* **🌐 Installed Chromium-Based Browser First + Default Browser Failsafe (`fieldkit/platform_bridge.py`, `manager.py`):** Defaults cleanly to `system_chromium` (Chrome → Edge → Chromium → Vivaldi → Brave → Opera in quiet `--app=` mode, zero forced downloads & zero testing banners), automatically falling back to the OS **default browser** (Firefox/any) if no Chromium browser is installed. Optional `native_webview` & `ungoogled_chromium` remain selectable.
* **🛡️ Permanent Strict JavaScript Syntax Gate (`tests/smoke.py`):** Added a full JS tokenizer checking balanced `()`, `[]`, `{}`, strings, template literals, and `try/catch/finally` pairing across every `fieldkit/ui/*.js` file and every inline `<script>` in `ui_studio.html`.

#### Included from `v7.9 — Lamppost`
* **🪟 Native `pywebview` Standalone Window + Optional Ungoogled Chromium & Firefox (`fieldkit/desktop_client.py`, `fieldkit/platform_bridge.py`, `manager.py`):** Replaced Google's Chrome for Testing (eliminating the 160 MB download, testing warning banner, and Windows 11 blank grey window bug permanently) with a native **BSD-3-Clause `pywebview`** desktop window (~0.2 MB, uses OS WebView2/WebKit, persistent localStorage, and native Win32 opacity + Win11 Mica/Acrylic). Also supports **Firefox** (zero Chromium) and optional open-source **Ungoogled Chromium** (`ungoogled-software/ungoogled-chromium-windows`).
* **🗜️ Built-In Headroom-Style Context Crusher Guardrail & Reversible CCR (`fieldkit/context_crusher.py`):** Content-aware live-zone compression for noisy logs, tracebacks, and JSON payloads (50–80% smaller without touching AVS's locked KV-cache prefix!), storing exact untouched raw outputs under short 6-char IDs (`[CCR #a4f2]`) retrievable anytime via `vault.retrieve(ref_id, query='...')`. Toggleable in the **Guardrails Wall** (`context_crusher`).
* **🧠 Project-Scoped Memory (`vault.coder.remember` / `recall`) & Frontend Design Craft (`fieldkit/coder.py`):** Scoped per-project architecture/decision memory (`coded_projects/<slug>/.avs_project_memory.json`, automatically excluded from `.zip` exports) plus a toggleable high-craft UI engineering prompt (`frontend_design_craft`) for HTML/CSS/JS builds.

#### Included from `v7.8 — Lamppost`
* **⚡ NVIDIA NIM, Cerebras, SambaNova & FCC Local Proxy in BYOK Vault (`assistant_server.py`, `ui_studio.html`):** 1-click provider templates for **NVIDIA NIM** (`https://integrate.api.nvidia.com/v1`), **Cerebras** (`https://api.cerebras.ai/v1`), **SambaNova** (`https://api.sambanova.ai/v1`), and **Local FCC Proxy** (`127.0.0.1:8082/v1`) directly in AVS's Smart API Waterfall & Key Ring.
* **🔌 Clean-Room Dual API Gateway (`fieldkit/api_gateway.py` — `POST /v1/messages` & upgraded `POST /v1/chat/completions`):** 100% original stdlib protocol translator enabling **Claude Code, Cline, OpenCode, Aider, and VS Code** to route through AVS's Zero-Drop Waterfall & Local GGUFs with full Anthropic SSE (`message_start` → `thinking_delta` / `text_delta` / `input_json_delta` → `message_delta` → `message_stop`), OpenAI SSE, and full `tool_use` / `tool_result` round-trips.
* **🛡️ Waterfall Reliability Hardening (3 Real Bugs Caught & Fixed):** Auto-retries without `stream_options` if an upstream rejects it with HTTP 400, preserves `reasoning_content` / `reasoning` deltas from Nemotron/DeepSeek/Kimi models, honors `Retry-After` headers during multi-key rotation, and adds a 1-click **🧪 Test Gateway** conformance verifier (`POST /api/gateway/conformance_test`) plus Health Diagnostics Check #9.

#### Included from `v7.7 — Lamppost`
* **🔧 Launcher & Backend Deep Audit (6 Fixes):** Added `client_engine` (`portable_chromium` default) so Brave being installed no longer hijacks standalone app launches or pops up Brave welcome dialogs (plus pre-seeded `First Run` profile & quiet flags); fixed `/api/system/restart` port-bind race & console flash with a detached respawn helper updating `server.pid`/`server.port` & `server.log`; updated `/system/shutdown` to stop `DLNA_SERVER`, checkpoint SQLite WAL & clean PID/port files; persisted auto-recovered daemon ports in `stock_vault/server.port`; added 2 MB `server.log` rotation; and removed the final 2 `shell=True` subprocess calls from `assistant_server.py` (enforced permanently by `tests/smoke.py`).
* **🎨 Special Themes (`🌴 Vaporwave`, `🫧 Frutiger Aero`, `🧊 Crystal Glass`) & Native OS Window Transparency:** Added full atmospheric CSS themes (retro sunset scanlines/neon glow for Vaporwave; 2007 glossy translucent sky-to-grass specular glass for Frutiger Aero; smoked frosted glass for Crystal Glass) plus a live **Windows Desktop Window Opacity slider (65%–100%)** & **Windows 11 DWM Mica/Acrylic Titlebar** selector via Win32 `ctypes` (`POST /api/system/window_transparency`).

#### Included from `v7.6 — Lamppost`
* **💻 Coding Agent Workspace, Isolated Sandbox Tester & `.ZIP` Packager (`fieldkit/coder.py`, `vault.coder.*`, `coder_project` tool):** Ask your companion to write single or multi-file code projects (Python, HTML/CSS/JS, CLI tools, utilities) in `coded_projects/<name>/`, automatically run AST + `py_compile` + JSON/HTML checks + isolated `unittest`/script execution (`shell=False` with hard timeout), pack into CRC/SHA-256-verified `.zip` archives, and render sleek inline **📦 Project Artifact Cards** right in chat (**⬇️ Download .ZIP** · **▶️ Test** · **✨ Live Preview** · **📂 Explorer**) — plus auto-sending packed `.zip` projects on Telegram and adding **📦 Save & .ZIP** to every fenced code block in chat!
* **⚡ Native NVIDIA Nemotron 3.5 Bolt E4B Support (`nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB`):** Added 1-click download for `Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf` (6.18 GB / ~4 GB active VRAM, 64K ctx) in both Studio `MODEL_BAG` and `manager.py` `QUICK_MODELS`, plus single-file 1-click download for its 992 MB `Nemotron-3.5-Bolt-E4B-mmproj-BF16.gguf` vision/audio projector, Gemma-4 KV-cache & system-prompt template recognition, and NVIDIA's official recommended sampling (`temperature=1.0`, `top_p=0.95`).
* **🐛 Known-Bug & Security Sweep:** Fixed instant chat-bubble avatar refresh targeting wrong class (`.msg-avatar` → `.avatar-circle`), fixed HTML/SVG auto-preview detection on escaped `&lt;html`/`&lt;svg` code blocks, upgraded `BOOT_SESSION_TOKEN` & `WORKBENCH_TOKEN` checks to constant-time `secrets.compare_digest()`, exposed `coded_projects/` in Explorer + Web & `manager.py` `.ZIP` backups, and added `vault.coder.*` + `vault.toggles()` to the isolated subprocess RPC shim.

#### Included from `v7.5 — Lamppost`
* **🌐 Sandboxed Live Proxy Mini-Browser + Smart Omnibox (`fieldkit/web_explorer.py`, `fieldkit/ui/search.js`):** Added SSRF-guarded `GET /api/web_search/proxy?url=...` so Live mode loads real sites like DuckDuckGo, Wikipedia, and docs without `X-Frame-Options` `refused to connect` errors while running inside an opaque-origin sandbox (`sandbox="allow-scripts allow-forms"`, zero AVS API access). Typing a query in the URL bar auto-triggers multi-engine search.
* **🔑 Auto-Recovering `X-Fieldkit-Token` (`GET /api/auth/token`, `ui_studio.html`):** Open Studio windows now transparently refresh their security token if the backend restarts—preventing silent `403` failures across settings, explorer, and OTA routes.
* **🖥️ Auto-Wide Search / Explorer / Telegram + Zero Topbar Clipping (`fieldkit/ui/composer.js`, `fieldkit/ui/studio.css`):** Auto-hides the right Control Sidebar outside Chat (+330px space), preserves the crisp 16px SVG toggle button, eliminates clipped top-bar pills, tidies the Search engine/type bar, restores the Cloud preview Download button after Source Chip previews, and adds **🩺 1-Click Live System Health Diagnostics** (`GET /api/diagnostics/health_check`).

#### Included from `v7.4 — Lamppost`
* **🗺️ OpenStreetMap 403 Blocked Tiles Fixed Permanently (`fieldkit/security.py`, `assistant_server.py`, `ui_studio.html`):** Switched `Referrer-Policy` from `no-referrer` to `strict-origin-when-cross-origin`, added OSM-compliant cached local tile proxy `GET /api/map_tile/{z}/{x}/{y}.png` (proper `User-Agent`, 7-day `stock_vault/tile_cache/` disk cache), and wired automatic Leaflet fallback so map pin-drop works across Portable Chromium, Firefox, and Brave shields.
* **⚙️ FastAPI Route Signature Hardening (9 Routes Fixed + Permanent Smoke Guard):** Replaced all `request: Request = None` and untyped `payload: dict = None` route signatures across OTA, Cloud Explorer, Media Downloader, and Portable Chromium endpoints with canonical `request: Request` and `Optional[dict] = Body(default=None)` (plus internal helpers), eliminating Pydantic/FastAPI 422 traps permanently.
* **🔒 Explorer LAN Isolation, Daemon Stability & Modal UI Polish:** Added `is_local_client` guards to all Cloud Explorer mutating routes (`mkdir`/`rename`/`delete`/`upload`/`to_lore`), closed parent `server.log` handle in `manager.py` after spawning the detached daemon, protected `.temp_cache` from cleanup while the daemon is live, fixed squished Settings modal header/tabs wrapping, synced modal live heartbeat, and enabled instant chat-bubble avatar refresh.

#### Included from `v7.3 — Lamppost`
* **🖥️ Standalone Portable Chromium Client + Zero-Console Detached Daemon (`fieldkit/platform_bridge.py`, `manager.py`, `Launch.bat`):** Keep Firefox (or any browser) untouched! Auto-downloads official Google **Chrome for Testing** into `stock_vault/chromium/` for a chromeless standalone desktop window (or open in your default browser tab anytime). Server runs as a **detached background daemon** (`stock_vault/server.pid` + `server.log`) with zero lingering CMD window on Windows (`pythonw.exe`) and instant window reopen on relaunch, plus Steam-style pre-launch eternal self-updating.
* **💾 Computer-Wide Cross-Platform Multimedia Explorer (`fieldkit/cloud_files.py`, `fieldkit/ui/cloud.js`):** Browse Windows drives (`C:\`, `D:\`), macOS `/Volumes`, and Linux/Unix `/mnt` & `/media` right inside Studio (localhost-private by default) with media filter pills (**Images / Video / Audio / Docs**) and 1-click **👤 Set as Avatar**, **🌄 Set as Wallpaper**, **💬 Send to Chat**, and **📂 Open in File Explorer / Finder**.
* **🎬 Search Mini-Browser Multimedia Downloader & Grounded AI Overviews (`fieldkit/web_explorer.py`, `fieldkit/ui/search.js`):** Harvests images/video/audio from opened pages (`🎬 Media (N)` tray) and Image Search cards to save into `downloaded_media/` (included in Vault Cloud, DLNA & portable `.ZIP` exports/imports), send to Chat, or apply directly as Avatar/Wallpaper; AI Overviews now read top full pages in parallel.
* **🎛️ Full AI Prompt Self-Toggle Control (`vault.toggle`):** Tell your companion in plain English to switch speed presets, 4K/8K context, individual guardrails, live streaming vs. status updates, search engine, language, standalone app mode, background daemon, or DLNA/Cloud.

#### Included from `v7.2 — Lamppost`
* **🔄 Self-Updating Smart OTA (Bootstrapper Included):** Both **⚡ Smart Update** (`/update`) and **📦 Full Update Download** (`/update full`) now automatically update `Launch.bat`, `Launch.sh`, and `manager.py` alongside runtime files—protected by pre-flight Python AST/syntax verification, atomic swaps, and automatic `stock_vault/*.good` golden backups (opt-out checkbox available anytime).

#### Included from `v7.1 — Lamppost` Base
* **🏎️ Flagship Cockpit Chassis, Evergreen-Speed Hot Path & Guardrails Toggle Wall (`fieldkit/security.py`, `fieldkit/ui/studio.css`):** Sleek 48px single-row glass top bar with crisp 16px SVG iconography & floating Live Telemetry Popover (preserving 100% custom wallpaper/avatar/theme paintjob freedom); ultra-light zero-I/O `/heartbeat` polling during generation; O(1) token accumulation; VRAM-safe `4096` default context (`4K/8K/12K` selectable); **⚖️ Balanced (Default) / 🏎️ Evergreen Raw / 🛡️ Full Guardrails** speed presets + full **Guardrails Toggle Wall**; **Inline AI Source Chips** (web links, local files & Lore chunks) persisted under every reply; and zero-friction **Mainframe Security Hardening** (DNS-Rebinding `Host`/`Origin` guard, auto-injected per-boot `X-Fieldkit-Token`, and SSRF protection).
* **🔎 Multi-Engine Search (Google, DuckDuckGo, Bing, Yahoo, Brave, Wikipedia) & Safe Mini-Browser (`fieldkit/web_explorer.py`, `fieldkit/ui/search.js`):** Real SERP results with favicons, Web/News/Images/Videos tabs, optional SearXNG & Brave API slots, 1-click `ddgs` installer/upgrader, collapsible cited **AI Overview**, and a locked-down sandboxed mini-browser + Clean Interactive Reader.
* **🔄 GitHub Version Checker & Full Update Download (`fieldkit/updater.py`):** Read-only **`🔍 Check for Updates`** (`GET /api/ota/check`, `/checkupdate`, optional quiet startup check with `X-GitHub-Api-Version: 2026-03-10` & ETag `304` caching) comparing local vs. GitHub Releases, commits & file hashes, plus one-click **Smart Delta Update** and **📦 Full Update Download** (`POST /api/ota/full_download`, `/update full`, `manager.py` Update Center) that downloads the full GitHub archive, stages & verifies SHA-256 + Python AST syntax BEFORE touching live files, optionally updates the Bootstrapper (`Launch.bat`, `Launch.sh`, `manager.py`), and never touches user data.
* **🔍 Leo-Style Online Search Mode & Contained Mini-Browser (`fieldkit/web_explorer.py`, `fieldkit/ui/search.js`):** Live Web/News search with cited **AI Overview** (`[1]`, `[2]` source jump buttons), a contained small-scale browser letting you shuffle through pages (`◀ Prev` / `Next ▶`), follow links inside a clean reader (works even on `X-Frame-Options`-blocked sites) or raw iframe, attach pages straight to chat, or click **↗️ Default Browser**.
* **⚡ Status-First Replies, Prominent Stream Toggle, Telegram `/cancel` & Windows-Style Config Search:** Defaults to crisp `Thinking...` / `Generating response...` status cards instead of sluggish token crawling (with a prominent **📋 Status / 🌊 Stream** pill in both the Governor card and Composer), adds non-blocking mid-generation Telegram **`/cancel`** (with `"Press /cancel to stop generation."` & inline button), adds a **Windows-style Config Search Bar** across all Studio Settings tabs, and guarantees 100% custom data parity (`telegram_stickers.json`, `custom_skills.json`, `custom_tools/`, `vault_files/`, full-res `chat_media/`) in both Web & `manager.py` `.ZIP` exports/imports.
* **Modern Flagship UI (`fieldkit/ui/`):** Modular zero-build vanilla JS/CSS layer introducing a **Brave Leo-style floating glassmorphic composer** over your custom wallpaper, **`/` Quick Actions &amp; custom `/skills`** (`+ New`), unified **`📎`** media popover, inline multi-file thumbnail staging, full-window drag-and-drop &amp; `Ctrl+V` paste, collapsible desktop Studio Controls drawer, and interactive zero-manual walkthrough cards.
* **Lossless Full-Res Media &amp; Lightbox:** Untouched full-resolution chat &amp; generated images persisted in `/custom_assets/chat_media/` and SQLite across reloads, zoomable full-screen **Media Lightbox**, hi-DPI **`512×512`** Avatar &amp; **`1920×1080+`** Wallpaper croppers, plus **✨ Use Original** lossless bypass.
* **☁️ Vault Cloud &amp; 📺 Toggleable DLNA/UPnP (`fieldkit/cloud_files.py`, `fieldkit/dlna_server.py`):** Built-in Nextcloud-style LAN file server with Grid/List views, custom PC folder mounts, true **HTTP `206` Byte-Range** streaming for iOS Safari / Android Chrome / VLC, `.m3u` playlists, and a pure-Python **DLNA / UPnP Media Server** (`ssdp:alive` / `ssdp:byebye`) for **Roku Media Player &amp; VLC**—toggleable from UI, Telegram, `manager.py`, or directly by the AI (`vault.toggle("dlna_enabled", True/False)`).
* **✈️ Telegram Hub Overhaul:** Guided 3-step setup (`Test &amp; Connect` via `getMe`, 1-click `Detect My Chat ID`), separated **✈️ Telegram Read-Only Mirror** (+ **↗️ Fork to Web Chat**), **Argo-style compact paginated inline menu &amp; multi-thread chat switcher** (`editMessageText` in-place), 4-second context-aware `sendChatAction` animation heartbeat (`typing`, `upload_photo`, `upload_document`, `record_voice`), emotion-mapped **Telegram Stickers** (`getStickerSet` pack import, `/addsticker <mood>`, anti-spam cooldown), and inbound photo/document/lore drops.
* **🧰 Robust Filesystem, App Relocation &amp; Smarter Workbench (`fieldkit/fs_ops.py`, `fieldkit/introspect.py`):** Multi-threaded `robocopy`/`rsync` cross-drive copy/move, Recycle Bin trash, `relocate_app` with NTFS `mklink /J` junctions &amp; Windows PowerShell `.lnk` shortcut creator/rewriter, background job tracking, plus `vault.inspect()`, `vault.api_probe()`, and automatic nested signature/method hints on Workbench errors.
* **⚡ Evergreen-Speed Hot Path &amp; Cloud Lore Sync (`fieldkit/cloud_sync.py`):** Native FP16 KV decode (`flash_attn=False`, `kv_cache_q8=False` defaults + config auto-heal), ~2.2 KB lean Operator prompt, static KV prefix lock, post-turn background memory sync, Gear 1 Reflex fast-path, Nextcloud/WebDAV + Google Drive + 1-click URL pull into `/priority_pdfs`, searchable `⌨️ Commands` tab, and custom `release_emblem.svg`.

<details>
<summary><strong>🦋 v6.0 – v6.8 — Bluesky (Modular Runtime, Guardrails, AT Protocol &amp; i18n)</strong></summary>

* Split runtime into modular `fieldkit/` engines (`contracts`, `memory_graph`, `referee`, `tool_registry`, `bridges`, `turn_pipeline`, `model_polish`, `language_tools`, `manual_assets`).
* Added **Bluesky AT Protocol Bridge** (300-char post publishing &amp; optional mention auto-reply).
* Added **Background Memory Compactor &amp; 1-hop Keyword Mind-Map** (`AetherMemoryCompactor` with `active = 1` deduplication/superseding).
* Added **Guardrail Blender**, Lore Attribution Referee, and **Model-Agnostic Polisher** preserving Roleplay voice while keeping Assistant mode grounded.
* Added **Universal EN/ES Localization** (`locales/en.json`, `locales/es.json`), **Lore-Safe Offline Spellcheck** (`pyspellchecker` + `langid`), **Argos Translate** portable offline packs (`models/translate/`), and illustrated bilingual Visual Manual + 4-page vector PDF.
* Upgraded **User Profile Card** with OpenStreetMap/Leaflet pin-drop &amp; auto-cycling Pinned Facts rotator; removed deprecated `Manager.ps1` and `Windows_Defender_Patch.bat`.

</details>

<details>
<summary><strong>🌲 v5.0 – v5.6 — Evergreen (3-File Bootstrapper, SpecPulse &amp; Mobile/Telegram)</strong></summary>

* Introduced the permanent **3-File Bootstrapper** (`Launch.bat`, `Launch.sh`, `manager.py`) with auto-hydration, Stock Offline Vault, and SHA-256 GitHub OTA updates.
* Built **SpecPulse** 60-FPS PCB hardware telemetry monitor with true 64-bit Windows Registry VRAM detection and isolated CPU/RAM/Storage benchmark reactor.
* Added responsive mobile drawers (swipe-to-close + backdrop), integrated **Web Terminal &amp; 1-Click OTA Reload**, **Idle Sleep** automatic RAM/VRAM model unloading (`/unload`, `/wake`, `/sleep`), and native Telegram `/` slash commands + inline control panel.

</details>

<details>
<summary><strong>🏗️ v3.0 – v4.20 — Foundation &amp; Studio Core</strong></summary>

* Built **Two-Gear Adaptive Router** (Gear 1 Reflex vs. Gear 2 Deep), **Live Python Workbench (`vault.*`)** with killable subprocess isolation and Safe Auto vs. Full PC trust tiers, and hot-reload `custom_tools/` plugins.
* Added **Zero-Drop Smart API Waterfall** with rotating BYOK Key Rings, **OpenAI `/v1`** &amp; **MCP `/mcp`** servers, **Gemma 4** starter presets, **OSWorld** desktop agent, 5-tier zero-key web/news search, Spotify bridge, offline **Kokoro-ONNX TTS** &amp; **Whisper STT**, Anti-Ouroboros staged Self-Heal, official `fieldkit_logo.svg`, and 1-file portable `.ZIP` workspace migration.

</details>

---

<a id="transparency"></a>
## 🛡️ Privacy, Zero Telemetry, Anti-Remote-Hijack &amp; MIT "AS-IS" Disclaimer

**Fieldkit LLM is built to be 100% yours — hackable locally, locked down remotely, and auditable down to the last byte.**

* **Zero Telemetry Back Home (`GET /api/transparency`):** There are **zero** analytics, tracking pixels, crash reporters, license servers, or phone-home connections to the creator (`EnZeeeRu`) or anyone else. Flip **Offline Mode** ON to sever 100% of outbound traffic.
* **100% User-Owned Key Custody (`api_keys_vault.json`):** Every API key and service credential (Cloud LLMs, Spotify, Telegram, Bluesky, Brave, VirusTotal, WebDAV/GDrive, GitHub, MCP, Plugin Secrets) stays strictly on your device inside local `api_keys_vault.json` (excluded from default `.ZIP` exports) and is **never** shared with the author or any telemetry endpoint.
* **Anti-Remote-Hijack &amp; Strict User-Direction Security Protocol:**
  * **No Remote Hacking:** Protected by Host-header DNS-rebinding guards, per-boot `X-Fieldkit-Token` CSRF tokens on all privileged routes, symlink/Zip-Bomb guards, and secret-stripped environments for polyglot scripts.
  * **Aries Script Shield (`fieldkit/script_shield.py`):** Offline AST/Polyglot/Theme-CSS/Mode-Hijack/BiDi/Entropy scanning + cryptographic `manifest.json` official tool whitelisting + SHA-256 quarantine gate + strictly opt-in BYOK **VirusTotal API v3 hash-only lookup** (0 bytes of code uploaded) + portable **Malwarebytes Free** / ClamAV / custom AV handoff.
  * **User-Directed Agent Only:** Every action executed by the AI agent (including `full_pc` automation) occurs strictly by direction of its user.
> [!WARNING]
> **Unlocked Session, Power Cuts &amp; Portable USB Boundary:** Just like desktop password managers (Bitwarden / KeePass / 1Password), once Strongbox is unlocked, live working files (`api_keys_vault.json`, `memory_core.db`) remain accessible on your local machine until you lock or safely shut down. A sudden hard power cut, BSOD, or unplugging a USB drive bypasses safe-shutdown auto-sealing — **always click `🔒 Lock` before unplugging a USB drive or stepping away.**

> [!CAUTION]
> **Untrusted Networks, Plain LAN HTTP &amp; Telegram Transport Risk:** Plain `http://192.168.x.x:8000` LAN access is **unencrypted HTTP** intended strictly for trusted private home routers — **never** expose plain HTTP to public/untrusted Wi-Fi or the open internet without HTTPS (`deploy/nginx.conf.example`) or Tailscale. Telegram `/unlock` messages traverse Telegram's servers even though AVS immediately calls `deleteMessage`; always enable **2FA TOTP** for remote/Telegram unlock. **Upfront Notice:** You are explicitly warned of these boundaries before use — per the MIT License below, you assume 100% responsibility and the author accepts zero liability.

* **MIT License &amp; Absolute "AS-IS" Disclaimer:**
  > ```text
  > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED,
  > INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
  > PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE
  > FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
  > OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
  > DEALINGS IN THE SOFTWARE.
  > ```
  > Because Fieldkit LLM is open-source, hackable software capable of running local code, host automation (`full_pc`), and community mods, **you are 100% responsible for how you configure, modify, and direct it.** The author (`Enzeru / EnZeeeRu`) makes **no guarantees** and accepts **zero responsibility or liability** for misuse, mishandling, data loss, unintended actions, or third-party scripts/mods.

---


---

<a id="credits"></a>
## 🙏 Source-Owner Credits, Open-Source Attribution &amp; Goodwill Statement

Fieldkit LLM (`AVS / FieldOS / Windshield`) is built in **goodwill** for education, personal productivity, creative writing, and open-source exploration. Every external model, library, and public telemetry feed remains the property of its respective authors and maintainers:

| Category | Source Owners &amp; Projects | License / Terms |
| :--- | :--- | :--- |
| **Local AI Models &amp; Inference** | **Google DeepMind** ([Gemma 4](https://ai.google.dev/gemma)), **NVIDIA** ([Nemotron-3.5-Bolt-E4B](https://huggingface.co/nvidia)), **Georgi Gerganov &amp; contributors** ([`llama.cpp`](https://github.com/ggml-org/llama.cpp)), **Unsloth** &amp; **Bartowski** (community GGUF quantizations) | Apache-2.0 / OpenMDW-1.1 / MIT |
| **World Pulse Public OSINT Feeds** | **USGS** ([Earthquake Hazards Program](https://earthquake.usgs.gov/)), **CelesTrak** ([Dr. T.S. Kelso](https://celestrak.org/)), **adsb.fi** ([Open ADS-B](https://adsb.fi/)), **The GDELT Project 2.0** ([gdeltproject.org](https://www.gdeltproject.org/)), **Open-Meteo** ([open-meteo.com](https://open-meteo.com/)), **OpenStreetMap &amp; Leaflet** ([openstreetmap.org](https://www.openstreetmap.org/copyright)) | Public Domain / ODbL / CC BY 4.0 / BSD-2-Clause |
| **Open-Source OSINT Inspiration** | Community situational-awareness dashboards including *WorldView*, *World Monitor*, *ShadowBroker*, and *Crucix* (public global telemetry only — zero personal tracking or doxxing) | Respective Open-Source Licenses |
| **Explorer 2.0 File Hosting** | Gofile, Litterbox, Catbox, Pixeldrain, Filebin, BuzzHeavier, storage.to, tmpfiles.org, 1Fichier, AWS SigV4 S3 (Cloudflare R2 / Backblaze B2 / MinIO), and RFC 4918 WebDAV | Respective Provider APIs &amp; RFC Standards |
| **Core Python &amp; Web Stack** | Python Standard Library, FastAPI, Uvicorn, Pydantic, SQLite, Cryptography, ReportLab, PyMuPDF, Pillow | MIT / BSD / Apache-2.0 / Public Domain |

> **🐞 Found a Broken Script, API, Library, or Bug?**  
> Open **Settings → Diagnostics → Bug Reporter** inside Windshield to generate a 100% secret-scrubbed `FK-TKT-*` bundle and submit it via **📨 Send Report Now**, **🐙 Open GitHub Issue**, or **✉️ Email `enzeeeru@proton.me`** (forkers can swap this email in one line inside `fieldkit/project_meta.py`).

<a id="license"></a>
## 📜 License &amp; Attribution

* **Source Code &amp; [`AOCC.md`](AOCC.md) (*Any Owl Can Code* Modding Blueprint):** Licensed under the **[MIT License](LICENSE)** — free to fork, hack, remix, or feed into AI models to build custom tools and themes.
* **Branding, Artwork (`fieldkit_logo.svg`, `release_emblem.svg`), Stock Themes (`fieldkit/themes/`), Manual PDF &amp; Documentation:**  
  <a href="https://github.com/EnZeeeRu/fieldkit-llm">FieldkitLLM</a> © 2026 by <a href="https://github.com/EnZeeeRu/fieldkit-llm">The FieldkitLLM Project</a> is licensed under <a href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0 International</a><img src="https://mirrors.creativecommons.org/presskit/icons/cc.svg" alt="CC" style="max-width: 1em;max-height:1em;margin-left: .2em;"><img src="https://mirrors.creativecommons.org/presskit/icons/by.svg" alt="BY" style="max-width: 1em;max-height:1em;margin-left: .2em;">
  > **Making a Video, Reel, or Showcase?** You are welcome to feature Fieldkit LLM, its UI, logos, and themes! Copy-paste plain-text credit:  
  > `FieldkitLLM © 2026 by The FieldkitLLM Project is licensed under Creative Commons Attribution 4.0 International. To view a copy of this license, visit https://creativecommons.org/licenses/by/4.0/`
* **Third-Party Packages &amp; Models:** All Python libraries, APIs, and downloaded `.gguf` weights remain the property of their respective authors and license holders.

<div align="center">
  <sub><strong>The FieldkitLLM Project</strong> · Creator &amp; Current Maintainer: <strong>Enzeru (AKA EnZeeeRu)</strong> · Independently built in Argentina. Fieldkit LLM is an independent open-source project and is not affiliated with or endorsed by Google LLC.</sub>
</div>
