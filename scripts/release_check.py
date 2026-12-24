"""
scripts/release_check.py — One-Command Release & Quality Gate for Fieldkit LLM.
100% Python Standard Library.

Usage:
  python scripts/release_check.py                  # Run full verification gate
  python scripts/release_check.py --sync-manifest  # Recompute manifest.json SHA-256 hashes + OpenAPI contract
  python scripts/release_check.py --pack out.zip   # Run ALL gates and pack verified ZIP (aborts on any failure)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _measure_routes() -> Tuple[int, int, List[Tuple[str, str]]]:
    routes = set()
    router_files = sorted((ROOT / "fieldkit" / "routers").glob("*.py"))
    for pf in [ROOT / "assistant_server.py"] + router_files:
        for line in pf.read_text(encoding="utf-8").splitlines():
            m = re.match(r'\s*@(?:app|router)\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']', line)
            if m:
                routes.add((m.group(1).upper(), m.group(2)))
    n_routers = len([p for p in router_files if p.name != "__init__.py"])
    return n_routers, len(routes), sorted(routes, key=lambda x: (x[1], x[0]))


def sync_manifest_and_contract() -> Dict[str, int]:
    from fieldkit import project_meta as pm, updater as upd, wmw_socket as ws
    man_p = ROOT / "manifest.json"
    man = json.loads(man_p.read_text(encoding="utf-8"))
    man["version"] = pm.FIELDKIT_RUNTIME_VERSION
    man["codename"] = pm.FIELDKIT_RUNTIME_CODENAME

    n_routers, n_routes, sorted_routes = _measure_routes()
    paths_obj: Dict[str, Dict[str, object]] = {}
    for meth, path in sorted_routes:
        paths_obj.setdefault(path, {})[meth.lower()] = {
            "summary": f"{meth} {path}",
            "responses": {"200": {"description": "OK"}},
        }
    oa_p = ROOT / "fieldkit" / "schemas" / "openapi_contract.json"
    oa_p.write_text(json.dumps({
        "openapi": "3.1.0",
        "info": {"title": "Fieldkit LLM Frozen Public Contract", "version": pm.FIELDKIT_RUNTIME_VERSION, "codename": pm.FIELDKIT_RUNTIME_CODENAME},
        "x-avs-contract": {
            "append_only": True,
            "socket_version": pm.WMW_SOCKET_VERSION,
            "canonical_endpoints": dict(sorted(ws.CANONICAL_ENDPOINTS.items())),
            "route_count": n_routes,
        },
        "paths": paths_obj,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    new_files: Dict[str, str] = {}
    for rel in sorted(man.get("files") or {}):
        fp = ROOT / rel
        if fp.is_file() and upd.is_managed_ota_path(rel) and not rel.startswith(".") and "/." not in rel:
            new_files[rel] = hashlib.sha256(fp.read_bytes()).hexdigest()
    for extra_rel in ("fieldkit/schemas/openapi_contract.json", "fieldkit/schemas/tools.json", "fieldkit/file_undo.py", "fieldkit/inference_boost.py", "fieldkit/llama_sidecar.py", "fieldkit/routers/lang_skills_routes.py", "fieldkit/routers/inference_routes.py", "fieldkit/ui/artifacts.js", "fieldkit/ui/icons.js", "fieldkit/ui/settings_core.js", "fieldkit/ui/responsive.css", "scripts/release_check.py", "scripts/myof_init.py", "DEVCHAT.md", "FIELDKIT_LLM_MANIFESTO.md", "WHY_WE_REBRANDED.md", "fieldkit/themes/obsidian_violet.json", "fieldkit/themes/fieldkit_slate.json"):
        ep = ROOT / extra_rel
        if ep.is_file() and upd.is_managed_ota_path(extra_rel):
            new_files[extra_rel] = hashlib.sha256(ep.read_bytes()).hexdigest()
    for p in sorted((ROOT / "fieldkit").rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix in (".pyc", ".pyo"):
            continue
        rel = p.relative_to(ROOT).as_posix()
        if upd.is_managed_ota_path(rel) and not rel.startswith(".") and "/." not in rel:
            new_files[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    man["files"] = dict(sorted(new_files.items()))
    mods = dict(man.get("modules") or {})
    mods.update({
        "avs_runtime": pm.FIELDKIT_RUNTIME_VERSION,
        "arvos": pm.ARVOS_VERSION,
        "windshield": pm.WINDSHIELD_VERSION,
        "specpulse": pm.SPECPULSE_VERSION,
        "world_eye": pm.WORLD_EYE_VERSION,
        "persona_core": pm.PERSONA_CORE_VERSION,
        "wmw_socket": pm.WMW_SOCKET_VERSION,
    })
    man["modules"] = mods
    man_p.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"routers": n_routers, "routes": n_routes, "manifest_files": len(new_files)}


def run_gate(ci_mode: bool = False) -> int:
    from fieldkit import power10_guard as p10, project_meta as pm
    n_routers, n_routes, _ = _measure_routes()
    print(f"=== Fieldkit LLM Release Gate (v{pm.FIELDKIT_RUNTIME_VERSION} {pm.FIELDKIT_RUNTIME_CODENAME} | {n_routers} routers | {n_routes} routes) ===")

    p10_res = p10.audit_granite_modules(ROOT)
    if not p10_res["ok"]:
        print(f"[FAIL] Power-of-10 Granite audit: {p10_res['issues']}")
        return 1
    kiln_dir = ROOT / "fieldkit" / "kiln"
    if kiln_dir.is_dir():
        for kp in sorted(kiln_dir.glob("*.py")):
            k_iss = p10.audit_python_file(kp, kp.relative_to(ROOT).as_posix())
            if k_iss:
                print(f"[FAIL] Power-of-10 Kiln audit: {k_iss}")
                return 1
    print(f"[PASS] Power-of-10 audit ({p10_res['checked']} core/cartridge modules + fieldkit/kiln/*.py)")

    node_bin = shutil.which("node")
    if node_bin:
        for jf in sorted((ROOT / "fieldkit" / "ui").glob("*.js")):
            r_n = subprocess.run([node_bin, "--check", str(jf)], cwd=str(ROOT), capture_output=True, text=True)
            if r_n.returncode != 0:
                print(f"[FAIL] node --check {jf.name}:\n{r_n.stderr}")
                return 1
        print("[PASS] node --check passed for all fieldkit/ui/*.js")
    else:
        print("[INFO] node not found on PATH — relying on smoke.py strict JS tokenizer gate.")

    suites = [
        ("tests/smoke.py", [sys.executable, "tests/smoke.py"]),
        ("tests/test_api_gateway_conformance.py", [sys.executable, "tests/test_api_gateway_conformance.py"]),
        ("tests/test_personacore_v2.py", [sys.executable, "tests/test_personacore_v2.py"]),
        ("tests/test_os_terminal_permissions.py", [sys.executable, "tests/test_os_terminal_permissions.py"]),
        ("tests/test_script_shield_v2.py", [sys.executable, "tests/test_script_shield_v2.py"]),
        ("tests/test_export_import_roundtrip.py", [sys.executable, "tests/test_export_import_roundtrip.py"]),
        ("tests/test_backend_wiring.py", [sys.executable, "tests/test_backend_wiring.py"]),
        ("tests/test_v10_integration.py", [sys.executable, "tests/test_v10_integration.py"]),
        ("tests/test_v9_integration.py", [sys.executable, "tests/test_v9_integration.py"]),
        ("tests/test_dirty_upgrade.py", [sys.executable, "tests/test_dirty_upgrade.py"]),
        ("MYOF/scripts/verify_my_fork.py", [sys.executable, "MYOF/scripts/verify_my_fork.py"]),
    ]
    for label, cmd in suites:
        if not (ROOT / label).is_file():
            continue
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print(f"[FAIL] {label} (exit {r.returncode})\n{r.stdout}\n{r.stderr}")
            return 1
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "OK"
        print(f"[PASS] {label}: {last}")

    bat_raw = (ROOT / "Launch.bat").read_bytes()
    if b"\n" in bat_raw.replace(b"\r\n", b""):
        print("[FAIL] Launch.bat contains bare LF line endings (must be strict CRLF).")
        return 1
    sh_raw = (ROOT / "Launch.sh").read_bytes()
    if b"\r\n" in sh_raw:
        print("[FAIL] Launch.sh contains CRLF line endings (must be strict LF).")
        return 1
    print("[PASS] Launch.bat (CRLF) & Launch.sh (LF) line-ending checks")

    _ = ci_mode
    print("=== RELEASE_CHECK_ALL_OK ===")
    return 0


def pack_verified_zip(out_path: Path) -> int:
    rc = run_gate()
    if rc != 0:
        print("[ABORT] Refusing to pack ZIP because release gate failed!")
        return rc
    man = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    files = sorted(set(list((man.get("files") or {}).keys()) + ["manifest.json"]))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in files:
            fp = ROOT / rel
            if not fp.is_file():
                continue
            zi = zipfile.ZipInfo(rel)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o100755 if rel == "Launch.sh" else 0o100644) << 16
            zf.writestr(zi, fp.read_bytes())
    print(f"[PACK OK] {out_path} ({out_path.stat().st_size:,} B, {len(files)} files)")
    return 0


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fieldkit LLM Release Gate")
    ap.add_argument("--sync-manifest", action="store_true", help="Recompute manifest.json & openapi_contract.json")
    ap.add_argument("--ci", action="store_true", help="CI mode")
    ap.add_argument("--pack", type=str, default="", help="Pack verified release ZIP if all gates pass")
    args = ap.parse_args(argv)
    if args.sync_manifest:
        info = sync_manifest_and_contract()
        print(f"[SYNC OK] {info}")
    if args.pack:
        return pack_verified_zip(Path(args.pack))
    return run_gate(ci_mode=args.ci)


if __name__ == "__main__":
    raise SystemExit(main())
