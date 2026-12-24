"""
fieldkit/toolbox.py — Unified FieldOS tool manifest, progressive help & OpenAI schema helper.
v^v^  Hack it. Mod it. Fork it! — Try `toolbox.help("bopit")` or open `fieldkit/kernel.py`.
"""
from typing import Any, Dict, Iterable, List, Optional

from fieldkit import kernel


class _UnifiedToolbox:
    """Provides FieldOS progressive branch help, dashboard metadata, surgical hints & OpenAI schemas."""

    def __init__(self) -> None:
        self._topics: Dict[str, str] = {
            "files": "toolbox.files.list('') | toolbox.files.read('path') | toolbox.files.write('path', 'text') | toolbox.files.write_desktop('name.txt', 'text')",
            "cloud": "toolbox.cloud.hosts() | toolbox.cloud.share('path', host='auto', expire='24h') | toolbox.cloud.drops() | toolbox.cloud.browse('host')",
            "search": "toolbox.search.web('keywords') | toolbox.search.open('https://...') | toolbox.search.docs('topic') | toolbox.search.weather()",
            "memory": "toolbox.memory.profile() | toolbox.memory.save(cat, fact) | toolbox.memory.lore('kw') | toolbox.memory.workspace_query('q')",
            "manager": "toolbox.manager.models() | toolbox.manager.preflight() | toolbox.manager.settings() | toolbox.manager.toggle(k, v) | toolbox.manager.jobs()",
            "media": "toolbox.media.spotify('play', 'song') | toolbox.media.image('prompt') | toolbox.media.music('prompt', duration=8)",
            "system": "toolbox.system.pc_info() | toolbox.system.browser(...) | toolbox.system.osworld('list_windows') | toolbox.system.mcp_status()",
        }

    def branches(self) -> List[str]:
        return kernel.list_branch_names()

    def help_text(self, topic: str = "", allowed_branches: Optional[Iterable[str]] = None) -> str:
        return kernel.format_progressive_help(topic, allowed_branches=allowed_branches)

    def dashboard(self, **kwargs: Any) -> str:
        return kernel.build_dashboard(**kwargs)

    def repair_hint(self, error_or_output: Any, branch_hint: str = "") -> str:
        return kernel.build_surgical_repair_hint(error_or_output, branch_hint=branch_hint)

    def openai_schemas(self) -> List[dict]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "run_workbench",
                    "description": "Execute Python code inside Fieldkit LLM's Workbench with the pre-imported `toolbox` (FieldOS) and `vault` bridges.",
                    "parameters": {
                        "type": "object",
                        "properties": {"code": {"type": "string"}},
                        "required": ["code"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Search the live web using zero-key multi-engine search.",
                    "parameters": {
                        "type": "object",
                        "properties": {"query": {"type": "string"}},
                        "required": ["query"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_weather",
                    "description": "Fetch live weather and 2-day forecast for the user's saved location or a specified city.",
                    "parameters": {
                        "type": "object",
                        "properties": {"location": {"type": "string"}},
                        "required": [],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "get_pc_info",
                    "description": "Retrieve live host PC hostname, OS, RAM, active brain, and installed Python libraries.",
                    "parameters": {"type": "object", "properties": {}, "required": []},
                },
            },
        ]


toolbox = _UnifiedToolbox()
