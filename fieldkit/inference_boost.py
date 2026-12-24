"""
fieldkit/inference_boost.py — Lazy GBNF Constrained Decoding & Small-LLM Structured Tool Bridge (v11.2.4).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import ast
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
    sp = root / "fieldkit" / "schemas" / "tools.json"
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


def _auto_close_truncated_json(raw_text: str) -> str:
    """Safely closes unterminated quotes, arrays, and objects when a small LLM hits max_tokens mid-tool-call."""
    s = str(raw_text or "").strip()
    if not s or not s.startswith("{"):
        return s
    in_str = False
    esc = False
    stack: List[str] = []
    for ch in s[:16384]:
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            stack.append("}")
        elif ch == "[":
            stack.append("]")
        elif ch in ("}", "]") and stack and stack[-1] == ch:
            stack.pop()
    out = s
    if in_str:
        out = out + '"'
    out = re.sub(r",\s*$", "", out)
    if stack:
        out = out + "".join(reversed(stack))
    return out


def _parse_relaxed_tool_dict(raw_text: str) -> Tuple[Optional[Any], str]:
    """Parses strict JSON, then tries trailing-comma cleanup, truncated-brace repair, and safe ast.literal_eval."""
    s = str(raw_text or "").strip()
    if not s:
        return None, "Empty payload."
    try:
        return json.loads(s), ""
    except Exception as exc_first:
        repaired = re.sub(r",\s*([}\]])", r"\1", s)
        for cand in (repaired, _auto_close_truncated_json(repaired)):
            try:
                return json.loads(cand), ""
            except Exception:
                pass
            try:
                return ast.literal_eval(cand), ""
            except Exception:
                pass
        return None, f"Invalid JSON: {exc_first}"


def validate_tool_call_json(raw_json: str) -> Tuple[bool, Dict[str, Any], str]:
    """Validates a decoded tool-call JSON payload (action/args, tool/arguments, or name/arguments)."""
    obj, err = _parse_relaxed_tool_dict(raw_json)
    if err:
        return False, {}, err
    if not isinstance(obj, dict):
        return False, {}, "Tool payload must be a JSON object."
    act = obj.get("action") or obj.get("tool") or obj.get("name")
    args = obj.get("args") if "args" in obj else (obj.get("arguments") if "arguments" in obj else obj.get("parameters"))
    if isinstance(args, str):
        parsed_args, args_err = _parse_relaxed_tool_dict(args)
        args = parsed_args if not args_err else None
    if not isinstance(act, str) or not act.strip():
        return False, {}, "Missing non-empty 'action' / 'tool' / 'name' string."
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return False, {}, "Tool arguments must be a JSON object."
    clean_act = act.strip()
    if "::" not in clean_act:
        clean_act = clean_act.lower()
    return True, {"action": clean_act, "args": args}, ""


def fieldos_action_to_workbench_code(action: str, args: Dict[str, Any], allowed_branches: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """Translates a dotted FieldOS (`search.web`, `toolbox.files.read`) or `vault.<method>` action into safe Workbench code."""
    clean = str(action or "").strip().lower()
    safe_args = {str(k): v for k, v in (args or {}).items() if _SAFE_IDENT_RE.match(str(k))}
    if clean.startswith("vault."):
        v_method = clean[6:]
        if "." not in v_method and _SAFE_IDENT_RE.match(v_method):
            return f"print(vault.{v_method}(**{json.dumps(safe_args, ensure_ascii=False)}))"
        return None
    if clean.startswith("toolbox."):
        clean = clean[8:]
    if "." not in clean:
        return None
    branch, method = clean.split(".", 1)
    if not (_SAFE_IDENT_RE.match(branch) and _SAFE_IDENT_RE.match(method)):
        return None
    if allowed_branches is not None and branch not in allowed_branches:
        return None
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
    ok_sq, parsed_sq, _ = validate_tool_call_json("{'tool': 'Search.Web', 'arguments': {'query': 'fieldkit',}}")
    assert ok_sq and parsed_sq["action"] == "search.web"
    wb = fieldos_action_to_workbench_code("files.list", {"query": "."})
    assert wb is not None and "toolbox.files.list(" in wb
    wb_v = fieldos_action_to_workbench_code("vault.pc_info", {})
    assert wb_v is not None and "vault.pc_info(" in wb_v
    assert fieldos_action_to_workbench_code("__import__.os", {}) is None
    ok_tr, parsed_tr, _ = validate_tool_call_json('{"action": "files.list", "args": {"query": "lore')
    assert ok_tr and parsed_tr["action"] == "files.list" and parsed_tr["args"]["query"] == "lore"
    bad_ok, _, _ = validate_tool_call_json('{"action": "", "args": []}')
    assert not bad_ok
    return "INFERENCE_BOOST_SELFTEST_OK"
