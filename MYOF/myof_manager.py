#!/usr/bin/env python3
"""
myof_manager.py — Dedicated MYOF Starter Manager, `.venv` Setup & Fork-Safe Hydrator (v2.3.0, MIT License).
100% Python Standard Library.

Usage:
  python myof_manager.py                     Launch MYOF Mini-Runtime (or hydrated full AVS inside .venv)
  python myof_manager.py --menu              Interactive terminal menu
  python myof_manager.py --install-gguf      Create .venv & install llama-cpp-python + psutil for local GGUFs
  python myof_manager.py --specpulse-only    Launch SpecPulse 2.0 standalone hardware monitor
  python myof_manager.py --hydrate-avs       Pull full AVS Runtime + Windshield + .venv deps (preserves fork files!)
  python myof_manager.py --boot-check-only   Print 4-module boot banner & exit
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import urllib.request
import webbrowser
import zipfile
from pathlib import Path
from typing import Dict

ROOT_DIR = Path(__file__).resolve().parent
VENV_DIR = ROOT_DIR / ".venv"
IS_WINDOWS = platform.system() == "Windows"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fieldkit import project_meta as avs_meta

PROTECTED_FORK_PATHS = (
    "myof_manager.py",
    "myof_runtime.py",
    "Launch.bat",
    "Launch.sh",
    "fieldkit/project_meta.py",
    "custom_ui/",
    "custom_tools/",
    "custom_themes/",
    "custom_modes/",
    "presets/",
    "myof_config.json",
    "myof_vault.json",
    "myof_memory.json",
)


def _venv_python() -> Path:
    return (VENV_DIR / "Scripts" / "python.exe") if IS_WINDOWS else (VENV_DIR / "bin" / "python")


def ensure_venv() -> Path:
    vpy = _venv_python()
    if not vpy.is_file():
        print(f"[MYOF VENV] Creating isolated Python virtual environment at {VENV_DIR}...")
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
    return vpy


def get_preferred_python() -> Path:
    vpy = _venv_python()
    return vpy if vpy.is_file() else Path(sys.executable)


def install_local_gguf_engine() -> int:
    vpy = ensure_venv()
    print("[MYOF SETUP] Installing local GGUF engine (llama-cpp-python) + psutil into .venv...")
    return subprocess.call([str(vpy), "-m", "pip", "install", "--upgrade", "llama-cpp-python", "psutil"])


def _is_protected(rel: str) -> bool:
    norm = rel.replace("\\", "/").lstrip("/")
    for p in PROTECTED_FORK_PATHS:
        if p.endswith("/") and norm.startswith(p):
            return True
        if norm == p:
            return True
    return False


def hydrate_full_avs_runtime(repo_slug: str = "", local_zip: str = "", install_deps: bool = True) -> Dict[str, int]:
    """Overlays the full Fieldkit LLM runtime + Windshield without overwriting fork files, and prepares .venv."""
    if local_zip:
        z_bytes = Path(local_zip).read_bytes()
    else:
        slug = (repo_slug or avs_meta.get_upstream_runtime_repo()).strip().strip("/")
        url = f"https://codeload.github.com/{slug}/zip/refs/heads/main"
        print(f"[MYOF HYDRATE] Downloading full AVS Runtime from {slug}...")
        req = urllib.request.Request(url, headers={"User-Agent": "MYOF-Manager/2.3"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            z_bytes = resp.read()

    staged: Dict[str, bytes] = {}
    with zipfile.ZipFile(io.BytesIO(z_bytes), "r") as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        roots = {n.split("/", 1)[0] for n in names if "/" in n}
        strip_top = (not any("/" not in n for n in names)) and len(roots) == 1
        for member in names:
            rel = member.split("/", 1)[1] if strip_top else member
            rel = rel.replace("\\", "/").lstrip("/")
            if not rel or ".." in rel or ":" in rel or rel.startswith(".") or "/." in rel or rel.startswith("MYOF/"):
                continue
            if _is_protected(rel) and (ROOT_DIR / rel).exists():
                continue
            staged[rel] = zf.read(member)

    for rel, raw in staged.items():
        if rel.endswith(".py"):
            ast.parse(raw.decode("utf-8"), filename=rel)

    written = 0
    for rel, raw in staged.items():
        dest = (ROOT_DIR / rel).resolve()
        if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".myof_tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, dest)
        written += 1

    print(f"[MYOF HYDRATE OK] Overlaid {written} full AVS Runtime files while preserving fork files.")
    req_lock = ROOT_DIR / "requirements.lock.txt"
    if install_deps and req_lock.is_file():
        vpy = ensure_venv()
        print("[MYOF HYDRATE] Installing AVS Runtime dependencies into .venv...")
        subprocess.call([str(vpy), "-m", "pip", "install", "-r", str(req_lock)])
    return {"written": written}



def update_from_own_fork_repo(repo_slug: str = "") -> Dict[str, object]:
    """
    Self-updates this MYOF fork directly from its OWN `GITHUB_REPO` (`main/manifest.json`)
    with SHA-256 verification and Python AST syntax gate before touching live files!
    """
    slug = (repo_slug or avs_meta.get_github_repo()).strip().strip("/")
    if not slug or "/" not in slug or slug.startswith("YourHandle/"):
        return {"ok": False, "updated": 0, "summary": f"Edit GITHUB_REPO in fieldkit/project_meta.py first (currently '{slug}')."}
    raw_base = f"https://raw.githubusercontent.com/{slug}/main"
    try:
        req_m = urllib.request.Request(f"{raw_base}/manifest.json", headers={"User-Agent": "MYOF-Manager/2.3"})
        with urllib.request.urlopen(req_m, timeout=15) as resp:
            m_raw = resp.read()
        m_obj = json.loads(m_raw.decode("utf-8"))
        fmap = m_obj.get("files") or {}
    except Exception as exc:
        return {"ok": False, "updated": 0, "summary": f"Failed fetching {slug}/main/manifest.json: {exc}"}

    staged: Dict[str, bytes] = {}
    for rel, exp_sha in fmap.items():
        norm = str(rel or "").replace("\\", "/").lstrip("/")
        if not norm or ".." in norm or ":" in norm or norm.startswith(".") or "/." in norm:
            continue
        dest = (ROOT_DIR / norm).resolve()
        if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
            continue
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == exp_sha:
            continue
        req_f = urllib.request.Request(f"{raw_base}/{norm}", headers={"User-Agent": "MYOF-Manager/2.3"})
        with urllib.request.urlopen(req_f, timeout=20) as rf:
            data = rf.read()
        if hashlib.sha256(data).hexdigest() != exp_sha:
            return {"ok": False, "updated": 0, "summary": f"SHA-256 mismatch on '{norm}' — update aborted cleanly (0 files modified)."}
        if norm.endswith(".py"):
            ast.parse(data.decode("utf-8"), filename=norm)
        staged[norm] = data

    written = 0
    for norm, data in staged.items():
        dest = (ROOT_DIR / norm).resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".fork_tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dest)
        written += 1
    if staged:
        (ROOT_DIR / "manifest.json").write_bytes(m_raw)
    msg = f"Updated {written} file(s) from {slug} (v{m_obj.get('version', '?')})." if written else f"Already up to date with {slug} (v{m_obj.get('version', '?')})."
    print(f"[MYOF FORK OTA] {msg}")
    return {"ok": True, "updated": written, "version": str(m_obj.get("version") or ""), "summary": msg}


# --- Optional Plug-In Cartridges & Selective Module Sync (3 Core Pillars Always Protected) ---
CARTRIDGE_DEFS: Dict[str, Dict[str, object]] = {
    "persona_core": {
        "name": "PersonaCore (Modes, Ruffle Vibe & Memory Graph)",
        "tier": "mini",
        "files": ["fieldkit/persona_core.py", "fieldkit/mode_kit.py", "fieldkit/vibe_state.py", "fieldkit/memory_graph.py"],
        "desc": "Custom Modes (assistant/roleplay/custom_modes/), Ruffle homeostatic vibe & memory mind-map.",
    },
    "crate_shelf": {
        "name": "CrateShelf (Modular File Explorer & Vault Cloud)",
        "tier": "mini",
        "files": ["fieldkit/cloud_files.py", "fieldkit/platform_bridge.py"],
        "desc": "Local vault file explorer, inline text editor & cross-platform file helpers.",
    },
    "world_eye": {
        "name": "World Eye v2.0.0 (3D Vector Earth & OSINT Radar)",
        "tier": "mini",
        "files": ["fieldkit/world_feeds.py", "fieldkit/world_eye_ui.py"],
        "desc": "Keyless adsb.fi v3 flight enrichment, military radar, NASA EONET hazards & 3D globe.",
    },
    "windshield_full": {
        "name": "Full Windshield UI (Flagship Cockpit + 13 Themes)",
        "tier": "full_avs",
        "files": ["ui_studio.html", "fieldkit/ui/", "fieldkit/themes/"],
        "desc": "Pulls flagship Windshield UI & Theme Engine 2.0 assets (hydrates Full AVS if needed).",
    },
    "media_kiln": {
        "name": "MediaKiln (KilnStudio Vulkan sd-cli, 7 Music Engines & Voice)",
        "tier": "full_avs",
        "files": ["fieldkit/media_kiln.py", "fieldkit/routers/media_kiln_routes.py", "fieldkit/kiln/", "fieldkit/unified_bundle.py", "fieldkit/ui/media.js"],
        "desc": "KilnStudio .safetensors/GGUF + LoRA image gen, Tag Forger, local music & Kokoro/Whisper voice (Full AVS).",
    },
    "bridge_rack": {
        "name": "BridgeRack (MCP 2026, Telegram, Bluesky & Coder Forge)",
        "tier": "full_avs",
        "files": ["fieldkit/mcp_bridge.py", "fieldkit/routers/mcp_routes.py", "fieldkit/bridges.py", "fieldkit/coder.py", "fieldkit/ui/telegram.js"],
        "desc": "External MCP servers, Telegram Mirror, Bluesky bridge & Coder Forge (Full AVS).",
    },
}


def read_current_cartridges() -> Dict[str, bool]:
    """Reads live CARTRIDGES toggles from fieldkit/project_meta.py combined with on-disk presence."""
    pm_p = ROOT_DIR / "fieldkit" / "project_meta.py"
    flags: Dict[str, bool] = {
        "persona_core": (ROOT_DIR / "fieldkit/persona_core.py").is_file(),
        "crate_shelf": (ROOT_DIR / "fieldkit/cloud_files.py").is_file(),
        "world_eye": (ROOT_DIR / "fieldkit/world_feeds.py").is_file(),
        "windshield_full": (ROOT_DIR / "ui_studio.html").is_file(),
        "media_kiln": False,
        "bridge_rack": (ROOT_DIR / "fieldkit/mcp_bridge.py").is_file(),
    }
    if pm_p.is_file():
        src = pm_p.read_text(encoding="utf-8")
        for cid in ("persona_core", "crate_shelf", "world_eye", "media_kiln", "bridge_rack"):
            m = re.search(rf'"{cid}"\s*:\s*(True|False)', src)
            if m:
                flags[cid] = (m.group(1) == "True")
    return flags


def write_cartridges_to_project_meta(selection: Dict[str, bool]) -> None:
    """Stamps the user's ticked CARTRIDGES cleanly into fieldkit/project_meta.py (AST-verified)."""
    pm_p = ROOT_DIR / "fieldkit" / "project_meta.py"
    if not pm_p.is_file():
        return
    src = pm_p.read_text(encoding="utf-8")
    for cid in ("persona_core", "crate_shelf", "world_eye", "media_kiln", "bridge_rack"):
        if cid in selection:
            val_s = "True" if bool(selection[cid]) else "False"
            src = re.sub(rf'("{cid}"\s*:\s*)(?:True|False)', rf"\g<1>{val_s}", src, count=1)
    ast.parse(src, filename="fieldkit/project_meta.py")
    pm_p.write_text(src, encoding="utf-8", newline="\n")


def _select_needed_paths(selection: Dict[str, bool]) -> List[str]:
    needed: List[str] = []
    for cid, enabled in selection.items():
        if not enabled or cid not in CARTRIDGE_DEFS:
            continue
        for item in CARTRIDGE_DEFS[cid]["files"]:  # type: ignore[index]
            s = str(item)
            if s.endswith("/") or not (ROOT_DIR / s).is_file():
                needed.append(s)
    return needed


MAX_SELECTIVE_SYNC_FILES = 256


def _pull_selected_files(needed: List[str], *, repo_slug: str = "", local_zip: str = "", overwrite: bool = False) -> int:
    """Selectively downloads ONLY missing files for ticked cartridges (preserves local edits unless overwrite=True)."""
    if not needed:
        return 0
    staged: Dict[str, bytes] = {}
    if local_zip and Path(local_zip).is_file():
        with zipfile.ZipFile(local_zip, "r") as zf:
            matched: List[Tuple[str, str]] = []
            for member in zf.namelist():
                if member.endswith("/"):
                    continue
                parts = member.split("/", 1)
                rel = parts[1] if (len(parts) > 1 and not member.startswith("fieldkit/")) else member
                if rel.startswith("MYOF/"):
                    rel = rel[5:]
                if any(rel == n or (n.endswith("/") and rel.startswith(n)) for n in needed):
                    if not overwrite and (ROOT_DIR / rel).is_file():
                        continue
                    matched.append((member, rel))
            if len(matched) > MAX_SELECTIVE_SYNC_FILES:
                raise RuntimeError(f"Selection matched {len(matched)} files (exceeds safety limit {MAX_SELECTIVE_SYNC_FILES}). Use --hydrate-avs instead.")
            for member, rel in matched:
                data = zf.read(member)
                if rel.endswith(".py"):
                    ast.parse(data.decode("utf-8"), filename=rel)
                staged[rel] = data
    else:
        slug = (repo_slug or avs_meta.get_upstream_runtime_repo()).strip().strip("/")
        raw_base = f"https://raw.githubusercontent.com/{slug}/main"
        req_m = urllib.request.Request(f"{raw_base}/manifest.json", headers={"User-Agent": "MYOF-Manager/2.5"})
        with urllib.request.urlopen(req_m, timeout=15) as resp:
            fmap = (json.loads(resp.read().decode("utf-8")).get("files") or {})
        targets = [
            rel for rel in fmap
            if any(rel == n or (n.endswith("/") and rel.startswith(n)) for n in needed)
            and (overwrite or not (ROOT_DIR / rel).is_file())
        ]
        if len(targets) > MAX_SELECTIVE_SYNC_FILES:
            raise RuntimeError(f"Selection matched {len(targets)} files (exceeds safety limit {MAX_SELECTIVE_SYNC_FILES}). Use --hydrate-avs instead.")
        for rel in targets:
            req_f = urllib.request.Request(f"{raw_base}/{rel}", headers={"User-Agent": "MYOF-Manager/2.5"})
            with urllib.request.urlopen(req_f, timeout=20) as rf:
                data = rf.read()
            if hashlib.sha256(data).hexdigest() != fmap[rel]:
                raise RuntimeError(f"SHA-256 mismatch on '{rel}' — selective sync aborted cleanly.")
            if rel.endswith(".py"):
                ast.parse(data.decode("utf-8"), filename=rel)
            staged[rel] = data

    written = 0
    for rel, data in staged.items():
        dest = (ROOT_DIR / rel).resolve()
        if ROOT_DIR not in dest.parents and dest != ROOT_DIR:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".mod_tmp")
        tmp.write_bytes(data)
        os.replace(tmp, dest)
        written += 1
    return written


def sync_selected_cartridges(
    selection: Dict[str, bool],
    *,
    strip_disabled: bool = False,
    local_zip: str = "",
    repo_slug: str = "",
) -> Dict[str, object]:
    """Applies ticked cartridges to project_meta.py, pulls missing files, optionally strips unticked ones."""
    write_cartridges_to_project_meta(selection)
    pulled = 0
    stripped = 0
    needed = _select_needed_paths(selection)
    if needed:
        try:
            pulled = _pull_selected_files(needed, repo_slug=repo_slug, local_zip=local_zip)
        except Exception as exc:
            return {"ok": False, "pulled": 0, "stripped": 0, "summary": f"Selective module pull failed: {exc}"}

    if strip_disabled:
        for cid in ("persona_core", "crate_shelf", "world_eye"):
            if not selection.get(cid, True):
                for rel in CARTRIDGE_DEFS[cid]["files"]:  # type: ignore[index]
                    fp = (ROOT_DIR / str(rel)).resolve()
                    if ROOT_DIR in fp.parents and fp.is_file():
                        fp.unlink()
                        stripped += 1

    # Keep manifest.json in sync if already generated
    bm_p = ROOT_DIR / "scripts" / "build_manifest.py"
    if (ROOT_DIR / "manifest.json").is_file() and bm_p.is_file():
        subprocess.run([sys.executable, str(bm_p)], cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=30)

    enabled_list = [k for k, v in selection.items() if v]
    msg = f"Applied cartridges ({', '.join(enabled_list) or '3 Core Pillars Only'}) | pulled={pulled}, stripped={stripped}."
    print(f"[MYOF MODULES] {msg}")
    return {"ok": True, "enabled": enabled_list, "pulled": pulled, "stripped": stripped, "summary": msg}


def run_module_picker_cli(*, local_zip: str = "") -> int:
    """Interactive terminal checkbox picker for optional MYOF cartridges (works over SSH/headless)."""
    sel = read_current_cartridges()
    order = ["persona_core", "crate_shelf", "world_eye", "windshield_full", "media_kiln", "bridge_rack"]
    strip_mode = False
    while True:
        print("\n=== MYOF Module & Cartridge Manager ===")
        print("  [CORE - ALWAYS ON] ArVOS (Backend) | Windshield/Hello-WMW (Frontend) | SpecPulse (PC Ward)")
        for idx, cid in enumerate(order, 1):
            mark = "x" if sel.get(cid, False) else " "
            meta = CARTRIDGE_DEFS[cid]
            print(f"  {idx}. [{mark}] {meta['name']}")
        print(f"  S. Strip unticked cartridge files from disk: {'YES' if strip_mode else 'NO (keep disabled only)'}")
        print("  A. Apply & Sync Selected Modules   |   Q. Cancel")
        ans = input("Toggle [1-6], [S], [A]pply, or [Q]uit: ").strip().lower()
        if ans == "q":
            return 0
        if ans == "s":
            strip_mode = not strip_mode
        elif ans == "a":
            res = sync_selected_cartridges(sel, strip_disabled=strip_mode, local_zip=local_zip)
            print(res.get("summary") or "")
            return 0 if res.get("ok") else 1
        elif ans.isdigit() and 1 <= int(ans) <= len(order):
            cid = order[int(ans) - 1]
            sel[cid] = not sel.get(cid, False)


def run_module_picker_gui(*, local_zip: str = "") -> int:
    """Tkinter checkbox window for ticking/unticking MYOF cartridges (100% BMP-safe; falls back to CLI)."""
    if os.environ.get("AVS_HEADLESS", "").strip().lower() in ("1", "true", "yes"):
        return run_module_picker_cli(local_zip=local_zip)
    if os.name != "nt" and sys.platform != "darwin" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        return run_module_picker_cli(local_zip=local_zip)
    try:
        import tkinter as tk
    except Exception:
        return run_module_picker_cli(local_zip=local_zip)

    sel = read_current_cartridges()
    order = ["persona_core", "crate_shelf", "world_eye", "windshield_full", "media_kiln", "bridge_rack"]
    try:
        root = tk.Tk()
    except Exception as exc:
        if type(exc).__name__ == "TclError":
            return run_module_picker_cli(local_zip=local_zip)
        raise
    root.title("MYOF Mini-Mainframe -- Module & Cartridge Picker")
    root.geometry("560x470")
    root.configure(bg="#0b1020")

    tk.Label(root, text="MYOF Module & Cartridge Picker", fg="#e2e8f0", bg="#0b1020", font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=16, pady=(14, 4))
    tk.Label(root, text="Core Pillars (Always Active): ArVOS + Windshield/Hello-WMW + SpecPulse PC Ward", fg="#38bdf8", bg="#0b1020", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 10))

    vars_map: Dict[str, tk.BooleanVar] = {}
    frame = tk.Frame(root, bg="#0f172a", bd=1, relief="solid")
    frame.pack(fill="both", expand=True, padx=16, pady=4)
    for cid in order:
        meta = CARTRIDGE_DEFS[cid]
        v = tk.BooleanVar(value=bool(sel.get(cid, False)))
        vars_map[cid] = v
        tk.Checkbutton(
            frame, text=str(meta["name"]), variable=v,
            fg="#e2e8f0", bg="#0f172a", selectcolor="#1e293b", activebackground="#0f172a",
            activeforeground="#38bdf8", font=("Segoe UI", 10, "bold"), anchor="w",
        ).pack(fill="x", padx=10, pady=(6, 0))
        tk.Label(frame, text="   " + str(meta["desc"]), fg="#94a3b8", bg="#0f172a", font=("Segoe UI", 8), anchor="w").pack(fill="x", padx=12, pady=(0, 4))

    strip_var = tk.BooleanVar(value=False)
    tk.Checkbutton(
        root, text="Also delete unticked optional cartridge files from disk", variable=strip_var,
        fg="#fde68a", bg="#0b1020", selectcolor="#1e293b", activebackground="#0b1020",
        activeforeground="#fde68a", font=("Segoe UI", 9),
    ).pack(anchor="w", padx=16, pady=(6, 4))

    status_var = tk.StringVar(value="Tick the modules you want and click Apply & Sync.")
    tk.Label(root, textvariable=status_var, fg="#6ee7b7", bg="#0b1020", font=("Consolas", 9), wraplength=520, justify="left").pack(anchor="w", padx=16, pady=4)

    def _apply() -> None:
        chosen = {cid: bool(v.get()) for cid, v in vars_map.items()}
        status_var.set("Applying selection & verifying files...")
        root.update_idletasks()
        res = sync_selected_cartridges(chosen, strip_disabled=bool(strip_var.get()), local_zip=local_zip)
        status_var.set(str(res.get("summary") or "Done."))

    btns = tk.Frame(root, bg="#0b1020")
    btns.pack(fill="x", padx=16, pady=(4, 14))
    tk.Button(btns, text="Apply & Sync Selected Modules", command=_apply, bg="#0284c7", fg="#ffffff", font=("Segoe UI", 10, "bold"), padx=14, pady=6).pack(side="left")
    tk.Button(btns, text="Close", command=root.destroy, bg="#1e293b", fg="#e2e8f0", font=("Segoe UI", 10), padx=14, pady=6).pack(side="right")
    root.mainloop()
    return 0


def run_interactive_menu(host: str, port: int) -> int:
    print(f"\n=== {avs_meta.format_runtime_banner(ROOT_DIR)} ===")
    print("  1. Launch MYOF Mini-Mainframe (Hello-WMW + ArVOS + SpecPulse PC Ward)")
    print("  2. Module & Cartridge Picker (Tick/Download/Strip Optional Cartridges)")
    print("  3. Launch SpecPulse 2.0 Standalone Hardware Monitor & PC Ward")
    print("  4. Launch World Eye 2.0 Standalone 3D OSINT & Aviation Radar")
    print("  5. Install Local GGUF Engine (llama-cpp-python + psutil into .venv)")
    print("  6. Hydrate Full AVS Runtime + Windshield (keeps your fork files safe!)")
    print("  7. Run 60-Second Fork Setup Wizard (myof_wizard.py)")
    print("  8. Run Fork Dyno Self-Checker (verify_my_fork.py)")
    print("  9. Pack Permanent Fork Bootstrapper ZIP (pack_bootstrapper.py)")
    print("  0. Boot & 4-Layer Self-Check")
    choice = input("Pick [0-9] (default 1): ").strip() or "1"
    if choice == "2":
        return run_module_picker_gui()
    if choice == "3":
        return main(["--specpulse-only", "--host", host, "--port", str(port)])
    if choice == "4":
        return main(["--worldeye-only", "--host", host, "--port", str(port)])
    if choice == "5":
        return install_local_gguf_engine()
    if choice == "6":
        hydrate_full_avs_runtime()
        return 0
    if choice == "7":
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/myof_wizard.py")], cwd=str(ROOT_DIR))
    if choice == "8":
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/verify_my_fork.py")], cwd=str(ROOT_DIR))
    if choice == "9":
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/pack_bootstrapper.py")], cwd=str(ROOT_DIR))
    if choice == "0":
        return main(["--boot-check-only"])
    return main(["--host", host, "--port", str(port)])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="MYOF Starter Manager (Mini-Runtime + Local GGUF + SpecPulse + Full AVS Hydrator)")
    ap.add_argument("--menu", action="store_true")
    ap.add_argument("--modules", "--select-cartridges", dest="modules", action="store_true", help="Open GUI/CLI Module & Cartridge Picker")
    ap.add_argument("--set-cartridges", default="", help="Scriptable cartridge toggles, e.g. persona_core=1,crate_shelf=1,world_eye=0")
    ap.add_argument("--strip-disabled", action="store_true", help="Delete files of unticked cartridges when using --set-cartridges")
    ap.add_argument("--boot-check-only", action="store_true")
    ap.add_argument("--specpulse-only", action="store_true")
    ap.add_argument("--worldeye-only", action="store_true", help="Launch World Eye 2.0 standalone OSINT & Aviation Radar")
    ap.add_argument("--install-gguf", action="store_true")
    ap.add_argument("--hydrate-avs", action="store_true")
    ap.add_argument("--update-fork", action="store_true", help="Self-update from your fork's own GITHUB_REPO manifest.json")
    ap.add_argument("--wizard", action="store_true", help="Run 60-second MYOF Fork Setup Wizard")
    ap.add_argument("--verify", action="store_true", help="Run 6-gate Fork Dyno verifier")
    ap.add_argument("--pack-bootstrapper", action="store_true", help="Build dist/<SHORT>_Bootstrapper.zip")
    ap.add_argument("--skip-pip", action="store_true", help="Skip pip install during --hydrate-avs")
    ap.add_argument("--from-zip", default="", help="Optional local AVS Runtime ZIP path for offline hydration")
    ap.add_argument("--force-mini", action="store_true", help="Launch myof_runtime.py even if assistant_server.py is present")
    ap.add_argument("--host", default=os.environ.get("AVS_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("AVS_PORT", "8000")))
    ap.add_argument("--no-browser", action="store_true")
    ns = ap.parse_args(argv)

    banner = avs_meta.format_runtime_banner(ROOT_DIR)
    if ns.set_cartridges:
        cur = read_current_cartridges()
        for pair in ns.set_cartridges.split(","):
            if "=" in pair:
                k, v = pair.split("=", 1)
                k = k.strip().lower()
                if k in cur:
                    cur[k] = v.strip().lower() in ("1", "true", "yes", "on")
        res = sync_selected_cartridges(cur, strip_disabled=bool(ns.strip_disabled), local_zip=ns.from_zip)
        return 0 if res.get("ok") else 1
    if ns.modules:
        return run_module_picker_gui(local_zip=ns.from_zip)
    if ns.menu:
        return run_interactive_menu(ns.host, ns.port)
    if ns.boot_check_only:
        has_full = (ROOT_DIR / "assistant_server.py").is_file()
        has_venv = _venv_python().is_file()
        print(f"[MYOF BOOT CHECK OK] {banner} | FullAVS: {has_full} | Venv: {has_venv} | Python {platform.python_version()}")
        return 0
    if ns.install_gguf:
        return install_local_gguf_engine()
    if ns.wizard:
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/myof_wizard.py")], cwd=str(ROOT_DIR))
    if ns.verify:
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/verify_my_fork.py")], cwd=str(ROOT_DIR))
    if ns.pack_bootstrapper:
        return subprocess.call([sys.executable, str(ROOT_DIR / "scripts/pack_bootstrapper.py")], cwd=str(ROOT_DIR))
    if ns.update_fork:
        res = update_from_own_fork_repo()
        return 0 if res.get("ok") else 1
    if ns.hydrate_avs:
        hydrate_full_avs_runtime(local_zip=ns.from_zip, install_deps=not ns.skip_pip)
        return 0
    if ns.worldeye_only:
        from fieldkit import world_eye_ui
        world_eye_ui.run_standalone_world_eye(host=ns.host, port=ns.port if ns.port != 8000 else 8091, open_browser=not ns.no_browser)
        return 0
    if ns.specpulse_only:
        from fieldkit import specpulse_ui
        specpulse_ui.run_standalone_specpulse(host=ns.host, port=ns.port if ns.port != 8000 else 8090, open_browser=not ns.no_browser)
        return 0

    py_exe = get_preferred_python()
    use_full = (not ns.force_mini) and (ROOT_DIR / "assistant_server.py").is_file() and _venv_python().is_file()
    target = ROOT_DIR / ("assistant_server.py" if use_full else "myof_runtime.py")
    if not ns.no_browser:
        try:
            webbrowser.open(f"http://{ns.host}:{ns.port}/")
        except Exception:
            pass
    cmd = [str(py_exe), str(target)]
    if target.name == "myof_runtime.py":
        cmd += ["--host", ns.host, "--port", str(ns.port)]
    return subprocess.call(cmd, cwd=str(ROOT_DIR))


if __name__ == "__main__":
    raise SystemExit(main())
