#!/usr/bin/env python3
"""
tests/smoke.py — Automated integrity & unit smoke suite for Fieldkit LLM.
Runs with 100% Python standard library (zero external server needed).
"""
import ast
import hashlib
import json
import re
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main() -> int:
    print("=== Fieldkit LLM Automated Smoke Suite ===")

    # 1. Compile & AST-parse every Python file in root and fieldkit/
    py_files = [ROOT / "manager.py", ROOT / "assistant_server.py"] + sorted((ROOT / "fieldkit").rglob("*.py"))
    for pf in py_files:
        assert pf.exists(), f"Missing required Python file: {pf}"
        py_compile.compile(str(pf), doraise=True)
        ast.parse(pf.read_text(encoding="utf-8"))
    import builtins as _bi
    _bi_names = set(dir(_bi)) | {"__file__", "__name__", "__doc__", "__package__", "__spec__", "__builtins__"}
    for pf in py_files:
        _tree = ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))
        _mdefs = set(_bi_names)
        for _n in _tree.body:
            if isinstance(_n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                _mdefs.add(_n.name)
            elif isinstance(_n, ast.Import):
                for _al in _n.names: _mdefs.add(_al.asname or _al.name.split(".")[0])
            elif isinstance(_n, ast.ImportFrom):
                for _al in _n.names:
                    if _al.name != "*": _mdefs.add(_al.asname or _al.name)
            else:
                for _s in ast.walk(_n):
                    if isinstance(_s, ast.Name) and isinstance(_s.ctx, ast.Store): _mdefs.add(_s.id)
                    elif isinstance(_s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): _mdefs.add(_s.name)
                    elif isinstance(_s, ast.Import):
                        for _al in _s.names: _mdefs.add(_al.asname or _al.name.split(".")[0])
                    elif isinstance(_s, ast.ImportFrom):
                        for _al in _s.names:
                            if _al.name != "*": _mdefs.add(_al.asname or _al.name)
                    elif isinstance(_s, ast.ExceptHandler) and _s.name: _mdefs.add(_s.name)
        def _chk_fn(_fn, _enc):
            _loc = set(_enc)
            for _a in list(_fn.args.posonlyargs) + list(_fn.args.args) + list(_fn.args.kwonlyargs): _loc.add(_a.arg)
            if _fn.args.vararg: _loc.add(_fn.args.vararg.arg)
            if _fn.args.kwarg: _loc.add(_fn.args.kwarg.arg)
            def _stores(_stmts):
                for _st in _stmts:
                    if isinstance(_st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): _loc.add(_st.name); continue
                    if isinstance(_st, ast.Import):
                        for _al in _st.names: _loc.add(_al.asname or _al.name.split(".")[0])
                    elif isinstance(_st, ast.ImportFrom):
                        for _al in _st.names:
                            if _al.name != "*": _loc.add(_al.asname or _al.name)
                    elif isinstance(_st, ast.ExceptHandler):
                        if _st.name: _loc.add(_st.name)
                        _stores(_st.body)
                    elif isinstance(_st, ast.If): _stores(_st.body); _stores(_st.orelse)
                    elif isinstance(_st, (ast.For, ast.AsyncFor)):
                        for _x in ast.walk(_st.target):
                            if isinstance(_x, ast.Name): _loc.add(_x.id)
                        _stores(_st.body); _stores(_st.orelse)
                    elif isinstance(_st, (ast.With, ast.AsyncWith)):
                        for _it in _st.items:
                            if _it.optional_vars:
                                for _x in ast.walk(_it.optional_vars):
                                    if isinstance(_x, ast.Name): _loc.add(_x.id)
                        _stores(_st.body)
                    elif isinstance(_st, ast.Try):
                        _stores(_st.body)
                        for _h in _st.handlers:
                            if _h.name: _loc.add(_h.name)
                            _stores(_h.body)
                        _stores(_st.orelse); _stores(_st.finalbody)
                    elif isinstance(_st, ast.While): _stores(_st.body); _stores(_st.orelse)
                    else:
                        for _x in ast.walk(_st):
                            if isinstance(_x, ast.Name) and isinstance(_x.ctx, ast.Store): _loc.add(_x.id)
                            elif isinstance(_x, ast.NamedExpr) and isinstance(_x.target, ast.Name): _loc.add(_x.target.id)
            _stores(_fn.body)
            def _walk(_nd, _sc):
                if isinstance(_nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for _d in _nd.decorator_list: _walk(_d, _sc)
                    for _d in list(_nd.args.defaults) + [_x for _x in _nd.args.kw_defaults if _x is not None]: _walk(_d, _sc)
                    _chk_fn(_nd, _sc); return
                if isinstance(_nd, ast.ClassDef):
                    for _b in _nd.bases: _walk(_b, _sc)
                    for _it in _nd.body:
                        if isinstance(_it, (ast.FunctionDef, ast.AsyncFunctionDef)): _chk_fn(_it, _sc)
                    return
                if isinstance(_nd, ast.Lambda):
                    _ls = set(_sc)
                    for _a in list(_nd.args.posonlyargs) + list(_nd.args.args) + list(_nd.args.kwonlyargs): _ls.add(_a.arg)
                    if _nd.args.vararg: _ls.add(_nd.args.vararg.arg)
                    if _nd.args.kwarg: _ls.add(_nd.args.kwarg.arg)
                    _walk(_nd.body, _ls); return
                if isinstance(_nd, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                    _cs = set(_sc)
                    for _g in _nd.generators:
                        _walk(_g.iter, _cs)
                        for _x in ast.walk(_g.target):
                            if isinstance(_x, ast.Name): _cs.add(_x.id)
                        for _c in _g.ifs: _walk(_c, _cs)
                    if isinstance(_nd, ast.DictComp): _walk(_nd.key, _cs); _walk(_nd.value, _cs)
                    else: _walk(_nd.elt, _cs)
                    return
                if isinstance(_nd, ast.Name) and isinstance(_nd.ctx, ast.Load):
                    assert _nd.id in _sc, f"Undefined name '{_nd.id}' at {pf.name}:{_nd.lineno} in {_fn.name}()"
                    return
                for _ch in ast.iter_child_nodes(_nd): _walk(_ch, _sc)
            for _st in _fn.body: _walk(_st, _loc)
        for _n in _tree.body:
            if isinstance(_n, (ast.FunctionDef, ast.AsyncFunctionDef)): _chk_fn(_n, _mdefs)
            elif isinstance(_n, ast.ClassDef):
                for _it in _n.body:
                    if isinstance(_it, (ast.FunctionDef, ast.AsyncFunctionDef)): _chk_fn(_it, _mdefs)
    # Permanent FastAPI Route Signature Guard (prevents Request=None & untyped dict=None 422 traps!)
    _srv_tree = ast.parse((ROOT / "assistant_server.py").read_text(encoding="utf-8"), filename="assistant_server.py")
    for _nd in _srv_tree.body:
        if isinstance(_nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for _dec in _nd.decorator_list:
                if isinstance(_dec, ast.Call) and isinstance(_dec.func, ast.Attribute) and isinstance(_dec.func.value, ast.Name) and _dec.func.value.id == "app" and _dec.func.attr in ("get", "post", "put", "delete", "patch"):
                    _args = _nd.args.args
                    _defs = _nd.args.defaults
                    _off = len(_args) - len(_defs)
                    for _i, _a in enumerate(_args):
                        _ann = ast.unparse(_a.annotation) if _a.annotation else ""
                        if _i >= _off:
                            _dv = ast.unparse(_defs[_i - _off])
                            assert not ("Request" in _ann), f"FastAPI route {_nd.name}() has Request with default (= {_dv})!"
                            assert not (_ann == "dict" and _dv == "None"), f"FastAPI route {_nd.name}() has untyped 'dict = None' (use Optional[dict] = Body(default=None))!"
    # Permanent Zero shell=True AST Security Guard across all runtime Python files
    for _pf in py_files:
        if _pf.name == "smoke.py":
            continue
        _pt = ast.parse(_pf.read_text(encoding="utf-8"), filename=str(_pf))
        for _cn in ast.walk(_pt):
            if isinstance(_cn, ast.Call):
                for _kw in _cn.keywords:
                    if _kw.arg == "shell" and isinstance(_kw.value, ast.Constant) and _kw.value.value is True:
                        assert False, f"Unsafe shell=True call found in {_pf.name}:{_cn.lineno}!"
    # Permanent Cross-Platform Portability Guard: zero unguarded top-level Windows-only imports!
    _win_only_mods = {"winreg", "msvcrt", "wmi", "pythoncom", "winsound", "pywintypes"}
    for _pf in py_files:
        _pt_xp = ast.parse(_pf.read_text(encoding="utf-8"), filename=str(_pf))
        for _top_n in _pt_xp.body:
            if isinstance(_top_n, ast.Import):
                for _al in _top_n.names:
                    assert _al.name.split(".")[0] not in _win_only_mods, f"Unguarded Windows-only top-level import {_al.name} in {_pf.name}:{_top_n.lineno}!"
            elif isinstance(_top_n, ast.ImportFrom) and _top_n.module:
                assert _top_n.module.split(".")[0] not in _win_only_mods, f"Unguarded Windows-only top-level import {_top_n.module} in {_pf.name}:{_top_n.lineno}!"
    _srv_src_chk = (ROOT / "assistant_server.py").read_text(encoding="utf-8")
    assert 'url = f"/custom_assets/' not in _srv_src_chk, "Broken plural /custom_assets/ URL detected in assistant_server.py!"
    assert '"/api/strongbox/inspect_vault", "/workspace/import_zip"' not in _srv_src_chk, "Strongbox must not bypass auth on /workspace/import_zip!"
    assert '"PASSED sandbox test" in msg, "message": msg' not in _srv_src_chk, "/api/custom_tools/create must check PASSED Aries Script Shield!"
    assert "def sandbox_analyze(" in _srv_src_chk and 'elif act == "sandbox_analyze":' in _srv_src_chk, "Subprocess RPC shim parity missing!"
    assert "def report_error(" in _srv_src_chk and 'elif act == "report_error":' in _srv_src_chk, "Unified error RPC parity missing!"
    assert '"on_error"' in (ROOT / "fieldkit" / "tool_sdk.py").read_text(encoding="utf-8"), "on_error lifecycle hook not registered in fieldkit/tool_sdk.py!"
    assert "ai_instructions" in (ROOT / "fieldkit" / "tool_sdk.py").read_text(encoding="utf-8"), "ai_instructions support missing in fieldkit/tool_sdk.py!"
    assert "TOOL_INSTRUCTION_INJECTION_RULES" in (ROOT / "fieldkit" / "script_shield.py").read_text(encoding="utf-8"), "Prompt-injection scan missing for tool ai_instructions!"
    # Permanent 100% Built-In vault.* Discovery Coverage Guard
    _lv_m = re.search(r"class _LiveInProcessVault:(.*?)(?=\ndef execute_workbench_code)", _srv_src_chk, flags=re.S)
    _wh_m = re.search(r"WORKBENCH_HELP_TOPICS\s*=\s*\{(.*?)\n\}", _srv_src_chk, flags=re.S)
    assert _lv_m and _wh_m, "Could not locate _LiveInProcessVault or WORKBENCH_HELP_TOPICS!"
    _lv_pub = [m for m in re.findall(r"^    def ([a-zA-Z0-9_]+)\(", _lv_m.group(1), flags=re.M) if not m.startswith("_")]
    _undoc = [m for m in _lv_pub if f"vault.{m}" not in _wh_m.group(0)]
    assert not _undoc, f"Undocumented _LiveInProcessVault methods missing from WORKBENCH_HELP_TOPICS: {_undoc}"
    # Permanent Cloud Explorer Infinite Recursion Guard
    _rcp_m = re.search(r"def _resolve_effective_cloud_path\([^)]*\):(.*?)(?=\ndef )", _srv_src_chk, flags=re.S)
    assert _rcp_m and "_resolve_effective_cloud_path(" not in _rcp_m.group(1), "Infinite recursion detected inside _resolve_effective_cloud_path()!"
    assert 'el.classList.add("hidden")' not in (ROOT / "ui_studio.html").read_text(encoding="utf-8"), "Broken Escape .hidden modal class mutation detected in ui_studio.html!"
    # Permanent Zero-Duplicate Top-Level Function/Class & FastAPI Route Guard
    for _pf in py_files:
        _pt_dup = ast.parse(_pf.read_text(encoding="utf-8"), filename=str(_pf))
        _seen_top = {}
        for _tn in _pt_dup.body:
            if isinstance(_tn, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                assert _tn.name not in _seen_top, f"Duplicate top-level definition '{_tn.name}' in {_pf.name} (L{_seen_top[_tn.name]} and L{_tn.lineno})!"
                _seen_top[_tn.name] = _tn.lineno
    _route_sources = [ROOT / "assistant_server.py"] + sorted((ROOT / "fieldkit" / "routers").glob("*.py"))
    _seen_routes = {}
    for _rpf in _route_sources:
        _rast = ast.parse(_rpf.read_text(encoding="utf-8"), filename=str(_rpf))
        for _nd in ast.walk(_rast):
            if isinstance(_nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for _dec in _nd.decorator_list:
                    if (isinstance(_dec, ast.Call) and isinstance(_dec.func, ast.Attribute)
                            and isinstance(_dec.func.value, ast.Name) and _dec.func.value.id in ("app", "router")
                            and _dec.func.attr in ("get", "post", "put", "delete", "patch")
                            and _dec.args and isinstance(_dec.args[0], ast.Constant) and isinstance(_dec.args[0].value, str)):
                        _rk = (_dec.func.attr.upper(), _dec.args[0].value)
                        assert _rk not in _seen_routes, f"Duplicate FastAPI route {_rk} across {_seen_routes[_rk]} and {_rpf.name}:L{_nd.lineno}!"
                        _seen_routes[_rk] = f"{_rpf.name}:L{_nd.lineno}"
                        _r_args = _nd.args.args
                        _r_defs = _nd.args.defaults
                        _r_off = len(_r_args) - len(_r_defs)
                        for _ri, _ra in enumerate(_r_args):
                            _rann = ast.unparse(_ra.annotation) if _ra.annotation else ""
                            if _ri >= _r_off:
                                _rdv = ast.unparse(_r_defs[_ri - _r_off])
                                assert "Request" not in _rann, f"FastAPI route {_rpf.name}:{_nd.name}() has Request with default!"
                                assert not (_rann == "dict" and _rdv == "None"), f"FastAPI route {_rpf.name}:{_nd.name}() has untyped 'dict = None'!"
    print(f"[PASS 1/7] Syntax, AST, Undefined-Name, Zero-shell=True & FastAPI Route Signature checks passed for {len(py_files)} Python files.")

    # 2. Verify zero deprecated files or stale references
    for dep in ("Manager.ps1", "Windows_Defender_Patch.bat"):
        assert not (ROOT / dep).exists(), f"Deprecated file still present: {dep}"
        for chk_f in (ROOT / "assistant_server.py", ROOT / "ui_studio.html", ROOT / "manager.py", ROOT / "manifest.json"):
            txt = chk_f.read_text(encoding="utf-8", errors="replace")
            assert dep not in txt, f"Deprecated reference '{dep}' found in {chk_f.name}"
    print("[PASS 2/7] Zero deprecated files or stale references found.")

    # 3. Import & unit-test every modular fieldkit/ component
    import xml.etree.ElementTree as ET
    from fieldkit import (
        bridges,
        cloud_files,
        cloud_sync,
        coder,
        api_gateway,
        context_crusher,
        desktop_client,
        contracts,
        dlna_server,
        fs_ops,
        introspect,
        updater,
        web_explorer,
        hardware_monitor,
        language_tools,
        manual_assets,
        memory_graph,
        model_polish,
        platform_bridge,
        referee,
        security,
        tool_registry,
        toolbox,
        turn_pipeline,
        workbench,
        tool_sdk,
        rack_ops,
        webdav,
        vibe_state,
        specpulse_ui,
        vram_guard,
    )

    assert contracts.clamp_text("abcdef", 64) == "abcdef"
    assert "Truncated" in contracts.clamp_text("x" * 120, 64)
    assert len(platform_bridge.get_initial_pc_roots(ROOT)) >= 1
    assert isinstance(toolbox.toolbox.help_text(), str) and len(toolbox.toolbox.help_text()) > 10
    assert isinstance(toolbox.toolbox.openai_schemas(), list)

    # Memory graph & mind-map
    dedup = memory_graph.deduplicate_memory_rows([
        {"id": 1, "category": "user_location", "fact": "Posadas, Misiones", "hits": 1},
        {"id": 2, "category": "user_location", "fact": "Old City", "hits": 1},
        {"id": 3, "category": "lore_note", "fact": "Bluesky modular architecture", "hits": 2},
    ])
    assert len(dedup["kept"]) == 2 and len(dedup["inactive_ids"]) == 1
    mm = memory_graph.KeywordMindMap()
    assert mm.rebuild_from_items([(r["fact"], r["hits"]) for r in dedup["kept"]]) > 0

    # Tool registry & trust gate
    reg = tool_registry.ToolRegistry()
    reg.register(contracts.ToolSpec(name="demo_safe", trust_tier="safe_auto", aliases=("ds",)), lambda x="ok": x)
    reg.register(contracts.ToolSpec(name="demo_full", trust_tier="full_pc"), lambda: "full_ok")
    assert reg.invoke("ds", {"x": "hi"}).summary == "hi"
    assert not reg.invoke("demo_full", {}, trust_level="safe_auto").ok
    assert reg.invoke("demo_full", {}, trust_level="full_pc").ok

    # Bridges, turn pipeline, referee & model-agnostic polisher
    rec = bridges.build_bluesky_post_record("Smoke test post!", "2026-11-23T15:00:00Z")
    assert rec["$type"] == "app.bsky.feed.post"
    assert turn_pipeline.bounded_rounds(12) == contracts.MAX_ROUNDS
    assert "*waves*" in model_polish.normalize_model_output("*waves* Hello!", is_assistant_mode=False)
    assert "*waves*" not in model_polish.normalize_model_output("*waves* Hello!", is_assistant_mode=True)
    assert model_polish.classify_model_family("gemma-4-E4B-it") == "gemma4" and model_polish.classify_model_family("Llama-3.2-3B-Instruct") == "compact_general"
    assert model_polish.classify_model_family("dolphin-3.0-8b") == "expressive_chat"
    assert referee.is_abrupt_reply("This is a longer sentence that cuts off abruptly with")
    assert "specs" in hardware_monitor.get_full_hardware_report(start_poller=False)
    assert hasattr(hardware_monitor, "_query_wmi_static_specs")

    # Language tools, offline lore-safe spellcheck & locale packs
    assert language_tools.detect_language("¿Qué clima hace hoy en Posadas?") == "es"
    assert language_tools.detect_language("What is the weather like today?") == "en"
    sc_res = language_tools.spellcheck_text("teh AetherVault lore with Zyrkathia", lang="en", custom_words=["zyrkathia"])
    assert sc_res["ok"] and "the AetherVault lore with Zyrkathia" == sc_res["corrected"]
    en_loc = language_tools.load_locale_pack(ROOT / "locales", "en")
    es_loc = language_tools.load_locale_pack(ROOT / "locales", "es")
    assert en_loc.get("meta", {}).get("code") == "en" and es_loc.get("meta", {}).get("code") == "es"
    assert en_loc.get("ui", {}).get("btn_send") and es_loc.get("ui", {}).get("btn_send")
    _i18n_keys = set(re.findall(r'data-i18n(?:-[a-z]+)?=["\']([a-zA-Z0-9_.-]+)["\']', ui_src if "ui_src" in locals() else (ROOT / "ui_studio.html").read_text(encoding="utf-8")))
    _en_ui = en_loc.get("ui", {})
    _es_ui = es_loc.get("ui", {})
    _miss_en = sorted(k for k in _i18n_keys if k not in _en_ui)
    _miss_es = sorted(k for k in _i18n_keys if k not in _es_ui)
    assert not _miss_en and not _miss_es, f"Missing data-i18n keys: en={_miss_en}, es={_miss_es}"

    # Visual manual assets (10 EN + 10 ES + valid XML SVGs) & logo SVG
    assert len(manual_assets.get_manual_sections("en")) == 16
    assert len(manual_assets.get_manual_sections("es")) == 16
    for sec in manual_assets.get_manual_sections("en"):
        if sec.get("svg"):
            ET.fromstring(sec["svg"])
    ET.fromstring((ROOT / "fieldkit_logo.svg").read_text(encoding="utf-8"))
    ET.fromstring((ROOT / "release_emblem.svg").read_text(encoding="utf-8"))
    assert cloud_sync.parse_gdrive_or_doc_url("https://docs.google.com/document/d/1AbCdEfGhIjKlMnOpQr/edit") == ("gdoc", "1AbCdEfGhIjKlMnOpQr")
    assert cloud_sync.parse_gdrive_or_doc_url("https://drive.google.com/file/d/1XyZ9876543210AbCd/view") == ("gdrive", "1XyZ9876543210AbCd")
    assert (ROOT / "Fieldkit_LLM_Manual.pdf").read_bytes().startswith(b"%PDF-")
    assert cloud_files.parse_byte_range("bytes=0-99", 1000) == (0, 99)
    assert cloud_files.parse_byte_range("bytes=500-", 1000) == (500, 999)
    assert cloud_files.classify_ext(".mp4") == "video" and cloud_files.classify_ext(".webp") == "image"
    dlna_test = dlna_server.DLNAMediaServer(lambda: "127.0.0.1", lambda: 8000, lambda: [])
    assert "<deviceType>urn:schemas-upnp-org:device:MediaServer:1</deviceType>" in dlna_test.build_device_xml()
    assert "BrowseResponse" in dlna_test.handle_soap_action("Browse", "<ObjectID>0</ObjectID>", "http://127.0.0.1:8000")
    assert "INSPECT: json" in introspect.inspect_target("json")
    assert "fieldkit" in fs_ops.tree(str(ROOT), depth=1)
    assert security.is_valid_host_header("127.0.0.1:8000") and security.is_valid_host_header("localhost:8000")
    assert not security.is_valid_host_header("evil-rebind.com:8000")
    assert not security.is_safe_public_url("http://127.0.0.1:8000/status")[0]
    assert not security.is_safe_public_url("http://192.168.1.1/admin")[0]
    assert security.check_request_security("127.0.0.1", "POST", "/workbench/subprocess", "127.0.0.1:8000", origin_header="https://evil.com")[0] is False
    assert security.check_request_security("127.0.0.1", "POST", "/workbench/subprocess", "127.0.0.1:8000", origin_header="http://127.0.0.1:8000", avs_token_header=security.BOOT_SESSION_TOKEN)[0] is True
    assert coder.sanitize_project_name("../bad proj!!") == "bad_proj"
    assert api_gateway.run_protocol_self_test()["ok"]
    _sq, _cm = context_crusher.compress_tool_output("INFO ok\n" * 120 + "ERROR boom line\n" + "INFO ok\n" * 120, source="smoke", threshold_chars=600, target_chars=500)
    assert _cm and _cm["saved_pct"] > 50 and "ERROR boom line" in _sq
    assert context_crusher.retrieve_raw(_cm["ref_id"], query="boom")["matches"] >= 1
    assert model_polish.classify_model_family("Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf") == "nemotron_bolt"
    _bolt_h = model_polish.provider_profile_hints("Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf", "roleplay")
    assert _bolt_h["temperature"] == 1.0 and _bolt_h["top_p"] == 0.95
    assert "google" in web_explorer.SUPPORTED_ENGINES and "yahoo" in web_explorer.SUPPORTED_ENGINES and "bing" in web_explorer.SUPPORTED_ENGINES
    assert updater.is_remote_version_newer("7.1", "7.2") and not updater.is_remote_version_newer("7.1", "7.1")
    assert updater.is_managed_ota_path("fieldkit/updater.py") and updater.is_managed_ota_path("DEVELOPER_GUIDE.md") and updater.is_managed_ota_path("deploy/Dockerfile") and updater.is_managed_ota_path("custom_tools/council.py") and not updater.is_managed_ota_path("memory_core.db") and not updater.is_managed_ota_path("custom_tools/my_plugin.py")
    assert "Quick Web Summary" in web_explorer.build_extractive_overview("test", [{"index": 1, "title": "Demo", "snippet": "Snippet"}])
    for ui_asset in ("studio.css", "media.js", "composer.js", "cloud.js", "telegram.js", "search.js", "plugins.js", "rpc_contracts.js", "v9_cockpit.js", "error_tickets.js", "v9_workspace_mcp.js", "v9_tree_split.js", "v9_lang_proofread.js"):
        assert (ROOT / "fieldkit" / "ui" / ui_asset).exists(), f"Missing modular UI asset: fieldkit/ui/{ui_asset}"
    # v8.0.0 Aries module functional checks (tool_sdk, rack_ops, webdav, vibe_state, specpulse_ui, vram_guard)
    assert updater.is_remote_version_newer("7.15.3", "8.0.0") and not updater.is_remote_version_newer("8.0.0", "8.0.0-beta.1")
    assert updater.is_remote_version_newer("11.2.4", "12.0.0-beta.1") and updater.is_remote_version_newer("12.0.0-beta.1", "12.0.0")
    import manager as _mgr_sv; assert _mgr_sv._parse_ver_tuple("11.2.4") < _mgr_sv._parse_ver_tuple("12.0.0-beta.1") < _mgr_sv._parse_ver_tuple("12.0.0")
    assert updater.matches_sha256_tolerant(b"@echo off\nexit /b\n", hashlib.sha256(b"@echo off\r\nexit /b\r\n").hexdigest(), "Launch.bat")
    assert updater.matches_sha256_tolerant(b"@echo off\r\nexit /b\r\n", hashlib.sha256(b"@echo off\nexit /b\n").hexdigest(), "Launch.bat")
    assert len(tool_sdk.normalize_config_schema([{"key": "rounds", "type": "slider", "min": 1, "max": 3, "default": 1}])) == 1
    _c_chk = tool_sdk.verify_plugin_file(ROOT / "custom_tools" / "council.py", timeout_sec=15.0)
    assert _c_chk.get("ok") and _c_chk.get("codename") == "Parliament" and _c_chk.get("tag") == "council"
    _rt_smk = tool_sdk.PluginRuntimeManager(ROOT / "custom_tools", ROOT); _rt_smk.reload()
    assert (_rt_smk.resolve_command("parliament") or {}).get("tool") == "consult_council" and (_rt_smk.resolve_command("courier") or {}).get("tool") == "ftp_drop_control"
    assert _rt_smk.matches_user_intent("Can you convene parliament on this?") and "consult_council" in _rt_smk.build_prompt_toolbox_roster()
    from fieldkit import theme_kit as _tk_smk
    _tm_smk = _tk_smk.ThemeManager(ROOT, ROOT)
    assert len(_tm_smk.themes) >= 12 and "retro_2000s" in _tm_smk.themes and not _tm_smk.errors
    assert _tk_smk.verify_theme_target(ROOT / "custom_themes" / "_template_theme").get("ok") is True
    assert (ROOT / "AOCC.md").exists() and "Any Owl Can Code" in (ROOT / "AOCC.md").read_text(encoding="utf-8")
    from fieldkit import mode_kit as _mk_smk
    _mm_smk = _mk_smk.ModeManager(ROOT, ROOT)
    assert len(_mm_smk.modes) >= 4 and "worldbuilder" in _mm_smk.modes and not _mm_smk.errors
    assert _mk_smk.verify_mode_file(ROOT / "custom_modes" / "_template_mode.json").get("ok") is True
    _rn1, _rs1, _rm1 = updater.resolve_release_notes({"release_notes": ["Custom Modes", "X-Ray"]}, "bootstrapper-v1", "3-File Bootstrapper", "Boot desc", "chore", "8.2.0")
    assert _rs1 == "manifest" and "Custom Modes" in _rn1 and _rm1 is False
    _rn2, _rs2, _rm2 = updater.resolve_release_notes({}, "v7.0-bootstrapper", "Bootstrapper", "Boot desc", "ship v8.2.0", "8.2.0")
    assert _rs2 == "commit" and "Boot desc" not in _rn2 and _rm2 is False
    _m_css, _ = _tk_smk.sanitize_custom_theme_css("@media (max-width: 800px) { .card { padding: 4px; } }", "demo")
    assert 'body[data-theme-fx="demo"] .card' in _m_css
    assert rack_ops.is_aries_privileged_mutation("/api/themes/export", "POST") and rack_ops.is_aries_privileged_mutation("/api/modes/demo", "DELETE")
    _hw_chk = tool_sdk.verify_plugin_file(ROOT / "custom_tools" / "_hello_world.py", timeout_sec=15.0)
    assert _hw_chk.get("ok") and _hw_chk.get("tag") == "hello" and _hw_chk.get("codename") == "Hello"
    assert hasattr(_rt_smk, "sync_if_changed") and hasattr(_tm_smk, "sync_if_changed") and hasattr(_mm_smk, "sync_if_changed")
    from fieldkit import script_shield as _ss_smk, modpack as _mp_smk
    assert _ss_smk.is_verified_official_whitelist(ROOT / "custom_tools" / "council.py", (ROOT / "custom_tools" / "council.py").read_bytes(), ROOT) is True
    assert _ss_smk.scan_asset_file(ROOT / "custom_tools" / "_polyglot_demo.js", "tool", base_dir=ROOT).get("ok") is True
    assert tool_sdk.parse_polyglot_header(ROOT / "custom_tools" / "_polyglot_demo.js").get("tag") == "nodeowl"
    assert rack_ops.is_aries_privileged_mutation("/api/byok/credentials", "POST") and rack_ops.is_aries_privileged_mutation("/api/shield/update_db", "POST")
    assert hasattr(_mp_smk, "inspect_modpack_bytes") and _mp_smk.run_self_test() == "MODPACK_SELFTEST_OK"
    from fieldkit import strongbox as _sb_smk
    assert rack_ops.is_aries_privileged_mutation("/api/strongbox/setup", "POST") and rack_ops.is_aries_privileged_mutation("/api/strongbox/lock", "POST") and rack_ops.is_aries_privileged_mutation("/api/strongbox/panic", "POST")
    assert hasattr(_sb_smk, "atomic_write_fsync") and hasattr(_sb_smk, "zero_buffer") and hasattr(_sb_smk, "extract_blob_nonce")
    assert "workspaces" in _sb_smk.CORE_SENSITIVE_DIRS and "stock_vault/mcp_trust.json" in _sb_smk.CORE_SENSITIVE_FILES
    assert "is_disconnected()" in _srv_src_chk and "stock_vault/mcp_trust.json" in _srv_src_chk
    if _sb_smk.HAS_CRYPTOGRAPHY:
        assert _sb_smk.run_self_test() == "STRONGBOX_SELFTEST_OK"
    assert language_tools.run_self_test() == "LANGUAGE_TOOLS_SELFTEST_OK"
    import importlib.util as _ilu_int
    _int_spec = _ilu_int.spec_from_file_location("_avs_v9_int", str(ROOT / "tests" / "test_v9_integration.py"))
    _int_mod = _ilu_int.module_from_spec(_int_spec); _int_spec.loader.exec_module(_int_mod)
    assert _int_mod.run_integration_suite().get("ok") is True
    _int10_spec = _ilu_int.spec_from_file_location("_avs_v10_int", str(ROOT / "tests" / "test_v10_integration.py"))
    _int10_mod = _ilu_int.module_from_spec(_int10_spec); _int10_spec.loader.exec_module(_int10_mod)
    assert _int10_mod.run_v10_integration_suite().get("ok") is True
    _du_spec = _ilu_int.spec_from_file_location("_avs_dirty_upg", str(ROOT / "tests" / "test_dirty_upgrade.py"))
    _du_mod = _ilu_int.module_from_spec(_du_spec); _du_spec.loader.exec_module(_du_mod)
    assert _du_mod.run_dirty_upgrade_suite().get("ok") is True
    from fieldkit import updater as _upd_smk
    assert _upd_smk.run_self_test() == "UPDATER_SELFTEST_OK"
    from fieldkit import job_queue as _jq_smk
    assert _jq_smk.run_self_test() == "JOB_QUEUE_SELFTEST_OK"
    assert rack_ops.is_aries_privileged_mutation("/api/jobs/enqueue", "POST")
    from fieldkit import conversation_tree as _ct_smk
    assert _ct_smk.run_self_test() == "CONVERSATION_TREE_SELFTEST_OK"
    assert rack_ops.is_aries_privileged_mutation("/api/chat/split_eval", "POST")
    assert vram_guard.run_self_test() == "VRAM_GUARD_SELFTEST_OK"
    from fieldkit import workspace_rag as _wr_smk
    assert _wr_smk.run_self_test() == "WORKSPACE_RAG_SELFTEST_OK"
    from fieldkit import kernel as _krn_smk, policy as _pol_smk
    assert _krn_smk.UI_NAME == "Windshield" and _krn_smk.OS_NAME == "FieldOS"
    assert _krn_smk.run_self_test() == "KERNEL_SELFTEST_OK"
    assert _pol_smk.run_self_test() == "POLICY_SELFTEST_OK"
    for _mp_f in ("everyday_companion.json", "roleplay_lore.json", "pc_operator.json", "cloud_research.json", "legacy_low_spec.json"):
        assert (ROOT / "fieldkit" / "presets" / _mp_f).is_file(), f"Missing stock ArVOS Master Preset: {_mp_f}"
    assert "build_arvos_dashboard_for_turn(" in _srv_src_chk and "build_turn_policy_engine(" in _srv_src_chk
    from fieldkit import project_meta as _pm_smk
    assert _pm_smk.run_self_test() == "PROJECT_META_SELFTEST_OK"
    assert (ROOT / "deploy" / "bug_report_worker.js").is_file(), "Missing deploy/bug_report_worker.js!"
    from fieldkit import file_hosts as _fh_smk
    assert _fh_smk.run_self_test() == "FILE_HOSTS_SELFTEST_OK"
    assert "stock_vault/file_hosts.db" in _sb_smk.CORE_SENSITIVE_FILES
    assert "file_host_upload" in _jq_smk.VALID_JOB_TYPES and "file_host_download" in _jq_smk.VALID_JOB_TYPES
    assert (ROOT / "fieldkit" / "routers" / "file_hosts.py").is_file(), "Missing fieldkit/routers/file_hosts.py!"
    assert "_tg_send_or_share_large_file(" in _srv_src_chk and "FILE_HOSTS = avs_file_hosts.FileHostsManager(" in _srv_src_chk
    from fieldkit import world_feeds as _wf_smk
    assert _wf_smk.run_self_test() == "WORLD_FEEDS_SELFTEST_OK"
    assert (ROOT / "fieldkit" / "routers" / "world_routes.py").is_file(), "Missing fieldkit/routers/world_routes.py!"
    assert (ROOT / "fieldkit" / "routers" / "specpulse_routes.py").is_file(), "Missing fieldkit/routers/specpulse_routes.py!"
    from fieldkit import project_meta as _pm_smk
    assert f'APP_VERSION = "{_pm_smk.FIELDKIT_RUNTIME_VERSION}"' in _srv_src_chk and f'APP_CODENAME = "{_pm_smk.FIELDKIT_RUNTIME_CODENAME}"' in _srv_src_chk
    assert "stock_vault/file_hosts.db" in _srv_src_chk and "low_t == \"/world\"" in _srv_src_chk
    assert "unsloth/gemma-4-E4B-it-GGUF" in (ROOT / "fieldkit" / "model_gallery.py").read_text(encoding="utf-8") and "MODEL_BAG = avs_model_gallery.CURATED_LLM_MODELS" in _srv_src_chk
    for _wmw_f in ("custom_ui/README.md", "custom_ui/_template_wmw/index.html", "custom_ui/_template_wmw/wmw.json", "custom_ui/_template_wmw/fieldos_client.js"):
        assert (ROOT / _wmw_f).is_file(), f"Missing Custom WMW SDK file: {_wmw_f}"
    assert "serve_stock_windshield_ui" in _srv_src_chk and "serve_custom_ui_asset" in _srv_src_chk
    for _doc_f in ("MYOF_MANUAL.md", "SECURITY.md", "ARCHITECTURE.md", "AGENTS.md", "DEVELOPER_GUIDE.md", "AOCC.md"):
        assert (ROOT / _doc_f).is_file(), f"Missing MIT dev/hygiene file: {_doc_f}"
    assert "Deprecated Compatibility Door" in (ROOT / "AOCC.md").read_text(encoding="utf-8")
    _emblem_txt = (ROOT / "release_emblem.svg").read_text(encoding="utf-8")
    assert "Fieldkit LLM Core Emblem" in _emblem_txt and "<text" not in _emblem_txt, "release_emblem.svg must be valid timeless core emblem"
    assert "Source-Owner Credits" in (ROOT / "README.md").read_text(encoding="utf-8")
    assert "about-source-credits-card" in (ROOT / "ui_studio.html").read_text(encoding="utf-8")
    for _v1011_f in ("fieldkit/ui/v10_ux.js", "fieldkit/ui/v10_hf_gallery.js", "fieldkit/model_gallery.py", "fieldkit/themes/vaporwave.css", "fieldkit/themes/frutiger_aero.css"):
        assert (ROOT / _v1011_f).is_file(), f"Missing v10.1.1 asset: {_v1011_f}"
    _man_ota_chk = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8")).get("files", {})
    from fieldkit import updater as _upd_ota_chk
    import manager as _mgr_ota_chk
    _bad_u = [f for f in _man_ota_chk if not _upd_ota_chk.is_managed_ota_path(f)]
    _bad_m = [f for f in _man_ota_chk if not _mgr_ota_chk.is_managed_ota_path(f)]
    assert not _bad_u and not _bad_m, f"Manifest files rejected by OTA allowlist! updater={_bad_u}, manager={_bad_m}"
    _dot_in_man = [f for f in _man_ota_chk if f.startswith(".") or "/." in f]
    assert not _dot_in_man, f"Hidden repo dotfiles should not be tracked in manifest.json: {_dot_in_man}"
    assert (ROOT / "fieldkit" / "schemas" / "openapi_contract.json").is_file(), "Missing fieldkit/schemas/openapi_contract.json!"
    assert (ROOT / "scripts" / "release_check.py").is_file() and (ROOT / "DEVCHAT.md").is_file() and (ROOT / "FIELDKIT_LLM_MANIFESTO.md").is_file() and (ROOT / "WHY_WE_REBRANDED.md").is_file() and (ROOT / "fieldkit" / "themes" / "fieldkit_slate.json").is_file(), "Missing Phase 4 release_check.py or DEVCHAT.md!"
    if (ROOT / "MYOF" / "fieldkit").is_dir():
        for _myof_shared in ("fieldkit/power10_guard.py", "fieldkit/model_gallery.py", "fieldkit/wmw_socket.py", "fieldkit/routers/__init__.py"):
            assert (ROOT / _myof_shared).read_bytes() == (ROOT / "MYOF" / _myof_shared).read_bytes(), f"MYOF parity drift in {_myof_shared}!"

    assert rack_ops.is_aries_privileged_mutation("/api/workspaces/create", "POST") and rack_ops.is_aries_privileged_mutation("/api/presets/save", "POST")
    assert rack_ops.is_aries_privileged_mutation("/api/kiln/generate", "POST") and rack_ops.is_aries_privileged_mutation("/api/bundle/install", "POST")
    assert not rack_ops.is_aries_privileged_mutation("/api/kiln/status", "GET") and not rack_ops.is_aries_privileged_mutation("/api/bundle/character_card", "GET")
    from fieldkit import unified_bundle as _ub_smk
    assert _ub_smk.run_self_test() == "UNIFIED_BUNDLE_SELFTEST_OK"
    from fieldkit import file_undo as _fu_smk
    assert _fu_smk.run_self_test() == "FILE_UNDO_SELFTEST_OK"
    from fieldkit import inference_boost as _ib_smk, llama_sidecar as _ls_smk
    assert _ib_smk.run_self_test() == "INFERENCE_BOOST_SELFTEST_OK"
    assert _ls_smk.run_self_test() == "LLAMA_SIDECAR_SELFTEST_OK"
    assert (ROOT / "fieldkit" / "ui" / "settings_core.js").is_file() and (ROOT / "fieldkit" / "ui" / "responsive.css").is_file()
    assert (ROOT / "fieldkit" / "ui" / "icons.js").is_file(), "Missing fieldkit/ui/icons.js!"
    assert (ROOT / "scripts" / "myof_init.py").is_file() and (ROOT / "fieldkit" / "schemas" / "tools.json").is_file()
    assert (ROOT / "fieldkit" / "ui" / "artifacts.js").is_file(), "Missing fieldkit/ui/artifacts.js!"
    assert "fieldos_action_to_workbench_code(" in _srv_src_chk and "run_polyglot_workbench(" in _srv_src_chk
    assert "API_VAULT_PATH.write_text(" not in _srv_src_chk and "CONFIG_PATH.write_text(" not in _srv_src_chk, "Non-atomic vault/config write detected!"
    assert "if token != expected:" not in _srv_src_chk and "if tok_hdr != avs_security.BOOT_SESSION_TOKEN:" not in _srv_src_chk, "Non-constant-time token check detected!"
    from fieldkit import mcp_bridge as _mcp_smk
    assert not _mcp_smk.MCPClientBridge.validate_mcp_endpoint_url("https://169.254.169.254/latest/meta-data/")[0]
    assert _mcp_smk.run_self_test() == "MCP_BRIDGE_SELFTEST_OK"
    assert rack_ops.is_aries_privileged_mutation("/api/mcp/tools/call", "POST")
    from fieldkit import portable_paths as _pp_smk
    assert _pp_smk.run_self_test() == "PORTABLE_PATHS_SELFTEST_OK"
    assert hardware_monitor.run_self_test() == "HARDWARE_MONITOR_SELFTEST_OK"
    from fieldkit import chat_store as _cs_smk
    assert _cs_smk.run_self_test() == "CHAT_STORE_SELFTEST_OK"
    from fieldkit import vt_cache as _vtc_smk
    assert _vtc_smk.run_self_test() == "VT_CACHE_SELFTEST_OK"
    from fieldkit import provider_adapter as _pa_smk
    assert _pa_smk.run_self_test() == "PROVIDER_ADAPTER_SELFTEST_OK"
    from fieldkit import rpc_contracts as _rc_smk
    assert _rc_smk.run_self_test() == "RPC_CONTRACTS_SELFTEST_OK"
    _rc_audit = _rc_smk.run_parity_audit(ROOT)
    assert _rc_audit["ok"] and _rc_audit["rpc_method_count"] >= 63 and _rc_audit["error_code_count"] == 22, f"RPC parity audit failed: {_rc_audit}"
    from fieldkit import process_guard as _pg_smk
    assert _pg_smk.run_self_test() == "PROCESS_GUARD_SELFTEST_OK"
    _pe_stdin = tool_sdk.build_sanitized_polyglot_env(ROOT, "stdin_chk", '{"k":"v"}')
    assert "AVS_TOOL_ARGS" not in _pe_stdin and _pe_stdin.get("AVS_PAYLOAD_TRANSPORT") == "stdin"
    from fieldkit import error_hub as _eh_smk
    assert _eh_smk.SUPPORT_TICKET_EMAIL == "enzeeeru@proton.me"
    assert _eh_smk.run_self_test() == "ERROR_HUB_SELFTEST_OK"
    assert rack_ops.is_aries_privileged_mutation("/api/errors/ticket_bundle", "POST")
    with _eh_smk.correlation_scope() as _smk_cid:
        _pe = tool_sdk.build_sanitized_polyglot_env(ROOT, "smoke_tool", "{}")
        assert _pe.get("AVS_CORRELATION_ID") == _smk_cid
    from fieldkit import sqlite_wal as _wal_smk
    import tempfile as _wal_tf
    assert _wal_smk.check_sqlite_wal_version("3.51.3")["safe"] is True
    assert _wal_smk.check_sqlite_wal_version("3.52.1")["safe"] is True
    assert _wal_smk.check_sqlite_wal_version("3.44.6")["safe"] is True
    assert _wal_smk.check_sqlite_wal_version("3.50.7")["safe"] is True
    assert _wal_smk.check_sqlite_wal_version("3.51.2")["safe"] is False
    assert _wal_smk.check_sqlite_wal_version("3.40.1")["safe"] is False
    assert _wal_smk.check_sqlite_wal_version("3.52.0")["safe"] is False
    assert _wal_smk.check_sqlite_wal_version("3.52.0")["status"] == "withdrawn_unsafe"
    with _wal_tf.TemporaryDirectory(prefix="avs_wal_smk_") as _wtd:
        _wdb = Path(_wtd) / "wal_smoke.db"
        with _wal_smk.open_wal_connection(_wdb) as _wc:
            assert str(_wc.execute("PRAGMA journal_mode").fetchone()[0]).lower() == "wal"
            assert int(_wc.execute("PRAGMA busy_timeout").fetchone()[0]) == 5000
            assert int(_wc.execute("PRAGMA journal_size_limit").fetchone()[0]) == 67108864
        assert _wal_smk.get_wal_health(_wdb)["active_connections"] == 0
        _wt = _wal_smk.run_wal_torture_test(_wdb, duration_sec=1.5, num_writers=6, num_readers=12, checkpoint_interval_sec=0.7)
        assert _wt["ok"] and _wt["error_count"] == 0 and _wt["final_wal_bytes"] == 0 and _wt["active_connections_after"] == 0, f"WAL smoke stress failed: {_wt}"
    from fieldkit import sandbox_lab as _sl_smk
    # AVS-856-03: Aries Script Shield red-team bypass fixtures + Strongbox-verified SHA-256 tamper quarantine
    _rt_smk = _sl_smk.run_red_team_fixtures(ROOT)
    assert _rt_smk["ok"] and _rt_smk["clean_plugin_ok"], f"AVS-856-03 red-team suite failed: {_rt_smk}"
    if _sb_smk.HAS_CRYPTOGRAPHY:
        with _wal_tf.TemporaryDirectory(prefix="avs_pin_smk_") as _ptd:
            _pbase = Path(_ptd)
            (_pbase / "stock_vault").mkdir(parents=True, exist_ok=True)
            _psb = _sb_smk.StrongboxManager(_pbase, kdf_n=16384, kdf_r=8, kdf_p=1)
            assert _psb.setup_strongbox("PinAdmin", "PinGuard#2026")["ok"]
            _pscript = _pbase / "demo_pin_tool.py"
            _pscript.write_text("import math\ndef run(x): return math.sqrt(x)\n", encoding="utf-8")
            _ap_res = _ss_smk.approve_script_hash(_pbase, _pscript, note="smoke pin", strongbox=_psb)
            assert _ap_res["ok"] and _ap_res["strongbox_verified"] is True
            _sc1 = _ss_smk.scan_script_file(_pscript, base_dir=_pbase, strongbox=_psb)
            assert _sc1["approved"] is True and _sc1["strongbox_verified"] is True and _sc1["quarantined"] is False
            # Modify a single byte on disk -> MUST invalidate approval and quarantine immediately!
            _pscript.write_text("import math\ndef run(x): return math.sqrt(x) \n", encoding="utf-8")
            _sc2 = _ss_smk.scan_script_file(_pscript, base_dir=_pbase, strongbox=_psb)
            assert _sc2["approved"] is False and _sc2["pin_tampered"] is True and _sc2["quarantined"] is True
    assert hasattr(_sl_smk, "run_contained_python") and hasattr(_sl_smk, "detonate_and_analyze")
    assert _ss_smk.is_verified_official_whitelist(ROOT / "custom_tools" / "coder_forge.py", (ROOT / "custom_tools" / "coder_forge.py").read_bytes(), ROOT) is True
    assert rack_ops.is_headless(["--headless"]) is True
    assert rack_ops.check_remote_bearer_auth("/status", {"authorization": "Bearer k1"}, expected_key="k1")[0] is True
    assert rack_ops.check_remote_bearer_auth("/status", {}, expected_key="k1")[1] == 401
    assert hasattr(webdav, "handle_webdav_request")
    _vs_off = vibe_state.build_vibe_prompt_cue(vibe_state.default_state(), enabled=False, workspace_mode="roleplay")
    assert _vs_off == ""
    _sp_svg_m = re.search(r"(<svg[\s\S]*?</svg>)", specpulse_ui.SPECPULSE_V2_HTML)
    assert _sp_svg_m and ET.fromstring(_sp_svg_m.group(1)) is not None
    _vg_plan = vram_guard.build_stepped_offload_plan(model_size_gb=7.0, total_vram_gb=8.0, used_vram_mb=900, n_ctx=4096)
    assert _vg_plan["tight_vram"] is True and 0 < _vg_plan["attempts"][0][0] < 32 and _vg_plan["attempts"][-1][0] == 0
    print("[PASS 3/7] All 23 modular fieldkit/ components (incl. Aries SDK, Rack, WebDAV, Vibe, SpecPulse 2.0 & VRAM Guard), UI assets, SVGs & PDF verified.")

    # 4. Verify isolated subprocess Workbench execution + Safe Auto gate
    wb_ok = workbench.run_workbench_subprocess("print(6 * 7)", ROOT / ".temp_cache", port=8000, token="smoke", timeout_sec=10, trust_level="safe_auto")
    assert wb_ok["ok"] and "42" in str(wb_ok["output"]), f"Workbench failed: {wb_ok}"
    wb_blk = workbench.run_workbench_subprocess("import os; os.system('echo nope')", ROOT / ".temp_cache", port=8000, token="smoke", timeout_sec=10, trust_level="safe_auto")
    assert not wb_blk["ok"], f"Expected Safe Auto gate to block os.system: {wb_blk}"
    wb_tb = workbench.run_workbench_subprocess("print(toolbox.help('files'))", ROOT / ".temp_cache", port=8000, token="smoke", timeout_sec=10, trust_level="safe_auto")
    assert wb_tb["ok"] and "toolbox.files.read(path)" in str(wb_tb["output"]), f"ArVOS toolbox help in subprocess failed: {wb_tb}"
    wb_hint = workbench.run_workbench_subprocess("toolbox.files.reed('x')", ROOT / ".temp_cache", port=8000, token="smoke", timeout_sec=10, trust_level="safe_auto")
    assert (not wb_hint["ok"]) and "[SELF-REPAIR HINT]" in str(wb_hint.get("output", "")), f"Surgical self-repair hint missing: {wb_hint}"
    print("[PASS 4/7] Isolated subprocess Workbench, ArVOS toolbox & Safe Auto gate passed.")

    # 5. Verify Bootstrapper (manager.py) dynamic version & repo defaults
    import manager
    rt_ver = manager.detect_runtime_version()
    assert rt_ver and rt_ver != "unhydrated", f"Unexpected runtime version: {rt_ver}"
    assert manager.get_configured_github_repo(), "GitHub repo default should be non-empty"
    assert {"Launch.bat", "Launch.sh", "manager.py"} == manager.FROZEN_BOOTSTRAP_FILES
    # Verify CRLF-tolerant Git blob SHA-1 matcher & Python syntax gate
    lf_sample = b"print('ok')\n"
    crlf_sample = b"print('ok')\r\n"
    lf_blob_sha = manager._git_blob_sha1(lf_sample)
    assert manager._matches_git_blob_sha(crlf_sample, lf_blob_sha, "fieldkit/test.py")
    assert manager._verify_python_bytes(b"x = 1 + 2\n", "ok.py")[0]
    assert not manager._verify_python_bytes(b"def broken(:\n", "bad.py")[0]
    assert not (ROOT / ".gitattributes").exists() or (ROOT / ".gitattributes").is_file()
    # Permanent Windows CMD.exe & Unix Shell Launcher Linter (prevents flash-and-dip parse crashes!)
    bat_raw = (ROOT / "Launch.bat").read_bytes()
    assert b"\r\n" in bat_raw, "Launch.bat must use CRLF line endings for Windows cmd.exe!"
    bat_lines = bat_raw.decode("utf-8").splitlines()
    paren_depth = 0
    for b_idx, b_ln in enumerate(bat_lines, 1):
        s_ln = b_ln.strip()
        if not s_ln or s_ln.upper().startswith("REM ") or s_ln.startswith("::"):
            continue
        if paren_depth > 0 and ")" in s_ln and s_ln != ")":
            assert False, f"Launch.bat L{b_idx}: unescaped ')' inside parenthesized block breaks cmd.exe: {s_ln}"
        if s_ln.endswith("("):
            paren_depth += 1
        elif s_ln == ")":
            paren_depth = max(0, paren_depth - 1)
    assert paren_depth == 0, "Launch.bat has unbalanced parenthesized blocks!"
    # Permanent Launch.bat `for /f` crash guard (no unescaped > or nested parens inside in (...))
    for _b_i, _b_l in enumerate(bat_lines, 1):
        if _b_l.strip().lower().startswith("for /f") and (">=" in _b_l or "(3," in _b_l):
            assert False, f"Launch.bat L{_b_i}: unsafe >= or nested parens inside for /f breaks cmd.exe: {_b_l}"
    # Permanent Tcl/Tk 8.6 BMP Guard on manager.py (prevents silent pythonw crash on U+10000+ emoji!)
    _mgr_raw = (ROOT / "manager.py").read_text(encoding="utf-8")
    _non_bmp = [f"U+{ord(c):04X}" for c in _mgr_raw if ord(c) > 0xFFFF]
    assert not _non_bmp, f"manager.py contains non-BMP chars that crash Windows Tcl/Tk 8.6: {_non_bmp[:5]}"
    _flt_fonts = re.findall(r"font\s*=\s*\(\s*['\"][^'\"]+['\"]\s*,\s*\d+\.\d+", _mgr_raw)
    assert not _flt_fonts, f"manager.py contains float Tk font sizes (Tcl/Tk 8.6 requires integers): {_flt_fonts[:5]}"
    assert '/SERVER_PORT}/shutdown"' not in _mgr_raw and '{SERVER_PORT}/shutdown"' not in _mgr_raw, "manager.py must call /system/shutdown (not 404 /shutdown)!"
    assert '"%HYD_PY%" "%~dp0"' not in bat_raw.decode("utf-8"), "Launch.bat must pass \"%~dp0.\" (not trailing backslash \"%~dp0\") to Python!"
    sh_raw = (ROOT / "Launch.sh").read_bytes()
    assert b"\r\n" not in sh_raw, "Launch.sh must use LF-only line endings for macOS/Linux!"
    _lock_p = ROOT / "requirements.lock.txt"
    assert _lock_p.is_file(), "Missing requirements.lock.txt!"
    _locked_map = manager.load_locked_requirements(_lock_p)
    for _pkg_name, _ in manager.CORE_PACKAGES:
        _pk_norm = _pkg_name.lower().replace("_", "-")
        assert _pk_norm in _locked_map, f"CORE_PACKAGES item '{_pkg_name}' missing from requirements.lock.txt!"
        assert ">=" in _locked_map[_pk_norm] and "<" in _locked_map[_pk_norm], f"Unbounded specifier in requirements.lock.txt for '{_pkg_name}': {_locked_map[_pk_norm]}"
    _df_txt = (ROOT / "deploy" / "Dockerfile").read_text(encoding="utf-8")
    assert "requirements.lock.txt" in _df_txt and "cryptography" in _df_txt, "deploy/Dockerfile must install via requirements.lock.txt!"
    assert updater.is_managed_ota_path("requirements.lock.txt") and updater.is_managed_ota_path("custom_locales/README.md")
    print(f"[PASS 5/7] Bootstrapper (manager.py) + Commit-Pinned Tree Sync & Syntax Gate verified (runtime v{rt_ver}).")

    # 6. Verify ui_studio.html integrity
    ui_txt = (ROOT / "ui_studio.html").read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in ui_txt and "</html>" in ui_txt
    for dom_id in (
        "cfg-bsky-handle", "cfg-bsky-pass", "cfg-bsky-enabled", "cfg-tg-token", "cfg-sp-id",
        "quick-lang-select", "spellcheck-btn", "spellcheck-bar", "cfg-ui-lang", "cfg-speech-locale",
        "cfg-translate-bridge", "cfg-spellcheck-enabled", "cfg-argos-from", "cfg-argos-to", "manual-toc-bar",
        "tab-commands", "commands-search-input", "commands-sheet-container", "about-release-emblem", "cfg-cs-provider", "cs-quick-url-input",
        "leo-composer", "composer-media-tray", "leo-skills-popover", "leo-attach-popover",
        "view-cloud", "view-telegram", "avs-lightbox", "global-drop-overlay",
        "cfg-tg-typing-mode", "tg-sticker-pack-input", "av-orig-btn", "wall-orig-btn",
        "view-search", "web-search-input", "mini-browser-frame", "studio-config-search", "leo-stream-pill", "stream-toggle-pill",
        "update-avail-pill", "ota-check-box", "ota-include-bootstrap", "cfg-auto-check-updates",
        "tab-advanced", "telemetry-popover", "top-speed-pill", "sidebar-speed-preset",
        "gr-delirium_guard", "gr-lore_referee", "gr-uncertainty_web_rescue", "gr-kv_prefix_lock",
        "cfg-local-ctx-size", "cfg-search-engine", "web-search-diag-banner",
        "adv-client-runtime", "steam-client-footer", "mb-media-tray-btn", "mini-browser-media-tray",
        "cfg-launch-mode", "cfg-bg-daemon", "cfg-bootstrap-auto-upd", "cfg-auto-dl-chromium",
        "diag-health-card", "diag-health-results", "appearance-special-themes", "cfg-win-opacity", "cfg-win-backdrop", "cfg-client-engine", "smartapi-gateway-card", "gateway-conformance-out", "gr-context_crusher", "gr-frontend_design_craft", "cloud-sort-select", "cloud-up-btn", "tg-mirror-status-pill", "lb-prev-btn", "lb-next-btn", "avs-asset-crop-modal", "crop-pop-canvas", "crop-pop-zoom", "crop-pop-x", "crop-pop-y", "crop-pop-opacity", "pin-assistant-model", "pin-roleplay-model", "cfg-dual-preload", "dual-pool-pill", "export-progress-box", "export-prog-bar", "zip-import-progress-box", "folder-import-progress-box", "tab-plugins", "avs-plugin-config-modal", "aries-thermal-card", "cfg-vram-first-nommap", "cfg-kv-in-ram", "cfg-ram-warm-standby", "cfg-gpu-layers-mode", "topbar-connect-pill", "localhost-url-link", "aries-vibe-card", "rack-ops-card", "cloud-dlna-drop-only-toggle", "cloud-webdav-toggle"
    ):
        assert f'id="{dom_id}"' in ui_txt, f"Missing UI DOM element: {dom_id}"
    # Permanent Strict JavaScript Tokenizer & Syntax Gate (catches unclosed try/catch, braces, strings & templates!)
    def _validate_js_strict(label: str, src: str):
        i, n, line = 0, len(src), 1
        stack, tokens, errs = [], [], []
        while i < n:
            ch = src[i]
            if ch == "\n":
                line += 1; i += 1; continue
            if ch == "/" and i + 1 < n and src[i + 1] == "/":
                while i < n and src[i] != "\n": i += 1
                continue
            if ch == "/" and i + 1 < n and src[i + 1] == "*":
                i += 2
                while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                    if src[i] == "\n": line += 1
                    i += 1
                i += 2; continue
            if ch in ("'", '"'):
                q, sl = ch, line; i += 1
                while i < n and src[i] != q:
                    if src[i] == "\\": i += 2; continue
                    if src[i] == "\n": errs.append(f"{label} L{sl}: Unterminated string"); break
                    i += 1
                i += 1; tokens.append(("STR", "", sl)); continue
            if ch == "`":
                sl = line; i += 1; td = 0
                while i < n:
                    if src[i] == "\\": i += 2; continue
                    if src[i] == "\n": line += 1; i += 1; continue
                    if src[i] == "`" and td == 0: i += 1; break
                    if src[i] == "$" and i + 1 < n and src[i + 1] == "{": td += 1; i += 2; continue
                    if src[i] == "}" and td > 0: td -= 1; i += 1; continue
                    if src[i] == "{" and td > 0: td += 1; i += 1; continue
                    i += 1
                else:
                    errs.append(f"{label} L{sl}: Unterminated template literal")
                tokens.append(("TPL", "", sl)); continue
            if ch == "/":
                prev = tokens[-1] if tokens else ("OP", "", 0)
                if prev[0] in ("OP", "OPEN", "SEMI") or (prev[0] == "ID" and prev[1] in ("return", "case", "throw", "typeof", "in", "of", "new", "void", "delete", "yield", "await")):
                    sl = line; i += 1; ic = False
                    while i < n:
                        if src[i] == "\\": i += 2; continue
                        if src[i] == "[": ic = True
                        elif src[i] == "]": ic = False
                        elif src[i] == "/" and not ic:
                            i += 1
                            while i < n and src[i].isalpha(): i += 1
                            break
                        elif src[i] == "\n": errs.append(f"{label} L{sl}: Unterminated regex"); break
                        i += 1
                    tokens.append(("REGEX", "", sl)); continue
            if ch in "([{":
                stack.append((ch, line)); tokens.append(("OPEN", ch, line)); i += 1; continue
            if ch in ")]}":
                mm = {")": "(", "]": "[", "}": "{"}
                if not stack or stack[-1][0] != mm[ch]:
                    errs.append(f"{label} L{line}: Unexpected '{ch}'")
                else:
                    stack.pop()
                tokens.append(("CLOSE", ch, line)); i += 1; continue
            if ch.isalpha() or ch in ("_", "$"):
                st = i
                while i < n and (src[i].isalnum() or src[i] in ("_", "$")): i += 1
                tokens.append(("ID", src[st:i], line)); continue
            if ch == ";":
                tokens.append(("SEMI", ";", line)); i += 1; continue
            if ch.isspace():
                i += 1; continue
            if ch.isdigit():
                while i < n and (src[i].isalnum() or src[i] == "."): i += 1
                tokens.append(("NUM", "", line)); continue
            tokens.append(("OP", ch, line)); i += 1
        for uc, ul in stack:
            errs.append(f"{label} L{ul}: Unclosed '{uc}'")
        for ti, (tk, tv, tl) in enumerate(tokens):
            if tk == "ID" and tv == "try" and ti + 1 < len(tokens) and tokens[ti + 1][1] == "{":
                d, j = 0, ti + 1
                while j < len(tokens):
                    if tokens[j][1] == "{": d += 1
                    elif tokens[j][1] == "}":
                        d -= 1
                        if d == 0: break
                    j += 1
                nxt = tokens[j + 1] if (j + 1) < len(tokens) else ("EOF", "", tl)
                if not (nxt[0] == "ID" and nxt[1] in ("catch", "finally")):
                    errs.append(f"{label} L{tl}: 'try' missing catch/finally")
        assert not errs, f"JS syntax errors in {label}: " + "; ".join(errs[:6])

    for _jf in sorted((ROOT / "fieldkit" / "ui").glob("*.js")):
        _validate_js_strict(_jf.name, _jf.read_text(encoding="utf-8"))
    for _si, _sc in enumerate(re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>", ui_txt), 1):
        _validate_js_strict(f"ui_studio.html#<script#{_si}>", _sc)
    _css_chk = (ROOT / "fieldkit" / "ui" / "studio.css").read_text(encoding="utf-8")
    assert len(re.findall(r"@media\s*\(\s*max-width\s*:\s*960px\s*\)", _css_chk)) == 1, "Duplicate @media (max-width: 960px) in studio.css!"
    assert len(re.findall(r"@media\s*\(\s*max-width\s*:\s*960px\s*\)", ui_txt)) == 1, "Duplicate @media (max-width: 960px) in ui_studio.html!"
    assert "/fk_ui/v9_cockpit.js" in ui_txt and "/fk_ui/error_tickets.js" in ui_txt, "Missing v9 modular cockpit script tags in ui_studio.html!"
    _all_ui_bundle = ui_txt + "\n" + "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "fieldkit" / "ui").glob("*.js")))
    for _b2_ep in ("/api/strongbox/panic", "/api_vault/probe", "/api/shield/vt_status", "/api/shield/vt_drain", "/api/errors/ticket_bundle", "enzeeeru@proton.me", "/api/vram/preflight", "/api/jobs", "/api/jobs/recover", "updateLiveTokenContextMeter", "/api/workspaces", "/api/presets", "/api/mcp/status", "/api/mcp/servers/stdio/inspect", "/api/mcp/tools/call", "/api/mcp/audit", "/api/chat/tree/", "/api/chat/split_eval", "/chat/message/update", "/api/rpc/contracts", "/api/lang/proofread", "/api/lang/locales", "/api/lang/template", "/api/lang/dictionary/add", "AVS_RPC_CONTRACTS", "/api/errors/send_report", "updateTopbarJobsPill", "refreshChatTreeState", "forkFromMessageUI", "switchSiblingTurnUI", "inlineEditMessageUI", "openFileHostShareModal", "refreshFileHostsSettingsUI", "browseRemoteMountUI", "openActiveDropsViewUI", "openWorldPulseView", "pauseWorldPulseView", "toggleWorldPulseMode", "askAiToBriefWorldRegion", "applyMasterPresetTopbarUI", "resetMasterPresetTopbarUI", "updateProminentLanChipUI"):
        assert _b2_ep in _all_ui_bundle, f"Pass B2 UI missing required endpoint/email wiring: {_b2_ep}"
    _html_no_sc = re.sub(r"<script[\s\S]*?</script>", "", ui_txt, flags=re.I)
    _id_seen = set()
    for _eid in re.findall(r'\bid=["\']([^"\']+)["\']', _html_no_sc):
        assert _eid not in _id_seen, f"Duplicate static HTML id='{_eid}' in ui_studio.html!"
        _id_seen.add(_eid)
    print("[PASS 6/7] ui_studio.html DOM, all fieldkit/ui/*.js & inline JS Strict Syntax Gate verified.")

    # 7. Verify manifest.json SHA-256 checksums for every file present on disk
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    files_map = manifest.get("files") or {}
    assert files_map, "manifest.json has no files listed"
    checked = 0
    for rel_path, expected_sha in files_map.items():
        fp = ROOT / rel_path
        assert fp.exists(), f"File listed in manifest.json missing on disk: {rel_path}"
        raw_b = fp.read_bytes()
        assert updater.matches_sha256_tolerant(raw_b, expected_sha, rel_path), f"SHA-256 mismatch for {rel_path}"
        checked += 1
    print(f"[PASS 7/7] manifest.json (v{manifest.get('version')}) verified ({checked} SHA-256 checksums matched).")

    import importlib.util as _ilu_bw
    _sp_bw = _ilu_bw.spec_from_file_location("_test_backend_wiring", str(ROOT / "tests" / "test_backend_wiring.py"))
    _mod_bw = _ilu_bw.module_from_spec(_sp_bw)
    _sp_bw.loader.exec_module(_mod_bw)
    print(f"[PASS 7B/7] {_mod_bw.run_all()}")
    print("=== ALL 7 SMOKE CHECKS PASSED! ===")
    return 0


def _log_smoke_failure(exc: BaseException) -> None:
    try:
        from fieldkit import error_hub as _eh_f
        cid = _eh_f.get_correlation_id(create_if_missing=True)
        tkt = _eh_f.generate_ticket_id(cid, code="ERR-18", source="smoke_test")
        line = _eh_f.format_unified_log_line(
            code="ERR-18",
            ticket_id=tkt,
            correlation_id=cid,
            source="smoke_test",
            title="Smoke Suite Failed",
            message=f"{type(exc).__name__}: {exc}",
        ) + "\n"
        with open(ROOT / "error_audit.log", "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as _smoke_exc:
        _log_smoke_failure(_smoke_exc)
        raise
