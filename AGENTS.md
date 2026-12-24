# AGENTS.md — Progressive Operating Contract (`v11.2.4 — Granite`)

Compact, high-signal guide for AI coding agents and local 4B–14B coder models working on Fieldkit LLM (`AVS`). Read ONLY the deeper doc you need for the active task (see [`llms.txt`](llms.txt) and [`FIELDKIT_LLM_MANIFESTO.md`](FIELDKIT_LLM_MANIFESTO.md)).

---

## 1. 5-Color Signal Map (Read Only What Your Task Touches)

| Signal | Layer | Key Paths | Deep Reference |
| :--- | :--- | :--- | :--- |
| 🟣 **Violet** | **AVS Runtime & Forking** | `Launch.*`, `manager.py`, `fieldkit/project_meta.py`, `manifest.json`, `MYOF/` | [`MYOF_MANUAL.md`](MYOF_MANUAL.md) |
| 🔵 **Cyan** | **FieldOS Kernel & Tools** | `fieldkit/kernel.py`, `fieldkit/toolbox.py`, `fieldkit/workbench.py`, `fieldkit/inference_boost.py`, `custom_tools/` | [`AOCC.md`](AOCC.md) |
| 🟠 **Amber** | **Windshield / WMW UI** | `ui_studio.html`, `fieldkit/ui/*` (incl. `icons.js`), `fieldkit/theme_kit.py`, `custom_ui/`, `custom_themes/` | [`ARCHITECTURE.md`](ARCHITECTURE.md) |
| 🟢 **Emerald** | **SpecPulse (PC Ward) & World Eye** | `fieldkit/hardware_monitor.py`, `fieldkit/specpulse_ui.py`, `fieldkit/world_feeds.py`, `fieldkit/world_eye_ui.py` | [`ARCHITECTURE.md`](ARCHITECTURE.md) |
| 🔴 **Rose** | **Security & Power-of-10** | `fieldkit/policy.py`, `fieldkit/strongbox.py`, `fieldkit/power10_guard.py`, `fieldkit/wmw_socket.py` | [`SECURITY.md`](SECURITY.md) |

---

## 2. Hard Invariants (Never Violate)

1. **Zero-Cycle Modular DAG:** New backend code goes in `fieldkit/` or `fieldkit/routers/` (16 routers total: 13 core + 3 modular/cartridge). All imports must flow downward (`0` cycles).
2. **NASA/JPL Power-of-10 (`fieldkit/power10_guard.py`):** In modular files: zero direct recursion, zero unbounded `while True:` loops, functions `<= 70` lines, zero `eval()`/`exec()`/`shell=True`, zero bare `except:`.
3. **100% Stdlib Core & Zero-CDN Offline Purity:** Guard optional third-party imports (`fastapi`, `requests`, `llama_cpp`, `cryptography`) with `try/except ImportError`. Never load external CDNs or third-party trackers on page boot.
4. **1-File Fork Identity:** Only edit `fieldkit/project_meta.py` for repo slug, email, `UI_SHELL`, or signing keys. Never hardcode maintainer strings elsewhere.
5. **UI & Cross-Platform Safety:** Keep `Launch.bat` strict CRLF, `Launch.sh` strict LF, `manager.py` BMP-only (`<= U+FFFF`, no emojis), and keep exactly ONE `@media (max-width: 960px)` block in `fieldkit/ui/studio.css`.
6. **Zero-Conflict Extensions First:** Prefer `custom_tools/`, `custom_themes/`, `custom_modes/`, `custom_locales/`, and `custom_ui/<shell>/` (via `GET /api/wmw/plug`) before editing core files.
7. **Dotfile-Free Manifest:** `manifest.json` must NEVER track hidden dotfiles (`.gitignore`, `.gitattributes`, `.github/`) or `MYOF/*` starter copies.

---

## 3. Mandatory Verification Commands (Run Before Finishing)

```bash
python scripts/release_check.py       # All gates: Power-of-10, node --check, smoke, wiring, v10/v9/dirty, MYOF, CRLF/LF
python tests/test_backend_wiring.py   # Power-of-10, 0 cycles, 16 routers, 45/45 3-way FieldOS
python tests/smoke.py                 # All 7 + 7B checks, DOM/JS syntax, 16/16 manual, manifest SHA-256
python tests/test_v10_integration.py  # 8 security, preset, World Eye, zero-CDN & Strongbox pillars
python tests/test_v9_integration.py   # ASGI middleware & portable runtime harness
python tests/test_dirty_upgrade.py    # Legacy DB/Strongbox migration safety
bash Launch.sh --boot-check-only      # Multi-module boot banner
python -m fieldkit.specpulse_ui --self-test && python -m fieldkit.world_eye_ui --self-test
```
