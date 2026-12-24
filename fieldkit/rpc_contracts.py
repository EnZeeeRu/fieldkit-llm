"""
fieldkit/rpc_contracts.py — Single-Source-of-Truth RPC & Error Contract Validator, Generator & CI Parity Gate (AVS-860-02).

100% Python Standard Library (zero mandatory external deps; optional Pydantic-compatible JSON Schema export).

Source of truth: `fieldkit/schemas/rpc_contracts.json`
Generated artifacts:
  - `fieldkit/ui/rpc_contracts.js`       (Runtime frontend JS contract metadata + request/response validators)
  - `fieldkit/schemas/rpc_contracts.d.ts` (TypeScript interface definitions for every RPC method & ERR-01..ERR-22)

Runtime & CI Guarantees:
  1. `get_predetermined_errors()` serves canonical `ERR-01`..`ERR-22` directly from `fieldkit/schemas/rpc_contracts.json`.
  2. `validate_rpc_request(action, args)` rejects unknown RPC actions, undocumented parameters
     (`additionalProperties: false`), missing required params, and mismatched parameter types.
  3. `validate_rpc_response(action, resp)` enforces canonical `{ok: bool, result/error}` return shapes.
  4. `run_parity_audit(repo_root)` fails the build on:
     - Any undocumented RPC action or undocumented `args.get(...)` parameter in `execute_workbench_rpc_action()`
     - Any `_rpc()` / `_rpc_long()` shim call using an unknown action or undocumented parameter key
     - Any drift between `fieldkit/schemas/rpc_contracts.json` and generated `fieldkit/ui/rpc_contracts.js` / `.d.ts`
     - Any missing `_LiveInProcessVault` method in `WORKBENCH_HELP_TOPICS` (100% tool discovery coverage)
     - Any drift in `ERR-01`..`ERR-22` error definitions

CLI: `python -m fieldkit.rpc_contracts [selftest | audit | generate]`
"""
from __future__ import annotations

import ast
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parent / "schemas" / "rpc_contracts.json"

_SCHEMA_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def load_contracts_schema(schema_path: Optional[Path] = None) -> Dict[str, Any]:
    p = Path(schema_path or DEFAULT_SCHEMA_PATH).resolve()
    mtime = p.stat().st_mtime
    key = str(p)
    cached = _SCHEMA_CACHE.get(key)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "rpc_methods" not in data or "errors" not in data:
        raise ValueError(f"Invalid RPC contracts schema at {p}")
    _SCHEMA_CACHE[key] = (mtime, data)
    return data


def get_predetermined_errors(schema_path: Optional[Path] = None) -> Dict[str, Dict[str, str]]:
    """Returns a fresh copy of the canonical ERR-01..ERR-22 dictionary from rpc_contracts.json."""
    return copy.deepcopy(load_contracts_schema(schema_path).get("errors") or {})


def get_rpc_method_contract(action: str, schema_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    act = str(action or "").strip().lower()
    methods = load_contracts_schema(schema_path).get("rpc_methods") or {}
    return methods.get(act)


def _matches_json_type(value: Any, expected_type: str, nullable: bool = False) -> bool:
    if value is None:
        return bool(nullable or expected_type in ("any", "null"))
    et = str(expected_type or "any").lower()
    if et == "any":
        return True
    if et == "string":
        return isinstance(value, str)
    if et == "boolean":
        return isinstance(value, bool)
    if et == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if et == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if et == "array":
        return isinstance(value, (list, tuple))
    if et == "object":
        return isinstance(value, dict)
    if et == "null":
        return value is None
    return True


def validate_rpc_request(
    action: str,
    args: Any,
    *,
    strict_unknown: bool = True,
    schema_path: Optional[Path] = None,
) -> Tuple[bool, List[str]]:
    """
    Validates an incoming `/workbench/rpc` request against `fieldkit/schemas/rpc_contracts.json`.
    Rejects unknown actions, non-dict args, missing required params, undocumented params, and type mismatches.
    """
    errors: List[str] = []
    act = str(action or "").strip().lower()
    contract = get_rpc_method_contract(act, schema_path=schema_path)
    if contract is None:
        return False, [f"Unknown RPC action '{act}' (not declared in fieldkit/schemas/rpc_contracts.json)."]

    if args is None:
        args_dict: Dict[str, Any] = {}
    elif isinstance(args, dict):
        args_dict = args
    else:
        return False, [f"RPC '{act}' args must be an object/dict, got {type(args).__name__}."]

    req_schema = contract.get("request") or {}
    props = req_schema.get("properties") or {}
    required = req_schema.get("required") or []

    for req_k in required:
        if req_k not in args_dict or args_dict[req_k] is None:
            errors.append(f"RPC '{act}' missing required parameter '{req_k}'.")

    if strict_unknown and req_schema.get("additionalProperties") is False:
        unknown = sorted(set(args_dict.keys()) - set(props.keys()))
        for uk in unknown:
            errors.append(f"RPC '{act}' received undocumented parameter '{uk}'.")

    for k, v in args_dict.items():
        if k not in props:
            continue
        pdef = props[k] if isinstance(props[k], dict) else {}
        expected_t = str(pdef.get("type") or "any")
        nullable = bool(pdef.get("nullable", False))
        # Allow None for optional parameters that carry a default or nullable=True
        if v is None and (nullable or ("default" in pdef) or (k not in required)):
            continue
        if not _matches_json_type(v, expected_t, nullable=nullable):
            errors.append(
                f"RPC '{act}' parameter '{k}' expected type '{expected_t}', got {type(v).__name__}."
            )

    return len(errors) == 0, errors


def validate_rpc_response(
    action: str,
    response: Any,
    *,
    schema_path: Optional[Path] = None,
) -> Tuple[bool, List[str]]:
    """
    Validates a `/workbench/rpc` response dict against the canonical response contract.
    Fails on missing `ok` boolean, mismatched return shape, or non-string `error`.
    """
    errors: List[str] = []
    act = str(action or "").strip().lower()
    if not isinstance(response, dict):
        return False, [f"RPC '{act}' response must be a dict, got {type(response).__name__}."]

    if "ok" not in response or not isinstance(response["ok"], bool):
        errors.append(f"RPC '{act}' response missing boolean 'ok' field.")

    if "error" in response and response["error"] is not None and not isinstance(response["error"], str):
        errors.append(f"RPC '{act}' response 'error' field must be string or null, got {type(response['error']).__name__}.")

    contract = get_rpc_method_contract(act, schema_path=schema_path)
    if contract is None:
        # Unknown action responses must be ok=False with an error string
        if response.get("ok") is not False or not response.get("error"):
            errors.append(f"Unknown RPC action '{act}' must return {{ok: false, error: '...'}}.")
        return len(errors) == 0, errors

    if response.get("ok") is True:
        if "result" not in response:
            errors.append(f"RPC '{act}' ok=True response missing 'result' field.")
        else:
            resp_props = (contract.get("response") or {}).get("properties") or {}
            res_def = resp_props.get("result") or {}
            res_t = str(res_def.get("type") or "any")
            res_null = bool(res_def.get("nullable", True))
            if not _matches_json_type(response["result"], res_t, nullable=res_null):
                errors.append(
                    f"RPC '{act}' response 'result' expected type '{res_t}', got {type(response['result']).__name__}."
                )
    else:
        if not response.get("error") and not response.get("result"):
            errors.append(f"RPC '{act}' ok=False response must provide 'error' or 'result' detail.")

    return len(errors) == 0, errors


def _json_type_to_ts(prop_def: Dict[str, Any]) -> str:
    t = str((prop_def or {}).get("type") or "any").lower()
    mapping = {
        "string": "string",
        "integer": "number",
        "number": "number",
        "boolean": "boolean",
        "array": "unknown[]",
        "object": "Record<string, unknown>",
        "any": "unknown",
        "null": "null",
    }
    ts_t = mapping.get(t, "unknown")
    if prop_def.get("nullable") and ts_t != "unknown" and ts_t != "null":
        ts_t = f"{ts_t} | null"
    return ts_t


def _to_pascal(name: str) -> str:
    return "".join(part.capitalize() for part in re.split(r"[^a-zA-Z0-9]+", str(name)) if part)


def generate_typescript_defs(schema: Dict[str, Any]) -> str:
    """Deterministically generates TypeScript `.d.ts` definitions from `fieldkit/schemas/rpc_contracts.json`."""
    lines: List[str] = [
        "// AUTO-GENERATED from fieldkit/schemas/rpc_contracts.json — DO NOT EDIT MANUALLY.",
        "// Regenerate via: python -m fieldkit.rpc_contracts generate",
        "",
        f"export const AVS_RPC_SCHEMA_VERSION = {json.dumps(str(schema.get('schema_version') or '1.0.0'))} as const;",
        "",
    ]

    # Error code union & card interface
    errors_map = schema.get("errors") or {}
    err_codes = [str(v.get("code") or "") for v in errors_map.values() if v.get("code")]
    err_keys = list(errors_map.keys())
    lines.append("export type AvsErrorCode = " + " | ".join(json.dumps(c) for c in err_codes) + ";")
    lines.append("export type AvsErrorKey = " + " | ".join(json.dumps(k) for k in err_keys) + ";")
    lines.append("")
    lines.extend([
        "export interface AvsErrorCard {",
        "  code: AvsErrorCode | string;",
        "  title: string;",
        "  source: string;",
        "  message: string;",
        "  fix: string;",
        "  detail: string;",
        "  correlation_id: string;",
        "  timestamp: string;",
        "  ts: string;",
        "}",
        "",
    ])

    methods = schema.get("rpc_methods") or {}
    lines.append("export type AvsRpcAction = " + " | ".join(json.dumps(k) for k in sorted(methods.keys())) + ";")
    lines.append("")

    for act in sorted(methods.keys()):
        mdef = methods[act]
        pascal = _to_pascal(act)
        req_props = (mdef.get("request") or {}).get("properties") or {}
        req_needed = set((mdef.get("request") or {}).get("required") or [])
        lines.append(f"export interface Rpc{pascal}Args {{")
        for pk in sorted(req_props.keys()):
            opt = "" if pk in req_needed else "?"
            lines.append(f"  {pk}{opt}: {_json_type_to_ts(req_props[pk])};")
        lines.append("}")
        res_prop = ((mdef.get("response") or {}).get("properties") or {}).get("result") or {"type": "any"}
        lines.append(f"export interface Rpc{pascal}Response {{")
        lines.append("  ok: boolean;")
        lines.append(f"  result?: {_json_type_to_ts(res_prop)};")
        lines.append("  error?: string | null;")
        lines.append("  data?: unknown;")
        lines.append("  contract_errors?: string[];")
        lines.append("}")
        lines.append("")

    lines.append("export interface AvsRpcMethodMap {")
    for act in sorted(methods.keys()):
        pascal = _to_pascal(act)
        lines.append(f"  {json.dumps(act)}: {{ args: Rpc{pascal}Args; response: Rpc{pascal}Response }};")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def generate_frontend_js(schema: Dict[str, Any]) -> str:
    """Deterministically generates `fieldkit/ui/rpc_contracts.js` from `fieldkit/schemas/rpc_contracts.json`."""
    compact_methods: Dict[str, Any] = {}
    for act in sorted((schema.get("rpc_methods") or {}).keys()):
        mdef = schema["rpc_methods"][act]
        req = mdef.get("request") or {}
        props_out = {}
        for pk, pdef in sorted((req.get("properties") or {}).items()):
            props_out[pk] = {
                "type": str(pdef.get("type") or "any"),
                "nullable": bool(pdef.get("nullable", False)),
            }
        res_t = str((((mdef.get("response") or {}).get("properties") or {}).get("result") or {}).get("type") or "any")
        compact_methods[act] = {
            "trust_tier": str(mdef.get("trust_tier") or "safe_auto"),
            "timeout_sec": int(mdef.get("timeout_sec") or 30),
            "required": list(req.get("required") or []),
            "properties": props_out,
            "result_type": res_t,
        }

    payload = {
        "schema_version": str(schema.get("schema_version") or "1.0.0"),
        "rpc_endpoint": str(schema.get("rpc_endpoint") or "/workbench/rpc"),
        "errors": schema.get("errors") or {},
        "rpc_methods": compact_methods,
    }
    payload_json = json.dumps(payload, indent=2, ensure_ascii=False)

    return (
        "// AUTO-GENERATED from fieldkit/schemas/rpc_contracts.json — DO NOT EDIT MANUALLY.\n"
        "// Regenerate via: python -m fieldkit.rpc_contracts generate\n"
        "(function () {\n"
        "  'use strict';\n"
        f"  const CONTRACTS = {payload_json};\n\n"
        "  function _matchesType(val, expectedType, nullable) {\n"
        "    if (val === null || val === undefined) return Boolean(nullable || expectedType === 'any' || expectedType === 'null');\n"
        "    const et = String(expectedType || 'any').toLowerCase();\n"
        "    if (et === 'any') return true;\n"
        "    if (et === 'string') return typeof val === 'string';\n"
        "    if (et === 'boolean') return typeof val === 'boolean';\n"
        "    if (et === 'integer') return typeof val === 'number' && Number.isInteger(val);\n"
        "    if (et === 'number') return typeof val === 'number' && !Number.isNaN(val);\n"
        "    if (et === 'array') return Array.isArray(val);\n"
        "    if (et === 'object') return typeof val === 'object' && !Array.isArray(val);\n"
        "    return true;\n"
        "  }\n\n"
        "  function validateAvsRpcRequest(action, args) {\n"
        "    const act = String(action || '').trim().toLowerCase();\n"
        "    const spec = CONTRACTS.rpc_methods[act];\n"
        "    const errs = [];\n"
        "    if (!spec) return { ok: false, errors: ['Unknown RPC action: ' + act] };\n"
        "    const obj = (args === null || args === undefined) ? {} : args;\n"
        "    if (typeof obj !== 'object' || Array.isArray(obj)) {\n"
        "      return { ok: false, errors: ['RPC args must be a plain object'] };\n"
        "    }\n"
        "    const props = spec.properties || {};\n"
        "    const req = spec.required || [];\n"
        "    for (let i = 0; i < req.length; i += 1) {\n"
        "      const rk = req[i];\n"
        "      if (!(rk in obj) || obj[rk] === null || obj[rk] === undefined) {\n"
        "        errs.push('Missing required parameter: ' + rk);\n"
        "      }\n"
        "    }\n"
        "    const keys = Object.keys(obj);\n"
        "    for (let i = 0; i < keys.length; i += 1) {\n"
        "      const k = keys[i];\n"
        "      if (!(k in props)) {\n"
        "        errs.push('Undocumented parameter: ' + k);\n"
        "        continue;\n"
        "      }\n"
        "      const pdef = props[k];\n"
        "      if (obj[k] !== null && obj[k] !== undefined && !_matchesType(obj[k], pdef.type, pdef.nullable)) {\n"
        "        errs.push('Parameter ' + k + ' expected ' + pdef.type);\n"
        "      }\n"
        "    }\n"
        "    return { ok: errs.length === 0, errors: errs };\n"
        "  }\n\n"
        "  function validateAvsRpcResponse(action, resp) {\n"
        "    const act = String(action || '').trim().toLowerCase();\n"
        "    const spec = CONTRACTS.rpc_methods[act];\n"
        "    const errs = [];\n"
        "    if (!resp || typeof resp !== 'object' || Array.isArray(resp)) {\n"
        "      return { ok: false, errors: ['RPC response must be an object'] };\n"
        "    }\n"
        "    if (typeof resp.ok !== 'boolean') errs.push('Response missing boolean ok field');\n"
        "    if (resp.ok === true && spec) {\n"
        "      if (!('result' in resp)) errs.push('Response missing result field');\n"
        "      else if (!_matchesType(resp.result, spec.result_type, true)) {\n"
        "        errs.push('Response result expected ' + spec.result_type);\n"
        "      }\n"
        "    }\n"
        "    return { ok: errs.length === 0, errors: errs };\n"
        "  }\n\n"
        "  function getAvsErrorMeta(codeOrKey) {\n"
        "    const q = String(codeOrKey || '').trim();\n"
        "    if (!q) return null;\n"
        "    if (CONTRACTS.errors[q]) return CONTRACTS.errors[q];\n"
        "    const vals = Object.values(CONTRACTS.errors);\n"
        "    for (let i = 0; i < vals.length; i += 1) {\n"
        "      if (vals[i] && vals[i].code === q) return vals[i];\n"
        "    }\n"
        "    return null;\n"
        "  }\n\n"
        "  window.AVS_RPC_CONTRACTS = Object.freeze(CONTRACTS);\n"
        "  window.AVS_ERROR_CODES = Object.freeze(CONTRACTS.errors);\n"
        "  window.validateAvsRpcRequest = validateAvsRpcRequest;\n"
        "  window.validateAvsRpcResponse = validateAvsRpcResponse;\n"
        "  window.getAvsErrorMeta = getAvsErrorMeta;\n"
        "})();\n"
    )


def sync_generated_artifacts(repo_root: Path) -> Dict[str, str]:
    root = Path(repo_root).resolve()
    schema_path = root / "fieldkit" / "schemas" / "rpc_contracts.json"
    schema = load_contracts_schema(schema_path)

    js_path = root / "fieldkit" / "ui" / "rpc_contracts.js"
    ts_path = root / "fieldkit" / "schemas" / "rpc_contracts.d.ts"

    js_src = generate_frontend_js(schema)
    ts_src = generate_typescript_defs(schema)

    js_path.parent.mkdir(parents=True, exist_ok=True)
    ts_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.write_text(js_src, encoding="utf-8", newline="\n")
    ts_path.write_text(ts_src, encoding="utf-8", newline="\n")
    return {"js": str(js_path), "ts": str(ts_path)}


def _extract_dispatcher_contracts(server_src: str) -> Dict[str, List[str]]:
    """AST-extracts every RPC action and every `args.get('...')` parameter from `execute_workbench_rpc_action`."""
    tree = ast.parse(server_src, filename="assistant_server.py")
    rpc_fn = next(
        (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "execute_workbench_rpc_action"),
        None,
    )
    if rpc_fn is None:
        return {}
    top_if = next(
        (
            s for s in rpc_fn.body
            if isinstance(s, ast.If)
            and isinstance(s.test, ast.Compare)
            and isinstance(s.test.left, ast.Name)
            and s.test.left.id == "act"
        ),
        None,
    )
    out: Dict[str, List[str]] = {}
    cur = top_if
    while isinstance(cur, ast.If):
        act_name = None
        if isinstance(cur.test, ast.Compare) and isinstance(cur.test.left, ast.Name) and cur.test.left.id == "act":
            if cur.test.comparators and isinstance(cur.test.comparators[0], ast.Constant):
                act_name = str(cur.test.comparators[0].value)
        arg_keys = set()
        for sub in ast.walk(ast.Module(body=cur.body, type_ignores=[])):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id == "args"
                and sub.func.attr == "get"
                and sub.args
                and isinstance(sub.args[0], ast.Constant)
                and isinstance(sub.args[0].value, str)
            ):
                arg_keys.add(sub.args[0].value)
        if act_name:
            out[act_name] = sorted(arg_keys)
        if len(cur.orelse) == 1 and isinstance(cur.orelse[0], ast.If):
            cur = cur.orelse[0]
        else:
            break
    return out


def _extract_shim_rpc_calls(src: str) -> List[Tuple[str, List[str]]]:
    """Extracts `_rpc('act', {'k': ...})` and `_rpc_long('act', {'k': ...})` calls from shim source."""
    calls: List[Tuple[str, List[str]]] = []
    # Match dict literal keys in _rpc('act', { ... })
    for m in re.finditer(r"_rpc(?:_long)?\(\s*['\"]([a-zA-Z0-9_]+)['\"]\s*,\s*\{([^}]*)\}", src):
        act = m.group(1)
        keys = re.findall(r"['\"]([a-zA-Z0-9_]+)['\"]\s*:", m.group(2))
        calls.append((act, sorted(set(keys))))
    return calls


def run_parity_audit(repo_root: Path) -> Dict[str, Any]:
    """
    Full automated CI parity audit for AVS-860-02:
      1. Schema <-> execute_workbench_rpc_action() actions & every parameter key
      2. Schema <-> workbench/Aries RPC shim calls
      3. Schema <-> generated frontend fieldkit/ui/rpc_contracts.js & fieldkit/schemas/rpc_contracts.d.ts
      4. Schema <-> ERR-01..ERR-22 registry completeness
      5. 100% _LiveInProcessVault <-> WORKBENCH_HELP_TOPICS discovery coverage
    """
    root = Path(repo_root).resolve()
    schema_path = root / "fieldkit" / "schemas" / "rpc_contracts.json"
    schema = load_contracts_schema(schema_path)
    issues: List[str] = []

    methods = schema.get("rpc_methods") or {}
    errors_map = schema.get("errors") or {}

    # 1. Error codes ERR-01..ERR-22 completeness
    expected_codes = {f"ERR-{i:02d}" for i in range(1, 23)}
    actual_codes = {str(v.get("code") or "") for v in errors_map.values()}
    if expected_codes != actual_codes:
        issues.append(f"Error code mismatch: missing={sorted(expected_codes - actual_codes)}, extra={sorted(actual_codes - expected_codes)}")

    # 2. Backend dispatcher parity (action names & parameter keys)
    srv_src = (root / "assistant_server.py").read_text(encoding="utf-8")
    disp = _extract_dispatcher_contracts(srv_src)
    schema_acts = set(methods.keys())
    disp_acts = set(disp.keys())
    for missing_in_schema in sorted(disp_acts - schema_acts):
        issues.append(f"Undocumented RPC action in execute_workbench_rpc_action(): '{missing_in_schema}'")
    for missing_in_disp in sorted(schema_acts - disp_acts):
        issues.append(f"Schema RPC action '{missing_in_disp}' not implemented in execute_workbench_rpc_action()")

    for act in sorted(schema_acts & disp_acts):
        schema_params = set(((methods[act].get("request") or {}).get("properties") or {}).keys())
        disp_params = set(disp[act])
        for undoc_p in sorted(disp_params - schema_params):
            issues.append(f"RPC '{act}' reads undocumented parameter '{undoc_p}' in assistant_server.py")
        for unused_p in sorted(schema_params - disp_params):
            issues.append(f"RPC '{act}' declares unused parameter '{unused_p}' not read in assistant_server.py")

    # 3. Shim parity (fieldkit/workbench.py + assistant_server.py _ARIES_SHIM_APPENDIX)
    wb_src = (root / "fieldkit" / "workbench.py").read_text(encoding="utf-8")
    shim_m = re.search(r'_ARIES_SHIM_APPENDIX\s*=\s*"""([\s\S]*?)"""', srv_src)
    shim_combined = wb_src + "\n" + (shim_m.group(1) if shim_m else "")
    for act, keys in _extract_shim_rpc_calls(shim_combined):
        if act not in methods:
            issues.append(f"RPC shim calls unknown action '{act}'")
            continue
        allowed = set(((methods[act].get("request") or {}).get("properties") or {}).keys())
        for k in keys:
            if k not in allowed:
                issues.append(f"RPC shim call '{act}' passes undocumented parameter '{k}'")

    # 4. Generated frontend JS & TypeScript artifact freshness
    js_path = root / "fieldkit" / "ui" / "rpc_contracts.js"
    ts_path = root / "fieldkit" / "schemas" / "rpc_contracts.d.ts"
    expected_js = generate_frontend_js(schema)
    expected_ts = generate_typescript_defs(schema)
    if not js_path.exists() or js_path.read_text(encoding="utf-8") != expected_js:
        issues.append("fieldkit/ui/rpc_contracts.js is missing or out of sync with fieldkit/schemas/rpc_contracts.json (run `python -m fieldkit.rpc_contracts generate`)")
    if not ts_path.exists() or ts_path.read_text(encoding="utf-8") != expected_ts:
        issues.append("fieldkit/schemas/rpc_contracts.d.ts is missing or out of sync with fieldkit/schemas/rpc_contracts.json (run `python -m fieldkit.rpc_contracts generate`)")

    # 5. 100% Built-in Tool Discovery coverage (_LiveInProcessVault <-> WORKBENCH_HELP_TOPICS)
    lv_m = re.search(r"class _LiveInProcessVault:(.*?)(?=\ndef execute_workbench_code)", srv_src, flags=re.S)
    wh_m = re.search(r"WORKBENCH_HELP_TOPICS\s*=\s*\{(.*?)\n\}", srv_src, flags=re.S)
    lv_pub = [m for m in re.findall(r"^    def ([a-zA-Z0-9_]+)\(", lv_m.group(1), flags=re.M) if not m.startswith("_")] if lv_m else []
    undoc_tools = [m for m in lv_pub if wh_m and f"vault.{m}" not in wh_m.group(0)]
    if not lv_m or not wh_m:
        issues.append("Could not locate _LiveInProcessVault or WORKBENCH_HELP_TOPICS")
    elif undoc_tools:
        issues.append(f"Undocumented _LiveInProcessVault tools missing from WORKBENCH_HELP_TOPICS: {undoc_tools}")

    return {
        "ok": len(issues) == 0,
        "schema_version": str(schema.get("schema_version") or "1.0.0"),
        "rpc_method_count": len(methods),
        "dispatcher_action_count": len(disp),
        "error_code_count": len(errors_map),
        "builtin_tool_count": len(lv_pub),
        "issue_count": len(issues),
        "issues": issues,
    }


def run_self_test() -> str:
    # 1. Valid request passes
    ok1, errs1 = validate_rpc_request("weather", {"location": "Posadas", "latitude": -27.36})
    assert ok1 and not errs1, f"Valid request failed: {errs1}"

    # 2. Undocumented parameter MUST fail!
    ok2, errs2 = validate_rpc_request("weather", {"location": "Posadas", "undocumented_evil_param": 1})
    assert not ok2 and any("undocumented parameter" in e.lower() for e in errs2), f"Undocumented param not rejected: {errs2}"

    # 3. Unknown action MUST fail!
    ok3, errs3 = validate_rpc_request("nonexistent_rpc_op", {})
    assert not ok3 and any("unknown rpc action" in e.lower() for e in errs3)

    # 4. Type mismatch MUST fail!
    ok4, errs4 = validate_rpc_request("write_file", {"path": "x.txt", "content": "hi", "append": "not_a_bool"})
    assert not ok4 and any("expected type 'boolean'" in e for e in errs4), f"Type mismatch not rejected: {errs4}"

    # 5. Valid response passes; mismatched return shape MUST fail!
    rok1, rerrs1 = validate_rpc_response("stop_requested", {"ok": True, "result": False})
    assert rok1 and not rerrs1, f"Valid response failed: {rerrs1}"
    rok2, rerrs2 = validate_rpc_response("stop_requested", {"ok": True, "result": "wrong_string_not_bool"})
    assert not rok2 and any("expected type 'boolean'" in e for e in rerrs2), f"Mismatched return shape not rejected: {rerrs2}"
    rok3, rerrs3 = validate_rpc_response("stop_requested", {"result": False})
    assert not rok3 and any("missing boolean 'ok'" in e for e in rerrs3)

    # 6. Full repo parity audit passes
    repo_root = Path(__file__).resolve().parent.parent
    audit = run_parity_audit(repo_root)
    assert audit["ok"], f"RPC parity audit failed: {audit['issues']}"
    return "RPC_CONTRACTS_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    root = Path(__file__).resolve().parent.parent
    cmd = argv[0] if argv else "audit"
    if cmd == "generate":
        paths = sync_generated_artifacts(root)
        print(f"[OK] Generated frontend contracts: {paths['js']} & {paths['ts']}")
        return 0
    if cmd == "audit":
        res = run_parity_audit(root)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if cmd in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.rpc_contracts [selftest | audit | generate]")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
