"""
fieldkit/file_undo.py — Atomic Pre-Write Snapshot & Unified-Diff Rollback Journal (v11.1.0).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import difflib
import json
import os
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

UNDO_DIR_REL = Path("temp_cache") / "file_undo"
MAX_UNDO_ENTRIES = 40
MAX_SNAPSHOT_BYTES = 2 * 1024 * 1024


def _undo_dir(base_dir: Path) -> Path:
    d = (Path(base_dir).resolve() / UNDO_DIR_REL).resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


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


def _load_index(udir: Path) -> List[Dict[str, Any]]:
    idx_p = udir / "index.json"
    if not idx_p.is_file():
        return []
    try:
        raw = json.loads(idx_p.read_text(encoding="utf-8"))
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def _save_index(udir: Path, entries: List[Dict[str, Any]]) -> None:
    trimmed = entries[-MAX_UNDO_ENTRIES:]
    _atomic_write_bytes(udir / "index.json", (json.dumps(trimmed, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def record_file_change(
    base_dir: Path,
    target_path: Path,
    new_bytes: bytes,
    *,
    source: str = "artifact",
    note: str = "",
) -> Dict[str, Any]:
    """Snapshots prior file bytes (or marks created) and records a unified diff entry before atomic write."""
    root = Path(base_dir).resolve()
    tgt = Path(target_path).resolve()
    if root not in tgt.parents:
        return {"ok": False, "error": "Blocked path outside workspace root."}
    if len(new_bytes) > MAX_SNAPSHOT_BYTES:
        return {"ok": False, "error": "Payload exceeds 2 MB artifact safety limit."}

    udir = _undo_dir(root)
    rel = tgt.relative_to(root).as_posix()
    existed = tgt.is_file()
    old_bytes = tgt.read_bytes() if existed else b""

    entry_id = f"undo_{time.strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(3)}"
    snap_name = f"{entry_id}.bak"
    if existed:
        _atomic_write_bytes(udir / snap_name, old_bytes)

    old_lines = old_bytes.decode("utf-8", errors="replace").splitlines()
    new_lines = new_bytes.decode("utf-8", errors="replace").splitlines()
    diff_lines = list(difflib.unified_diff(old_lines, new_lines, fromfile=f"a/{rel}", tofile=f"b/{rel}", lineterm=""))
    diff_preview = "\n".join(diff_lines[:120])

    _atomic_write_bytes(tgt, new_bytes)

    entry = {
        "id": entry_id,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "rel_path": rel,
        "action": "modified" if existed else "created",
        "existed_before": existed,
        "snapshot_file": snap_name if existed else "",
        "source": str(source or "artifact")[:40],
        "note": str(note or "")[:120],
        "bytes_before": len(old_bytes),
        "bytes_after": len(new_bytes),
        "diff": diff_preview,
        "rolled_back": False,
    }
    entries = _load_index(udir)
    entries.append(entry)
    _save_index(udir, entries)
    return {"ok": True, "entry": entry, "rel_path": rel}


def list_timeline(base_dir: Path, limit: int = 25) -> List[Dict[str, Any]]:
    udir = _undo_dir(base_dir)
    entries = _load_index(udir)
    lim = max(1, min(MAX_UNDO_ENTRIES, int(limit or 25)))
    return list(reversed(entries[-lim:]))


def rollback_entry(base_dir: Path, entry_id: str) -> Dict[str, Any]:
    """Atomically restores a file to its exact pre-change bytes (or deletes it if newly created)."""
    root = Path(base_dir).resolve()
    udir = _undo_dir(root)
    entries = _load_index(udir)
    target_entry: Optional[Dict[str, Any]] = None
    for item in entries:
        if item.get("id") == entry_id:
            target_entry = item
            break
    if target_entry is None:
        return {"ok": False, "error": f"Undo entry '{entry_id}' not found."}

    rel = str(target_entry.get("rel_path") or "").lstrip("/")
    dest = (root / rel).resolve()
    if root not in dest.parents:
        return {"ok": False, "error": "Invalid rollback destination."}

    if target_entry.get("existed_before"):
        snap_p = (udir / Path(str(target_entry.get("snapshot_file") or "")).name).resolve()
        if udir not in snap_p.parents or not snap_p.is_file():
            return {"ok": False, "error": "Snapshot file missing on disk."}
        _atomic_write_bytes(dest, snap_p.read_bytes())
        msg = f"Restored {rel} to prior snapshot ({target_entry.get('bytes_before', 0)} bytes)."
    else:
        dest.unlink(missing_ok=True)
        msg = f"Removed newly created file {rel}."

    target_entry["rolled_back"] = True
    _save_index(udir, entries)
    return {"ok": True, "rel_path": rel, "message": msg, "entry_id": entry_id}


def run_self_test() -> str:
    import tempfile as _tf
    with _tf.TemporaryDirectory(prefix="file_undo_st_") as td:
        root = Path(td)
        fp = root / "vault_files" / "demo.html"
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text("<h1>Original</h1>", encoding="utf-8")
        r1 = record_file_change(root, fp, b"<h1>Updated</h1>", source="selftest")
        assert r1["ok"] and fp.read_text(encoding="utf-8") == "<h1>Updated</h1>"
        assert "-<h1>Original</h1>" in r1["entry"]["diff"] and "+<h1>Updated</h1>" in r1["entry"]["diff"]
        tl = list_timeline(root, limit=10)
        assert len(tl) == 1 and tl[0]["id"] == r1["entry"]["id"]
        rb = rollback_entry(root, r1["entry"]["id"])
        assert rb["ok"] and fp.read_text(encoding="utf-8") == "<h1>Original</h1>"
    return "FILE_UNDO_SELFTEST_OK"
