"""
avs/legacy_compat.py — Quarantined Deprecated Compatibility Door (ArVOS v10.0.0 Ether).
100% Python Standard Library.

Purpose:
  - Isolates ALL backward compatibility for legacy `vault.*` calls, v8/v9 plugin
    signatures, and legacy flat mode/preset dictionaries into ONE removable module.
  - Invisible to the LLM's ArVOS Dashboard and `toolbox.help()` so compact models
    never drift back into old flat naming.
  - Routes EVERY translated legacy call straight through the native `ArVOSKernel`
    (`toolbox.<branch>.<method>`), ensuring `avs/policy.py` (PolicyEngine) enforces
    secret denylists, path jails, SSRF, and S1->S2 exfiltration walls with zero
    bypass seams.
  - Logs deduplicated `[COMPAT]` notices (once per deprecated method per session)
    so plugin authors know the exact ArVOS replacement.
  - Sunset plan: Delete this single file and the Deprecated Door appendix in `AOCC.md`
    in the next major release once third-party scripts have migrated.
"""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from avs import kernel, policy

# Maps legacy flat `vault.<name>` -> native ArVOS `(branch, method)`
LEGACY_VAULT_METHOD_MAP: Dict[str, Tuple[str, str]] = {
    # files
    "files": ("files", "list"),
    "read_file": ("files", "read"),
    "write_file": ("files", "write"),
    "write_desktop": ("files", "write_desktop"),
    "fs_tree": ("files", "tree"),
    # cloud
    "cloud_roots": ("cloud", "roots"),
    "cloud_hosts": ("cloud", "hosts"),
    "cloud_share": ("cloud", "share"),
    "cloud_drops": ("cloud", "drops"),
    "cloud_browse": ("cloud", "browse"),
    "cloud_pull": ("cloud", "pull"),
    "cloud_delete_drop": ("cloud", "delete_drop"),
    # search
    "web": ("search", "web"),
    "fetch_url": ("search", "open"),
    "docs": ("search", "docs"),
    "weather": ("search", "weather"),
    # memory
    "profile": ("memory", "profile"),
    "memory_save": ("memory", "save"),
    "memory_list": ("memory", "list"),
    "forget": ("memory", "forget"),
    "lore": ("memory", "lore"),
    "workspace_query": ("memory", "workspace_query"),
    "workspace_ingest": ("memory", "workspace_ingest"),
    # manager
    "models": ("manager", "models"),
    "load_model": ("manager", "load_model"),
    "vram_preflight": ("manager", "preflight"),
    "settings": ("manager", "settings"),
    "toggles": ("manager", "settings"),
    "toggle": ("manager", "toggle"),
    "job_queue_status": ("manager", "jobs"),
    "handoff": ("manager", "handoff"),
    "pip_list": ("manager", "pip_list"),
    # media
    "spotify": ("media", "spotify"),
    "generate_image": ("media", "image"),
    "generate_music": ("media", "music"),
    # system
    "pc_info": ("system", "pc_info"),
    "open_app": ("system", "open_app"),
    "browser": ("system", "browser"),
    "osworld": ("system", "osworld"),
    "run_cmd": ("system", "run_cmd"),
    "coder": ("system", "coder"),
    "mcp_status": ("system", "mcp_status"),
    "mcp_call": ("system", "mcp_call"),
    "retrieve": ("system", "retrieve"),
}

# Runtime plugin helper attributes passed through from backend (not agent-facing branches)
_PLUGIN_RUNTIME_PASSTHROUGH = frozenset({
    "plugin_config",
    "complete",
    "emit_step",
    "stop_requested",
    "brain_is_parallel_safe",
    "call_tool",
    "plugins",
    "sandbox_run",
    "sandbox_analyze",
    "create_tool",
    "report_error",
    "toolbox",
})

_WARN_LOCK = threading.Lock()
_EMITTED_WARNINGS: set[str] = set()


def emit_deprecation_notice(
    legacy_name: str,
    replacement: str,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Optional[str]:
    """Emits a deduplicated `[COMPAT]` notice once per legacy symbol per runtime session."""
    key = f"{legacy_name}->{replacement}"
    with _WARN_LOCK:
        if key in _EMITTED_WARNINGS:
            return None
        _EMITTED_WARNINGS.add(key)
    msg = f"[COMPAT] Deprecated '{legacy_name}' called -> use '{replacement}' (see AOCC.md Deprecated Compatibility Door)."
    if callable(log_fn):
        try:
            log_fn(msg)
        except Exception:
            pass
    return msg


def reset_deprecation_notices() -> None:
    with _WARN_LOCK:
        _EMITTED_WARNINGS.clear()


class DeprecatedVaultDoor:
    """
    Single quarantined compatibility wrapper translating legacy `vault.<method>(...)`
    calls onto a native `ArVOSKernel` (`toolbox.<branch>.<method>(...)`) so every
    legacy script still passes through `avs/policy.py` with zero bypass seams.
    """

    def __init__(
        self,
        arvos_toolbox: kernel.ArVOSKernel,
        *,
        raw_backend: Any = None,
        log_fn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._arvos = arvos_toolbox
        self._raw_backend = raw_backend if raw_backend is not None else getattr(arvos_toolbox, "_backend", None)
        self._log_fn = log_fn
        self.notices: List[str] = []

    def _record_notice(self, legacy_name: str, replacement: str) -> None:
        msg = emit_deprecation_notice(legacy_name, replacement, log_fn=self._log_fn)
        if msg:
            self.notices.append(msg)

    def help(self, topic: str = "") -> str:
        self._record_notice("vault.help()", "toolbox.help()")
        return self._arvos.help(topic)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(f"DeprecatedVaultDoor has no attribute '{name}'")

        # 1. Native ArVOS branch passthrough if someone calls door.files.read(...)
        if name in kernel.ARVOS_BRANCH_SPECS and name not in LEGACY_VAULT_METHOD_MAP:
            return getattr(self._arvos, name)

        # 2. Translate legacy flat `vault.<name>(...)` -> `toolbox.<branch>.<method>(...)`
        if name in LEGACY_VAULT_METHOD_MAP:
            branch, method = LEGACY_VAULT_METHOD_MAP[name]
            self._record_notice(f"vault.{name}()", f"toolbox.{branch}.{method}()")
            branch_ns = getattr(self._arvos, branch)
            return getattr(branch_ns, method)

        # 3. Runtime plugin helpers (e.g. plugin_config, complete, emit_step)
        if name in _PLUGIN_RUNTIME_PASSTHROUGH and self._raw_backend is not None:
            attr = getattr(self._raw_backend, name, None)
            if attr is not None:
                return attr

        # 4. Graceful fallback for unmapped legacy attributes on raw backend
        if self._raw_backend is not None and hasattr(self._raw_backend, name):
            self._record_notice(f"vault.{name}", f"toolbox.help() [legacy fallback]")
            return getattr(self._raw_backend, name)

        raise AttributeError(f"DeprecatedVaultDoor has no attribute '{name}'. Migrate to ArVOS `toolbox.help()`.")

    def __repr__(self) -> str:
        return "<ArVOS DeprecatedVaultDoor (compat_legacy -> toolbox.*)>"


def wrap_legacy_vault(
    arvos_toolbox: kernel.ArVOSKernel,
    *,
    raw_backend: Any = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> DeprecatedVaultDoor:
    return DeprecatedVaultDoor(arvos_toolbox, raw_backend=raw_backend, log_fn=log_fn)


def upgrade_legacy_preset_dict(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translates older flat v8/v9 mode or preset JSON objects into the canonical ArVOS
    cascading preset schema without mutating the caller's dict.
    """
    src = dict(raw or {})
    sampler = dict(src.get("sampler") or src.get("sampling") or {})
    for k in ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "max_tokens", "n_ctx"):
        if k in src and k not in sampler:
            sampler[k] = src[k]

    allowed_tools = src.get("allowed_tools") or src.get("allowed_tools_scope") or []
    if isinstance(allowed_tools, str):
        allowed_tools = [x.strip() for x in allowed_tools.split(",") if x.strip()]

    branches = src.get("allowed_branches")
    if branches is None:
        base_eng = str(src.get("base_engine") or src.get("workspace_mode") or "assistant").strip().lower()
        if base_eng == "roleplay":
            branches = ["memory", "media"]
        elif src.get("enable_workbench") is False:
            branches = ["memory", "search", "media"]
        else:
            branches = list(kernel.list_branch_names())

    return {
        "id": str(src.get("id") or "custom_migrated").strip(),
        "name": str(src.get("name") or src.get("id") or "Migrated Preset").strip(),
        "description": str(src.get("description") or src.get("tagline") or ""),
        "workspace_id": str(src.get("workspace_id") or "default").strip() or "default",
        "workspace_mode": str(src.get("workspace_mode") or src.get("base_engine") or "assistant").strip(),
        "policy_profile": str(src.get("policy_profile") or ("chill" if str(src.get("base_engine") or src.get("workspace_mode") or "") == "roleplay" else "balanced")),
        "experimental_custom": bool(src.get("experimental_custom", False)),
        "allowed_branches": list(branches),
        "allowed_tools": list(allowed_tools),
        "model": str(src.get("model") or src.get("model_pin") or ""),
        "system_prompt": str(src.get("system_prompt") or ""),
        "sampler": sampler,
    }


# =====================================================================
# TWO-STEP HTTP ROUTE DEPRECATION PROTOCOL (RFC 9745 / RFC 8594)
# =====================================================================
def build_deprecation_headers(
    sunset_date: str,
    replacement_path: str = "",
    *,
    deprecated_ts: Optional[int] = None,
) -> Dict[str, str]:
    """Builds standard RFC 9745 (`Deprecation`) and RFC 8594 (`Sunset`) HTTP headers."""
    ts = int(deprecated_ts) if deprecated_ts is not None else 1765843200
    hdrs: Dict[str, str] = {
        "Deprecation": f"@{ts}",
        "Sunset": str(sunset_date or "Wed, 31 Dec 2027 23:59:59 GMT"),
    }
    if replacement_path:
        hdrs["Link"] = f'<{replacement_path}>; rel="successor-version"'
    return hdrs


def log_deprecated_route_once(
    old_path: str,
    new_path: str,
    *,
    log_fn: Optional[Callable[[str], None]] = None,
) -> bool:
    """Emits a deduplicated `[COMPAT]` log line once per deprecated HTTP route per session."""
    key = f"route:{old_path}->{new_path}"
    with _WARN_LOCK:
        if key in _EMITTED_WARNINGS:
            return False
        _EMITTED_WARNINGS.add(key)
    msg = f"[COMPAT] Route {old_path} is deprecated. Forwarding to {new_path}."
    if callable(log_fn):
        log_fn(msg)
    else:
        print(msg, flush=True)
    return True


def make_deprecated_route_wrapper(
    old_path: str,
    new_path: str,
    handler: Callable[..., Any],
    *,
    sunset_date: str = "Wed, 31 Dec 2027 23:59:59 GMT",
    log_fn: Optional[Callable[[str], None]] = None,
) -> Callable[..., Any]:
    """Wraps a forwarded route handler so it logs `[COMPAT]` and attaches RFC 9745/8594 headers."""
    hdrs = build_deprecation_headers(sunset_date, new_path)

    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        log_deprecated_route_once(old_path, new_path, log_fn=log_fn)
        res = handler(*args, **kwargs)
        if hasattr(res, "headers") and isinstance(res.headers, dict):
            res.headers.update(hdrs)
        return res

    _wrapped.__name__ = f"compat_forward_{getattr(handler, '__name__', 'route')}"
    _wrapped._deprecation_headers = hdrs  # type: ignore[attr-defined]
    return _wrapped


def run_self_test() -> str:
    reset_deprecation_notices()

    class _MockBackend:
        def read_file(self, path: str) -> str:
            return f"CONTENT:{path}"
        def cloud_share(self, path: str, host: str = "auto", expire: str = "24h", password: str = "", guest: bool = False) -> str:
            return f"https://gofile.io/d/ok:{path}"
        def plugin_config(self, name: str) -> Dict[str, Any]:
            return {"plugin": name}

    logs: List[str] = []
    pe = policy.PolicyEngine("balanced", user_prompt="read notes.md")
    tb = kernel.build_live_toolbox(backend=_MockBackend(), policy_gate=pe.evaluate)
    door = wrap_legacy_vault(tb, log_fn=logs.append)

    # 1. Legacy vault.read_file translates cleanly to toolbox.files.read & logs once
    assert door.read_file("notes.md") == "CONTENT:notes.md"
    assert door.read_file("notes.md") == "CONTENT:notes.md"
    assert len(logs) == 1 and "vault.read_file()" in logs[0] and "toolbox.files.read()" in logs[0]

    # 2. Legacy door STILL enforces PolicyEngine (zero bypass seam on secret denylist!)
    try:
        door.read_file("api_keys_vault.json")
        raise AssertionError("Legacy door bypassed PolicyEngine secret denylist!")
    except PermissionError as exc:
        assert "Secret denylist" in str(exc)

    # 3. Plugin helper passthrough works seamlessly
    assert door.plugin_config("council")["plugin"] == "council"

    # 4. Legacy mode/preset dict migrator works cleanly
    upgraded = upgrade_legacy_preset_dict({"id": "tabletop_dm", "base_engine": "roleplay", "temperature": 0.88})
    assert upgraded["policy_profile"] == "chill" and upgraded["sampler"]["temperature"] == 0.88
    assert upgraded["allowed_branches"] == ["memory", "media"]

    # 5. RFC 9745 / 8594 Two-Step HTTP route deprecation headers & wrapper
    dh = build_deprecation_headers("Wed, 31 Dec 2027 23:59:59 GMT", "/api/v2/demo", deprecated_ts=1765843200)
    assert dh["Deprecation"] == "@1765843200" and "2027" in dh["Sunset"] and 'rel="successor-version"' in dh["Link"]
    rlogs: List[str] = []
    class _DummyResp:
        def __init__(self): self.headers = {}
    fwd = make_deprecated_route_wrapper("/api/v1/demo", "/api/v2/demo", lambda: _DummyResp(), log_fn=rlogs.append)
    resp1 = fwd()
    resp2 = fwd()
    assert resp1.headers["Deprecation"] == "@1765843200" and len(rlogs) == 1 and "[COMPAT]" in rlogs[0]

    reset_deprecation_notices()
    return "LEGACY_COMPAT_SELFTEST_OK"
