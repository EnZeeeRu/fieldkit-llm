# Fieldkit LLM — 1-Page Dev-Chat Starter Card (`v11.2.4 Granite`)

Paste this file at the start of any new LLM engineering chat instead of dumping huge monolithic files.

## 1. Current State & Architecture Map
* **Runtime:** `v11.2.4 (Granite)` · `FieldOS v1.2.0` · `Windshield v1.1.0` · `SpecPulse v2.0.0` · `MYOF v2.9.0` · Single source of truth: `fieldkit/project_meta.py`
* **3 Core Pillars:** **FieldOS** (`fieldkit/kernel.py`, `fieldkit/policy.py`, `fieldkit/toolbox.py`, `fieldkit/workbench.py`, `fieldkit/inference_boost.py`) · **Windshield** (`ui_studio.html`, `fieldkit/ui/*.js` incl. `icons.js`, `fieldkit/theme_kit.py`) · **SpecPulse** (`fieldkit/hardware_monitor.py`, `fieldkit/specpulse_ui.py`, `fieldkit/vram_guard.py`)
* **5 Optional Cartridges (`CARTRIDGES` in `fieldkit/project_meta.py`):** `persona_core`, `crate_shelf`, `world_eye`, `media_kiln` (`v0.3.4`), `bridge_rack`
* **Routers & Routes:** `16` modular FastAPI routers (`13` core in `fieldkit/routers/__init__.py` + `3` modular/cartridge routers mounted in `assistant_server.py`), `354` total routes, `84` RPC contracts, `0` import cycles.
* **Diagnostic Boot:** `Launch.bat --safe` / `Launch.sh --safe` (sets `FIELDKIT_SAFE_MODE=1` — disables `custom_tools/` and optional cartridges).

## 2. Frozen Fork-Safe Surfaces (Append-Only — Never Break MYOF!)
* **Byte-Identical MYOF Core Files:** `fieldkit/routers/__init__.py`, `fieldkit/power10_guard.py`, `fieldkit/model_gallery.py`, `fieldkit/wmw_socket.py` MUST stay byte-identical to `MYOF/fieldkit/*`.
* **Public Contracts:** `fieldkit/wmw_socket.py` (`CANONICAL_ENDPOINTS`, 26 routes), `/api/wmw/plug`, `fieldkit/schemas/openapi_contract.json`, `fieldkit/schemas/rpc_contracts.json`. Never delete/rename stock routes; forward via `fieldkit/legacy_compat.py` with RFC 9745/8594 `Deprecation` + `Sunset` headers.
* **User-Owned Extension Folders:** `custom_tools/`, `custom_themes/`, `custom_modes/`, `custom_ui/`, `custom_locales/`, `custom_wiki/`, `presets/`, `tag_lists/`. Never clobber on OTA or `.avspack.zip` install (always `.bak` snapshot).
* **Bootstrapper Guardrails:** `manager.py` = 100% stdlib, BMP-only (`<= U+FFFF`), integer Tk fonts; `Launch.bat` = strict CRLF 7-bit ASCII; `Launch.sh` = strict LF (`bash -n`); zero `shell=True`.

## 3. Rules of Engagement for Dev Chats
1. **1 Ticket = 1 Scope.** Never bundle unrelated refactors with bugfixes.
2. **Never patch blind.** Inspect exact source lines before editing; do not add new inline routes to `assistant_server.py` (use `fieldkit/routers/`).
3. **Zero silent `except Exception: pass` on critical paths.** Route handled errors through `_swallow(exc, where)` / `fieldkit.error_hub.swallow()`.
4. **Recompute `manifest.json`** after every tracked file change (zero hidden dotfiles in `manifest.json`).

## 4. One-Command Verification & Release Gate
```bash
python scripts/release_check.py            # Runs all gates (smoke, wiring, OpenAPI, MYOF, dirty-upgrade, Power-of-10)
python scripts/release_check.py --pack dist/AVS_release.zip  # Aborts if ANY gate fails
```
