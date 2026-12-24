"""
kiln_export.py — Embedded PNG Metadata (`tEXt` chunks), Prompt Recipes & Batch ZIP Export.
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional


def format_recipe_text(meta: Dict[str, Any]) -> str:
    """Formats a clean, A1111-friendly recipe block for clipboard, PNG tEXt, and .txt exports."""
    prompt = str(meta.get("prompt") or "").strip()
    neg = str(meta.get("negative") or "").strip()
    hires_s = f", Hires polish: {meta.get('hires_scale', 1.5)}x @ {meta.get('hires_strength', 0.4)}" if meta.get("hires_fix") else ""
    params = (
        f"Steps: {meta.get('steps', 24)}, Sampler: {meta.get('sampler', 'dpm++2m')}, "
        f"Scheduler: {meta.get('scheduler', 'karras')}, CFG scale: {meta.get('cfg_scale', 7.0)}, "
        f"Clip skip: {meta.get('clip_skip', -1)}, Seed: {meta.get('seed', -1)}, "
        f"Size: {meta.get('final_width', meta.get('width', 512))}x{meta.get('final_height', meta.get('height', 512))}, "
        f"Model: {meta.get('model', 'unknown')}{hires_s}, Time: {meta.get('elapsed', 0)}s"
    )
    lines = [prompt]
    if neg:
        lines.append(f"Negative prompt: {neg}")
    lines.append(params)
    return "\n".join(lines)


def embed_png_metadata(png_path: Path, meta: Dict[str, Any]) -> bool:
    """Writes prompt & generation recipe straight into PNG tEXt chunks via Pillow."""
    try:
        from PIL import Image, PngImagePlugin
    except ImportError:
        return False
    try:
        with Image.open(png_path) as img:
            pnginfo = PngImagePlugin.PngInfo()
            pnginfo.add_text("parameters", format_recipe_text(meta))
            pnginfo.add_text("kiln_meta", json.dumps(meta, ensure_ascii=False))
            tmp = png_path.with_suffix(".meta_tmp.png")
            img.save(tmp, format="PNG", pnginfo=pnginfo)
        tmp.replace(png_path)
        return True
    except Exception:
        return False


def _load_meta_for_png(png_path: Path) -> Dict[str, Any]:
    meta_path = png_path.with_suffix(".json")
    if meta_path.is_file():
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"filename": png_path.name}


def build_export_zip_bytes(output_dir: Path, filenames: Optional[List[str]] = None) -> bytes:
    """Builds an in-memory ZIP with PNGs + prompts.json + human-readable prompts.txt."""
    root = output_dir.resolve()
    targets: List[Path] = []
    if filenames:
        for name in filenames[:200]:
            p = (root / Path(name).name).resolve()
            if p.parent == root and p.is_file() and p.suffix.lower() == ".png":
                targets.append(p)
    elif root.is_dir():
        targets = sorted(root.glob("*.png"), key=lambda x: x.stat().st_mtime, reverse=True)[:200]

    buf = io.BytesIO()
    json_index: List[Dict[str, Any]] = []
    txt_blocks: List[str] = []

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in targets:
            meta = _load_meta_for_png(p)
            meta["filename"] = p.name
            json_index.append(meta)
            recipe = format_recipe_text(meta)
            txt_blocks.append(f"=== {p.name} ===\n{recipe}\n")
            zf.write(p, arcname=f"images/{p.name}")
            zf.writestr(f"prompts/{p.stem}.txt", recipe + "\n")

        zf.writestr("prompts.json", json.dumps(json_index, indent=2, ensure_ascii=False) + "\n")
        zf.writestr("prompts.txt", "\n".join(txt_blocks))

    return buf.getvalue()
