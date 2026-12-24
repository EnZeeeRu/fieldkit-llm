"""
fieldkit/workspace_rag.py — Isolated Per-Workspace RAG Stores (SQLite WAL + FTS5 + Sparse TF Vectors)
& Secret-Stripped Bundled Model Presets (AetherVault Studio v9.1.0 Compass).
100% Python Standard Library (backed by fieldkit.sqlite_wal).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fieldkit import sqlite_wal

DEFAULT_WORKSPACE_ID = "default"
_TOKEN_RE = re.compile(r"[A-Za-z0-9_]{2,}")
_SECRET_KEY_HINTS = ("api_key", "apikey", "secret", "token", "password", "passwd", "bearer", "private_key", "authorization")


def normalize_workspace_id(raw_id: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw_id or "").strip()).strip("_-").lower()
    return clean[:48] if clean else DEFAULT_WORKSPACE_ID


def normalize_preset_id(raw_id: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw_id or "").strip()).strip("_-").lower()
    return clean[:48]


def split_rag_chunks(content: str, chunk_size: int = 900, overlap: int = 140) -> List[str]:
    text = str(content or "").strip()
    if not text:
        return []
    csize = max(120, int(chunk_size or 900))
    ov = max(0, min(csize // 2, int(overlap or 140)))
    chunks: List[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(n, start + csize)
        if end < n:
            cut = text.rfind("\n", start + csize // 2, end)
            if cut < 0:
                cut = text.rfind(" ", start + csize // 2, end)
            if cut > start:
                end = cut
        ch = text[start:end].strip()
        if ch:
            chunks.append(ch)
        if end >= n:
            break
        start = max(start + 1, end - ov)
    return chunks


def _build_normalized_tf_vector(text: str) -> Dict[str, float]:
    counts: Dict[str, int] = {}
    for tok in _TOKEN_RE.findall(str(text or "").lower()):
        counts[tok] = counts.get(tok, 0) + 1
    if not counts:
        return {}
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    return {k: round(v / norm, 5) for k, v in counts.items()}


def _cosine_sparse(v1: Dict[str, float], v2: Dict[str, float]) -> float:
    if not v1 or not v2:
        return 0.0
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    return sum(val * v2.get(k, 0.0) for k, val in v1.items())


def _strip_secrets_recursive(obj: Any) -> Any:
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if any(h in kl for h in _SECRET_KEY_HINTS):
                continue
            out[k] = _strip_secrets_recursive(v)
        return out
    if isinstance(obj, list):
        return [_strip_secrets_recursive(x) for x in obj]
    return obj


class WorkspaceRAGManager:
    def __init__(self, base_dir: Path, code_dir: Optional[Path] = None):
        self.base_dir = Path(base_dir).resolve()
        self.code_dir = Path(code_dir).resolve() if code_dir is not None else Path(__file__).resolve().parent.parent
        self.workspaces_dir = self.base_dir / "workspaces"
        self.presets_dir = self.base_dir / "presets"
        self.stock_presets_dir = self.code_dir / "fieldkit" / "presets"
        self.workspaces_dir.mkdir(parents=True, exist_ok=True)
        self.presets_dir.mkdir(parents=True, exist_ok=True)
        self._fts5_supported = self._probe_fts5()
        self.create_workspace(DEFAULT_WORKSPACE_ID, name="Default Workspace", description="Primary isolated workspace RAG store.")

    def _probe_fts5(self) -> bool:
        try:
            conn = sqlite3.connect(":memory:")
            conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x)")
            conn.close()
            return True
        except Exception:
            return False

    def _workspace_dir(self, workspace_id: str) -> Path:
        wid = normalize_workspace_id(workspace_id)
        d = (self.workspaces_dir / wid).resolve()
        if self.workspaces_dir.resolve() not in d.parents:
            raise ValueError(f"Invalid workspace_id: {workspace_id}")
        return d

    def _workspace_db_path(self, workspace_id: str) -> Path:
        return self._workspace_dir(workspace_id) / "rag_index.db"

    def _init_workspace_db(self, workspace_id: str) -> Path:
        wid = normalize_workspace_id(workspace_id)
        wdir = self._workspace_dir(wid)
        wdir.mkdir(parents=True, exist_ok=True)
        db_p = wdir / "rag_index.db"
        with sqlite_wal.open_wal_connection(db_p) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS rag_documents (
                       doc_name TEXT PRIMARY KEY,
                       workspace_id TEXT NOT NULL,
                       content_sha256 TEXT NOT NULL,
                       chunk_count INTEGER NOT NULL DEFAULT 0,
                       metadata_json TEXT NOT NULL DEFAULT '{}',
                       updated_at TEXT NOT NULL
                   )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS rag_chunks (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       workspace_id TEXT NOT NULL,
                       doc_name TEXT NOT NULL,
                       chunk_index INTEGER NOT NULL,
                       content TEXT NOT NULL,
                       vector_json TEXT NOT NULL DEFAULT '{}',
                       token_est INTEGER NOT NULL DEFAULT 1,
                       UNIQUE(workspace_id, doc_name, chunk_index)
                   )"""
            )
            if self._fts5_supported:
                conn.execute(
                    """CREATE VIRTUAL TABLE IF NOT EXISTS rag_fts USING fts5(
                           content,
                           doc_name UNINDEXED,
                           workspace_id UNINDEXED,
                           chunk_id UNINDEXED
                       )"""
                )
        return db_p

    def create_workspace(self, workspace_id: str, name: str = "", description: str = "") -> Dict[str, Any]:
        wid = normalize_workspace_id(workspace_id)
        wdir = self._workspace_dir(wid)
        wdir.mkdir(parents=True, exist_ok=True)
        meta_p = wdir / "workspace.json"
        if meta_p.exists():
            try:
                meta = json.loads(meta_p.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        else:
            meta = {"created_at": time.strftime("%Y-%m-%d %H:%M:%S")}
        meta["workspace_id"] = wid
        meta["name"] = str(name or meta.get("name") or wid.replace("_", " ").title())[:80]
        meta["description"] = str(description if description else meta.get("description") or "")[:240]
        meta["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        meta_p.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        db_p = self._init_workspace_db(wid)
        return {"ok": True, "workspace_id": wid, "workspace": meta, "db_path": str(db_p)}

    def list_workspaces(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        if not self.workspaces_dir.exists():
            return out
        for sub in sorted(self.workspaces_dir.iterdir()):
            if not sub.is_dir() or sub.name.startswith("_"):
                continue
            wid = normalize_workspace_id(sub.name)
            meta_p = sub / "workspace.json"
            meta: Dict[str, Any] = {"workspace_id": wid, "name": wid.title(), "description": ""}
            if meta_p.is_file():
                try:
                    meta.update(json.loads(meta_p.read_text(encoding="utf-8")))
                except Exception:
                    pass
            db_p = sub / "rag_index.db"
            doc_cnt = 0
            chunk_cnt = 0
            if db_p.is_file():
                try:
                    with sqlite_wal.open_wal_connection(db_p) as conn:
                        doc_cnt = int(conn.execute("SELECT COUNT(*) FROM rag_documents").fetchone()[0])
                        chunk_cnt = int(conn.execute("SELECT COUNT(*) FROM rag_chunks").fetchone()[0])
                except Exception:
                    pass
            meta["doc_count"] = doc_cnt
            meta["chunk_count"] = chunk_cnt
            out.append(meta)
        return out

    def delete_workspace(self, workspace_id: str) -> Dict[str, Any]:
        wid = normalize_workspace_id(workspace_id)
        if wid == DEFAULT_WORKSPACE_ID:
            return {"ok": False, "error": "Cannot delete the default workspace."}
        wdir = self._workspace_dir(wid)
        if not wdir.exists():
            return {"ok": False, "error": f"Workspace '{wid}' not found."}
        shutil.rmtree(wdir)
        return {"ok": True, "deleted": wid}

    def ingest_document(
        self,
        workspace_id: str,
        doc_name: str,
        content: str,
        *,
        chunk_size: int = 900,
        overlap: int = 140,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        wid = normalize_workspace_id(workspace_id)
        dname = Path(str(doc_name or "note.txt")).name
        text = str(content or "").strip()
        if not text:
            return {"ok": False, "error": "Document content cannot be empty."}
        self.create_workspace(wid)
        db_p = self._init_workspace_db(wid)
        chunks = split_rag_chunks(text, chunk_size=chunk_size, overlap=overlap)
        csha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        now_s = time.strftime("%Y-%m-%d %H:%M:%S")
        with sqlite_wal.open_wal_connection(db_p) as conn:
            conn.execute("DELETE FROM rag_chunks WHERE workspace_id = ? AND doc_name = ?", (wid, dname))
            if self._fts5_supported:
                conn.execute("DELETE FROM rag_fts WHERE workspace_id = ? AND doc_name = ?", (wid, dname))
            for idx, ch in enumerate(chunks):
                vec = _build_normalized_tf_vector(ch)
                tok_est = max(1, len(ch) // 4)
                cur = conn.execute(
                    "INSERT INTO rag_chunks (workspace_id, doc_name, chunk_index, content, vector_json, token_est) VALUES (?, ?, ?, ?, ?, ?)",
                    (wid, dname, idx, ch, json.dumps(vec, separators=(",", ":")), tok_est),
                )
                cid = int(cur.lastrowid)
                if self._fts5_supported:
                    conn.execute(
                        "INSERT INTO rag_fts (content, doc_name, workspace_id, chunk_id) VALUES (?, ?, ?, ?)",
                        (ch, dname, wid, cid),
                    )
            conn.execute(
                """INSERT INTO rag_documents (doc_name, workspace_id, content_sha256, chunk_count, metadata_json, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(doc_name) DO UPDATE SET
                       content_sha256=excluded.content_sha256,
                       chunk_count=excluded.chunk_count,
                       metadata_json=excluded.metadata_json,
                       updated_at=excluded.updated_at""",
                (dname, wid, csha, len(chunks), json.dumps(metadata or {}, ensure_ascii=False), now_s),
            )
        return {"ok": True, "workspace_id": wid, "doc_name": dname, "chunk_count": len(chunks), "content_sha256": csha}

    def query_workspace(self, workspace_id: str, query: str, top_k: int = 5) -> Dict[str, Any]:
        wid = normalize_workspace_id(workspace_id)
        q = str(query or "").strip()
        k = max(1, min(30, int(top_k or 5)))
        db_p = self._workspace_db_path(wid)
        if not db_p.is_file() or not q:
            return {"ok": True, "workspace_id": wid, "query": q, "results": []}

        q_vec = _build_normalized_tf_vector(q)
        fts_scores: Dict[int, float] = {}
        with sqlite_wal.open_wal_connection(db_p) as conn:
            if self._fts5_supported and q_vec:
                fts_q = " OR ".join(f'"{t}"' for t in list(q_vec.keys())[:12])
                try:
                    for r in conn.execute(
                        "SELECT chunk_id, bm25(rag_fts) AS rank FROM rag_fts WHERE rag_fts MATCH ? AND workspace_id = ? ORDER BY rank LIMIT ?",
                        (fts_q, wid, k * 4),
                    ).fetchall():
                        cid = int(r["chunk_id"])
                        bm = abs(float(r["rank"] or 0.0))
                        fts_scores[cid] = 1.0 / (1.0 + bm)
                except Exception:
                    pass
            rows = conn.execute(
                "SELECT id, doc_name, chunk_index, content, vector_json, token_est FROM rag_chunks WHERE workspace_id = ?",
                (wid,),
            ).fetchall()

        scored: List[Dict[str, Any]] = []
        q_low = q.lower()
        for r in rows:
            cid = int(r["id"])
            try:
                c_vec = json.loads(r["vector_json"] or "{}")
            except Exception:
                c_vec = {}
            cos = _cosine_sparse(q_vec, c_vec)
            fts_s = fts_scores.get(cid, 0.0)
            substr_bonus = 0.25 if q_low in str(r["content"]).lower() else 0.0
            score = round(0.65 * cos + 0.35 * fts_s + substr_bonus, 4)
            if score > 0.0:
                scored.append(
                    {
                        "chunk_id": cid,
                        "workspace_id": wid,
                        "doc_name": str(r["doc_name"]),
                        "chunk_index": int(r["chunk_index"]),
                        "content": str(r["content"]),
                        "token_est": int(r["token_est"] or 1),
                        "score": score,
                    }
                )
        scored.sort(key=lambda x: x["score"], reverse=True)
        return {"ok": True, "workspace_id": wid, "query": q, "results": scored[:k]}

    def _preset_path(self, preset_id: str) -> Path:
        pid = normalize_preset_id(preset_id)
        if not pid:
            raise ValueError("Invalid preset ID.")
        p = (self.presets_dir / f"{pid}.json").resolve()
        if self.presets_dir.resolve() not in p.parents:
            raise ValueError("Invalid preset path.")
        return p

    def _stock_preset_path(self, preset_id: str) -> Optional[Path]:
        pid = normalize_preset_id(preset_id)
        if not pid or not self.stock_presets_dir.exists():
            return None
        p = (self.stock_presets_dir / f"{pid}.json").resolve()
        if self.stock_presets_dir.resolve() not in p.parents:
            return None
        return p if p.is_file() else None

    def _normalize_preset_payload(self, payload: Dict[str, Any], source: str = "custom") -> Dict[str, Any]:
        p = _strip_secrets_recursive(dict(payload or {}))
        name = str(p.get("name") or p.get("id") or "").strip()
        pid = normalize_preset_id(str(p.get("id") or name))
        if not pid:
            raise ValueError("Preset name or id is required.")
        allowed_tools = p.get("allowed_tools") or p.get("allowed_tools_scope") or []
        if isinstance(allowed_tools, str):
            allowed_tools = [x.strip() for x in allowed_tools.split(",") if x.strip()]
        elif not isinstance(allowed_tools, list):
            allowed_tools = []
        allowed_branches = p.get("allowed_branches")
        if isinstance(allowed_branches, str):
            allowed_branches = [x.strip().lower() for x in allowed_branches.split(",") if x.strip()]
        elif isinstance(allowed_branches, list):
            allowed_branches = [str(x).strip().lower() for x in allowed_branches if str(x).strip()]
        else:
            allowed_branches = []

        sampler = dict(p.get("sampler") or p.get("sampling") or p.get("active_samplers") or {})
        for k, caster in (("temperature", float), ("top_p", float), ("top_k", int), ("min_p", float), ("repeat_penalty", float), ("max_tokens", int), ("n_ctx", int)):
            if k in p and k not in sampler and p[k] is not None:
                try:
                    sampler[k] = caster(p[k])
                except Exception:
                    pass

        pol_prof = str(p.get("policy_profile") or ("chill" if str(p.get("workspace_mode") or "") == "roleplay" else "balanced")).strip().lower()
        if pol_prof not in ("chill", "balanced", "fortress", "custom_experimental"):
            pol_prof = "balanced"
        exp_custom = bool(p.get("experimental_custom", pol_prof == "custom_experimental"))

        return {
            "id": pid,
            "name": (name or pid)[:80],
            "icon": str(p.get("icon") or ("🎛️" if source == "custom" else "⚡"))[:8],
            "category": str(p.get("category") or ("master" if source == "stock" else "custom"))[:24],
            "order": int(p.get("order") or (900 if source == "custom" else 50)),
            "source": source,
            "description": str(p.get("description") or "")[:280],
            "workspace_id": normalize_workspace_id(str(p.get("workspace_id") or DEFAULT_WORKSPACE_ID)),
            "workspace_mode": str(p.get("workspace_mode") or "assistant").strip() or "assistant",
            "policy_profile": pol_prof,
            "workbench_trust": "full_pc" if str(p.get("workbench_trust") or "").strip().lower() == "full_pc" else "safe_auto",
            "speed_preset": str(p.get("speed_preset") or "balanced").strip() or "balanced",
            "experimental_custom": exp_custom,
            "allowed_branches": allowed_branches,
            "allowed_tools": [str(x).strip() for x in allowed_tools if str(x).strip()],
            "model": str(p.get("model") or "").strip(),
            "fallback_models": [str(x).strip() for x in (p.get("fallback_models") or []) if str(x).strip()] if isinstance(p.get("fallback_models"), list) else [],
            "enable_thinking": p.get("enable_thinking") if isinstance(p.get("enable_thinking"), bool) else None,
            "strip_prior_thinking": bool(p.get("strip_prior_thinking", True)),
            "assistant_roleplay_balance": max(0, min(100, int(p.get("assistant_roleplay_balance") if p.get("assistant_roleplay_balance") is not None else (85 if str(p.get("workspace_mode") or "") in ("roleplay", "worldbuilder") else 25)))),
            "system_prompt": str(p.get("system_prompt") or ""),
            "sampler": {
                "temperature": float(sampler.get("temperature", 0.72)),
                "top_p": float(sampler.get("top_p", 0.95)),
                "top_k": int(sampler.get("top_k", 64)),
                "min_p": float(sampler.get("min_p", 0.08)),
                "repeat_penalty": float(sampler.get("repeat_penalty", 1.12)),
                "max_tokens": int(sampler.get("max_tokens", 1024)),
                "n_ctx": int(sampler.get("n_ctx", 4096)),
            },
            "guardrails": dict(p.get("guardrails") or {}) if isinstance(p.get("guardrails"), dict) else {},
            "updated_at": str(p.get("updated_at") or time.strftime("%Y-%m-%d %H:%M:%S")),
        }

    def get_preset(self, preset_id: str) -> Optional[Dict[str, Any]]:
        pid = normalize_preset_id(preset_id)
        if not pid:
            return None
        custom_p = self._preset_path(pid)
        if custom_p.is_file():
            try:
                return self._normalize_preset_payload(json.loads(custom_p.read_text(encoding="utf-8")), source="custom")
            except Exception:
                pass
        stock_p = self._stock_preset_path(pid)
        if stock_p is not None:
            try:
                return self._normalize_preset_payload(json.loads(stock_p.read_text(encoding="utf-8")), source="stock")
            except Exception:
                pass
        return None

    def list_presets(self) -> List[Dict[str, Any]]:
        merged: Dict[str, Dict[str, Any]] = {}
        if self.stock_presets_dir.exists():
            for jf in sorted(self.stock_presets_dir.glob("*.json")):
                try:
                    data = json.loads(jf.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        norm = self._normalize_preset_payload(data, source="stock")
                        merged[norm["id"]] = norm
                except Exception:
                    pass
        if self.presets_dir.exists():
            for jf in sorted(self.presets_dir.glob("*.json")):
                try:
                    data = json.loads(jf.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        norm = self._normalize_preset_payload(data, source="custom")
                        merged[norm["id"]] = norm
                except Exception:
                    pass
        return sorted(merged.values(), key=lambda x: (int(x.get("order", 900)), str(x.get("name", "")).lower()))

    def save_preset(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            clean = self._normalize_preset_payload(payload, source="custom")
        except ValueError as ve:
            return {"ok": False, "error": str(ve)}
        clean["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        dest = self._preset_path(clean["id"])
        dest.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        return {"ok": True, "preset_id": clean["id"], "preset": clean}

    def export_preset_json(self, preset_id: str) -> Dict[str, Any]:
        data = self.get_preset(preset_id)
        if data is None:
            return {"ok": False, "error": f"Preset '{preset_id}' not found."}
        return {"ok": True, "preset_id": data["id"], "preset": data, "json_text": json.dumps(data, indent=2, ensure_ascii=False)}

    def import_preset_json(self, raw_or_dict: Any) -> Dict[str, Any]:
        if isinstance(raw_or_dict, str):
            data = json.loads(raw_or_dict)
        elif isinstance(raw_or_dict, dict):
            data = raw_or_dict
        else:
            return {"ok": False, "error": "Invalid preset JSON payload."}
        if not isinstance(data, dict):
            return {"ok": False, "error": "Preset JSON must be an object."}
        return self.save_preset(data)

    def apply_preset_to_config(self, preset_id: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
        preset = self.get_preset(preset_id)
        if preset is None:
            return {"ok": False, "error": f"Preset '{preset_id}' not found."}
        wid = normalize_workspace_id(str(preset.get("workspace_id") or DEFAULT_WORKSPACE_ID))
        self.create_workspace(wid)
        cfg["active_preset"] = str(preset["id"])
        cfg["active_workspace"] = wid
        if preset.get("workspace_mode"):
            cfg["workspace_mode"] = str(preset["workspace_mode"])
        cfg["policy_profile"] = str(preset.get("policy_profile") or "balanced")
        cfg["experimental_custom"] = bool(preset.get("experimental_custom", False))
        cfg["allowed_branches"] = list(preset.get("allowed_branches") or [])
        cfg["workbench_trust"] = str(preset.get("workbench_trust") or "safe_auto")
        if preset.get("speed_preset"):
            cfg["speed_preset"] = str(preset["speed_preset"])
        cfg["preset_system_prompt"] = str(preset.get("system_prompt") or "")
        tools_scope = list(preset.get("allowed_tools") or [])
        cfg["preset_allowed_tools"] = tools_scope
        cfg["allowed_tools_scope"] = tools_scope
        sampler = preset.get("sampler") if isinstance(preset.get("sampler"), dict) else {}
        if sampler.get("n_ctx"):
            cfg["local_ctx_size"] = int(sampler["n_ctx"])
        cfg["preset_sampler"] = dict(sampler)
        cfg["active_samplers"] = dict(sampler)
        if preset.get("fallback_models"):
            cfg["preset_fallback_models"] = list(preset["fallback_models"])
        if preset.get("enable_thinking") is not None:
            cfg["enable_thinking"] = bool(preset["enable_thinking"])
        if preset.get("assistant_roleplay_balance") is not None:
            cfg["assistant_roleplay_balance"] = max(0, min(100, int(preset["assistant_roleplay_balance"])))
        if isinstance(preset.get("guardrails"), dict) and preset["guardrails"]:
            g_cur = dict(cfg.get("guardrails") or {})
            g_cur.update(preset["guardrails"])
            cfg["guardrails"] = g_cur
        return {"ok": True, "applied": preset["id"], "preset": preset}

    def reset_preset_to_stock(self, preset_id: str, cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """1-click reset: removes any custom override for a stock Master Preset and re-applies stock defaults."""
        pid = normalize_preset_id(preset_id or "everyday_companion") or "everyday_companion"
        custom_p = self._preset_path(pid)
        if custom_p.is_file() and self._stock_preset_path(pid) is not None:
            custom_p.unlink()
        if self._stock_preset_path(pid) is None:
            pid = "everyday_companion"
        if cfg is not None:
            res = self.apply_preset_to_config(pid, cfg)
            res["reset_to_stock"] = True
            return res
        preset = self.get_preset(pid)
        return {"ok": preset is not None, "reset_to_stock": True, "preset_id": pid, "preset": preset}

    def delete_preset(self, preset_id: str) -> Dict[str, Any]:
        dest = self._preset_path(preset_id)
        if not dest.is_file():
            if self._stock_preset_path(preset_id) is not None:
                return {"ok": False, "error": f"Cannot delete built-in Master Preset '{preset_id}' (use Reset instead)."}
            return {"ok": False, "error": f"Preset '{preset_id}' not found."}
        dest.unlink()
        return {"ok": True, "deleted": normalize_preset_id(preset_id)}


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    dot = sum(float(a[i]) * float(b[i]) for i in range(n))
    na = sum(float(a[i]) ** 2 for i in range(n)) ** 0.5
    nb = sum(float(b[i]) ** 2 for i in range(n)) ** 0.5
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / (na * nb)


def _fetch_remote_embeddings(texts: List[str], embed_url: str, bearer_token: str = "", timeout: float = 4.0) -> Optional[List[List[float]]]:
    url = str(embed_url or "").strip().rstrip("/")
    if not url:
        return None
    if not url.endswith("/embeddings"):
        url = url + "/embeddings"
    import urllib.request
    req_body = json.dumps({"input": texts[:32], "model": "fieldkit-embed"}).encode("utf-8")
    hdrs = {"Content-Type": "application/json"}
    if bearer_token:
        hdrs["Authorization"] = f"Bearer {bearer_token}"
    try:
        req = urllib.request.Request(url, data=req_body, headers=hdrs, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        rows = data.get("data") or []
        vecs = [r.get("embedding") for r in rows if isinstance(r, dict) and isinstance(r.get("embedding"), list)]
        return vecs if len(vecs) == len(texts[:32]) else None
    except Exception:
        return None


def query_hybrid_semantic(
    mgr: "WorkspaceRAGManager",
    workspace_id: str,
    query: str,
    *,
    embed_url: str = "",
    bearer_token: str = "",
    limit: int = 6,
) -> Dict[str, Any]:
    """Pairs FTS5/BM25 lookup with optional Desktop `/v1/embeddings` vector reranking (0 ms overhead when disabled)."""
    base = mgr.query_workspace(workspace_id, query, limit=max(limit * 2, 10))
    rows = list(base.get("results") or [])
    if not embed_url or not rows:
        return {**base, "hybrid_vector": False, "results": rows[:limit]}
    texts = [str(query)] + [str(r.get("snippet") or r.get("content") or r.get("doc_name") or "")[:600] for r in rows]
    vecs = _fetch_remote_embeddings(texts, embed_url, bearer_token=bearer_token)
    if not vecs or len(vecs) < 2:
        return {**base, "hybrid_vector": False, "results": rows[:limit]}
    qv = vecs[0]
    scored = []
    for idx, r in enumerate(rows):
        sim = _cosine_similarity(qv, vecs[idx + 1])
        scored.append((round(sim, 4), idx, {**r, "vector_score": round(sim, 4)}))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return {**base, "hybrid_vector": True, "results": [t[2] for t in scored[:limit]]}


def build_workspace_overview(mgr: "WorkspaceRAGManager", workspace_id: str) -> Dict[str, Any]:
    """Generates a compact Workspace Overview digest (docs, chunk counts, presets) for ECO-01."""
    wid = str(workspace_id or "default").strip() or "default"
    docs = mgr.list_documents(wid) if hasattr(mgr, "list_documents") else []
    full_text_docs = [d.get("doc_name") or d.get("name") for d in docs if isinstance(d, dict) and d.get("always_full_text")]
    return {
        "ok": True,
        "workspace_id": wid,
        "doc_count": len(docs),
        "always_full_text_docs": full_text_docs,
        "summary": f"Workspace '{wid}' tracks {len(docs)} document(s) ({len(full_text_docs)} pinned full-text).",
    }


def lint_lore_and_memory(memory_rows: List[Dict[str, Any]], lore_entries: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Flags duplicate facts, category contradictions, and empty/orphan lore entries (ECO-01)."""
    seen_facts: Dict[str, int] = {}
    cat_vals: Dict[str, List[Tuple[int, str]]] = {}
    duplicates: List[Dict[str, Any]] = []
    contradictions: List[Dict[str, Any]] = []
    orphans: List[Dict[str, Any]] = []
    for row in memory_rows or []:
        rid = int(row.get("id") or 0)
        cat = str(row.get("category") or "general").strip().lower()
        fact = str(row.get("fact") or "").strip()
        norm = " ".join(fact.lower().split())
        if not norm:
            orphans.append({"source": "memory", "id": rid, "reason": "Empty memory fact"})
            continue
        if norm in seen_facts:
            duplicates.append({"id": rid, "dup_of": seen_facts[norm], "fact": fact[:100]})
        else:
            seen_facts[norm] = rid
        if cat in ("user_name", "user_location", "preferred_language", "ai_name", "timezone"):
            prev = cat_vals.setdefault(cat, [])
            if prev and prev[0][1].lower() != norm:
                contradictions.append({"category": cat, "first_id": prev[0][0], "first": prev[0][1][:80], "second_id": rid, "second": fact[:80]})
            prev.append((rid, fact))
    for ent in lore_entries or []:
        keys = ent.get("keys") or []
        content = str(ent.get("content") or "").strip()
        if not keys or not content:
            orphans.append({"source": "lore", "id": ent.get("id") or ent.get("name") or "?", "reason": "Missing trigger keys or empty content"})
    return {
        "ok": True,
        "issue_count": len(duplicates) + len(contradictions) + len(orphans),
        "duplicates": duplicates,
        "contradictions": contradictions,
        "orphans": orphans,
    }


def run_self_test() -> str:
    with tempfile.TemporaryDirectory(prefix="avs_ws_rag_test_") as td:
        mgr = WorkspaceRAGManager(Path(td))
        mgr.create_workspace("alpha", name="Alpha")
        mgr.create_workspace("beta", name="Beta")
        mgr.ingest_document("alpha", "secret_alpha.md", "Zyrkathia orbital forge runs on sapphire relays.")
        mgr.ingest_document("beta", "secret_beta.md", "Crimson lighthouse beacon watches the southern reef.")
        res_a = mgr.query_workspace("alpha", "sapphire relays")
        res_b = mgr.query_workspace("beta", "sapphire relays")
        assert len(res_a["results"]) >= 1 and res_a["results"][0]["doc_name"] == "secret_alpha.md"
        assert len(res_b["results"]) == 0, f"Cross-workspace leak detected: {res_b}"

        # Stock ArVOS Master Presets check
        all_p = {p["id"]: p for p in mgr.list_presets()}
        for req_id in ("everyday_companion", "roleplay_lore", "pc_operator", "cloud_research", "legacy_low_spec"):
            assert req_id in all_p, f"Missing stock Master Preset: {req_id}"
        assert all_p["roleplay_lore"]["policy_profile"] == "chill"
        assert all_p["roleplay_lore"]["sampler"]["temperature"] == 1.0

        # Custom override + secret strip + 1-click Reset to Stock
        saved = mgr.save_preset({"name": "Test Preset", "workspace_id": "alpha", "api_key": "SHOULD_BE_STRIPPED", "temperature": 0.9, "policy_profile": "custom_experimental", "experimental_custom": True})
        assert saved["ok"] and "api_key" not in json.dumps(saved["preset"]) and saved["preset"]["experimental_custom"] is True
        exp = mgr.export_preset_json(saved["preset_id"])
        assert exp["ok"] and "SHOULD_BE_STRIPPED" not in exp["json_text"]
        cfg: Dict[str, Any] = {}
        app_res = mgr.apply_preset_to_config(saved["preset_id"], cfg)
        assert app_res["ok"] and cfg["active_workspace"] == "alpha" and cfg["experimental_custom"] is True
        rst = mgr.reset_preset_to_stock("everyday_companion", cfg)
        assert rst["ok"] and cfg["active_preset"] == "everyday_companion" and cfg["experimental_custom"] is False
    return "WORKSPACE_RAG_SELFTEST_OK"
