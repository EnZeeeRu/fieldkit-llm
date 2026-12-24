"""
custom_tools/_hello_world.py — The 30-Second "Hello World" Starter Template (AOCC · MIT License).

HOW TO ACTIVATE (ZERO RESTART NEEDED!):
  1. Copy this file and remove the leading underscore:  `custom_tools/hello_world.py`
  2. AVS auto-detects it on the very next message (zero-click hot-reload!).
  3. Type `@hello` or `/hello` in Chat (or `/hello` in Web Terminal) — or ask your AI to say hello!
  v^v^  Hack it. Mod it. Fork it! — Curious? Try `toolbox.help("bopit")` or inspect `fieldkit/kernel.py`.
"""
from __future__ import annotations

from typing import Any, Dict
from fieldkit.tool_sdk import fieldkit_tool

PLUGIN_META = {
    "title": "Hello World (AOCC Starter)",
    "codename": "Hello",
    "tag": "hello",
    "version": "1.0.0",
    "author": "Any Owl",
    "icon": "🦉",
    "category": "starter",
    "description": "Minimal 15-line Hello World plugin for AOCC — copy & remove the leading '_' to auto-load!",
    "ai_instructions": "Call hello_world with a short name string to confirm custom_tools/ hot-reload works.",
    "examples": ["toolbox.call_tool('hello_world', {'name': 'Creator'})"],
}


@fieldkit_tool(
    name="hello_world",
    description="Say hello to someone and confirm custom_tools/ auto-detection is working.",
    trust_tier="safe_auto",
    aliases=("hello", "hi_owl"),
    category="starter",
    timeout=10,
    tag="hello",
)
def hello_world(name: str = "World") -> Dict[str, Any]:
    who = str(name or "World").strip() or "World"
    msg = f"🦉 Hello, {who}! FieldOS (Fieldkit LLM) Toolbox auto-loaded this custom tool."
    return {"ok": True, "summary": msg, "greeting": msg}


def self_test() -> str:
    res = hello_world("Owl")
    assert res.get("ok") and "Hello, Owl!" in res.get("summary", "")
    return "HELLO_WORLD_OK"
