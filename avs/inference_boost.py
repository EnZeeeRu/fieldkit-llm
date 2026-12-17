"""
avs/inference_boost.py — Lazy GBNF Constrained Decoding & Small-LLM Structured Tool Bridge (v11.2.0).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

LAZY_TOOL_TRIGGERS: Tuple[str, ...] = (
    "<tool_call>",
    '{"action":',
    '{"tool":',
    '{"name":',
)

TOOL_CALL_GBNF = "\n".join((
    r'root        ::= ws tool-call ws',
    r'tool-call   ::= "{" ws "\"action\"" ws ":" ws string ws "," ws "\"args\"" ws ":" ws object ws "}"'
    r' | "{" ws "\"tool\"" ws ":" ws string ws "," ws "\"arguments\"" ws ":" ws object ws "}"'
    r' | "{" ws "\"name\"" ws ":" ws string ws "," ws "\"arguments\"" ws ":" ws object ws "}"',
    r'object      ::= "{" ws ( pair ( ws "," ws pair )* )? ws "}"',
    r'pair        ::= string ws ":" ws value',
    r'array       ::= "[" ws ( value ( ws "," ws value )* )? ws "]"',
    r'value       ::= string | number | object | array | "true" | "false" | "null"',
    r'string      ::= "\"" ( [^"\\\x7f\x00-\x1f] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F]{4}) )* "\""',
    r'number      ::= "-"? ("0" | [1-9] [0-9]*) ("." [0-9]+)? ([eE] [+-]? [0-9]+)?',
    r'ws          ::= [ \t\n\r]*',
))

_SAFE_IDENT_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")


def load_tools_schema(base_dir: Optional[Path] = None) -> Dict[str, Any]:
    root = Path(base_dir).resolve() if base_dir is not None else Path(__file__).resolve().parent.parent
    sp = root / "avs" / "schemas" / "tools.json"
    if sp.is_file():
        try:
            obj = json.loads(sp.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    return {"title": "Fieldkit LLM FieldOS Tool Call Payload", "type": "object", "required": ["action", "args"]}


def build_lazy_gbnf_payload(
    *,
    enabled: bool = True,
    engine: str = "native_sidecar",
    triggers: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Builds lazy-grammar request fields for llama-server or llama-cpp-python (tool calls only)."""
    if not enabled:
        return {"enabled": False, "engine": engine, "params": {}}
    trig_list = list(triggers or LAZY_TOOL_TRIGGERS)
    if engine == "native_sidecar":
        return {
            "enabled": True,
            "engine": "native_sidecar",
            "params": {
                "grammar": TOOL_CALL_GBNF,
                "grammar_lazy": True,
                "grammar_triggers": [{"type": 0, "value": t} for t in trig_list],
            },
        }
    return {
        "enabled": True,
        "engine": "embedded_python",
        "params": {
            "grammar_text": TOOL_CALL_GBNF,
            "grammar_lazy": True,
            "grammar_triggers": trig_list,
        },
    }


def validate_tool_call_json(raw_json: str) -> Tuple[bool, Dict[str, Any], str]:
    """Validates a decoded tool-call JSON payload (action/args, tool/arguments, or name/arguments)."""
    try:
        obj = json.loads(str(raw_json or "").strip())
    except Exception as exc:
        return False, {}, f"Invalid JSON: {exc}"
    if not isinstance(obj, dict):
        return False, {}, "Tool payload must be a JSON object."
    act = obj.get("action") or obj.get("tool") or obj.get("name")
    args = obj.get("args") if "args" in obj else (obj.get("arguments") if "arguments" in obj else obj.get("parameters"))
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except Exception:
            args = None
    if not isinstance(act, str) or not act.strip():
        return False, {}, "Missing non-empty 'action' / 'tool' / 'name' string."
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return False, {}, "Tool arguments must be a JSON object."
    return True, {"action": act.strip(), "args": args}, ""


def fieldos_action_to_workbench_code(action: str, args: Dict[str, Any], allowed_branches: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """Translates a dotted FieldOS action (`search.web` or `toolbox.files.read`) into safe Workbench code."""
    clean = str(action or "").strip()
    if clean.startswith("toolbox."):
        clean = clean[8:]
    if "." not in clean:
        return None
    branch, method = clean.split(".", 1)
    if not (_SAFE_IDENT_RE.match(branch) and _SAFE_IDENT_RE.match(method)):
        return None
    if allowed_branches is not None and branch not in allowed_branches:
        return None
    safe_args = {str(k): v for k, v in (args or {}).items() if _SAFE_IDENT_RE.match(str(k))}
    return f"print(toolbox.{branch}.{method}(**{json.dumps(safe_args, ensure_ascii=False)}))"


def run_self_test() -> str:
    schema = load_tools_schema()
    assert schema.get("type") == "object" and "action" in (schema.get("required") or [])
    p_sc = build_lazy_gbnf_payload(enabled=True, engine="native_sidecar")
    assert p_sc["enabled"] and p_sc["params"]["grammar_lazy"] is True and len(p_sc["params"]["grammar_triggers"]) >= 3
    p_off = build_lazy_gbnf_payload(enabled=False)
    assert not p_off["enabled"] and p_off["params"] == {}
    ok, parsed, err = validate_tool_call_json('{"action": "files.list", "args": {"query": "."}}')
    assert ok and parsed["action"] == "files.list" and not err
    ok_nm, parsed_nm, _ = validate_tool_call_json('{"name": "search.web", "arguments": {"query": "fieldkit"}}')
    assert ok_nm and parsed_nm["action"] == "search.web"
    wb = fieldos_action_to_workbench_code("files.list", {"query": "."})
    assert wb is not None and "toolbox.files.list(" in wb
    assert fieldos_action_to_workbench_code("__import__.os", {}) is None
    bad_ok, _, _ = validate_tool_call_json('{"action": "", "args": []}')
    assert not bad_ok
    return "INFERENCE_BOOST_SELFTEST_OK"
