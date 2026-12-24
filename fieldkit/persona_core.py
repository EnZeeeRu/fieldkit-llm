"""
fieldkit/persona_core.py — PersonaCore v2.0.0 Optional Plug-In Cartridge (MIT License).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.

Streamlined, automated SillyTavern-blueprint engine built natively on top of Fieldkit LLM's
existing wings (FieldOS Workbench, Custom Modes, Ruffle Vibe & Memory Graph):
  - Multi-Persona Library (`custom_personas/*.json`) with Alternate Greetings & Macros (`{{char}}`, `{{user}}`)
  - Pure-Stdlib SillyTavern Character Card V2 & V3 (`.png` tEXt chunks + `.json`) Import & Export
  - Automated Token-Budgeted World Info / Lorebook (Keyword + Secondary AND + 1-Hop Recursive + MemoryGraph)
  - KV-Prefix-Safe Depth-Injected Author's Note (Per-Persona / Per-Session)
  - Streamlined Group Chat Natural-Order Speaker Director (Mention Scan + Talkativeness Weighting)
  - Ruffle Opt-In Roleplay Mood/Vibe Engine (strictly OFF in Assistant mode)
"""
from __future__ import annotations

import base64
import datetime
import json
import re
import struct
import time
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fieldkit import memory_graph as avs_mem_graph
from fieldkit import mode_kit as avs_mode_kit
from fieldkit import vibe_state as avs_vibe

PERSONA_CORE_VERSION = "2.0.0"
MAX_CUSTOM_MODES = 64
MAX_PERSONA_CARDS = 128
MAX_LORE_ENTRIES = 256
PNG_SIG = b"\x89PNG\r\n\x1a\n"

STOCK_MINI_MODES: List[Dict[str, Any]] = [
    {
        "id": "assistant",
        "name": "Assistant (Default)",
        "icon": "tool",
        "base_engine": "assistant",
        "temperature": 0.65,
        "top_p": 0.9,
        "description": "Sharp, grounded local workstation assistant (Ruffle vibe strictly OFF).",
        "system_prompt": "",
        "vibe_enabled": False,
        "source": "stock",
    },
    {
        "id": "roleplay",
        "name": "Companion / Roleplay",
        "icon": "persona",
        "base_engine": "roleplay",
        "temperature": 0.85,
        "top_p": 0.95,
        "description": "Expressive storytelling & companion mode with opt-in Ruffle homeostatic mood.",
        "system_prompt": "Stay expressive, natural, and in-character. Respect user boundaries and memory continuity.",
        "vibe_enabled": True,
        "source": "stock",
    },
]


def _slugify_id(raw: str, fallback: str = "persona") -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(raw or "").strip().lower()).strip("_")
    return (clean[:48] or fallback)


def expand_persona_macros(text: str, *, char_name: str = "Fieldkit", user_name: str = "Creator") -> str:
    """Expands SillyTavern-compatible macros (`{{char}}`, `{{user}}`, `{{date}}`, `{{time}}`, `{{weekday}}`)."""
    raw = str(text or "")
    if "{{" not in raw and "<" not in raw:
        return raw
    now = datetime.datetime.now()
    reps = (
        ("{{char}}", str(char_name or "Fieldkit")),
        ("{{CHAR}}", str(char_name or "Fieldkit")),
        ("<BOT>", str(char_name or "Fieldkit")),
        ("{{user}}", str(user_name or "Creator")),
        ("{{USER}}", str(user_name or "Creator")),
        ("<USER>", str(user_name or "Creator")),
        ("{{date}}", now.strftime("%Y-%m-%d")),
        ("{{time}}", now.strftime("%H:%M")),
        ("{{weekday}}", now.strftime("%A")),
    )
    out = raw
    for k, v in reps:
        if k in out:
            out = out.replace(k, v)
    return out


def normalize_lore_entry(raw: Dict[str, Any], idx: int = 0) -> Dict[str, Any]:
    """Normalizes a SillyTavern World Info / Fieldkit Lorebook entry into canonical schema."""
    d = raw if isinstance(raw, dict) else {}
    raw_keys = d.get("keys") if isinstance(d.get("keys"), list) else str(d.get("keys") or d.get("key") or "").split(",")
    raw_sec = d.get("secondary_keys") if isinstance(d.get("secondary_keys"), list) else str(d.get("secondary_keys") or "").split(",")
    keys = [str(k).strip() for k in raw_keys if str(k).strip()][:24]
    sec_keys = [str(k).strip() for k in raw_sec if str(k).strip()][:16]
    return {
        "id": _slugify_id(str(d.get("id") or d.get("uid") or f"entry_{idx + 1}"), f"entry_{idx + 1}"),
        "title": str(d.get("title") or d.get("comment") or d.get("name") or (keys[0] if keys else f"Lore #{idx + 1}")).strip()[:120],
        "keys": keys,
        "secondary_keys": sec_keys,
        "content": str(d.get("content") or "").strip()[:4000],
        "enabled": bool(d.get("enabled", True)),
        "constant": bool(d.get("constant", False)),
        "selective": bool(d.get("selective", False)),
        "priority": int(d.get("priority") if d.get("priority") is not None else d.get("insertion_order", 100)),
        "case_sensitive": bool(d.get("case_sensitive", False)),
    }


def normalize_persona_card(raw: Dict[str, Any], fallback_id: str = "persona") -> Dict[str, Any]:
    """Normalizes any Fieldkit PersonaCore card or imported CCv2/v3 payload into canonical schema."""
    d = raw if isinstance(raw, dict) else {}
    name = str(d.get("name") or d.get("ai_name") or "Fieldkit").strip()[:80] or "Fieldkit"
    pid = _slugify_id(str(d.get("id") or fallback_id or name), "persona")
    alts_raw = d.get("alternate_greetings")
    alts = [str(g).strip() for g in alts_raw if str(g).strip()][:12] if isinstance(alts_raw, list) else []
    tags_raw = d.get("tags")
    tags = [str(t).strip() for t in tags_raw if str(t).strip()][:24] if isinstance(tags_raw, list) else []
    lore_raw = d.get("lorebook_entries") if isinstance(d.get("lorebook_entries"), list) else []
    lore = [normalize_lore_entry(e, i) for i, e in enumerate(lore_raw[:MAX_LORE_ENTRIES]) if isinstance(e, dict)]
    depth = max(1, min(6, int(d.get("author_note_depth") or 2)))
    budget_pct = max(5, min(40, int(d.get("lore_budget_pct") or 20)))
    return {
        "id": pid,
        "name": name,
        "description": str(d.get("description") or "").strip()[:8000],
        "personality": str(d.get("personality") or "").strip()[:4000],
        "scenario": str(d.get("scenario") or "").strip()[:4000],
        "first_mes": str(d.get("first_mes") or d.get("greeting_message") or "").strip()[:4000],
        "alternate_greetings": alts,
        "mes_example": str(d.get("mes_example") or "").strip()[:4000],
        "system_prompt": str(d.get("system_prompt") or d.get("persona_prompt") or "").strip()[:8000],
        "post_history_instructions": str(d.get("post_history_instructions") or "").strip()[:2000],
        "author_note": str(d.get("author_note") or "").strip()[:2000],
        "author_note_depth": depth,
        "lore_budget_pct": budget_pct,
        "default_mode": str(d.get("default_mode") or "roleplay").strip().lower() or "roleplay",
        "voice_profile": str(d.get("voice_profile") or "").strip()[:64],
        "vibe_enabled": bool(d.get("vibe_enabled", False)),
        "talkativeness": max(0.05, min(1.0, float(d.get("talkativeness") if d.get("talkativeness") is not None else 0.6))),
        "avatar_url": str(d.get("avatar_url") or "").strip()[:300],
        "creator": str(d.get("creator") or "").strip()[:80],
        "creator_notes": str(d.get("creator_notes") or "").strip()[:2000],
        "tags": tags,
        "lorebook_entries": lore,
        "updated_at": float(d.get("updated_at") or time.time()),
    }


def _personas_dir(base_dir: Path) -> Path:
    return Path(base_dir).resolve() / "custom_personas"


def list_persona_cards(base_dir: Path) -> List[Dict[str, Any]]:
    pdir = _personas_dir(base_dir)
    if not pdir.is_dir():
        return []
    out: List[Dict[str, Any]] = []
    for jf in sorted(pdir.glob("*.json"))[:MAX_PERSONA_CARDS]:
        if jf.name.startswith("_"):
            continue
        try:
            raw = json.loads(jf.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                out.append(normalize_persona_card(raw, fallback_id=jf.stem))
        except Exception:
            continue
    return out


def get_persona_card(base_dir: Path, persona_id: str) -> Optional[Dict[str, Any]]:
    pid = _slugify_id(persona_id, "")
    if not pid:
        return None
    fp = _personas_dir(base_dir) / f"{pid}.json"
    if not fp.is_file():
        return None
    try:
        raw = json.loads(fp.read_text(encoding="utf-8"))
        return normalize_persona_card(raw, fallback_id=pid) if isinstance(raw, dict) else None
    except Exception:
        return None


def save_persona_card(base_dir: Path, card_data: Dict[str, Any]) -> Dict[str, Any]:
    norm = normalize_persona_card(card_data)
    norm["updated_at"] = time.time()
    pdir = _personas_dir(base_dir)
    pdir.mkdir(parents=True, exist_ok=True)
    fp = pdir / f"{norm['id']}.json"
    tmp = pdir / f".{norm['id']}.json.tmp"
    tmp.write_text(json.dumps(norm, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(fp)
    return norm


def delete_persona_card(base_dir: Path, persona_id: str) -> Dict[str, Any]:
    pid = _slugify_id(persona_id, "")
    fp = _personas_dir(base_dir) / f"{pid}.json"
    if not pid or not fp.is_file():
        return {"ok": False, "error": f"Persona '{persona_id}' not found."}
    fp.unlink()
    return {"ok": True, "deleted": pid}


def compose_core_persona_directive(card: Dict[str, Any], *, user_name: str = "Creator") -> str:
    """Compiles a structured PersonaCore card into a crisp, high-signal directive for CORE_PERSONA.txt."""
    c = normalize_persona_card(card)
    parts: List[str] = []
    if c["system_prompt"]:
        parts.append(c["system_prompt"])
    if c["description"]:
        parts.append(f"[Character Description: {c['name']}]\n{c['description']}")
    if c["personality"]:
        parts.append(f"[Personality]\n{c['personality']}")
    if c["scenario"]:
        parts.append(f"[Scenario]\n{c['scenario']}")
    if c["mes_example"]:
        parts.append(f"[Example Dialogue]\n{c['mes_example']}")
    compiled = "\n\n".join(p for p in parts if p.strip())
    return expand_persona_macros(compiled, char_name=c["name"], user_name=user_name)


def extract_png_text_chunks(png_bytes: bytes) -> Dict[str, str]:
    """Pure-stdlib PNG tEXt / iTXt chunk reader for SillyTavern Character Card V2 (`chara`) & V3 (`ccv3`)."""
    if not png_bytes or not png_bytes.startswith(PNG_SIG):
        return {}
    chunks: Dict[str, str] = {}
    pos = 8
    limit = len(png_bytes)
    for _ in range(4096):
        if pos + 12 > limit:
            break
        length = struct.unpack(">I", png_bytes[pos:pos + 4])[0]
        ctype = png_bytes[pos + 4:pos + 8]
        data_start = pos + 8
        data_end = data_start + length
        if data_end + 4 > limit:
            break
        if ctype == b"tEXt":
            payload = png_bytes[data_start:data_end]
            if b"\x00" in payload:
                k_raw, v_raw = payload.split(b"\x00", 1)
                chunks[k_raw.decode("latin-1", errors="ignore").strip().lower()] = v_raw.decode("latin-1", errors="ignore")
        elif ctype == b"iTXt":
            payload = png_bytes[data_start:data_end]
            parts = payload.split(b"\x00", 5)
            if len(parts) >= 6:
                chunks[parts[0].decode("utf-8", errors="ignore").strip().lower()] = parts[5].decode("utf-8", errors="ignore")
        pos = data_end + 4
        if ctype == b"IEND":
            break
    return chunks


def _make_png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def make_fallback_card_png(width: int = 64, height: int = 64) -> bytes:
    """Generates a valid minimal slate-and-amber PNG when exporting a card without a custom avatar image."""
    w, h = max(16, min(256, int(width))), max(16, min(256, int(height)))
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    rows = bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            border = (x < 3 or y < 3 or x >= w - 3 or y >= h - 3)
            rows.extend((217, 119, 6) if border else (20, 24, 32))
    idat = zlib.compress(bytes(rows), level=6)
    return PNG_SIG + _make_png_chunk(b"IHDR", ihdr) + _make_png_chunk(b"IDAT", idat) + _make_png_chunk(b"IEND", b"")


def inject_png_text_chunks(png_bytes: bytes, text_chunks: Dict[str, str]) -> bytes:
    """Injects or replaces `tEXt` chunks cleanly right before `IEND` in a PNG byte stream."""
    src = png_bytes if (png_bytes and png_bytes.startswith(PNG_SIG)) else make_fallback_card_png()
    drop_keys = {k.lower() for k in text_chunks}
    out = bytearray(PNG_SIG)
    pos = 8
    limit = len(src)
    for _ in range(4096):
        if pos + 12 > limit:
            break
        length = struct.unpack(">I", src[pos:pos + 4])[0]
        ctype = src[pos + 4:pos + 8]
        data = src[pos + 8:pos + 8 + length]
        pos = pos + 12 + length
        if ctype == b"tEXt" and b"\x00" in data:
            k_low = data.split(b"\x00", 1)[0].decode("latin-1", errors="ignore").strip().lower()
            if k_low in drop_keys:
                continue
        if ctype == b"IEND":
            for k, v in text_chunks.items():
                out.extend(_make_png_chunk(b"tEXt", k.encode("latin-1") + b"\x00" + v.encode("latin-1")))
            out.extend(_make_png_chunk(b"IEND", b""))
            return bytes(out)
        out.extend(_make_png_chunk(ctype, data))
    for k, v in text_chunks.items():
        out.extend(_make_png_chunk(b"tEXt", k.encode("latin-1") + b"\x00" + v.encode("latin-1")))
    out.extend(_make_png_chunk(b"IEND", b""))
    return bytes(out)


def _extract_st_book_entries(book_obj: Any) -> List[Dict[str, Any]]:
    if not isinstance(book_obj, dict):
        return []
    raw_entries = book_obj.get("entries")
    if isinstance(raw_entries, dict):
        items = list(raw_entries.values())
    elif isinstance(raw_entries, list):
        items = raw_entries
    else:
        items = []
    return [normalize_lore_entry(e, i) for i, e in enumerate(items[:MAX_LORE_ENTRIES]) if isinstance(e, dict)]


def parse_sillytavern_card(raw_bytes: bytes, filename: str = "") -> Tuple[Optional[Dict[str, Any]], bool, str]:
    """
    Parses a SillyTavern Character Card V2/V3 `.png` or `.json`.
    Returns `(normalized_card, is_png_avatar, error_msg)`.
    """
    if not raw_bytes:
        return None, False, "Empty file payload."
    is_png = raw_bytes.startswith(PNG_SIG)
    obj: Optional[Dict[str, Any]] = None
    if is_png:
        chunks = extract_png_text_chunks(raw_bytes)
        raw_b64 = chunks.get("ccv3") or chunks.get("chara") or ""
        if not raw_b64:
            return None, True, "PNG does not contain a SillyTavern 'ccv3' or 'chara' metadata chunk."
        try:
            padded = raw_b64.strip() + ("=" * ((4 - len(raw_b64.strip()) % 4) % 4))
            obj = json.loads(base64.b64decode(padded).decode("utf-8", errors="replace"))
        except Exception as exc:
            return None, True, f"Failed to decode SillyTavern PNG metadata: {exc}"
    else:
        try:
            obj = json.loads(raw_bytes.decode("utf-8", errors="replace"))
        except Exception as exc:
            return None, False, f"Invalid JSON character card: {exc}"
    if not isinstance(obj, dict):
        return None, is_png, "Character card payload must be a JSON object."
    d = obj.get("data") if isinstance(obj.get("data"), dict) else obj
    lore = _extract_st_book_entries(d.get("character_book"))
    fb_id = Path(filename).stem if filename else str(d.get("name") or "imported_card")
    card = normalize_persona_card(
        {
            "id": fb_id,
            "name": d.get("name") or obj.get("name") or "Imported Persona",
            "description": d.get("description") or obj.get("description") or "",
            "personality": d.get("personality") or obj.get("personality") or "",
            "scenario": d.get("scenario") or obj.get("scenario") or "",
            "first_mes": d.get("first_mes") or obj.get("first_mes") or "",
            "alternate_greetings": d.get("alternate_greetings") or [],
            "mes_example": d.get("mes_example") or obj.get("mes_example") or "",
            "system_prompt": d.get("system_prompt") or "",
            "post_history_instructions": d.get("post_history_instructions") or "",
            "creator": d.get("creator") or "",
            "creator_notes": d.get("creator_notes") or "",
            "tags": d.get("tags") or [],
            "lorebook_entries": lore,
            "default_mode": "roleplay",
        },
        fallback_id=fb_id,
    )
    return card, is_png, ""


def export_sillytavern_card_json(card: Dict[str, Any]) -> Dict[str, Any]:
    """Exports a Fieldkit PersonaCore card into SillyTavern Character Card V3 (+ V2-compatible fields)."""
    c = normalize_persona_card(card)
    book_entries = [
        {
            "id": i,
            "keys": e["keys"],
            "secondary_keys": e["secondary_keys"],
            "comment": e["title"],
            "content": e["content"],
            "constant": e["constant"],
            "selective": e["selective"],
            "insertion_order": e["priority"],
            "enabled": e["enabled"],
            "case_sensitive": e["case_sensitive"],
            "use_regex": False,
        }
        for i, e in enumerate(c["lorebook_entries"])
    ]
    data_obj = {
        "name": c["name"],
        "description": c["description"],
        "personality": c["personality"],
        "scenario": c["scenario"],
        "first_mes": c["first_mes"],
        "mes_example": c["mes_example"],
        "creator_notes": c["creator_notes"],
        "system_prompt": c["system_prompt"],
        "post_history_instructions": c["post_history_instructions"],
        "alternate_greetings": c["alternate_greetings"],
        "tags": c["tags"],
        "creator": c["creator"] or "Fieldkit LLM PersonaCore",
        "character_version": PERSONA_CORE_VERSION,
        "character_book": {"name": f"{c['name']} Lorebook", "entries": book_entries},
        "extensions": {"fieldkit_personacore": {"default_mode": c["default_mode"], "vibe_enabled": c["vibe_enabled"], "author_note": c["author_note"], "author_note_depth": c["author_note_depth"]}},
    }
    return {"spec": "chara_card_v3", "spec_version": "3.0", "data": data_obj, "name": c["name"], "description": c["description"], "first_mes": c["first_mes"]}


def export_sillytavern_card_png(card: Dict[str, Any], avatar_png_bytes: Optional[bytes] = None) -> bytes:
    """Packs a PersonaCore card as a real SillyTavern CCv2/CCv3 PNG with both `chara` and `ccv3` tEXt chunks."""
    v3_obj = export_sillytavern_card_json(card)
    v2_obj = dict(v3_obj)
    v2_obj["spec"] = "chara_card_v2"
    v2_obj["spec_version"] = "2.0"
    b64_v3 = base64.b64encode(json.dumps(v3_obj, ensure_ascii=False).encode("utf-8")).decode("ascii")
    b64_v2 = base64.b64encode(json.dumps(v2_obj, ensure_ascii=False).encode("utf-8")).decode("ascii")
    return inject_png_text_chunks(avatar_png_bytes or b"", {"chara": b64_v2, "ccv3": b64_v3})


def _entry_matches_haystack(entry: Dict[str, Any], hay_raw: str, hay_low: str, graph_terms: set) -> bool:
    if not entry.get("enabled", True) or not entry.get("content"):
        return False
    if entry.get("constant"):
        return True
    keys = entry.get("keys") or []
    if not keys:
        return False
    cs = bool(entry.get("case_sensitive", False))
    target = hay_raw if cs else hay_low
    prim_hit = any((k if cs else k.lower()) in target or (not cs and k.lower() in graph_terms) for k in keys)
    if not prim_hit:
        return False
    sec = entry.get("secondary_keys") or []
    if entry.get("selective") and sec:
        return any((k if cs else k.lower()) in target for k in sec)
    return True


def evaluate_lorebook(
    entries: List[Dict[str, Any]],
    recent_texts: List[str],
    *,
    n_ctx: int = 4096,
    budget_pct: int = 20,
    scan_depth: int = 4,
    recursive: bool = True,
    char_name: str = "Fieldkit",
    user_name: str = "Creator",
) -> Dict[str, Any]:
    """
    Automated SillyTavern-style World Info evaluator with 1-hop recursive chaining,
    MemoryGraph term expansion, and strict token-budget clamping (default 20% of n_ctx).
    """
    norm_entries = [normalize_lore_entry(e, i) for i, e in enumerate((entries or [])[:MAX_LORE_ENTRIES])]
    window = [str(t or "") for t in (recent_texts or [])[-max(1, int(scan_depth)):]]
    hay_raw = "\n".join(window)
    hay_low = hay_raw.lower()
    graph_terms = set(avs_mem_graph.extract_terms(hay_raw))

    ordered = sorted(norm_entries, key=lambda e: (0 if e["constant"] else 1, -int(e["priority"]), e["id"]))
    matched: List[Dict[str, Any]] = []
    matched_ids: set = set()
    for e in ordered:
        if _entry_matches_haystack(e, hay_raw, hay_low, graph_terms):
            matched.append(e)
            matched_ids.add(e["id"])

    if recursive and matched:
        rec_raw = hay_raw + "\n" + "\n".join(e["content"] for e in matched)
        rec_low = rec_raw.lower()
        rec_terms = graph_terms | set(avs_mem_graph.extract_terms(rec_raw))
        for e in ordered:
            if e["id"] not in matched_ids and _entry_matches_haystack(e, rec_raw, rec_low, rec_terms):
                matched.append(e)
                matched_ids.add(e["id"])

    max_tokens = max(128, int(max(1024, int(n_ctx or 4096)) * (max(5, min(40, int(budget_pct or 20))) / 100.0)))
    max_chars = max_tokens * 4
    used_chars = 0
    selected: List[Dict[str, Any]] = []
    blocks: List[str] = []
    for e in matched:
        body = expand_persona_macros(e["content"], char_name=char_name, user_name=user_name).strip()
        line = f"[{e['title']}]: {body}"
        if used_chars + len(line) > max_chars and selected:
            continue
        selected.append({"id": e["id"], "title": e["title"], "constant": e["constant"], "chars": len(line)})
        blocks.append(line)
        used_chars += len(line) + 1
    return {
        "ok": True,
        "text": "\n".join(blocks),
        "triggered": selected,
        "used_tokens_est": max(0, used_chars // 4),
        "budget_tokens": max_tokens,
    }


def inject_author_note_into_messages(
    messages: List[Dict[str, Any]],
    author_note: str,
    *,
    depth: int = 2,
    char_name: str = "Fieldkit",
    user_name: str = "Creator",
) -> List[Dict[str, Any]]:
    """
    Injects an Author's Note near the bottom of `messages` at `depth` turns from the end,
    steering scene tone cleanly WITHOUT busting the static system prompt KV-cache prefix.
    """
    note = expand_persona_macros(str(author_note or "").strip(), char_name=char_name, user_name=user_name)
    out = list(messages or [])
    if not note or not out:
        return out
    d = max(1, min(6, int(depth or 2)))
    idx = max(1, len(out) - d)
    out.insert(idx, {"role": "system", "content": f"[Author's Note]: {note}"})
    return out


def select_next_group_speaker(
    members: List[Dict[str, Any]],
    last_message: str,
    *,
    last_speaker_id: str = "",
    turn_index: int = 0,
) -> Optional[Dict[str, Any]]:
    """Streamlined SillyTavern Natural Order group-chat speaker selector (mention scan + talkativeness)."""
    valid = [m for m in (members or [])[:16] if isinstance(m, dict) and str(m.get("name") or "").strip()]
    if not valid:
        return None
    low_msg = str(last_message or "").lower()
    for m in valid:
        nm = str(m.get("name") or "").strip().lower()
        if nm and re.search(rf"\b{re.escape(nm)}\b", low_msg) and str(m.get("id") or "") != last_speaker_id:
            return m
    pool = [m for m in valid if str(m.get("id") or "") != last_speaker_id] or valid
    ranked = sorted(pool, key=lambda m: (-float(m.get("talkativeness") or 0.5), str(m.get("id") or m.get("name"))))
    return ranked[int(turn_index) % len(ranked)]


def list_persona_modes(base_dir: Path) -> List[Dict[str, Any]]:
    """Lists stock + drop-in `custom_modes/*.json` modes cleanly."""
    root = Path(base_dir).resolve()
    modes: List[Dict[str, Any]] = [dict(m) for m in STOCK_MINI_MODES]
    seen = {m["id"] for m in modes}
    cdir = root / "custom_modes"
    if cdir.is_dir():
        for jf in sorted(cdir.glob("*.json"))[:MAX_CUSTOM_MODES]:
            if jf.name.startswith("_"):
                continue
            try:
                raw = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    norm = avs_mode_kit.normalize_mode_dict(raw, jf.stem, source="custom")
                    if norm["id"] not in seen:
                        modes.append(norm)
                        seen.add(norm["id"])
            except Exception:
                continue
    return modes


def get_mode_by_id(base_dir: Path, mode_id: str) -> Dict[str, Any]:
    target = str(mode_id or "assistant").strip().lower()
    modes = list_persona_modes(base_dir)
    for m in modes:
        if m.get("id") == target:
            return m
    return modes[0]


def get_vibe_snapshot(base_dir: Path) -> Dict[str, Any]:
    """Reads the Ruffle 4-drive homeostatic vibe state safely."""
    try:
        return avs_vibe.load_vibe_state(Path(base_dir))
    except Exception:
        return avs_vibe.default_state()


def reset_vibe_snapshot(base_dir: Path) -> Dict[str, Any]:
    """Resets Ruffle mood drives back to calm neutral baseline."""
    return avs_vibe.reset_vibe_state(Path(base_dir))


def build_persona_prompt_overlay(
    base_dir: Path,
    *,
    mode_id: str = "assistant",
    vibe_enabled: bool = False,
) -> str:
    """Returns compact mode + optional Ruffle mood overlay (0 tokens for Assistant default)."""
    root = Path(base_dir)
    mode = get_mode_by_id(root, mode_id)
    parts: List[str] = []
    sp = str(mode.get("system_prompt") or "").strip()
    if sp:
        parts.append(f"[PersonaCore Mode: {mode.get('name', mode_id)}]\n{sp}")
    if vibe_enabled and mode.get("base_engine") == "roleplay":
        st = get_vibe_snapshot(root)
        cue = avs_vibe.build_vibe_prompt_cue(st, enabled=True, workspace_mode="roleplay")
        if cue:
            parts.append(cue)
    return "\n\n".join(parts)


def assemble_personacore_turn_context(
    base_dir: Path,
    *,
    active_persona_id: str = "",
    recent_texts: Optional[List[str]] = None,
    n_ctx: int = 4096,
    char_name: str = "Fieldkit",
    user_name: str = "Creator",
    session_author_note: str = "",
    session_author_note_depth: int = 2,
) -> Dict[str, Any]:
    """Evaluates active PersonaCore card's World Info lorebook + Author's Note for a live turn."""
    card = get_persona_card(base_dir, active_persona_id) if active_persona_id else None
    entries = card.get("lorebook_entries", []) if card else []
    budget_pct = int(card.get("lore_budget_pct") or 20) if card else 20
    lb = evaluate_lorebook(
        entries,
        recent_texts or [],
        n_ctx=n_ctx,
        budget_pct=budget_pct,
        char_name=char_name,
        user_name=user_name,
    ) if entries else {"text": "", "triggered": [], "used_tokens_est": 0, "budget_tokens": 0}
    note = str(session_author_note or (card.get("author_note") if card else "") or "").strip()
    depth = int(session_author_note_depth or (card.get("author_note_depth") if card else 2) or 2)
    return {
        "persona_id": card["id"] if card else "",
        "lorebook_block": lb["text"],
        "triggered_entries": lb["triggered"],
        "lore_tokens_est": lb["used_tokens_est"],
        "author_note": expand_persona_macros(note, char_name=char_name, user_name=user_name),
        "author_note_depth": max(1, min(6, depth)),
    }


def build_persona_status(
    base_dir: Path,
    *,
    active_mode: str = "assistant",
    vibe_enabled: bool = False,
    memories: Optional[List[Dict[str, Any]]] = None,
    active_persona_id: str = "",
) -> Dict[str, Any]:
    root = Path(base_dir)
    modes = list_persona_modes(root)
    active = get_mode_by_id(root, active_mode)
    vibe_st = get_vibe_snapshot(root)
    cards = list_persona_cards(root)
    mem_cnt = len(memories) if isinstance(memories, list) else 0
    top_terms: List[str] = []
    if memories:
        joined = " ".join(str(m.get("fact") or "") for m in memories[:50])
        top_terms = list(avs_mem_graph.extract_terms(joined))[:8]
    return {
        "ok": True,
        "cartridge": "persona_core",
        "name": "PersonaCore",
        "version": PERSONA_CORE_VERSION,
        "active_mode": active["id"],
        "active_mode_name": active.get("name", active["id"]),
        "base_engine": active.get("base_engine", "assistant"),
        "active_persona_id": str(active_persona_id or ""),
        "persona_count": len(cards),
        "vibe_codename": "Ruffle",
        "vibe_enabled": bool(vibe_enabled and active.get("base_engine") == "roleplay"),
        "vibe_drives": vibe_st.get("drives", dict(avs_vibe.BASELINES)),
        "modes": modes,
        "memory_count": mem_cnt,
        "memory_keywords": top_terms,
    }


def run_self_test() -> str:
    root = Path(__file__).resolve().parent.parent
    st = build_persona_status(root, active_mode="assistant", memories=[{"fact": "Creator builds modular Granite AI studios"}])
    assert st["ok"] and st["name"] == "PersonaCore" and len(st["modes"]) >= 2 and len(st["memory_keywords"]) >= 1
    card = normalize_persona_card({
        "name": "Nova", "description": "{{char}} helps {{user}}.", "first_mes": "Hey {{user}}!",
        "lorebook_entries": [{"title": "Ship", "keys": ["starship"], "content": "The starship runs on obsidian core."}],
    })
    png_b = export_sillytavern_card_png(card)
    parsed, is_png, err = parse_sillytavern_card(png_b, "nova.png")
    assert is_png and not err and parsed and parsed["name"] == "Nova" and len(parsed["lorebook_entries"]) == 1
    lb = evaluate_lorebook(parsed["lorebook_entries"], ["Tell me about the starship"], n_ctx=4096)
    assert lb["triggered"] and "obsidian core" in lb["text"]
    msgs = inject_author_note_into_messages([{"role": "system", "content": "S"}, {"role": "user", "content": "U1"}, {"role": "assistant", "content": "A1"}, {"role": "user", "content": "U2"}], "Keep it dry and concise.", depth=2)
    assert msgs[0]["content"] == "S" and any("Author's Note" in m["content"] for m in msgs)
    spk = select_next_group_speaker([{"id": "a", "name": "Fang", "talkativeness": 0.7}, {"id": "b", "name": "Reed", "talkativeness": 0.5}], "Hey Reed, pass the bass!", last_speaker_id="a")
    assert spk and spk["id"] == "b"
    return "PERSONA_CORE_SELFTEST_OK"
