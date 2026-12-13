# 📖 `custom_wiki/` — Community & Addon Encyclopedia Entries (Never Wiped by OTA)

Drop any `.md` or `.json` file into `custom_wiki/` (files starting with `_` are ignored as templates) and it automatically appears inside AetherVault Studio's **2000s Encarta Visual Encyclopedia** (**Settings → 📖 Visual Manual → 🧩 Addons**), searchable both by humans and by your local AI via `[[SELF:manual|...]]`!

## Option 1 — Drop a Plain Markdown File (`custom_wiki/my_addon.md`)
```markdown
---
title: My Awesome Addon
badge: ADDON v1.0
signal: cyan
summary: One-line description of what your tool, theme, or workflow does.
tip: Press Ctrl+K and type @myaddon to run it instantly!
ai_prompt: Use @myaddon to analyze my latest workspace files.
---
Write your normal Markdown guide right here:
- Bullet points render cleanly with your chosen 5-color signal accent.
- Signals available: violet (Runtime/Fork), cyan (ArVOS/Tools), amber (UI/Themes), emerald (SpecPulse/World Eye), rose (Security).
```

## Option 2 — Auto-Document Any Plugin Inside `custom_tools/<name>.py`
Every plugin in `custom_tools/` with `TOOL_META` is **automatically** indexed into the Encarta **🧩 Addons** tab! To customize its Wiki card, just add an optional `WIKI_ENTRY` dict inside your `.py` plugin:
```python
WIKI_ENTRY = {
    "title": "My Plugin Guide",
    "signal": "cyan",
    "summary": "Explains inputs, flags, and examples.",
    "body": "- Usage: @myplugin <arg>\n- Works offline with zero API keys.",
    "tip": "Configure defaults via Settings -> Plugins -> Configure.",
    "ai_prompt": "Run @myplugin on my active workspace.",
}
```
