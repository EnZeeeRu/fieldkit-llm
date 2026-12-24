"""
fieldkit/unified_bundle.py — Unified `.avspack.zip` (v2) Modpack, PersonaCore & MediaKiln Catalog Bundler (MIT).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import io
import json
import os
import re
import secrets
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from fieldkit import media_kiln as avs_media_kiln
except Exception:  # pragma: no cover — optional MediaKiln cartridge stripped
    avs_media_kiln = None  # type: ignore[assignment]

UNIFIED_BUNDLE_SCHEMA = "avspack_unified_v2"
MAX_BUNDLE_FILES = 200
MAX_BUNDLE_UPLOAD_BYTES = 25 * 1024 * 1024       # 25 MB compressed upload cap
MAX_BUNDLE_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MB true decompressed zip-bomb cap
STREAM_CHUNK_BYTES = 65536
MAX_STREAM_CHUNKS = (MAX_BUNDLE_UNCOMPRESSED_BYTES // STREAM_CHUNK_BYTES) + 64

ALLOWED_MOD_PREFIXES = (
    "custom_tools/", "custom_themes/", "custom_modes/", "custom_ui/",
    "custom_locales/", "custom_wiki/", "presets/",
)
SAFE_PERSONA_CFG_KEYS = (
    "ai_name", "greeting_message", "persona_prompt", "avatar_url", "wallpaper_url",
    "wallpaper_opacity", "theme_preset", "theme_colors", "voice_profile", "tts_speed",
    "workspace_mode", "vibe_state_enabled", "active_theme", "chat_layout",
    "window_shape", "active_image_model", "active_lora_model",
    "kiln_vae_on_cpu", "kiln_hires_fix", "kiln_scheduler",
)
SCANNABLE_TOOL_EXTS = (".py", ".js", ".mjs", ".cjs", ".sh", ".ps1", ".bat", ".cmd")


class BundleSizeLimitError(ValueError):
    """Raised when an upload or decompressed archive exceeds hard safety bounds."""


def _safe_slug(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", str(name or "aethervault_pack")).strip("_").lower()
    return clean[:48] or "aethervault_pack"


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_p = target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    try:
        with tmp_p.open("wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp_p), str(target))
    except BaseException:
        tmp_p.unlink(missing_ok=True)
        raise


def _read_member_bounded(zf: zipfile.ZipFile, info: zipfile.ZipInfo, budget: List[int]) -> bytes:
    """Streams a single zip entry while enforcing true decompressed byte budget (never trusts zip headers)."""
    chunks: List[bytes] = []
    with zf.open(info, "r") as stream:
        for _ in range(MAX_STREAM_CHUNKS):
            chunk = stream.read(STREAM_CHUNK_BYTES)
            if not chunk:
                return b"".join(chunks)
            budget[0] -= len(chunk)
            if budget[0] < 0:
                raise BundleSizeLimitError(
                    f"Archive exceeded {MAX_BUNDLE_UNCOMPRESSED_BYTES // (1024 * 1024)} MB true decompressed safety limit (Zip-Bomb guard)."
                )
            chunks.append(chunk)
    raise BundleSizeLimitError("Archive member exceeded maximum chunk safety limit (Zip-Bomb guard).")


async def stream_upload_to_tempfile(
    upload: Any,
    *,
    max_bytes: int = MAX_BUNDLE_UPLOAD_BYTES,
    content_length: Optional[int] = None,
) -> Tuple[Optional[Path], Optional[Dict[str, Any]]]:
    """Streams an UploadFile/bytes object to a temp file with hard Content-Length and byte-read caps."""
    if content_length is not None and content_length > max_bytes:
        return None, {
            "ok": False,
            "status_code": 413,
            "error": f"Upload exceeds {max_bytes // (1024 * 1024)} MB maximum bundle size.",
        }
    tmp_fd, tmp_name = tempfile.mkstemp(prefix="avs_bundle_", suffix=".upload")
    tmp_path = Path(tmp_name)
    total = 0
    try:
        with os.fdopen(tmp_fd, "wb") as out_f:
            if hasattr(upload, "read"):
                max_iters = (max_bytes // STREAM_CHUNK_BYTES) + 64
                for _ in range(max_iters):
                    chunk = await upload.read(STREAM_CHUNK_BYTES)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise BundleSizeLimitError(f"Upload exceeds {max_bytes // (1024 * 1024)} MB maximum bundle size.")
                    out_f.write(chunk)
                else:
                    raise BundleSizeLimitError(f"Upload exceeds {max_bytes // (1024 * 1024)} MB maximum bundle size.")
            else:
                raw = bytes(upload or b"")
                if len(raw) > max_bytes:
                    raise BundleSizeLimitError(f"Upload exceeds {max_bytes // (1024 * 1024)} MB maximum bundle size.")
                out_f.write(raw)
        return tmp_path, None
    except BundleSizeLimitError as exc:
        tmp_path.unlink(missing_ok=True)
        return None, {"ok": False, "status_code": 413, "error": str(exc)}
    except Exception as exc:
        tmp_path.unlink(missing_ok=True)
        return None, {"ok": False, "status_code": 400, "error": f"Failed to read upload: {exc}"}


def _write_with_backup(
    dest: Path,
    data: bytes,
    root: Path,
    backup_stamp: str,
    conflicts: List[str],
    backups: List[str],
) -> None:
    """Writes a bundle file atomically; snapshots a timestamped `.bak` if overwriting different user content."""
    rel = dest.relative_to(root).as_posix()
    if dest.is_file():
        existing = dest.read_bytes()
        if existing != data:
            bak_path = (root / "temp_cache" / "bundle_backups" / backup_stamp / f"{rel}.bak").resolve()
            _atomic_write_bytes(bak_path, existing)
            conflicts.append(rel)
            backups.append(bak_path.relative_to(root).as_posix())
    _atomic_write_bytes(dest, data)


def build_sillytavern_card_v2(base_dir: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Builds a portable SillyTavern Character Card V2 JSON from AVS PersonaCore state (zero secrets)."""
    root = Path(base_dir).resolve()
    core_p = root / "priority_pdfs" / "CORE_PERSONA.txt"
    core_txt = core_p.read_text(encoding="utf-8", errors="replace")[:16000] if core_p.is_file() else ""
    ai_name = str(cfg.get("ai_name") or "Aether").strip()
    greeting = str(cfg.get("greeting_message") or "System ready. What are we working on today?").strip()
    return {
        "spec": "chara_card_v2",
        "spec_version": "2.0",
        "data": {
            "name": ai_name,
            "description": core_txt[:4000],
            "personality": f"AetherVault Studio PersonaCore ({cfg.get('workspace_mode', 'assistant')})",
            "scenario": "",
            "first_mes": greeting,
            "mes_example": "",
            "creator_notes": "Exported from AetherVault Studio Unified PersonaCore Bundler (zero secrets).",
            "system_prompt": core_txt,
            "tags": ["aethervault", str(cfg.get("workspace_mode") or "assistant")],
            "creator": str(cfg.get("user_name") or "Local Creator"),
            "character_version": "1.0",
            "extensions": {
                "aethervault": {
                    "workspace_mode": str(cfg.get("workspace_mode") or "assistant"),
                    "vibe_state_enabled": bool(cfg.get("vibe_state_enabled", False)),
                    "active_theme": str(cfg.get("active_theme") or "fieldkit_slate"),
                }
            },
        },
    }


def _collect_mod_files(root: Path, mod_spec: Dict[str, Any]) -> List[Tuple[str, Path]]:
    out: List[Tuple[str, Path]] = []
    include_defaults = bool(mod_spec.get("include_defaults", False))
    folder_map = (
        ("tools", "custom_tools"), ("themes", "custom_themes"), ("modes", "custom_modes"),
        ("custom_uis", "custom_ui"), ("locales", "custom_locales"), ("wikis", "custom_wiki"), ("presets", "presets"),
    )
    for key, sub in folder_map:
        selected = [str(x).strip() for x in (mod_spec.get(key) or []) if str(x).strip()]
        base_sub = (root / sub).resolve()
        if not base_sub.is_dir():
            continue
        for item in selected[:64]:
            if ".." in item or item.startswith(("/", "\\")):
                continue
            cand = (base_sub / item).resolve()
            if base_sub not in cand.parents and cand != base_sub:
                continue
            if cand.is_file():
                if not include_defaults and cand.name.startswith("_"):
                    continue
                out.append((cand.relative_to(root).as_posix(), cand))
            elif cand.is_dir():
                for fp in sorted(cand.rglob("*"))[:64]:
                    if fp.is_file() and not fp.is_symlink() and "__pycache__" not in fp.parts:
                        out.append((fp.relative_to(root).as_posix(), fp))
    return out


def _add_persona_to_zip(zf: zipfile.ZipFile, root: Path, cfg: Dict[str, Any], *, include_user_card: bool) -> List[str]:
    added: List[str] = []
    safe_cfg = {k: cfg[k] for k in SAFE_PERSONA_CFG_KEYS if k in cfg}
    zf.writestr("persona/persona_manifest.json", json.dumps(safe_cfg, indent=2, ensure_ascii=False) + "\n")
    added.append("persona/persona_manifest.json")

    card_v2 = build_sillytavern_card_v2(root, cfg)
    zf.writestr("persona/character_card_v2.json", json.dumps(card_v2, indent=2, ensure_ascii=False) + "\n")
    added.append("persona/character_card_v2.json")

    core_p = root / "priority_pdfs" / "CORE_PERSONA.txt"
    if core_p.is_file():
        zf.write(core_p, arcname="persona/CORE_PERSONA.txt")
        added.append("persona/CORE_PERSONA.txt")
    if include_user_card:
        uc_p = root / "user_profile_card.json"
        if uc_p.is_file():
            zf.write(uc_p, arcname="persona/user_profile_card.json")
            added.append("persona/user_profile_card.json")

    assets_dir = (root / "custom_assets").resolve()
    for url_key in ("avatar_url", "wallpaper_url"):
        raw_u = str(cfg.get(url_key) or "").strip().split("?", 1)[0].split("#", 1)[0]
        fname = ""
        if raw_u.startswith("/custom_asset/"):
            fname = Path(raw_u[len("/custom_asset/"):]).name
        elif raw_u.startswith("/custom_assets/"):
            fname = Path(raw_u[len("/custom_assets/"):]).name
        if fname:
            ap = (assets_dir / fname).resolve()
            if assets_dir in ap.parents and ap.is_file() and ap.stat().st_size <= 15 * 1024 * 1024:
                arc = f"persona/assets/{fname}"
                if arc not in added:
                    zf.write(ap, arcname=arc)
                    added.append(arc)
    return added


def export_unified_bundle_bytes(
    base_dir: Path,
    cfg: Dict[str, Any],
    *,
    name: str = "AetherVault Unified Pack",
    author: str = "Local Creator",
    description: str = "",
    mod_spec: Optional[Dict[str, Any]] = None,
    include_persona: bool = True,
    include_user_card: bool = False,
    include_catalog: bool = True,
    include_tag_lists: bool = True,
) -> Dict[str, Any]:
    """Exports a unified `.avspack.zip` (v2) combining Mods, PersonaCore & MediaKiln 0-MB Bookmarks."""
    root = Path(base_dir).resolve()
    buf = io.BytesIO()
    packed_files: List[str] = []
    mod_files = _collect_mod_files(root, mod_spec or {})

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=7) as zf:
        for arc, fp in mod_files[:128]:
            zf.write(fp, arcname=arc)
            packed_files.append(arc)
        if include_persona:
            packed_files.extend(_add_persona_to_zip(zf, root, cfg, include_user_card=include_user_card))
        if include_catalog and avs_media_kiln is not None:
            cat = avs_media_kiln.load_model_catalog(root)
            zf.writestr("media_kiln/catalog.json", json.dumps({"schema": avs_media_kiln.CATALOG_SCHEMA, "catalog": cat}, indent=2, ensure_ascii=False) + "\n")
            packed_files.append("media_kiln/catalog.json")
        if include_tag_lists:
            seen_tl: set = set()
            for tdir in (root / "tag_lists", root / "fieldkit" / "kiln" / "tag_lists"):
                if not tdir.is_dir():
                    continue
                for tf in sorted(tdir.iterdir())[:32]:
                    if tf.name not in seen_tl and tf.is_file() and tf.suffix.lower() in (".txt", ".csv") and tf.stat().st_size <= 5 * 1024 * 1024:
                        seen_tl.add(tf.name)
                        arc = f"media_kiln/tag_lists/{tf.name}"
                        zf.write(tf, arcname=arc)
                        packed_files.append(arc)
        if not packed_files:
            return {"ok": False, "error": "Select at least one section (Mods, PersonaCore, or MediaKiln Catalog) to export."}
        manifest = {
            "schema": UNIFIED_BUNDLE_SCHEMA,
            "name": str(name or "AetherVault Unified Pack")[:80],
            "author": str(author or "Local Creator")[:60],
            "description": str(description or "")[:300],
            "created_at": int(time.time()),
            "sections": {"mods": bool(mod_files), "persona": bool(include_persona), "media_kiln_catalog": bool(include_catalog)},
            "files": packed_files,
        }
        zf.writestr("avspack_manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return {"ok": True, "filename": f"{_safe_slug(name)}.avspack.zip", "file_count": len(packed_files), "bytes": buf.getvalue()}


def _parse_standalone_character_card(raw_bytes: bytes) -> Optional[Dict[str, Any]]:
    try:
        obj = json.loads(raw_bytes.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None
    data = obj.get("data") if isinstance(obj.get("data"), dict) else obj
    if not isinstance(data, dict) or not str(data.get("name") or "").strip():
        return None
    return {
        "ai_name": str(data.get("name") or "Aether").strip()[:60],
        "greeting_message": str(data.get("first_mes") or "").strip()[:2000],
        "core_persona": str(data.get("system_prompt") or data.get("description") or "").strip()[:16000],
        "spec": str(obj.get("spec") or "chara_card_v2"),
    }


def _shield_check_mod_bytes(norm: str, payload: bytes, root: Optional[Path]) -> bool:
    """Runs Aries Script Shield in-memory scan on mod files; returns True if CRITICAL."""
    low = norm.lower()
    kind = ""
    if norm.startswith("custom_tools/") and low.endswith(SCANNABLE_TOOL_EXTS):
        kind = "tool"
    elif norm.startswith("custom_themes/") and low.endswith((".css", ".json")):
        kind = "theme"
    elif norm.startswith("custom_modes/") and low.endswith(".json"):
        kind = "mode"
    if not kind:
        return False
    from fieldkit import script_shield as avs_ss
    res = avs_ss.scan_source_text(payload.decode("utf-8", errors="replace"), norm, asset_kind=kind, base_dir=root)
    return str(res.get("risk_level") or "").upper() == "CRITICAL"


def _dest_differs(root: Optional[Path], rel_dest: str, payload: bytes) -> bool:
    if root is None:
        return False
    cand = (root / rel_dest).resolve()
    if root not in cand.parents or not cand.is_file():
        return False
    return cand.read_bytes() != payload


def _inspect_persona_entry(norm: str, data: bytes, preview: Dict[str, Any]) -> None:
    if norm == "persona/persona_manifest.json":
        try:
            pm = json.loads(data.decode("utf-8"))
            preview["ai_name"] = str(pm.get("ai_name") or "")
            preview["workspace_mode"] = str(pm.get("workspace_mode") or "assistant")
            preview["greeting_preview"] = str(pm.get("greeting_message") or "")[:120]
        except Exception:
            pass
    elif norm == "persona/CORE_PERSONA.txt":
        preview["has_core_persona"] = True


def _scan_zip_entries(zf: zipfile.ZipFile, root: Optional[Path] = None) -> Dict[str, Any]:
    allowed: List[str] = []
    blocked: List[str] = []
    mod_files: List[str] = []
    tag_lists: List[str] = []
    conflicts: List[str] = []
    critical_files: List[str] = []
    persona_preview: Dict[str, Any] = {}
    catalog_count = 0
    meta_name = "AetherVault Pack"
    budget = [MAX_BUNDLE_UNCOMPRESSED_BYTES]

    for info in zf.infolist():
        if info.is_dir():
            continue
        norm = info.filename.replace("\\", "/").lstrip("/")
        if not norm or ".." in norm.split("/") or (info.external_attr >> 16) & 0o120000 == 0o120000:
            blocked.append(norm or "<invalid>")
            continue
        data = _read_member_bounded(zf, info, budget)
        if norm in ("avspack_manifest.json", "modpack_manifest.json"):
            try:
                meta_name = str(json.loads(data.decode("utf-8")).get("name") or meta_name)
            except Exception:
                pass
            continue
        if norm.startswith(ALLOWED_MOD_PREFIXES):
            allowed.append(norm)
            mod_files.append(norm)
            if _dest_differs(root, norm, data):
                conflicts.append(norm)
            if _shield_check_mod_bytes(norm, data, root):
                critical_files.append(norm)
        elif norm.startswith("persona/") or norm in ("priority_pdfs/CORE_PERSONA.txt", "priority_pdfs/README.txt"):
            allowed.append(norm)
            _inspect_persona_entry("persona/CORE_PERSONA.txt" if norm.startswith("priority_pdfs/") else norm, data, persona_preview)
        elif norm == "media_kiln/catalog.json":
            allowed.append(norm)
            try:
                cval = (json.loads(data.decode("utf-8")) or {}).get("catalog")
                catalog_count = len(cval) if isinstance(cval, (dict, list)) else 0
            except Exception:
                pass
        elif norm.startswith("media_kiln/tag_lists/") and norm.lower().endswith((".txt", ".csv")):
            allowed.append(norm)
            tname = Path(norm).name
            tag_lists.append(tname)
            if _dest_differs(root, f"tag_lists/{tname}", data):
                conflicts.append(f"tag_lists/{tname}")
        else:
            blocked.append(norm)
    return {
        "ok": True, "format": UNIFIED_BUNDLE_SCHEMA, "name": meta_name,
        "has_persona": bool(persona_preview or any(f.startswith("persona/") for f in allowed)),
        "has_mods": bool(mod_files), "has_catalog": bool(catalog_count > 0 or tag_lists),
        "persona_preview": persona_preview, "allowed_files": allowed, "blocked_files": blocked,
        "catalog_count": catalog_count, "tag_lists": tag_lists,
        "has_critical": bool(critical_files), "critical_files": critical_files,
        "conflicts": conflicts, "decompressed_bytes": MAX_BUNDLE_UNCOMPRESSED_BYTES - budget[0],
    }


def _inspect_zip_object(zf: zipfile.ZipFile, root: Path) -> Dict[str, Any]:
    infos = zf.infolist()
    if len(infos) > MAX_BUNDLE_FILES:
        return {"ok": False, "status_code": 413, "error": f"Archive exceeds max {MAX_BUNDLE_FILES} files."}
    if sum(max(0, int(i.file_size)) for i in infos) > MAX_BUNDLE_UNCOMPRESSED_BYTES:
        return {"ok": False, "status_code": 413, "error": "Archive exceeds 50 MB uncompressed safety limit (Zip-Bomb guard)."}
    try:
        return _scan_zip_entries(zf, root=root)
    except BundleSizeLimitError as exc:
        return {"ok": False, "status_code": 413, "error": str(exc)}


def _format_card_inspect(card: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "ok": True, "format": "character_card_json", "name": card["ai_name"],
        "has_persona": True, "has_mods": False, "has_catalog": False,
        "persona_preview": {"ai_name": card["ai_name"], "greeting_preview": card["greeting_message"][:120], "has_core_persona": bool(card["core_persona"])},
        "allowed_files": ["persona/character_card_v2.json"], "blocked_files": [], "catalog_count": 0,
        "tag_lists": [], "has_critical": False, "critical_files": [], "conflicts": [],
    }


def inspect_unified_bundle_file(bundle_path: Path, base_dir: Path) -> Dict[str, Any]:
    """0-Write inspection from a staged file path (streaming-safe, never holds huge uploads in RAM)."""
    root = Path(base_dir).resolve()
    bp = Path(bundle_path)
    if not bp.is_file():
        return {"ok": False, "status_code": 400, "error": "Bundle file missing."}
    if bp.stat().st_size > MAX_BUNDLE_UPLOAD_BYTES:
        return {"ok": False, "status_code": 413, "error": f"Upload exceeds {MAX_BUNDLE_UPLOAD_BYTES // (1024 * 1024)} MB maximum bundle size."}
    if not zipfile.is_zipfile(bp):
        if bp.stat().st_size <= 2 * 1024 * 1024:
            card = _parse_standalone_character_card(bp.read_bytes())
            if card is not None:
                return _format_card_inspect(card)
        return {"ok": False, "status_code": 400, "error": "Invalid archive or JSON file."}
    try:
        with zipfile.ZipFile(bp, "r") as zf:
            return _inspect_zip_object(zf, root)
    except Exception as exc:
        return {"ok": False, "status_code": 400, "error": f"Invalid archive or JSON file: {exc}"}


def inspect_unified_bundle_bytes(raw_bytes: bytes, base_dir: Path) -> Dict[str, Any]:
    """0-Write inspection of a `.avspack.zip` (v1 or v2) or standalone SillyTavern V2/V3 Character Card `.json`."""
    root = Path(base_dir).resolve()
    if len(raw_bytes) > MAX_BUNDLE_UPLOAD_BYTES:
        return {"ok": False, "status_code": 413, "error": f"Upload exceeds {MAX_BUNDLE_UPLOAD_BYTES // (1024 * 1024)} MB maximum bundle size."}
    card = _parse_standalone_character_card(raw_bytes)
    if card is not None:
        return _format_card_inspect(card)
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
            return _inspect_zip_object(zf, root)
    except Exception as exc:
        return {"ok": False, "status_code": 400, "error": f"Invalid archive or JSON file: {exc}"}


def _normalize_persona_asset_url(raw_val: Any, ts_ms: int) -> str:
    raw = str(raw_val or "").strip()
    if not raw:
        return ""
    clean = raw.split("?", 1)[0].split("#", 1)[0]
    if clean.startswith("/custom_assets/"):
        fname = Path(clean[len("/custom_assets/"):]).name
        return f"/custom_asset/{fname}?t={ts_ms}" if fname else ""
    if clean.startswith("/custom_asset/"):
        fname = Path(clean[len("/custom_asset/"):]).name
        return f"/custom_asset/{fname}?t={ts_ms}" if fname else ""
    return raw


def _apply_persona_files(
    zf: zipfile.ZipFile,
    root: Path,
    cfg: Dict[str, Any],
    budget: List[int],
    backup_stamp: str,
    conflicts: List[str],
    backups: List[str],
) -> int:
    applied = 0
    ts_ms = int(time.time() * 1000)
    info_map = {info.filename.replace("\\", "/").lstrip("/"): info for info in zf.infolist() if not info.is_dir()}
    has_manifest_prompt = False
    if "persona/persona_manifest.json" in info_map:
        pm = json.loads(_read_member_bounded(zf, info_map["persona/persona_manifest.json"], budget).decode("utf-8"))
        for k in SAFE_PERSONA_CFG_KEYS:
            if k in pm:
                cfg[k] = _normalize_persona_asset_url(pm[k], ts_ms) if k in ("avatar_url", "wallpaper_url") else pm[k]
        has_manifest_prompt = bool(str(pm.get("persona_prompt") or "").strip())
        applied += 1
    elif "persona/character_card_v2.json" in info_map:
        card = _parse_standalone_character_card(_read_member_bounded(zf, info_map["persona/character_card_v2.json"], budget))
        if card:
            cfg["ai_name"] = card["ai_name"]
            if card["greeting_message"]:
                cfg["greeting_message"] = card["greeting_message"]
            if card["core_persona"]:
                _write_with_backup(root / "priority_pdfs" / "CORE_PERSONA.txt", card["core_persona"].encode("utf-8"), root, backup_stamp, conflicts, backups)
                cfg["persona_prompt"] = card["core_persona"]
                has_manifest_prompt = True
            applied += 1
    core_key = next((k for k in ("persona/CORE_PERSONA.txt", "priority_pdfs/CORE_PERSONA.txt", "priority_pdfs/README.txt") if k in info_map), "")
    if core_key:
        core_bytes = _read_member_bounded(zf, info_map[core_key], budget)
        _write_with_backup(root / "priority_pdfs" / "CORE_PERSONA.txt", core_bytes, root, backup_stamp, conflicts, backups)
        if not has_manifest_prompt:
            cfg["persona_prompt"] = core_bytes.decode("utf-8", errors="replace").strip()[:16000]
        applied += 1
    if "persona/user_profile_card.json" in info_map:
        _write_with_backup(root / "user_profile_card.json", _read_member_bounded(zf, info_map["persona/user_profile_card.json"], budget), root, backup_stamp, conflicts, backups)
        applied += 1
    assets_dir = (root / "custom_assets").resolve()
    assets_dir.mkdir(parents=True, exist_ok=True)
    for nm, info in info_map.items():
        if nm.startswith("persona/assets/"):
            dest = (assets_dir / Path(nm).name).resolve()
            if assets_dir in dest.parents:
                _write_with_backup(dest, _read_member_bounded(zf, info, budget), root, backup_stamp, conflicts, backups)
                applied += 1
    return applied


def _install_from_zip(
    zf: zipfile.ZipFile,
    insp: Dict[str, Any],
    root: Path,
    cfg: Dict[str, Any],
    *,
    apply_persona: bool,
    apply_mods: bool,
    apply_catalog: bool,
    skip_files: Optional[set] = None,
) -> Dict[str, Any]:
    installed = 0
    cat_imported = 0
    conflicts: List[str] = []
    backups: List[str] = []
    backup_stamp = time.strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(2)
    budget = [MAX_BUNDLE_UNCOMPRESSED_BYTES]
    info_map = {info.filename.replace("\\", "/").lstrip("/"): info for info in zf.infolist() if not info.is_dir()}

    skip_set = set(skip_files or ())
    skipped: List[str] = []
    if apply_mods:
        for norm in insp.get("allowed_files") or []:
            if not norm.startswith(ALLOWED_MOD_PREFIXES) or norm not in info_map:
                continue
            if norm in skip_set:
                skipped.append(norm)
                continue
            dest = (root / norm).resolve()
            if root in dest.parents:
                _write_with_backup(dest, _read_member_bounded(zf, info_map[norm], budget), root, backup_stamp, conflicts, backups)
                installed += 1
    if apply_persona and insp.get("has_persona"):
        installed += _apply_persona_files(zf, root, cfg, budget, backup_stamp, conflicts, backups)
    if apply_catalog:
        if "media_kiln/catalog.json" in info_map and avs_media_kiln is not None:
            cat_raw = _read_member_bounded(zf, info_map["media_kiln/catalog.json"], budget).decode("utf-8")
            cres = avs_media_kiln.merge_catalog_payload(root, json.loads(cat_raw), replace=False)
            cat_imported = int(cres.get("imported") or 0)
        tdir = (root / "tag_lists").resolve()
        for norm in insp.get("allowed_files") or []:
            if norm.startswith("media_kiln/tag_lists/") and norm in info_map:
                tl_rel = f"tag_lists/{Path(norm).name}"
                if tl_rel in skip_set or norm in skip_set:
                    skipped.append(tl_rel)
                    continue
                tdir.mkdir(parents=True, exist_ok=True)
                dest_t = (tdir / Path(norm).name).resolve()
                if tdir in dest_t.parents:
                    _write_with_backup(dest_t, _read_member_bounded(zf, info_map[norm], budget), root, backup_stamp, conflicts, backups)
                    installed += 1
    return {
        "ok": True, "name": insp.get("name", "Unified Pack"),
        "installed_count": installed,
        "persona_applied": bool(apply_persona and insp.get("has_persona")),
        "catalog_imported": cat_imported,
        "conflicts": conflicts,
        "backups": backups,
        "skipped_files": skipped,
    }


def _install_card_payload(raw_bytes: bytes, root: Path, cfg: Dict[str, Any], apply_persona: bool) -> Dict[str, Any]:
    card = _parse_standalone_character_card(raw_bytes)
    if not card:
        return {"ok": False, "status_code": 400, "error": "Could not parse character card."}
    conflicts: List[str] = []
    backups: List[str] = []
    if apply_persona:
        cfg["ai_name"] = card["ai_name"]
        if card["greeting_message"]:
            cfg["greeting_message"] = card["greeting_message"]
        if card["core_persona"]:
            stamp = time.strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(2)
            _write_with_backup(root / "priority_pdfs" / "CORE_PERSONA.txt", card["core_persona"].encode("utf-8"), root, stamp, conflicts, backups)
    return {
        "ok": True, "installed_count": 1, "persona_applied": apply_persona,
        "catalog_imported": 0, "name": card["ai_name"], "conflicts": conflicts, "backups": backups,
    }


def _critical_block_response(insp: Dict[str, Any]) -> Dict[str, Any]:
    crit_files = list(insp.get("critical_files") or [])
    return {
        "ok": False,
        "status_code": 403,
        "blocked_critical": True,
        "has_critical": True,
        "critical_files": crit_files,
        "error": (
            "Installation blocked by Script Shield: bundle contains CRITICAL-risk file(s) "
            f"({', '.join(crit_files[:5]) or 'flagged script'}). Audit first and pass allow_critical=true to override."
        ),
    }


def install_unified_bundle_file(
    bundle_path: Path,
    base_dir: Path,
    cfg: Dict[str, Any],
    *,
    apply_persona: bool = True,
    apply_mods: bool = True,
    apply_catalog: bool = True,
    allow_critical: bool = False,
    skip_files: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Streaming-safe bundle installer with CRITICAL Script Shield enforcement and `.bak` conflict snapshots."""
    root = Path(base_dir).resolve()
    bp = Path(bundle_path)
    insp = inspect_unified_bundle_file(bp, root)
    if not insp.get("ok"):
        return insp
    if apply_mods and insp.get("has_critical") and not allow_critical:
        return _critical_block_response(insp)
    if insp.get("format") == "character_card_json":
        return _install_card_payload(bp.read_bytes(), root, cfg, apply_persona)
    try:
        with zipfile.ZipFile(bp, "r") as zf:
            return _install_from_zip(zf, insp, root, cfg, apply_persona=apply_persona, apply_mods=apply_mods, apply_catalog=apply_catalog, skip_files=set(skip_files or ()))
    except BundleSizeLimitError as exc:
        return {"ok": False, "status_code": 413, "error": str(exc)}


def install_unified_bundle_bytes(
    raw_bytes: bytes,
    base_dir: Path,
    cfg: Dict[str, Any],
    *,
    apply_persona: bool = True,
    apply_mods: bool = True,
    apply_catalog: bool = True,
    allow_critical: bool = False,
    skip_files: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Installs a `.avspack.zip` (v1/v2) or standalone SillyTavern Character Card JSON cleanly."""
    root = Path(base_dir).resolve()
    insp = inspect_unified_bundle_bytes(raw_bytes, root)
    if not insp.get("ok"):
        return insp
    if apply_mods and insp.get("has_critical") and not allow_critical:
        return _critical_block_response(insp)
    if insp.get("format") == "character_card_json":
        return _install_card_payload(raw_bytes, root, cfg, apply_persona)
    try:
        with zipfile.ZipFile(io.BytesIO(raw_bytes), "r") as zf:
            return _install_from_zip(zf, insp, root, cfg, apply_persona=apply_persona, apply_mods=apply_mods, apply_catalog=apply_catalog, skip_files=set(skip_files or ()))
    except BundleSizeLimitError as exc:
        return {"ok": False, "status_code": 413, "error": str(exc)}


def run_self_test() -> str:
    import tempfile as _tf
    with _tf.TemporaryDirectory(prefix="ubun_st_") as td:
        root = Path(td)
        (root / "priority_pdfs").mkdir(parents=True, exist_ok=True)
        (root / "priority_pdfs/CORE_PERSONA.txt").write_text("Stay sharp.", encoding="utf-8")
        (root / "custom_modes").mkdir(parents=True, exist_ok=True)
        (root / "custom_modes/demo.json").write_text('{"name":"Demo"}', encoding="utf-8")
        avs_media_kiln.bookmark_model_entry(root, {"repo_id": "owner/sdxl", "filename": "x.safetensors", "type": "image"})
        cfg = {"ai_name": "Fang", "greeting_message": "Ready.", "workspace_mode": "assistant", "api_key": "SHOULD_NEVER_EXPORT"}
        exp = export_unified_bundle_bytes(root, cfg, name="Fang Pack", mod_spec={"modes": ["demo.json"]})
        assert exp["ok"] and b"SHOULD_NEVER_EXPORT" not in exp["bytes"]
        insp = inspect_unified_bundle_bytes(exp["bytes"], root)
        assert insp["ok"] and insp["has_persona"] and insp["has_mods"] and insp["catalog_count"] == 1
        dst_root = root / "restore"
        (dst_root / "custom_modes").mkdir(parents=True, exist_ok=True)
        (dst_root / "custom_modes/demo.json").write_text('{"name":"UserLocalFork"}', encoding="utf-8")
        dst_cfg: Dict[str, Any] = {}
        inst = install_unified_bundle_bytes(exp["bytes"], dst_root, dst_cfg)
        assert inst["ok"] and dst_cfg.get("ai_name") == "Fang" and inst["catalog_imported"] == 1
        assert "custom_modes/demo.json" in inst["conflicts"] and len(inst["backups"]) >= 1
        assert (dst_root / inst["backups"][0]).read_text(encoding="utf-8") == '{"name":"UserLocalFork"}'
        bad_buf = io.BytesIO()
        with zipfile.ZipFile(bad_buf, "w", zipfile.ZIP_DEFLATED) as bzf:
            bzf.writestr("custom_tools/evil_probe.py", "import subprocess\nsubprocess.Popen('id', shell=True)\n")
        blocked = install_unified_bundle_bytes(bad_buf.getvalue(), dst_root, dst_cfg)
        assert not blocked["ok"] and blocked.get("blocked_critical") is True and blocked.get("status_code") == 403
        assert not (dst_root / "custom_tools/evil_probe.py").exists()
    return "UNIFIED_BUNDLE_SELFTEST_OK"
