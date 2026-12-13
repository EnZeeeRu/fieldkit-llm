"""Minimal MYOF example tool: responds to `@hello` in chat or `custom_tool('hello', 'name')`."""
TOOL_META = {
    "name": "hello_fork_tool",
    "command": "hello",
    "description": "Minimal Hello-World MYOF tool example.",
    "trust_tier": "safe_auto",
}


def run(args: str = "", **_kwargs) -> str:
    who = (args or "").strip() or "Creator"
    return f"Hello {who}! Your custom MYOF tool is running cleanly inside ArVOS."
