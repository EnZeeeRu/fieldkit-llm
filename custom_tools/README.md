# 🧰 Fieldkit LLM Custom Tools (`custom_tools/` — `v8.5.1 Aries`)

Drop any top-level Python (`.py`) or **Polyglot** (`.js`, `.mjs`, `.ts`, `.sh`, `.ps1`, `.bat`, `.rb`, `.lua`, `.pl`) tool into this folder and AVS **zero-click auto-detects** it on the very next turn—no restarts, no core edits, and **never wiped by OTA updates**.

> **Important Rules:**
> * Files starting with `_` (starters) are ignored until you copy & remove the leading `_`.
> * **Subfolders are strictly reserved for sub-apps** (`custom_tools/my_app/`): AVS only scans top-level files and rejects symlinks.
> * Every script is scanned offline by **🛡️ Script Shield** (`fieldkit/script_shield.py`) before loading; official shipped tools are SHA-256 whitelisted against `manifest.json`.

## Shipped Plugins & Starters
* **`council.py` (`🏛️ Parliament` · `@council` · `/parliament`)** — Official 5-agent adversarial synthesis council.
* **`coder_forge.py` (`⚒️ Forge` · `@coder` · `/forge` · `@maketool` · `@detonate`)** — Official contained behavioral sandbox runner, AI self-tool builder &amp; detonation + VirusTotal hash analyzer.
* **`ftp_drop.py` (`📦 Courier` · `@ftp` · `/courier`)** — Official sandboxed FTP / FTPS drop server for `vault_files/` & `downloaded_media/`.
* **`_hello_world.py` (`🦉 Hello` · `@hello` · `/hello`)** — 30-second 15-line AOCC Python starter! Copy → `hello_world.py` to test zero-click auto-detection immediately.
* **`_template_tool.py` (`🪶 Feather` · `@feather` · `/feather`)** — Full Python starter showing `PIP_REQUIRES`, `CONFIG_SCHEMA`, `@fieldkit_tool`, `HOOKS`, and `self_test()`.
* **`_polyglot_demo.js` (`🌐 NodeOwl` · `@nodeowl` · `/nodeowl`)** — Node.js polyglot starter using the universal `AVS_TOOL_START` … `AVS_TOOL_END` JSON header (runs with a secret-stripped env).

## Offline Verification Commands
```bash
python -m fieldkit.tool_sdk test custom_tools/my_tool.py
python -m fieldkit.script_shield scan custom_tools/my_tool.py
```
See **[`../AOCC.md`](../AOCC.md)** (*Any Owl Can Code* — MIT License) and **[`../DEVELOPER_GUIDE.md`](../DEVELOPER_GUIDE.md)** for the full specification.


## Optional On-Demand Model Instructions (`ai_instructions` & `examples` — v8.5.5)
- Keep `description` short (`<= 90` chars) for the always-on Toolbox shelf.
- Add optional `ai_instructions` (`<= 600` chars) and `examples` (up to 3 calls) in `@fieldkit_tool(...)`, `PLUGIN_META`, or Polyglot `AVS_TOOL_START` JSON headers.
- They never bloat the base system prompt: the AI loads them on demand via `vault.toolbox.schema('tool_name')` (marked `[+guide]`), and AVS auto-injects them on `@tag` / `/codename` turns.
- **Script Shield** automatically scans `ai_instructions` and `synthesis_hint` for prompt-injection hijack patterns.
