#!/usr/bin/env python3
"""
tests/test_backend_wiring.py — Permanent v11.0.0 "Granite" Backend Modularity & Wiring Gate.
100% Python Standard Library.
"""
from __future__ import annotations

import ast
import importlib.util
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from avs import kernel as avs_kernel
from avs import power10_guard as avs_p10
from avs import wmw_socket as avs_wmw_socket
from avs import workbench as avs_workbench


def _extract_set_literal(src: str, varname: str) -> set:
    m = re.search(rf"{varname}\s*=\s*(\{{[\s\S]*?\}})", src)
    assert m, f"Could not locate {varname} set literal"
    return set(ast.literal_eval(m.group(1)))


def check_zero_import_cycles() -> int:
    adj = {}
    avs_py = sorted((ROOT / "avs").rglob("*.py"))
    for pf in avs_py:
        rel = pf.relative_to(ROOT).as_posix()
        mod_name = rel[:-3].replace("/", ".").removesuffix(".__init__")
        tree = ast.parse(pf.read_text(encoding="utf-8"), filename=rel)
        deps = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module == "avs":
                    for a in node.names:
                        deps.add(f"avs.{a.name}")
                elif node.module.startswith("avs."):
                    deps.add(node.module)
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith("avs."):
                        deps.add(a.name)
        adj[mod_name] = sorted(d for d in deps if d != mod_name)

    cycles, visited, rec = [], set(), []
    def _dfs(u: str) -> None:
        visited.add(u); rec.append(u)
        for v in adj.get(u, []):
            if v in rec:
                cycles.append(" -> ".join(rec[rec.index(v):] + [v]))
            elif v not in visited and v in adj:
                _dfs(v)
        rec.pop()
    for m in sorted(adj):
        if m not in visited:
            _dfs(m)
    assert not cycles, f"Circular imports detected in avs/: {cycles}"
    return len(adj)


def check_guarded_third_party_imports() -> int:
    stdlib = set(getattr(sys, "stdlib_module_names", set()))
    avs_py = sorted((ROOT / "avs").rglob("*.py"))
    bad = []
    for pf in avs_py:
        rel = pf.relative_to(ROOT).as_posix()
        tree = ast.parse(pf.read_text(encoding="utf-8"), filename=rel)
        for node in tree.body:
            if isinstance(node, ast.Import):
                for a in node.names:
                    top = a.name.split(".")[0]
                    if top not in stdlib and top != "avs":
                        bad.append(f"{rel}:{node.lineno} import {a.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top not in stdlib and top != "avs":
                    bad.append(f"{rel}:{node.lineno} from {node.module}")
    assert not bad, f"Unguarded top-level third-party imports in avs/: {bad}"
    return len(avs_py)


def check_routes_and_router_ctx() -> tuple[int, int]:
    srv_txt = (ROOT / "assistant_server.py").read_text(encoding="utf-8")
    route_map = {}
    for pf in [ROOT / "assistant_server.py"] + sorted((ROOT / "avs/routers").glob("*.py")):
        rel = pf.relative_to(ROOT).as_posix()
        for i, line in enumerate(pf.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r'\s*@(?:app|router)\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']', line)
            if m:
                route_map.setdefault((m.group(1).upper(), m.group(2)), []).append(f"{rel}:{i}")
    dups = {k: v for k, v in route_map.items() if len(v) > 1}
    assert not dups, f"Duplicate/shadowed FastAPI routes detected: {dups}"

    m_ctx = re.search(r"_MOUNTED_ROUTERS\s*=\s*avs_routers\.mount_all_routers\(app,\s*\{([\s\S]*?)\}\)", srv_txt)
    assert m_ctx, "mount_all_routers ctx dict not found"
    passed = set(re.findall(r'"([a-zA-Z0-9_]+)"\s*:', m_ctx.group(1)))
    consumed, router_count = set(), 0
    for rp in sorted((ROOT / "avs/routers").glob("*.py")):
        if rp.name == "__init__.py":
            continue
        router_count += 1
        rt = rp.read_text(encoding="utf-8")
        req = set(re.findall(r'ctx\[\s*["\']([a-zA-Z0-9_]+)["\']\s*\]', rt))
        opt = set(re.findall(r'ctx\.get\(\s*["\']([a-zA-Z0-9_]+)["\']', rt))
        miss = sorted(req - passed)
        assert not miss, f"Router {rp.name} requires missing ctx keys: {miss}"
        consumed |= req | opt
    unused = sorted(passed - consumed)
    assert not unused, f"assistant_server.py passes unused router ctx keys: {unused}"
    return len(route_map), router_count


def check_arvos_three_way_parity() -> int:
    srv_tree = ast.parse((ROOT / "assistant_server.py").read_text(encoding="utf-8"))
    live_methods = set()
    for node in ast.walk(srv_tree):
        if isinstance(node, ast.ClassDef) and node.name == "_LiveInProcessVault":
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    live_methods.add(item.name)

    with tempfile.TemporaryDirectory(prefix="avs_wb_shim_") as td:
        shim_p = avs_workbench.write_dynamic_vault_shim(Path(td), port=8000, token="t")
        shim_tree = ast.parse(shim_p.read_text(encoding="utf-8"))
        shim_symbols = set()
        for node in shim_tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                shim_symbols.add(node.name)
            elif isinstance(node, ast.Assign):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name):
                        shim_symbols.add(tgt.id)

    total, miss_live, miss_shim = 0, [], []
    for bname, (_, mspecs) in avs_kernel.ARVOS_BRANCH_SPECS.items():
        for m in mspecs:
            total += 1
            if m.backend_attr not in live_methods:
                miss_live.append(f"{bname}.{m.name}->{m.backend_attr}")
            if m.backend_attr not in shim_symbols:
                miss_shim.append(f"{bname}.{m.name}->{m.backend_attr}")
    assert not miss_live, f"Missing on _LiveInProcessVault: {miss_live}"
    assert not miss_shim, f"Missing on avs/workbench.py subprocess shim: {miss_shim}"

    myof_rt = ROOT / "MYOF/myof_runtime.py"
    if myof_rt.is_file():
        sp = importlib.util.spec_from_file_location("_myof_wiring_chk", str(myof_rt))
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
        bridge = mod._MiniBackendBridge()
        miss_myof = []
        for bname in ("files", "search", "memory", "manager", "system"):
            for m in avs_kernel.ARVOS_BRANCH_SPECS[bname][1]:
                if not hasattr(bridge, m.backend_attr):
                    miss_myof.append(f"{bname}.{m.name}->{m.backend_attr}")
        assert not miss_myof, f"Missing on MYOF/_MiniBackendBridge: {miss_myof}"
    return total


def check_ota_strongbox_and_myof_sync() -> None:
    upd_s = (ROOT / "avs/updater.py").read_text(encoding="utf-8")
    mgr_s = (ROOT / "manager.py").read_text(encoding="utf-8")
    u_set = _extract_set_literal(upd_s, "OTA_ROOT_FILES")
    m_set = _extract_set_literal(mgr_s, "OTA_ROOT_FILES")
    assert u_set == m_set, f"OTA_ROOT_FILES drift! updater-only={sorted(u_set - m_set)}, manager-only={sorted(m_set - u_set)}"

    srv_s = (ROOT / "assistant_server.py").read_text(encoding="utf-8")
    m_sb = re.search(r"_sb_open_paths\s*=\s*\{[\s\S]*?\}", srv_s)
    assert m_sb and '"/api/wmw/plug"' in m_sb.group(0), "/api/wmw/plug must be in Strongbox _sb_open_paths"

    assert avs_wmw_socket.run_self_test() == "WMW_SOCKET_SELFTEST_OK"

    myof_avs = ROOT / "MYOF/avs"
    if myof_avs.is_dir():
        drift = []
        for p in sorted(myof_avs.rglob("*.py")):
            rel = p.relative_to(ROOT / "MYOF").as_posix()
            if rel == "avs/project_meta.py":
                continue
            rp = ROOT / rel
            if not rp.is_file() or p.read_bytes() != rp.read_bytes():
                drift.append(rel)
        assert not drift, f"MYOF/avs/* drifted from root avs/*: {drift}"



def check_wmw_socket_contract() -> int:
    """
    Layer 1 Fork-Protection Lock:
    Verifies EVERY route in `avs.wmw_socket.CANONICAL_ENDPOINTS` (26 endpoints) is registered
    with its exact HTTP method across `assistant_server.py` + `avs/routers/*.py`, and that
    `build_wmw_plug_manifest()` exposes the required 3-Pillar + 5-Cartridge contract keys.
    """
    registered = set()
    for pf in [ROOT / "assistant_server.py"] + sorted((ROOT / "avs/routers").glob("*.py")):
        for line in pf.read_text(encoding="utf-8").splitlines():
            m = re.match(r'\s*@(?:app|router)\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']', line)
            if m:
                registered.add((m.group(1).upper(), m.group(2)))

    missing = []
    for pin_name, spec in avs_wmw_socket.CANONICAL_ENDPOINTS.items():
        method, path = spec.split(" ", 1)
        if (method.upper(), path) not in registered:
            missing.append(f"{pin_name}: {spec}")
    assert not missing, f"BREAKING FORK CONTRACT — Missing WMW Socket endpoints: {missing}"

    plug = avs_wmw_socket.build_wmw_plug_manifest(ROOT, runtime_tier="full_avs")
    for req_k in ("ok", "socket_version", "runtime_tier", "modules", "pillars", "cartridges", "capabilities", "endpoints", "stream_events", "theme_tokens", "github"):
        assert req_k in plug, f"BREAKING FORK CONTRACT — Missing /api/wmw/plug key: '{req_k}'"
    assert len(plug["pillars"]) == 3 and len(plug["cartridges"]) == 5
    return len(avs_wmw_socket.CANONICAL_ENDPOINTS)


def run_all() -> str:
    n_mods = check_zero_import_cycles()
    check_guarded_third_party_imports()
    n_routes, n_routers = check_routes_and_router_ctx()
    n_arvos = check_arvos_three_way_parity()
    check_ota_strongbox_and_myof_sync()
    n_plug_eps = check_wmw_socket_contract()
    p10 = avs_p10.audit_granite_modules(ROOT)
    assert p10["ok"], f"Power-of-10 audit failed: {p10['issues']}"
    return f"BACKEND_WIRING_GRANITE_OK (mods={n_mods}, cycles=0, routers={n_routers}, routes={n_routes}, arvos_3way={n_arvos}/{n_arvos}, power10={p10['checked']}/{p10['checked']}, plug_contract={n_plug_eps}/{n_plug_eps})"


if __name__ == "__main__":
    print(f"[PASS] {run_all()}")
