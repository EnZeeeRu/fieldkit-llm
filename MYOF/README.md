# MYOF — Make Your Own Fork (`Hello-WMW · Fork Factory Mini-Mainframe v2.9.0`)

**Browse the complete, self-contained 47-file fork factory right here — or download it pre-packed from [`releases/tag/MYOF`](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/MYOF) (`Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`).**

**"Where's My Windshield?" (`Hello-WMW`)** is a clean, barebones inline-SVG steering-wheel shell plugged directly into the **FieldOS Industrial WMW Socket (`v1.0.0`)** — zero visual bloat, zero external CDNs, yet wired to local GGUF inference, 27-model Hugging Face downloads, BYOK API streaming, FieldOS `v1.2.0` tools, SpecPulse `v2.0.0`, World Eye `v2.0.0`, and your own self-updating GitHub fork bootstrapper.

## 3-Step Fork Factory (Works for Beginners & Local 4B–14B Coders)

```bash
python scripts/myof_wizard.py          # 1. Stamp studio name, GitHub repo, shell & accent color (60 sec)
python scripts/verify_my_fork.py       # 2. Run 6-Gate "Fork Dyno" self-checker (AST, shell, tools, live HTTP)
python scripts/pack_bootstrapper.py    # 3. Pack dist/<SHORT>_Bootstrapper.zip for your GitHub Releases!
```

## Launch Modes
* **Launch `Hello-WMW` Studio:** Double-click `Launch.bat` (Windows) or run `chmod +x Launch.sh && ./Launch.sh` (macOS/Linux).
* **Tick Which Modules to Include / Download / Strip:** `python myof_manager.py --modules` (GUI checkbox window + automatic CLI fallback on headless hosts!)
* **Enable Local Offline `.gguf` Models:** `python myof_manager.py --install-gguf`
* **Standalone Hardware Monitor:** `python myof_manager.py --specpulse-only` (`/specpulse`)
* **Standalone OSINT & Aviation Radar:** `python myof_manager.py --worldeye-only` (`/worldeye`)
* **Upgrade to Full AVS + Windshield Later (Fork-Safe):** `python myof_manager.py --hydrate-avs`
* **Self-Update From Your Own GitHub Fork:** `python myof_manager.py --update-fork`


## Pick What to Fork: 3 Core Pillars (+ Optional Standalone Plugins)

`MYOF/` (`Hello-WMW` Mini-Mainframe `v2.9.0`) bundles and wires **all 3 core pillars** plus **World Eye** so you can fork the full mini-mainframe OR lift just the pillar you want under the **MIT License**:

| Pillar | Role | Exact Files to Lift | How Any Runtime / App Invokes It |
| :--- | :--- | :--- | :--- |
| 🔵 **1. FieldOS (`v1.2.0`)** | Backend Agent OS, Kernel, Toolbox, Policy & Explorer | `avs/kernel.py`, `avs/toolbox.py`, `avs/policy.py`, `avs/contracts.py`, `avs/security.py`, `avs/cloud_files.py`, `avs/platform_bridge.py` | Call `POST /chat_stream`, `POST /v1/chat/completions`, or `kernel.build_live_toolbox(backend)` in Python. |
| 🟠 **2. Windshield (`v1.1.0`)** | Zero-CDN SVG Cockpit, Theme Engine 2.0, Custom Modes & Mods | `avs/wmw_socket.py`, `avs/theme_kit.py`, `avs/mode_kit.py`, `custom_themes/`, `custom_modes/`, `custom_ui/hello_wmw/` (or root `ui_studio.html` + `avs/ui/*`) | Have **your own runtime** (Python/Node/Go/Rust) serve the UI and implement `GET /api/wmw/plug`, `/status`, `/api/auth/token`, `/chat_stream`, `/api/themes`, `/api/modes`. |
| 🟢 **3. SpecPulse (`v2.0.0`)** | **Ultimate PC Safeguard (PC Ward)** + Live Hardware Monitor | `avs/hardware_monitor.py`, `avs/vram_guard.py`, `avs/specpulse_ui.py`, `avs/routers/specpulse_routes.py` | Run `python -m avs.specpulse_ui --port 8090 --open` OR call `GET /api/specpulse/ward` / `specpulse_ui.check_pc_ward()` to hard-block OOM & disk overflows! |
| **`PersonaCore` Cartridge** | Custom Modes, **Ruffle** Roleplay Vibe & Memory Graph | `avs/persona_core.py`, `avs/mode_kit.py`, `avs/vibe_state.py`, `avs/memory_graph.py`, `custom_modes/` | Toggle `CARTRIDGES['persona_core']` in `avs/project_meta.py` (or delete cleanly — zero errors!). |
| **`CrateShelf` Cartridge** | Modular File Explorer & Vault Cloud Roots | `avs/cloud_files.py`, `avs/platform_bridge.py` | Toggle `CARTRIDGES['crate_shelf']` in `avs/project_meta.py` (Hello-WMW auto-hides the button!). |
| **`World Eye` Cartridge** | Offline 3D Vector Earth & Keyless Aviation/OSINT Radar | `avs/world_feeds.py`, `avs/world_eye_ui.py` | Run `python -m avs.world_eye_ui --port 8091 --open` or toggle `CARTRIDGES['world_eye'] = False`. |
| **Full-AVS Cartridges** | **`MediaKiln`** (Vulkan Image/Tag Forger/Music/Voice) & **`BridgeRack`** (MCP/Telegram/Bluesky) | Hydrate selectively via `python myof_manager.py --modules` or `--hydrate-avs` | Optional heavy integrations kept cleanly out of the lean Mini-Mainframe until selected. |

Exact step-by-step code recipes for wiring a custom runtime to **Windshield**, **FieldOS**, or **SpecPulse** are in **[`MYOF_MANUAL.md`](../MYOF_MANUAL.md)**!

## Guides
* **[`AGENTS.md`](AGENTS.md)** — Compact operating contract for AI coding assistants & local coder models.
* **[`MYOF_MANUAL.md`](../MYOF_MANUAL.md)** — Full zero-to-hero GitHub repo & forking walkthrough, Industrial Plug pins, and copy-paste AI Co-Pilot prompts.
* **[`README.md`](../README.md)** — Main Fieldkit LLM `v11.2.0 — Granite` flagship home ([Permanent Bootstrapper Release](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/Bootstrapper)).
