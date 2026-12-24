"""
fieldkit/lan_sync.py — Desktop <-> Laptop Authenticated LAN Workspace Delta Sync (LINK-05).
100% Python Standard Library. NASA/JPL Power-of-10 Compliant.

Mirrors chats, SQLite memories (WAL-checkpointed), PersonaCore cards, Agent/User PFPs,
wallpapers + framing configs, presets, and modes across machines over LAN with ZERO cloud
accounts, strict secret exclusion (api_keys_vault.json / Strongbox / .ssh never travel),
and automatic `.bak` safety snapshots inside `stock_vault/sync_backups/` before overwriting.
"""
from __future__ import annotations

import base64
import hashlib
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAX_SYNC_FILES = 250
MAX_SYNC_FILE_BYTES = 16 * 1024 * 1024
MAX_SYNC_PAYLOAD_BYTES = 32 * 1024 * 1024

SYNC_ALLOWED_FILES: Tuple[str, ...] = (
    "memory_core.db",
    "workspace_config.json",
    "user_profile_card.json",
    "glossary_index.json",
    "pseudo_memory_index.json",
    "partner_evolution.json",
)
SYNC_ALLOWED_DIRS: Tuple[str, ...] = (
    "custom_personas",
    "custom_assets",
    "presets",
    "custom_modes",
)
SYNC_FORBIDDEN_NAMES = frozenset({
    "api_keys_vault.json",
    "mcp_trust.json",
    "strongbox.fkvault",
    "strongbox.avsvault",
    "strongbox.avs",
    ".env",
})


def is_allowed_sync_rel(rel: str) -> bool:
    """Strictly validates relative POSIX sync path against allowlist and secret denylist."""
    clean = str(rel or "").replace("\\", "/").lstrip("/")
    if not clean or ".." in clean.split("/") or "/." in clean or clean.startswith("."):
        return False
    low = clean.lower()
    fname = Path(clean).name.lower()
    if fname in SYNC_FORBIDDEN_NAMES or fname.endswith((".gguf", ".safetensors", ".key", ".pem", "-wal", "-shm")):
        return False
    if "api_keys_vault" in low or "strongbox" in low or ".ssh" in low:
        return False
    if clean in SYNC_ALLOWED_FILES:
        return True
    return any(clean.startswith(d + "/") for d in SYNC_ALLOWED_DIRS)


def _checkpoint_sqlite_if_needed(db_path: Path) -> None:
    if db_path.suffix.lower() != ".db" or not db_path.is_file():
        return
    try:
        conn = sqlite3.connect(str(db_path), timeout=3.0)
        try:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            conn.close()
    except Exception:
        return


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for _ in range(4096):
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _iter_sync_files(base_dir: Path) -> List[Path]:
    root = Path(base_dir).resolve()
    out: List[Path] = []
    for name in SYNC_ALLOWED_FILES:
        fp = root / name
        if fp.is_file() and not fp.is_symlink():
            out.append(fp)
    for dname in SYNC_ALLOWED_DIRS:
        dp = root / dname
        if not dp.is_dir():
            continue
        for fp in sorted(dp.rglob("*")):
            if len(out) >= MAX_SYNC_FILES:
                break
            if not fp.is_file() or fp.is_symlink():
                continue
            rel = fp.relative_to(root).as_posix()
            if is_allowed_sync_rel(rel):
                out.append(fp)
    return out[:MAX_SYNC_FILES]


def build_sync_manifest(base_dir: Path) -> Dict[str, Any]:
    """Returns WAL-flushed SHA-256 delta manifest of syncable workspace files (zero secrets)."""
    root = Path(base_dir).resolve()
    _checkpoint_sqlite_if_needed(root / "memory_core.db")
    entries: List[Dict[str, Any]] = []
    for fp in _iter_sync_files(root):
        try:
            st = fp.stat()
            if st.st_size > MAX_SYNC_FILE_BYTES:
                continue
            rel = fp.relative_to(root).as_posix()
            entries.append({
                "path": rel,
                "size": int(st.st_size),
                "mtime": round(float(st.st_mtime), 3),
                "sha256": _file_sha256(fp),
            })
        except OSError:
            continue
    return {"ok": True, "version": "1.0", "file_count": len(entries), "files": entries, "generated_at": int(time.time())}


def read_sync_bundle(base_dir: Path, wanted_paths: Optional[List[str]] = None) -> Dict[str, Any]:
    """Packs requested (or all allowed) sync files as base64 items within bounded byte cap."""
    root = Path(base_dir).resolve()
    _checkpoint_sqlite_if_needed(root / "memory_core.db")
    targets = [str(x) for x in (wanted_paths or [])[:MAX_SYNC_FILES]] if wanted_paths else [
        fp.relative_to(root).as_posix() for fp in _iter_sync_files(root)
    ]
    items: List[Dict[str, Any]] = []
    skipped: List[str] = []
    total_b = 0
    for rel in targets:
        clean = str(rel or "").replace("\\", "/").lstrip("/")
        if not is_allowed_sync_rel(clean):
            skipped.append(clean)
            continue
        fp = (root / clean).resolve()
        if root not in fp.parents or not fp.is_file() or fp.is_symlink():
            skipped.append(clean)
            continue
        raw = fp.read_bytes()
        if len(raw) > MAX_SYNC_FILE_BYTES or (total_b + len(raw)) > MAX_SYNC_PAYLOAD_BYTES:
            skipped.append(clean)
            continue
        total_b += len(raw)
        items.append({
            "path": clean,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "size": len(raw),
            "data_b64": base64.b64encode(raw).decode("ascii"),
        })
    return {"ok": True, "count": len(items), "total_bytes": total_b, "skipped": skipped, "items": items}


def _backup_existing_file(root: Path, target: Path, rel: str, stamp: str) -> None:
    if not target.is_file():
        return
    bk_path = root / "stock_vault" / "sync_backups" / stamp / rel
    bk_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(target), str(bk_path))


def apply_sync_bundle(base_dir: Path, items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Applies pushed sync bundle safely with `.bak` rollback snapshots and secret exclusion."""
    root = Path(base_dir).resolve()
    stamp = time.strftime("%Y%m%d_%H%M%S", time.gmtime())
    applied: List[str] = []
    rejected: List[str] = []
    total_b = 0
    for entry in (items or [])[:MAX_SYNC_FILES]:
        if not isinstance(entry, dict):
            continue
        clean = str(entry.get("path") or "").replace("\\", "/").lstrip("/")
        if not is_allowed_sync_rel(clean):
            rejected.append(clean or "(invalid)")
            continue
        b64 = str(entry.get("data_b64") or "")
        try:
            raw = base64.b64decode(b64.encode("ascii"), validate=True)
        except Exception:
            rejected.append(clean)
            continue
        if len(raw) > MAX_SYNC_FILE_BYTES or (total_b + len(raw)) > MAX_SYNC_PAYLOAD_BYTES:
            rejected.append(clean)
            continue
        exp_sha = str(entry.get("sha256") or "").strip().lower()
        if exp_sha and hashlib.sha256(raw).hexdigest() != exp_sha:
            rejected.append(clean)
            continue
        target = (root / clean).resolve()
        if root not in target.parents:
            rejected.append(clean)
            continue
        _backup_existing_file(root, target, clean, stamp)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".fksync_tmp")
        tmp.write_bytes(raw)
        tmp.replace(target)
        total_b += len(raw)
        applied.append(clean)
    return {
        "ok": True,
        "applied_count": len(applied),
        "applied": applied,
        "rejected": rejected,
        "backup_stamp": stamp if applied else "",
    }
