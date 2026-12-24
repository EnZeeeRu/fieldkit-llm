"""
fieldkit/job_queue.py — Crash-Resilient SQLite Background Job Queue (AVS-900-05).

100% Python Standard Library (backed by fieldkit.sqlite_wal, fieldkit.workspace_rag, fieldkit.vt_cache, fieldkit.sandbox_lab, fieldkit.error_hub).

Guarantees:
  1. Durable SQLite WAL Job Store (`stock_vault/job_queue.db`):
     - Persists every long-running job (`rag_index`, `vt_batch_scan`, `sandbox_audit`) with
       atomic per-item checkpointing (`checkpoint_json`, `completed_items`, `last_completed_index`).
  2. Crash-Resilient Resume (`recover_interrupted_jobs()`):
     - If AVS is force-killed (`SIGKILL` / power loss) mid-job, any `running` job whose owner PID
       is dead (or lease expired) automatically resets to `queued` on next boot while preserving its
       exact checkpoint.
     - Resuming skips all already-checkpointed chunks/items and writes remaining chunks idempotently
       (`INSERT OR IGNORE` / `ON CONFLICT DO UPDATE` by deterministic `(workspace_id, doc_name, chunk_index)`),
       guaranteeing ZERO duplicate embeddings/chunks and zero corrupted state.
  3. Built-In Job Types:
     - `rag_index`     : Chunk-by-chunk checkpointed ingestion into `WorkspaceRAGManager` (survives mid-index kill!)
     - `vt_batch_scan` : Checkpointed batch SHA-256 VirusTotal cache/queue scan across workspace scripts
     - `sandbox_audit` : Checkpointed batch Static Shield + Contained Detonation audit across scripts

CLI Self-Test (incl. real OS SIGKILL mid-index recovery): `python -m fieldkit.job_queue selftest`
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from fieldkit import error_hub, sandbox_lab, script_shield, sqlite_wal, vt_cache, workspace_rag

JOB_QUEUE_DB_REL = Path("stock_vault") / "job_queue.db"
VALID_JOB_TYPES = frozenset({"rag_index", "vt_batch_scan", "sandbox_audit", "file_host_upload", "file_host_download"})


def _is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    # Guard against Linux zombies
    stat_p = Path(f"/proc/{pid}/stat")
    if stat_p.exists():
        try:
            txt = stat_p.read_text(encoding="utf-8", errors="ignore")
            rp = txt.rfind(")")
            if rp != -1 and txt[rp + 2:rp + 3] == "Z":
                return False
        except Exception:
            pass
    return True


class BackgroundJobEngine:
    """
    Crash-resilient SQLite-backed background job engine with deterministic per-item checkpointing,
    stale-PID lease recovery, and idempotent resume for RAG indexing, VT batch scans, and sandbox audits.
    """

    def __init__(
        self,
        base_dir: Path,
        *,
        rag_manager: Optional[workspace_rag.WorkspaceRAGManager] = None,
        vt_api_key_provider: Optional[Callable[[], str]] = None,
        offline_mode_provider: Optional[Callable[[], bool]] = None,
        audit_error_fn: Optional[Callable[..., Any]] = None,
        file_hosts_manager: Optional[Any] = None,
    ) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.db_path = self.base_dir / JOB_QUEUE_DB_REL
        self.rag_manager = rag_manager or workspace_rag.WorkspaceRAGManager(self.base_dir)
        self._vt_key_provider = vt_api_key_provider
        self._offline_provider = offline_mode_provider
        self._audit_error_fn = audit_error_fn
        self._file_hosts_manager = file_hosts_manager
        self._lock = threading.RLock()
        self._cancel_flags: Dict[str, threading.Event] = {}
        self._init_db()

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS background_jobs (
                       job_id TEXT PRIMARY KEY,
                       job_type TEXT NOT NULL,
                       status TEXT NOT NULL DEFAULT 'queued',
                       payload_json TEXT NOT NULL DEFAULT '{}',
                       checkpoint_json TEXT NOT NULL DEFAULT '{}',
                       result_json TEXT NOT NULL DEFAULT '{}',
                       total_items INTEGER NOT NULL DEFAULT 0,
                       completed_items INTEGER NOT NULL DEFAULT 0,
                       attempts INTEGER NOT NULL DEFAULT 0,
                       resumed_count INTEGER NOT NULL DEFAULT 0,
                       worker_pid INTEGER NOT NULL DEFAULT 0,
                       error TEXT NOT NULL DEFAULT '',
                       created_at REAL NOT NULL,
                       updated_at REAL NOT NULL,
                       heartbeat_at REAL NOT NULL DEFAULT 0
                   )"""
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_bg_jobs_status ON background_jobs(status, created_at)"
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS schedules (
                       schedule_id TEXT PRIMARY KEY,
                       name TEXT NOT NULL,
                       mode TEXT NOT NULL DEFAULT 'deterministic',
                       cron_expr TEXT NOT NULL DEFAULT '0 3 * * *',
                       action_json TEXT NOT NULL DEFAULT '{}',
                       enabled INTEGER NOT NULL DEFAULT 0,
                       silent_on_ok INTEGER NOT NULL DEFAULT 1,
                       last_run_at REAL NOT NULL DEFAULT 0,
                       last_status TEXT NOT NULL DEFAULT 'idle'
                   )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS step_ledger (
                       run_id TEXT NOT NULL,
                       step_index INTEGER NOT NULL,
                       step_name TEXT NOT NULL,
                       status TEXT NOT NULL DEFAULT 'pending',
                       output_json TEXT NOT NULL DEFAULT '{}',
                       updated_at REAL NOT NULL,
                       PRIMARY KEY (run_id, step_index)
                   )"""
            )

    def save_schedule(self, schedule_id: str, name: str, *, mode: str = "deterministic", cron_expr: str = "0 3 * * *",
                      action: Optional[Dict[str, Any]] = None, enabled: bool = False, silent_on_ok: bool = True) -> Dict[str, Any]:
        """Registers an opt-in local schedule (disabled by default, 0% idle CPU)."""
        sid = str(schedule_id or secrets.token_hex(4)).strip()[:64]
        eff_mode = "deterministic" if str(mode).lower() != "agent" else "agent"
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """INSERT INTO schedules(schedule_id, name, mode, cron_expr, action_json, enabled, silent_on_ok)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(schedule_id) DO UPDATE SET
                     name=excluded.name, mode=excluded.mode, cron_expr=excluded.cron_expr,
                     action_json=excluded.action_json, enabled=excluded.enabled, silent_on_ok=excluded.silent_on_ok""",
                (sid, str(name or sid)[:120], eff_mode, str(cron_expr or "0 3 * * *")[:64],
                 json.dumps(action or {}, ensure_ascii=False), 1 if enabled else 0, 1 if silent_on_ok else 0),
            )
        return {"ok": True, "schedule_id": sid, "mode": eff_mode, "enabled": bool(enabled)}

    def list_schedules(self) -> List[Dict[str, Any]]:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            rows = conn.execute("SELECT * FROM schedules ORDER BY schedule_id").fetchall()
        return [{**dict(r), "enabled": bool(r["enabled"]), "silent_on_ok": bool(r["silent_on_ok"])} for r in rows]

    def record_step(self, run_id: str, step_index: int, step_name: str, status: str, output: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Persists durable resumable progress for multi-step builds/jobs (ECO-04, CODE-01)."""
        rid = str(run_id or "").strip()[:80]
        if not rid:
            return {"ok": False, "error": "run_id required"}
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                """INSERT INTO step_ledger(run_id, step_index, step_name, status, output_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(run_id, step_index) DO UPDATE SET
                     step_name=excluded.step_name, status=excluded.status,
                     output_json=excluded.output_json, updated_at=excluded.updated_at""",
                (rid, int(step_index), str(step_name or "")[:120], str(status or "pending")[:24],
                 json.dumps(output or {}, ensure_ascii=False), time.time()),
            )
        return {"ok": True, "run_id": rid, "step_index": int(step_index), "status": str(status)}

    def get_run_steps(self, run_id: str) -> List[Dict[str, Any]]:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM step_ledger WHERE run_id=? ORDER BY step_index ASC",
                (str(run_id or "").strip(),),
            ).fetchall()
        return [dict(r) for r in rows]

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        d = dict(row)
        for jkey, out_key in (("payload_json", "payload"), ("checkpoint_json", "checkpoint"), ("result_json", "result")):
            try:
                d[out_key] = json.loads(d.pop(jkey) or "{}")
            except Exception:
                d[out_key] = {}
        tot = max(0, int(d.get("total_items") or 0))
        comp = max(0, int(d.get("completed_items") or 0))
        d["progress_pct"] = round((comp / tot) * 100.0, 1) if tot > 0 else (100.0 if d.get("status") == "completed" else 0.0)
        return d

    def enqueue_job(self, job_type: str, payload: Dict[str, Any], *, job_id: str = "") -> Dict[str, Any]:
        jtype = str(job_type or "").strip().lower()
        if jtype not in VALID_JOB_TYPES:
            return {"ok": False, "error": f"Unsupported job_type '{job_type}'. Valid: {sorted(VALID_JOB_TYPES)}"}
        jid = str(job_id or f"job_{jtype}_{secrets.token_hex(5)}").strip()
        now = time.time()
        clean_payload = dict(payload or {})
        with self._lock:
            with sqlite_wal.open_wal_connection(self.db_path) as conn:
                conn.execute(
                    """INSERT INTO background_jobs (
                           job_id, job_type, status, payload_json, checkpoint_json, result_json,
                           total_items, completed_items, attempts, resumed_count, worker_pid,
                           error, created_at, updated_at, heartbeat_at
                       ) VALUES (?, ?, 'queued', ?, '{}', '{}', 0, 0, 0, 0, 0, '', ?, ?, 0)""",
                    (jid, jtype, json.dumps(clean_payload, ensure_ascii=False), now, now),
                )
        return {"ok": True, "job_id": jid, "job_type": jtype, "status": "queued"}

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            row = conn.execute("SELECT * FROM background_jobs WHERE job_id = ?", (str(job_id),)).fetchone()
        return self._row_to_dict(row) if row else None

    def list_jobs(self, *, status: str = "", limit: int = 50) -> List[Dict[str, Any]]:
        lim = max(1, min(200, int(limit or 50)))
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM background_jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (str(status).strip().lower(), lim),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM background_jobs ORDER BY created_at DESC LIMIT ?",
                    (lim,),
                ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def summary(self) -> Dict[str, Any]:
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            counts = {
                str(r["status"]): int(r["cnt"])
                for r in conn.execute("SELECT status, COUNT(*) AS cnt FROM background_jobs GROUP BY status").fetchall()
            }
        return {
            "ok": True,
            "queued": counts.get("queued", 0),
            "running": counts.get("running", 0),
            "completed": counts.get("completed", 0),
            "failed": counts.get("failed", 0),
            "cancelled": counts.get("cancelled", 0),
            "total": sum(counts.values()),
        }

    def cancel_job(self, job_id: str) -> Dict[str, Any]:
        jid = str(job_id or "").strip()
        with self._lock:
            ev = self._cancel_flags.get(jid)
            if ev is not None:
                ev.set()
            with sqlite_wal.open_wal_connection(self.db_path) as conn:
                cur = conn.execute(
                    "UPDATE background_jobs SET status = 'cancelled', worker_pid = 0, updated_at = ? "
                    "WHERE job_id = ? AND status IN ('queued', 'running')",
                    (time.time(), jid),
                )
        return {"ok": cur.rowcount > 0, "job_id": jid, "cancelled": cur.rowcount > 0}

    def recover_interrupted_jobs(self, *, stale_heartbeat_sec: float = 30.0) -> Dict[str, Any]:
        """
        Detects any `running` jobs whose worker PID died (e.g. SIGKILL / crash) or whose heartbeat
        went stale, and resets them to `queued` while preserving their exact SQLite checkpoint state.
        """
        now = time.time()
        recovered_ids: List[str] = []
        with self._lock:
            with sqlite_wal.open_wal_connection(self.db_path) as conn:
                running_rows = conn.execute(
                    "SELECT job_id, worker_pid, heartbeat_at FROM background_jobs WHERE status = 'running'"
                ).fetchall()
                for r in running_rows:
                    jid = str(r["job_id"])
                    wpid = int(r["worker_pid"] or 0)
                    hb = float(r["heartbeat_at"] or 0.0)
                    dead_worker = (wpid != os.getpid()) and (not _is_pid_alive(wpid))
                    stale_lease = (hb > 0) and ((now - hb) > float(stale_heartbeat_sec))
                    if dead_worker or stale_lease or wpid == 0:
                        conn.execute(
                            "UPDATE background_jobs SET status = 'queued', worker_pid = 0, "
                            "resumed_count = resumed_count + 1, updated_at = ? WHERE job_id = ?",
                            (now, jid),
                        )
                        recovered_ids.append(jid)
        return {"ok": True, "recovered_count": len(recovered_ids), "recovered_job_ids": recovered_ids}

    def _save_checkpoint(
        self,
        job_id: str,
        *,
        total_items: int,
        completed_items: int,
        checkpoint: Dict[str, Any],
    ) -> None:
        now = time.time()
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            conn.execute(
                "UPDATE background_jobs SET total_items = ?, completed_items = ?, checkpoint_json = ?, "
                "updated_at = ?, heartbeat_at = ? WHERE job_id = ?",
                (
                    int(total_items),
                    int(completed_items),
                    json.dumps(checkpoint, ensure_ascii=False),
                    now,
                    now,
                    job_id,
                ),
            )

    def _finish_job(
        self,
        job_id: str,
        *,
        status: str,
        result: Optional[Dict[str, Any]] = None,
        error: str = "",
        total_items: Optional[int] = None,
        completed_items: Optional[int] = None,
    ) -> None:
        now = time.time()
        clean_err = error_hub.scrub_secrets(str(error or ""))[:500]
        with sqlite_wal.open_wal_connection(self.db_path) as conn:
            if total_items is not None and completed_items is not None:
                conn.execute(
                    "UPDATE background_jobs SET status = ?, result_json = ?, error = ?, "
                    "total_items = ?, completed_items = ?, worker_pid = 0, updated_at = ?, heartbeat_at = ? "
                    "WHERE job_id = ?",
                    (status, json.dumps(result or {}, ensure_ascii=False), clean_err, int(total_items), int(completed_items), now, now, job_id),
                )
            else:
                conn.execute(
                    "UPDATE background_jobs SET status = ?, result_json = ?, error = ?, "
                    "worker_pid = 0, updated_at = ?, heartbeat_at = ? WHERE job_id = ?",
                    (status, json.dumps(result or {}, ensure_ascii=False), clean_err, now, now, job_id),
                )

    # -------------------------------------------------------------------------
    # Checkpointed Job Executors
    # -------------------------------------------------------------------------
    def _exec_rag_index(
        self,
        job_id: str,
        payload: Dict[str, Any],
        checkpoint: Dict[str, Any],
        cancel_ev: threading.Event,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        """
        Chunk-by-chunk checkpointed RAG ingestion into an isolated WorkspaceRAGManager DB.
        Resumes cleanly from `last_completed_chunk + 1` with zero duplicate chunks or FTS entries.
        """
        wid = workspace_rag.normalize_workspace_id(payload.get("workspace_id") or workspace_rag.DEFAULT_WORKSPACE_ID)
        doc_name = Path(str(payload.get("doc_name") or "document.txt")).name
        content = str(payload.get("content") or "")
        if not content and payload.get("file_path"):
            fp = Path(str(payload["file_path"]))
            if fp.exists() and fp.is_file():
                content = fp.read_text(encoding="utf-8", errors="replace")
        if not content.strip():
            raise ValueError("rag_index job has empty content.")

        chunk_size = int(payload.get("chunk_size") or 900)
        overlap = int(payload.get("overlap") or 140)
        chunks = workspace_rag.split_rag_chunks(content, chunk_size=chunk_size, overlap=overlap)
        total = len(chunks)
        content_sha = hashlib.sha256(content.encode("utf-8")).hexdigest()

        self.rag_manager.create_workspace(wid)
        db_p = self.rag_manager._init_workspace_db(wid)

        # Resume strictly after last checkpointed chunk index (if same content_sha)
        same_sha = (str(checkpoint.get("content_sha256") or "") == content_sha)
        last_done = int(checkpoint.get("last_completed_chunk", -1)) if same_sha else -1
        start_idx = max(0, last_done + 1)
        resumed = (start_idx > 0)

        if not same_sha:
            # Fresh document version: clear any stale prior chunks once before starting chunk 0
            with sqlite_wal.open_wal_connection(db_p) as conn:
                conn.execute("DELETE FROM rag_chunks WHERE workspace_id = ? AND doc_name = ?", (wid, doc_name))
                if self.rag_manager._fts5_supported:
                    conn.execute("DELETE FROM rag_fts WHERE workspace_id = ? AND doc_name = ?", (wid, doc_name))

        chunks_written_this_run = 0
        for idx in range(start_idx, total):
            if cancel_ev.is_set():
                return {"cancelled": True, "workspace_id": wid, "doc_name": doc_name, "completed_chunks": idx, "total_chunks": total}
            ch = chunks[idx]
            vec = workspace_rag._build_normalized_tf_vector(ch)
            tok_est = max(1, len(ch) // 4)

            # Idempotent per-chunk upsert (UNIQUE(workspace_id, doc_name, chunk_index) guarantees 0 duplicates!)
            with sqlite_wal.open_wal_connection(db_p) as conn:
                existing = conn.execute(
                    "SELECT id FROM rag_chunks WHERE workspace_id = ? AND doc_name = ? AND chunk_index = ?",
                    (wid, doc_name, idx),
                ).fetchone()
                if existing:
                    chunk_id = int(existing["id"])
                    conn.execute(
                        "UPDATE rag_chunks SET content = ?, vector_json = ?, token_est = ? WHERE id = ?",
                        (ch, json.dumps(vec, separators=(",", ":")), tok_est, chunk_id),
                    )
                    if self.rag_manager._fts5_supported:
                        conn.execute("DELETE FROM rag_fts WHERE chunk_id = ?", (chunk_id,))
                        conn.execute(
                            "INSERT INTO rag_fts (content, doc_name, workspace_id, chunk_id) VALUES (?, ?, ?, ?)",
                            (ch, doc_name, wid, chunk_id),
                        )
                else:
                    cur = conn.execute(
                        "INSERT INTO rag_chunks (workspace_id, doc_name, chunk_index, content, vector_json, token_est) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (wid, doc_name, idx, ch, json.dumps(vec, separators=(",", ":")), tok_est),
                    )
                    chunk_id = int(cur.lastrowid)
                    if self.rag_manager._fts5_supported:
                        conn.execute(
                            "INSERT INTO rag_fts (content, doc_name, workspace_id, chunk_id) VALUES (?, ?, ?, ?)",
                            (ch, doc_name, wid, chunk_id),
                        )

            chunks_written_this_run += 1
            ckpt = {
                "workspace_id": wid,
                "doc_name": doc_name,
                "content_sha256": content_sha,
                "last_completed_chunk": idx,
                "total_chunks": total,
            }
            self._save_checkpoint(job_id, total_items=total, completed_items=idx + 1, checkpoint=ckpt)
            if callable(on_item_checkpoint):
                on_item_checkpoint(idx, total)

        # Finalize rag_documents metadata row
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        with sqlite_wal.open_wal_connection(db_p) as conn:
            conn.execute(
                """INSERT INTO rag_documents (doc_name, workspace_id, content_sha256, chunk_count, metadata_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(doc_name) DO UPDATE SET
                       content_sha256=excluded.content_sha256,
                       chunk_count=excluded.chunk_count,
                       metadata_json=excluded.metadata_json,
                       updated_at=excluded.updated_at""",
                (doc_name, wid, content_sha, total, json.dumps(payload.get("metadata") or {}, ensure_ascii=False), now_s),
            )

        return {
            "ok": True,
            "workspace_id": wid,
            "doc_name": doc_name,
            "total_chunks": total,
            "chunks_written_this_run": chunks_written_this_run,
            "resumed_from_checkpoint": resumed,
            "content_sha256": content_sha,
        }

    def _exec_vt_batch_scan(
        self,
        job_id: str,
        payload: Dict[str, Any],
        checkpoint: Dict[str, Any],
        cancel_ev: threading.Event,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        files = [str(f) for f in (payload.get("files") or []) if str(f).strip()]
        total = len(files)
        done_map: Dict[str, Any] = dict(checkpoint.get("scanned") or {})
        vt_key = str(payload.get("api_key") or (self._vt_key_provider() if callable(self._vt_key_provider) else "") or "")
        offline = bool(payload.get("offline_mode", self._offline_provider() if callable(self._offline_provider) else False))

        for idx, rel in enumerate(files):
            if cancel_ev.is_set():
                return {"cancelled": True, "scanned_count": len(done_map), "total_files": total}
            if rel in done_map:
                continue
            cand = (self.base_dir / rel).resolve() if not Path(rel).is_absolute() else Path(rel).resolve()
            if not cand.exists() or not cand.is_file():
                done_map[rel] = {"ok": False, "error": "File not found"}
            else:
                res = script_shield.check_virustotal_hash(cand, vt_key, base_dir=self.base_dir, offline_mode=offline)
                done_map[rel] = {
                    "ok": bool(res.get("ok")),
                    "verdict": res.get("verdict") or "ERROR",
                    "queued": bool(res.get("queued")),
                    "cached": bool(res.get("cached")),
                }
            self._save_checkpoint(job_id, total_items=total, completed_items=len(done_map), checkpoint={"scanned": done_map})
            if callable(on_item_checkpoint):
                on_item_checkpoint(idx, total)

        return {"ok": True, "total_files": total, "scanned_count": len(done_map), "results": done_map}

    def _exec_sandbox_audit(
        self,
        job_id: str,
        payload: Dict[str, Any],
        checkpoint: Dict[str, Any],
        cancel_ev: threading.Event,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        files = [str(f) for f in (payload.get("files") or []) if str(f).strip()]
        total = len(files)
        done_map: Dict[str, Any] = dict(checkpoint.get("audited") or {})
        tout = float(payload.get("timeout_sec") or 5.0)

        for idx, rel in enumerate(files):
            if cancel_ev.is_set():
                return {"cancelled": True, "audited_count": len(done_map), "total_files": total}
            if rel in done_map:
                continue
            cand = (self.base_dir / rel).resolve() if not Path(rel).is_absolute() else Path(rel).resolve()
            if not cand.exists() or not cand.is_file():
                done_map[rel] = {"ok": False, "verdict": "MISSING"}
            else:
                res = sandbox_lab.detonate_and_analyze(self.base_dir, file_path=cand, offline_mode=True, timeout_sec=tout)
                done_map[rel] = {
                    "ok": bool(res.get("ok")),
                    "verdict": res.get("verdict") or "UNKNOWN",
                    "static_risk": (res.get("static") or {}).get("risk_level"),
                    "blocked_syscalls": (res.get("behavioral") or {}).get("blocked_count", 0),
                }
            self._save_checkpoint(job_id, total_items=total, completed_items=len(done_map), checkpoint={"audited": done_map})
            if callable(on_item_checkpoint):
                on_item_checkpoint(idx, total)

        return {"ok": True, "total_files": total, "audited_count": len(done_map), "results": done_map}

    # -------------------------------------------------------------------------
    # Execution & Async Launchers
    # -------------------------------------------------------------------------
    def _get_file_hosts_manager(self) -> Any:
        if self._file_hosts_manager is not None:
            return self._file_hosts_manager
        from fieldkit import file_hosts as _fh
        self._file_hosts_manager = _fh.FileHostsManager(self.base_dir)
        return self._file_hosts_manager

    def _exec_file_host_upload(
        self,
        job_id: str,
        payload: Dict[str, Any],
        checkpoint: Dict[str, Any],
        cancel_ev: threading.Event,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        fp = Path(str(payload.get("local_path") or "")).resolve()
        if not fp.is_file():
            raise FileNotFoundError(f"Upload target not found: {fp}")
        total_kb = max(1, (fp.stat().st_size + 1023) // 1024)
        self._save_checkpoint(job_id, total_items=total_kb, completed_items=0, checkpoint={"phase": "uploading", "file_name": fp.name, "host_id": str(payload.get("host_id") or "auto")})

        def _prog(done_b: int, tot_b: int) -> None:
            d_kb = max(0, (int(done_b) + 1023) // 1024)
            t_kb = max(total_kb, (int(tot_b) + 1023) // 1024)
            self._save_checkpoint(job_id, total_items=t_kb, completed_items=min(d_kb, t_kb), checkpoint={"phase": "uploading", "bytes_done": int(done_b), "bytes_total": int(tot_b)})
            if callable(on_item_checkpoint):
                on_item_checkpoint(min(d_kb, t_kb), t_kb)

        mgr = self._get_file_hosts_manager()
        res = mgr.upload_file(
            fp,
            host_id=str(payload.get("host_id") or "auto"),
            expire=str(payload.get("expire") or "24h"),
            password=str(payload.get("password") or ""),
            guest=bool(payload.get("guest", False)),
            remote_folder=str(payload.get("remote_folder") or ""),
            progress_cb=_prog,
            cancel_ev=cancel_ev,
        )
        if not res.get("ok") and not res.get("cancelled"):
            raise RuntimeError(str(res.get("error") or "file_host_upload failed"))
        res["total_files"] = total_kb
        return res

    def _exec_file_host_download(
        self,
        job_id: str,
        payload: Dict[str, Any],
        checkpoint: Dict[str, Any],
        cancel_ev: threading.Event,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        url = str(payload.get("url") or "").strip()
        dest = Path(str(payload.get("dest_path") or "")).resolve()
        if not url or not str(payload.get("dest_path") or "").strip():
            raise ValueError("file_host_download requires 'url' and 'dest_path'.")
        self._save_checkpoint(job_id, total_items=1, completed_items=0, checkpoint={"phase": "downloading", "dest": dest.name})

        def _prog(done_b: int, tot_b: int) -> None:
            d_kb = max(1, (int(done_b) + 1023) // 1024)
            t_kb = max(d_kb, (int(tot_b) + 1023) // 1024) if tot_b > 0 else d_kb
            self._save_checkpoint(job_id, total_items=t_kb, completed_items=d_kb, checkpoint={"phase": "downloading", "bytes_done": int(done_b), "bytes_total": int(tot_b)})
            if callable(on_item_checkpoint):
                on_item_checkpoint(d_kb, t_kb)

        mgr = self._get_file_hosts_manager()
        res = mgr.download_to_local(
            url,
            dest,
            host_id=str(payload.get("host_id") or ""),
            allow_private_lan=bool(payload.get("allow_private_lan", False)),
            progress_cb=_prog,
            cancel_ev=cancel_ev,
        )
        if not res.get("ok") and not res.get("cancelled"):
            raise RuntimeError(str(res.get("error") or "file_host_download failed"))
        res["total_files"] = max(1, (int(res.get("bytes_written") or 1024) + 1023) // 1024)
        return res

    def run_job_sync(
        self,
        job_id: str,
        *,
        on_item_checkpoint: Optional[Callable[[int, int], None]] = None,
    ) -> Dict[str, Any]:
        """Claims and executes (or resumes from checkpoint) a single job synchronously."""
        jid = str(job_id or "").strip()
        now = time.time()
        with self._lock:
            with sqlite_wal.open_wal_connection(self.db_path) as conn:
                row = conn.execute("SELECT * FROM background_jobs WHERE job_id = ?", (jid,)).fetchone()
                if not row:
                    return {"ok": False, "error": f"Job '{jid}' not found."}
                st = str(row["status"])
                if st == "completed":
                    return {"ok": True, "already_completed": True, "job": self._row_to_dict(row)}
                if st == "cancelled":
                    return {"ok": False, "error": f"Job '{jid}' was cancelled."}
                conn.execute(
                    "UPDATE background_jobs SET status = 'running', attempts = attempts + 1, "
                    "worker_pid = ?, updated_at = ?, heartbeat_at = ? WHERE job_id = ?",
                    (os.getpid(), now, now, jid),
                )
            job = self.get_job(jid)
            cancel_ev = threading.Event()
            self._cancel_flags[jid] = cancel_ev

        assert job is not None
        jtype = str(job["job_type"])
        payload = job.get("payload") or {}
        checkpoint = job.get("checkpoint") or {}

        try:
            if jtype == "rag_index":
                res = self._exec_rag_index(jid, payload, checkpoint, cancel_ev, on_item_checkpoint=on_item_checkpoint)
            elif jtype == "vt_batch_scan":
                res = self._exec_vt_batch_scan(jid, payload, checkpoint, cancel_ev, on_item_checkpoint=on_item_checkpoint)
            elif jtype == "sandbox_audit":
                res = self._exec_sandbox_audit(jid, payload, checkpoint, cancel_ev, on_item_checkpoint=on_item_checkpoint)
            elif jtype == "file_host_upload":
                res = self._exec_file_host_upload(jid, payload, checkpoint, cancel_ev, on_item_checkpoint=on_item_checkpoint)
            elif jtype == "file_host_download":
                res = self._exec_file_host_download(jid, payload, checkpoint, cancel_ev, on_item_checkpoint=on_item_checkpoint)
            else:
                raise ValueError(f"Unknown job type: {jtype}")

            if res.get("cancelled") or cancel_ev.is_set():
                self._finish_job(jid, status="cancelled", result=res)
            else:
                cur_j = self.get_job(jid) or {}
                tot = int(cur_j.get("total_items") or res.get("total_chunks") or res.get("total_files") or 0)
                self._finish_job(jid, status="completed", result=res, total_items=tot, completed_items=tot)
            return {"ok": True, "job": self.get_job(jid)}
        except Exception as exc:
            err_s = error_hub.scrub_secrets(f"{type(exc).__name__}: {exc}")
            self._finish_job(jid, status="failed", error=err_s)
            if callable(self._audit_error_fn):
                try:
                    self._audit_error_fn(f"job_queue:{jtype}", err_s, code="ERR-10", title=f"Background Job Failed ({jid})")
                except Exception:
                    pass
            return {"ok": False, "error": err_s, "job": self.get_job(jid)}
        finally:
            with self._lock:
                self._cancel_flags.pop(jid, None)

    def start_job_background(self, job_id: str) -> Dict[str, Any]:
        j = self.get_job(job_id)
        if not j:
            return {"ok": False, "error": f"Job '{job_id}' not found."}
        th = threading.Thread(target=self.run_job_sync, args=(job_id,), daemon=True)
        th.start()
        return {"ok": True, "job_id": job_id, "started": True}

    def resume_all_pending(self, *, background: bool = False) -> Dict[str, Any]:
        rec = self.recover_interrupted_jobs()
        queued = self.list_jobs(status="queued", limit=50)
        ran: List[str] = []
        for j in queued:
            jid = j["job_id"]
            if background:
                self.start_job_background(jid)
            else:
                self.run_job_sync(jid)
            ran.append(jid)
        return {"ok": True, **rec, "dispatched_job_ids": ran}


# =============================================================================
# SELF-TEST (REAL OS SIGKILL MID-INDEX CRASH RECOVERY + ZERO DUPLICATE CHUNKS)
# =============================================================================
def run_self_test() -> str:
    import signal
    import subprocess
    import tempfile

    repo_root = Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix="avs_jobq_selftest_") as td_s:
        td = Path(td_s)
        (td / "stock_vault").mkdir(parents=True)

        # Build a 10-chunk document (~9,000 chars)
        paragraphs = [
            f"Section {i:02d}: Unique archival beacon SIGKILL_CHUNK_TOKEN_{i:02d}. " + ("AetherVault crash-resilient RAG indexing telemetry paragraph. " * 14)
            for i in range(10)
        ]
        big_doc = "\n\n".join(paragraphs)
        expected_chunks = len(workspace_rag.split_rag_chunks(big_doc, chunk_size=900, overlap=100))
        assert expected_chunks >= 8, f"Expected >= 8 chunks, got {expected_chunks}"

        eng1 = BackgroundJobEngine(td)
        enq = eng1.enqueue_job(
            "rag_index",
            {"workspace_id": "crash_ws", "doc_name": "big_lore.md", "content": big_doc, "chunk_size": 900, "overlap": 100},
        )
        assert enq["ok"]
        jid = enq["job_id"]

        # 1. Spawn a REAL child Python process that indexes chunks 0..3, checkpoints, signals READY, then sleeps -> KILL IT WITH SIGKILL!
        child_script = (
            "import sys, time\n"
            "from pathlib import Path\n"
            f"sys.path.insert(0, {str(repo_root)!r})\n"
            "from fieldkit import job_queue\n"
            f"eng = job_queue.BackgroundJobEngine(Path({str(td)!r}))\n"
            "def _hook(idx, tot):\n"
            "    if idx == 3:\n"
            "        print('CHECKPOINT_AT_3_READY_TO_KILL', flush=True)\n"
            "        time.sleep(60)\n"
            f"eng.run_job_sync({jid!r}, on_item_checkpoint=_hook)\n"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", child_script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        ready_line = proc.stdout.readline().strip() if proc.stdout else ""
        assert ready_line == "CHECKPOINT_AT_3_READY_TO_KILL", f"Child failed to checkpoint: {ready_line!r}"
        if os.name == "nt":
            proc.kill()
        else:
            os.kill(proc.pid, signal.SIGKILL)
        proc.wait(timeout=5)

        # 2. Boot a FRESH BackgroundJobEngine after the crash -> MUST detect dead PID, recover to queued, and resume from chunk 4!
        eng2 = BackgroundJobEngine(td)
        crashed_state = eng2.get_job(jid)
        assert crashed_state["status"] == "running" and crashed_state["completed_items"] == 4
        rec = eng2.recover_interrupted_jobs()
        assert rec["recovered_count"] == 1 and jid in rec["recovered_job_ids"], rec

        resumed = eng2.run_job_sync(jid)
        assert resumed["ok"] and resumed["job"]["status"] == "completed", resumed
        j_done = resumed["job"]
        assert j_done["attempts"] == 2 and j_done["resumed_count"] == 1
        assert j_done["result"]["resumed_from_checkpoint"] is True
        assert j_done["result"]["chunks_written_this_run"] == (expected_chunks - 4), j_done["result"]

        # 3. Verify ZERO duplicate chunks in rag_chunks AND rag_fts, and every beacon is searchable!
        db_rag = eng2.rag_manager._workspace_db_path("crash_ws")
        with sqlite_wal.open_wal_connection(db_rag) as conn:
            chunk_cnt = int(conn.execute("SELECT COUNT(*) FROM rag_chunks WHERE workspace_id = 'crash_ws'").fetchone()[0])
            distinct_idx = int(conn.execute("SELECT COUNT(DISTINCT chunk_index) FROM rag_chunks WHERE workspace_id = 'crash_ws'").fetchone()[0])
            assert chunk_cnt == expected_chunks and distinct_idx == expected_chunks, f"Duplicate/missing chunks: {chunk_cnt} vs {expected_chunks}"
            if eng2.rag_manager._fts5_supported:
                fts_cnt = int(conn.execute("SELECT COUNT(*) FROM rag_fts WHERE workspace_id = 'crash_ws'").fetchone()[0])
                assert fts_cnt == expected_chunks, f"Duplicate FTS5 rows: {fts_cnt} vs {expected_chunks}"

        q_early = eng2.rag_manager.query_workspace("crash_ws", "SIGKILL_CHUNK_TOKEN_00")
        q_late = eng2.rag_manager.query_workspace("crash_ws", "SIGKILL_CHUNK_TOKEN_09")
        assert q_early["ok"] and len(q_early["results"]) >= 1
        assert q_late["ok"] and len(q_late["results"]) >= 1

        # 4. Also verify batch VT offline scan & sandbox_audit jobs complete cleanly!
        demo_py = td / "safe_job_demo.py"
        demo_py.write_text("import math\nprint(int(math.sqrt(49)))\n", encoding="utf-8")
        j_vt = eng2.enqueue_job("vt_batch_scan", {"files": ["safe_job_demo.py"], "offline_mode": True})
        r_vt = eng2.run_job_sync(j_vt["job_id"])
        assert r_vt["ok"] and r_vt["job"]["status"] == "completed" and r_vt["job"]["result"]["scanned_count"] == 1

        j_sbx = eng2.enqueue_job("sandbox_audit", {"files": ["safe_job_demo.py"]})
        r_sbx = eng2.run_job_sync(j_sbx["job_id"])
        assert r_sbx["ok"] and r_sbx["job"]["status"] == "completed" and r_sbx["job"]["result"]["results"]["safe_job_demo.py"]["verdict"] == "CLEAN"

    return "JOB_QUEUE_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.job_queue selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
