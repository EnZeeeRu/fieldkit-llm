"""
fieldkit/media_kiln.py — MediaKiln v1.0.0 Native Vulkan Diffusion & KilnStudio Sidecar Cartridge (MIT).
100% Python Standard Library (+ optional Pillow for Hires Polish & PNG tEXt metadata).
NASA/JPL Power-of-10 Compliant (bounded loops, <= 70 lines/fn, zero shell=True, PC Ward guarded).
"""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from fieldkit import vram_guard as avs_vram_guard

MEDIA_KILN_VERSION = "0.3.4"
DEFAULT_KILN_URL = "http://127.0.0.1:7865"
SD_CPP_RELEASE_API = "https://api.github.com/repos/leejet/stable-diffusion.cpp/releases/latest"
CATALOG_SCHEMA = "kilnstudio_catalog_v1"
MAX_CATALOG_ENTRIES = 256
SD_BIN_NAMES = ("sd-cli.exe", "sd.exe", "sd-cli", "sd")
DEFAULT_NEGATIVE = (
    "bad anatomy, extra limbs, mutated hands, poorly drawn face, asymmetric eyes, "
    "glitch, artifacts, lowres, blurry, watermark, text, signature"
)


def _catalog_path(base_dir: Path) -> Path:
    return Path(base_dir).resolve() / "models" / "catalog.json"


def load_model_catalog(base_dir: Path) -> Dict[str, Dict[str, Any]]:
    """Loads the 0-MB Saved Pullable Model Catalog (`models/catalog.json`)."""
    cp = _catalog_path(base_dir)
    if not cp.is_file():
        return {}
    try:
        raw = json.loads(cp.read_text(encoding="utf-8"))
        cat = raw.get("catalog") if isinstance(raw, dict) else None
        if isinstance(cat, dict):
            return {str(k): dict(v) for k, v in list(cat.items())[:MAX_CATALOG_ENTRIES] if isinstance(v, dict)}
        if isinstance(cat, list):
            return {str(it.get("alias") or idx): dict(it) for idx, it in enumerate(cat[:MAX_CATALOG_ENTRIES]) if isinstance(it, dict)}
    except Exception:
        return {}
    return {}


def save_model_catalog(base_dir: Path, catalog: Dict[str, Dict[str, Any]]) -> Path:
    """Atomically writes `models/catalog.json` using the shared `kilnstudio_catalog_v1` schema."""
    cp = _catalog_path(base_dir)
    cp.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema": CATALOG_SCHEMA, "catalog": catalog}
    tmp = cp.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, cp)
    return cp


def _clean_alias(raw: str, repo_id: str, filename: str) -> str:
    base = str(raw or "").strip() or (Path(filename).stem if filename else repo_id.split("/")[-1])
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_").lower()
    return clean[:40] or "model"


def bookmark_model_entry(base_dir: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Saves a 0-MB Hugging Face model bookmark into `models/catalog.json`."""
    repo_id = str(payload.get("repo_id") or payload.get("repo") or "").strip()
    filename = str(payload.get("filename") or payload.get("file") or "").strip()
    if not repo_id or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_id):
        return {"ok": False, "error": "Invalid Hugging Face repo_id (expected 'owner/repo')."}
    if filename and (".." in filename.split("/") or filename.startswith(("/", "\\"))):
        return {"ok": False, "error": "Invalid filename path."}
    alias = _clean_alias(str(payload.get("alias") or ""), repo_id, filename)
    cat = load_model_catalog(base_dir)
    cat[alias] = {
        "alias": alias,
        "repo_id": repo_id,
        "filename": filename,
        "model_type": str(payload.get("type") or payload.get("model_type") or "image").strip().lower(),
        "size_gb": round(float(payload.get("size_gb") or 0.0), 2),
        "spoiler": bool(payload.get("spoiler", False)),
        "tag_dialect": str(payload.get("tag_dialect") or "natural").strip().lower(),
        "notes": str(payload.get("notes") or "")[:240],
    }
    save_model_catalog(base_dir, cat)
    return {"ok": True, "alias": alias, "count": len(cat), "entry": cat[alias]}


def remove_catalog_entry(base_dir: Path, alias: str) -> Dict[str, Any]:
    """Removes a bookmark from `models/catalog.json` without deleting local weights."""
    key = str(alias or "").strip()
    cat = load_model_catalog(base_dir)
    if key not in cat:
        return {"ok": False, "error": f"Bookmark '{key}' not found."}
    del cat[key]
    save_model_catalog(base_dir, cat)
    return {"ok": True, "removed": key, "count": len(cat)}


def merge_catalog_payload(base_dir: Path, payload: Any, *, replace: bool = False) -> Dict[str, Any]:
    """Merges a KilnStudio/AVS catalog JSON payload non-destructively into `models/catalog.json`."""
    items: List[Dict[str, Any]] = []
    if isinstance(payload, list):
        items = [x for x in payload if isinstance(x, dict)]
    elif isinstance(payload, dict):
        raw_c = payload.get("catalog", payload)
        if isinstance(raw_c, list):
            items = [x for x in raw_c if isinstance(x, dict)]
        elif isinstance(raw_c, dict):
            items = [dict(v, alias=v.get("alias") or k) for k, v in raw_c.items() if isinstance(v, dict)]
    cat = {} if replace else load_model_catalog(base_dir)
    added = 0
    for it in items[:MAX_CATALOG_ENTRIES]:
        repo_id = str(it.get("repo_id") or it.get("repo") or "").strip()
        if not repo_id or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_id):
            continue
        fn = str(it.get("filename") or it.get("file") or "").strip()
        alias = _clean_alias(str(it.get("alias") or ""), repo_id, fn)
        cat[alias] = {
            "alias": alias,
            "repo_id": repo_id,
            "filename": fn,
            "model_type": str(it.get("model_type") or it.get("type") or "image").strip().lower(),
            "size_gb": round(float(it.get("size_gb") or 0.0), 2),
            "spoiler": bool(it.get("spoiler", False)),
            "tag_dialect": str(it.get("tag_dialect") or "natural").strip().lower(),
            "notes": str(it.get("notes") or "")[:240],
        }
        added += 1
    save_model_catalog(base_dir, cat)
    return {"ok": True, "imported": added, "count": len(cat)}


def find_sd_cli_binary(base_dir: Path) -> Optional[Path]:
    """Locates an installed `stable-diffusion.cpp` binary inside `bin/`, `bin/sd/`, or PATH."""
    root = Path(base_dir).resolve()
    for bdir in (root / "bin", root / "bin" / "sd"):
        for name in SD_BIN_NAMES:
            cand = bdir / name
            if cand.is_file():
                return cand
    for name in ("sd-cli", "sd"):
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def _pick_sd_release_asset(assets: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    sys_name = platform.system().lower()
    os_tokens = ("win",) if sys_name == "windows" else (("linux", "ubuntu") if sys_name == "linux" else ("macos", "darwin", "osx"))
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for asset in assets[:64]:
        name = str(asset.get("name") or "").lower()
        if not name.endswith((".zip", ".tar.gz", ".tgz")) or not any(t in name for t in os_tokens):
            continue
        score = 10 if any(a in name for a in ("x64", "x86_64", "64")) else 0
        if "vulkan" in name:
            score += 100
        elif sys_name == "darwin" and "metal" in name:
            score += 90
        elif "avx2" in name:
            score += 20
        if any(b in name for b in ("cuda", "cu12", "cu13", "rocm", "hip", "sycl")):
            score -= 60
        if score > 0:
            scored.append((score, asset))
    if not scored:
        return None
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[0][1]


def _extract_sd_archive(arc_path: Path, dest_dir: Path) -> List[Path]:
    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: List[Path] = []
    is_tar = arc_path.name.lower().endswith((".tar.gz", ".tgz"))
    if is_tar:
        with tarfile.open(arc_path, "r:gz") as tf:
            for m in tf.getmembers()[:256]:
                base = Path(m.name.replace("\\", "/")).name
                low = base.lower()
                if not m.isfile() or ".." in m.name.split("/") or not base or base.startswith("."):
                    continue
                if not (low in SD_BIN_NAMES or low.endswith((".dll", ".so", ".dylib"))):
                    continue
                tgt = (dest_root / base).resolve()
                src = tf.extractfile(m)
                if tgt.parent != dest_root or src is None:
                    continue
                with src, open(tgt, "wb") as out_f:
                    shutil.copyfileobj(src, out_f)
                if os.name != "nt" and low in SD_BIN_NAMES:
                    os.chmod(tgt, 0o755)
                extracted.append(tgt)
        return extracted
    with zipfile.ZipFile(arc_path, "r") as zf:
        for info in zf.infolist()[:256]:
            base = Path(info.filename.replace("\\", "/")).name
            low = base.lower()
            if info.is_dir() or ".." in info.filename.split("/") or not base or base.startswith("."):
                continue
            if not (low in SD_BIN_NAMES or low.endswith((".dll", ".so", ".dylib"))):
                continue
            tgt = (dest_root / base).resolve()
            if tgt.parent != dest_root:
                continue
            with zf.open(info, "r") as src, open(tgt, "wb") as out_f:
                shutil.copyfileobj(src, out_f)
            if os.name != "nt" and low in SD_BIN_NAMES:
                os.chmod(tgt, 0o755)
            extracted.append(tgt)
    return extracted


def _stream_download_archive(
    dl_url: str,
    part_path: Path,
    arc_name: str,
    size_b: int,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]],
    cancel_ev: Optional[threading.Event],
) -> None:
    t0 = time.monotonic()
    dl_req = urllib.request.Request(dl_url, headers={"User-Agent": "AetherVault-MediaKiln/1.0"})
    done = 0
    with urllib.request.urlopen(dl_req, timeout=30.0) as dresp, open(part_path, "wb") as out_f:
        tot = int(dresp.headers.get("Content-Length") or size_b or 0)
        for _ in range(100000):
            if cancel_ev is not None and cancel_ev.is_set():
                raise RuntimeError("Download cancelled by user.")
            chunk = dresp.read(256 * 1024)
            if not chunk:
                break
            out_f.write(chunk)
            done += len(chunk)
            if progress_cb is not None:
                el = max(0.1, time.monotonic() - t0)
                progress_cb({
                    "filename": arc_name,
                    "downloaded_mb": round(done / (1024 * 1024), 1),
                    "total_mb": round(tot / (1024 * 1024), 1),
                    "percent": min(99.0, round((done / tot) * 100.0, 1)) if tot > 0 else 50.0,
                    "speed_mbps": round((done / (1024 * 1024)) / el, 2),
                    "elapsed_sec": int(el),
                })


def install_sd_vulkan_engine(
    base_dir: Path,
    *,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    cancel_ev: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    """Downloads & extracts the latest Vulkan `stable-diffusion.cpp` release into `bin/sd/`."""
    dest_dir = Path(base_dir).resolve() / "bin" / "sd"
    dest_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(SD_CPP_RELEASE_API, headers={"User-Agent": "AetherVault-MediaKiln/1.0"})
    with urllib.request.urlopen(req, timeout=20.0) as resp:
        rel = json.loads(resp.read().decode("utf-8"))
    asset = _pick_sd_release_asset(list(rel.get("assets") or []))
    if not asset or not asset.get("browser_download_url"):
        return {"ok": False, "error": f"No compatible stable-diffusion.cpp release asset found for {platform.system()}."}
    size_b = int(asset.get("size") or 0)
    dchk = avs_vram_guard.check_disk_headroom(dest_dir, needed_bytes=max(size_b * 3, 250 * 1024 * 1024))
    if not dchk.get("ok"):
        return {"ok": False, "error": dchk["message"]}
    arc_name = Path(str(asset.get("name") or "sd_vulkan.zip")).name
    arc_path = dest_dir / arc_name
    part_path = arc_path.with_name(arc_name + ".part")
    try:
        _stream_download_archive(str(asset["browser_download_url"]), part_path, arc_name, size_b, progress_cb, cancel_ev)
        os.replace(part_path, arc_path)
        files = _extract_sd_archive(arc_path, dest_dir)
        arc_path.unlink(missing_ok=True)
        sd_bin = find_sd_cli_binary(base_dir)
        if not sd_bin:
            return {"ok": False, "error": "Archive extracted, but no sd-cli binary was found inside."}
        return {"ok": True, "binary": str(sd_bin), "extracted_count": len(files), "tag": str(rel.get("tag_name") or "")}
    except Exception as exc:
        part_path.unlink(missing_ok=True)
        arc_path.unlink(missing_ok=True)
        return {"ok": False, "error": str(exc)}


def build_sd_cli_command(
    sd_bin: Path,
    model_path: Path,
    out_path: Path,
    *,
    prompt: str,
    negative_prompt: str = "",
    width: int = 512,
    height: int = 512,
    steps: int = 24,
    cfg_scale: float = 7.0,
    seed: int = -1,
    sampler: str = "dpm++2m",
    scheduler: str = "karras",
    clip_skip: int = -1,
    vae_on_cpu: bool = True,
    lora_dir: Optional[Path] = None,
    init_img: Optional[Path] = None,
    strength: float = 0.40,
    cpu_threads: int = 4,
) -> List[str]:
    """Builds a Polaris-safe, zero-shell=True argv list for `stable-diffusion.cpp` (.safetensors / .gguf / .ckpt)."""
    w = max(256, min(1536, (int(width or 512) // 64) * 64))
    h = max(256, min(1536, (int(height or 512) // 64) * 64))
    cmd = [
        str(sd_bin), "-m", str(model_path), "-p", str(prompt or "").strip(),
        "-n", str(negative_prompt or DEFAULT_NEGATIVE).strip(),
        "-W", str(w), "-H", str(h), "--steps", str(max(4, min(60, int(steps or 24)))),
        "--cfg-scale", f"{max(1.0, min(15.0, float(cfg_scale or 7.0))):.1f}",
        "--sampling-method", str(sampler or "dpm++2m"),
        "-t", str(max(1, int(cpu_threads or 4))), "--clip-on-cpu", "-o", str(out_path),
    ]
    sched = str(scheduler or "karras").strip().lower()
    if sched and sched != "auto":
        cmd.extend(["--scheduler", sched])
    if int(clip_skip or -1) > 0:
        cmd.extend(["--clip-skip", str(int(clip_skip))])
    if vae_on_cpu:
        cmd.append("--vae-on-cpu")
    if max(w, h) > 768:
        cmd.append("--vae-tiling")
    if lora_dir is not None and lora_dir.is_dir() and any(lora_dir.glob("*.safetensors")):
        cmd.extend(["--lora-model-dir", str(lora_dir)])
    if int(seed if seed is not None else -1) >= 0:
        cmd.extend(["-s", str(int(seed))])
    if init_img is not None:
        cmd.extend(["-i", str(init_img), "--strength", f"{max(0.15, min(0.75, float(strength))):.2f}"])
    return cmd


def embed_a1111_png_recipe(png_path: Path, meta: Dict[str, Any]) -> bool:
    """Writes A1111-compatible `parameters` & `kiln_meta` chunks straight into the output PNG."""
    try:
        from PIL import Image, PngImagePlugin
    except ImportError:
        return False
    try:
        recipe = (
            f"{meta.get('prompt', '')}\n"
            f"Negative prompt: {meta.get('negative', '')}\n"
            f"Steps: {meta.get('steps', 24)}, Sampler: {meta.get('sampler', 'dpm++2m')}, "
            f"Scheduler: {meta.get('scheduler', 'karras')}, CFG scale: {meta.get('cfg_scale', 7.0)}, "
            f"Seed: {meta.get('seed', -1)}, Size: {meta.get('width', 512)}x{meta.get('height', 512)}, "
            f"Model: {meta.get('model', 'unknown')}"
        )
        with Image.open(png_path) as img:
            info = PngImagePlugin.PngInfo()
            info.add_text("parameters", recipe)
            info.add_text("kiln_meta", json.dumps(meta, ensure_ascii=False))
            tmp = png_path.with_suffix(".kiln_tmp.png")
            img.save(tmp, format="PNG", pnginfo=info)
        os.replace(tmp, png_path)
        return True
    except Exception:
        return False


def _validate_local_kiln_url(raw_url: str) -> str:
    base = str(raw_url or DEFAULT_KILN_URL).strip().rstrip("/")
    parsed = urllib.parse.urlparse(base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return DEFAULT_KILN_URL
    if (parsed.hostname or "").lower() not in ("127.0.0.1", "localhost", "::1"):
        return DEFAULT_KILN_URL
    return base


def probe_kiln_sidecar(kiln_url: str = DEFAULT_KILN_URL, timeout: float = 1.5) -> Dict[str, Any]:
    """Checks if a local KilnStudio sidecar (`127.0.0.1:7865`) is online."""
    base = _validate_local_kiln_url(kiln_url)
    try:
        req = urllib.request.Request(f"{base}/api/status", headers={"User-Agent": "AetherVault-MediaKiln/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {"online": True, "url": base, "status": data}
    except Exception:
        return {"online": False, "url": base, "status": {}}


def _fetch_kiln_sidecar_token(base_url: str) -> str:
    try:
        req = urllib.request.Request(f"{base_url}/api/auth/token", headers={"User-Agent": "AetherVault-MediaKiln/1.0"})
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            return str((json.loads(resp.read().decode("utf-8")) or {}).get("token") or "")
    except Exception:
        return ""


def render_via_kiln_sidecar(
    gen_img_dir: Path,
    *,
    prompt: str,
    negative_prompt: str = "",
    width: int = 512,
    height: int = 512,
    steps: int = 24,
    cfg_scale: float = 7.0,
    seed: int = -1,
    hires_fix: bool = False,
    kiln_url: str = DEFAULT_KILN_URL,
    max_wait_sec: float = 180.0,
) -> Dict[str, Any]:
    """Submits a render job to a live local KilnStudio sidecar (with `X-Kiln-Token`) & pulls the finished PNG."""
    base = _validate_local_kiln_url(kiln_url)
    tok = _fetch_kiln_sidecar_token(base)
    before_files: set[str] = set()
    try:
        with urllib.request.urlopen(f"{base}/api/gallery", timeout=3.0) as g0:
            before_files = {str(it.get("filename") or "") for it in (json.loads(g0.read().decode("utf-8")).get("items") or [])}
    except Exception:
        pass
    body = {
        "prompt": str(prompt or "").strip(),
        "negative": str(negative_prompt or DEFAULT_NEGATIVE).strip(),
        "width": int(width or 512), "height": int(height or 512),
        "steps": int(steps or 24), "cfg_scale": float(cfg_scale or 7.0),
        "seed": int(seed if seed is not None else -1), "hires_fix": bool(hires_fix),
    }
    hdrs = {"Content-Type": "application/json", "User-Agent": "AetherVault-MediaKiln/1.0"}
    if tok:
        hdrs["X-Kiln-Token"] = tok
    req = urllib.request.Request(f"{base}/api/generate", data=json.dumps(body).encode("utf-8"), headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        queued = json.loads(resp.read().decode("utf-8"))
    if not queued.get("ok"):
        return {"ok": False, "error": str(queued.get("message") or "KilnStudio rejected job.")}

    deadline = time.monotonic() + max(5.0, float(max_wait_sec))
    for _ in range(int(max_wait_sec * 2) + 2):
        if time.monotonic() > deadline:
            return {"ok": False, "error": "KilnStudio sidecar render timed out."}
        time.sleep(0.5)
        with urllib.request.urlopen(f"{base}/api/gallery", timeout=4.0) as gp:
            items = json.loads(gp.read().decode("utf-8")).get("items") or []
        newest = next((it for it in items if str(it.get("filename") or "") not in before_files), None)
        if newest and newest.get("filename"):
            rname = Path(str(newest["filename"])).name
            with urllib.request.urlopen(f"{base}/outputs/{urllib.parse.quote(rname)}", timeout=15.0) as img_r:
                raw_png = img_r.read()
            gen_img_dir.mkdir(parents=True, exist_ok=True)
            out_name = f"aether_kiln_{int(time.time())}.png"
            (gen_img_dir / out_name).write_bytes(raw_png)
            return {"ok": True, "url": f"/generated_image/{out_name}", "source": f"KilnStudio Sidecar ({rname})"}
    return {"ok": False, "error": "KilnStudio sidecar did not produce an output PNG."}


def _run_hires_pass2(
    sd_bin: Path,
    model_path: Path,
    p1_path: Path,
    up_path: Path,
    out_path: Path,
    kw: Dict[str, Any],
) -> Tuple[int, int]:
    w0, h0 = int(kw["width"]), int(kw["height"])
    try:
        from PIL import Image
        fw = min(1024, (int(round(w0 * 1.5)) // 64) * 64)
        fh = min(1024, (int(round(h0 * 1.5)) // 64) * 64)
        with Image.open(p1_path) as im:
            im.resize((fw, fh), Image.Resampling.LANCZOS).save(up_path, format="PNG")
        cmd2 = build_sd_cli_command(
            sd_bin, model_path, out_path, prompt=kw["prompt"], negative_prompt=kw["negative_prompt"],
            width=fw, height=fh, steps=14, cfg_scale=kw["cfg_scale"], seed=kw["seed"],
            sampler=kw["sampler"], scheduler=kw["scheduler"], clip_skip=kw["clip_skip"],
            vae_on_cpu=kw["vae_on_cpu"], lora_dir=kw["lora_dir"], init_img=up_path, strength=0.40,
            cpu_threads=kw["cpu_threads"],
        )
        proc2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=240)
        if proc2.returncode == 0 and out_path.is_file():
            return fw, fh
    except Exception:
        pass
    if p1_path.is_file() and not out_path.is_file():
        os.replace(p1_path, out_path)
    return w0, h0


def run_sd_cli_render(
    base_dir: Path,
    gen_img_dir: Path,
    model_path: Path,
    *,
    prompt: str,
    negative_prompt: str = "",
    lora_name: str = "",
    lora_scale: float = 0.8,
    width: int = 512,
    height: int = 512,
    steps: int = 24,
    cfg_scale: float = 7.0,
    seed: int = -1,
    sampler: str = "dpm++2m",
    scheduler: str = "karras",
    clip_skip: int = -1,
    vae_on_cpu: bool = True,
    hires_fix: bool = False,
) -> Dict[str, Any]:
    """Executes local `.safetensors`/`.gguf`/`.ckpt` rendering via `sd-cli` subprocess (0 MB VRAM leak)."""
    sd_bin = find_sd_cli_binary(base_dir)
    if not sd_bin:
        return {"ok": False, "error": "Vulkan sd-cli not installed in bin/sd/."}
    dchk = avs_vram_guard.check_disk_headroom(gen_img_dir, needed_bytes=64 * 1024 * 1024)
    if not dchk.get("ok"):
        return {"ok": False, "error": dchk["message"]}
    eff_prompt = str(prompt or "").strip()
    if lora_name and f"<lora:{lora_name}:" not in eff_prompt:
        eff_prompt = f"{eff_prompt}, <lora:{Path(lora_name).stem}:{float(lora_scale or 0.8):.2f}>"
    gen_img_dir.mkdir(parents=True, exist_ok=True)
    stamp = int(time.time())
    out_name = f"aether_kiln_{stamp}.png"
    out_path = gen_img_dir / out_name
    p1_path = (gen_img_dir / f".kiln_p1_{stamp}.png") if hires_fix else out_path
    up_path = gen_img_dir / f".kiln_up_{stamp}.png"
    kw = {
        "prompt": eff_prompt, "negative_prompt": negative_prompt, "width": width or 512,
        "height": height or 512, "steps": steps or 24, "cfg_scale": cfg_scale or 7.0,
        "seed": seed if seed is not None else -1, "sampler": sampler, "scheduler": scheduler,
        "clip_skip": clip_skip, "vae_on_cpu": vae_on_cpu,
        "lora_dir": Path(base_dir).resolve() / "models" / "loras",
        "cpu_threads": max(2, (os.cpu_count() or 4) // 2),
    }
    t0 = time.monotonic()
    try:
        cmd1 = build_sd_cli_command(sd_bin, model_path, p1_path, **kw)
        proc1 = subprocess.run(cmd1, capture_output=True, text=True, timeout=240)
        if proc1.returncode != 0 or not p1_path.is_file():
            return {"ok": False, "error": f"sd-cli failed (exit {proc1.returncode}): {(proc1.stderr or proc1.stdout or '')[-240:]}"}
        fw, fh = _run_hires_pass2(sd_bin, model_path, p1_path, up_path, out_path, kw) if hires_fix else (kw["width"], kw["height"])
        embed_a1111_png_recipe(out_path, {
            "prompt": eff_prompt, "negative": negative_prompt or DEFAULT_NEGATIVE,
            "width": fw, "height": fh, "steps": kw["steps"], "cfg_scale": kw["cfg_scale"],
            "seed": kw["seed"], "sampler": sampler, "scheduler": scheduler,
            "model": model_path.name, "elapsed": round(time.monotonic() - t0, 1),
        })
        return {"ok": True, "url": f"/generated_image/{out_name}", "source": f"MediaKiln Vulkan sd-cli ({model_path.name})"}
    finally:
        for tmp in (p1_path, up_path):
            if tmp != out_path and tmp.exists():
                tmp.unlink(missing_ok=True)


def generate_with_media_kiln(
    base_dir: Path,
    gen_img_dir: Path,
    cfg: Dict[str, Any],
    *,
    prompt: str,
    negative_prompt: str = "",
    chosen_img: Optional[Dict[str, Any]] = None,
    chosen_lora: Optional[Dict[str, Any]] = None,
    lora_scale: float = 0.8,
    steps: int = 0,
    guidance: float = 0.0,
    width: int = 0,
    height: int = 0,
    seed: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Tier-1 MediaKiln dispatcher: uses native `sd-cli` for `.safetensors`/`.gguf`/`.ckpt`, else live KilnStudio sidecar."""
    if chosen_img and chosen_img.get("format") == "single_file" and find_sd_cli_binary(base_dir) is not None:
        mpath = Path(str(chosen_img.get("path") or ""))
        if mpath.is_file() and mpath.suffix.lower() in (".safetensors", ".gguf", ".ckpt"):
            res = run_sd_cli_render(
                base_dir, gen_img_dir, mpath, prompt=prompt, negative_prompt=negative_prompt,
                lora_name=(chosen_lora.get("name", "") if chosen_lora else ""), lora_scale=lora_scale,
                width=width or 512, height=height or 512, steps=steps or 24, cfg_scale=guidance or 7.0,
                seed=int(seed) if seed is not None else -1,
                sampler=str(cfg.get("kiln_sampler") or "dpm++2m"),
                scheduler=str(cfg.get("kiln_scheduler") or "karras"),
                clip_skip=int(cfg.get("kiln_clip_skip") or -1),
                vae_on_cpu=bool(cfg.get("kiln_vae_on_cpu", True)),
                hires_fix=bool(cfg.get("kiln_hires_fix", False)),
            )
            if res.get("ok"):
                return res
    kurl = str(cfg.get("kiln_url") or DEFAULT_KILN_URL)
    if probe_kiln_sidecar(kurl, timeout=0.6).get("online"):
        try:
            res_sc = render_via_kiln_sidecar(
                gen_img_dir, prompt=prompt, negative_prompt=negative_prompt,
                width=width or 512, height=height or 512, steps=steps or 24,
                cfg_scale=guidance or 7.0, seed=int(seed) if seed is not None else -1,
                hires_fix=bool(cfg.get("kiln_hires_fix", False)), kiln_url=kurl,
            )
            if res_sc.get("ok"):
                return res_sc
        except Exception:
            return None
    return None


def get_media_kiln_status(base_dir: Path, cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Returns live MediaKiln status: local `sd-cli`, KilnStudio sidecar, catalog bookmarks & tag lists."""
    root = Path(base_dir).resolve()
    sd_bin = find_sd_cli_binary(root)
    kurl = str((cfg or {}).get("kiln_url") or DEFAULT_KILN_URL)
    sidecar = probe_kiln_sidecar(kurl, timeout=0.6)
    cat = load_model_catalog(root)
    tset = set()
    for tdir in (root / "fieldkit" / "kiln" / "tag_lists", root / "tag_lists"):
        if tdir.is_dir():
            for p in tdir.iterdir():
                if p.is_file() and p.suffix.lower() in (".txt", ".csv"):
                    tset.add(p.name)
    tfiles = sorted(tset)
    return {
        "ok": True,
        "version": MEDIA_KILN_VERSION,
        "sd_cli_installed": sd_bin is not None,
        "sd_cli_path": str(sd_bin) if sd_bin else "",
        "sidecar_online": bool(sidecar.get("online")),
        "sidecar_url": sidecar.get("url", kurl),
        "catalog_count": len(cat),
        "catalog": list(cat.values()),
        "tag_lists": tfiles,
        "settings": {
            "kiln_url": kurl,
            "kiln_vae_on_cpu": bool((cfg or {}).get("kiln_vae_on_cpu", True)),
            "kiln_hires_fix": bool((cfg or {}).get("kiln_hires_fix", False)),
            "kiln_scheduler": str((cfg or {}).get("kiln_scheduler") or "karras"),
            "kiln_clip_skip": int((cfg or {}).get("kiln_clip_skip") or -1),
        },
    }


def dispatch_remote_kiln_job(
    desktop_base_url: str,
    prompt: str,
    *,
    bearer_token: str = "",
    negative_prompt: str = "",
    width: int = 512,
    height: int = 512,
    steps: int = 20,
    timeout: float = 120.0,
) -> Dict[str, Any]:
    """Dispatches a MediaKiln image job to a LAN Desktop Fieldkit rig over Bearer-authenticated HTTP (LINK-06)."""
    base = str(desktop_base_url or "").strip().rstrip("/")
    if not base.startswith(("http://", "https://")):
        return {"ok": False, "error": "Provide a valid http(s) Desktop Rig URL."}
    url = f"{base}/api/kiln/generate"
    payload = json.dumps({
        "prompt": str(prompt or "").strip(),
        "negative_prompt": str(negative_prompt or ""),
        "width": max(256, min(1536, int(width or 512))),
        "height": max(256, min(1536, int(height or 512))),
        "steps": max(4, min(60, int(steps or 20))),
    }).encode("utf-8")
    hdrs = {"Content-Type": "application/json", "User-Agent": "Fieldkit-RemoteKiln/1.0"}
    if bearer_token:
        hdrs["Authorization"] = f"Bearer {bearer_token}"
    try:
        req = urllib.request.Request(url, data=payload, headers=hdrs, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ctype = str(resp.headers.get("Content-Type") or "application/json")
        if "image/" in ctype.lower():
            return {"ok": True, "content_type": ctype, "bytes": raw}
        return json.loads(raw.decode("utf-8", errors="replace"))
    except Exception as exc:
        return {"ok": False, "error": f"Remote MediaKiln offload failed: {exc}"}


def run_self_test() -> str:
    import tempfile as _tf
    with _tf.TemporaryDirectory(prefix="kiln_st_") as td:
        root = Path(td)
        bm = bookmark_model_entry(root, {"repo_id": "owner/demo-sdxl", "filename": "demo_fp16.safetensors", "type": "image", "size_gb": 3.4})
        assert bm["ok"] and bm["count"] == 1
        cmd = build_sd_cli_command(Path("sd-cli"), Path("m.safetensors"), Path("o.png"), prompt="owl", width=768, height=1024)
        assert "--vae-on-cpu" in cmd and "--vae-tiling" in cmd and "--scheduler" in cmd
    return "MEDIA_KILN_SELFTEST_OK"
