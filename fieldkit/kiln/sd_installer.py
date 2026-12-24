#!/usr/bin/env python3
"""
sd_installer.py — Chunked Progress Downloader + Engine Installer for stable-diffusion.cpp (Vulkan)
and llama.cpp (CPU-only, 0 MB VRAM for Tag Forger). 100% Python Standard Library.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import threading
import time
import urllib.request
import tarfile
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from fieldkit import vram_guard

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BIN_DIR = ROOT_DIR / "bin"
LLAMA_BIN_DIR = BIN_DIR / "llama"
SD_RELEASES_API = "https://api.github.com/repos/leejet/stable-diffusion.cpp/releases/latest"
SD_RELEASES_WEB = "https://github.com/leejet/stable-diffusion.cpp/releases/latest"
LLAMA_RELEASES_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"
LLAMA_RELEASES_WEB = "https://github.com/ggml-org/llama.cpp/releases/latest"


def _emit_progress(
    cb: Optional[Callable[[Dict[str, Any]], None]],
    label: str,
    done_b: int,
    total_b: int,
    t0: float,
    phase: str = "downloading",
) -> None:
    if not cb:
        return
    dt = max(0.05, time.monotonic() - t0)
    speed = done_b / dt
    pct = round((done_b / total_b) * 100.0, 1) if total_b > 0 else 0.0
    eta = int((total_b - done_b) / speed) if (total_b > done_b and speed > 1024) else 0
    cb({
        "active": phase not in ("done", "error", "cancelled"),
        "phase": phase,
        "label": label,
        "downloaded_mb": round(done_b / (1024 ** 2), 1),
        "total_mb": round(total_b / (1024 ** 2), 1),
        "percent": min(100.0, pct),
        "speed_mb_s": round(speed / (1024 ** 2), 2),
        "eta_sec": eta,
    })


def stream_download_file(
    url: str,
    dest_path: Path,
    *,
    label: str = "Downloading",
    headers: Optional[Dict[str, str]] = None,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    timeout: float = 60.0,
) -> Tuple[bool, str]:
    """Downloads a file in 256 KB chunks with resume support, live speed/ETA, and cancellation."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = dest_path.with_suffix(dest_path.suffix + ".part")
    existing = part_path.stat().st_size if part_path.is_file() else 0

    req_headers = {"User-Agent": "KilnStudio/0.3"}
    if headers:
        req_headers.update(headers)
    if existing > 0:
        req_headers["Range"] = f"bytes={existing}-"

    try:
        req = urllib.request.Request(url, headers=req_headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            resuming = (status == 206 and existing > 0)
            clen = int(resp.headers.get("Content-Length") or 0)
            total_b = (existing + clen) if (resuming and clen > 0) else clen
            done_b = existing if resuming else 0
            mode = "ab" if resuming else "wb"
            t0 = time.monotonic()
            last_tick = 0.0
            _emit_progress(progress_cb, label, done_b, total_b, t0, "downloading")

            with open(part_path, mode) as out:
                for _ in range(2_000_000):
                    if cancel_event and cancel_event.is_set():
                        _emit_progress(progress_cb, label, done_b, total_b, t0, "cancelled")
                        return False, f"Cancelled download: {label}"
                    chunk = resp.read(262144)
                    if not chunk:
                        break
                    out.write(chunk)
                    done_b += len(chunk)
                    now = time.monotonic()
                    if (now - last_tick) >= 0.25:
                        last_tick = now
                        _emit_progress(progress_cb, label, done_b, total_b, t0, "downloading")

            os.replace(part_path, dest_path)
            _emit_progress(progress_cb, label, done_b, max(total_b, done_b), t0, "done")
            return True, f"Downloaded {dest_path.name} ({round(done_b / (1024**2), 1)} MB)."
    except Exception as exc:
        _emit_progress(progress_cb, label, 0, 0, time.monotonic(), "error")
        return False, f"Download failed ({exc})."


def find_sd_binary(bin_dir: Path = BIN_DIR) -> Optional[Path]:
    env_bin = str(os.environ.get("SD_CPP_BIN") or "").strip()
    if env_bin and Path(env_bin).is_file():
        return Path(env_bin).resolve()
    names = ("sd-cli.exe", "sd.exe") if os.name == "nt" else ("sd-cli", "sd")
    for sub in (bin_dir, bin_dir / "sd"):
        for name in names:
            cand = sub / name
            if cand.is_file():
                return cand.resolve()
    for name in names:
        direct = bin_dir / name
        if direct.is_file():
            return direct.resolve()
    if bin_dir.is_dir():
        for name in names:
            for hit in sorted(bin_dir.glob(f"*/{name}"))[:6]:
                if hit.is_file():
                    return hit.resolve()
    return None


def find_llama_binary(bin_dir: Path = LLAMA_BIN_DIR) -> Optional[Path]:
    env_bin = str(os.environ.get("LLAMA_CPP_BIN") or "").strip()
    if env_bin and Path(env_bin).is_file():
        return Path(env_bin).resolve()
    names = ("llama-completion.exe", "llama-cli.exe", "llama.exe") if os.name == "nt" else ("llama-completion", "llama-cli", "llama")
    for name in names:
        direct = bin_dir / name
        if direct.is_file():
            return direct.resolve()
    if bin_dir.is_dir():
        for name in names:
            for hit in sorted(bin_dir.rglob(name))[:6]:
                if hit.is_file():
                    return hit.resolve()
    return None


def _pick_asset(assets: List[Dict[str, Any]], *, want_gpu: bool) -> Optional[Dict[str, Any]]:
    sys_name = platform.system().lower()
    want_os = "win" if sys_name == "windows" else ("linux" if sys_name == "linux" else "macos")
    os_tokens = ("win",) if want_os == "win" else (("linux", "ubuntu") if want_os == "linux" else ("macos", "darwin", "osx"))
    scored: List[Tuple[int, Dict[str, Any]]] = []
    for asset in assets:
        name = str(asset.get("name") or "").lower()
        if not name.endswith((".zip", ".tar.gz", ".tgz")) or not any(tok in name for tok in os_tokens):
            continue
        score = 10 if ("x64" in name or "x86_64" in name or "64" in name) else 0
        if want_gpu:
            if "vulkan" in name:
                score += 100
            elif want_os == "macos" and "metal" in name:
                score += 90
            elif "avx2" in name:
                score += 20
            if any(bad in name for bad in ("cuda", "cu12", "cu13", "rocm", "hip", "sycl")):
                score -= 60
        else:
            if "cpu" in name or "avx2" in name:
                score += 100
            if any(bad in name for bad in ("cuda", "cu12", "cu13", "rocm", "hip", "vulkan", "sycl", "opencl", "arm64")):
                score -= 80
        if score > 0:
            scored.append((score, asset))
    if not scored:
        return None
    scored.sort(key=lambda item: item[0], reverse=True)
    return scored[0][1]


def _safe_extract_tar(arc_path: Path, dest_root: Path, keep_names: Tuple[str, ...]) -> List[Path]:
    extracted: List[Path] = []
    with tarfile.open(arc_path, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            base = Path(member.name.replace("\\", "/")).name
            low = base.lower()
            if ".." in member.name.split("/") or not base or base.startswith("."):
                continue
            if not (low.endswith((".exe", ".dll", ".so", ".dylib")) or low in keep_names):
                continue
            target = (dest_root / base).resolve()
            src = tf.extractfile(member)
            if target.parent != dest_root or src is None:
                continue
            with src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            if os.name != "nt" and low in keep_names:
                os.chmod(target, 0o755)
            extracted.append(target)
    return extracted


def _safe_extract_bins(zip_path: Path, dest_dir: Path, keep_names: Tuple[str, ...]) -> List[Path]:
    extracted: List[Path] = []
    dest_root = dest_dir.resolve()
    if zip_path.name.lower().endswith((".tar.gz", ".tgz")):
        return _safe_extract_tar(zip_path, dest_root, keep_names)
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            base = Path(member.filename).name
            low = base.lower()
            if not base or base.startswith("."):
                continue
            if not (low.endswith((".exe", ".dll", ".so", ".dylib")) or low in keep_names):
                continue
            target = (dest_root / base).resolve()
            if target.parent != dest_root:
                continue
            with zf.open(member, "r") as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)
            if os.name != "nt" and low in keep_names:
                os.chmod(target, 0o755)
            extracted.append(target)
    return extracted


def _install_github_engine(
    *,
    api_url: str,
    web_url: str,
    dest_dir: Path,
    want_gpu: bool,
    label_prefix: str,
    keep_names: Tuple[str, ...],
    finder: Callable[[Path], Optional[Path]],
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Tuple[bool, str]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(api_url, headers={"User-Agent": "KilnStudio/0.3"})
    try:
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            release = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return False, f"GitHub release check failed ({exc}). Manual link: {web_url}"

    asset = _pick_asset(release.get("assets") or [], want_gpu=want_gpu)
    if not asset:
        return False, f"No matching archive for {platform.system()}. Grab manually: {web_url}"

    size_b = int(asset.get("size") or 0)
    disk = vram_guard.check_disk_headroom(dest_dir, needed_bytes=max(size_b * 3, 250 * 1024 * 1024))
    if not disk.get("ok"):
        return False, str(disk.get("message") or "Insufficient disk space.")

    zip_tmp = dest_dir / str(asset.get("name") or "engine.zip")
    if log_fn:
        log_fn(f"[{label_prefix}] Downloading {zip_tmp.name} ({round(size_b / (1024**2), 1)} MB)...")

    ok, msg = stream_download_file(
        str(asset.get("browser_download_url") or ""),
        zip_tmp,
        label=f"{label_prefix}: {zip_tmp.name}",
        progress_cb=progress_cb,
        cancel_event=cancel_event,
        timeout=120.0,
    )
    if not ok:
        return False, msg

    try:
        files = _safe_extract_bins(zip_tmp, dest_dir, keep_names)
    except Exception as exc:
        return False, f"Extract failed ({exc})."
    finally:
        if zip_tmp.exists():
            zip_tmp.unlink()

    found = finder(dest_dir)
    if not found:
        return False, f"Extracted {len(files)} file(s), but expected binary was not found in {dest_dir}."
    return True, f"Installed {found.name} ({len(files)} file(s)) in {dest_dir.name}/."


def install_latest_sd_vulkan(
    bin_dir: Path = BIN_DIR,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Tuple[bool, str]:
    return _install_github_engine(
        api_url=SD_RELEASES_API,
        web_url=SD_RELEASES_WEB,
        dest_dir=bin_dir,
        want_gpu=True,
        label_prefix="SD Vulkan",
        keep_names=("sd-cli", "sd"),
        finder=find_sd_binary,
        progress_cb=progress_cb,
        cancel_event=cancel_event,
        log_fn=log_fn,
    )


def install_latest_llama_cpu(
    bin_dir: Path = LLAMA_BIN_DIR,
    progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    cancel_event: Optional[threading.Event] = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> Tuple[bool, str]:
    return _install_github_engine(
        api_url=LLAMA_RELEASES_API,
        web_url=LLAMA_RELEASES_WEB,
        dest_dir=bin_dir,
        want_gpu=False,
        label_prefix="llama.cpp CPU",
        keep_names=("llama-completion", "llama-cli", "llama"),
        finder=find_llama_binary,
        progress_cb=progress_cb,
        cancel_event=cancel_event,
        log_fn=log_fn,
    )
