# MYOF/AGENTS.md — Fork Builder & Local Coder Contract (`v2.9.0`)

This folder is a self-contained **MYOF ("Make Your Own Fork")** starter plugged into the **FieldOS Industrial WMW Socket (`GET /api/wmw/plug`)**.

## 1. Where to Edit (5-Color Map)

| Signal | Goal | File / Folder |
| :--- | :--- | :--- |
| 🟣 **Violet** | Rename fork / set GitHub repo / email | `fieldkit/project_meta.py` (or run `python scripts/myof_wizard.py`) |
| 🔵 **Cyan** | Add a drop-in `@command` tool | `custom_tools/<name>.py` (`TOOL_META` + `run(args)`) |
| 🟠 **Amber** | Customize UI / theme tokens | `custom_ui/<shell>/index.html` + `fieldos_client.js` (`fieldos.plug()`) |
| 🟢 **Emerald** | Run telemetry or OSINT radar | `/specpulse` (`--specpulse-only`) · `/worldeye` (`--worldeye-only`) |
| 🔴 **Rose** | Safety & fork self-checks | `scripts/verify_my_fork.py` · `fieldkit/policy.py` |

## 2. Rules for AI Coding Agents
- Never use `eval()`, `exec()`, or `subprocess(..., shell=True)`.
- Never commit `myof_vault.json`, `myof_config.json`, `myof_memory.json`, `.venv/`, or `models/`.
- Always use `fieldos_client.js` (`fieldos.plug()`, `fieldos.streamChat()`, `fieldos.selectModel()`, `fieldos.saveApiSlot()`) so your UI works unchanged on both MYOF Mini-Runtime and hydrated Full Fieldkit LLM.
- Keep `Launch.bat` / `bootstrapper_sample/Launch.bat` CRLF and `Launch.sh` / `bootstrapper_sample/Launch.sh` LF.

## 3. Mandatory Verification Loop (Run After Every Edit)
```bash
python scripts/build_manifest.py      # Rebuilds dotfile-free manifest.json
python scripts/verify_my_fork.py      # 6-Gate Fork Dyno (AST, shell, tools, plug, manifest, live HTTP)
python scripts/pack_bootstrapper.py   # Builds dist/<SHORT>_Bootstrapper.zip for GitHub Releases
```
