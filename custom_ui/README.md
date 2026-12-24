# Custom Windshield (WMW) Shells — `custom_ui/`

Build your own frontend shell on top of **FieldOS (Fieldkit OS)** without ever editing `ui_studio.html` or `assistant_server.py` (so `git pull upstream main` stays 100% conflict-free).

## Quick Start (60 Seconds)
1. Copy `_template_wmw/` to a new folder without the leading underscore, e.g. `custom_ui/my_wmw/`.
2. Edit `custom_ui/my_wmw/wmw.json` and `custom_ui/my_wmw/index.html`.
3. Set `UI_SHELL = "my_wmw"` in `fieldkit/project_meta.py` (or set env `AVS_UI_SHELL=my_wmw`).
4. Restart AVS and open `http://127.0.0.1:8000/`.
   - AVS automatically injects `<meta name="avs-token" content="...">` into your `index.html`.
   - The stock **Windshield** UI remains always reachable at `http://127.0.0.1:8000/windshield`.
   - Use `fieldos_client.js` (included in `_template_wmw/`) to talk to `/chat_stream`, `/api/presets`, `/api/policy/profiles`, `/api/file_hosts/*`, `/api/world/*`, and `/api/capabilities/summary`.
