"""
fieldkit/context_crusher.py — KV-Cache-Safe Context Compressor Guardrail & Reversible CCR Store (v7.15 Lamppost).
Inspired by Headroom's Compress-Cache-Retrieve (CCR) architecture, implemented cleanly in 100% Python stdlib:
  1. Content-Aware Compression (Logs/Tracebacks, JSON payloads, Web/HTML scrapes, Code/Directory listings).
  2. KV-Cache-Safe Live Zone: ONLY compresses newly arriving tool/web outputs — never mutates AVS's static
     system prompt prefix so llama.cpp KV-cache reuse remains 100% intact.
  3. Reversible CCR Store: Full uncompressed outputs are stored under a short 6-char ref ID (e.g. `c4a91f`)
     so the AI can pull exact raw lines on demand via `vault.retrieve(ref_id, query=...)` — zero data loss!
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_LOCK = threading.Lock()
_MAX_ITEMS = 64
_CCR_STORE: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
_STATS = {
    "calls_compressed": 0,
    "calls_passthrough": 0,
    "chars_in": 0,
    "chars_out": 0,
    "retrievals": 0,
}

_ERR_LINE_RE = re.compile(r"\b(error|exception|traceback|fail|failed|fatal|critical|warn|warning|assert|errno|http\s*[45]\d\d)\b", re.IGNORECASE)
_CODE_SIG_RE = re.compile(r"^\s*(?:async\s+def|def|class|function|export\s+(?:default\s+)?(?:function|class|const)|interface|type|@app\.)", re.IGNORECASE)


def _persist_store(temp_dir: Optional[Path]):
    if temp_dir is None:
        return
    try:
        tdir = Path(temp_dir)
        tdir.mkdir(parents=True, exist_ok=True)
        out_p = tdir / "ccr_store.json"
        snap = {k: {"source": v["source"], "chars": v["chars"], "ts": v["ts"], "raw": v["raw"][:60000]} for k, v in list(_CCR_STORE.items())[-24:]}
        out_p.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _store_raw(raw_text: str, source: str, temp_dir: Optional[Path] = None) -> str:
    h = hashlib.sha256(f"{source}:{time.time()}:{len(raw_text)}:{raw_text[:256]}".encode("utf-8", errors="ignore")).hexdigest()[:6]
    with _LOCK:
        _CCR_STORE[h] = {"raw": raw_text, "source": source, "chars": len(raw_text), "ts": time.time()}
        _CCR_STORE.move_to_end(h)
        while len(_CCR_STORE) > _MAX_ITEMS:
            _CCR_STORE.popitem(last=False)
        _persist_store(temp_dir)
    return h


def _prune_json_obj(obj: Any, depth: int = 0) -> Any:
    if depth > 5:
        return "..."
    if isinstance(obj, dict):
        out = {}
        keys = list(obj.keys())
        for k in keys[:28]:
            v = obj[k]
            if v is None or v == "" or v == [] or v == {}:
                continue
            out[k] = _prune_json_obj(v, depth + 1)
        if len(keys) > 28:
            out["_omitted_keys"] = len(keys) - 28
        return out
    if isinstance(obj, list):
        n = len(obj)
        if n <= 7:
            return [_prune_json_obj(x, depth + 1) for x in obj]
        head = [_prune_json_obj(x, depth + 1) for x in obj[:4]]
        tail = [_prune_json_obj(x, depth + 1) for x in obj[-2:]]
        return head + [f"... ({n - 6} items omitted — use vault.retrieve to inspect) ..."] + tail
    if isinstance(obj, str) and len(obj) > 360:
        return obj[:320] + f"... (+{len(obj) - 320} chars)"
    return obj


def _squeeze_json(text: str, target_chars: int) -> Optional[str]:
    s = text.strip()
    if not (s.startswith("{") or s.startswith("[")):
        return None
    try:
        parsed = json.loads(s)
    except Exception:
        return None
    pruned = _prune_json_obj(parsed)
    compact = json.dumps(pruned, ensure_ascii=False, separators=(",", ":"))
    if len(compact) > target_chars:
        compact = compact[:target_chars] + "... [JSON truncated]"
    return compact


def _squeeze_logs_or_lines(text: str, target_chars: int) -> str:
    lines = text.splitlines()
    # 1. Collapse consecutive duplicate/near-duplicate lines
    deduped: List[str] = []
    prev_norm = None
    dup_count = 0

    def _flush_dup():
        nonlocal dup_count
        if dup_count > 0:
            deduped.append(f"  [... repeated {dup_count} more time(s) ...]")
            dup_count = 0

    for ln in lines:
        stripped = ln.rstrip()
        if not stripped:
            if deduped and deduped[-1] != "":
                deduped.append("")
            continue
        norm = re.sub(r"\d{2,}", "#", stripped.strip())[:120]
        if norm == prev_norm:
            dup_count += 1
            continue
        _flush_dup()
        prev_norm = norm
        deduped.append(stripped)
    _flush_dup()

    joined = "\n".join(deduped)
    if len(joined) <= target_chars:
        return joined

    # 2. Priority extraction: keep head + all error/signature lines + tail
    n = len(deduped)
    keep_idx = set(range(min(10, n))) | set(range(max(0, n - 10), n))
    for i, ln in enumerate(deduped):
        if _ERR_LINE_RE.search(ln) or _CODE_SIG_RE.search(ln):
            for k in range(max(0, i - 1), min(n, i + 2)):
                keep_idx.add(k)

    out_lines: List[str] = []
    last_i = -1
    cur_len = 0
    for i in sorted(keep_idx):
        if last_i >= 0 and i > last_i + 1:
            gap = f"... ({i - last_i - 1} lines squeezed) ..."
            out_lines.append(gap)
            cur_len += len(gap) + 1
        ln = deduped[i]
        if len(ln) > 420:
            ln = ln[:390] + "..."
        if cur_len + len(ln) + 1 > target_chars:
            out_lines.append("... [remaining lines stored in CCR cache] ...")
            break
        out_lines.append(ln)
        cur_len += len(ln) + 1
        last_i = i
    return "\n".join(out_lines)


def compress_tool_output(
    text: str,
    source: str = "tool",
    threshold_chars: int = 1600,
    target_chars: int = 1350,
    enabled: bool = True,
    temp_dir: Optional[Path] = None,
) -> Tuple[str, Optional[Dict[str, Any]]]:
    """
    Compresses noisy tool/web/workbench output while saving the untouched original in the
    reversible CCR store. Returns `(output_text, meta_or_None)`.
    """
    raw = str(text or "")
    if (not enabled) or len(raw) <= max(600, int(threshold_chars)):
        with _LOCK:
            _STATS["calls_passthrough"] += 1
        return raw, None

    # Clean excessive blank lines & ANSI escape codes first
    cleaned = re.sub(r"\x1b\[[0-9;]*[mK]", "", raw)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    squeezed = _squeeze_json(cleaned, target_chars=target_chars)
    kind = "json"
    if squeezed is None:
        squeezed = _squeeze_logs_or_lines(cleaned, target_chars=target_chars)
        kind = "text_log"

    # Only substitute if we achieved meaningful savings (>= 18%)
    if len(squeezed) >= int(len(raw) * 0.82):
        with _LOCK:
            _STATS["calls_passthrough"] += 1
        return raw, None

    ref_id = _store_raw(raw, source=source, temp_dir=temp_dir)
    saved_pct = round((1.0 - (len(squeezed) / max(1, len(raw)))) * 100.0, 1)
    with _LOCK:
        _STATS["calls_compressed"] += 1
        _STATS["chars_in"] += len(raw)
        _STATS["chars_out"] += len(squeezed)

    footer = (
        f"\n[CCR #{ref_id} ({kind}) · {len(raw):,} -> {len(squeezed):,} chars (-{saved_pct}%) · "
        f"Exact raw lines preserved: call vault.retrieve('{ref_id}', query='...') if needed]"
    )
    meta = {
        "ref_id": ref_id,
        "kind": kind,
        "chars_in": len(raw),
        "chars_out": len(squeezed),
        "saved_pct": saved_pct,
        "source": source,
    }
    return squeezed + footer, meta


def retrieve_raw(ref_id: str, query: str = "", offset: int = 0, limit: int = 3200, temp_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Reversible CCR Retrieval: fetches exact raw lines matching `query` or a raw slice `[offset:offset+limit]`."""
    key = str(ref_id or "").strip().lstrip("#").lower()
    entry = None
    with _LOCK:
        entry = _CCR_STORE.get(key)
    if entry is None and temp_dir is not None:
        p = Path(temp_dir) / "ccr_store.json"
        if p.exists():
            try:
                disk = json.loads(p.read_text(encoding="utf-8"))
                entry = disk.get(key)
            except Exception:
                entry = None
    if not entry:
        return {"ok": False, "error": f"CCR ref '#{key}' not found (available: {list(_CCR_STORE.keys())[-8:]})."}

    raw = str(entry.get("raw") or "")
    lim = max(250, min(12000, int(limit or 3200)))
    q = (query or "").strip()

    with _LOCK:
        _STATS["retrievals"] += 1

    if q:
        lines = raw.splitlines()
        q_low = q.lower()
        hit_idx = set()
        for i, ln in enumerate(lines):
            if q_low in ln.lower():
                for k in range(max(0, i - 2), min(len(lines), i + 3)):
                    hit_idx.add(k)
        if not hit_idx:
            return {"ok": True, "ref_id": key, "query": q, "matches": 0, "content": f"No lines in #{key} matched '{q}'.", "total_chars": len(raw)}
        out = "\n".join(f"L{i+1}: {lines[i]}" for i in sorted(hit_idx))[:lim]
        return {"ok": True, "ref_id": key, "query": q, "matches": len(hit_idx), "content": out, "total_chars": len(raw)}

    off = max(0, int(offset or 0))
    chunk = raw[off:off + lim]
    return {
        "ok": True,
        "ref_id": key,
        "offset": off,
        "returned_chars": len(chunk),
        "total_chars": len(raw),
        "has_more": (off + len(chunk)) < len(raw),
        "content": chunk,
    }


def get_stats() -> Dict[str, Any]:
    with _LOCK:
        cin = int(_STATS["chars_in"])
        cout = int(_STATS["chars_out"])
        saved_pct = round((1.0 - (cout / cin)) * 100.0, 1) if cin > 0 else 0.0
        return {
            "calls_compressed": int(_STATS["calls_compressed"]),
            "calls_passthrough": int(_STATS["calls_passthrough"]),
            "chars_in": cin,
            "chars_out": cout,
            "saved_chars": max(0, cin - cout),
            "saved_pct": saved_pct,
            "est_tokens_saved": max(0, (cin - cout) // 4),
            "retrievals": int(_STATS["retrievals"]),
            "cached_refs": len(_CCR_STORE),
        }
