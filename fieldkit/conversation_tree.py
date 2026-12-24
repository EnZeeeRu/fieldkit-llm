"""
fieldkit/conversation_tree.py — Branching Conversation Trees & Side-by-Side Split-Chat Diff (AVS-900-04).

100% Python Standard Library (backed by fieldkit.sqlite_wal, fieldkit.chat_store, fieldkit.provider_adapter, fieldkit.error_hub).

Capabilities:
  1. Branching Conversation Trees (SQLite Foreign-Key Enforced):
     - Upgrades linear `chat_messages` threads with `parent_id` and `branch_id` foreign keys plus
       a `chat_branches` table referencing `chat_sessions` and `chat_messages`.
     - Forking any historical turn creates a parallel branch without mutating any row in the parent
       timeline (`PRAGMA foreign_keys=ON`, verified via `PRAGMA foreign_key_check`).
     - Tree navigation reconstructs any branch timeline cleanly from root -> head and exposes
       sibling fork points for instant branch switching.
  2. Side-by-Side Split-Chat Evaluation:
     - Dispatches one prompt concurrently to two selected providers (e.g. local KoboldCpp / local GGUF
       vs. BYOK cloud) with synchronized start clock, per-side TTFT, total latency, tokens/sec,
       tool-call extraction, and structured diff counters (text similarity + tool-call diff).
     - Optionally persists both responses as parallel sibling branches in SQLite so the user can
       continue directly from whichever reply won.

CLI Self-Test: `python -m fieldkit.conversation_tree selftest`
"""
from __future__ import annotations

import concurrent.futures
import difflib
import json
import re
import secrets
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from fieldkit import chat_store, error_hub, provider_adapter, sqlite_wal

_WORKBENCH_CALL_RE = re.compile(r"\bvault\.([a-zA-Z0-9_]+)\s*\(")
_BRACKET_TOOL_RE = re.compile(r"\[\[([A-Z0-9_]+)(?::[^\]]*)?\]\]")


def _open_fk_wal(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite_wal.open_wal_connection(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def ensure_conversation_tree_schema(conn: sqlite3.Connection) -> None:
    """Idempotently upgrades `chat_messages` and adds `chat_branches` with intact SQLite foreign keys."""
    conn.execute("PRAGMA foreign_keys=ON")
    chat_store.ensure_chat_store_schema(conn)

    cols = {row["name"] for row in conn.execute("PRAGMA table_info(chat_messages)").fetchall()}
    if "parent_id" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN parent_id INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL")
    if "branch_id" not in cols:
        conn.execute("ALTER TABLE chat_messages ADD COLUMN branch_id TEXT DEFAULT 'main'")

    conn.execute(
        """CREATE TABLE IF NOT EXISTS chat_branches (
               branch_id TEXT PRIMARY KEY,
               session_id TEXT NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
               parent_branch_id TEXT REFERENCES chat_branches(branch_id) ON DELETE SET NULL,
               fork_from_message_id INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL,
               label TEXT NOT NULL DEFAULT 'main',
               head_message_id INTEGER REFERENCES chat_messages(id) ON DELETE SET NULL,
               created_at DATETIME DEFAULT CURRENT_TIMESTAMP
           )"""
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_parent ON chat_messages(session_id, parent_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_messages_branch ON chat_messages(session_id, branch_id, id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_chat_branches_session ON chat_branches(session_id)")


def _main_branch_id(session_id: str) -> str:
    return f"{session_id}::main"


def _sync_linear_session_locked(conn: sqlite3.Connection, session_id: str) -> str:
    """
    Ensures the session has a canonical `main` branch in `chat_branches` and links any legacy
    unlinked linear `chat_messages` rows into a clean parent_id chain without mutating content.
    """
    sid = str(session_id or "session_main").strip() or "session_main"
    main_bid = _main_branch_id(sid)

    srow = conn.execute("SELECT id FROM chat_sessions WHERE id = ?", (sid,)).fetchone()
    if not srow:
        conn.execute("INSERT INTO chat_sessions (id, title, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)", (sid, sid))

    rows = conn.execute(
        "SELECT id, parent_id, branch_id FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
        (sid,),
    ).fetchall()

    # Check if main branch already exists
    brow = conn.execute("SELECT branch_id, head_message_id FROM chat_branches WHERE branch_id = ?", (main_bid,)).fetchone()
    prev_id: Optional[int] = None
    last_main_id: Optional[int] = None

    for r in rows:
        mid = int(r["id"])
        cur_bid = str(r["branch_id"] or "").strip()
        cur_pid = r["parent_id"]
        if cur_bid in ("", "main", main_bid):
            if cur_bid != main_bid or (cur_pid is None and prev_id is not None):
                conn.execute(
                    "UPDATE chat_messages SET branch_id = ?, parent_id = COALESCE(parent_id, ?) WHERE id = ?",
                    (main_bid, prev_id, mid),
                )
            prev_id = mid
            last_main_id = mid

    if not brow:
        conn.execute(
            "INSERT INTO chat_branches (branch_id, session_id, parent_branch_id, fork_from_message_id, label, head_message_id) "
            "VALUES (?, ?, NULL, NULL, 'main', ?)",
            (main_bid, sid, last_main_id),
        )
    elif last_main_id is not None and brow["head_message_id"] is None:
        conn.execute("UPDATE chat_branches SET head_message_id = ? WHERE branch_id = ?", (last_main_id, main_bid))
    return main_bid


def verify_tree_foreign_keys(db_path: Path | str) -> Dict[str, Any]:
    """Runs SQLite `PRAGMA foreign_key_check` across the database to guarantee intact foreign keys."""
    with _open_fk_wal(db_path) as conn:
        ensure_conversation_tree_schema(conn)
        rows = conn.execute("PRAGMA foreign_key_check").fetchall()
        violations = [dict(r) for r in rows]
    return {"ok": len(violations) == 0, "violation_count": len(violations), "violations": violations}


def fork_from_turn(
    db_path: Path | str,
    session_id: str,
    fork_from_message_id: int,
    *,
    branch_label: str = "",
    new_role: str = "",
    new_content: str = "",
    thought_trace: str = "",
) -> Dict[str, Any]:
    """
    Forks any historical turn (`fork_from_message_id`) into a brand-new parallel branch
    WITHOUT mutating any row in the parent timeline.
    """
    sid = str(session_id or "session_main").strip() or "session_main"
    fork_mid = int(fork_from_message_id)

    with _open_fk_wal(db_path) as conn:
        ensure_conversation_tree_schema(conn)
        main_bid = _sync_linear_session_locked(conn, sid)

        target = conn.execute(
            "SELECT id, session_id, branch_id FROM chat_messages WHERE id = ? AND session_id = ?",
            (fork_mid, sid),
        ).fetchone()
        if not target:
            return {"ok": False, "error": f"Turn #{fork_mid} not found in session '{sid}'."}

        parent_bid = str(target["branch_id"] or main_bid)
        if not conn.execute("SELECT 1 FROM chat_branches WHERE branch_id = ?", (parent_bid,)).fetchone():
            parent_bid = main_bid

        new_bid = f"{sid}::br_{secrets.token_hex(4)}"
        clean_label = str(branch_label or f"Branch from #{fork_mid}").strip()[:64]

        conn.execute(
            "INSERT INTO chat_branches (branch_id, session_id, parent_branch_id, fork_from_message_id, label, head_message_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (new_bid, sid, parent_bid, fork_mid, clean_label, fork_mid),
        )

        new_msg_id: Optional[int] = None
        if str(new_content or "").strip():
            r_str = str(new_role or "user").strip() or "user"
            body = str(new_content)
            tok_est = chat_store.estimate_tokens(body)
            cur = conn.execute(
                "INSERT INTO chat_messages (session_id, role, content, thought_trace, is_partial, token_est, parent_id, branch_id, updated_at) "
                "VALUES (?, ?, ?, ?, 0, ?, ?, ?, CURRENT_TIMESTAMP)",
                (sid, r_str, body, str(thought_trace or ""), tok_est, fork_mid, new_bid),
            )
            new_msg_id = int(cur.lastrowid)
            conn.execute("UPDATE chat_branches SET head_message_id = ? WHERE branch_id = ?", (new_msg_id, new_bid))
            conn.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))

    return {
        "ok": True,
        "session_id": sid,
        "branch_id": new_bid,
        "parent_branch_id": parent_bid,
        "fork_from_message_id": fork_mid,
        "label": clean_label,
        "head_message_id": new_msg_id or fork_mid,
        "new_message_id": new_msg_id,
    }


def append_branch_turn(
    db_path: Path | str,
    session_id: str,
    branch_id: str,
    role: str,
    content: str,
    *,
    parent_id: Optional[int] = None,
    thought_trace: str = "",
    is_partial: int = 0,
) -> Dict[str, Any]:
    """Appends a new turn onto `branch_id`, linking `parent_id` to the branch head with intact foreign keys."""
    sid = str(session_id or "session_main").strip() or "session_main"
    bid = str(branch_id or "").strip()

    with _open_fk_wal(db_path) as conn:
        ensure_conversation_tree_schema(conn)
        main_bid = _sync_linear_session_locked(conn, sid)
        if not bid or bid == "main":
            bid = main_bid

        brow = conn.execute(
            "SELECT branch_id, head_message_id FROM chat_branches WHERE branch_id = ? AND session_id = ?",
            (bid, sid),
        ).fetchone()
        if not brow:
            return {"ok": False, "error": f"Branch '{bid}' not found in session '{sid}'."}

        eff_parent = int(parent_id) if parent_id is not None else brow["head_message_id"]
        if eff_parent is not None:
            p_chk = conn.execute(
                "SELECT 1 FROM chat_messages WHERE id = ? AND session_id = ?",
                (eff_parent, sid),
            ).fetchone()
            if not p_chk:
                return {"ok": False, "error": f"Parent turn #{eff_parent} does not exist in session '{sid}'."}

        body = str(content or "")
        tok_est = chat_store.estimate_tokens(body)
        cur = conn.execute(
            "INSERT INTO chat_messages (session_id, role, content, thought_trace, is_partial, token_est, parent_id, branch_id, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (sid, str(role or "user"), body, str(thought_trace or ""), 1 if is_partial else 0, tok_est, eff_parent, bid),
        )
        new_id = int(cur.lastrowid)
        conn.execute("UPDATE chat_branches SET head_message_id = ? WHERE branch_id = ?", (new_id, bid))
        conn.execute("UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (sid,))

    return {
        "ok": True,
        "id": new_id,
        "session_id": sid,
        "branch_id": bid,
        "parent_id": eff_parent,
        "token_est": tok_est,
    }


def get_branch_timeline(
    db_path: Path | str,
    session_id: str,
    branch_id: str = "",
) -> Dict[str, Any]:
    """Reconstructs the exact root -> head ordered timeline for `branch_id` by walking `parent_id` links."""
    sid = str(session_id or "session_main").strip() or "session_main"
    with _open_fk_wal(db_path) as conn:
        ensure_conversation_tree_schema(conn)
        main_bid = _sync_linear_session_locked(conn, sid)
        bid = str(branch_id or "").strip()
        if not bid or bid == "main":
            bid = main_bid

        brow = conn.execute(
            "SELECT * FROM chat_branches WHERE branch_id = ? AND session_id = ?",
            (bid, sid),
        ).fetchone()
        if not brow:
            return {"ok": False, "error": f"Branch '{bid}' not found in session '{sid}'."}

        all_rows = conn.execute(
            "SELECT id, role, content, COALESCE(thought_trace, '') AS thought_trace, "
            "COALESCE(is_partial, 0) AS is_partial, COALESCE(token_est, 0) AS token_est, "
            "parent_id, branch_id, timestamp FROM chat_messages WHERE session_id = ?",
            (sid,),
        ).fetchall()

    by_id: Dict[int, Dict[str, Any]] = {}
    children_map: Dict[Optional[int], List[int]] = {}
    for r in all_rows:
        mid = int(r["id"])
        pid = int(r["parent_id"]) if r["parent_id"] is not None else None
        by_id[mid] = {
            "id": mid,
            "role": str(r["role"]),
            "content": str(r["content"]),
            "thought_trace": str(r["thought_trace"] or ""),
            "is_partial": bool(r["is_partial"]),
            "token_est": int(r["token_est"] or 0),
            "parent_id": pid,
            "branch_id": str(r["branch_id"] or main_bid),
            "timestamp": str(r["timestamp"] or ""),
        }
        children_map.setdefault(pid, []).append(mid)

    # Walk head -> root via parent_id links (cycle-protected)
    chain: List[Dict[str, Any]] = []
    visited = set()
    cur_id = int(brow["head_message_id"]) if brow["head_message_id"] is not None else None
    while cur_id is not None and cur_id in by_id and cur_id not in visited:
        visited.add(cur_id)
        node = dict(by_id[cur_id])
        siblings = sorted(children_map.get(node["parent_id"], []))
        node["sibling_ids"] = siblings
        node["sibling_index"] = siblings.index(cur_id) if cur_id in siblings else 0
        node["child_ids"] = sorted(children_map.get(cur_id, []))
        chain.append(node)
        cur_id = node["parent_id"]
    chain.reverse()

    return {
        "ok": True,
        "session_id": sid,
        "branch": dict(brow),
        "message_count": len(chain),
        "messages": chain,
    }


def get_conversation_tree(db_path: Path | str, session_id: str) -> Dict[str, Any]:
    """Returns the full branching graph (all branches, nodes, edges, and fork points) for `session_id`."""
    sid = str(session_id or "session_main").strip() or "session_main"
    with _open_fk_wal(db_path) as conn:
        ensure_conversation_tree_schema(conn)
        main_bid = _sync_linear_session_locked(conn, sid)
        branches = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM chat_branches WHERE session_id = ? ORDER BY created_at ASC, branch_id ASC",
                (sid,),
            ).fetchall()
        ]
        nodes = [
            {
                "id": int(r["id"]),
                "role": str(r["role"]),
                "preview": str(r["content"] or "")[:140],
                "parent_id": int(r["parent_id"]) if r["parent_id"] is not None else None,
                "branch_id": str(r["branch_id"] or main_bid),
                "is_partial": bool(r["is_partial"]),
                "token_est": int(r["token_est"] or 0),
                "timestamp": str(r["timestamp"] or ""),
            }
            for r in conn.execute(
                "SELECT id, role, content, parent_id, branch_id, COALESCE(is_partial, 0) AS is_partial, "
                "COALESCE(token_est, 0) AS token_est, timestamp "
                "FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
                (sid,),
            ).fetchall()
        ]

    children_by_parent: Dict[Optional[int], List[int]] = {}
    for n in nodes:
        children_by_parent.setdefault(n["parent_id"], []).append(n["id"])
    fork_points = {
        str(pid): cids
        for pid, cids in children_by_parent.items()
        if pid is not None and len(cids) > 1
    }

    return {
        "ok": True,
        "session_id": sid,
        "main_branch_id": main_bid,
        "branch_count": len(branches),
        "branches": branches,
        "node_count": len(nodes),
        "nodes": nodes,
        "fork_points": fork_points,
    }


# =============================================================================
# 2. SIDE-BY-SIDE SPLIT-CHAT DIFF EVALUATION (Concurrent Two-Provider Dispatch)
# =============================================================================
def _extract_tool_call_names(reply_text: str, native_tool_calls: List[Dict[str, Any]]) -> List[str]:
    names: List[str] = []
    for tc in (native_tool_calls or []):
        fn = (tc.get("function") or {}) if isinstance(tc, dict) else {}
        nm = str(fn.get("name") or "").strip()
        if nm:
            names.append(nm)
    for m in _WORKBENCH_CALL_RE.finditer(str(reply_text or "")):
        names.append(f"vault.{m.group(1)}")
    for m in _BRACKET_TOOL_RE.finditer(str(reply_text or "")):
        names.append(f"tag:{m.group(1).lower()}")
    return names


def _run_single_split_side(
    side_label: str,
    spec: Dict[str, Any],
    messages: List[Dict[str, Any]],
    *,
    max_tokens: int,
    temperature: float,
    top_p: float,
    sync_start: float,
    local_runner_fn: Optional[Callable[[List[Dict[str, Any]], int, float, float], Any]] = None,
) -> Dict[str, Any]:
    t_begin = time.perf_counter()
    first_tok_at: Optional[float] = None
    content_parts: List[str] = []
    reason_parts: List[str] = []
    tool_calls_by_idx: Dict[int, Dict[str, Any]] = {}
    reported_comp_toks = 0
    reported_prompt_toks = 0
    finish_reason = "stop"
    err_str = ""

    mode = str(spec.get("mode") or "provider").strip().lower()
    slot = dict(spec.get("slot") or spec)
    api_key = str(spec.get("api_key") or slot.get("api_key") or "")
    label = str(spec.get("label") or slot.get("label") or slot.get("provider") or side_label)

    try:
        if mode == "local_gguf" and callable(local_runner_fn):
            chunk_iter = local_runner_fn(messages, max_tokens, temperature, top_p)
        else:
            chunk_iter = provider_adapter.stream_provider_slot(
                slot,
                api_key,
                messages,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
            )

        for ch in chunk_iter:
            if not isinstance(ch, dict):
                continue
            u = ch.get("usage")
            if isinstance(u, dict):
                reported_prompt_toks = int(u.get("prompt_tokens") or reported_prompt_toks)
                reported_comp_toks = int(u.get("completion_tokens") or reported_comp_toks)
            choices = ch.get("choices") or []
            if not choices:
                continue
            c0 = choices[0]
            delta = c0.get("delta") or {}
            if c0.get("finish_reason"):
                finish_reason = str(c0["finish_reason"])
            txt = delta.get("content") or ""
            rtxt = delta.get("reasoning_content") or delta.get("reasoning") or ""
            tcs = delta.get("tool_calls") or []
            if (txt or rtxt or tcs) and first_tok_at is None:
                first_tok_at = time.perf_counter()
            if txt:
                content_parts.append(str(txt))
            if rtxt:
                reason_parts.append(str(rtxt))
            for tc in tcs:
                if not isinstance(tc, dict):
                    continue
                idx = int(tc.get("index", 0))
                cur = tool_calls_by_idx.setdefault(idx, {
                    "id": str(tc.get("id") or f"call_{idx}"),
                    "type": "function",
                    "function": {"name": "", "arguments": ""},
                })
                if tc.get("id"):
                    cur["id"] = str(tc["id"])
                fn = tc.get("function") or {}
                if fn.get("name"):
                    cur["function"]["name"] += str(fn["name"])
                if fn.get("arguments"):
                    cur["function"]["arguments"] += str(fn["arguments"])
    except Exception as exc:
        err_str = error_hub.scrub_secrets(f"{type(exc).__name__}: {exc}")

    t_end = time.perf_counter()
    reply = "".join(content_parts).strip()
    reasoning = "".join(reason_parts).strip()
    native_tcs = [tool_calls_by_idx[k] for k in sorted(tool_calls_by_idx.keys())]
    tool_names = _extract_tool_call_names(reply, native_tcs)

    elapsed_sec = max(0.001, t_end - t_begin)
    latency_ms = round(elapsed_sec * 1000.0, 2)
    ttft_ms = round((first_tok_at - sync_start) * 1000.0, 2) if first_tok_at is not None else latency_ms
    est_out = chat_store.estimate_tokens(reply + ("\n" + reasoning if reasoning else ""))
    out_toks = reported_comp_toks if reported_comp_toks > 0 else est_out
    tps = round(out_toks / elapsed_sec, 2) if out_toks > 0 else 0.0

    return {
        "ok": not bool(err_str),
        "side": side_label,
        "label": label,
        "provider": str(slot.get("provider") or mode),
        "model": str(slot.get("model") or ""),
        "reply": reply,
        "reasoning": reasoning,
        "tool_calls": native_tcs,
        "tool_call_names": tool_names,
        "tool_call_count": len(tool_names),
        "output_tokens": out_toks,
        "prompt_tokens": reported_prompt_toks,
        "latency_ms": latency_ms,
        "ttft_ms": ttft_ms,
        "tokens_per_sec": tps,
        "finish_reason": finish_reason,
        "error": err_str,
    }


def run_split_chat_diff(
    prompt: str,
    left_spec: Dict[str, Any],
    right_spec: Dict[str, Any],
    *,
    system_prompt: str = "",
    history_messages: Optional[Sequence[Dict[str, Any]]] = None,
    max_tokens: int = 512,
    temperature: float = 0.72,
    top_p: float = 0.95,
    local_runner_fn: Optional[Callable[[List[Dict[str, Any]], int, float, float], Any]] = None,
    db_path: Optional[Path | str] = None,
    session_id: str = "",
    save_as_branches: bool = False,
) -> Dict[str, Any]:
    """
    Concurrently dispatches one prompt to two providers (`left_spec` vs `right_spec`) and returns
    synchronized tok/s, latency, TTFT, tool-call diff counters, and text similarity diff.
    Optionally commits both responses as parallel sibling branches in SQLite.
    """
    msgs: List[Dict[str, Any]] = []
    if str(system_prompt or "").strip():
        msgs.append({"role": "system", "content": str(system_prompt).strip()})
    for h in (history_messages or ()):
        if isinstance(h, dict) and h.get("role") and h.get("content") is not None:
            msgs.append({"role": str(h["role"]), "content": str(h["content"])})
    msgs.append({"role": "user", "content": str(prompt or "")})

    sync_t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_left = pool.submit(
            _run_single_split_side,
            "left", left_spec, msgs,
            max_tokens=int(max_tokens), temperature=float(temperature), top_p=float(top_p),
            sync_start=sync_t0, local_runner_fn=local_runner_fn,
        )
        f_right = pool.submit(
            _run_single_split_side,
            "right", right_spec, msgs,
            max_tokens=int(max_tokens), temperature=float(temperature), top_p=float(top_p),
            sync_start=sync_t0, local_runner_fn=local_runner_fn,
        )
        left_res = f_left.result()
        right_res = f_right.result()

    wall_ms = round((time.perf_counter() - sync_t0) * 1000.0, 2)

    # Compute synchronized comparison & diff counters
    lat_delta = round(left_res["latency_ms"] - right_res["latency_ms"], 2)
    tps_delta = round(left_res["tokens_per_sec"] - right_res["tokens_per_sec"], 2)
    tok_delta = int(left_res["output_tokens"] - right_res["output_tokens"])
    if left_res["ok"] and right_res["ok"]:
        faster = "left" if left_res["latency_ms"] < right_res["latency_ms"] else ("right" if right_res["latency_ms"] < left_res["latency_ms"] else "tie")
    elif left_res["ok"]:
        faster = "left"
    elif right_res["ok"]:
        faster = "right"
    else:
        faster = "none"

    l_tools = list(left_res["tool_call_names"])
    r_tools = list(right_res["tool_call_names"])
    l_set, r_set = set(l_tools), set(r_tools)
    sim_ratio = round(difflib.SequenceMatcher(None, left_res["reply"], right_res["reply"]).ratio(), 4)
    diff_lines = list(
        difflib.unified_diff(
            left_res["reply"].splitlines(),
            right_res["reply"].splitlines(),
            fromfile=left_res["label"],
            tofile=right_res["label"],
            lineterm="",
            n=2,
        )
    )[:120]

    branch_records: Optional[Dict[str, Any]] = None
    if save_as_branches and db_path is not None and session_id:
        u_app = append_branch_turn(db_path, session_id, "main", "user", str(prompt or ""))
        if u_app.get("ok"):
            u_mid = int(u_app["id"])
            br_l = fork_from_turn(
                db_path, session_id, u_mid,
                branch_label=f"Split A: {left_res['label']}",
                new_role="assistant",
                new_content=left_res["reply"] or f"(Error: {left_res['error']})",
            )
            br_r = fork_from_turn(
                db_path, session_id, u_mid,
                branch_label=f"Split B: {right_res['label']}",
                new_role="assistant",
                new_content=right_res["reply"] or f"(Error: {right_res['error']})",
            )
            branch_records = {
                "prompt_message_id": u_mid,
                "left_branch_id": br_l.get("branch_id"),
                "right_branch_id": br_r.get("branch_id"),
            }

    return {
        "ok": bool(left_res["ok"] or right_res["ok"]),
        "wall_elapsed_ms": wall_ms,
        "left": left_res,
        "right": right_res,
        "diff": {
            "faster_provider": faster,
            "latency_delta_ms": lat_delta,
            "tps_delta": tps_delta,
            "token_delta": tok_delta,
            "text_similarity_ratio": sim_ratio,
            "tool_call_diff": {
                "left_tools": l_tools,
                "right_tools": r_tools,
                "shared_tools": sorted(l_set & r_set),
                "left_only_tools": sorted(l_set - r_set),
                "right_only_tools": sorted(r_set - l_set),
                "count_delta": len(l_tools) - len(r_tools),
            },
            "unified_diff": diff_lines,
        },
        "branches": branch_records,
    }


# =============================================================================
# 3. SELF-TEST (Multi-Branch FK Integrity + Concurrent Split-Chat Mock Diff)
# =============================================================================
def run_self_test() -> str:
    import tempfile
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    with tempfile.TemporaryDirectory(prefix="avs_conv_tree_selftest_") as td_s:
        db_p = Path(td_s) / "memory_core.db"

        # 1. Seed a linear 3-turn parent timeline on main branch
        with _open_fk_wal(db_p) as conn:
            ensure_conversation_tree_schema(conn)
            conn.execute("INSERT INTO chat_sessions (id, title) VALUES ('s1', 'Branch Test')")
        m1 = append_branch_turn(db_p, "s1", "main", "user", "Turn 1: Explain warp drives.")
        m2 = append_branch_turn(db_p, "s1", "main", "assistant", "Turn 2: Alcubierre metric summary.")
        m3 = append_branch_turn(db_p, "s1", "main", "user", "Turn 3 (main): Stick to hard physics.")
        m4 = append_branch_turn(db_p, "s1", "main", "assistant", "Turn 4 (main): Energy density constraints.")
        assert all(x["ok"] for x in (m1, m2, m3, m4))

        # 2. Fork from historical Turn #2 WITHOUT mutating the main timeline!
        f_alt = fork_from_turn(
            db_p, "s1", m2["id"],
            branch_label="Sci-Fi Alt",
            new_role="user",
            new_content="Turn 3 (fork): Rewrite it as a gritty sci-fi captain's log.",
        )
        assert f_alt["ok"]
        m4_alt = append_branch_turn(db_p, "s1", f_alt["branch_id"], "assistant", "Turn 4 (fork): Captain's Log Stardate 42...")
        assert m4_alt["ok"]

        # Verify parent main timeline is 100% untouched (4 turns) and fork branch shares Turn 1 & 2 then diverges!
        tl_main = get_branch_timeline(db_p, "s1", "main")
        tl_fork = get_branch_timeline(db_p, "s1", f_alt["branch_id"])
        assert tl_main["ok"] and tl_main["message_count"] == 4
        assert tl_fork["ok"] and tl_fork["message_count"] == 4
        assert [m["id"] for m in tl_main["messages"][:2]] == [m1["id"], m2["id"]]
        assert [m["id"] for m in tl_fork["messages"][:2]] == [m1["id"], m2["id"]]
        assert tl_main["messages"][2]["content"] != tl_fork["messages"][2]["content"]
        assert "hard physics" in tl_main["messages"][2]["content"]
        assert "captain's log" in tl_fork["messages"][2]["content"]

        # Verify tree fork_points detects Turn #2 has 2 children and SQLite PRAGMA foreign_key_check == 0!
        tree = get_conversation_tree(db_p, "s1")
        assert tree["branch_count"] == 2 and str(m2["id"]) in tree["fork_points"]
        assert len(tree["fork_points"][str(m2["id"])]) == 2
        fk = verify_tree_foreign_keys(db_p)
        assert fk["ok"] and fk["violation_count"] == 0, fk

        # 3. Concurrent Side-by-Side Split-Chat Diff against two mock providers (Local KoboldCpp vs BYOK Cloud)!
        if provider_adapter.HAS_REQUESTS:
            class _SplitMockHandler(BaseHTTPRequestHandler):
                def log_message(self, fmt, *args):
                    pass

                def do_POST(self):
                    ln = int(self.headers.get("Content-Length") or 0)
                    _ = self.rfile.read(ln) if ln > 0 else b""
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    if self.path.startswith("/local"):
                        time.sleep(0.06)
                        frames = [
                            'data: {"choices":[{"delta":{"content":"Local reply using vault.weather(\\"Posadas\\")"}}]}\n\n',
                            'data: {"choices":[{"delta":{},"finish_reason":"stop"}],"usage":{"prompt_tokens":10,"completion_tokens":12}}\n\n',
                            'data: [DONE]\n\n',
                        ]
                    else:
                        time.sleep(0.02)
                        frames = [
                            'data: {"choices":[{"delta":{"content":"Cloud reply calling native tool","tool_calls":[{"index":0,"id":"call_1","type":"function","function":{"name":"web_search","arguments":"{\\"q\\":\\"Posadas\\"}"}}]}}]}\n\n',
                            'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}],"usage":{"prompt_tokens":10,"completion_tokens":16}}\n\n',
                            'data: [DONE]\n\n',
                        ]
                    for fr in frames:
                        self.wfile.write(fr.encode("utf-8"))
                        self.wfile.flush()

            httpd = ThreadingHTTPServer(("127.0.0.1", 0), _SplitMockHandler)
            port = httpd.server_address[1]
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            try:
                sp = run_split_chat_diff(
                    "Check Posadas weather",
                    {"provider": "koboldcpp", "label": "Local KoboldCpp", "base_url": f"http://127.0.0.1:{port}/local/v1", "model": "gemma-4-E4B"},
                    {"provider": "openai", "label": "BYOK Cloud", "base_url": f"http://127.0.0.1:{port}/cloud/v1", "model": "gpt-4o-mini", "api_key": "sk-test"},
                    db_path=db_p,
                    session_id="s1",
                    save_as_branches=True,
                )
                assert sp["ok"] and sp["left"]["ok"] and sp["right"]["ok"], sp
                assert sp["left"]["tokens_per_sec"] > 0 and sp["right"]["tokens_per_sec"] > 0
                assert sp["diff"]["faster_provider"] == "right"
                tcd = sp["diff"]["tool_call_diff"]
                assert "vault.weather" in tcd["left_only_tools"] and "web_search" in tcd["right_only_tools"]
                assert sp["branches"] and sp["branches"]["left_branch_id"] != sp["branches"]["right_branch_id"]
                assert verify_tree_foreign_keys(db_p)["ok"]
            finally:
                httpd.shutdown()
                httpd.server_close()

    return "CONVERSATION_TREE_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.conversation_tree selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
