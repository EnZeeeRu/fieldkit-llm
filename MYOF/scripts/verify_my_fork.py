#!/usr/bin/env python3
"""
scripts/verify_my_fork.py — "Fork Dyno" 6-Gate Self-Checker for MYOF Forks (MIT License).
100% Python Standard Library.

Run this before pushing to GitHub — or tell your local AI coder to run it after every edit:
  [1/6] Python AST syntax + zero unsafe `shell=True` across all fork `.py` files
  [2/6] `fieldkit/project_meta.py` identity & active custom WMW shell (`wmw.json`, `index.html`, `fieldos_client.js`)
  [3/6] Drop-in `custom_tools/*.py` loader & callable `run()` verification
  [4/6] `bootstrapper_sample/` integrity & CRLF/LF line-ending check
  [5/6] `manifest.json` dotfile-free & SHA-256 checksum verification (if generated)
  [6/6] Live loopback HTTP smoke probe (`/`, `/status`, `/api/wmw/plug`, `/api/themes`, `/api/system/layer_health`, `/specpulse`, `@hello`)
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import project_meta as avs_meta
from fieldkit import wmw_socket as avs_wmw_socket


def verify_fork(base_dir: Path = ROOT, strict_repo: bool = False) -> str:
    root = Path(base_dir).resolve()

    # [1/6] Python AST + zero shell=True
    py_files = sorted(p for p in root.rglob("*.py") if ".venv" not in p.parts and "__pycache__" not in p.parts)
    for pf in py_files:
        tree = ast.parse(pf.read_text(encoding="utf-8"), filename=pf.relative_to(root).as_posix())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        raise AssertionError(f"Unsafe shell=True found in {pf.relative_to(root)}:{node.lineno}")
    print(f"[PASS 1/6] Python AST & zero-shell=True verified ({len(py_files)} files).")

    # [2/6] Fork identity & WMW shell
    pub = avs_meta.get_public_project_meta(root)
    sh = avs_meta.get_active_shell_info(root)
    if strict_repo and pub["github_repo"].startswith("YourHandle/"):
        raise AssertionError("GITHUB_REPO is still placeholder 'YourHandle/...' — run `python scripts/myof_wizard.py`.")
    assert sh.get("entry_exists"), f"Active shell '{sh.get('id')}' index.html missing!"
    sh_dir = root / "custom_ui" / sh["id"]
    if sh.get("is_custom"):
        assert (sh_dir / "wmw.json").is_file(), f"Missing {sh_dir}/wmw.json"
        json.loads((sh_dir / "wmw.json").read_text(encoding="utf-8"))
        assert (sh_dir / "fieldos_client.js").is_file(), f"Missing {sh_dir}/fieldos_client.js"
    print(f"[PASS 2/6] Fork identity '{pub['project_name']}' ({pub['github_repo']}) & shell 'custom_ui/{sh['id']}' verified.")

    # [3/6] Custom tools
    import myof_runtime as mr
    tools = mr.discover_custom_tools()
    errs = {k: v["error"] for k, v in tools.items() if v.get("error")}
    assert not errs, f"Broken custom_tools/*.py: {errs}"
    print(f"[PASS 3/6] Custom tools verified ({len(tools)} loaded, 0 errors).")

    # [4/6] Sample bootstrapper + Industrial Plug self-test
    assert avs_wmw_socket.run_self_test() == "WMW_SOCKET_SELFTEST_OK"
    from fieldkit import power10_guard as _p10, vram_guard as _vg
    assert _p10.run_self_test() == "POWER10_GUARD_OK"
    assert _vg.run_self_test() == "VRAM_GUARD_SELFTEST_OK"
    bs_dir = root / "bootstrapper_sample"
    if bs_dir.is_dir():
        assert b"\r\n" in (bs_dir / "Launch.bat").read_bytes(), "bootstrapper_sample/Launch.bat must use CRLF!"
        assert b"\r\n" not in (bs_dir / "Launch.sh").read_bytes(), "bootstrapper_sample/Launch.sh must use LF!"
        json.loads((bs_dir / "fork_origin.json").read_text(encoding="utf-8"))
    print("[PASS 4/6] ArVOS Industrial Plug & sample bootstrapper verified.")

    # [5/6] manifest.json (if present)
    man_p = root / "manifest.json"
    if man_p.is_file():
        m = json.loads(man_p.read_text(encoding="utf-8"))
        fmap = m.get("files") or {}
        dots = [k for k in fmap if k.startswith(".") or "/." in k]
        assert not dots, f"Hidden dotfiles found in manifest.json: {dots}"
        bad_h = [k for k, h in fmap.items() if not (root / k).is_file() or hashlib.sha256((root / k).read_bytes()).hexdigest() != h]
        assert not bad_h, f"manifest.json checksum drift ({len(bad_h)} files): {bad_h[:5]} — re-run `python scripts/build_manifest.py`."
        print(f"[PASS 5/6] manifest.json verified ({len(fmap)} SHA-256 checksums, 0 hidden dotfiles).")
    else:
        print("[PASS 5/6] manifest.json not generated yet (run `python scripts/build_manifest.py` before GitHub push).")

    # [6/6] Live loopback HTTP smoke probe
    srv = mr.serve_stdlib("127.0.0.1", 0)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        assert 'meta name="avs-token"' in urllib.request.urlopen(base + "/", timeout=8).read().decode("utf-8")
        st = json.loads(urllib.request.urlopen(base + "/status", timeout=8).read().decode("utf-8"))
        assert st["ok"]
        plug = json.loads(urllib.request.urlopen(base + "/api/wmw/plug", timeout=8).read().decode("utf-8"))
        assert plug["ok"] and plug["socket_version"] == avs_wmw_socket.WMW_SOCKET_VERSION
        th = json.loads(urllib.request.urlopen(base + "/api/themes", timeout=8).read().decode("utf-8"))
        assert th["ok"] and len(th["themes"]) >= 4
        lh = json.loads(urllib.request.urlopen(base + "/api/system/layer_health", timeout=8).read().decode("utf-8"))
        assert lh["ok"] and lh["verdict"] == "ALL_LAYERS_OK", lh
        assert "<svg" in urllib.request.urlopen(base + "/specpulse", timeout=8).read().decode("utf-8")
        if bool(((plug.get("cartridges") or {}).get("world_eye") or {}).get("enabled", True)):
            assert "World Eye v2.0.0" in urllib.request.urlopen(base + "/worldeye", timeout=8).read().decode("utf-8")
        pf = json.loads(urllib.request.urlopen(base + "/api/vram/preflight?size_gb=4.5", timeout=8).read().decode("utf-8"))
        assert pf["ok"] and "pc_ward" in pf
        spw = json.loads(urllib.request.urlopen(base + "/api/specpulse/ward?size_gb=4.5", timeout=8).read().decode("utf-8"))
        assert spw["ok"] and spw["module"] == "SpecPulse" and "pc_ward" in spw and "disk" in spw
        ex = json.loads(urllib.request.urlopen(base + "/api/cloud_files/roots", timeout=8).read().decode("utf-8"))
        assert ex["ok"] and isinstance(ex.get("roots"), list)
        md = json.loads(urllib.request.urlopen(base + "/api/modes", timeout=8).read().decode("utf-8"))
        assert md["ok"] and len(md.get("modes") or []) >= 2
        ps = json.loads(urllib.request.urlopen(base + "/api/persona/status", timeout=8).read().decode("utf-8"))
        assert ps["ok"] and ps["name"] == "PersonaCore" and "vibe_drives" in ps
        req = urllib.request.Request(
            base + "/chat_stream",
            data=json.dumps({"message": "@hello Dyno"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        raw_c = urllib.request.urlopen(req, timeout=10).read().decode("utf-8")
        assert "Hello Dyno!" in raw_c
    finally:
        srv.shutdown()
        srv.server_close()
    print(f"[PASS 6/6] Live HTTP probe verified (/, /status, /api/wmw/plug, /api/themes, /api/system/layer_health, /specpulse, @hello).")
    return f"FORK_DYNO_OK ({pub['project_name']} | shell={sh['id']} | tools={len(tools)})"


def main() -> int:
    strict = "--strict-repo" in sys.argv
    print(f"=== {verify_fork(ROOT, strict_repo=strict)} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
