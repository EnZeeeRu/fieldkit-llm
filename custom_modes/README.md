# 🎛️ Fieldkit LLM Custom Modes (`custom_modes/` — `v8.5.0 Aries`)

Drop any `<mode_id>.json` file here (filenames starting with `_` are ignored; symlinks rejected) and AVS **zero-click auto-detects** it directly into the topbar Mode Switcher and **Settings → 🧬 Persona, User Card & Modes → 🎛️ Mode Studio**—never wiped by OTA updates, and bundleable into `.avspack.zip` mod packs.

## 3-Step Quickstart
1. Copy `_template_mode.json` to `custom_modes/my_mode.json` (or build one visually inside **Mode Studio**).
2. Validate schema & Script Shield prompt-hijack safety offline:
   ```bash
   python -m fieldkit.mode_kit test custom_modes/my_mode.json
   python -m fieldkit.script_shield scan custom_modes/my_mode.json
   ```
3. Switch straight to your new mode from the topbar dropdown, right sidebar, or `@handoff <mode_id>`!

See **[`../AOCC.md`](../AOCC.md)** (*Any Owl Can Code* — MIT License) and **[`../DEVELOPER_GUIDE.md`](../DEVELOPER_GUIDE.md)** for the complete Custom Modes specification.
