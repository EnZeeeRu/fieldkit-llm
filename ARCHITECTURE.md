# Architecture — Fieldkit LLM (`v11.2.4 — Granite`)

Fieldkit LLM is organized into **3 Independent Forkable Core Pillars** (**🔵 FieldOS** backend · **🟠 Windshield** frontend/themes/mods · **🟢 SpecPulse** hardware telemetry & **PC Ward** safeguard) plus **5 Optional Plug-In Cartridges** (**`PersonaCore`** · **`CrateShelf`** · **`World Eye`** · **`MediaKiln`** · **`BridgeRack`**), built on a **5-color signal architecture** governed by NASA/JPL **Power-of-10** safety checks (`avs/power10_guard.py`) and [`FIELDKIT_LLM_MANIFESTO.md`](FIELDKIT_LLM_MANIFESTO.md) so humans, fork maintainers, and compact 4B–14B local coder models can reason about and extend every layer without friction:

```text
+-----------------------------------------------------------------------+
| 🟠 WINDSHIELD v1.1.0 (Official WMW — "Where's My Windshield?")         |
|    Zero-CDN Inline SVG UI · 2000s Encarta Manual · Theme Engine 2.0   |
|    ui_studio.html · avs/ui/* (20 modules incl. icons.js) · custom_ui/ |
+-----------------------------------------------------------------------+
                  |  FieldOS Industrial WMW Socket v1.0.0 (/api/wmw/plug)
                  v
+-----------------------------------------------------------------------+
| 🔵 FieldOS v1.2.0 (Agent OS Kernel, Polyglot Workbench & Policy)      |
|    avs/kernel.py · avs/policy.py · avs/toolbox.py · avs/workbench.py  |
|    avs/inference_boost.py (Lazy-GBNF) · avs/llama_sidecar.py · 45/45  |
+-----------------------------------------------------------------------+
                  |  16 Modular FastAPI Routers (354 Routes · 0 Cycles)
                  v
+-----------------------------------+-----------------------------------+
| 🟢 SPECPULSE v2.0.0 (Standalone)  | 🟢 WORLD EYE v2.0.0 (Standalone)  |
|    Living SVG Hardware Monitor    |    3D Vector Earth + UTC Solar    |
|    PC Ward OOM & MoE Safeguard    |    adsb.fi v3 + Flight Enrichment |
|    python -m avs.specpulse_ui     |    NASA EONET + python -m world_eye
+-----------------------------------+-----------------------------------+
                  |  Mounted on Portable Host + 🔴 Strongbox / Power-of-10
                  v
+-----------------------------------------------------------------------+
| 🟣 AVS RUNTIME v11.2.4 GRANITE (Portable Engine Board & MYOF v2.9.0)  |
|    Launch.bat · Launch.sh · manager.py · assistant_server.py          |
|    avs/project_meta.py · avs/wmw_socket.py · avs/power10_guard.py     |
|    MYOF/ (Hello-WMW · Fork Wizard · Fork Dyno · Sample Bootstrapper)  |
+-----------------------------------------------------------------------+
```

---

## 1. Plain-English Module Map (`avs/` & `MYOF/`)

| Signal | Module | Responsibility |
| :---: | :--- | :--- |
| 🟣 | `avs/project_meta.py` | **1-File Fork Identity & 6 Independent Versions:** `AVS_RUNTIME_VERSION (11.2.4 Granite)`, `ARVOS_VERSION (1.2.0)`, `WINDSHIELD_VERSION (1.1.0)`, `SPECPULSE_VERSION (2.0.0)`, `WORLD_EYE_VERSION (2.0.0)`, `WMW_SOCKET_VERSION (1.0.0)`. |
| 🟣 | `avs/wmw_socket.py` | **FieldOS Industrial WMW Socket (`v1.0.0`):** Standardized `GET /api/wmw/plug` capability, endpoint, NDJSON stream, CSS Theme Token & GitHub fork contract shared identically by Full AVS and MYOF Mini-Runtime. |
| 🔴 | `avs/power10_guard.py` | **NASA/JPL Power-of-10 Static Safety Auditor:** Enforces zero direct recursion, fixed loop bounds, concise functions, zero `eval`/`exec`/`shell=True`, and zero bare `except:` across all modular Granite files. |
| 🔵 | `avs/kernel.py`, `avs/workbench.py` & `avs/inference_boost.py` | **FieldOS Kernel (`v1.2.0`), Polyglot Workbench & Lazy-GBNF:** ~250-token KV-safe Dashboard, 7 shallow branches (`45/45` parity across `_LiveInProcessVault`, subprocess `vault.py` shim with REPL auto-print, and MYOF), polyglot execution (`Python`, `Node/JS/TS` via `vault.mjs`, `Bash`, `PowerShell`, `Ruby`, `PHP`, `Lua`, `Perl`), and 3-dialect Lazy-GBNF tool calling. |
| 🔴 | `avs/policy.py`, `avs/strongbox.py` & `avs/file_undo.py` | **Deterministic Policy Engine, Strongbox & Undo Timeline:** Path jail, `/api/source_preview` secret/boundary isolation, SSRF/CSRF guards, $S_1 \circ S_2$ taint tracker, pure-Python ISO/IEC 18004 QR 2FA, and 1-click file rollback snapshots. |
| 🔵 | `avs/model_gallery.py`, `avs/model_polish.py` & `avs/llama_sidecar.py` | **Hugging Face Everything Box & Inference Engine:** `27` curated LLMs across `6` open-source ecosystems + `.safetensors`/LoRA Image Gen + `7` local Music/Audio engines, code/math-safe output polishing, and optional native `llama-server` disk KV prompt slot caching. |
| 🟢 | `avs/hardware_monitor.py`, `avs/vram_guard.py` & `avs/specpulse_ui.py` | **SpecPulse (`v2.0.0` + PC Ward):** Living SVG hardware telemetry, Vulkan diagnostics, pure-Python GGUF v2/v3 MoE parser, and **PC Ward** (`GET/POST /api/specpulse/ward`, `check_pc_ward()`) hard-blocking OOM freezes, split-GGUF traps, `mmproj` overflows, and 0-byte disks; runnable 100% standalone (`python -m avs.specpulse_ui`). |
| 🟢 | `avs/world_feeds.py` & `avs/world_eye_ui.py` | **World Eye (`v2.0.0`):** Offline 3D Vector Earth with UTC solar day/night terminator, opt-in lazy 2D Leaflet map, `adsb.fi v3` flights + keyless on-click enrichment (`adsbdb` + `hexdb`), military radar (`/v2/mil`), NASA EONET v3 hazards, global search, and standalone server (`python -m avs.world_eye_ui`). |
| 🟠 | `avs/theme_kit.py`, `avs/ui/icons.js` & `avs/manual_assets.py` | **Windshield (`v1.1.0`), Theme Engine 2.0 & Encarta Encyclopedia:** Zero-CDN inline SVG sprite (`avs/ui/icons.js`), `13` stock skins (default `Fieldkit Slate`) + Window Shapes + OWASP SVG sanitizer; `16`-chapter EN/ES interactive 5-color Encyclopedia with clickable schematic, AI Co-Pilot build recipes & synchronized PDF. |
| 🟣 | `avs/routers/` (`16` Modular Routers) | `13` core routers (`strongbox_routes`, `mcp_routes`, `workspace_routes`, `vram_routes`, `tree_routes`, `jobs_routes`, `error_ticket_routes`, `file_hosts`, `world_routes`, `specpulse_routes`, `explorer_routes`, `theme_routes`, `plugin_routes`) + `3` modular/cartridge routers (`media_kiln_routes`, `lang_skills_routes`, `inference_routes`). |
| 🟣 | `MYOF/` & `MYOF_MANUAL.md` | **MYOF Fork Factory (`v2.9.0`):** Self-contained 47-file `Hello-WMW` starter + `bootstrapper_sample/` + `myof_wizard.py` + `verify_my_fork.py` ("Fork Dyno") + `pack_bootstrapper.py` + `build_manifest.py` + `MYOF/AGENTS.md` + `scripts/myof_init.py`. |

---

## 2. Contract & Verification Gates

- **RPC & OpenAPI Contracts:** `avs/schemas/rpc_contracts.json` (single source of truth for **84** `/workbench/rpc` methods, **22** error codes, and **122** built-in tools) + `avs/schemas/openapi_contract.json` (**354** locked append-only routes).
- **Permanent Backend Wiring & Power-of-10 Gate:** `scripts/release_check.py` & `tests/test_backend_wiring.py` (auto-run inside `tests/smoke.py`) guarantee **0** import cycles across all `74` `avs/` modules, **0** unguarded 3rd-party imports, **0** duplicate routes across `354` endpoints, **100%** `ctx` wiring across `16` routers, **45/45** 3-way FieldOS parity, **100%** `manager.py` ↔ `avs/updater.py` OTA allowlist parity, **0** `MYOF/avs/*` drift, zero eager CDN/Google favicon leaks, and full Power-of-10 static compliance.
- **Dotfile-Free Manifest:** `manifest.json` tracks SHA-256 checksums for every managed runtime file (`0` hidden dotfiles, `MYOF/*` excluded) plus synchronized `modules` versions.
