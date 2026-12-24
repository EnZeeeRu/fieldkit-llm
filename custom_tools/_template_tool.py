"""
custom_tools/_template_tool.py — Starter Template for FieldOS (Fieldkit LLM v10.0.0 Ether) Native Plugins.
Files starting with `_` are ignored by auto-loader. Copy and rename this file (e.g. `my_tool.py`)
to make AVS auto-detect and hot-load it immediately!
"""
from __future__ import annotations

from typing import Any, Dict
from fieldkit.tool_sdk import fieldkit_tool, get_toolbox

PLUGIN_META = {
    "title": "Starter Greeter Plugin",
    "codename": "Feather",
    "tag": "feather",
    "version": "1.0.0",
    "author": "Your Name",
    "icon": "🛠️",
    "category": "utility",
    "description": "Minimal copy-paste plugin showing @fieldkit_tool, Tier 1 CONFIG_SCHEMA, on-demand ai_instructions, and self_test().",
    "ai_instructions": "Pass the user's name to greet_user; keep the reply warm and concise. (Loaded on-demand via toolbox.help() or @feather — never bloats the base prompt.)",
    "examples": ["toolbox.call_tool('greet_user', {'name': 'Creator'})"],
}

CONFIG_SCHEMA = [
    {"key": "greeting_prefix", "type": "text", "label": "Greeting Prefix", "default": "Hey there"},
    {"key": "uppercase", "type": "toggle", "label": "SHOUT MODE", "default": False},
]


@fieldkit_tool(
    name="greet_user",
    description="Return a friendly customized greeting using this plugin's saved configuration.",
    trust_tier="safe_auto",
    aliases=("hello_plugin",),
    category="utility",
    timeout=15,
    tag="feather",
)
def greet_user(name: str = "Creator", toolbox: Any = None) -> Dict[str, Any]:
    v = toolbox or get_toolbox()
    cfg = v.plugin_config("my_tool") if (v and hasattr(v, "plugin_config")) else {"greeting_prefix": "Hey there", "uppercase": False}
    msg = f"{cfg.get('greeting_prefix', 'Hey there')}, {name}!"
    if cfg.get("uppercase"):
        msg = msg.upper()
    return {"ok": True, "summary": msg, "greeting": msg}


def self_test() -> str:
    out = greet_user("Owl")
    assert out.get("ok") and "Owl" in out.get("summary", "")
    return "TEMPLATE_SELF_TEST_OK"


# Optional v8.1.0 Lifecycle Hooks (uncomment to intercept prompt building, tool results, or replies):
# def _before_prompt(ctx: Dict[str, Any]) -> Dict[str, Any]:
#     return {"extra_context": ""}
# HOOKS = {"before_prompt_build": _before_prompt, "after_model_reply": None, "on_tool_result": None}
