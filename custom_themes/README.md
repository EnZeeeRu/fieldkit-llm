# 🎨 Fieldkit LLM Theme Making Kit (`custom_themes/` — `v8.5.0 Aries`)

Drop a `<my_theme>.json` file **or** a `<my_theme>/` folder (`theme.json` + optional `theme.css`) here and AVS **zero-click auto-detects** it on the very next refresh—or build, live-preview, clone, and export packs visually in **Settings → 🎨 Theme Studio & Cropper** (never wiped by OTA updates; bundleable into `.avspack.zip` mod packs).
*(Files/folders starting with `_` like `_template_theme/` are ignored; symlinks are rejected.)*

## 3-Step Quickstart
1. Copy `_template_theme/` to `custom_themes/my_theme/` and customize `theme.json` + optional `theme.css`.
2. Validate schema, WCAG AA contrast (`>= 4.5:1`), and Zero-Telemetry CSS compliance offline:
   ```bash
   python -m fieldkit.theme_kit test custom_themes/my_theme
   python -m fieldkit.script_shield scan custom_themes/my_theme/theme.css
   ```
3. Pick your theme in Studio's topbar dropdown (or click **🔄 Rescan** in Theme Studio).

> **Zero-Telemetry CSS Guard:** AVS automatically scopes selectors (including inside `@media`/`@supports`) under `body[data-theme-fx="<id>"]` and strips `@import` and external `http(s)://` URLs.

See **[`../AOCC.md`](../AOCC.md)** (*Any Owl Can Code* — MIT License) and **[`../DEVELOPER_GUIDE.md`](../DEVELOPER_GUIDE.md)** for the full selector map and AI prompt templates.
