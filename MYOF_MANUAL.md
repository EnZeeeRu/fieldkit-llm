# 🔌 MYOF Manual — Make Your Own Fork (`AVS Runtime v11.2.4 Granite` · `FieldOS v1.2.0` · `Windshield v1.1.0` · `SpecPulse v2.0.0` · `World Eye v2.0.0` · `MYOF v2.9.0`)

**MYOF ("Make Your Own Fork")** turns Fieldkit LLM into a clean **Fork Factory** backed by a standardized **FieldOS Industrial WMW Plug (`GET /api/wmw/plug` + `fieldos_client.js`)**. Whether you have never touched GitHub before, or you are pairing with a compact 4B–14B local coder model to ship your own MIT-licensed AI studio, this manual routes every step in plain English.

---

## 1. The 5-Color Signal Map ("Want to Build X? Go Here")

Every layer in Fieldkit LLM shares one permanent signal color across the in-app **Encarta Visual Encyclopedia**, `Hello-WMW`, `AGENTS.md`, and `ARCHITECTURE.md`:

| Signal | Want to Build / Change... | Exact Folder / File | Verify Command |
| :--- | :--- | :--- | :--- |
| 🟣 **Violet** | Rename your studio, set your GitHub repo, pack your permanent launcher | `fieldkit/project_meta.py`, `MYOF/bootstrapper_sample/` | `python MYOF/scripts/myof_wizard.py` |
| 🔵 **Cyan** | Add an AI tool, `@command`, polyglot script, or new FieldOS kernel branch | `custom_tools/<name>.py`, `fieldkit/kernel.py`, `fieldkit/workbench.py` | `python MYOF/scripts/verify_my_fork.py` |
| 🟠 **Amber** | Restyle the cockpit, build a custom theme or your own WMW UI | `custom_themes/<id>/`, `custom_ui/<shell>/` | Open `/` & `GET /api/wmw/plug` |
| 🟢 **Emerald** | Launch hardware telemetry or live OSINT/aviation radar standalone | `fieldkit/specpulse_ui.py`, `fieldkit/world_eye_ui.py` | `python -m fieldkit.world_eye_ui --self-test` |
| 🔴 **Rose** | Audit security boundaries, Power-of-10 safety, or 4-layer health | `fieldkit/policy.py`, `fieldkit/power10_guard.py`, `tests/` | `python tests/test_backend_wiring.py` |

---

## 2. Independent Module Architecture & Versions

Every module carries its own Semantic Version surfaced on boot, in `manifest.json`, `GET /status`, and `GET /api/wmw/plug`:

| Module | Version | Role |
| :--- | :---: | :--- |
| **`AVS Runtime`** | **`11.2.4`** (`Granite`) | Portable engine board, permanent 3-file bootstrapper (`Launch.bat`, `Launch.sh`, `manager.py`), `16` modular routers (`354` routes), Power-of-10 static gate, and dotfile-free `manifest.json`. |
| **`FieldOS`** | **`1.2.0`** | Agent OS kernel (`fieldkit/kernel.py`, `fieldkit/policy.py`, `fieldkit/workbench.py` Polyglot Workbench + `vault.mjs`, `fieldkit/inference_boost.py` Lazy-GBNF, `fieldkit/model_gallery.py`, `fieldkit/strongbox.py`, `84` RPCs, `45/45` 3-way branch parity). |
| **`Windshield`** | **`1.1.0`** | Official flagship WMW (*Where's My Windshield?*) zero-CDN inline-SVG browser cockpit (`ui_studio.html`, `fieldkit/ui/icons.js`, 2000s Encarta Encyclopedia, Theme Engine 2.0 with `13` skins). |
| **`SpecPulse`** | **`2.0.0`** | Modular & standalone Living SVG hardware monitor & PC Ward safeguard (`python -m fieldkit.specpulse_ui --port 8090 --open`). |
| **`World Eye`** | **`2.0.0`** | Modular & standalone keyless OSINT & aviation radar (`python -m fieldkit.world_eye_ui --port 8091 --open` — offline 3D Vector Earth, lazy opt-in 2D Leaflet map, `adsb.fi v3` + flight route/airline/photo enrichment, military radar, NASA EONET hazards). |
| **`WMW Socket`** | **`1.0.0`** | Standardized Industrial Plug contract (`fieldkit/wmw_socket.py`, `GET /api/wmw/plug`, `fieldos_client.js` v1.2.0) + **MYOF Mini-Mainframe `v2.9.0`**. |

---

## 3. The FieldOS Industrial WMW Plug (`GET /api/wmw/plug`)

Any frontend (Vanilla JS, React, Vue, Svelte, Electron, Tauri, or mobile WebView) makes **one call** on boot to discover every capability pin, endpoint, stream event, CSS Theme Token, and GitHub fork route:

```javascript
const fieldos = new window.FieldOSClient();
const plug = await fieldos.plug(); // GET /api/wmw/plug (even works pre-login if Strongbox is locked!)
```

- **`capabilities`:** Live booleans (`local_gguf`, `hf_gallery`, `byok_api`, `arvos_workbench`, `custom_tools`, `specpulse`, `world_pulse`, `themes`, `github_ota`, `stock_windshield`, `explorer_2_0`, `strongbox`, `mcp_bridge`) so one frontend adapts seamlessly between **MYOF Mini-Runtime** and **Full Fieldkit LLM**.
- **`endpoints` & `stream_events`:** Canonical routes + normalized NDJSON stream (`step`, `token`, `thought`, `workbench_io`, `issue`, `done`, `error`).
- **`theme_tokens`:** `--bg`, `--sidebar`, `--panel`, `--accent`, `--accent-soft`, `--text`, `--border`.

---

## 4. The MYOF Fork Factory (`MYOF/` · `v2.9.0` · `47` Self-Contained Files)

Browse the live unpacked starter right inside **[`MYOF/`](MYOF/README.md)** or grab **[`Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/MYOF)**:

```text
MYOF/
├── Launch.bat / Launch.sh / myof_manager.py  # Launcher, --modules Checkbox Picker, --wizard, --verify, --pack-bootstrapper
├── myof_runtime.py                           # Self-contained Mini-Runtime (Local GGUF + BYOK + FieldOS + SpecPulse + World Eye)
├── AGENTS.md                                 # Compact operating guide for local 4B–14B coder models
├── bootstrapper_sample/                      # Permanent self-updating 4-file fork bootstrapper template!
│   ├── Launch.bat · Launch.sh · bootstrapper.py · fork_origin.json
├── scripts/
│   ├── myof_wizard.py                        # 60-second interactive/CLI fork setup wizard
│   ├── verify_my_fork.py                     # 6-Gate "Fork Dyno" self-checker (AST, shell, tools, plug, manifest, live HTTP)
│   ├── pack_bootstrapper.py                  # Builds dist/<SHORT>_Bootstrapper.zip for your GitHub Releases page
│   └── build_manifest.py                     # 1-command dotfile-free manifest.json SHA-256 generator
├── fieldkit/                                      # Decoupled FieldOS + SpecPulse 2.0 + World Eye 2.0 + WMW Socket
├── custom_ui/hello_wmw/                      # "Where's My Windshield?" barebones full-plug UI (fieldos_client.js + index.html)
└── custom_tools/hello_fork_tool.py           # Drop-in @hello tool example
```

---


---

## 4B. Anatomy of Mini-Mainframe (`MYOF/`): How Everything Connects

Think of **`MYOF/` (`Hello-WMW`)** as the working X-ray diagram of Fieldkit LLM. Every single wire in Full Fieldkit LLM follows this exact 6-step circuit — just with fewer files so you can read it in 5 minutes:

```text
  [1] User clicks Launch.bat / Launch.sh
         │
         ▼
  [2] MYOF/myof_manager.py
         │  • `--modules` opens the Checkbox Picker (PersonaCore, CrateShelf, World Eye, Full Windshield...)
         │  • `--wizard` stamps fieldkit/project_meta.py  |  `--verify` runs 6-Gate Fork Dyno
         │  • `--pack-bootstrapper` builds dist/<SHORT>_Bootstrapper.zip
         ▼
  [3] MYOF/fieldkit/project_meta.py  (1-File Identity + CARTRIDGES = {...})
         │  • Sets PROJECT_NAME, GITHUB_REPO, UI_SHELL="hello_wmw" & optional CARTRIDGES
         ▼
  [4] MYOF/myof_runtime.py  (Core Pillars Always Active + Optional Cartridges Graceful-Loaded)
         ├── 🔵 FieldOS (fieldkit/kernel.py, policy.py)     ──► POST /chat_stream, /v1/chat/completions, toolbox.*
         ├── 🟢 SpecPulse (hardware_monitor + vram_guard + specpulse_ui) ──► /specpulse, /api/specpulse/ward
         ├── 🟠 WMW Socket (fieldkit/wmw_socket.py)       ──► GET /api/wmw/plug  (advertises live pillars & cartridges!)
         └── 🧩 Optional Cartridges (auto-skipped cleanly if False or deleted!)
               ├── 🎭 PersonaCore (fieldkit/persona_core.py) ──► /api/persona/status, /api/modes
               ├── 📂 CrateShelf  (fieldkit/cloud_files.py)  ──► /api/cloud_files/roots, /list, /save_text
               └── 🌍 World Eye   (fieldkit/world_eye_ui.py) ──► /worldeye, /api/world/*
         │
         ▼
  [5] MYOF/custom_ui/hello_wmw/fieldos_client.js  (Zero-Dependency Browser SDK)
         │  • Calls fieldos.plug() on boot, injects X-Fieldkit-Token CSRF header automatically, streams NDJSON
         ▼
  [6] MYOF/custom_ui/hello_wmw/index.html  ("Where's My Windshield?")
            • Reads plug.cartridges -> auto-hides buttons for disabled cartridges!
            • Calls fieldos.specpulseWard() -> displays live PC Ward safe GGUF cap!
            • Sends chat & @tools -> streams tokens live from Local GGUF or BYOK API!
```

---

## 4C. Copy-Paste Right From GitHub: Build Your Own Mainframe & Permanent Bootstrapper

Want to build your own studio from scratch just by copying code straight off GitHub? Copy these **4 minimal files** into a fresh folder — every block below is 100% Python Standard Library / Vanilla HTML and tested clean.

### Block 1 — `fieldkit/project_meta.py` (Your Fork Identity & Cartridge Switches)
```python
"""fieldkit/project_meta.py — Minimal Fork Identity & Cartridge Switches (MIT)."""
PROJECT_NAME = "My FieldOS Mainframe"
PROJECT_SHORT = "MAM"
UI_SHELL = "my_wmw"
GITHUB_REPO = "YourHandle/My-FieldOS-Mainframe"
UPSTREAM_RUNTIME_REPO = "EnZeeeRu/fieldkit-llm"
SUPPORT_EMAIL = "you@example.com"

# 3 Core Pillars (FieldOS · Windshield · SpecPulse) are always on; toggle optional cartridges here:
CARTRIDGES = {
    "persona_core": True,   # Custom Modes, Ruffle Vibe & Memory Graph
    "crate_shelf": True,    # Modular File Explorer & Vault Cloud
    "world_eye": False,     # Optional 3D Vector Earth & Aviation OSINT
}
```

### Block 2 — `my_mainframe.py` (Minimal Custom Mainframe Wiring FieldOS + SpecPulse PC Ward + Windshield Plug)
```python
#!/usr/bin/env python3
"""my_mainframe.py — Minimal 55-line Mainframe wiring FieldOS + SpecPulse PC Ward + /api/wmw/plug."""
from __future__ import annotations
import json, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fieldkit import kernel as avs_kernel, specpulse_ui as avs_specpulse, wmw_socket as avs_socket

ROOT = Path(__file__).resolve().parent
TOKEN = secrets.token_urlsafe(24)


class _Handler(BaseHTTPRequestHandler):
    def _send(self, raw: bytes, ctype: str, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _json(self, obj: dict, code: int = 200) -> None:
        self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json", code)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path, qs = parsed.path, parse_qs(parsed.query)
        if path == "/":
            html = (ROOT / "custom_ui/my_wmw/index.html").read_text(encoding="utf-8")
            self._send(html.replace("</head>", f'<meta name="avs-token" content="{TOKEN}"></head>').encode(), "text/html")
        elif path == "/api/wmw/plug":
            self._json(avs_socket.build_wmw_plug_manifest(ROOT, runtime_tier="myof_mini"))
        elif path == "/api/specpulse/ward":
            sz = (qs.get("size_gb") or [""])[0]
            self._json(avs_specpulse.check_pc_ward(model_size_gb=float(sz) if sz else None, disk_dir=ROOT))
        elif path == "/specpulse":
            self._send(avs_specpulse.SPECPULSE_V2_HTML.encode("utf-8"), "text/html")
        elif path == "/api/auth/token":
            self._json({"ok": True, "token": TOKEN})
        else:
            self._json({"ok": False, "error": f"Unknown route: {path}"}, 404)

    def do_POST(self) -> None:
        n = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(min(n, 65536)).decode("utf-8") or "{}")
        if urlparse(self.path).path == "/chat_stream":
            msg = str(body.get("message") or "").strip()
            ward = avs_specpulse.check_pc_ward(model_size_gb=4.5)
            reply = f"[{ward['host_specs_line']}]\nFieldOS received: {msg}"
            ndjson = json.dumps({"type": "done", "reply": reply}) + "\n"
            self._send(ndjson.encode("utf-8"), "application/x-ndjson")
            return
        self._json({"ok": False, "error": "Unknown POST route"}, 404)


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8000), _Handler)
    print("Mini-Mainframe online at http://127.0.0.1:8000 (SpecPulse at /specpulse)")
    srv.serve_forever()
```

### Block 3 — `bootstrapper.py` + `fork_origin.json` (Permanent Self-Updating GitHub Bootstrapper)
Ship these **2 tiny files** + `Launch.bat` / `Launch.sh` on your fork's **`releases/tag/Bootstrapper`** page — your users download the launcher **once**, and it self-hydrates + self-updates forever from your `main/manifest.json` (with SHA-256 + Python AST verification):

```json
{
  "project_name": "My FieldOS Mainframe",
  "project_short": "MAM",
  "github_repo": "YourHandle/My-FieldOS-Mainframe",
  "entry_script": "my_mainframe.py"
}
```

```python
#!/usr/bin/env python3
"""bootstrapper.py — Permanent Self-Updating GitHub Fork Bootstrapper (100% Stdlib, MIT)."""
from __future__ import annotations
import ast, hashlib, json, os, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def sync_from_github(repo_slug: str) -> bool:
    raw_base = f"https://raw.githubusercontent.com/{repo_slug.strip('/')}/main"
    bust = int(time.time())
    m_raw = urllib.request.urlopen(f"{raw_base}/manifest.json?t={bust}", timeout=15).read()
    fmap = json.loads(m_raw.decode("utf-8")).get("files") or {}
    staged: dict[str, bytes] = {}
    for rel, exp_sha in fmap.items():
        norm = str(rel).replace("\\", "/").lstrip("/")
        if not norm or ".." in norm or norm.startswith(".") or norm in ("Launch.bat", "Launch.sh"):
            continue
        dest = (ROOT / norm).resolve()
        if ROOT not in dest.parents and dest != ROOT:
            continue
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == exp_sha:
            continue
        data = urllib.request.urlopen(f"{raw_base}/{norm}?t={bust}", timeout=20).read()
        if hashlib.sha256(data).hexdigest() != exp_sha:
            raise RuntimeError(f"SHA-256 mismatch for {norm} — aborted with 0 files touched.")
        if norm.endswith(".py"):
            ast.parse(data.decode("utf-8"), filename=norm)
        staged[norm] = data
    for norm, data in staged.items():
        dest = (ROOT / norm).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dest)
    if staged:
        (ROOT / "manifest.json").write_bytes(m_raw)
    return "bootstrapper.py" in staged


def main() -> int:
    origin = json.loads((ROOT / "fork_origin.json").read_text(encoding="utf-8"))
    if "--no-update" not in sys.argv:
        try:
            self_updated = sync_from_github(origin["github_repo"])
            if self_updated and "--post-self-update" not in sys.argv:
                return subprocess.call([sys.executable, str(Path(__file__).resolve()), "--post-self-update"])
        except Exception as exc:
            print(f"[SYNC WARNING] Offline or skipped ({exc})")
    return subprocess.call([sys.executable, str(ROOT / origin["entry_script"])], cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
```

### Block 4 — `Launch.bat` (Windows) & `Launch.sh` (macOS / Linux)
```bat
@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (".venv\Scripts\python.exe" bootstrapper.py %* & exit /b %ERRORLEVEL%)
python bootstrapper.py %*
```
```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[ -x ".venv/bin/python" ] && exec ".venv/bin/python" bootstrapper.py "$@"
exec python3 bootstrapper.py "$@"
```

---

## 🏛️ Pick Your Pillar: The 3 Core Forkable Pillars (+ Optional Standalone Plugins)

You don't have to fork all of Fieldkit LLM to use its best parts. Everything is grouped cleanly into **3 independent core pillars** (plus optional standalone tools like **World Eye `v2.0.0`**) under the **MIT License** — mix, match, or wire your own runtime to any one of them:

| Pillar | What It Owns | Fork / Copy These Files | Best For Builders Who Want... |
| :--- | :--- | :--- | :--- |
| 🔵 **1. FieldOS (`v1.2.0`)**<br>*Backend Engine & Agent OS* | Agent kernel, progressive `toolbox.*`, Polyglot Workbench (`45/45` parity + `vault.mjs`), Lazy-GBNF, Policy & Strongbox, Explorer & 11-Host Cloud Vault, Plugin SDK, `16` routers | `fieldkit/kernel.py`, `fieldkit/toolbox.py`, `fieldkit/workbench.py`, `fieldkit/inference_boost.py`, `fieldkit/policy.py`, `fieldkit/strongbox.py`, `fieldkit/cloud_files.py`, `fieldkit/platform_bridge.py`, `fieldkit/routers/` | The raw backend brain, local tool execution, and OpenAI/NDJSON streaming — with **your own** CLI, Discord/Telegram bot, or React/Tauri frontend. |
| 🟠 **2. Windshield (`v1.1.0`)**<br>*Frontend Cockpit, Themes & Mods* | Zero-CDN Inline SVG UI (`fieldkit/ui/icons.js`), Theme Engine 2.0 (`13` skins + Window Shapes + SVG sanitizer), Custom Modes, 2000s Encarta Manual, `fieldos_client.js`, `GET /api/wmw/plug` | `ui_studio.html`, `fieldkit/ui/*`, `fieldkit/theme_kit.py`, `fieldkit/mode_kit.py`, `fieldkit/wmw_socket.py`, `custom_themes/`, `custom_modes/` (or starter `MYOF/custom_ui/hello_wmw/`) | Windshield's sleek frontend, themes, and modding ecosystem — wired to **your own backend runtime** (FastAPI, Node.js, Go, Rust, Ollama, vLLM). |
| 🟢 **3. SpecPulse (`v2.0.0`)**<br>*Ultimate PC Safeguard & Hardware Monitor* | Living SVG hardware telemetry, Vulkan/GPU diagnostics, MoE GGUF inspection, benchmarks, AND **PC Ward** (Hard OOM Circuit Breaker, split-GGUF shard sum, `mmproj` margin, 2 GB OS RAM & disk safety floors) | `fieldkit/hardware_monitor.py`, `fieldkit/vram_guard.py`, `fieldkit/specpulse_ui.py`, `fieldkit/routers/specpulse_routes.py` | A drop-in hardware safeguard & live monitor so **no model download or load ever freezes or wrecks the host PC** — runnable 100% standalone! |
---

### 🧩 The 5 Optional Plug-In Cartridges (Snap In or Strip Out with Zero Core Breakage)

Toggle any cartridge `True` / `False` inside **`fieldkit/project_meta.py` (`CARTRIDGES`)** — or delete its files completely. `GET /api/wmw/plug` advertises active cartridges live and `Hello-WMW` automatically hides disabled buttons with zero broken imports:

| Cartridge | Signal | What It Groups Together | Exact Files Owned |
| :--- | :---: | :--- | :--- |
| **🎭 `PersonaCore`** | 🟠 | Custom Modes (`assistant` / `roleplay` / `custom_modes/`), **Ruffle** opt-in homeostatic 4-drive mood/vibe engine, User Profile Card, Partner Evolution & Memory Graph | `fieldkit/persona_core.py`, `fieldkit/mode_kit.py`, `fieldkit/vibe_state.py`, `fieldkit/memory_graph.py`, `custom_modes/` |
| **📂 `CrateShelf`** | 🟣 | Modular File Explorer, local PC & vault roots, inline text/code editor, HTTP `206` media streaming, `11`-host ephemeral & 2-way cloud vault (`S3`, `WebDAV`, `Gofile`), and DLNA/Roku server | `fieldkit/cloud_files.py`, `fieldkit/platform_bridge.py` (+ `fieldkit/file_hosts.py`, `fieldkit/dlna_server.py`, `fieldkit/webdav.py`, `fieldkit/routers/explorer_routes.py`, `fieldkit/routers/file_hosts.py` in Full Fieldkit LLM) |
| **🌍 `World Eye`** | 🟢 | Standalone offline 3D Vector Earth (UTC solar terminator, city lights), opt-in lazy 2D Leaflet map, `adsb.fi v3` keyless flight route/airline/owner/photo enrichment, military radar & NASA EONET hazards | `fieldkit/world_feeds.py`, `fieldkit/world_eye_ui.py` (+ `fieldkit/routers/world_routes.py`, `fieldkit/ui/world_pulse.js` in Full Fieldkit LLM) |
| **🎨 `MediaKiln`** | 🟠 | Vulkan `sd-cli` Image Gen + Offline Tag Forger + `.safetensors`/LoRA checkpoints, `7` local Music/Audio engines (ACE-Step, MusicGen, Stable Audio) & Kokoro-ONNX + Faster-Whisper offline voice *(Full Fieldkit LLM)* | `fieldkit/media_kiln.py`, `fieldkit/routers/media_kiln_routes.py`, `fieldkit/kiln/`, `fieldkit/unified_bundle.py`, `fieldkit/ui/media.js` |
| **🔌 `BridgeRack`** | 🔵 | External integrations: MCP `2026-07-28` Bridge (Script Shield), Telegram Read-Only Mirror, AT Protocol / Bluesky & Coder Forge *(Full Fieldkit LLM)* | `fieldkit/mcp_bridge.py`, `fieldkit/routers/mcp_routes.py`, `fieldkit/bridges.py`, `fieldkit/coder.py`, `fieldkit/ui/telegram.js` |

---

### 🔌 Recipe A — How to Make *Your Own* Runtime Invoke **Windshield** (Frontend, Themes & Mods)
Want to write your own backend in **Python, Node.js, Go, or Rust** and reuse **Windshield** (or `Hello-WMW`) for chat, themes, modes, and mods? Serve `ui_studio.html` (or `custom_ui/hello_wmw/index.html`) + `/fk_ui/*` and implement these **7 lightweight HTTP endpoints** matching the **FieldOS Industrial WMW Socket (`fieldkit/wmw_socket.py`)**:

1. **`GET /api/wmw/plug`** — Return JSON listing your runtime's `capabilities` booleans (`themes`, `local_gguf`, `specpulse`, etc.) and `endpoints` map so the UI hides unsupported panels automatically.
2. **`GET /api/auth/token`** — Return `{"token": "<session_secret>"}` (Windshield injects `X-Fieldkit-Token` automatically on every `POST`).
3. **`GET /status`** — Return `{"ok": true, "current_model": "...", "models": [...], "brain_mode": "..."}`.
4. **`POST /chat_stream`** — Accept `{"session_id": "...", "message": "..."}` and stream newline-delimited JSON (**NDJSON**) events:
   ```json
   {"type": "step", "text": "Thinking..."}
   {"type": "token", "text": "Hello "}
   {"type": "done", "reply": "Hello world!"}
   ```
5. **`GET /api/themes`** (and optional `POST /api/themes/export`) — Serve your `custom_themes/*/theme.json` CSS token skins (`--bg`, `--sidebar`, `--panel`, `--accent`, `--accent-soft`, `--text`, `--border`) — or import `fieldkit.theme_kit.ThemeManager` directly in Python!
6. **`GET /api/modes`** — Serve your persona/mode list (`fieldkit.mode_kit` or custom JSON).
7. **`POST /select_model` & `POST /unload_model`** — Switch or release models in your custom engine.

---

### 🔵 Recipe B — How to Invoke **FieldOS** Alone (Pure Backend Force)
* **Over HTTP (Any Language):** Boot `assistant_server.py` (or `MYOF/myof_runtime.py`) in headless mode (`AVS_HEADLESS=1`) and call standard OpenAI **`POST /v1/chat/completions`**, streaming **`POST /chat_stream`**, or **`GET /api/wmw/plug`** from your own app or bot.
* **Directly in Python (`0` UI required):**
  ```python
  from fieldkit import kernel, policy
  toolbox = kernel.build_live_toolbox(backend=my_backend, policy_gate=policy.PolicyEngine().evaluate)
  print(toolbox.help())                  # Progressive branch cheatsheet
  print(toolbox.files.read("notes.md"))  # Policy-gated execution
  ```

---

### 🟢 Recipe C — How to Invoke **SpecPulse `v2.0.0`** as Your Ultimate PC Safeguard
* **100% Standalone Server (`0` FastAPI / `0` LLM deps):**
  ```bash
  python -m fieldkit.specpulse_ui --port 8090 --open
  ```
  Opens the Living SVG hardware monitor at `/specpulse` AND exposes the live **PC Ward Safeguard API** at **`GET /api/specpulse/ward?size_gb=14.0&n_ctx=8192&kv_quant=q8_0`**.
* **Directly Inside Any Python App or Custom LLM Loader:**
  ```python
  from fieldkit import specpulse_ui

  ward = specpulse_ui.check_pc_ward(
      model_path="models/my-big-model-00001-of-00003.gguf",  # Auto-sums ALL split shards!
      n_ctx=8192,
      kv_quant="q8_0",
      mmproj_size_gb=0.9,
      download_bytes=0,
  )
  if ward["pc_ward"]["blocked"]:
      raise RuntimeError(ward["pc_ward"]["reason"])  # Hard-blocks OOM crash before allocating!
  print(ward["host_specs_line"])  # Inject straight into your LLM's system prompt!
  ```

---

### 🌍 Recipe D — Keeping **World Eye `v2.0.0`** as an Optional Standalone Plugin
Need live 3D Vector Earth + keyless `adsb.fi v3` flight route/airline enrichment + NASA EONET hazards? Lift just `fieldkit/world_feeds.py` + `fieldkit/world_eye_ui.py` and run `python -m fieldkit.world_eye_ui --port 8091 --open` (or mount `fieldkit/routers/world_routes.py`). Don't need OSINT? Leave it out — the 3 core pillars (**FieldOS · Windshield · SpecPulse**) have zero dependency on it!
---

## 5. Shipping Your Own Fork on GitHub (Zero-to-Hero Beginner Walkthrough)

Never used GitHub before? Follow these 5 plain-English steps—no Git command-line wizardry required:

### Step 1 — Run the 60-Second Fork Wizard Locally
Unzip **`Fieldkit_MYOF_MiniMainframe_v2.9.0.zip`** (or copy `MYOF/`), open a terminal in that folder, and run:
```bash
python scripts/myof_wizard.py
```
Answer 6 quick prompts (*Studio Name, Short Code, your `GitHubUsername/RepoName`, custom shell name, accent color, support email*). The wizard stamps `fieldkit/project_meta.py`, creates `custom_ui/<your_shell>/`, updates `bootstrapper_sample/fork_origin.json`, and builds your dotfile-free `manifest.json`.

### Step 2 — Run the "Fork Dyno" Self-Checker & Pack Your Bootstrapper
```bash
python scripts/verify_my_fork.py --strict-repo
python scripts/pack_bootstrapper.py
```
Wait for **`=== FORK_DYNO_OK ===`** and grab your fresh **`dist/<SHORT>_Bootstrapper.zip`** (`4` tiny files, ready for GitHub Releases).

### Step 3 — Basic Bootstrapper Guide & Publishing Your Permanent Bootstrapper Release
1. **Create Your Free GitHub Repo:** Sign in at [github.com](https://github.com) → click **`+` → New repository** → give it the exact name you entered in Step 1 → choose **Public** and **MIT License** → click **Create repository**.
2. **Upload Your Fork to `main` (Pick Either Method):**
   * **Easiest (Web Browser Drag-and-Drop):** Click **Add file → Upload files** on your new repo, drag your fork files in (skipping `.venv/`, `models/`, `dist/`, and `myof_vault.json`), and click **Commit changes** to `main`. Because `build_manifest.py` never tracks hidden dotfiles, web uploads stay 100% SHA-256 valid!
   * **Pro (GitHub Desktop or Git CLI):** Clone your repo, paste your files, commit, and push to `main`. To pull future upstream Fieldkit LLM improvements later, click **Sync fork** on GitHub (or run `git pull upstream main`) — your `custom_ui/`, `custom_tools/`, `custom_themes/`, and `fieldkit/project_meta.py` stay untouched.
3. **Publish Your Permanent `Bootstrapper` Release:**
   * Click **Releases → Draft a new release** → tag **`Bootstrapper`** → attach **`dist/<SHORT>_Bootstrapper.zip`** → click **Publish release**.
   * **How the Permanent Bootstrapper Works:** When anyone downloads your `Bootstrapper` ZIP and runs `Launch.bat` or `./Launch.sh`, `bootstrapper.py` (or full AVS `manager.py`, matching Fieldkit LLM's [**`releases/tag/Bootstrapper`**](https://github.com/EnZeeeRu/fieldkit-llm/releases/tag/Bootstrapper)) checks `<your_repo>/main/manifest.json`, verifies every SHA-256 checksum + Python AST syntax, atomically updates runtime and bootstrapper files (`--post-self-update`), and boots your studio. You **never** need users to re-download the launcher when you push updates!

### Step 4 — Share Your Fork or Mods with the Hugging Face & Open-Source Community
- Link your `releases/tag/Bootstrapper` button right at the top of your `README.md`.
- Sharing a custom plugin (`custom_tools/*.py`), theme (`custom_themes/*/`), or custom WMW? Include a 3-line install note and run `python scripts/verify_my_fork.py` so anyone can drop it in with zero friction.

### Step 5 — Optional Supply-Chain Hardening & GitHub Actions CI
- **Signed Releases (`OTA_SIGNING_PUBKEY_B64`):** Paste a base64 Ed25519 public key into `fieldkit/project_meta.py` and sign `manifest.json` → `manifest.sig`.
- **Zero-Secret Bug Intake (`BUG_REPORT_RELAY_URL`):** Point to your own Cloudflare Worker (`deploy/bug_report_worker.js`) or leave blank to auto-open pre-filled GitHub Issues.
- **GitHub Actions CI (`.github/workflows/verify.yml`):**
  ```yaml
  name: Verify MYOF Fork
  on: [push, pull_request]
  jobs:
    verify:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
        - uses: actions/setup-python@v5
          with: { python-version: '3.12' }
        - run: python scripts/verify_my_fork.py
  ```

---

## 6. Copy-Paste AI Co-Pilot Prompt Recipes (For Beginners + Local 4B–14B Coders)

Paste any of these straight into Fieldkit LLM, Gemini, Claude, ChatGPT, or an offline local coder model (**Gemma 4**, **Qwen3-Coder**, **Devstral**):

1. **Build a Custom Plugin:**
   > *"Read `MYOF/AGENTS.md` and `AOCC.md`, then create a new `@pomodoro` timer plugin in `custom_tools/pomodoro.py` using only Python stdlib and verify it with `python scripts/verify_my_fork.py`."*
2. **Design a Brand-New Custom WMW UI:**
   > *"Read `fieldkit/wmw_socket.py` and `custom_ui/hello_wmw/fieldos_client.js`, then redesign `custom_ui/hello_wmw/index.html` into a minimalist studio with dark glass cards while keeping `/api/wmw/plug`, Brain & Models, SpecPulse, and World Eye working."*
3. **Create a Custom Theme Pack:**
   > *"Read `fieldkit/theme_kit.py` and `custom_themes/README.md`, then generate a `custom_themes/arctic_slate/theme.json` + `theme.css` pack with high WCAG contrast and zero external URLs."*
4. **Add a New Modular Backend Router (Full Fieldkit LLM):**
   > *"Read `AGENTS.md` and `fieldkit/power10_guard.py`, then build a new Power-of-10 compliant router `fieldkit/routers/notes_routes.py`, mount it in `fieldkit/routers/__init__.py`, and verify `python tests/test_backend_wiring.py` passes with 0 cycles."*

---

## 7. Standalone SpecPulse 2.0, World Eye 2.0 & 4-Layer Fault Isolation

Run either flagship module completely standalone anywhere with zero LLM or FastAPI dependencies:
```bash
python -m fieldkit.specpulse_ui --port 8090 --open    # Living SVG Hardware Monitor & Vulkan Diagnostics
python -m fieldkit.world_eye_ui --port 8091 --open    # 3D Vector Earth OSINT & Keyless Aviation Radar
```
Use **`Hello-WMW`** or **`GET /api/system/layer_health`** to isolate faults independently across **`runtime` · `arvos` · `windshield` · `specpulse`**:
- **🟣 Runtime Offline:** Run `Launch.sh --boot-check-only` or inspect `error_audit.log`.
- **🔵 FieldOS Fault:** Inspect `layers.arvos.issues` / `custom_tools_errors` or run `python tests/test_backend_wiring.py`.
- **🟠 Windshield / WMW Fault:** Confirms the backend is 100% healthy and the issue is strictly inside a UI/theme asset.
- **🟢 SpecPulse / World Eye Fault:** Run `python -m fieldkit.specpulse_ui --self-test` or `python -m fieldkit.world_eye_ui --self-test`.

---

## 8. Licensing & Liability Separation

- **Source Code (`*.py`, `*.js`, `*.css`, `*.html`, `Launch.*`, JSON configs/schemas, `AOCC.md`, `AGENTS.md`, `llms.txt`):** **[MIT License](LICENSE)** — free to hack, mod, fork, and ship commercially or privately, provided **"AS IS"** without warranty or liability.
- **Personal Brand Artwork & Manuals (`fieldkit_logo.svg`, `release_emblem.svg`, `Fieldkit_LLM_Manual.pdf`, `README.md`, `MYOF_MANUAL.md`):** **[CC BY 4.0](https://creativecommons.org/licenses/by-nc/4.0/)** — credit **Enzeru (`EnZeeeRu`)**; non-commercial use only. Swap in your own branding when shipping your fork.
