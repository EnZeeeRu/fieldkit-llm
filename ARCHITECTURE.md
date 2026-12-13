# Architecture — AetherVault Studio (`v11.0.5 — Granite`)

AetherVault Studio is organized into **3 Independent Forkable Core Pillars** (**🔵 ArVOS** backend · **🟠 Windshield** frontend/themes/mods · **🟢 SpecPulse** hardware telemetry & **PC Ward** safeguard) plus **5 Optional Plug-In Cartridges** (**🎭 `PersonaCore`** · **📂 `CrateShelf`** · **🌍 `World Eye`** · **🎨 `MediaKiln`** · **🔌 `BridgeRack`**), built on a **5-color signal architecture** governed by NASA/JPL **Power-of-10** safety checks (`avs/power10_guard.py`) so humans, fork maintainers, and compact 4B–14B local coder models can reason about and extend every layer without friction:

```text
+-----------------------------------------------------------------------+
| 🟠 WINDSHIELD v1.0.0 (Official WMW — "Where's My Windshield?")         |
|    Sleeper-Build Minimal UI · 2000s Encarta Manual · Theme Engine 2.0 |
|    ui_studio.html · avs/ui/* · custom_ui/<shell>/ (arvos_client.js)   |
+-----------------------------------------------------------------------+
                  |  🔌 ArVOS Industrial WMW Socket v1.0.0 (/api/wmw/plug)
                  v
+-----------------------------------------------------------------------+
| 🔵 ArVOS v1.1.0 (Agent OS Kernel & Policy Stage)                      |
|    avs/kernel.py · avs/policy.py · avs/toolbox.py · avs/workbench.py  |
|    avs/model_gallery.py · avs/model_polish.py · 45/45 3-Way Parity    |
+-----------------------------------------------------------------------+
                  |  13 Modular FastAPI Routers (312 Routes · 0 Cycles)
                  v
+-----------------------------------+-----------------------------------+
| 🟢 SPECPULSE v2.0.0 (Standalone)  | 🟢 WORLD EYE v2.0.0 (Standalone)  |
|    Living SVG Hardware Monitor    |    3D Vector Earth + UTC Solar    |
|    python -m avs.specpulse_ui     |    adsb.fi v3 + Flight Enrichment |
|    avs/routers/specpulse_routes   |    NASA EONET + python -m world_eye
+-----------------------------------+-----------------------------------+
                  |  Mounted on Portable Host + 🔴 Strongbox / Power-of-10
                  v
+-----------------------------------------------------------------------+
| 🟣 AVS RUNTIME v11.0.5 GRANITE (Portable Engine Board & MYOF Factory) |
|    Launch.bat · Launch.sh · manager.py · assistant_server.py          |
|    avs/project_meta.py · avs/wmw_socket.py · avs/power10_guard.py     |
|    MYOF/ (Hello-WMW · Fork Wizard · Fork Dyno · Sample Bootstrapper)  |
+-----------------------------------------------------------------------+
```

---

## 1. Plain-English Module Map (`avs/` & `MYOF/`)

| Signal | Module | Responsibility |
| :---: | :--- | :--- |
| 🟣 | `avs/project_meta.py` | **1-File Fork Identity & 6 Independent Versions:** `AVS_RUNTIME_VERSION (11.0.5 Granite)`, `ARVOS_VERSION (1.1.0)`, `WINDSHIELD_VERSION (1.0.0)`, `SPECPULSE_VERSION (2.0.0)`, `WORLD_EYE_VERSION (2.0.0)`, `WMW_SOCKET_VERSION (1.0.0)`. |
| 🟣 | `avs/wmw_socket.py` | **ArVOS Industrial WMW Socket (`v1.0.0`):** Standardized `GET /api/wmw/plug` capability, endpoint, NDJSON stream, CSS Theme Token & GitHub fork contract shared identically by Full AVS and MYOF Mini-Runtime. |
| 🔴 | `avs/power10_guard.py` | **NASA/JPL Power-of-10 Static Safety Auditor:** Enforces zero direct recursion, fixed loop bounds, concise functions, zero `eval`/`exec`/`shell=True`, and zero bare `except:` across all new/modular Granite files. |
| 🔵 | `avs/kernel.py` & `avs/workbench.py` | **ArVOS Kernel (`v1.1.0`) & 3-Way Parity:** ~250-token KV-safe Dashboard, 7 shallow branches (`45/45` parity across `_LiveInProcessVault`, subprocess `vault.py` shim, and MYOF), progressive `toolbox.help()`, and `toolbox.help('bopit')`. |
| 🔴 | `avs/policy.py` & `avs/strongbox.py` | **Deterministic Policy Engine & AES-256-GCM Strongbox:** Path jail, SSRF/CSRF guards, $S_1 \circ S_2$ taint tracker, pure-Python ISO/IEC 18004 QR 2FA, and pre-login `/api/wmw/plug` open access. |
| 🔵 | `avs/model_gallery.py` & `avs/model_polish.py` | **Hugging Face Everything Box:** `27` curated LLMs across `6` open-source ecosystems + live HF search + single-file `.safetensors`/LoRA Image Gen + `7` local Music/Audio engines. |
| 🟢 | `avs/hardware_monitor.py`, `avs/vram_guard.py` & `avs/specpulse_ui.py` | **SpecPulse (`v2.0.0` + PC Ward):** The ultimate PC safeguard & hardware monitor — living SVG telemetry, Vulkan diagnostics, and **PC Ward** (`GET/POST /api/specpulse/ward`, `check_pc_ward()`) hard-blocking OOM freezes, split-GGUF traps, `mmproj` overflows, and 0-byte disks; runnable 100% standalone (`python -m avs.specpulse_ui`). |
| 🟢 | `avs/world_feeds.py` & `avs/world_eye_ui.py` | **World Eye (`v2.0.0`):** 3D Vector Earth with UTC solar day/night terminator, `adsb.fi v3` flights + keyless on-click enrichment (`adsbdb` + `hexdb`), military radar (`/v2/mil`), NASA EONET v3 hazards, global search, and standalone server (`python -m avs.world_eye_ui`). |
| 🟠 | `avs/theme_kit.py` & `avs/manual_assets.py` | **Theme Engine 2.0 & 2000s Encarta Encyclopedia:** `12` stock skins + Window Shapes + OWASP SVG sanitizer; `16`-chapter EN/ES interactive 5-color Encyclopedia with clickable schematic, AI Co-Pilot build recipes & synchronized PDF. |
| 🟣 | `avs/routers/` (`13` Modular Routers) | `strongbox_routes`, `mcp_routes`, `workspace_routes`, `vram_routes`, `tree_routes`, `jobs_routes`, `error_ticket_routes`, `file_hosts`, `world_routes`, `specpulse_routes`, **`explorer_routes`**, **`theme_routes`**, **`plugin_routes`**. |
| 🟣 | `MYOF/` & `MYOF_MANUAL.md` | **MYOF Fork Factory (`v2.5.1`):** Self-contained 35-file `Hello-WMW` starter + `bootstrapper_sample/` + `myof_wizard.py` + `verify_my_fork.py` ("Fork Dyno") + `pack_bootstrapper.py` + `build_manifest.py` + `MYOF/AGENTS.md`. |

---

## 2. Contract & Verification Gates

- **RPC Contracts:** `avs/schemas/rpc_contracts.json` — single source of truth for **82** `/workbench/rpc` methods, **22** error codes, and **120** built-in tools.
- **Permanent Backend Wiring & Power-of-10 Gate:** `tests/test_backend_wiring.py` (auto-run inside `tests/smoke.py`) guarantees **0** import cycles across all `74` `avs/` modules, **0** unguarded 3rd-party imports, **0** duplicate routes across `308` endpoints, **100%** `ctx` wiring across `13` routers, **45/45** 3-way ArVOS parity, **100%** `manager.py` ↔ `avs/updater.py` OTA allowlist parity, **0** `MYOF/avs/*` drift, and **9/9** Power-of-10 static compliance.
- **Dotfile-Free Manifest:** `manifest.json` tracks SHA-256 checksums for every managed runtime file (`0` hidden dotfiles, `MYOF/*` excluded) plus independent `modules` versions.
