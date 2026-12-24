"""
fieldkit/vt_cache.py — SQLite WAL 48-Hour VirusTotal Hash Cache & Offline Queue (v9.1.0 Compass).
100% Python Standard Library (backed by fieldkit.sqlite_wal).
"""
from __future__ import annotations

import json
import random
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from fieldkit import sqlite_wal

DEFAULT_TTL_SEC = 48 * 3600
VT_API_BASE = "https://www.virustotal.com/api/v3/files/"


def get_vt_db_path(base_dir: Path) -> Path:
    d = Path(base_dir).resolve() / "stock_vault"
    d.mkdir(parents=True, exist_ok=True)
    return d / "vt_cache.db"


def _init_db(base_dir: Path) -> Path:
    db_p = get_vt_db_path(base_dir)
    with sqlite_wal.open_wal_connection(db_p) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS vt_verdicts (
                   sha256 TEXT PRIMARY KEY,
                   verdict TEXT NOT NULL,
                   malicious INTEGER NOT NULL DEFAULT 0,
                   suspicious INTEGER NOT NULL DEFAULT 0,
                   harmless INTEGER NOT NULL DEFAULT 0,
                   undetected INTEGER NOT NULL DEFAULT 0,
                   permalink TEXT DEFAULT '',
                   file_name TEXT DEFAULT '',
                   fetched_at REAL NOT NULL,
                   ttl_sec REAL NOT NULL DEFAULT 172800,
                   raw_json TEXT DEFAULT '{}'
               )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS vt_offline_queue (
                   sha256 TEXT PRIMARY KEY,
                   file_name TEXT DEFAULT '',
                   reason TEXT DEFAULT 'offline',
                   attempts INTEGER NOT NULL DEFAULT 0,
                   next_retry_at REAL NOT NULL DEFAULT 0,
                   enqueued_at REAL NOT NULL
               )"""
        )
    return db_p


def get_cached_verdict(
    base_dir: Path,
    sha256: str,
    *,
    ttl_sec: float = DEFAULT_TTL_SEC,
    allow_stale: bool = False,
) -> Optional[Dict[str, Any]]:
    sha = str(sha256 or "").strip().lower()
    if not sha:
        return None
    db_p = _init_db(base_dir)
    now = time.time()
    with sqlite_wal.open_wal_connection(db_p) as conn:
        row = conn.execute("SELECT * FROM vt_verdicts WHERE sha256 = ?", (sha,)).fetchone()
    if not row:
        return None
    age = max(0.0, now - float(row["fetched_at"] or 0.0))
    eff_ttl = float(ttl_sec or row["ttl_sec"] or DEFAULT_TTL_SEC)
    stale = age > eff_ttl
    if stale and not allow_stale:
        return None
    return {
        "ok": True,
        "cached": True,
        "stale": stale,
        "age_sec": round(age, 1),
        "sha256": sha,
        "verdict": str(row["verdict"] or "UNKNOWN"),
        "malicious": int(row["malicious"] or 0),
        "suspicious": int(row["suspicious"] or 0),
        "harmless": int(row["harmless"] or 0),
        "undetected": int(row["undetected"] or 0),
        "permalink": str(row["permalink"] or ""),
        "file_name": str(row["file_name"] or ""),
        "fetched_at": float(row["fetched_at"] or 0.0),
    }


def store_verdict(
    base_dir: Path,
    sha256: str,
    verdict_dict: Dict[str, Any],
    *,
    ttl_sec: float = DEFAULT_TTL_SEC,
    file_name: str = "",
) -> Dict[str, Any]:
    sha = str(sha256 or "").strip().lower()
    db_p = _init_db(base_dir)
    now = time.time()
    with sqlite_wal.open_wal_connection(db_p) as conn:
        conn.execute(
            """INSERT INTO vt_verdicts
               (sha256, verdict, malicious, suspicious, harmless, undetected, permalink, file_name, fetched_at, ttl_sec, raw_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(sha256) DO UPDATE SET
                   verdict=excluded.verdict,
                   malicious=excluded.malicious,
                   suspicious=excluded.suspicious,
                   harmless=excluded.harmless,
                   undetected=excluded.undetected,
                   permalink=excluded.permalink,
                   file_name=excluded.file_name,
                   fetched_at=excluded.fetched_at,
                   ttl_sec=excluded.ttl_sec,
                   raw_json=excluded.raw_json""",
            (
                sha,
                str(verdict_dict.get("verdict") or "UNKNOWN"),
                int(verdict_dict.get("malicious") or 0),
                int(verdict_dict.get("suspicious") or 0),
                int(verdict_dict.get("harmless") or 0),
                int(verdict_dict.get("undetected") or 0),
                str(verdict_dict.get("permalink") or f"https://www.virustotal.com/gui/file/{sha}"),
                str(file_name or verdict_dict.get("file_name") or ""),
                now,
                float(ttl_sec or DEFAULT_TTL_SEC),
                json.dumps(verdict_dict, ensure_ascii=False),
            ),
        )
        conn.execute("DELETE FROM vt_offline_queue WHERE sha256 = ?", (sha,))
    return verdict_dict


def enqueue_hash(base_dir: Path, sha256: str, file_name: str = "", reason: str = "offline", backoff_sec: float = 0.0) -> Dict[str, Any]:
    sha = str(sha256 or "").strip().lower()
    db_p = _init_db(base_dir)
    now = time.time()
    next_at = now + max(0.0, float(backoff_sec or 0.0))
    with sqlite_wal.open_wal_connection(db_p) as conn:
        row = conn.execute("SELECT attempts FROM vt_offline_queue WHERE sha256 = ?", (sha,)).fetchone()
        attempts = (int(row["attempts"]) + 1) if row else 0
        conn.execute(
            """INSERT INTO vt_offline_queue (sha256, file_name, reason, attempts, next_retry_at, enqueued_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(sha256) DO UPDATE SET
                   file_name=excluded.file_name,
                   reason=excluded.reason,
                   attempts=excluded.attempts,
                   next_retry_at=excluded.next_retry_at""",
            (sha, str(file_name or ""), str(reason or "offline"), attempts, next_at, now),
        )
    return {"ok": True, "queued": True, "sha256": sha, "reason": reason, "attempts": attempts, "next_retry_at": next_at}


def _query_vt_api_live(sha256: str, api_key: str, timeout: float = 12.0) -> Dict[str, Any]:
    sha = str(sha256 or "").strip().lower()
    req = urllib.request.Request(
        f"{VT_API_BASE}{sha}",
        headers={"x-apikey": api_key, "Accept": "application/json", "User-Agent": "AetherVaultStudio/9.1.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        stats = (((data.get("data") or {}).get("attributes") or {}).get("last_analysis_stats") or {})
        mal = int(stats.get("malicious") or 0)
        susp = int(stats.get("suspicious") or 0)
        harm = int(stats.get("harmless") or 0)
        undet = int(stats.get("undetected") or 0)
        verdict = "MALICIOUS" if mal > 0 else ("SUSPICIOUS" if susp > 0 else "CLEAN")
        return {
            "ok": True,
            "cached": False,
            "sha256": sha,
            "verdict": verdict,
            "malicious": mal,
            "suspicious": susp,
            "harmless": harm,
            "undetected": undet,
            "permalink": f"https://www.virustotal.com/gui/file/{sha}",
        }
    except urllib.error.HTTPError as he:
        if he.code == 404:
            return {
                "ok": True,
                "cached": False,
                "sha256": sha,
                "verdict": "NOT_FOUND",
                "malicious": 0,
                "suspicious": 0,
                "harmless": 0,
                "undetected": 0,
                "permalink": f"https://www.virustotal.com/gui/file/{sha}",
            }
        if he.code == 429:
            return {"ok": False, "rate_limited": True, "status_code": 429, "error": "HTTP 429 VirusTotal rate limit exceeded."}
        return {"ok": False, "status_code": he.code, "error": f"VirusTotal HTTP {he.code}"}
    except Exception as exc:
        return {"ok": False, "network_error": True, "error": str(exc)}


def lookup_hash_with_cache(
    sha256: str,
    api_key: str = "",
    base_dir: Optional[Path] = None,
    file_name: str = "",
    offline_mode: bool = False,
    *,
    ttl_sec: float = DEFAULT_TTL_SEC,
    allow_cached_offline: bool = True,
    force_refresh: bool = False,
    live_fetcher: Optional[Callable[[str, str], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    sha = str(sha256 or "").strip().lower()
    if not sha:
        return {"ok": False, "error": "Missing SHA-256 hash."}

    if base_dir is not None and not force_refresh:
        hit = get_cached_verdict(base_dir, sha, ttl_sec=ttl_sec, allow_stale=False)
        if hit is not None:
            return hit

    if offline_mode or not str(api_key or "").strip():
        if base_dir is not None and allow_cached_offline:
            stale_hit = get_cached_verdict(base_dir, sha, ttl_sec=ttl_sec, allow_stale=True)
            if stale_hit is not None:
                return stale_hit
        reason = "offline" if offline_mode else "missing_api_key"
        if base_dir is not None:
            q = enqueue_hash(base_dir, sha, file_name=file_name, reason=reason)
            return {
                "ok": True,
                "queued": True,
                "cached": False,
                "sha256": sha,
                "verdict": "QUEUED",
                "reason": reason,
                "attempts": q["attempts"],
            }
        return {"ok": False, "queued": False, "error": f"VirusTotal skipped ({reason})."}

    fetcher = live_fetcher or _query_vt_api_live
    res = fetcher(sha, str(api_key).strip())
    if res.get("ok"):
        if base_dir is not None:
            store_verdict(base_dir, sha, res, ttl_sec=ttl_sec, file_name=file_name)
        return res

    if res.get("rate_limited") or res.get("network_error"):
        if base_dir is not None:
            backoff = min(3600.0, 30.0 + random.uniform(1.0, 5.0))
            enqueue_hash(base_dir, sha, file_name=file_name, reason="rate_limited" if res.get("rate_limited") else "network_error", backoff_sec=backoff)
            res["queued"] = True
    return res


def drain_offline_queue(
    base_dir: Path,
    api_key: str,
    *,
    offline_mode: bool = False,
    max_items: int = 4,
    on_malicious: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    live_fetcher: Optional[Callable[[str, str], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    db_p = _init_db(base_dir)
    if offline_mode or not str(api_key or "").strip():
        st = get_vt_queue_status(base_dir)
        return {"ok": False, "drained": 0, "remaining": st["queued_count"], "error": "Offline mode active or VirusTotal API key not configured."}

    now = time.time()
    with sqlite_wal.open_wal_connection(db_p) as conn:
        rows = conn.execute(
            "SELECT sha256, file_name, attempts FROM vt_offline_queue WHERE next_retry_at <= ? ORDER BY enqueued_at ASC LIMIT ?",
            (now, max(1, int(max_items))),
        ).fetchall()

    drained = 0
    results: List[Dict[str, Any]] = []
    for r in rows:
        sha = str(r["sha256"])
        fname = str(r["file_name"] or "")
        attempts = int(r["attempts"] or 0)
        res = lookup_hash_with_cache(
            sha,
            api_key=api_key,
            base_dir=base_dir,
            file_name=fname,
            offline_mode=False,
            force_refresh=True,
            live_fetcher=live_fetcher,
        )
        results.append(res)
        if res.get("ok") and not res.get("queued"):
            drained += 1
            if res.get("verdict") == "MALICIOUS" and callable(on_malicious):
                try:
                    on_malicious(sha, res)
                except Exception:
                    pass
        elif res.get("rate_limited"):
            backoff = min(3600.0, 30.0 * (2 ** min(attempts, 6)) + random.uniform(1.0, 8.0))
            enqueue_hash(base_dir, sha, file_name=fname, reason="rate_limited", backoff_sec=backoff)
            break

    st = get_vt_queue_status(base_dir)
    return {"ok": True, "drained": drained, "remaining": st["queued_count"], "results": results}


def get_vt_queue_status(base_dir: Path) -> Dict[str, Any]:
    db_p = _init_db(base_dir)
    with sqlite_wal.open_wal_connection(db_p) as conn:
        cached_cnt = int(conn.execute("SELECT COUNT(*) FROM vt_verdicts").fetchone()[0])
        mal_cnt = int(conn.execute("SELECT COUNT(*) FROM vt_verdicts WHERE verdict = 'MALICIOUS'").fetchone()[0])
        queued_rows = conn.execute(
            "SELECT sha256, file_name, reason, attempts, next_retry_at, enqueued_at FROM vt_offline_queue ORDER BY enqueued_at ASC LIMIT 50"
        ).fetchall()
    return {
        "ok": True,
        "db_path": str(db_p),
        "ttl_hours": round(DEFAULT_TTL_SEC / 3600.0, 1),
        "cached_count": cached_cnt,
        "malicious_count": mal_cnt,
        "queued_count": len(queued_rows),
        "queued_items": [dict(r) for r in queued_rows],
    }


def run_self_test() -> str:
    with tempfile.TemporaryDirectory(prefix="avs_vt_cache_test_") as td:
        base = Path(td)
        sha = "a" * 64
        q_res = lookup_hash_with_cache(sha, api_key="", base_dir=base, file_name="demo.py", offline_mode=True)
        assert q_res.get("ok") and q_res.get("queued") is True
        st = get_vt_queue_status(base)
        assert st["queued_count"] == 1
        dr = drain_offline_queue(
            base,
            "vt_demo_key",
            offline_mode=False,
            live_fetcher=lambda s, k: {"ok": True, "sha256": s, "verdict": "CLEAN", "malicious": 0, "suspicious": 0, "harmless": 60, "undetected": 5},
        )
        assert dr["ok"] and dr["drained"] == 1 and dr["remaining"] == 0
        hit = get_cached_verdict(base, sha)
        assert hit and hit["verdict"] == "CLEAN" and hit["cached"] is True
    return "VT_CACHE_SELFTEST_OK"
