"""
kiln_guard.py — Persistent Studio Settings & Hardware Failsafe Bridge wrapping AVS `hardware_monitor` & `vram_guard`.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from fieldkit import hardware_monitor, vram_guard

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
SETTINGS_FILE = ROOT_DIR / "kiln_settings.json"

DEFAULT_NEGATIVE_PROMPT = (
    "bad anatomy, extra arms, extra limbs, extra fingers, fused fingers, mutated hands, "
    "malformed limbs, cloned face, poorly drawn face, asymmetric eyes, disfigured, ugly, "
    "glitch, artifacts, jpeg artifacts, lowres, blurry, watermark, text, signature"
)


@dataclass
class KilnSettings:
    max_res: int = 1024
    max_steps: int = 36
    cooldown_sec: int = 8
    timeout_sec: int = 240
    cpu_threads: int = 6
    flash_attn: bool = False
    vae_on_cpu: bool = True  # Prevents Polaris/RX 580 Vulkan VAE decode artifacts
    default_sampler: str = "dpm++2m"
    default_scheduler: str = "karras"
    default_clip_skip: int = -1
    forger_mode: str = "offline_cpu"
    forger_gguf_path: str = ""
    forger_api_url: str = "http://127.0.0.1:5001/v1"
    forger_api_model: str = "local-model"
    forger_dialect: str = "e621"
    forger_tag_list: str = "booru_general_tags.txt"


def load_settings(path: Path = SETTINGS_FILE) -> KilnSettings:
    logical = os.cpu_count() or 4
    cfg = KilnSettings(cpu_threads=max(2, logical // 2))
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in asdict(cfg):
                    if key in raw and raw[key] is not None:
                        setattr(cfg, key, raw[key])
        except Exception:
            pass
    cfg.max_res = max(512, min(1536, int(os.environ.get("KILN_MAX_RES") or cfg.max_res)))
    cfg.max_steps = max(4, min(60, int(os.environ.get("KILN_MAX_STEPS") or cfg.max_steps)))
    cfg.cooldown_sec = max(0, min(120, int(os.environ.get("KILN_COOLDOWN_SEC") or cfg.cooldown_sec)))
    cfg.timeout_sec = max(30, min(900, int(os.environ.get("KILN_TIMEOUT_SEC") or cfg.timeout_sec)))
    cfg.cpu_threads = max(1, min(logical, int(os.environ.get("KILN_CPU_THREADS") or cfg.cpu_threads)))
    return cfg


def save_settings(cfg: KilnSettings, path: Path = SETTINGS_FILE) -> None:
    path.write_text(json.dumps(asdict(cfg), indent=2) + "\n", encoding="utf-8", newline="\n")


@dataclass
class RenderJob:
    prompt: str
    negative: str = DEFAULT_NEGATIVE_PROMPT
    width: int = 512
    height: int = 512
    steps: int = 24
    cfg_scale: float = 7.0
    seed: int = -1
    sampler: str = "dpm++2m"
    scheduler: str = "karras"
    clip_skip: int = -1
    vae_on_cpu: Optional[bool] = None
    flash_attn: Optional[bool] = None
    hires_fix: bool = False
    hires_scale: float = 1.5
    hires_strength: float = 0.40
    hires_steps: int = 16
    source: str = "webui"
    chat_id: Optional[int] = None


class KilnSafetyGuard:
    """Combines AVS PC Ward OOM/disk guards with cooldown and dimension clamping."""

    def __init__(self, output_dir: Path, settings: KilnSettings) -> None:
        self.output_dir = output_dir
        self.settings = settings
        self.last_render_end = 0.0

    def clamp_job(self, job: RenderJob) -> RenderJob:
        job.width = max(256, min(self.settings.max_res, (int(job.width) // 64) * 64))
        job.height = max(256, min(self.settings.max_res, (int(job.height) // 64) * 64))
        job.steps = max(4, min(self.settings.max_steps, int(job.steps)))
        job.cfg_scale = max(1.0, min(15.0, float(job.cfg_scale)))
        job.clip_skip = max(-1, min(4, int(job.clip_skip)))
        job.hires_scale = max(1.2, min(2.0, float(job.hires_scale)))
        job.hires_strength = max(0.15, min(0.65, float(job.hires_strength)))
        job.hires_steps = max(6, min(self.settings.max_steps, int(job.hires_steps)))
        return job

    def cooldown_remaining(self) -> float:
        if self.last_render_end <= 0:
            return 0.0
        rem = self.settings.cooldown_sec - (time.monotonic() - self.last_render_end)
        return round(max(0.0, rem), 1)

    def snapshot_hardware(self) -> Dict[str, Any]:
        specs = hardware_monitor.get_cached_static_specs()
        live = hardware_monitor.get_live_telemetry_payload()
        gpus = specs.get("gpus") or []
        top_gpu = max(gpus, key=lambda g: float(g.get("vram_gb") or 0.0)) if gpus else {}
        ram_total_gb = float((specs.get("ram") or {}).get("total_gb") or live.get("ram_total_gb") or 0.0)
        ram_used_gb = float(live.get("ram_used_gb") or 0.0)
        return {
            "gpu_name": str(top_gpu.get("name") or "Unknown GPU"),
            "total_vram_gb": float(top_gpu.get("vram_gb") or 0.0),
            "used_vram_mb": float(live.get("gpu_vram_used_mb") or 0.0),
            "gpu_util": float(live.get("gpu_util") or 0.0),
            "cpu_total": float(live.get("cpu_total") or 0.0),
            "ram_pct": float(live.get("ram_pct") or 0.0),
            "ram_total_gb": ram_total_gb,
            "ram_used_gb": ram_used_gb,
            "free_ram_gb": max(0.0, round(ram_total_gb - ram_used_gb, 2)),
            "max_res": self.settings.max_res,
            "max_steps": self.settings.max_steps,
            "cooldown_left": self.cooldown_remaining(),
        }

    def format_specs_line(self) -> str:
        hw = self.snapshot_hardware()
        base = vram_guard.build_host_specs_dashboard_line(
            gpu_name=hw["gpu_name"],
            total_vram_gb=hw["total_vram_gb"],
            total_ram_gb=hw["ram_total_gb"],
            free_ram_gb=hw["free_ram_gb"],
        )
        return f"{base} | CPU {hw['cpu_total']:.0f}% | Max {self.settings.max_res}px/{self.settings.max_steps} steps"

    def preflight_check(self, sd_bin: Optional[Path], model_path: Optional[Path]) -> Tuple[bool, str]:
        if sd_bin is None or not sd_bin.is_file():
            return False, "Missing Vulkan engine. Click 'Install Vulkan Engine' in the top bar."
        if model_path is None or not model_path.is_file():
            return False, "No active model selected. Pull a model from Saved List or HF Scanner first."

        rem = self.cooldown_remaining()
        if rem > 0:
            return False, f"Thermal cooldown active ({rem}s left)."

        disk = vram_guard.check_disk_headroom(self.output_dir, needed_bytes=64 * 1024 * 1024)
        if not disk.get("ok"):
            return False, str(disk.get("message") or "Low disk space.")

        hw = self.snapshot_hardware()
        size_gb = round(model_path.stat().st_size / (1024 ** 3), 2)
        ward = vram_guard.check_pc_ward_safety(
            model_size_gb=size_gb,
            total_vram_gb=hw["total_vram_gb"],
            used_vram_mb=hw["used_vram_mb"],
            free_ram_gb=hw["free_ram_gb"],
            n_ctx=1024,
            kv_quant="q8_0",
        )
        if not ward.get("ok"):
            return False, str(ward.get("reason") or "PC Ward blocked render.")
        return True, "OK"

    def mark_finished(self) -> None:
        self.last_render_end = time.monotonic()
