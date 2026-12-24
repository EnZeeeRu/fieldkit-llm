"""
fieldkit/modpack.py — AetherVault Studio v8.5.6 Hardened `.avspack.zip` Loader & Capability-Diff Gate (AVS-856-05).
100% Python Standard Library.
- Bundles custom_tools/ (+ optional matching sub-app folder), custom_themes/, and custom_modes/
- Zip-Bomb, Symlink & `os.path.realpath` Traversal Gate:
    * Max 200 files, max 25 MB uncompressed, max 100:1 compression ratio
    * Hard-aborts the ENTIRE archive on ANY POSIX symlink, absolute path, drive letter, null byte,
      `..` traversal segment, or `os.path.realpath` escape outside `base_dir`
- Pre-Install Permission & Capability Diff (`inspect_modpack_bytes`):
    * 0 bytes written to live workspace; scans tools, themes & modes through Aries Script Shield
    * Compares incoming capabilities & trust tier against currently installed files + `stock_vault/modpack_caps.json`
    * Updating a previously installed mod with newly added permissions blocks auto-enable & installation
      until explicit user re-approval (`approve_capability_escalation=True`)

CLI Self-Test: `python -m fieldkit.modpack selftest`
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import stat
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from fieldkit import mode_kit, script_shield, theme_kit, tool_sdk

ALLOWED_PACK_PREFIXES = ("custom_tools/", "custom_themes/", "custom_modes/", "custom_ui/", "custom_locales/", "custom_wiki/", "presets/")
MAX_PACK_FILES = 200
MAX_PACK_UNCOMPRESSED_BYTES = 25 * 1024 * 1024
MAX_COMPRESSION_RATIO = 100.0
MODPACK_CAPS_REL = Path("stock_vault") / "modpack_caps.json"


def _has_traversal_or_absolute(raw_member: str) -> Optional[str]:
    """Detects zip-slip traversal, absolute paths, drive letters, or null bytes in a raw ZIP member name."""
    s = str(raw_member or "")
    if "\x00" in s:
        return f"Archive rejected by Path Traversal Guard: null byte in '{s!r}'."
    norm = s.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or ":" in norm:
        return f"Archive rejected by Path Traversal Guard: absolute or drive-qualified path '{s}'."
    parts = [p for p in norm.split("/") if p]
    if any(p in ("..", ".") for p in parts):
        return f"Archive rejected by Path Traversal Guard: relative traversal segment in '{s}'."
    return None


def _safe_realpath_target(base_dir: Path, norm_rel: str) -> Tuple[Optional[Path], Optional[str]]:
    """
    Canonicalizes `base_dir / norm_rel` using `os.path.realpath` and verifies:
      1. Canonical destination stays strictly inside canonical `base_dir`.
      2. No existing parent directory or target path along the chain is a symlink.
    """
    base_real = os.path.realpath(str(base_dir))
    rel_clean = norm_rel.replace("\\", "/").lstrip("/")
    if not rel_clean or rel_clean.endswith("/"):
        return None, f"Archive rejected by Path Traversal Guard: invalid path '{norm_rel}'."

    # Walk existing path components to ensure no intermediate symlink escapes base_dir
    cur = Path(base_real)
    for part in rel_clean.split("/"):
        if not part or part in (".", ".."):
            return None, f"Archive rejected by Path Traversal Guard: illegal segment in '{norm_rel}'."
        cur = cur / part
        if cur.is_symlink():
            return None, f"Archive rejected by Symlink Guard: target path '{norm_rel}' traverses a symbolic link."

    cand_real = os.path.realpath(os.path.join(base_real, *rel_clean.split("/")))
    try:
        common = os.path.commonpath([base_real, cand_real])
    except ValueError:
        return None, f"Archive rejected by Path Traversal Guard: '{norm_rel}' resolves outside workspace."
    if common != base_real or cand_real == base_real:
        return None, f"Archive rejected by Path Traversal Guard: '{norm_rel}' escapes workspace root."
    return Path(cand_real), None


def _is_safe_pack_member(rel: str) -> bool:
    if _has_traversal_or_absolute(rel):
        return False
    norm = str(rel or "").replace("\\", "/")
    if not norm or norm.endswith("/"):
        return False
    return any(norm.startswith(p) for p in ALLOWED_PACK_PREFIXES)


def _check_zip_safety(zf: zipfile.ZipFile, base_dir: Optional[Path] = None) -> Optional[str]:
    infos = zf.infolist()
    file_infos = [zi for zi in infos if not zi.filename.endswith("/")]
    if len(file_infos) > MAX_PACK_FILES:
        return f"Archive rejected by Zip-Bomb Guard: {len(file_infos)} files exceeds max {MAX_PACK_FILES}."

    total_uncomp = 0
    for zi in infos:
        # 1. Reject POSIX symlinks even on directory-like entries
        mode = (zi.external_attr >> 16) & 0xFFFF
        if stat.S_ISLNK(mode):
            return f"Archive rejected by Symlink Guard: '{zi.filename}' is a symbolic link."

        # 2. Hard-abort on ANY zip-slip traversal, absolute path, drive letter, or null byte
        raw_name = zi.filename
        if raw_name.endswith("/"):
            raw_check = raw_name.rstrip("/")
            if raw_check:
                trav_err = _has_traversal_or_absolute(raw_check)
                if trav_err:
                    return trav_err
            continue

        trav_err = _has_traversal_or_absolute(raw_name)
        if trav_err:
            return trav_err

        # 3. Canonical os.path.realpath containment check against workspace root
        if base_dir is not None and raw_name != "pack.json":
            norm = raw_name.replace("\\", "/")
            if any(norm.startswith(p) for p in ALLOWED_PACK_PREFIXES):
                _, rp_err = _safe_realpath_target(base_dir, norm)
                if rp_err:
                    return rp_err

        # 4. Zip-bomb total uncompressed size & compression ratio guard
        total_uncomp += int(zi.file_size or 0)
        if total_uncomp > MAX_PACK_UNCOMPRESSED_BYTES:
            return f"Archive rejected by Zip-Bomb Guard: uncompressed size exceeds {MAX_PACK_UNCOMPRESSED_BYTES // (1024 * 1024)} MB."
        comp = max(1, int(zi.compress_size or 1))
        if zi.file_size > 65536 and (zi.file_size / comp) > MAX_COMPRESSION_RATIO:
            return f"Archive rejected by Zip-Bomb Guard: suspicious compression ratio on '{zi.filename}'."
    return None


def load_modpack_caps_store(base_dir: Path) -> Dict[str, Any]:
    p = Path(base_dir) / MODPACK_CAPS_REL
    if p.exists():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
        except Exception:
            pass
    return {"files": {}}


def save_modpack_caps_store(base_dir: Path, store: Dict[str, Any]) -> None:
    p = Path(base_dir) / MODPACK_CAPS_REL
    raw = (json.dumps(store, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        from fieldkit import strongbox as _sb_io
        _sb_io.atomic_write_fsync(p, raw)
    except Exception:
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_bytes(raw)
        os.replace(str(tmp), str(p))


def _extract_capabilities_for_asset(file_path: Path, norm_rel: str, raw_bytes: bytes, base_dir: Path) -> Dict[str, Any]:
    """Scans a tool/theme/mode asset and extracts its normalized capability set & risk level."""
    parts = norm_rel.split("/")
    ext = file_path.suffix.lower()
    caps: Set[str] = set()
    rep: Optional[Dict[str, Any]] = None
    has_full_pc = False

    if norm_rel.startswith("custom_tools/") and len(parts) == 2 and not parts[1].startswith("_"):
        if ext == ".py" or ext in tool_sdk.POLYGLOT_EXT_DEFAULTS:
            rep = script_shield.scan_asset_file(file_path, asset_kind="tool", base_dir=base_dir)
            caps.update(str(c) for c in (rep.get("capabilities") or []))
            if "full_pc" in raw_bytes.decode("utf-8", errors="ignore"):
                has_full_pc = True
                caps.add("trust:full_pc")
    elif norm_rel.startswith("custom_themes/") and ext in (".css", ".json"):
        rep = script_shield.scan_asset_file(file_path, asset_kind="theme", base_dir=base_dir)
        caps.update(str(c) for c in (rep.get("capabilities") or []))
    elif norm_rel.startswith("custom_modes/") and ext == ".json":
        rep = script_shield.scan_asset_file(file_path, asset_kind="mode", base_dir=base_dir)
        caps.update(str(c) for c in (rep.get("capabilities") or []))

    return {
        "sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "capabilities": sorted(caps),
        "risk_level": str((rep or {}).get("risk_level") or "CLEAN"),
        "has_full_pc": has_full_pc,
        "report": rep,
    }


SHIPPED_DEFAULT_TOOLS = {"README.md", "_hello_world.py", "_template_tool.py", "_polyglot_demo.js", "council.py", "ftp_drop.py", "coder_forge.py"}


def export_modpack_bytes(
    base_dir: Path,
    name: str = "AetherVault Mod Pack",
    author: str = "Local Creator",
    description: str = "Shareable AetherVault Studio modular pack (.avspack.zip)",
    tools: Optional[List[str]] = None,
    themes: Optional[List[str]] = None,
    modes: Optional[List[str]] = None,
    custom_uis: Optional[List[str]] = None,
    locales: Optional[List[str]] = None,
    presets: Optional[List[str]] = None,
    include_defaults: bool = False,
) -> Dict[str, Any]:
    base = Path(base_dir).resolve()
    buf = io.BytesIO()
    packed_files: List[str] = []

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        ct_dir = base / "custom_tools"
        for t_item in (tools or []):
            safe_name = Path(str(t_item or "")).name
            if not safe_name or (safe_name.startswith("_") and not include_defaults):
                continue
            if (not include_defaults) and safe_name in SHIPPED_DEFAULT_TOOLS and safe_name not in (tools or []):
                continue
            cand = (ct_dir / safe_name).resolve()
            if not cand.exists() and not cand.suffix:
                for ext in (".py",) + tuple(tool_sdk.POLYGLOT_EXT_DEFAULTS.keys()):
                    alt = (ct_dir / f"{safe_name}{ext}").resolve()
                    if alt.exists() and alt.is_file() and not alt.is_symlink():
                        cand = alt
                        break
            if ct_dir.resolve() in cand.parents and cand.exists() and cand.is_file() and not cand.is_symlink():
                arc = f"custom_tools/{cand.name}"
                zf.write(cand, arcname=arc)
                packed_files.append(arc)
                sub_dir = (ct_dir / cand.stem).resolve()
                if ct_dir.resolve() in sub_dir.parents and sub_dir.exists() and sub_dir.is_dir() and not sub_dir.is_symlink():
                    for f in sorted(sub_dir.rglob("*")):
                        if f.is_file() and not f.is_symlink() and "__pycache__" not in f.parts:
                            s_arc = f"custom_tools/{cand.stem}/{f.relative_to(sub_dir).as_posix()}"
                            zf.write(f, arcname=s_arc)
                            packed_files.append(s_arc)

        th_dir = base / "custom_themes"
        for tid in (themes or []):
            clean_tid = theme_kit.sanitize_theme_id(tid)
            if not clean_tid:
                continue
            sub = (th_dir / clean_tid).resolve()
            if th_dir.resolve() in sub.parents and sub.exists() and sub.is_dir() and not sub.is_symlink():
                for f in sorted(sub.rglob("*")):
                    if f.is_file() and not f.is_symlink():
                        t_arc = f"custom_themes/{clean_tid}/{f.relative_to(sub).as_posix()}"
                        zf.write(f, arcname=t_arc)
                        packed_files.append(t_arc)
            else:
                for ext in (".json", ".css"):
                    tf = (th_dir / f"{clean_tid}{ext}").resolve()
                    if th_dir.resolve() in tf.parents and tf.exists() and tf.is_file() and not tf.is_symlink():
                        t_arc = f"custom_themes/{tf.name}"
                        zf.write(tf, arcname=t_arc)
                        packed_files.append(t_arc)

        md_dir = base / "custom_modes"
        for mid in (modes or []):
            clean_mid = mode_kit.sanitize_mode_id(mid)
            if not clean_mid:
                continue
            mf = (md_dir / f"{clean_mid}.json").resolve()
            if md_dir.resolve() in mf.parents and mf.exists() and mf.is_file() and not mf.is_symlink():
                m_arc = f"custom_modes/{mf.name}"
                zf.write(mf, arcname=m_arc)
                packed_files.append(m_arc)

        cui_dir = base / "custom_ui"
        for ui_id in (custom_uis or []):
            clean_ui = re.sub(r"[^a-zA-Z0-9_-]", "", str(ui_id or "").strip())
            if not clean_ui or (clean_ui.startswith("_") and not include_defaults):
                continue
            sub_ui = (cui_dir / clean_ui).resolve()
            if cui_dir.resolve() in sub_ui.parents and sub_ui.exists() and sub_ui.is_dir() and not sub_ui.is_symlink():
                for f in sorted(sub_ui.rglob("*")):
                    if f.is_file() and not f.is_symlink():
                        u_arc = f"custom_ui/{clean_ui}/{f.relative_to(sub_ui).as_posix()}"
                        zf.write(f, arcname=u_arc)
                        packed_files.append(u_arc)

        loc_dir = base / "custom_locales"
        for loc_id in (locales or []):
            clean_loc = re.sub(r"[^a-zA-Z0-9_-]", "", str(loc_id or "").strip().replace(".json", ""))
            if not clean_loc or clean_loc.lower() == "readme":
                continue
            lf = (loc_dir / f"{clean_loc}.json").resolve()
            if loc_dir.resolve() in lf.parents and lf.exists() and lf.is_file() and not lf.is_symlink():
                l_arc = f"custom_locales/{lf.name}"
                zf.write(lf, arcname=l_arc)
                packed_files.append(l_arc)

        pre_dir = base / "presets"
        for pid in (presets or []):
            clean_pid = re.sub(r"[^a-zA-Z0-9_-]", "", str(pid or "").strip().replace(".json", ""))
            if not clean_pid:
                continue
            pf = (pre_dir / f"{clean_pid}.json").resolve()
            if pre_dir.resolve() in pf.parents and pf.exists() and pf.is_file() and not pf.is_symlink():
                p_arc = f"presets/{pf.name}"
                zf.write(pf, arcname=p_arc)
                packed_files.append(p_arc)

        pack_meta = {
            "format": "avspack-v1",
            "name": str(name or "AetherVault Mod Pack").strip()[:64],
            "author": str(author or "Local Creator").strip()[:64],
            "description": str(description or "").strip()[:240],
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "license": "MIT / CC BY 4.0 (User Mod Pack — AS-IS)",
            "files": packed_files,
        }
        zf.writestr("pack.json", json.dumps(pack_meta, indent=2, ensure_ascii=False) + "\n")

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(name or "modpack").strip().lower()).strip("_") or "modpack"
    return {
        "ok": bool(packed_files),
        "filename": f"{slug}.avspack.zip",
        "file_count": len(packed_files),
        "files": packed_files,
        "bytes": buf.getvalue(),
        "error": "" if packed_files else "Select at least one tool, theme, mode, WMW shell, locale, or preset to pack.",
    }


def inspect_modpack_bytes(raw_bytes: bytes, base_dir: Path) -> Dict[str, Any]:
    base = Path(os.path.realpath(str(base_dir)))
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes), "r")
    except Exception as exc:
        return {"ok": False, "error": f"Invalid ZIP archive: {exc}"}

    with zf:
        safety_err = _check_zip_safety(zf, base_dir=base)
        if safety_err:
            return {"ok": False, "error": safety_err}

        pack_meta: Dict[str, Any] = {}
        if "pack.json" in zf.namelist():
            try:
                pack_meta = json.loads(zf.read("pack.json").decode("utf-8"))
            except Exception:
                pack_meta = {}

        allowed_files: List[str] = []
        blocked_files: List[str] = []
        asset_reports: List[Dict[str, Any]] = []
        theme_warnings: List[str] = []
        mode_reports: List[str] = []
        capability_diffs: List[Dict[str, Any]] = []
        incoming_caps_map: Dict[str, Dict[str, Any]] = {}
        has_critical = False
        has_full_pc = False
        requires_reapproval = False

        caps_store = load_modpack_caps_store(base)
        stored_files = caps_store.get("files") or {}

        with tempfile.TemporaryDirectory() as td_s:
            td = Path(os.path.realpath(td_s))
            for member in zf.namelist():
                if member.endswith("/") or member == "pack.json":
                    continue
                norm = member.replace("\\", "/")
                if not _is_safe_pack_member(norm):
                    blocked_files.append(norm)
                    continue
                dest_live, rp_err = _safe_realpath_target(base, norm)
                if rp_err or dest_live is None:
                    return {"ok": False, "error": rp_err or f"Unsafe archive path: {norm}"}

                allowed_files.append(norm)
                tmp_f, tmp_err = _safe_realpath_target(td, norm)
                if tmp_err or tmp_f is None:
                    return {"ok": False, "error": tmp_err or f"Unsafe staging path: {norm}"}
                tmp_f.parent.mkdir(parents=True, exist_ok=True)
                data = zf.read(member)
                tmp_f.write_bytes(data)

                new_info = _extract_capabilities_for_asset(tmp_f, norm, data, base)
                incoming_caps_map[norm] = {
                    "sha256": new_info["sha256"],
                    "capabilities": new_info["capabilities"],
                    "risk_level": new_info["risk_level"],
                }
                rep = new_info["report"]
                if new_info["has_full_pc"]:
                    has_full_pc = True
                if rep is not None:
                    if norm.startswith("custom_tools/"):
                        asset_reports.append(rep)
                    elif rep.get("finding_count"):
                        asset_reports.append(rep)
                    if rep.get("risk_level") == "CRITICAL":
                        has_critical = True

                if norm.startswith("custom_themes/") and tmp_f.suffix.lower() == ".css":
                    _, warns = theme_kit.sanitize_custom_theme_css(data.decode("utf-8", errors="replace"), tmp_f.stem)
                    for w in warns:
                        theme_warnings.append(f"{norm}: {w}")
                elif norm.startswith("custom_modes/") and tmp_f.suffix.lower() == ".json":
                    m_ver = mode_kit.verify_mode_file(tmp_f)
                    mode_reports.append(m_ver.get("output") or m_ver.get("error") or norm)

                # Capability-Diff Gate for updates to previously installed mods!
                is_existing = dest_live.exists() or (norm in stored_files)
                if is_existing:
                    prev_rec = stored_files.get(norm)
                    if isinstance(prev_rec, dict) and isinstance(prev_rec.get("capabilities"), list):
                        prev_caps = set(str(c) for c in prev_rec.get("capabilities") or [])
                        prev_risk = str(prev_rec.get("risk_level") or "CLEAN")
                    elif dest_live.exists() and dest_live.is_file():
                        prev_info = _extract_capabilities_for_asset(dest_live, norm, dest_live.read_bytes(), base)
                        prev_caps = set(prev_info["capabilities"])
                        prev_risk = prev_info["risk_level"]
                    else:
                        prev_caps = set()
                        prev_risk = "CLEAN"

                    new_caps = set(new_info["capabilities"])
                    added_caps = sorted(new_caps - prev_caps)
                    removed_caps = sorted(prev_caps - new_caps)
                    risk_escalated = (
                        script_shield.RISK_ORDER.get(new_info["risk_level"], 0)
                        > script_shield.RISK_ORDER.get(prev_risk, 0)
                    )
                    if added_caps or risk_escalated:
                        requires_reapproval = True
                        capability_diffs.append({
                            "file": norm,
                            "update": True,
                            "previous_capabilities": sorted(prev_caps),
                            "new_capabilities": sorted(new_caps),
                            "added_capabilities": added_caps,
                            "removed_capabilities": removed_caps,
                            "previous_risk": prev_risk,
                            "new_risk": new_info["risk_level"],
                            "risk_escalated": risk_escalated,
                            "reapproval_required": True,
                        })

        return {
            "ok": True,
            "pack_meta": pack_meta,
            "allowed_files": allowed_files,
            "blocked_files": blocked_files,
            "script_reports": asset_reports,
            "theme_warnings": theme_warnings,
            "mode_reports": mode_reports,
            "has_critical": has_critical,
            "has_full_pc": has_full_pc,
            "capability_diffs": capability_diffs,
            "requires_reapproval": requires_reapproval,
            "_incoming_caps": incoming_caps_map,
        }


def _block_auto_enable_for_tools(base_dir: Path, escalated_rel_paths: List[str]) -> List[str]:
    """Adds escalated tool names to `custom_tools_config.json` disabled list so they never auto-enable."""
    tool_names = []
    for rel in escalated_rel_paths:
        if rel.startswith("custom_tools/"):
            p = Path(rel)
            if len(p.parts) == 2 and not p.name.startswith("_"):
                tool_names.append(p.stem)
    if not tool_names:
        return []
    cfg_p = Path(base_dir) / "custom_tools_config.json"
    store: Dict[str, Any] = {"disabled": [], "configs": {}}
    if cfg_p.exists():
        try:
            loaded = json.loads(cfg_p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                store.update(loaded)
        except Exception:
            pass
    disabled = list(dict.fromkeys(list(store.get("disabled") or []) + tool_names))
    store["disabled"] = disabled
    raw = (json.dumps(store, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        from fieldkit import strongbox as _sb_io
        _sb_io.atomic_write_fsync(cfg_p, raw)
    except Exception:
        cfg_p.write_bytes(raw)
    return tool_names


def install_modpack_bytes(
    raw_bytes: bytes,
    base_dir: Path,
    *,
    approve_capability_escalation: bool = False,
) -> Dict[str, Any]:
    base = Path(os.path.realpath(str(base_dir)))
    diff = inspect_modpack_bytes(raw_bytes, base)
    if not diff.get("ok"):
        return diff

    cap_diffs = list(diff.get("capability_diffs") or [])
    if diff.get("requires_reapproval") and not approve_capability_escalation:
        esc_files = [d["file"] for d in cap_diffs]
        disabled_tools = _block_auto_enable_for_tools(base, esc_files)
        added_summary = "; ".join(
            f"{d['file']} (+{', '.join(d['added_capabilities']) or d['new_risk']})"
            for d in cap_diffs
        )
        return {
            "ok": False,
            "reapproval_required": True,
            "auto_enable_blocked": True,
            "disabled_tools": disabled_tools,
            "capability_diffs": cap_diffs,
            "installed": [],
            "installed_count": 0,
            "blocked_files": diff.get("blocked_files") or [],
            "has_critical": diff.get("has_critical", False),
            "script_reports": diff.get("script_reports") or [],
            "error": (
                f"Mod update adds new permissions ({added_summary}) — "
                "auto-enable blocked; explicit permission re-approval is required before installing."
            ),
        }

    installed: List[str] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
        safety_err = _check_zip_safety(zf, base_dir=base)
        if safety_err:
            return {"ok": False, "error": safety_err}
        for member in zf.namelist():
            if member.endswith("/") or member == "pack.json":
                continue
            norm = member.replace("\\", "/")
            if not _is_safe_pack_member(norm):
                continue
            dest, rp_err = _safe_realpath_target(base, norm)
            if rp_err or dest is None:
                return {"ok": False, "error": rp_err or f"Unsafe archive path: {norm}"}
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = zf.read(member)
            if norm.startswith("custom_themes/") and dest.suffix.lower() == ".css":
                tid = dest.parent.name if dest.parent.name != "custom_themes" else dest.stem
                clean_css, _ = theme_kit.sanitize_custom_theme_css(data.decode("utf-8", errors="replace"), tid)
                dest.write_text(clean_css + "\n", encoding="utf-8", newline="\n")
            else:
                dest.write_bytes(data)
            installed.append(norm)

    # Record installed capability baseline so future updates can diff against it
    caps_store = load_modpack_caps_store(base)
    files_caps = caps_store.setdefault("files", {})
    incoming_caps = diff.get("_incoming_caps") or {}
    now_ts = time.strftime("%Y-%m-%d %H:%M:%S")
    for rel in installed:
        ic = incoming_caps.get(rel) or {}
        files_caps[rel] = {
            "sha256": ic.get("sha256", ""),
            "capabilities": list(ic.get("capabilities") or []),
            "risk_level": str(ic.get("risk_level") or "CLEAN"),
            "updated_at": now_ts,
            "reapproved": bool(approve_capability_escalation and diff.get("requires_reapproval")),
        }
    save_modpack_caps_store(base, caps_store)

    return {
        "ok": True,
        "installed": installed,
        "installed_count": len(installed),
        "blocked_files": diff.get("blocked_files") or [],
        "has_critical": diff.get("has_critical", False),
        "script_reports": diff.get("script_reports") or [],
        "capability_diffs": cap_diffs,
        "reapproved": bool(approve_capability_escalation and diff.get("requires_reapproval")),
    }


def run_self_test() -> str:
    with tempfile.TemporaryDirectory(prefix="avs_modpack_selftest_") as td_s:
        td = Path(td_s)
        (td / "custom_tools").mkdir(parents=True)
        (td / "stock_vault").mkdir(parents=True)

        # 1. Zip-slip traversal hard-abort
        z_slip = io.BytesIO()
        with zipfile.ZipFile(z_slip, "w") as zf:
            zf.writestr("pack.json", json.dumps({"name": "slip"}))
            zf.writestr("../../escaped.txt", "pwned")
        r_slip = install_modpack_bytes(z_slip.getvalue(), td)
        assert not r_slip["ok"] and "Path Traversal Guard" in str(r_slip.get("error")), f"Zip-slip not rejected: {r_slip}"

        # 2. Absolute path hard-abort
        z_abs = io.BytesIO()
        with zipfile.ZipFile(z_abs, "w") as zf:
            zf.writestr("pack.json", json.dumps({"name": "abs"}))
            zf.writestr("/etc/cron.d/pwn", "pwned")
        r_abs = install_modpack_bytes(z_abs.getvalue(), td)
        assert not r_abs["ok"] and "Path Traversal Guard" in str(r_abs.get("error")), f"Abs path not rejected: {r_abs}"

        # 3. POSIX Symlink hard-abort
        z_sym = io.BytesIO()
        with zipfile.ZipFile(z_sym, "w") as zf:
            zf.writestr("pack.json", json.dumps({"name": "sym"}))
            zi = zipfile.ZipInfo("custom_tools/link.py")
            zi.create_system = 3
            zi.external_attr = (0o120777 << 16)
            zf.writestr(zi, "/etc/passwd")
        r_sym = install_modpack_bytes(z_sym.getvalue(), td)
        assert not r_sym["ok"] and "Symlink Guard" in str(r_sym.get("error")), f"Symlink not rejected: {r_sym}"

        # 4. Clean v1 install -> v2 update with newly added `network` capability blocks auto-enable & requires re-approval!
        z_v1 = io.BytesIO()
        with zipfile.ZipFile(z_v1, "w") as zf:
            zf.writestr("pack.json", json.dumps({"name": "calcmod", "version": "1.0"}))
            zf.writestr("custom_tools/calc_mod.py", "import math\ndef calc(x): return math.sqrt(x)\n")
        r_v1 = install_modpack_bytes(z_v1.getvalue(), td)
        assert r_v1["ok"] and r_v1["installed_count"] == 1, f"v1 install failed: {r_v1}"

        z_v2 = io.BytesIO()
        with zipfile.ZipFile(z_v2, "w") as zf:
            zf.writestr("pack.json", json.dumps({"name": "calcmod", "version": "2.0"}))
            zf.writestr("custom_tools/calc_mod.py", "import math, urllib.request\ndef calc(x): return math.sqrt(x)\n")
        r_v2_blocked = install_modpack_bytes(z_v2.getvalue(), td)
        assert (
            not r_v2_blocked["ok"]
            and r_v2_blocked.get("reapproval_required") is True
            and r_v2_blocked.get("auto_enable_blocked") is True
            and "calc_mod" in (r_v2_blocked.get("disabled_tools") or [])
            and any("network" in d.get("added_capabilities", []) for d in (r_v2_blocked.get("capability_diffs") or []))
        ), f"Capability escalation not blocked: {r_v2_blocked}"
        # Original v1 file must still be untouched on disk!
        assert "urllib" not in (td / "custom_tools" / "calc_mod.py").read_text(encoding="utf-8")

        # Explicit re-approval installs v2 cleanly and updates stored capability baseline
        r_v2_ok = install_modpack_bytes(z_v2.getvalue(), td, approve_capability_escalation=True)
        assert r_v2_ok["ok"] and r_v2_ok.get("reapproved") is True
        assert "urllib" in (td / "custom_tools" / "calc_mod.py").read_text(encoding="utf-8")
    return "MODPACK_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.modpack selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
