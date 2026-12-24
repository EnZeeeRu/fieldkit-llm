"""
fieldkit/vram_guard.py — 3-Tier Memory Router & Hardware Failsafe Guard (v8.0.0 Aries).
Routes:
  Tier 1 (GPU VRAM)   : One active GGUF model with stepped partial-offload ladder & optional KV-in-RAM (`offload_kqv=False`).
  Tier 2 (System RAM) : Non-LLM studio services + optional gentle OS Standby File Cache warmer (0 MB VRAM, auto-dropped by OS if needed).
  Tier 3 (SSD)        : Cold `.gguf` library at 0% RAM, 0% VRAM, 0% idle heat.

Hard Failsafes:
  - Never over-packs Dual-Resident VRAM beyond detected GPU capacity minus Windows desktop margin (1.8 GB).
  - Steps down GPU layers gracefully (`-1 -> 28 -> 20 -> 12 -> 0`) instead of crashing or jumping straight to 100% CPU.
  - Background OS-cache preloader enforces a strict 70% RAM ceiling and >= 6 GB free RAM floor, throttled in 4 MB chunks,
    and aborts immediately whenever generation or model loading starts.
"""
from __future__ import annotations

import re
import struct
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

DESKTOP_VRAM_RESERVE_GB = 1.8   # Windows DWM + browser safety cushion
MIN_FREE_RAM_FOR_WARM_GB = 6.0  # Never warm-cache if less than 6 GB system RAM is free
MAX_RAM_PCT_FOR_WARM = 70.0     # Abort warm-cache immediately if system RAM > 70%
OS_RAM_SAFETY_FLOOR_GB = 2.0    # Always keep >= 2.0 GB System RAM free for OS/desktop
OS_DISK_SAFETY_FLOOR_GB = 2.0   # Always keep >= 2.0 GB free disk space before downloads
UNKNOWN_DOWNLOAD_RESERVE_GB = 6.0  # Conservative headroom when server omits Content-Length



_SPLIT_GGUF_RE = re.compile(r"^(.*)-(\d{5})-of-(\d{5})\.gguf$", re.IGNORECASE)


def get_gguf_total_size_gb(model_path: Optional[Path]) -> float:
    """Returns total size in GB, summing ALL sibling shards for split GGUFs (e.g. -00001-of-00003.gguf)."""
    if model_path is None:
        return 0.0
    p = Path(model_path)
    if not p.is_file():
        return 0.0
    m = _SPLIT_GGUF_RE.match(p.name)
    if m and p.parent.is_dir():
        prefix, total_str = m.group(1), m.group(3)
        total_bytes = 0
        for cand in sorted(p.parent.glob(f"{prefix}-*-of-{total_str}.gguf"))[:32]:
            if cand.is_file():
                total_bytes += cand.stat().st_size
        if total_bytes > 0:
            return round(total_bytes / (1024 ** 3), 3)
    return round(p.stat().st_size / (1024 ** 3), 3)


def check_disk_headroom(
    target_dir: Path,
    needed_bytes: int,
    safety_floor_gb: float = OS_DISK_SAFETY_FLOOR_GB,
    *,
    require_unknown_reserve: bool = False,
) -> Dict[str, Any]:
    """Prevents huge Hugging Face / specialist downloads from filling your OS drive (fail-closed on probe error)."""
    try:
        tdir = Path(target_dir)
        tdir.mkdir(parents=True, exist_ok=True)
        free_b = shutil.disk_usage(str(tdir)).free
        free_gb = round(free_b / (1024 ** 3), 2)
        if int(needed_bytes or 0) > 0:
            need_gb = round(int(needed_bytes) / (1024 ** 3), 2)
        elif require_unknown_reserve:
            need_gb = float(UNKNOWN_DOWNLOAD_RESERVE_GB)
        else:
            need_gb = 0.0
        min_req_gb = round(need_gb + float(safety_floor_gb), 2)
        ok = free_gb >= min_req_gb
        if ok:
            msg = f"Disk OK ({free_gb:.1f} GB free for {need_gb:.1f} GB estimate)."
        elif int(needed_bytes or 0) <= 0 and require_unknown_reserve:
            msg = (
                f"PC Ward blocked download (missing Content-Length): requires at least {min_req_gb:.1f} GB free "
                f"({UNKNOWN_DOWNLOAD_RESERVE_GB:.0f} GB safety reserve + {safety_floor_gb:.0f} GB OS cushion), but only {free_gb:.1f} GB free."
            )
        else:
            msg = f"PC Ward blocked download: needs {need_gb:.1f} GB + {safety_floor_gb:.1f} GB OS cushion ({min_req_gb:.1f} GB), but only {free_gb:.1f} GB free on disk."
        return {"ok": ok, "free_gb": free_gb, "needed_gb": need_gb, "min_required_gb": min_req_gb, "message": msg}
    except Exception as exc:
        return {
            "ok": False,
            "free_gb": 0.0,
            "needed_gb": round(max(0, int(needed_bytes or 0)) / (1024 ** 3), 2),
            "min_required_gb": round(float(safety_floor_gb), 2),
            "message": f"PC Ward blocked download: disk space probe failed closed ({exc}).",
        }


def check_pc_ward_safety(
    *,
    model_size_gb: float,
    total_vram_gb: float = 0.0,
    used_vram_mb: float = 0.0,
    free_ram_gb: float = 0.0,
    n_ctx: int = 4096,
    kv_quant: str = "fp16",
    mmproj_size_gb: float = 0.0,
    force_override: bool = False,
) -> Dict[str, Any]:
    """
    PC Ward Hard OOM Circuit Breaker:
    Ensures a huge model (+ KV cache + optional mmproj vision projector + backend overhead) NEVER
    exceeds (usable GPU VRAM + safe free System RAM), keeping a strict 2.0 GB OS RAM safety floor.
    """
    m_gb = max(0.1, float(model_size_gb or 0.0))
    mm_gb = max(0.0, float(mmproj_size_gb or 0.0))
    tot_vram = max(0.0, float(total_vram_gb or 0.0))
    used_vram_gb = max(0.0, float(used_vram_mb or 0.0) / 1024.0)
    usable_vram_gb = round(max(0.0, min(tot_vram - DESKTOP_VRAM_RESERVE_GB, tot_vram - used_vram_gb - 0.6)), 2) if tot_vram > 0 else 0.0
    raw_free_ram = max(0.0, float(free_ram_gb or 0.0))
    usable_ram_gb = round(max(0.0, raw_free_ram - OS_RAM_SAFETY_FLOOR_GB), 2)

    q_norm = str(kv_quant or "fp16").strip().lower()
    kv_mult = 0.28 if q_norm in ("q4", "q4_0", "q4_k") else (0.52 if q_norm in ("q8", "q8_0") else 1.0)
    kv_per_4k = max(0.28, min(1.8, 0.14 * m_gb + 0.22))
    kv_gb = round(kv_per_4k * (max(512, int(n_ctx or 4096)) / 4096.0) * kv_mult, 2)
    needed_total_gb = round(m_gb + mm_gb + kv_gb + 0.75, 2)

    safe_envelope_gb = round(usable_vram_gb + usable_ram_gb, 2) if raw_free_ram > 0.1 else round(max(usable_vram_gb, m_gb + 1.0), 2)
    max_safe_gguf_gb = round(max(0.5, safe_envelope_gb - 1.3), 1)
    exceeds_pc = (raw_free_ram > 0.1) and (needed_total_gb > safe_envelope_gb)

    if exceeds_pc and not force_override:
        return {
            "ok": False,
            "allowed": False,
            "blocked": True,
            "risk_tier": "blocked",
            "needed_total_gb": needed_total_gb,
            "usable_vram_gb": usable_vram_gb,
            "usable_ram_gb": usable_ram_gb,
            "safe_envelope_gb": safe_envelope_gb,
            "max_safe_gguf_gb": max_safe_gguf_gb,
            "reason": (
                f"PC Ward blocked unsafe load: model needs ~{needed_total_gb:.1f} GB ({m_gb:.1f} GB weights + {kv_gb:.1f} GB KV"
                + (f" + {mm_gb:.1f} GB mmproj" if mm_gb > 0 else "")
                + f") but your PC has ~{safe_envelope_gb:.1f} GB safe headroom ({usable_vram_gb:.1f} GB VRAM + {usable_ram_gb:.1f} GB RAM "
                f"keeping {OS_RAM_SAFETY_FLOOR_GB:.0f} GB OS safety floor). Pick a smaller quant (<= {max_safe_gguf_gb:.1f} GB) or free RAM first."
            ),
        }

    tier = "green" if (usable_vram_gb >= needed_total_gb) else ("amber" if (safe_envelope_gb >= needed_total_gb + 1.5) else "red")
    return {
        "ok": True,
        "allowed": True,
        "blocked": False,
        "risk_tier": tier,
        "needed_total_gb": needed_total_gb,
        "usable_vram_gb": usable_vram_gb,
        "usable_ram_gb": usable_ram_gb,
        "safe_envelope_gb": safe_envelope_gb,
        "max_safe_gguf_gb": max_safe_gguf_gb,
        "reason": f"PC Ward OK ({tier.upper()}): ~{needed_total_gb:.1f} GB needed vs ~{safe_envelope_gb:.1f} GB safe VRAM+RAM envelope.",
    }


def build_host_specs_dashboard_line(
    *,
    gpu_name: str = "",
    total_vram_gb: float = 0.0,
    total_ram_gb: float = 0.0,
    free_ram_gb: float = 0.0,
) -> str:
    """Compact ~18-token hardware summary injected into the ArVOS Dashboard so the LLM knows exact PC limits."""
    usable_v = max(0.0, float(total_vram_gb or 0.0) - DESKTOP_VRAM_RESERVE_GB) if total_vram_gb > 0 else 0.0
    usable_r = max(0.0, float(free_ram_gb or 0.0) - OS_RAM_SAFETY_FLOOR_GB) if free_ram_gb > 0 else 0.0
    max_gguf = round(max(1.0, usable_v + usable_r - 1.3), 1) if (usable_v + usable_r) > 1.5 else 4.0
    gpu_s = f"{gpu_name[:26]} ({total_vram_gb:.1f} GB VRAM)" if total_vram_gb > 0 else "CPU-Only (0 GB dedicated VRAM)"
    ram_s = f"{total_ram_gb:.1f} GB RAM ({free_ram_gb:.1f} GB free)" if total_ram_gb > 0 else f"{free_ram_gb:.1f} GB free RAM"
    return f"GPU: {gpu_s} | {ram_s} | Safe Max Local GGUF: ~{max_gguf:.1f} GB (PC Ward ON)"


def estimate_model_vram_gb(model_size_gb: float, n_ctx: int = 4096, offload_kqv: bool = True) -> float:
    """Conservative VRAM estimate: weights + compute buffers (~0.65 GB) + KV cache (when on GPU)."""
    ctx_k = max(1.0, float(n_ctx or 4096) / 1024.0)
    kv_gb = (0.16 * ctx_k) if offload_kqv else 0.0
    compute_overhead_gb = 0.65
    return round(float(model_size_gb) + compute_overhead_gb + kv_gb, 2)


def build_stepped_offload_plan(
    model_size_gb: float,
    total_vram_gb: float,
    used_vram_mb: float = 0.0,
    n_ctx: int = 4096,
    user_gpu_layers: str = "auto",
    kv_cache_in_ram: bool = False,
) -> Dict[str, Any]:
    """
    Computes a safe, ordered list of `(n_gpu_layers, offload_kqv, label)` attempts so tight GPUs
    (like 8 GB cards loading a 6.5-7.5 GB GGUF) maximize VRAM without triggering harsh OOM cliffs.
    """
    raw_mode = str(user_gpu_layers or "auto").strip().lower()
    offload_kqv = not bool(kv_cache_in_ram)

    # Explicit manual override (e.g. "0", "20", "28", "-1")
    if raw_mode not in ("auto", ""):
        try:
            manual_ngl = int(raw_mode)
            if manual_ngl == 0:
                return {
                    "attempts": [(0, False, "Manual CPU Only (0 layers)")],
                    "usable_vram_gb": 0.0,
                    "est_need_gb": round(model_size_gb, 2),
                    "tight_vram": False,
                    "note": "Manual CPU-only mode selected.",
                }
            attempts = [(manual_ngl, offload_kqv, f"Manual GPU ({manual_ngl} layers)")]
            if offload_kqv:
                attempts.append((manual_ngl, False, f"Manual GPU ({manual_ngl} layers, KV->RAM)"))
            attempts.append((0, False, "CPU Safe Fallback (0 layers)"))
            return {
                "attempts": attempts,
                "usable_vram_gb": round(max(0.0, total_vram_gb - DESKTOP_VRAM_RESERVE_GB), 2),
                "est_need_gb": estimate_model_vram_gb(model_size_gb, n_ctx, offload_kqv),
                "tight_vram": False,
                "note": f"Manual layer override ({manual_ngl}) with KV-in-RAM & CPU safety net.",
            }
        except Exception:
            pass

    used_gb = max(0.0, float(used_vram_mb or 0.0) / 1024.0)
    # Use the safer of (total - desktop reserve) vs (total - currently used - 0.6 GB cushion)
    usable_vram_gb = 0.0
    if total_vram_gb > 0:
        usable_vram_gb = max(0.5, min(total_vram_gb - DESKTOP_VRAM_RESERVE_GB, total_vram_gb - used_gb - 0.6))

    need_full_gb = estimate_model_vram_gb(model_size_gb, n_ctx, offload_kqv=True)
    need_nkvo_gb = estimate_model_vram_gb(model_size_gb, n_ctx, offload_kqv=False)

    attempts: List[Tuple[int, bool, str]] = []
    tight = False
    note = "Model fits comfortably in dedicated VRAM."

    if total_vram_gb <= 0:
        # Unknown VRAM size (Linux/non-WMI): try full GPU first, then step down safely
        attempts = [
            (-1, offload_kqv, "Vulkan GPU (All layers)"),
            (-1, False, "Vulkan GPU (All layers, KV->RAM)"),
            (24, False, "Hybrid GPU (24 layers + RAM)"),
            (16, False, "Hybrid GPU (16 layers + RAM)"),
            (0, False, "CPU Safe Fallback (0 layers)"),
        ]
        note = "GPU VRAM capacity unreported; armed full stepped fallback ladder."
    elif need_full_gb <= usable_vram_gb and offload_kqv:
        attempts = [
            (-1, True, "Vulkan GPU (All layers)"),
            (-1, False, "Vulkan GPU (All layers, KV->RAM)"),
            (24, False, "Hybrid GPU (24 layers + RAM)"),
            (16, False, "Hybrid GPU (16 layers + RAM)"),
            (0, False, "CPU Safe Fallback (0 layers)"),
        ]
    elif need_nkvo_gb <= usable_vram_gb:
        tight = True
        note = f"Tight fit ({model_size_gb:.1f} GB model on {total_vram_gb:.1f} GB VRAM): routing KV cache to RAM keeps weights in VRAM."
        attempts = [
            (-1, False, "Vulkan GPU (All weights in VRAM, KV->RAM)"),
            (26, False, "Hybrid GPU (26 layers in VRAM, KV->RAM)"),
            (20, False, "Hybrid GPU (20 layers in VRAM, KV->RAM)"),
            (12, False, "Hybrid GPU (12 layers in VRAM, KV->RAM)"),
            (0, False, "CPU Safe Fallback (0 layers)"),
        ]
    else:
        # Model weights alone exceed usable VRAM (e.g. 7 GB GGUF on 8 GB card): start directly with calculated partial offload!
        tight = True
        ratio = max(0.25, min(0.88, (usable_vram_gb - 0.65) / max(0.5, float(model_size_gb))))
        est_layers = max(8, min(30, int(round(32 * ratio))))
        step_mid = max(6, int(round(est_layers * 0.72)))
        step_low = max(4, int(round(est_layers * 0.45)))
        note = (
            f"Model ({model_size_gb:.1f} GB) exceeds ~{usable_vram_gb:.1f} GB usable VRAM on {total_vram_gb:.1f} GB GPU — "
            f"auto-starting with safe partial offload ({est_layers} layers in VRAM, KV->RAM) instead of OOM."
        )
        attempts = [
            (est_layers, False, f"Hybrid GPU ({est_layers} layers in VRAM, KV->RAM)"),
            (step_mid, False, f"Hybrid GPU ({step_mid} layers in VRAM, KV->RAM)"),
            (step_low, False, f"Hybrid GPU ({step_low} layers in VRAM, KV->RAM)"),
            (0, False, "CPU Safe Fallback (0 layers)"),
        ]

    # Deduplicate while preserving order
    dedup: List[Tuple[int, bool, str]] = []
    seen = set()
    for ngl, kqv, lbl in attempts:
        if (ngl, kqv) not in seen:
            seen.add((ngl, kqv))
            dedup.append((ngl, kqv, lbl))

    return {
        "attempts": dedup,
        "usable_vram_gb": round(usable_vram_gb, 2),
        "est_need_gb": need_full_gb if offload_kqv else need_nkvo_gb,
        "tight_vram": tight,
        "note": note,
    }


def can_safely_dual_preload_vram(
    model_paths: List[Path],
    total_vram_gb: float,
    used_vram_mb: float,
    avail_ram_gb: float,
    gpu_offload: bool = True,
    n_ctx: int = 4096,
) -> Tuple[bool, str]:
    """
    Hard failsafe preventing Dual-Resident mode from cramming two models into an 8 GB VRAM card.
    Returns `(allowed, reason)`.
    """
    existing = [p for p in (model_paths or []) if p and p.exists() and p.is_file()]
    if len(existing) < 2:
        return True, "Single model only."
    total_files_gb = sum(p.stat().st_size for p in existing) / (1024 ** 3)
    if gpu_offload and total_vram_gb > 0:
        # Need both models + 2x compute/KV overhead + Windows desktop reserve
        need_vram_gb = total_files_gb + 1.8 + (0.25 * max(1.0, n_ctx / 4096.0))
        usable_vram = max(0.0, total_vram_gb - max(DESKTOP_VRAM_RESERVE_GB, (used_vram_mb / 1024.0) + 0.5))
        if need_vram_gb > usable_vram:
            return (
                False,
                f"Blocked Dual-VRAM overload ({total_files_gb:.1f} GB combined > ~{usable_vram:.1f} GB usable on {total_vram_gb:.1f} GB GPU). "
                f"Using Safe Single-Slot VRAM + RAM-Warm Standby instead!",
            )
    if avail_ram_gb < (total_files_gb * 1.15 + 3.0):
        return (
            False,
            f"Blocked Dual-RAM overload (need ~{total_files_gb * 1.15 + 3.0:.1f} GB free RAM, have {avail_ram_gb:.1f} GB). Staying Single-Slot.",
        )
    return True, f"Dual-Resident safe ({total_files_gb:.1f} GB fits in headroom)."


class WarmStandbyPreloader:
    """
    Gentle background SSD -> Windows/Linux OS Standby Page Cache warmer.
    - Reads the inactive standby `.gguf` sequentially in 4 MB chunks and discards each buffer immediately.
    - Keeps 0 MB allocated in Python heap and 0 MB in GPU VRAM (OS automatically evicts Standby Cache if any app/game needs RAM).
    - Throttled with tiny sleeps so SSD/CPU stay cool, and immediately aborts if RAM > 70%, free RAM < 6 GB, or AI is busy.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cancel_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._state: Dict[str, Any] = {
            "active": False,
            "warm_model": "",
            "warmed_gb": 0.0,
            "last_warm_ts": 0.0,
            "status": "Idle (0 MB VRAM · 0 MB pinned RAM)",
            "skipped_reason": "",
        }

    def status(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._state)

    def cancel(self) -> None:
        self._cancel_evt.set()

    def trigger_warm(
        self,
        model_path: Path,
        is_busy_fn: Optional[Callable[[], bool]] = None,
        ram_info_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    ) -> bool:
        if not model_path or not model_path.exists() or not model_path.is_file():
            return False
        self._cancel_evt.set()
        with self._lock:
            if self._state.get("warm_model") == model_path.name and (time.time() - float(self._state.get("last_warm_ts") or 0)) < 180:
                return True
        self._cancel_evt = threading.Event()
        ev = self._cancel_evt
        th = threading.Thread(
            target=self._run_warm,
            args=(model_path, ev, is_busy_fn, ram_info_fn),
            daemon=True,
        )
        with self._lock:
            self._thread = th
        th.start()
        return True

    def _run_warm(
        self,
        model_path: Path,
        cancel_evt: threading.Event,
        is_busy_fn: Optional[Callable[[], bool]],
        ram_info_fn: Optional[Callable[[], Dict[str, Any]]],
    ) -> None:
        size_bytes = model_path.stat().st_size
        size_gb = round(size_bytes / (1024 ** 3), 2)

        def _ram_safe() -> Tuple[bool, str]:
            if callable(ram_info_fn):
                ri = ram_info_fn() or {}
                free_gb = float(ri.get("free_gb") or 0.0)
                pct = float(ri.get("percent") or 0.0)
                if free_gb > 0 and free_gb < max(MIN_FREE_RAM_FOR_WARM_GB, size_gb + 2.5):
                    return False, f"Paused (RAM safety floor: {free_gb:.1f} GB free < {max(MIN_FREE_RAM_FOR_WARM_GB, size_gb + 2.5):.1f} GB needed)"
                if pct >= MAX_RAM_PCT_FOR_WARM:
                    return False, f"Paused (RAM ceiling {pct:.0f}% >= {MAX_RAM_PCT_FOR_WARM:.0f}%)"
            return True, ""

        ok_r, r_msg = _ram_safe()
        if not ok_r:
            with self._lock:
                self._state.update({"active": False, "status": r_msg, "skipped_reason": r_msg})
            return

        with self._lock:
            self._state.update({
                "active": True,
                "status": f"Warming {model_path.name} ({size_gb} GB) into OS Standby RAM Cache...",
                "skipped_reason": "",
            })

        chunk_size = 4 * 1024 * 1024  # 4 MB sequential read
        read_total = 0
        t0 = time.time()
        try:
            with model_path.open("rb") as f:
                while not cancel_evt.is_set():
                    if callable(is_busy_fn) and is_busy_fn():
                        with self._lock:
                            self._state.update({"active": False, "status": "Paused while GPU/AI active", "skipped_reason": "busy"})
                        return
                    buf = f.read(chunk_size)
                    if not buf:
                        break
                    read_total += len(buf)
                    # Gentle thermal throttle (~160 MB/s cap + periodic RAM ceiling re-check every 64 MB)
                    if (read_total % (64 * 1024 * 1024)) < chunk_size:
                        ok_r, r_msg = _ram_safe()
                        if not ok_r:
                            with self._lock:
                                self._state.update({"active": False, "status": r_msg, "skipped_reason": r_msg})
                            return
                    time.sleep(0.025)
            if not cancel_evt.is_set():
                elapsed = round(time.time() - t0, 1)
                with self._lock:
                    self._state.update({
                        "active": False,
                        "warm_model": model_path.name,
                        "warmed_gb": size_gb,
                        "last_warm_ts": time.time(),
                        "status": f"Standby Warm in OS Cache: {model_path.name} ({size_gb} GB · 0 MB VRAM · {elapsed}s)",
                        "skipped_reason": "",
                    })
        except Exception as exc:
            with self._lock:
                self._state.update({"active": False, "status": f"Standby warm skipped ({type(exc).__name__})", "skipped_reason": str(exc)})


def preflight_vram_kv_advisor(
    model_path: Optional[Path] = None,
    model_name: str = "",
    model_size_gb: Optional[float] = None,
    n_ctx: int = 4096,
    kv_quant: str = "fp16",
    offload_kqv: bool = True,
    total_vram_gb: Optional[float] = None,
    free_vram_gb: Optional[float] = None,
    used_vram_mb: Optional[float] = None,
    free_ram_gb: Optional[float] = None,
) -> Dict[str, Any]:
    m_name = str(model_name or (model_path.name if model_path is not None else "") or "Unknown Model")
    if model_size_gb is not None:
        m_gb = max(0.2, float(model_size_gb))
    elif model_path is not None and Path(model_path).is_file():
        m_gb = max(0.2, get_gguf_total_size_gb(Path(model_path)))
    else:
        m_gb = 4.9

    if total_vram_gb is None or free_ram_gb is None:
        try:
            from fieldkit import hardware_monitor as _hw
            rep = _hw.get_full_hardware_report(start_poller=False)
            specs = rep.get("specs") or {}
            live = rep.get("live") or {}
            gpus = specs.get("gpus") or []
            if total_vram_gb is None and gpus:
                total_vram_gb = float(gpus[0].get("vram_gb") or 0.0)
            if used_vram_mb is None and isinstance(live.get("gpu"), dict):
                used_vram_mb = float(live["gpu"].get("vram_used_mb") or 0.0)
            if free_ram_gb is None and isinstance(live.get("ram"), dict):
                free_ram_gb = float(live["ram"].get("free_gb") or 0.0)
        except Exception:
            pass

    tot_vram = max(0.0, float(total_vram_gb or 0.0))
    used_mb = max(0.0, float(used_vram_mb or 0.0))
    if free_vram_gb is not None:
        avail_vram = max(0.0, float(free_vram_gb))
    elif tot_vram > 0.0:
        avail_vram = max(0.0, tot_vram - (used_mb / 1024.0))
    else:
        avail_vram = 0.0
    avail_ram = max(0.0, float(free_ram_gb if free_ram_gb is not None else 8.0))

    ctx = max(512, int(n_ctx or 4096))
    q_norm = str(kv_quant or "fp16").strip().lower()
    if q_norm in ("q4", "q4_0", "q4_k"):
        kv_mult, q_label = 0.28, "q4_0"
    elif q_norm in ("q8", "q8_0"):
        kv_mult, q_label = 0.52, "q8_0"
    else:
        kv_mult, q_label = 1.0, "fp16"

    kv_per_4k_fp16 = max(0.28, min(1.8, 0.14 * m_gb + 0.22))
    kv_gb = round(kv_per_4k_fp16 * (ctx / 4096.0) * kv_mult, 2)
    compute_overhead_gb = 0.45
    needed_vram_gb = round(m_gb + (kv_gb if offload_kqv else 0.0) + compute_overhead_gb, 2)
    usable_vram_gb = round(max(0.0, avail_vram - 0.55), 2) if tot_vram > 0 else 0.0
    headroom_gb = round(usable_vram_gb - needed_vram_gb, 2)

    recs: List[str] = []
    if tot_vram <= 0.1:
        status = "amber"
        verdict = "CPU Mode (No Dedicated GPU VRAM Detected)"
        recs.append("Keep n_ctx at 4096 and use a compact 1.5B-4B Q4_K_M GGUF.")
    elif headroom_gb >= 0.4:
        status = "green"
        verdict = "Fits Cleanly in Dedicated VRAM (100% GPU Offload)"
    elif usable_vram_gb >= m_gb * 0.55:
        status = "amber"
        verdict = "Tight VRAM — Partial Layer Offload Recommended"
        if q_label == "fp16":
            recs.append("Switch KV cache quantization to Q8_0 (or Q4_0) to reclaim ~50-70% KV VRAM.")
        if ctx > 4096:
            recs.append(f"Lower context window from {ctx} to 4096 or 8192.")
        if offload_kqv:
            recs.append("Uncheck 'Offload KV cache into GPU VRAM' to route KV to System RAM.")
    else:
        status = "red"
        verdict = "Heavy CPU Spill Risk — Exceeds Available VRAM"
        recs.append("Use a smaller quant (Q4_K_M / E4B) or lower n_ctx to 4096 with Q8_0 KV.")
        if offload_kqv:
            recs.append("Disable KQV GPU offload to prevent shared-VRAM thrashing.")

    plan = build_stepped_offload_plan(
        model_size_gb=m_gb,
        total_vram_gb=tot_vram,
        used_vram_mb=used_mb,
        n_ctx=ctx,
        kv_cache_in_ram=not bool(offload_kqv),
    )
    summary = (
        f"[{status.upper()}] {m_name} ({round(m_gb, 2)} GB + {kv_gb} GB {q_label.upper()} KV @ {ctx} ctx = "
        f"{needed_vram_gb} GB needed vs {usable_vram_gb} GB usable VRAM) — {verdict}"
    )
    return {
        "ok": True,
        "status": status,
        "verdict": verdict,
        "summary": summary,
        "model_name": m_name,
        "model_size_gb": round(m_gb, 2),
        "n_ctx": ctx,
        "kv_quant": q_label,
        "offload_kqv": bool(offload_kqv),
        "kv_cache_gb": kv_gb,
        "estimated_vram_gb": needed_vram_gb,
        "total_vram_gb": round(tot_vram, 2),
        "free_vram_gb": round(avail_vram, 2),
        "usable_vram_gb": usable_vram_gb,
        "headroom_gb": headroom_gb,
        "free_ram_gb": round(avail_ram, 2),
        "recommended_ngl": plan["attempts"][0][0] if plan.get("attempts") else 0,
        "recommendations": recs,
        "plan": plan,
        "pc_ward": check_pc_ward_safety(
            model_size_gb=m_gb,
            total_vram_gb=tot_vram,
            used_vram_mb=used_mb,
            free_ram_gb=avail_ram,
            n_ctx=ctx,
            kv_quant=q_label,
        ),
    }



# =====================================================================
# PURE-PYTHON GGUF v2/v3 HEADER & MoE EXPERT OFFLOAD ADVISOR (AVS-1110-08)
# =====================================================================
GGUF_MAGIC = b"GGUF"
_GGUF_SCALAR_SIZES: Dict[int, int] = {
    0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8,
}


def _gguf_read_str(fh: Any, max_len: int = 256) -> str:
    raw_len = fh.read(8)
    if len(raw_len) < 8:
        raise EOFError("Truncated GGUF string length")
    n = struct.unpack("<Q", raw_len)[0]
    if n > 4 * 1024 * 1024:
        raise ValueError(f"GGUF string length exceeds safety bound: {n}")
    if n <= max_len:
        data = fh.read(n)
        return data.decode("utf-8", errors="replace")
    head = fh.read(max_len)
    fh.seek(n - max_len, 1)
    return head.decode("utf-8", errors="replace")


def _gguf_read_or_skip_val(fh: Any, vtype: int, keep: bool) -> Any:
    if vtype == 8:
        return _gguf_read_str(fh) if keep else (_gguf_read_str(fh, max_len=0), None)[1]
    if vtype == 9:
        hdr = fh.read(12)
        if len(hdr) < 12:
            raise EOFError("Truncated GGUF array header")
        elem_t, count = struct.unpack("<IQ", hdr)
        if count > 2_000_000:
            raise ValueError("GGUF array count exceeds safety bound")
        if elem_t in _GGUF_SCALAR_SIZES:
            fh.seek(_GGUF_SCALAR_SIZES[elem_t] * count, 1)
            return None
        if elem_t == 8:
            for _ in range(min(count, 2_000_000)):
                _gguf_read_str(fh, max_len=0)
            return None
        raise ValueError(f"Unsupported nested GGUF array element type: {elem_t}")
    sz = _GGUF_SCALAR_SIZES.get(vtype)
    if sz is None:
        raise ValueError(f"Unknown GGUF value type: {vtype}")
    raw = fh.read(sz)
    if len(raw) < sz:
        raise EOFError("Truncated GGUF scalar value")
    if not keep:
        return None
    fmt_map = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}
    return struct.unpack(fmt_map[vtype], raw)[0]


def parse_gguf_header_metadata(gguf_path: Path, max_kv: int = 512) -> Dict[str, Any]:
    """Reads GGUF v2/v3 header & architecture/MoE KV pairs using 100% Python stdlib."""
    p = Path(gguf_path)
    if not p.is_file():
        return {"ok": False, "error": f"GGUF file not found: {p.name}"}
    want_suffixes = (
        "general.architecture", "general.name", ".block_count",
        ".expert_count", ".expert_used_count", ".embedding_length",
        ".context_length", ".attention.head_count", ".attention.head_count_kv",
    )
    meta: Dict[str, Any] = {}
    try:
        with p.open("rb") as fh:
            if fh.read(4) != GGUF_MAGIC:
                return {"ok": False, "error": "Not a valid GGUF binary header."}
            ver = struct.unpack("<I", fh.read(4))[0]
            if ver not in (2, 3):
                return {"ok": False, "error": f"Unsupported GGUF version: {ver}"}
            tensor_cnt, kv_cnt = struct.unpack("<QQ", fh.read(16))
            for _ in range(min(kv_cnt, max_kv)):
                key = _gguf_read_str(fh, max_len=160)
                vt_b = fh.read(4)
                if len(vt_b) < 4:
                    break
                vtype = struct.unpack("<I", vt_b)[0]
                keep = any(key == s or key.endswith(s) for s in want_suffixes)
                val = _gguf_read_or_skip_val(fh, vtype, keep=keep)
                if keep and val is not None:
                    meta[key] = val
    except Exception as exc:
        return {"ok": False, "error": f"GGUF header parse error: {exc}"}
    arch = str(meta.get("general.architecture") or "unknown").strip()
    return {
        "ok": True,
        "gguf_version": ver,
        "tensor_count": int(tensor_cnt),
        "kv_count": int(kv_cnt),
        "architecture": arch,
        "model_name": str(meta.get("general.name") or p.name),
        "block_count": int(meta.get(f"{arch}.block_count") or 0),
        "expert_count": int(meta.get(f"{arch}.expert_count") or 0),
        "expert_used_count": int(meta.get(f"{arch}.expert_used_count") or 0),
        "embedding_length": int(meta.get(f"{arch}.embedding_length") or 0),
        "context_length": int(meta.get(f"{arch}.context_length") or 0),
        "meta": meta,
    }


def inspect_gguf_moe_profile(
    gguf_path: Path,
    *,
    free_vram_gb: Optional[float] = None,
) -> Dict[str, Any]:
    """Classifies Core Tensors (VRAM-pinned) vs Sparse Experts (RAM-offloadable) for MoE GGUFs."""
    hdr = parse_gguf_header_metadata(gguf_path)
    if not hdr.get("ok"):
        return hdr
    total_gb = round(get_gguf_total_size_gb(Path(gguf_path)), 2)
    n_exp = int(hdr.get("expert_count") or 0)
    n_used = int(hdr.get("expert_used_count") or 0)
    is_moe = n_exp > 1
    core_ratio = 0.24 if is_moe else 1.0
    core_vram_gb = round(total_gb * core_ratio, 2)
    sparse_ram_gb = round(max(0.0, total_gb - core_vram_gb), 2)
    vram_avail = float(free_vram_gb) if free_vram_gb is not None else 0.0
    should_offload_experts = bool(is_moe and (vram_avail <= 0.0 or total_gb > max(0.5, vram_avail - 0.8)))
    cli_args: List[str] = []
    strategy = "dense_standard"
    if is_moe:
        if should_offload_experts:
            strategy = "moe_pin_core_offload_cold_experts"
            cli_args = ["-ot", r"blk\.[0-9]+\.ffn_(up|down|gate)_exps\.weight=CPU"]
        else:
            strategy = "moe_full_vram_fit"
    return {
        "ok": True,
        "file": Path(gguf_path).name,
        "architecture": hdr["architecture"],
        "is_moe": is_moe,
        "expert_count": n_exp,
        "expert_used_count": n_used,
        "block_count": hdr["block_count"],
        "total_size_gb": total_gb,
        "core_tensors_vram_gb": core_vram_gb,
        "sparse_experts_ram_gb": sparse_ram_gb,
        "strategy": strategy,
        "offload_experts_to_cpu": should_offload_experts,
        "llama_cpp_args": cli_args,
    }


def run_self_test() -> str:
    g = preflight_vram_kv_advisor(model_name="gemma-4-E4B.gguf", model_size_gb=4.9, n_ctx=4096, kv_quant="q8_0", total_vram_gb=8.0, used_vram_mb=700, free_ram_gb=16.0)
    assert g["ok"] and g["status"] == "green", g
    ward_blk = check_pc_ward_safety(model_size_gb=42.0, total_vram_gb=8.0, used_vram_mb=800, free_ram_gb=12.0)
    assert ward_blk["blocked"] is True and ward_blk["allowed"] is False and ward_blk["risk_tier"] == "blocked"
    ward_ok = check_pc_ward_safety(model_size_gb=4.9, total_vram_gb=8.0, used_vram_mb=800, free_ram_gb=12.0)
    assert ward_ok["allowed"] is True and ward_ok["blocked"] is False
    r = preflight_vram_kv_advisor(model_name="huge-27B.gguf", model_size_gb=16.0, n_ctx=16384, kv_quant="fp16", total_vram_gb=8.0, used_vram_mb=900, free_ram_gb=16.0)
    assert r["ok"] and r["status"] == "red" and len(r["recommendations"]) >= 1, r
    import tempfile as _tf_vg
    with _tf_vg.TemporaryDirectory(prefix="vg_moe_") as _td:
        mp = Path(_td) / "demo_moe.gguf"
        kvs = [
            ("general.architecture", 8, "qwen3moe"),
            ("qwen3moe.block_count", 4, 32),
            ("qwen3moe.expert_count", 4, 64),
            ("qwen3moe.expert_used_count", 4, 8),
        ]
        buf = bytearray(b"GGUF" + struct.pack("<IQQ", 3, 128, len(kvs)))
        for k, vt, val in kvs:
            kb = k.encode("utf-8")
            buf.extend(struct.pack("<Q", len(kb)) + kb + struct.pack("<I", vt))
            if vt == 8:
                vb = val.encode("utf-8")
                buf.extend(struct.pack("<Q", len(vb)) + vb)
            else:
                buf.extend(struct.pack("<I", val))
        mp.write_bytes(bytes(buf))
        prof = inspect_gguf_moe_profile(mp, free_vram_gb=8.0)
        assert prof["ok"] and prof["is_moe"] is True and prof["expert_count"] == 64 and prof["expert_used_count"] == 8, prof
    return "VRAM_GUARD_SELFTEST_OK"
