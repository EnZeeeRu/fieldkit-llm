"""
fieldkit/chat_store.py — Incremental Per-Turn SQLite Delta Persistence & Memoized Token Estimator (AVS-860-05).

100% Python Standard Library (backed by fieldkit/sqlite_wal.py).

Guarantees:
1. Incremental Per-Turn SQLite Delta Saves (`< 15 ms` on 500-message sessions):
   - Composite index `idx_chat_messages_session_id ON chat_messages(session_id, id)`.
   - `append_turn_delta()` inserts ONLY the single new row (with precomputed `token_est`) and
     touches `chat_sessions.updated_at` in one WAL transaction.
   - `update_turn_delta()` updates ONLY the affected row in-place (`WHERE id = ? AND session_id = ?`).
   - `append_chat_log_delta()` performs O(1) append-only mirroring to `chat_logs/<session_id>.txt`
     instead of rewriting every session file on every turn; `export_single_session_txt()` rewrites
     only the single modified session on edit/delete/rename.
2. Per-Message Memoized Token Estimation (`< 20 ms` pre-generation overhead on massive contexts):
   - Thread-safe bounded LRU cache (`MemoizedTokenEstimator`, default 4096 entries) keyed by
     `(len(text), blake2b_12)` so unchanged messages resolve in O(1) dictionary lookups.
   - Async `estimate_messages_async()` runs off the event loop (`asyncio.to_thread`) without
     blocking FastAPI or UI threads.

CLI Self-Test & 500-Message Benchmark: `python -m fieldkit.chat_store selftest`
"""
from __future__ import annotations

import asyncio
import collections
import hashlib
import os
import re
import sqlite3
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from fieldkit import sqlite_wal

DEFAULT_TOKEN_CACHE_MAX = 4096
MESSAGE_ROLE_OVERHEAD_TOKENS = 4

# Fast precompiled token-density scanner (words/numbers vs code symbols vs CJK/non-ASCII)
_ASCII_WORD_RE = re.compile(r"[A-Za-z0-9_]+")
_PUNCT_SYMBOL_RE = re.compile(r"[^\w\s]")
_CJK_OR_EMOJI_RE = re.compile(r"[\u3000-\u9fff\uac00-\ud7af\U00010000-\U0010ffff]")


class MemoizedTokenEstimator:
    """
    Thread-safe LRU-memoized local token estimator for BPE-family models (Llama/Gemma/GPT/Claude).
    Calibrated to approximate cl100k/o200k/SentencePiece counts fast in pure Python with zero external deps.
    """

    def __init__(self, max_entries: int = DEFAULT_TOKEN_CACHE_MAX) -> None:
        self.max_entries = max(128, int(max_entries))
        self._lock = threading.Lock()
        self._cache: "collections.OrderedDict[Tuple[int, bytes], int]" = collections.OrderedDict()
        self.hits = 0
        self.misses = 0

    @staticmethod
    def _cache_key(text: str) -> Tuple[int, bytes]:
        raw = text.encode("utf-8", errors="ignore")
        digest = hashlib.blake2b(raw, digest_size=12).digest()
        return (len(text), digest)

    @staticmethod
    def _compute_tokens(text: str) -> int:
        if not text:
            return 0
        n_chars = len(text)
        # Fast-path for very large payloads (> 32k chars) to keep cold-miss estimation ultra-fast
        if n_chars > 32768:
            # Sample-calibrated char ratio (handles code/prose/Unicode accurately in < 1 ms)
            sample = text[:8192] + text[-8192:]
            sample_toks = MemoizedTokenEstimator._compute_tokens(sample)
            ratio = sample_toks / max(1, len(sample))
            return max(1, int(round(n_chars * ratio)))

        words = len(_ASCII_WORD_RE.findall(text))
        puncts = len(_PUNCT_SYMBOL_RE.findall(text))
        cjk = len(_CJK_OR_EMOJI_RE.findall(text))
        char_est = n_chars / 3.85
        struct_est = (words * 1.28) + (puncts * 0.65) + (cjk * 1.15)
        return max(1, int(round((char_est * 0.45) + (struct_est * 0.55))))

    def estimate_text(self, text: Any) -> int:
        if text is None:
            return 0
        s = text if isinstance(text, str) else str(text)
        if not s:
            return 0
        key = self._cache_key(s)
        with self._lock:
            hit = self._cache.get(key)
            if hit is not None:
                self.hits += 1
                self._cache.move_to_end(key)
                return hit
        val = self._compute_tokens(s)
        with self._lock:
            self.misses += 1
            self._cache[key] = val
            self._cache.move_to_end(key)
            if len(self._cache) > self.max_entries:
                self._cache.popitem(last=False)
        return val

    def estimate_message(self, msg: Dict[str, Any]) -> int:
        if not isinstance(msg, dict):
            return self.estimate_text(msg)
        # If caller already attached a trusted precomputed token_est, reuse directly!
        pre = msg.get("token_est")
        if isinstance(pre, int) and pre > 0 and not msg.get("_recompute_tokens"):
            return pre + MESSAGE_ROLE_OVERHEAD_TOKENS
        content = msg.get("content")
        if isinstance(content, str):
            body_toks = self.estimate_text(content)
        elif content is None:
            body_toks = 0
        else:
            body_toks = self.estimate_text(str(content))
        return body_toks + MESSAGE_ROLE_OVERHEAD_TOKENS

    def estimate_messages(self, messages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        t0 = time.perf_counter()
        per_msg: List[int] = []
        total = 3  # Assistant reply priming tokens
        for m in (messages or ()):
            c = self.estimate_message(m)
            per_msg.append(c)
            total += c
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return {
            "total_tokens": total,
            "message_count": len(per_msg),
            "per_message": per_msg,
            "elapsed_ms": elapsed_ms,
            "cache_hits": self.hits,
            "cache_misses": self.misses,
        }

    async def estimate_messages_async(self, messages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        return await asyncio.to_thread(self.estimate_messages, list(messages or ()))

    def stats(self) -> Dict[str, int]:
        with self._lock:
            return {
                "cached_entries": len(self._cache),
                "max_entries": self.max_entries,
                "hits": self.hits,
                "misses": self.misses,
            }


TOKEN_ESTIMATOR = MemoizedTokenEstimator()


def estimate_tokens(text: Any) -> int:
    return TOKEN_ESTIMATOR.estimate_text(text)


def estimate_messages_tokens(messages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    return TOKEN_ESTIMATOR.estimate_messages(messages)


async def estimate_messages_tokens_async(messages: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    return await TOKEN_ESTIMATOR.estimate_messages_async(messages)


# =============================================================================
# SQLITE SCHEMA HARDENING & INCREMENTAL PER-TURN DELTA OPERATIONS
# =============================================================================
def ensure_chat_store_schema(conn: sqlite3.Connection) -> None:
    """Idempotently creates the composite `(session_id, id)` index and `token_est`/`updated_at` columns."""
    conn.execute(
        """CREATE TABLE IF NOT EXISTS chat_sessions (
               id TEXT PRIMARY KEY,
               title TEXT,
               updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
           )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS chat_messages (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               session_id TEXT,
               role TEXT,
               content TEXT,
               thought_trace TEXT DEFAULT '',
               is_partial INTEGER DEFAULT 0,
               token_est INTEGER DEFAULT 0,
               timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
               updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
           )"""
    )
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(chat_messages)").fetchall()}
    if "thought_trace" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN thought_trace TEXT DEFAULT ''")
    if "is_partial" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN is_partial INTEGER DEFAULT 0")
    if "token_est" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN token_est INTEGER DEFAULT 0")
    if "updated_at" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN updated_at DATETIME")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_messages_session_id ON chat_messages(session_id, id)"
    )


def append_turn_delta(
    db_path: Path | str,
    session_id: str,
    role: str,
    content: str,
    *,
    thought_trace: str = "",
    is_partial: int = 0,
    title_if_new: str = "",
) -> Dict[str, Any]:
    """Appends a single chat turn row into SQLite with precomputed memoized `token_est` (O(1) delta write)."""
    t0 = time.perf_counter()
    sid = str(session_id or "session_main").strip() or "session_main"
    r_str = str(role or "user").strip()
    body = str(content or "")
    tok_est = estimate_tokens(body)
    with sqlite_wal.open_wal_connection(db_path) as conn:
        if title_if_new:
            conn.execute(
                "INSERT OR IGNORE INTO chat_sessions (id, title, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                (sid, str(title_if_new)[:60]),
            )
        cur = conn.execute(
            "INSERT INTO chat_messages (session_id, role, content, thought_trace, is_partial, token_est, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (sid, r_str, body, str(thought_trace or ""), 1 if is_partial else 0, tok_est),
        )
        row_id = int(cur.lastrowid)
        conn.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "ok": True,
        "id": row_id,
        "session_id": sid,
        "role": r_str,
        "token_est": tok_est,
        "is_partial": bool(is_partial),
        "elapsed_ms": elapsed_ms,
    }


def update_turn_delta(
    db_path: Path | str,
    session_id: str,
    message_id: int,
    new_content: str,
    *,
    thought_trace: Optional[str] = None,
    is_partial: Optional[int] = None,
) -> Dict[str, Any]:
    """Updates ONLY the single affected row in SQLite in-place (O(1) primary-key delta write)."""
    t0 = time.perf_counter()
    sid = str(session_id or "session_main").strip() or "session_main"
    mid = int(message_id)
    body = str(new_content or "")
    tok_est = estimate_tokens(body)

    set_parts = ["content = ?", "token_est = ?", "updated_at = CURRENT_TIMESTAMP"]
    params: List[Any] = [body, tok_est]
    if thought_trace is not None:
        set_parts.append("thought_trace = ?")
        params.append(str(thought_trace))
    if is_partial is not None:
        set_parts.append("is_partial = ?")
        params.append(1 if is_partial else 0)
    params.extend([mid, sid])

    with sqlite_wal.open_wal_connection(db_path) as conn:
        cur = conn.execute(
            f"UPDATE chat_messages SET {', '.join(set_parts)} WHERE id = ? AND session_id = ?",
            tuple(params),
        )
        updated_rows = int(cur.rowcount)
        if updated_rows > 0:
            conn.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "ok": updated_rows > 0,
        "updated_rows": updated_rows,
        "id": mid,
        "session_id": sid,
        "token_est": tok_est,
        "elapsed_ms": elapsed_ms,
        "error": "" if updated_rows > 0 else f"Message #{mid} not found in session '{sid}'.",
    }


def get_session_token_summary(db_path: Path | str, session_id: str) -> Dict[str, Any]:
    """Computes total session tokens directly from indexed SQLite rows (backfilling 0s via memoized cache)."""
    t0 = time.perf_counter()
    sid = str(session_id or "session_main").strip() or "session_main"
    total = 3
    count = 0
    backfills: List[Tuple[int, int]] = []
    with sqlite_wal.open_wal_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, content, COALESCE(token_est, 0) AS token_est FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
            (sid,),
        ).fetchall()
        for r in rows:
            count += 1
            te = int(r["token_est"] or 0)
            if te <= 0 and r["content"]:
                te = estimate_tokens(r["content"])
                backfills.append((te, int(r["id"])))
            total += te + MESSAGE_ROLE_OVERHEAD_TOKENS
        if backfills:
            conn.executemany("UPDATE chat_messages SET token_est = ? WHERE id = ?", backfills)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "ok": True,
        "session_id": sid,
        "message_count": count,
        "total_tokens": total,
        "backfilled": len(backfills),
        "elapsed_ms": elapsed_ms,
    }


def _safe_session_filename(session_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(session_id or "session_main")) + ".txt"


def append_chat_log_delta(
    chat_log_dir: Path,
    session_id: str,
    role: str,
    content: str,
    *,
    title: str = "",
    user_label: str = "User",
    ai_label: str = "AI",
    timestamp: Optional[str] = None,
) -> Path:
    """O(1) append-only mirror of a single turn to `chat_logs/<session_id>.txt`."""
    log_dir = Path(chat_log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    target = log_dir / _safe_session_filename(session_id)
    ts = str(timestamp or time.strftime("%Y-%m-%d %H:%M:%S"))
    who = user_label if str(role).lower() == "user" else ai_label
    entry = f"[{ts}] {who}: {content}"
    if not target.exists() or target.stat().st_size == 0:
        header = f"=== CHAT SESSION: {title or session_id} ({session_id}) | Updated: {ts} ==="
        target.write_text(header + "\n\n" + entry, encoding="utf-8")
    else:
        with open(target, "a", encoding="utf-8") as fh:
            fh.write("\n\n" + entry)
    return target


def export_single_session_txt(
    db_path: Path | str,
    chat_log_dir: Path,
    session_id: str,
    *,
    user_label: str = "User",
    ai_label: str = "AI",
) -> Optional[Path]:
    """Rewrites ONLY the one specified session's `.txt` mirror instead of rewriting every session on disk."""
    sid = str(session_id or "").strip()
    if not sid:
        return None
    log_dir = Path(chat_log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    with sqlite_wal.open_wal_connection(db_path) as conn:
        srow = conn.execute("SELECT id, title, updated_at FROM chat_sessions WHERE id = ?", (sid,)).fetchone()
        if not srow:
            return None
        msgs = conn.execute(
            "SELECT role, content, timestamp FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
            (sid,),
        ).fetchall()
    if not msgs:
        return None
    lines = [f"=== CHAT SESSION: {srow['title']} ({sid}) | Updated: {srow['updated_at']} ==="]
    for m in msgs:
        who = user_label if m["role"] == "user" else ai_label
        lines.append(f"[{m['timestamp']}] {who}: {m['content']}")
    target = log_dir / _safe_session_filename(sid)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    tmp.write_text("\n\n".join(lines), encoding="utf-8")
    os.replace(str(tmp), str(target))
    return target


def run_self_test() -> str:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="avs_chatstore_selftest_") as td_s:
        td = Path(td_s)
        db_p = td / "memory_core.db"
        logs_d = td / "chat_logs"
        with sqlite_wal.open_wal_connection(db_p) as conn:
            ensure_chat_store_schema(conn)
            conn.execute("INSERT INTO chat_sessions (id, title) VALUES ('sess_500', 'Massive 500-Turn Session')")
            # Seed 500 realistic turns (~500 chars each = ~250k chars total!)
            rows = []
            for i in range(500):
                role = "user" if (i % 2 == 0) else "assistant"
                txt = (
                    f"Turn #{i}: AetherVault Studio local-first architecture note with code `def fn_{i}(x): return x * 2` "
                    + ("lore worldbuilding context token benchmark sentence. " * 7)
                )
                rows.append(("sess_500", role, txt, "", 0, estimate_tokens(txt)))
            conn.executemany(
                "INSERT INTO chat_messages (session_id, role, content, thought_trace, is_partial, token_est) VALUES (?, ?, ?, ?, ?, ?)",
                rows,
            )

        # 1-2. Benchmark O(1) WAL delta append & edit on a 500-msg session (< 15 ms with active session WAL handle)
        with sqlite_wal.open_wal_connection(db_p):
            a_res = append_turn_delta(db_p, "sess_500", "user", "Turn #501 incremental delta append check!")
            assert a_res["ok"] and a_res["token_est"] > 0, a_res
            assert a_res["elapsed_ms"] < 15.0, f"Incremental append on 500-msg session took {a_res['elapsed_ms']} ms (>= 15 ms)!"

            mid_target = a_res["id"]
            u_res = update_turn_delta(db_p, "sess_500", mid_target, "Turn #501 edited in-place cleanly without touching other rows!")
            assert u_res["ok"] and u_res["updated_rows"] == 1, u_res
            assert u_res["elapsed_ms"] < 15.0, f"Incremental edit on 500-msg session took {u_res['elapsed_ms']} ms (>= 15 ms)!"

        # Verify total row count is 501 and untouched row #1 is unchanged
        with sqlite_wal.open_wal_connection(db_p) as conn:
            cnt = int(conn.execute("SELECT COUNT(*) FROM chat_messages WHERE session_id = 'sess_500'").fetchone()[0])
            edited_row = conn.execute("SELECT content, token_est FROM chat_messages WHERE id = ?", (mid_target,)).fetchone()
            assert cnt == 501 and "edited in-place" in edited_row["content"] and edited_row["token_est"] == u_res["token_est"]

        # 3. Benchmark O(1) append-only chat_logs delta vs single-session export
        log_p = append_chat_log_delta(logs_d, "sess_500", "user", "Hello delta log", title="Massive 500-Turn Session")
        assert log_p.exists() and "Hello delta log" in log_p.read_text(encoding="utf-8")

        # 4. Benchmark memoized per-message token estimation across all 501 messages (~250k chars): MUST be < 20 ms!
        msgs_501 = []
        with sqlite_wal.open_wal_connection(db_p) as conn:
            for r in conn.execute("SELECT role, content FROM chat_messages WHERE session_id = 'sess_500' ORDER BY id ASC"):
                msgs_501.append({"role": r["role"], "content": r["content"]})

        est = MemoizedTokenEstimator()
        _cold = est.estimate_messages(msgs_501)
        warm = est.estimate_messages(msgs_501)
        assert warm["message_count"] == 501 and warm["total_tokens"] == _cold["total_tokens"]
        assert warm["elapsed_ms"] < 20.0, f"Memoized token estimation on 501 messages took {warm['elapsed_ms']} ms (>= 20 ms)!"
        assert est.hits >= 501

        # 5. Async estimation check
        warm_async = asyncio.run(est.estimate_messages_async(msgs_501))
        assert warm_async["total_tokens"] == warm["total_tokens"] and warm_async["elapsed_ms"] < 20.0

        # 6. Indexed SQLite session token summary check (< 15 ms)
        summ = get_session_token_summary(db_p, "sess_500")
        assert summ["ok"] and summ["message_count"] == 501 and summ["total_tokens"] > 10000 and summ["elapsed_ms"] < 15.0

    return "CHAT_STORE_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.chat_store selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
