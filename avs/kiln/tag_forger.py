"""
tag_forger.py — Description-to-Tags Enhancer for KilnStudio.
Supports:
  1. Offline CPU-only `llama.cpp` subprocess (`-ngl 0`, 0 MB VRAM — never competes with your GPU!).
  2. External local OpenAI-compatible API (KoboldCpp / Ollama / LM Studio).
  3. Instant local vocabulary matcher using attached `.txt` / `.csv` tag lists.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

from avs.kiln.kiln_guard import KilnSettings
from avs.kiln.sd_installer import find_llama_binary

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
TAG_LISTS_DIR = ROOT_DIR / "tag_lists"
STOCK_TAG_LISTS_DIR = Path(__file__).resolve().parent / "tag_lists"
LLM_DIR = ROOT_DIR / "models" / "llm"

SUGGESTED_FORGER_LLMS: List[Dict[str, str]] = [
    {
        "label": "Dolphin 3.0 Llama-3.2 3B (Q4_K_M, ~2.0 GB — Uncensored / Task-Focused)",
        "repo_id": "bartowski/Dolphin3.0-Llama3.2-3B-GGUF",
        "filename": "Dolphin3.0-Llama3.2-3B-Q4_K_M.gguf",
    },
    {
        "label": "Qwen 2.5 3B Instruct (Q4_K_M, ~2.1 GB — Fast & Sharp Formatter)",
        "repo_id": "Qwen/Qwen2.5-3B-Instruct-GGUF",
        "filename": "qwen2.5-3b-instruct-q4_k_m.gguf",
    },
]


def list_tag_files() -> List[str]:
    names = set()
    for d in (STOCK_TAG_LISTS_DIR, TAG_LISTS_DIR):
        if d.is_dir():
            for p in d.iterdir():
                if p.is_file() and p.suffix.lower() in (".txt", ".csv"):
                    names.add(p.name)
    return sorted(names)


def list_local_llms() -> List[Dict[str, Any]]:
    if not LLM_DIR.is_dir():
        return []
    out = []
    for p in sorted(LLM_DIR.glob("*.gguf")):
        out.append({"name": p.name, "path": str(p.resolve()), "size_gb": round(p.stat().st_size / (1024 ** 3), 2)})
    return out


def _resolve_tag_file(tag_file: str) -> Path | None:
    safe_name = Path(tag_file).name
    for base in (TAG_LISTS_DIR, STOCK_TAG_LISTS_DIR):
        cand = (base / safe_name).resolve()
        if cand.parent == base.resolve() and cand.is_file():
            return cand
    return None


def _read_tag_vocab(tag_file: str, max_tags: int = 8000) -> List[str]:
    if not tag_file:
        return []
    path = _resolve_tag_file(tag_file)
    if path is None:
        return []
    tags: List[str] = []
    if path.suffix.lower() == ".csv":
        with open(path, "r", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.reader(f)
            for idx, row in enumerate(reader):
                if idx >= max_tags or not row:
                    break
                val = row[0].strip()
                if val and val.lower() not in ("tag", "name", "tag_name"):
                    tags.append(val)
    else:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            clean = line.strip()
            if not clean or clean.startswith("#"):
                continue
            for part in clean.split(","):
                t = part.strip()
                if t:
                    tags.append(t)
                if len(tags) >= max_tags:
                    break
            if len(tags) >= max_tags:
                break
    return tags


def match_tags_from_file(description: str, tag_file: str, limit: int = 40) -> List[str]:
    vocab = _read_tag_vocab(tag_file)
    if not vocab:
        return []
    words = {w for w in re.findall(r"[a-z0-9]{3,}", description.lower())}
    scored: List[Tuple[int, str]] = []
    for tag in vocab:
        tl = tag.lower().replace("_", " ")
        hits = sum(2 if w in tl.split() else (1 if w in tl else 0) for w in words)
        if hits > 0:
            scored.append((hits, tag))
    scored.sort(key=lambda x: (-x[0], len(x[1])))
    seen: set[str] = set()
    matched: List[str] = []
    for _, tag in scored:
        if tag not in seen:
            seen.add(tag)
            matched.append(tag)
        if len(matched) >= limit:
            break
    return matched


def _build_prompts(description: str, dialect: str, matched_tags: List[str]) -> Tuple[str, str]:
    style_hint = {
        "e621": "Use dense e621/booru style comma-separated tags (lowercase, underscores or clean spaces, explicit visual descriptors for species/subject, pose, outfit, expression, lighting, camera angle, background, quality).",
        "danbooru": "Use dense Danbooru-style comma-separated anime/illustration tags (subject count, appearance, clothing, action, expression, camera angle, lighting, background, style).",
        "natural": "Use rich comma-separated Stable Diffusion descriptors covering subject, framing, lighting, lens, mood, color palette, and fine texture details.",
    }.get(dialect.lower(), "Use dense comma-separated Stable Diffusion image tags.")

    sys_msg = (
        "You are an expert Stable Diffusion prompt engineer. Convert the user's scene description into a rich, dense, "
        "highly specific comma-separated list of visual tags so the image model realizes every detail envisioned. "
        f"{style_hint} Output ONLY the comma-separated tags on a single line. No intro, no quotes, no bullet points, no refusals."
    )
    vocab_block = f"\nPreferred verified tags from this model's vocabulary (use relevant ones): {', '.join(matched_tags[:35])}" if matched_tags else ""
    user_msg = f"Description: {description.strip()}{vocab_block}\nTags:"
    return sys_msg, user_msg


def _clean_tag_output(raw: str) -> str:
    text = str(raw or "").strip()
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    for prefix in ("Tags:", "Prompt:", "Output:"):
        if text.lower().startswith(prefix.lower()):
            text = text[len(prefix):].strip()
    lines = [ln.strip(" -*•\"'") for ln in text.splitlines() if ln.strip()]
    joined = ", ".join(lines)
    seen: set[str] = set()
    clean_parts: List[str] = []
    for part in joined.split(","):
        t = re.sub(r"\s+", " ", part).strip(" \"'.")
        if t and t.lower() not in seen:
            seen.add(t.lower())
            clean_parts.append(t)
    return ", ".join(clean_parts[:65])


def _call_external_api(sys_msg: str, user_msg: str, settings: KilnSettings) -> Tuple[bool, str]:
    base = str(settings.forger_api_url or "").strip().rstrip("/")
    _pu = urllib.parse.urlparse(base)
    if _pu.scheme not in ("http", "https") or not _pu.netloc:
        return False, "Blocked invalid forger_api_url: only http:// and https:// endpoints are allowed."
    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
    payload = {
        "model": settings.forger_api_model or "local-model",
        "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
        "temperature": 0.45,
        "max_tokens": 240,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "KilnStudio/0.3"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return True, _clean_tag_output(content)
    except Exception as exc:
        return False, f"External LLM endpoint error ({url}): {exc}"


def _call_offline_cpu_llama(sys_msg: str, user_msg: str, settings: KilnSettings) -> Tuple[bool, str]:
    llama_bin = find_llama_binary()
    if not llama_bin:
        return False, "CPU llama.cpp not installed yet. Click 'Install CPU Tag-Forger Engine' first."
    gguf = Path(settings.forger_gguf_path) if settings.forger_gguf_path else None
    if not gguf or not gguf.is_file():
        llms = list_local_llms()
        if not llms:
            return False, "No Tag-Forge GGUF downloaded yet. Pull one in the Tag Forger setup box."
        gguf = Path(llms[0]["path"])

    is_dispatcher = llama_bin.stem.lower() == "llama"
    cmd = [str(llama_bin)] + (["completion"] if is_dispatcher else []) + [
        "-m", str(gguf),
        "-ngl", "0",  # Strictly CPU-only -> 0 MB VRAM used!
        "-t", str(settings.cpu_threads),
        "-c", "2048",
        "-n", "220",
        "--temp", "0.45",
        "--jinja",
        "--single-turn",
        "--no-display-prompt",
        "-sys", sys_msg,
        "-p", user_msg,
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        out = _clean_tag_output(res.stdout)
        if not out:
            tail = (res.stderr or "")[-220:]
            return False, f"llama.cpp returned empty output ({tail})."
        return True, out
    except Exception as exc:
        return False, f"Offline CPU Tag Forger error: {exc}"


def forge_tags(description: str, dialect: str, tag_file: str, settings: KilnSettings, dry_run: bool = False) -> Dict[str, Any]:
    """Translates plain-English intent into dense model-ready tags with vocabulary grounding."""
    matched = match_tags_from_file(description, tag_file, limit=35)
    sys_msg, user_msg = _build_prompts(description, dialect, matched)
    mode = (settings.forger_mode or "offline_cpu").lower()
    if dry_run:
        preview_tags = _clean_tag_output(f"{description}, {', '.join(matched[:20])}" if matched else description)
        return {
            "ok": True,
            "dry_run": True,
            "tags": preview_tags,
            "matched_vocab": matched[:20],
            "dialect": dialect,
            "tag_file": tag_file,
            "backend": mode,
            "prompt_preview": user_msg[:600],
            "message": f"Dry Run ({dialect}): matched {len(matched)} vocab tag(s) via {tag_file or 'no list'} (0 LLM tokens used).",
        }

    if mode == "external_api":
        ok, result = _call_external_api(sys_msg, user_msg, settings)
        return {"ok": ok, "tags": result if ok else "", "matched_vocab": matched[:15], "backend": "external_api", "message": "Forged via External API." if ok else result}

    if mode == "offline_cpu":
        ok, result = _call_offline_cpu_llama(sys_msg, user_msg, settings)
        if ok:
            return {"ok": True, "tags": result, "matched_vocab": matched[:15], "backend": "offline_cpu", "message": "Forged offline on CPU (0 MB VRAM)."}
        if matched:
            fallback = _clean_tag_output(f"{description}, {', '.join(matched[:20])}")
            return {"ok": True, "tags": fallback, "matched_vocab": matched[:15], "backend": "keyword_fallback", "message": f"LLM not ready ({result}) — used instant vocabulary matcher instead."}
        return {"ok": False, "tags": "", "matched_vocab": matched[:15], "backend": "offline_cpu", "message": result}

    fallback = _clean_tag_output(f"{description}, {', '.join(matched[:25])}" if matched else description)
    return {"ok": True, "tags": fallback, "matched_vocab": matched[:15], "backend": "keyword_only", "message": f"Matched {len(matched)} vocabulary tag(s) locally."}
