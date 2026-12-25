"""
fieldkit/kiln/kiln_dispatch.py — Embedded KilnStudio API Dispatcher for AetherVault Studio Router #14 (MIT).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import asyncio
import json
import mimetypes
import os
import threading
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from fieldkit.kiln.kiln_engine import OUTPUT_DIR, ROOT_DIR, get_embedded_kiln
from fieldkit.kiln.kiln_export import build_export_zip_bytes, format_recipe_text
from fieldkit.kiln.kiln_guard import RenderJob
from fieldkit.kiln.sd_installer import find_llama_binary, find_sd_binary, install_latest_llama_cpu, install_latest_sd_vulkan
from fieldkit.kiln.tag_forger import SUGGESTED_FORGER_LLMS, forge_tags, list_local_llms, list_tag_files

UI_KILN_FILE = Path(__file__).resolve().parent / "ui_kiln.html"


def _save_env_keys(updates: Dict[str, str], env_path: Path = ROOT_DIR / ".env") -> None:
    lines: List[str] = env_path.read_text(encoding="utf-8").splitlines() if env_path.is_file() else []
    out: List[str] = []
    seen = set()
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            key = line.split("=", 1)[0].strip()
            if key in updates:
                out.append(f"{key}={updates[key]}")
                os.environ[key] = updates[key]
                seen.add(key)
                continue
        out.append(line)
    for key, val in updates.items():
        if key not in seen:
            out.append(f"{key}={val}")
            os.environ[key] = val
    env_path.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8", newline="\n")


def list_kiln_gallery(output_dir: Path = OUTPUT_DIR) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    if not output_dir.is_dir():
        return items
    pngs = sorted(output_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
    for img in pngs[:80]:
        if img.name.startswith("."):
            continue
        meta: Dict[str, Any] = {}
        mp = img.with_suffix(".json")
        if mp.is_file():
            try:
                meta = json.loads(mp.read_text(encoding="utf-8"))
            except Exception:
                meta = {}
        _st = img.stat()
        items.append({
            "filename": img.name,
            "url": f"/api/kiln/outputs/{img.name}",
            "txt_url": f"/api/kiln/export/prompt?file={img.name}",
            "size_kb": round(_st.st_size / 1024, 1),
            "mtime": int(_st.st_mtime),
            "model": meta.get("model", "local"),
            "prompt": meta.get("prompt", ""),
            "negative": meta.get("negative", ""),
            "width": meta.get("width", 512),
            "height": meta.get("height", 512),
            "final_width": meta.get("final_width", meta.get("width", 512)),
            "final_height": meta.get("final_height", meta.get("height", 512)),
            "steps": meta.get("steps", 24),
            "cfg_scale": meta.get("cfg_scale", 7.0),
            "sampler": meta.get("sampler", "dpm++2m"),
            "scheduler": meta.get("scheduler", "karras"),
            "clip_skip": meta.get("clip_skip", -1),
            "vae_on_cpu": meta.get("vae_on_cpu", True),
            "hires_fix": bool(meta.get("hires_fix", False)),
            "hires_scale": meta.get("hires_scale", 1.5),
            "hires_strength": meta.get("hires_strength", 0.40),
            "hires_steps": meta.get("hires_steps", 16),
            "seed": meta.get("seed", -1),
            "elapsed": meta.get("elapsed", 0),
            "spoiler": bool(meta.get("spoiler", False)),
            "recipe": format_recipe_text(meta) if meta else img.name,
        })
    return items


def run_bg_transfer(label: str, fn: Callable[[threading.Event], Tuple[bool, str]]) -> Tuple[bool, str]:
    ctx = get_embedded_kiln()
    orch = ctx["orch"]
    with ctx["dl_lock"]:
        if ctx["dl_state"]["active"]:
            return False, f"Transfer already active: {ctx['dl_state']['label']}"
        ctx["dl_cancel"] = threading.Event()
        cancel_ev = ctx["dl_cancel"]
        ctx["dl_state"].update({"active": True, "phase": "starting", "label": label, "percent": 0.0, "downloaded_mb": 0.0, "total_mb": 0.0, "speed_mb_s": 0.0, "eta_sec": 0})

    def _worker() -> None:
        orch.push_log(f"[TRANSFER] {label}...")
        try:
            ok, msg = fn(cancel_ev)
            orch.push_log(f"[{'OK' if ok else 'WARN'}] {msg}")
        except Exception as exc:
            msg = f"{label} failed: {exc}"
            orch.push_log(f"[ERROR] {msg}")
        with ctx["dl_lock"]:
            ctx["dl_state"]["active"] = False
            ctx["dl_state"]["phase"] = "idle"
            ctx["dl_state"]["last_msg"] = msg

    threading.Thread(target=_worker, daemon=True).start()
    return True, f"Started: {label}"


def on_transfer_progress(snap: Dict[str, Any]) -> None:
    ctx = get_embedded_kiln()
    with ctx["dl_lock"]:
        ctx["dl_state"].update(snap)


def get_kiln_status_payload() -> Dict[str, Any]:
    ctx = get_embedded_kiln()
    orch = ctx["orch"]
    sd_bin = find_sd_binary()
    llama_bin = find_llama_binary()
    with ctx["dl_lock"]:
        dl_snap = dict(ctx["dl_state"])
    vault_p = orch.registry.to_payload()
    return {
        "ok": True,
        "version": "0.3.4",
        "embedded_in_avs": True,
        "hw": orch.guard.snapshot_hardware(),
        "sd_installed": sd_bin is not None,
        "sd_cli_installed": sd_bin is not None,
        "sd_bin": sd_bin.name if sd_bin else "",
        "llama_installed": llama_bin is not None,
        "llama_bin": llama_bin.name if llama_bin else "",
        "render": dict(orch.render_progress),
        "queue_size": orch.queue.qsize(),
        "download": dl_snap,
        "telegram_active": False,
        "telegram_configured": bool(str(os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()),
        "allowed_tg_ids": str(os.environ.get("ALLOWED_TG_IDS") or ""),
        "settings": {**asdict(orch.settings), "kiln_vae_on_cpu": bool(orch.settings.vae_on_cpu)},
        "tag_files": list_tag_files(),
        "local_llms": list_local_llms(),
        "suggested_llms": SUGGESTED_FORGER_LLMS,
        "vault": vault_p,
        "catalog": vault_p.get("catalog") or [],
        "catalog_count": len(vault_p.get("catalog") or []),
        "logs": orch.get_logs(),
    }


def dispatch_hf_catalog(action: str, body: Dict[str, Any]) -> Dict[str, Any]:
    orch = get_embedded_kiln()["orch"]
    if action == "hf/scan":
        repo = str(body.get("repo") or "").strip()
        if not repo:
            return {"ok": False, "message": "Enter a Hugging Face repo ID or URL first."}
        try:
            return {"ok": True, **orch.registry.scan_hf_repo(repo)}
        except Exception as exc:
            return {"ok": False, "message": f"Scan failed: {exc}", "files": [], "tag_files": []}
    if action == "hf/pull":
        repo, fn = str(body.get("repo") or "").strip(), str(body.get("filename") or "").strip()
        al, sp, dl = str(body.get("alias") or ""), bool(body.get("spoiler", False)), str(body.get("tag_dialect") or "natural")
        if not repo or not fn:
            return {"ok": False, "message": "Missing repo or filename."}
        ok, msg = run_bg_transfer(f"Pulling {fn}", lambda ev: orch.registry.pull_model(al, repo, fn, spoiler=sp, tag_dialect=dl, progress_cb=on_transfer_progress, cancel_event=ev))
        return {"ok": ok, "message": msg}
    if action == "hf/pull-tags":
        repo, fn = str(body.get("repo") or "").strip(), str(body.get("filename") or "").strip()
        ok, msg = run_bg_transfer(f"Tag List {fn}", lambda ev: orch.registry.pull_tag_file(repo, fn, progress_cb=on_transfer_progress, cancel_event=ev))
        return {"ok": ok, "message": msg}
    if action == "catalog/save":
        ok, msg = orch.registry.save_to_catalog(
            str(body.get("alias") or ""), str(body.get("repo") or body.get("repo_id") or ""), str(body.get("filename") or body.get("file") or ""),
            size_gb=float(body.get("size_gb") or 0.0), spoiler=bool(body.get("spoiler", False)),
            tag_dialect=str(body.get("tag_dialect") or "natural"), notes=str(body.get("notes") or ""),
        )
        return {"ok": ok, "message": msg, "alias": str(body.get("alias") or "")}
    if action == "catalog/remove":
        ok, msg = orch.registry.remove_from_catalog(str(body.get("alias") or ""))
        return {"ok": ok, "message": msg}
    if action == "catalog/import":
        ok, msg = orch.registry.import_catalog(body.get("payload", body), merge=bool(body.get("merge", True)))
        return {"ok": ok, "message": msg}
    return {"ok": False, "message": f"Unknown catalog action: {action}"}


def dispatch_models_forger(action: str, body: Dict[str, Any]) -> Dict[str, Any]:
    orch = get_embedded_kiln()["orch"]
    if action == "models/local":
        ok, msg = orch.registry.register_local(str(body.get("alias") or ""), str(body.get("path") or ""), bool(body.get("spoiler", False)))
        return {"ok": ok, "message": msg}
    if action == "models/select":
        ok, msg = orch.registry.select(str(body.get("alias") or ""))
        return {"ok": ok, "message": msg}
    if action == "models/preset":
        ok, msg = orch.registry.update_preset(str(body.get("alias") or ""), body.get("preset") or {})
        return {"ok": ok, "message": msg}
    if action == "models/spoiler":
        ok, msg = orch.registry.toggle_spoiler(str(body.get("alias") or ""))
        return {"ok": ok, "message": msg}
    if action == "models/uninstall":
        ok, msg = orch.registry.delete_local_weights(str(body.get("alias") or ""))
        return {"ok": ok, "message": msg}
    if action == "models/quantize":
        sd_bin = find_sd_binary()
        if not sd_bin:
            return {"ok": False, "message": "Install Vulkan sd-cli first."}
        al, qt = str(body.get("alias") or ""), str(body.get("quant_type") or "q8_0")
        ok, msg = run_bg_transfer(f"Quantizing {al} -> {qt}", lambda _ev: orch.registry.quantize_to_gguf(al, qt, sd_bin))
        return {"ok": ok, "message": msg}
    if action == "forger/forge":
        desc = str(body.get("description") or "").strip()
        if not desc:
            return {"ok": False, "message": "Write a description to translate into tags."}
        dialect = str(body.get("dialect") or orch.settings.forger_dialect)
        tag_file = str(body.get("tag_file") if "tag_file" in body else orch.settings.forger_tag_list)
        if dialect != orch.settings.forger_dialect or tag_file != orch.settings.forger_tag_list:
            orch.settings.forger_dialect = dialect
            orch.settings.forger_tag_list = tag_file
            orch.save_current_settings()
        return forge_tags(desc, dialect, tag_file, orch.settings, dry_run=bool(body.get("dry_run", False)))
    if action == "forger/pull-llm":
        repo, fn = str(body.get("repo") or "").strip(), str(body.get("filename") or "").strip()
        def _do_pull(ev: threading.Event) -> Tuple[bool, str]:
            ok_p, msg_p, local_p = orch.registry.pull_llm_gguf(repo, fn, progress_cb=on_transfer_progress, cancel_event=ev)
            if ok_p and local_p:
                orch.settings.forger_gguf_path = local_p
                orch.save_current_settings()
            return ok_p, msg_p
        ok, msg = run_bg_transfer(f"Tag-Forge LLM: {fn}", _do_pull)
        return {"ok": ok, "message": msg}
    return {"ok": False, "message": f"Unknown model/forger action: {action}"}


def dispatch_render_sys(action: str, body: Dict[str, Any]) -> Dict[str, Any]:
    ctx = get_embedded_kiln()
    orch = ctx["orch"]
    if action in ("install-sd", "install_sd"):
        ok, msg = run_bg_transfer("Vulkan stable-diffusion.cpp", lambda ev: install_latest_sd_vulkan(progress_cb=on_transfer_progress, cancel_event=ev, log_fn=orch.push_log))
        return {"ok": ok, "message": msg}
    if action in ("install-llama", "install_llama"):
        ok, msg = run_bg_transfer("CPU llama.cpp (Tag Forger)", lambda ev: install_latest_llama_cpu(progress_cb=on_transfer_progress, cancel_event=ev, log_fn=orch.push_log))
        return {"ok": ok, "message": msg}
    if action == "transfer/cancel":
        ctx["dl_cancel"].set()
        return {"ok": True, "message": "Cancel requested for active download."}
    if action == "generate":
        prompt = str(body.get("prompt") or "").strip()
        if not prompt:
            return {"ok": False, "message": "Prompt cannot be empty."}
        job = RenderJob(
            prompt=prompt, negative=str(body.get("negative") or "").strip(),
            width=int(body.get("width") or 512), height=int(body.get("height") or 512),
            steps=int(body.get("steps") or 24), cfg_scale=float(body.get("cfg_scale") or 7.0),
            seed=int(body.get("seed") if body.get("seed") not in ("", None) else -1),
            sampler=str(body.get("sampler") or "dpm++2m"), scheduler=str(body.get("scheduler") or "karras"),
            clip_skip=int(body.get("clip_skip") if body.get("clip_skip") not in ("", None) else -1),
            vae_on_cpu=bool(body.get("vae_on_cpu", True)), flash_attn=bool(body.get("flash_attn", False)),
            hires_fix=bool(body.get("hires_fix", False)), hires_scale=float(body.get("hires_scale") or 1.5),
            hires_strength=float(body.get("hires_strength") or 0.40), hires_steps=int(body.get("hires_steps") or 16),
            source="avs_kiln_ui",
        )
        pos = asyncio.run_coroutine_threadsafe(orch.enqueue(job), ctx["loop"]).result(timeout=5)
        return {"ok": True, "message": f"Queued render (position {pos})."}
    if action == "cancel":
        killed = asyncio.run_coroutine_threadsafe(orch.cancel_active(), ctx["loop"]).result(timeout=5)
        return {"ok": True, "message": "Aborted active render." if killed else "Nothing running."}
    if action == "gallery/delete":
        fname = Path(str(body.get("filename") or "")).name
        target = (OUTPUT_DIR / fname).resolve()
        if target.parent == OUTPUT_DIR.resolve() and target.is_file():
            target.unlink()
            if target.with_suffix(".json").is_file():
                target.with_suffix(".json").unlink()
            return {"ok": True, "message": f"Deleted {fname}."}
        return {"ok": False, "message": "File not found."}
    if action in ("settings/save", "settings"):
        env_up = {k: str(body[k]).strip() for k in ("TELEGRAM_BOT_TOKEN", "ALLOWED_TG_IDS", "HF_TOKEN") if k in body and not (k.endswith("TOKEN") and not str(body[k]).strip())}
        if env_up:
            _save_env_keys(env_up)
        if "kiln_vae_on_cpu" in body and "vae_on_cpu" not in body:
            body = dict(body, vae_on_cpu=bool(body["kiln_vae_on_cpu"]))
        for k in ("forger_mode", "forger_gguf_path", "forger_api_url", "forger_api_model", "forger_dialect", "forger_tag_list", "max_res", "max_steps", "cooldown_sec", "flash_attn", "vae_on_cpu", "default_sampler", "default_scheduler", "default_clip_skip"):
            if k in body and body[k] is not None:
                setattr(orch.settings, k, body[k])
        orch.save_current_settings()
        return {"ok": True, "message": "Settings saved cleanly."}
    return {"ok": False, "message": f"Unknown system action: {action}"}


def read_kiln_output_file(filename: str) -> Tuple[Optional[bytes], str]:
    fname = Path(str(filename or "")).name
    target = (OUTPUT_DIR / fname).resolve()
    if target.parent == OUTPUT_DIR.resolve() and target.is_file():
        return target.read_bytes(), mimetypes.guess_type(target.name)[0] or "image/png"
    return None, "application/json"


def export_kiln_prompt_txt(filename: str) -> Tuple[str, str]:
    fname = Path(str(filename or "")).name
    mp = (OUTPUT_DIR / fname).resolve().with_suffix(".json")
    meta = json.loads(mp.read_text(encoding="utf-8")) if (mp.parent == OUTPUT_DIR.resolve() and mp.is_file()) else {"filename": fname}
    return format_recipe_text(meta) + "\n", f"{Path(fname).stem}_prompt.txt"


def export_kiln_zip_bytes(raw_files: str = "") -> bytes:
    flist = [f for f in str(raw_files or "").split(",") if f.strip()] if raw_files else None
    return build_export_zip_bytes(OUTPUT_DIR, flist)
