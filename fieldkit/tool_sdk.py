"""
fieldkit/tool_sdk.py — AetherVault Studio v8.0.0 Aries Plugin SDK.
Provides:
  - @fieldkit_tool(...) decorator with automatic JSON parameter schema generation from type hints
  - Tier 1 declarative CONFIG_SCHEMA normalization, validation & masked secret routing
  - PluginRuntimeManager for auto-detecting custom_tools/*.py, wiring ToolRegistry, and safe ToolResult wrapping
  - Lazy discovery helpers (search_tools / get_tool_schema) to keep 4B model prompts lean
  - 1-command CLI sandbox verifier: `python -m fieldkit.tool_sdk test custom_tools/<name>.py`
"""
from __future__ import annotations

import ast
import contextvars
import importlib.util
import inspect
import json
import re
import subprocess
import os
import shutil
import sys

VALID_HOOKS = ("before_prompt", "after_reply", "after_model_reply", "before_tool", "after_tool", "on_error")
POLYGLOT_EXT_DEFAULTS: Dict[str, List[str]] = {
    ".js": ["node"],
    ".mjs": ["node"],
    ".cjs": ["node"],
    ".ts": ["deno", "run", "--allow-read"],
    ".ps1": ["pwsh", "-NoProfile", "-File"],
    ".sh": ["bash"],
    ".rb": ["ruby"],
    ".php": ["php"],
    ".lua": ["lua"],
    ".pl": ["perl"],
}
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple, Union, get_args, get_origin, get_type_hints

try:
    from fieldkit.contracts import ToolResult, ToolSpec, clamp_text
except Exception:
    from dataclasses import dataclass, field

    @dataclass
    class ToolSpec:
        name: str
        trust_tier: str = "safe_auto"
        description: str = ""
        aliases: tuple = ()

    @dataclass
    class ToolResult:
        ok: bool
        summary: str = ""
        data: Any = None
        error: Optional[str] = None
        media: dict = field(default_factory=lambda: {"image_url": None, "audio_url": None})

    def clamp_text(text: str, max_chars: int = 3200) -> str:
        s = str(text or "")
        return s if len(s) <= max_chars else s[:max_chars] + "\n... [Truncated]"

PLUGIN_CONFIG_FILENAME = "custom_tools_config.json"
SUPPORTED_FIELD_TYPES = (
    "text",
    "textarea",
    "number",
    "slider",
    "toggle",
    "select",
    "secret",
    "model_picker",
    "folder_picker",
)
SECRET_PLACEHOLDER_PREFIX = "•••"

_ACTIVE_VAULT_CTX: contextvars.ContextVar[Any] = contextvars.ContextVar("avs_active_vault", default=None)
_DEFAULT_VAULT_FACTORY: Optional[Callable[[], Any]] = None


def set_default_vault_factory(factory: Optional[Callable[[], Any]]) -> None:
    global _DEFAULT_VAULT_FACTORY
    _DEFAULT_VAULT_FACTORY = factory


def get_toolbox() -> Any:
    """Returns the active ArVOS runtime toolbox bridge inside a plugin tool call (works in-process and during tests)."""
    cur = _ACTIVE_VAULT_CTX.get()
    if cur is not None:
        return cur
    if callable(_DEFAULT_VAULT_FACTORY):
        try:
            return _DEFAULT_VAULT_FACTORY()
        except Exception:
            return None
    return None


def get_vault() -> Any:
    """Deprecated compatibility alias for `get_toolbox()` (see AOCC.md Deprecated Compatibility Door)."""
    return get_toolbox()


def _py_type_to_json_schema(ann: Any) -> Dict[str, Any]:
    if ann is inspect._empty or ann is Any:
        return {"type": "string"}
    origin = get_origin(ann)
    args = get_args(ann)
    if origin is Union:
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) == 1:
            return _py_type_to_json_schema(non_none[0])
        return {"type": "string"}
    if ann is str:
        return {"type": "string"}
    if ann is bool:
        return {"type": "boolean"}
    if ann is int:
        return {"type": "integer"}
    if ann is float:
        return {"type": "number"}
    if ann is list or origin is list:
        item_t = _py_type_to_json_schema(args[0]) if args else {"type": "string"}
        return {"type": "array", "items": item_t}
    if ann is dict or origin is dict:
        return {"type": "object"}
    return {"type": "string"}


def build_parameters_schema(func: Callable[..., Any]) -> Dict[str, Any]:
    sig = inspect.signature(func)
    try:
        hints = get_type_hints(func)
    except Exception:
        hints = {}
    props: Dict[str, Any] = {}
    required: List[str] = []
    for pname, param in sig.parameters.items():
        if pname in ("self", "cls", "vault", "toolbox", "ctx"):
            continue
        if param.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        ann = hints.get(pname, param.annotation)
        spec = _py_type_to_json_schema(ann)
        if param.default is not inspect._empty:
            spec["default"] = param.default
        else:
            required.append(pname)
        props[pname] = spec
    return {"type": "object", "properties": props, "required": required}


def fieldkit_tool(
    name: Optional[str] = None,
    description: str = "",
    trust_tier: str = "safe_auto",
    aliases: Tuple[str, ...] = (),
    category: str = "custom",
    timeout: int = 15,
    tag: str = "",
    ai_instructions: str = "",
    examples: Tuple[str, ...] = (),
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator marking a plugin function as an auto-registered AetherVault Studio tool."""
    def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        t_name = re.sub(r"[^a-zA-Z0-9_]", "_", str(name or fn.__name__).strip().lower()).strip("_") or fn.__name__.lower()
        t_tier = "full_pc" if str(trust_tier or "").strip().lower() == "full_pc" else "safe_auto"
        t_desc = (description or inspect.getdoc(fn) or f"Custom plugin tool '{t_name}'.").strip()
        t_tag = re.sub(r"[^a-zA-Z0-9_-]", "", str(tag or "").strip().lower().lstrip("@/"))[:32]
        _raw_al = list(aliases or ())
        if t_tag and t_tag != t_name:
            _raw_al.append(t_tag)
        t_aliases = tuple(dict.fromkeys(
            re.sub(r"[^a-zA-Z0-9_-]", "_", str(a).strip().lower().lstrip("@/")).strip("_")
            for a in _raw_al
            if str(a).strip()
        ))
        t_timeout = max(5, min(300, int(timeout or 15)))
        sig = inspect.signature(fn)
        fn._fieldkit_tool_meta = {
            "name": t_name,
            "func_name": fn.__name__,
            "description": t_desc[:320],
            "trust_tier": t_tier,
            "aliases": t_aliases,
            "tag": t_tag,
            "category": str(category or "custom").strip().lower()[:32],
            "timeout": t_timeout,
            "accepts_vault": "vault" in sig.parameters,
            "accepts_toolbox": "toolbox" in sig.parameters,
            "parameters": build_parameters_schema(fn),
            "ai_instructions": str(ai_instructions or "").strip()[:1200],
            "examples": [str(x).strip()[:200] for x in (examples or ()) if str(x).strip()][:5],
        }
        return fn
    return _decorator


def mask_secret_value(val: str) -> str:
    s = str(val or "").strip()
    if not s:
        return ""
    if len(s) <= 6:
        return SECRET_PLACEHOLDER_PREFIX + "•" * max(2, len(s))
    return f"{s[:2]}{SECRET_PLACEHOLDER_PREFIX}{s[-4:]}"


def normalize_config_schema(raw_schema: Any) -> List[Dict[str, Any]]:
    if not isinstance(raw_schema, (list, tuple)):
        return []
    out: List[Dict[str, Any]] = []
    seen_keys = set()
    for item in raw_schema:
        if not isinstance(item, dict):
            continue
        key = re.sub(r"[^a-zA-Z0-9_]", "_", str(item.get("key") or "").strip()).strip("_")
        if not key or key in seen_keys:
            continue
        seen_keys.add(key)
        ftype = str(item.get("type") or "text").strip().lower()
        if ftype not in SUPPORTED_FIELD_TYPES:
            ftype = "text"
        norm: Dict[str, Any] = {
            "key": key,
            "type": ftype,
            "label": str(item.get("label") or key.replace("_", " ").title())[:80],
            "description": str(item.get("description") or item.get("help") or "")[:200],
            "default": item.get("default"),
        }
        if ftype in ("number", "slider"):
            if item.get("min") is not None:
                norm["min"] = float(item["min"]) if isinstance(item["min"], float) else int(item["min"])
            if item.get("max") is not None:
                norm["max"] = float(item["max"]) if isinstance(item["max"], float) else int(item["max"])
            if item.get("step") is not None:
                norm["step"] = float(item["step"]) if isinstance(item["step"], float) else int(item["step"])
            if norm["default"] is None:
                norm["default"] = norm.get("min", 0)
        elif ftype == "toggle":
            norm["default"] = bool(item.get("default", False))
        elif ftype == "select":
            raw_opts = item.get("options") or []
            opts = []
            for o in raw_opts:
                if isinstance(o, dict):
                    opts.append({"value": str(o.get("value", "")), "label": str(o.get("label", o.get("value", "")))})
                else:
                    opts.append({"value": str(o), "label": str(o)})
            norm["options"] = opts
            if norm["default"] is None and opts:
                norm["default"] = opts[0]["value"]
        elif ftype == "secret":
            norm["default"] = ""
        else:
            if norm["default"] is None:
                norm["default"] = ""
        if item.get("placeholder"):
            norm["placeholder"] = str(item["placeholder"])[:120]
        out.append(norm)
    return out


def coerce_field_value(field: Dict[str, Any], raw_val: Any) -> Any:
    ftype = field.get("type", "text")
    default = field.get("default")
    if ftype == "toggle":
        if isinstance(raw_val, str):
            return raw_val.strip().lower() in ("1", "true", "yes", "on")
        return bool(raw_val)
    if ftype in ("number", "slider"):
        try:
            is_float = isinstance(default, float) or isinstance(field.get("step"), float)
            val = float(raw_val) if is_float else int(round(float(raw_val)))
        except Exception:
            val = default if default is not None else 0
        if field.get("min") is not None:
            val = max(field["min"], val)
        if field.get("max") is not None:
            val = min(field["max"], val)
        return val
    if ftype == "select":
        s_val = str(raw_val if raw_val is not None else (default or ""))
        allowed = [o["value"] for o in (field.get("options") or [])]
        if allowed and s_val not in allowed:
            return default if default in allowed else allowed[0]
        return s_val
    return str(raw_val if raw_val is not None else (default or "")).strip()


def load_plugin_config_store(base_dir: Path) -> Dict[str, Any]:
    cfg_p = Path(base_dir) / PLUGIN_CONFIG_FILENAME
    store: Dict[str, Any] = {"disabled": [], "configs": {}}
    if cfg_p.exists():
        try:
            parsed = json.loads(cfg_p.read_text(encoding="utf-8"))
            if isinstance(parsed, dict):
                store["disabled"] = [str(x) for x in (parsed.get("disabled") or []) if str(x).strip()]
                if isinstance(parsed.get("configs"), dict):
                    store["configs"] = parsed["configs"]
        except Exception:
            pass
    return store


def save_plugin_config_store(base_dir: Path, store: Dict[str, Any]) -> Path:
    cfg_p = Path(base_dir) / PLUGIN_CONFIG_FILENAME
    clean = {
        "disabled": sorted(set(str(x) for x in (store.get("disabled") or []) if str(x).strip())),
        "configs": store.get("configs") if isinstance(store.get("configs"), dict) else {},
    }
    cfg_p.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return cfg_p


def get_merged_plugin_config(
    plugin_name: str,
    schema: List[Dict[str, Any]],
    base_dir: Path,
    api_vault_loader: Optional[Callable[[], dict]] = None,
    mask_secrets: bool = False,
) -> Dict[str, Any]:
    store = load_plugin_config_store(base_dir)
    saved = (store.get("configs") or {}).get(plugin_name) or {}
    vault_secrets: Dict[str, str] = {}
    if callable(api_vault_loader):
        try:
            vdata = api_vault_loader() or {}
            psec = (vdata.get("plugin_secrets") or {}).get(plugin_name) or {}
            if isinstance(psec, dict):
                vault_secrets = {str(k): str(v) for k, v in psec.items()}
        except Exception:
            pass

    merged: Dict[str, Any] = {}
    secrets_set: Dict[str, bool] = {}
    for f in schema:
        k = f["key"]
        if f["type"] == "secret":
            raw_s = vault_secrets.get(k, "")
            secrets_set[k] = bool(raw_s)
            merged[k] = mask_secret_value(raw_s) if mask_secrets else raw_s
        else:
            raw_v = saved.get(k, f.get("default"))
            merged[k] = coerce_field_value(f, raw_v)
    if mask_secrets:
        merged["__secrets_set"] = secrets_set
    return merged


def update_plugin_config(
    plugin_name: str,
    schema: List[Dict[str, Any]],
    incoming: Dict[str, Any],
    base_dir: Path,
    api_vault_loader: Optional[Callable[[], dict]] = None,
    api_vault_saver: Optional[Callable[[dict], None]] = None,
) -> Dict[str, Any]:
    store = load_plugin_config_store(base_dir)
    saved_map = dict((store.get("configs") or {}).get(plugin_name) or {})
    incoming = incoming if isinstance(incoming, dict) else {}

    secret_updates: Dict[str, str] = {}
    for f in schema:
        k = f["key"]
        if k not in incoming:
            continue
        val = incoming[k]
        if f["type"] == "secret":
            s_val = str(val or "").strip()
            if SECRET_PLACEHOLDER_PREFIX in s_val:
                continue
            secret_updates[k] = s_val
        else:
            saved_map[k] = coerce_field_value(f, val)

    store.setdefault("configs", {})[plugin_name] = saved_map
    save_plugin_config_store(base_dir, store)

    if secret_updates and callable(api_vault_loader) and callable(api_vault_saver):
        vdata = api_vault_loader() or {}
        psec_root = vdata.setdefault("plugin_secrets", {})
        psec_entry = dict(psec_root.get(plugin_name) or {})
        for sk, sv in secret_updates.items():
            if sv:
                psec_entry[sk] = sv
            else:
                psec_entry.pop(sk, None)
        psec_root[plugin_name] = psec_entry
        api_vault_saver(vdata)

    return get_merged_plugin_config(
        plugin_name, schema, base_dir, api_vault_loader=api_vault_loader, mask_secrets=True
    )


class PluginNamespace:
    """Attribute container exposing hot-loaded custom_tools modules under `vault.plugins.<name>`."""
    pass


class PluginRuntimeManager:
    """Discovers, validates, hot-reloads, and registers custom_tools/*.py into AVS ToolRegistry."""

    def __init__(
        self,
        custom_tools_dir: Path,
        base_dir: Path,
        registry: Any = None,
        api_vault_loader: Optional[Callable[[], dict]] = None,
        api_vault_saver: Optional[Callable[[dict], None]] = None,
        vault_factory: Optional[Callable[[], Any]] = None,
    ):
        self.custom_tools_dir = Path(custom_tools_dir)
        self.base_dir = Path(base_dir)
        self.registry = registry
        self.api_vault_loader = api_vault_loader
        self.api_vault_saver = api_vault_saver
        self.vault_factory = vault_factory
        if callable(vault_factory):
            set_default_vault_factory(vault_factory)
        self.namespace = PluginNamespace()
        self.manifest: Dict[str, Dict[str, Any]] = {}
        self._tool_bindings: Dict[str, Dict[str, Any]] = {}
        self._registered_tool_names: set[str] = set()
        self._hooks: Dict[str, List[Tuple[str, Callable[..., Any]]]] = {k: [] for k in VALID_HOOKS}
        self._last_fp: Any = None

    def _unregister_from_registry(self, tname: str) -> None:
        if self.registry is None:
            return
        if hasattr(self.registry, "unregister"):
            self.registry.unregister(tname)
            return
        key = (tname or "").strip().lower()
        for attr in ("_specs", "_handlers"):
            d = getattr(self.registry, attr, None)
            if isinstance(d, dict):
                d.pop(key, None)
        al_map = getattr(self.registry, "_alias_to_name", None)
        if isinstance(al_map, dict):
            for al in [a for a, target in al_map.items() if target == key]:
                al_map.pop(al, None)

    def _clear_registered_plugin_tools(self) -> None:
        for tname in list(self._registered_tool_names):
            self._unregister_from_registry(tname)
        self._registered_tool_names.clear()
        self._tool_bindings.clear()

    def _make_wrapped_handler(self, plugin_name: str, fn: Callable[..., Any], meta: Dict[str, Any]) -> Callable[..., ToolResult]:
        def _wrapped(**kwargs: Any) -> ToolResult:
            vault_obj = self.vault_factory() if callable(self.vault_factory) else None
            tok = _ACTIVE_VAULT_CTX.set(vault_obj)
            try:
                call_kw = dict(kwargs)
                if meta.get("accepts_toolbox") and "toolbox" not in call_kw:
                    call_kw["toolbox"] = vault_obj
                if meta.get("accepts_vault") and "vault" not in call_kw:
                    call_kw["vault"] = vault_obj
                raw_out = fn(**call_kw)
                if isinstance(raw_out, ToolResult):
                    return raw_out
                if isinstance(raw_out, dict):
                    ok_val = bool(raw_out.get("ok", True))
                    summ = str(raw_out.get("summary") or raw_out.get("result") or raw_out.get("error") or json.dumps(raw_out, ensure_ascii=False))
                    return ToolResult(ok=ok_val, summary=clamp_text(summ, 12000), data=raw_out, error=raw_out.get("error"))
                return ToolResult(ok=True, summary=clamp_text(str(raw_out if raw_out is not None else ""), 12000), data=raw_out)
            except Exception as exc:
                return ToolResult(
                    ok=False,
                    summary="",
                    error=f"Plugin '{plugin_name}.{meta['name']}' failed ({type(exc).__name__}): {exc}",
                )
            finally:
                _ACTIVE_VAULT_CTX.reset(tok)
        return _wrapped

    def reload(self) -> Dict[str, Dict[str, Any]]:
        self.custom_tools_dir.mkdir(parents=True, exist_ok=True)
        self._clear_registered_plugin_tools()
        self._hooks = {k: [] for k in VALID_HOOKS}
        store = load_plugin_config_store(self.base_dir)
        disabled_set = set(store.get("disabled") or [])

        new_ns = PluginNamespace()
        new_manifest: Dict[str, Dict[str, Any]] = {}

        for py_file in sorted(self.custom_tools_dir.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            mod_name = py_file.stem
            enabled = mod_name not in disabled_set
            try:
                spec = importlib.util.spec_from_file_location(f"avs_custom_{mod_name}", str(py_file))
                if not spec or not spec.loader:
                    raise RuntimeError("Could not construct import spec")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)

                raw_meta = getattr(mod, "PLUGIN_META", None)
                pmeta = raw_meta if isinstance(raw_meta, dict) else {}
                cfg_schema = normalize_config_schema(getattr(mod, "CONFIG_SCHEMA", []))
                has_self_test = callable(getattr(mod, "self_test", None))

                legacy_funcs: List[str] = []
                decorated_tools: List[Dict[str, Any]] = []
                highest_tier = "safe_auto"

                for attr_name in dir(mod):
                    if attr_name.startswith("_"):
                        continue
                    obj = getattr(mod, attr_name, None)
                    if not callable(obj):
                        continue
                    tmeta = getattr(obj, "_fieldkit_tool_meta", None)
                    if isinstance(tmeta, dict):
                        if tmeta.get("trust_tier") == "full_pc":
                            highest_tier = "full_pc"
                        _t_tag = str(tmeta.get("tag") or "").strip().lower()
                        decorated_tools.append({
                            "name": tmeta["name"],
                            "func_name": tmeta["func_name"],
                            "description": tmeta["description"],
                            "ai_instructions": tmeta.get("ai_instructions", ""),
                            "examples": list(tmeta.get("examples") or []),
                            "trust_tier": tmeta["trust_tier"],
                            "aliases": list(tmeta.get("aliases") or ()),
                            "tag": _t_tag,
                            "category": tmeta.get("category", "custom"),
                            "timeout": int(tmeta.get("timeout", 15)),
                            "parameters": tmeta.get("parameters") or {"type": "object", "properties": {}, "required": []},
                        })
                        if enabled:
                            wrapped = self._make_wrapped_handler(mod_name, obj, tmeta)
                            self._tool_bindings[tmeta["name"]] = {
                                "plugin": mod_name,
                                "meta": tmeta,
                                "handler": wrapped,
                            }
                            if self.registry is not None:
                                tspec = ToolSpec(
                                    name=tmeta["name"],
                                    trust_tier=tmeta["trust_tier"],
                                    description=tmeta["description"],
                                    aliases=tuple(tmeta.get("aliases") or ()),
                                )
                                if self.registry.register(tspec, wrapped):
                                    self._registered_tool_names.add(tmeta["name"])
                    elif attr_name != "self_test":
                        legacy_funcs.append(attr_name)

                if enabled:
                    setattr(new_ns, mod_name, mod)

                masked_cfg = get_merged_plugin_config(
                    mod_name, cfg_schema, self.base_dir,
                    api_vault_loader=self.api_vault_loader, mask_secrets=True,
                )

                _codename = str(pmeta.get("codename") or "").strip()[:32]
                _codename_slug = re.sub(r"[^a-zA-Z0-9_-]", "", _codename.lower())
                _raw_ptag = str(pmeta.get("tag") or pmeta.get("command_tag") or "").strip().lower().lstrip("@/")
                _ptag = re.sub(r"[^a-zA-Z0-9_-]", "", _raw_ptag)[:32] or _codename_slug or mod_name.lower()
                _slash_slug = _codename_slug or _ptag
                for _td in decorated_tools:
                    _td_tag = _td.get("tag") or (_ptag if len(decorated_tools) == 1 else _td["name"])
                    _td["at_cmd"] = "@" + _td_tag
                    _td["slash_cmd"] = "/" + (_slash_slug if (len(decorated_tools) == 1 or _td.get("tag") == _ptag) else _td["name"])
                new_manifest[mod_name] = {
                    "ok": True,
                    "name": mod_name,
                    "file": py_file.name,
                    "enabled": enabled,
                    "title": str(pmeta.get("title") or mod_name.replace("_", " ").title())[:80],
                    "codename": _codename,
                    "tag": _ptag,
                    "at_cmd": "@" + _ptag,
                    "slash_cmd": "/" + _slash_slug,
                    "version": str(pmeta.get("version") or "1.0.0")[:24],
                    "author": str(pmeta.get("author") or "Local Developer")[:64],
                    "icon": str(pmeta.get("icon") or "🧩")[:8],
                    "category": str(pmeta.get("category") or "custom")[:32],
                    "description": str(pmeta.get("description") or inspect.getdoc(mod) or "Custom AetherVault plugin.")[:260],
                    "trust_tier": highest_tier,
                    "tools": decorated_tools,
                    "functions": sorted(set([t["func_name"] for t in decorated_tools] + legacy_funcs)),
                    "config_schema": cfg_schema,
                    "config_values": masked_cfg,
                    "ai_instructions": str(pmeta.get("ai_instructions") or "").strip()[:1200],
                    "has_config": bool(cfg_schema),
                    "has_self_test": has_self_test,
                }
                if enabled:
                    mod_hooks = getattr(mod, "HOOKS", None)
                    if isinstance(mod_hooks, dict):
                        for hname, hfn in mod_hooks.items():
                            if hname in self._hooks and callable(hfn):
                                self._hooks[hname].append((mod_name, hfn))
            except Exception as exc:
                new_manifest[mod_name] = {
                    "ok": False,
                    "name": mod_name,
                    "file": py_file.name,
                    "enabled": enabled,
                    "title": mod_name.replace("_", " ").title(),
                    "codename": "",
                    "tag": mod_name.lower(),
                    "at_cmd": "@" + mod_name.lower(),
                    "slash_cmd": "/" + mod_name.lower(),
                    "version": "—",
                    "author": "—",
                    "icon": "⚠️",
                    "category": "error",
                    "description": f"Failed to load {py_file.name}",
                    "trust_tier": "safe_auto",
                    "tools": [],
                    "functions": [],
                    "config_schema": [],
                    "config_values": {},
                    "has_config": False,
                    "has_self_test": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }

        self.namespace = new_ns
        self.manifest = new_manifest
        self._last_fp = self._compute_dir_fingerprint()
        return new_manifest

    def _compute_dir_fingerprint(self) -> Any:
        snap: List[Tuple[str, float, int]] = []
        if self.custom_tools_dir.exists():
            for p in sorted(self.custom_tools_dir.iterdir()):
                if p.is_file() and not p.name.startswith("_"):
                    try:
                        st = p.stat()
                        snap.append((p.name, st.st_mtime, st.st_size))
                    except Exception:
                        pass
        return tuple(snap)

    def sync_if_changed(self) -> bool:
        fp = self._compute_dir_fingerprint()
        if fp != self._last_fp:
            self.reload()
            return True
        return False

    def run_hooks(self, hook_name: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        ctx = dict(context or {})
        for pname, hfn in list(self._hooks.get(hook_name) or []):
            try:
                res = hfn(ctx)
                if isinstance(res, dict):
                    ctx.update(res)
            except Exception:
                pass
        return ctx

    def matches_user_intent(self, user_text: str) -> bool:
        low = str(user_text or "").strip().lower()
        if not low:
            return False
        for pname, entry in self.manifest.items():
            if not entry.get("ok") or not entry.get("enabled"):
                continue
            tokens = [pname.lower(), str(entry.get("codename") or "").lower(), str(entry.get("tag") or "").lower()]
            for t in (entry.get("tools") or []):
                tokens.append(str(t.get("name") or "").lower())
                tokens.append(str(t.get("tag") or "").lower())
                for al in (t.get("aliases") or []):
                    tokens.append(str(al).lower())
            for tok in tokens:
                if len(tok) >= 3 and re.search(rf"(?<![a-z0-9_]){re.escape(tok)}(?![a-z0-9_])", low):
                    return True
        return False

    def build_prompt_toolbox_roster(
        self,
        max_items: int = 16,
        allowed_tools: Optional[Iterable[str]] = None,
    ) -> str:
        allow_set = (
            {str(x).strip().lower() for x in allowed_tools if str(x).strip()}
            if allowed_tools is not None
            else None
        )
        lines: List[str] = []
        for pname, entry in self.manifest.items():
            if not entry.get("ok") or not entry.get("enabled"):
                continue
            for t in (entry.get("tools") or []):
                tname = str(t.get("name") or "")
                if allow_set is not None and tname.lower() not in allow_set and str(pname).lower() not in allow_set:
                    continue
                at_c = t.get("at_cmd") or entry.get("at_cmd") or ""
                sl_c = t.get("slash_cmd") or entry.get("slash_cmd") or ""
                desc = str(t.get("description") or "")[:110]
                lines.append(f"- {tname} ({at_c} / {sl_c}): {desc}")
                if len(lines) >= max_items:
                    break
            if len(lines) >= max_items:
                break
        return "\n".join(lines)

    def is_registered_plugin_tool(self, tool_name: str) -> bool:
        resolved = self.registry.resolve_name(tool_name) if self.registry is not None else (tool_name or "").strip().lower()
        return resolved in self._tool_bindings

    def resolve_command(self, cmd_name: str) -> Optional[Dict[str, str]]:
        """Resolves a @tag, /codename, /tag, tool name, alias, or module name to an enabled plugin tool."""
        key = re.sub(r"[^a-zA-Z0-9_-]", "", str(cmd_name or "").strip().lower().lstrip("@/"))
        if not key:
            return None
        for pname, entry in (self.manifest or {}).items():
            if not entry.get("ok") or not entry.get("enabled"):
                continue
            for t in (entry.get("tools") or []):
                t_tag = str(t.get("tag") or "").strip().lower()
                if t_tag and t_tag == key:
                    return {"plugin": pname, "tool": str(t["name"]), "codename": str(entry.get("codename") or ""), "tag": t_tag}
        if self.is_registered_plugin_tool(key):
            resolved = self.registry.resolve_name(key) if self.registry is not None else key
            b = self._tool_bindings.get(resolved) or {}
            pname = str(b.get("plugin") or "")
            entry = (self.manifest or {}).get(pname) or {}
            return {"plugin": pname, "tool": resolved, "codename": str(entry.get("codename") or ""), "tag": str(entry.get("tag") or resolved)}
        for pname, entry in (self.manifest or {}).items():
            if not entry.get("ok") or not entry.get("enabled"):
                continue
            p_tag = str(entry.get("tag") or "").strip().lower()
            p_cn = re.sub(r"[^a-zA-Z0-9_-]", "", str(entry.get("codename") or "").strip().lower())
            if key in (pname.lower(), p_tag, p_cn):
                tools_l = entry.get("tools") or []
                if not tools_l:
                    continue
                chosen = next((t for t in tools_l if str(t.get("tag") or "").lower() == p_tag), tools_l[0])
                return {"plugin": pname, "tool": str(chosen["name"]), "codename": str(entry.get("codename") or ""), "tag": p_tag or str(chosen["name"])}
        return None

    def get_tool_timeout(self, tool_name: str, default: int = 20) -> int:
        resolved = self.registry.resolve_name(tool_name) if self.registry is not None else (tool_name or "").strip().lower()
        b = self._tool_bindings.get(resolved)
        return int((b or {}).get("meta", {}).get("timeout", default))

    def invoke_tool(self, tool_name: str, args: Optional[dict] = None, trust_level: str = "safe_auto") -> ToolResult:
        if self.registry is not None:
            return self.registry.invoke(tool_name, args or {}, trust_level=trust_level)
        key = (tool_name or "").strip().lower()
        b = self._tool_bindings.get(key)
        if not b:
            return ToolResult(ok=False, error=f"Unknown plugin tool '{tool_name}'.")
        return b["handler"](**(args or {}))

    def set_plugin_enabled(self, plugin_name: str, enabled: bool) -> Dict[str, Any]:
        store = load_plugin_config_store(self.base_dir)
        dis = set(store.get("disabled") or [])
        if enabled:
            dis.discard(plugin_name)
        else:
            dis.add(plugin_name)
        store["disabled"] = sorted(dis)
        save_plugin_config_store(self.base_dir, store)
        self.reload()
        return self.manifest.get(plugin_name) or {"ok": False, "error": f"Plugin '{plugin_name}' not found."}

    def get_plugin_config(self, plugin_name: str, mask_secrets: bool = False) -> Dict[str, Any]:
        entry = self.manifest.get(plugin_name)
        schema = (entry or {}).get("config_schema") or []
        return get_merged_plugin_config(
            plugin_name, schema, self.base_dir,
            api_vault_loader=self.api_vault_loader, mask_secrets=mask_secrets,
        )

    def save_plugin_config(self, plugin_name: str, values: Dict[str, Any]) -> Dict[str, Any]:
        entry = self.manifest.get(plugin_name)
        if not entry:
            raise KeyError(f"Plugin '{plugin_name}' not found.")
        schema = entry.get("config_schema") or []
        masked = update_plugin_config(
            plugin_name, schema, values, self.base_dir,
            api_vault_loader=self.api_vault_loader, api_vault_saver=self.api_vault_saver,
        )
        entry["config_values"] = masked
        return masked

    def search_tools(self, query: str = "", limit: int = 8) -> List[Dict[str, Any]]:
        q = (query or "").strip().lower()
        hits: List[Dict[str, Any]] = []
        for pname, entry in self.manifest.items():
            if not entry.get("ok") or not entry.get("enabled"):
                continue
            for t in (entry.get("tools") or []):
                hay = f"{pname} {entry.get('codename', '')} {entry.get('tag', '')} {t.get('tag', '')} {entry.get('title', '')} {t['name']} {' '.join(t.get('aliases') or [])} {t.get('category', '')} {t.get('description', '')}".lower()
                if not q or all(tok in hay for tok in q.split()):
                    hits.append({
                        "plugin": pname,
                        "codename": entry.get("codename", ""),
                        "tag": t.get("tag") or entry.get("tag", ""),
                        "at_cmd": t.get("at_cmd") or entry.get("at_cmd", ""),
                        "slash_cmd": t.get("slash_cmd") or entry.get("slash_cmd", ""),
                        "name": t["name"],
                        "aliases": t.get("aliases") or [],
                        "trust_tier": t.get("trust_tier", "safe_auto"),
                        "timeout": t.get("timeout", 15),
                        "description": t.get("description", ""),
                    })
        return hits[:max(1, int(limit))]

    def get_tool_schema(self, tool_name: str) -> Optional[Dict[str, Any]]:
        resolved = self.registry.resolve_name(tool_name) if self.registry is not None else (tool_name or "").strip().lower()
        b = self._tool_bindings.get(resolved)
        if not b:
            return None
        m = b["meta"]
        return {
            "type": "function",
            "function": {
                "name": m["name"],
                "description": m["description"],
                "parameters": m.get("parameters") or {"type": "object", "properties": {}, "required": []},
            },
            "avs_meta": {
                "plugin": b["plugin"],
                "trust_tier": m.get("trust_tier", "safe_auto"),
                "aliases": list(m.get("aliases") or ()),
                "timeout": int(m.get("timeout", 15)),
                "ai_instructions": str(m.get("ai_instructions") or ""),
                "examples": list(m.get("examples") or []),
            },
        }

    def all_tool_names(self) -> set[str]:
        names = set(self._tool_bindings.keys())
        for b in self._tool_bindings.values():
            for al in (b.get("meta", {}).get("aliases") or ()):
                names.add(al)
        return names

    def summary_counts(self) -> Dict[str, int]:
        active = sum(1 for v in self.manifest.values() if v.get("ok") and v.get("enabled"))
        disabled = sum(1 for v in self.manifest.values() if v.get("ok") and not v.get("enabled"))
        errors = sum(1 for v in self.manifest.values() if not v.get("ok"))
        return {"total": len(self.manifest), "active": active, "disabled": disabled, "errors": errors, "tools": len(self._tool_bindings)}


def verify_plugin_file(plugin_path: Path, timeout_sec: float = 15.0) -> Dict[str, Any]:
    p = Path(plugin_path).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "file": str(p), "error": f"Plugin file not found: {p}", "output": ""}
    src = p.read_text(encoding="utf-8", errors="replace")
    try:
        ast.parse(src, filename=str(p))
    except SyntaxError as se:
        return {"ok": False, "file": p.name, "error": f"SyntaxError (line {se.lineno}): {se.msg}", "output": ""}

    repo_root = p.parent.parent if p.parent.name == "custom_tools" else Path.cwd()
    probe = (
        "import importlib.util, json, sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(repo_root.resolve())!r})\n"
        "from fieldkit import tool_sdk\n"
        f"p = Path({str(p)!r})\n"
        "spec = importlib.util.spec_from_file_location('avs_verify_' + p.stem, str(p))\n"
        "mod = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(mod)\n"
        "schema = tool_sdk.normalize_config_schema(getattr(mod, 'CONFIG_SCHEMA', []))\n"
        "tools = []\n"
        "for a in dir(mod):\n"
        "    if a.startswith('_'): continue\n"
        "    obj = getattr(mod, a, None)\n"
        "    m = getattr(obj, '_fieldkit_tool_meta', None)\n"
        "    if isinstance(m, dict): tools.append(m['name'])\n"
        "st_out = None\n"
        "if callable(getattr(mod, 'self_test', None)):\n"
        "    st_out = mod.self_test()\n"
        "pmeta = getattr(mod, 'PLUGIN_META', None) or {}\n"
        "cname = str(pmeta.get('codename') or '').strip()[:32] if isinstance(pmeta, dict) else ''\n"
        "ptag = str(pmeta.get('tag') or pmeta.get('command_tag') or '').strip().lstrip('@/')[:32] if isinstance(pmeta, dict) else ''\n"
        "print(json.dumps({'ok': True, 'codename': cname, 'tag': ptag, 'tools': tools, 'config_fields': len(schema), 'self_test': st_out}, ensure_ascii=False))\n"
    )
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=max(3.0, min(60.0, float(timeout_sec))),
        )
        elapsed = round(time.perf_counter() - t0, 2)
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or f"Exit code {proc.returncode}").strip()
            return {"ok": False, "file": p.name, "elapsed_sec": elapsed, "error": err[:1200], "output": err[:1200]}
        last_line = (proc.stdout or "").strip().splitlines()[-1] if (proc.stdout or "").strip() else "{}"
        parsed = json.loads(last_line)
        t_list = parsed.get("tools") or []
        cname = str(parsed.get("codename") or "").strip()
        ptag = str(parsed.get("tag") or "").strip().lower()
        cn_tag = f" · Codename: {cname}" if cname else ""
        tg_tag = f" (@{ptag} | /{cname.lower() or ptag})" if (ptag or cname) else ""
        return {
            "ok": True,
            "file": p.name,
            "codename": cname,
            "tag": ptag,
            "elapsed_sec": elapsed,
            "tools": t_list,
            "config_fields": int(parsed.get("config_fields") or 0),
            "self_test": parsed.get("self_test"),
            "output": f"PASS ({elapsed}s){cn_tag}{tg_tag} · Tools: {', '.join(t_list) if t_list else '(legacy)'} · Config fields: {parsed.get('config_fields', 0)}",
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "file": p.name, "error": f"Sandbox test timed out after {timeout_sec:.0f}s", "output": ""}
    except Exception as exc:
        return {"ok": False, "file": p.name, "error": f"{type(exc).__name__}: {exc}", "output": ""}



def parse_polyglot_header(script_path: Path) -> Dict[str, Any]:
    p = Path(script_path)
    if not p.is_file():
        return {}
    try:
        head = p.read_text(encoding="utf-8", errors="replace")[:8192]
        m = re.search(r"AVS_TOOL_START\s*(\{[\s\S]*?\})\s*AVS_TOOL_END", head)
        if not m:
            return {}
        data = json.loads(m.group(1))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_polyglot_interpreter(script_path: Path, preferred: str = "") -> Optional[List[str]]:
    p = Path(script_path)
    ext = p.suffix.lower()
    pref = str(preferred or "").strip()
    candidates: List[List[str]] = []
    if pref:
        parts = pref.split()
        if parts:
            candidates.append(parts)
    if ext in POLYGLOT_EXT_DEFAULTS:
        candidates.append(list(POLYGLOT_EXT_DEFAULTS[ext]))
    for cand in candidates:
        exe = shutil.which(cand[0])
        if exe:
            return [exe] + cand[1:]
    return None


def build_sanitized_polyglot_env(
    base_dir: Path,
    tool_name: str,
    payload_json: str = "{}",
    *,
    correlation_id: str = "",
) -> Dict[str, str]:
    keep = ("PATH", "SYSTEMROOT", "COMSPEC", "WINDIR", "PATHEXT", "HOME", "USER", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR")
    env: Dict[str, str] = {k: str(os.environ[k]) for k in keep if k in os.environ}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["AVS_BASE_DIR"] = str(Path(base_dir).resolve())
    env["AVS_TOOL_NAME"] = str(tool_name or "plugin")[:64]
    env["AVS_PAYLOAD_TRANSPORT"] = "stdin"
    env["AVS_PAYLOAD_BYTES"] = str(len(str(payload_json or "").encode("utf-8")))
    cid = str(correlation_id or "").strip()
    if not cid:
        try:
            from fieldkit import error_hub as _eh
            cid = str(_eh.get_correlation_id() or "")
        except Exception:
            cid = ""
    if cid:
        env["AVS_CORRELATION_ID"] = cid
    return env

def discover_skill_md_folders(skills_dir: Path, max_skills: int = 64) -> List[Dict[str, Any]]:
    """Discovers drop-in custom_skills/<name>/SKILL.md folders with progressive-disclosure frontmatter (ECO-03)."""
    root = Path(skills_dir)
    if not root.is_dir():
        return []
    found: List[Dict[str, Any]] = []
    for sub in sorted(root.iterdir()):
        if len(found) >= max_skills:
            break
        if not sub.is_dir() or sub.name.startswith("."):
            continue
        md_p = sub / "SKILL.md"
        if not md_p.is_file():
            continue
        try:
            raw = md_p.read_text(encoding="utf-8", errors="ignore")[:8192]
        except OSError:
            continue
        name = sub.name
        desc = ""
        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) >= 3:
                for ln in parts[1].splitlines():
                    k, sep, v = ln.partition(":")
                    if not sep:
                        continue
                    kl = k.strip().lower()
                    if kl == "name" and v.strip():
                        name = v.strip().strip('"\'')[:64]
                    elif kl == "description" and v.strip():
                        desc = v.strip().strip('"\'')[:160]
        found.append({
            "folder": sub.name,
            "name": name,
            "description": desc,
            "path": str(md_p),
            "digest": f"{name}: {desc[:72]}" if desc else name,
        })
    return found


def _cli_main(argv: List[str]) -> int:
    if len(argv) >= 2 and argv[0] in ("test", "verify", "check"):
        all_ok = True
        for a in argv[1:]:
            res = verify_plugin_file(Path(a))
            if res.get("ok"):
                print(f"[PASS] {res['file']} -> {res['output']}")
            else:
                all_ok = False
                print(f"[FAIL] {res['file']} -> {res.get('error')}")
        return 0 if all_ok else 1
    print("Usage: python -m fieldkit.tool_sdk test custom_tools/<plugin>.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
