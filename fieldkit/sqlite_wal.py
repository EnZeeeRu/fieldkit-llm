"""
fieldkit/sqlite_wal.py — SQLite WAL Hardening, Version Guard & Reader-Gap Checkpointing (AVS-856-01).

Guarantees:
1. Startup SQLite version audit against the March 2026 multi-connection WAL-Reset race:
   - Requires >= 3.51.3 (excluding withdrawn 3.52.0), or patched backports 3.44.6+ / 3.50.7+.
   - Emits a hard warning and structured health report on older/unpatched system runtimes.
2. Every connection configures PRAGMA busy_timeout=5000, PRAGMA journal_mode=WAL,
   PRAGMA synchronous=NORMAL, and PRAGMA journal_size_limit=67108864 (64 MB cap).
3. Deterministic handle closure: `_ManagedWALConnection.__exit__` commits/rolls back AND
   closes the connection immediately, eliminating leaked WAL read marks and Windows [WinError 32].
4. Explicit reader-gap `PRAGMA wal_checkpoint(TRUNCATE)` barrier for idle sleep, Strongbox
   sealing, and graceful shutdown so `-wal` never grows unbounded.
"""
from __future__ import annotations

import os
import random
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

DEFAULT_BUSY_TIMEOUT_MS = 5000
DEFAULT_JOURNAL_SIZE_LIMIT_BYTES = 64 * 1024 * 1024  # 67,108,864 bytes (64 MB)
MIN_SAFE_SQLITE_VERSION = (3, 51, 3)
WITHDRAWN_SQLITE_VERSIONS = {(3, 52, 0)}

_GATES_LOCK = threading.Lock()
_DB_GATES: Dict[str, "_WALGate"] = {}
_STARTUP_WARNED_LOCK = threading.Lock()
_STARTUP_WARNED_VERSIONS: set = set()


def parse_sqlite_version(version_str: Optional[str] = None) -> Tuple[int, int, int]:
    raw = str(version_str if version_str is not None else sqlite3.sqlite_version).strip()
    nums = [int(p) for p in re.findall(r"\d+", raw)[:3]]
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def check_sqlite_wal_version(version_str: Optional[str] = None) -> Dict[str, Any]:
    """
    Audits the active SQLite runtime against the March 2026 WAL-Reset multi-connection race.
    Safe targets:
      - >= 3.51.3 (excluding withdrawn 3.52.0)
      - Backport branches: 3.44.x >= 3.44.6, 3.50.x >= 3.50.7
    """
    raw = str(version_str if version_str is not None else sqlite3.sqlite_version).strip()
    ver = parse_sqlite_version(raw)
    major, minor, patch = ver

    safe = False
    status = "wal_reset_unpatched"
    warning = ""

    if ver in WITHDRAWN_SQLITE_VERSIONS:
        safe = False
        status = "withdrawn_unsafe"
        warning = (
            f"SQLite {raw} is a withdrawn release with known WAL/regression defects. "
            "Upgrade Python/SQLite runtime to >= 3.52.1 (or >= 3.51.3)."
        )
    elif ver >= MIN_SAFE_SQLITE_VERSION:
        safe = True
        status = "ok"
    elif (major, minor) == (3, 50) and patch >= 7:
        safe = True
        status = "ok_backport"
    elif (major, minor) == (3, 44) and patch >= 6:
        safe = True
        status = "ok_backport"
    else:
        safe = False
        status = "wal_reset_unpatched"
        warning = (
            f"Active SQLite runtime is {raw} (< 3.51.3 and not patched backport 3.44.6+ / 3.50.7+). "
            "Older SQLite builds are exposed to the March 2026 multi-connection WAL-Reset race; "
            "AVS WAL guardrails (busy_timeout=5000ms, 64 MB journal cap, explicit reader-gap TRUNCATE) "
            "are active, but upgrading the Python/.venv SQLite DLL to >= 3.51.3 is strongly recommended."
        )

    return {
        "sqlite_version": raw,
        "parsed": list(ver),
        "safe": safe,
        "status": status,
        "warning": warning,
        "busy_timeout_ms": DEFAULT_BUSY_TIMEOUT_MS,
        "journal_size_limit_bytes": DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
    }


def emit_startup_sqlite_warning(
    version_str: Optional[str] = None,
    log_fn: Callable[[str], None] = print,
    audit_fn: Optional[Callable[..., Any]] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """Runs the startup SQLite version audit and logs a hard warning once per runtime version."""
    info = check_sqlite_wal_version(version_str)
    if not info["safe"]:
        ver_key = info["sqlite_version"]
        should_emit = force
        if not should_emit:
            with _STARTUP_WARNED_LOCK:
                if ver_key not in _STARTUP_WARNED_VERSIONS:
                    _STARTUP_WARNED_VERSIONS.add(ver_key)
                    should_emit = True
        if should_emit:
            msg = f"[SQLITE WAL WARNING] {info['warning']}"
            try:
                log_fn(msg)
            except Exception:
                pass
            if callable(audit_fn):
                try:
                    audit_fn(
                        "sqlite_wal_guard",
                        info["warning"],
                        code="ERR-16",
                        title=f"SQLite {ver_key} WAL-Reset Advisory",
                        fix="Upgrade Python/.venv SQLite library to >= 3.51.3 (or 3.44.6+ / 3.50.7+).",
                    )
                except Exception:
                    pass
    return info


class _WALGate:
    """
    Coordinates active SQLite connections per database path so `wal_checkpoint(TRUNCATE)`
    executes inside an explicit reader/writer gap without deadlocking re-entrant threads.
    """

    def __init__(self, norm_path: str) -> None:
        self.norm_path = norm_path
        self.cond = threading.Condition(threading.Lock())
        self.active_handles = 0
        self.checkpoint_waiting = False
        self.checkpoint_owner_tid: Optional[int] = None
        self.wal_initialized = False
        self._tls = threading.local()
        self.last_checkpoint: Dict[str, Any] = {}

    def _thread_depth(self) -> int:
        return int(getattr(self._tls, "depth", 0))

    def _set_thread_depth(self, value: int) -> None:
        self._tls.depth = max(0, int(value))

    def acquire_connection_slot(self, wait_timeout: float = 5.0) -> None:
        tid = threading.get_ident()
        deadline = time.monotonic() + max(0.1, float(wait_timeout))
        with self.cond:
            # Allow re-entrant opens on the same thread (or the checkpoint owner) to avoid self-deadlock
            while self.checkpoint_waiting and self._thread_depth() == 0 and self.checkpoint_owner_tid != tid:
                rem = deadline - time.monotonic()
                if rem <= 0:
                    break
                self.cond.wait(timeout=min(0.05, rem))
            self.active_handles += 1
            self._set_thread_depth(self._thread_depth() + 1)

    def release_connection_slot(self) -> None:
        with self.cond:
            if self.active_handles > 0:
                self.active_handles -= 1
            self._set_thread_depth(self._thread_depth() - 1)
            if self.active_handles == 0:
                self.cond.notify_all()


def _get_gate(db_path: Path | str) -> _WALGate:
    key = os.path.abspath(str(db_path))
    with _GATES_LOCK:
        gate = _DB_GATES.get(key)
        if gate is None:
            gate = _WALGate(key)
            _DB_GATES[key] = gate
        return gate


class _ManagedWALConnection(sqlite3.Connection):
    """
    `sqlite3.Connection` subclass that commits/rolls back AND deterministically closes
    its OS file descriptor on context-manager exit (`with open_wal_connection(...) as conn:`),
    preventing leaked WAL read snapshots and Windows file-lock buildup.
    """

    _wal_gate: Optional[_WALGate] = None
    _wal_closed: bool = False

    def close(self) -> None:
        already_closed = getattr(self, "_wal_closed", False)
        self._wal_closed = True
        try:
            super().close()
        finally:
            if not already_closed:
                gate = getattr(self, "_wal_gate", None)
                if gate is not None:
                    gate.release_connection_slot()

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            return super().__exit__(exc_type, exc_val, exc_tb)
        finally:
            self.close()

    def __del__(self):
        # Safety net if a caller opened a connection without `with` or explicit `.close()`
        try:
            if not getattr(self, "_wal_closed", False):
                self.close()
        except Exception:
            pass


def _exec_pragma_with_retry(conn: sqlite3.Connection, sql: str, max_attempts: int = 8) -> Any:
    last_exc: Optional[BaseException] = None
    for attempt in range(max_attempts):
        try:
            return conn.execute(sql).fetchone()
        except sqlite3.OperationalError as exc:
            msg = str(exc).lower()
            if ("locked" in msg or "busy" in msg) and attempt + 1 < max_attempts:
                last_exc = exc
                time.sleep(min(0.25, 0.01 * (2 ** attempt)) + random.uniform(0.0, 0.01))
                continue
            raise
    if last_exc is not None:
        raise last_exc
    return None


def open_wal_connection(
    db_path: Path | str,
    *,
    busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
    journal_size_limit_bytes: int = DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
    synchronous: str = "NORMAL",
    row_factory: Any = sqlite3.Row,
    check_same_thread: bool = False,
) -> _ManagedWALConnection:
    """
    Opens a hardened SQLite WAL connection with deterministic close-on-exit,
    5000ms busy timeout, 64 MB journal cap, and WAL-mode initialization.
    """
    path_str = str(db_path)
    gate = _get_gate(path_str)
    timeout_sec = max(1.0, float(busy_timeout_ms) / 1000.0)
    gate.acquire_connection_slot(wait_timeout=timeout_sec)

    conn: Optional[_ManagedWALConnection] = None
    try:
        conn = sqlite3.connect(
            path_str,
            timeout=timeout_sec,
            check_same_thread=check_same_thread,
            factory=_ManagedWALConnection,
        )
        conn._wal_gate = gate
        conn._wal_closed = False
        if row_factory is not None:
            conn.row_factory = row_factory

        # Set busy_timeout FIRST so any subsequent PRAGMA waits cleanly instead of failing fast.
        conn.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
        row = _exec_pragma_with_retry(conn, "PRAGMA journal_mode=WAL")
        if row and str(row[0]).lower() == "wal":
            gate.wal_initialized = True
        conn.execute(f"PRAGMA synchronous={synchronous}")
        conn.execute(f"PRAGMA journal_size_limit={int(journal_size_limit_bytes)}")
        return conn
    except Exception:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        else:
            gate.release_connection_slot()
        raise


def wal_checkpoint_truncate(
    db_path: Path | str,
    *,
    reason: str = "idle",
    wait_gap_sec: float = 2.0,
    busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
    journal_size_limit_bytes: int = DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
) -> Dict[str, Any]:
    """
    Drains active connections to establish an explicit reader gap, then executes
    `PRAGMA wal_checkpoint(TRUNCATE)` so the `-wal` file shrinks cleanly to 0 bytes.
    """
    path_p = Path(db_path)
    if not path_p.exists():
        return {"ok": True, "skipped": True, "reason": "db_missing", "wal_bytes_after": 0}

    gate = _get_gate(path_p)
    tid = threading.get_ident()
    reader_gap_clean = False
    deadline = time.monotonic() + max(0.05, float(wait_gap_sec))

    with gate.cond:
        # Wait if another checkpoint is already in flight
        while gate.checkpoint_waiting and gate.checkpoint_owner_tid != tid:
            rem = deadline - time.monotonic()
            if rem <= 0:
                break
            gate.cond.wait(timeout=min(0.05, rem))
        gate.checkpoint_waiting = True
        gate.checkpoint_owner_tid = tid
        while gate.active_handles > gate._thread_depth():
            rem = deadline - time.monotonic()
            if rem <= 0:
                break
            gate.cond.wait(timeout=min(0.05, rem))
        reader_gap_clean = (gate.active_handles == 0)

    busy, log_frames, ckpt_frames = -1, -1, -1
    err_str = ""
    try:
        conn = sqlite3.connect(
            str(path_p),
            timeout=max(1.0, float(busy_timeout_ms) / 1000.0),
            check_same_thread=False,
        )
        try:
            conn.execute(f"PRAGMA busy_timeout={int(busy_timeout_ms)}")
            conn.execute(f"PRAGMA journal_size_limit={int(journal_size_limit_bytes)}")
            row = _exec_pragma_with_retry(conn, "PRAGMA wal_checkpoint(TRUNCATE)")
            if row and len(row) >= 3:
                busy, log_frames, ckpt_frames = int(row[0]), int(row[1]), int(row[2])
        finally:
            conn.close()
    except Exception as exc:
        err_str = f"{type(exc).__name__}: {exc}"
    finally:
        with gate.cond:
            if gate.checkpoint_owner_tid == tid:
                gate.checkpoint_waiting = False
                gate.checkpoint_owner_tid = None
                gate.cond.notify_all()

    wal_p = Path(f"{path_p}-wal")
    wal_bytes_after = wal_p.stat().st_size if wal_p.exists() else 0
    result = {
        "ok": not bool(err_str),
        "reason": reason,
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reader_gap_clean": reader_gap_clean,
        "busy": busy,
        "log_frames": log_frames,
        "checkpointed_frames": ckpt_frames,
        "wal_bytes_after": wal_bytes_after,
        "error": err_str,
    }
    gate.last_checkpoint = result
    return result


def wal_checkpoint_passive(
    db_path: Path | str,
    *,
    reason: str = "compaction",
    busy_timeout_ms: int = DEFAULT_BUSY_TIMEOUT_MS,
    journal_size_limit_bytes: int = DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
) -> Dict[str, Any]:
    """Non-blocking PASSIVE checkpoint; escalates to reader-gap TRUNCATE if `-wal` exceeds 32 MB."""
    path_p = Path(db_path)
    if not path_p.exists():
        return {"ok": True, "skipped": True, "wal_bytes_after": 0}
    wal_p = Path(f"{path_p}-wal")
    if wal_p.exists() and wal_p.stat().st_size > (journal_size_limit_bytes // 2):
        return wal_checkpoint_truncate(
            path_p,
            reason=f"{reason}_wal_cap_guard",
            busy_timeout_ms=busy_timeout_ms,
            journal_size_limit_bytes=journal_size_limit_bytes,
        )
    try:
        with open_wal_connection(
            path_p,
            busy_timeout_ms=busy_timeout_ms,
            journal_size_limit_bytes=journal_size_limit_bytes,
        ) as conn:
            row = _exec_pragma_with_retry(conn, "PRAGMA wal_checkpoint(PASSIVE)")
            busy, log_frames, ckpt_frames = (int(row[0]), int(row[1]), int(row[2])) if (row and len(row) >= 3) else (-1, -1, -1)
        wal_after = wal_p.stat().st_size if wal_p.exists() else 0
        return {
            "ok": True,
            "reason": reason,
            "mode": "PASSIVE",
            "busy": busy,
            "log_frames": log_frames,
            "checkpointed_frames": ckpt_frames,
            "wal_bytes_after": wal_after,
        }
    except Exception as exc:
        return {"ok": False, "reason": reason, "mode": "PASSIVE", "error": f"{type(exc).__name__}: {exc}"}


def get_wal_health(db_path: Path | str) -> Dict[str, Any]:
    """Returns live SQLite WAL version & file-size telemetry for /status and diagnostics."""
    path_p = Path(db_path)
    wal_p = Path(f"{path_p}-wal")
    shm_p = Path(f"{path_p}-shm")
    gate = _get_gate(path_p)
    ver_info = check_sqlite_wal_version()
    return {
        **ver_info,
        "db_bytes": path_p.stat().st_size if path_p.exists() else 0,
        "wal_bytes": wal_p.stat().st_size if wal_p.exists() else 0,
        "shm_bytes": shm_p.stat().st_size if shm_p.exists() else 0,
        "wal_under_limit": (wal_p.stat().st_size if wal_p.exists() else 0) <= DEFAULT_JOURNAL_SIZE_LIMIT_BYTES,
        "active_connections": gate.active_handles,
        "last_checkpoint": gate.last_checkpoint,
    }


def run_wal_torture_test(
    db_path: Path | str,
    *,
    duration_sec: float = 5.0,
    num_writers: int = 10,
    num_readers: int = 20,
    checkpoint_interval_sec: float = 5.0,
    payload_bytes: int = 1024,
) -> Dict[str, Any]:
    """
    Runs a concurrent multi-writer / multi-reader WAL contention torture test with
    periodic explicit reader-gap TRUNCATE checkpoints.
    """
    path_p = Path(db_path)
    with open_wal_connection(path_p) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS _wal_torture_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                worker_id INTEGER,
                seq INTEGER,
                payload TEXT,
                created_at REAL
            )"""
        )

    stop_ev = threading.Event()
    stats_lock = threading.Lock()
    stats: Dict[str, Any] = {
        "writes_ok": 0,
        "reads_ok": 0,
        "checkpoints": 0,
        "peak_wal_bytes": 0,
        "errors": [],
    }
    blob = "X" * max(64, int(payload_bytes))
    wal_p = Path(f"{path_p}-wal")

    def _record_wal_size() -> None:
        if wal_p.exists():
            try:
                sz = wal_p.stat().st_size
                with stats_lock:
                    if sz > stats["peak_wal_bytes"]:
                        stats["peak_wal_bytes"] = sz
            except OSError:
                pass

    def _writer(wid: int) -> None:
        seq = 0
        while not stop_ev.is_set():
            try:
                with open_wal_connection(path_p) as conn:
                    conn.execute(
                        "INSERT INTO _wal_torture_log (worker_id, seq, payload, created_at) VALUES (?, ?, ?, ?)",
                        (wid, seq, blob, time.time()),
                    )
                seq += 1
                with stats_lock:
                    stats["writes_ok"] += 1
                if seq % 25 == 0:
                    _record_wal_size()
            except Exception as exc:
                with stats_lock:
                    if len(stats["errors"]) < 25:
                        stats["errors"].append(f"W{wid}:{type(exc).__name__}:{exc}")

    def _reader(rid: int) -> None:
        n = 0
        while not stop_ev.is_set():
            try:
                with open_wal_connection(path_p) as conn:
                    conn.execute("SELECT COUNT(*), MAX(id) FROM _wal_torture_log").fetchone()
                n += 1
                with stats_lock:
                    stats["reads_ok"] += 1
                if n % 50 == 0:
                    _record_wal_size()
            except Exception as exc:
                with stats_lock:
                    if len(stats["errors"]) < 25:
                        stats["errors"].append(f"R{rid}:{type(exc).__name__}:{exc}")

    def _checkpointer() -> None:
        while not stop_ev.wait(timeout=max(0.5, float(checkpoint_interval_sec))):
            _record_wal_size()
            res = wal_checkpoint_truncate(path_p, reason="torture_periodic", wait_gap_sec=2.0)
            with stats_lock:
                stats["checkpoints"] += 1
                if not res.get("ok") and len(stats["errors"]) < 25:
                    stats["errors"].append(f"CKPT:{res.get('error')}")
            _record_wal_size()

    t0 = time.monotonic()
    threads = (
        [threading.Thread(target=_writer, args=(i,), daemon=True) for i in range(num_writers)]
        + [threading.Thread(target=_reader, args=(i,), daemon=True) for i in range(num_readers)]
        + [threading.Thread(target=_checkpointer, daemon=True)]
    )
    for t in threads:
        t.start()
    time.sleep(max(0.5, float(duration_sec)))
    stop_ev.set()
    for t in threads:
        t.join(timeout=15.0)

    _record_wal_size()
    final_ckpt = wal_checkpoint_truncate(path_p, reason="torture_final", wait_gap_sec=3.0)
    final_wal_bytes = wal_p.stat().st_size if wal_p.exists() else 0
    gate = _get_gate(path_p)
    elapsed = round(time.monotonic() - t0, 2)

    ok = (
        len(stats["errors"]) == 0
        and stats["writes_ok"] > 0
        and stats["reads_ok"] > 0
        and stats["peak_wal_bytes"] <= DEFAULT_JOURNAL_SIZE_LIMIT_BYTES
        and final_wal_bytes <= DEFAULT_JOURNAL_SIZE_LIMIT_BYTES
        and gate.active_handles == 0
        and final_ckpt.get("ok") is True
    )
    return {
        "ok": ok,
        "elapsed_sec": elapsed,
        "writers": num_writers,
        "readers": num_readers,
        "writes_ok": stats["writes_ok"],
        "reads_ok": stats["reads_ok"],
        "checkpoints": stats["checkpoints"],
        "peak_wal_bytes": stats["peak_wal_bytes"],
        "final_wal_bytes": final_wal_bytes,
        "active_connections_after": gate.active_handles,
        "final_checkpoint": final_ckpt,
        "error_count": len(stats["errors"]),
        "errors": stats["errors"],
    }
