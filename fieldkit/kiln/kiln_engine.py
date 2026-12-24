#!/usr/bin/env python3
"""
kiln_manager.py — KilnStudio v0.3.4 Mainframe (2-Pass Hires Polish + Safe CPU VAE + Scheduler/CLIP-Skip + AVS PC Ward).
Power-of-10 compliant: bounded control flow, zero shell=True, isolated subprocess VRAM release.
"""
from __future__ import annotations

import asyncio
import collections
import json
import os
import re
import shlex
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

from fieldkit.kiln.hf_picker import ModelEntry, ModelRegistry
from fieldkit.kiln.kiln_export import embed_png_metadata
from fieldkit.kiln.kiln_guard import DEFAULT_NEGATIVE_PROMPT, KilnSafetyGuard, KilnSettings, RenderJob, load_settings, save_settings

from fieldkit.kiln.sd_installer import find_sd_binary, install_latest_sd_vulkan

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = ROOT_DIR / "generated_images"

_STEP_RE = re.compile(r"(\d+)\s*/\s*(\d+)")
_RATE_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?\s*(?:s/it|it/s))", re.I)

HELP_TEXT = (
    "Commands:\n"
    "  gen <prompt> [| negative]              Queue an image render\n"
    "  scan <hf_repo_or_url>                  Inspect checkpoints & tag lists in a HF repo\n"
    "  pull <alias> <repo> <file> [--spoiler] Download & activate a HF checkpoint\n"
    "  models | use <alias> | spoiler <alias> Manage installed models & spoiler blur\n"
    "  install-sd                             Install latest Vulkan stable-diffusion.cpp\n"
    "  ui | specs | status | cancel | quit    Open Web UI, telemetry, abort, or exit"
)


def load_dotenv(env_path: Path = ROOT_DIR / ".env") -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        k = key.strip()
        if k and k not in os.environ:
            os.environ[k] = val.strip().strip('"').strip("'")


def parse_allowed_ids() -> Set[int]:
    raw = str(os.environ.get("ALLOWED_TG_IDS") or "").strip()
    return {int(p.strip()) for p in raw.split(",") if p.strip().isdigit()}


def _upscale_for_hires(src_path: Path, dst_path: Path, target_w: int, target_h: int) -> bool:
    try:
        from PIL import Image
        with Image.open(src_path) as img:
            up = img.convert("RGB").resize((target_w, target_h), Image.Resampling.LANCZOS)
            up.save(dst_path, format="PNG")
        return True
    except Exception:
        return False


class KilnOrchestrator:
    def __init__(self) -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.settings: KilnSettings = load_settings()
        self.guard = KilnSafetyGuard(OUTPUT_DIR, self.settings)
        self.registry = ModelRegistry()
        self.queue: asyncio.Queue[RenderJob] = asyncio.Queue()
        self.stop_event = asyncio.Event()
        self.active_proc: Optional[asyncio.subprocess.Process] = None
        self.tg_app: Any = None
        self.web_url: str = ""
        self._logs: Deque[str] = collections.deque(maxlen=140)
        self.render_progress: Dict[str, Any] = self._idle_render_state()

    def _idle_render_state(self) -> Dict[str, Any]:
        return {
            "active": False, "phase": "idle", "label": "", "pass_num": 1, "total_passes": 1,
            "step": 0, "total_steps": 0, "percent": 0.0, "rate": "",
            "elapsed_sec": 0.0, "eta_sec": 0, "prompt": "",
        }

    def save_current_settings(self) -> None:
        save_settings(self.settings)

    def push_log(self, msg: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {msg}"
        self._logs.append(line)
        print(f"\n{line}", flush=True)

    def get_logs(self) -> List[str]:
        return list(self._logs)

    async def enqueue(self, job: RenderJob) -> int:
        model = self.registry.current()
        if model and job.source != "webui":
            job.width, job.height = model.width, model.height
            job.steps, job.cfg_scale = max(20, model.steps), model.cfg_scale
            job.sampler = model.sampler or self.settings.default_sampler
            job.scheduler = self.settings.default_scheduler
            job.clip_skip = self.settings.default_clip_skip
            if not job.negative:
                job.negative = model.default_negative or DEFAULT_NEGATIVE_PROMPT
        await self.queue.put(self.guard.clamp_job(job))
        return self.queue.qsize()

    async def cancel_active(self) -> bool:
        if self.active_proc and self.active_proc.returncode is None:
            self.active_proc.terminate()
            self.push_log("[CANCEL] Sent terminate signal to active render.")
            return True
        return False

    async def notify(self, job: RenderJob, text: str) -> None:
        self.push_log(f"[{job.source.upper()}] {text}")
        if job.chat_id and self.tg_app:
            await self.tg_app.bot.send_message(chat_id=job.chat_id, text=text)

    def _build_sd_cmd(
        self,
        sd_bin: Path,
        model: ModelEntry,
        job: RenderJob,
        out_path: Path,
        *,
        width: int,
        height: int,
        steps: int,
        init_img: Optional[Path] = None,
        strength: float = 0.40,
    ) -> List[str]:
        use_fa = self.settings.flash_attn if job.flash_attn is None else bool(job.flash_attn)
        use_cpu_vae = self.settings.vae_on_cpu if job.vae_on_cpu is None else bool(job.vae_on_cpu)
        cmd = [
            str(sd_bin), "-m", model.local_path, "-p", job.prompt, "-n", job.negative,
            "-W", str(width), "-H", str(height), "--steps", str(steps),
            "--cfg-scale", str(job.cfg_scale), "--sampling-method", job.sampler or "dpm++2m",
            "-t", str(self.settings.cpu_threads), "--clip-on-cpu", "-o", str(out_path),
        ]
        sched = str(job.scheduler or "").strip().lower()
        if sched and sched != "auto":
            cmd.extend(["--scheduler", sched])
        if int(job.clip_skip) > 0:
            cmd.extend(["--clip-skip", str(int(job.clip_skip))])
        if use_cpu_vae:
            cmd.append("--vae-on-cpu")
        if max(width, height) > 768:
            cmd.append("--vae-tiling")
        if use_fa:
            cmd.append("--flash-attn")
        if job.seed >= 0:
            cmd.extend(["-s", str(job.seed)])
        lora_dir = Path(os.environ.get("AVS_SHARED_LORAS_DIR") or (ROOT_DIR / "models" / "loras"))
        if lora_dir.is_dir() and any(lora_dir.glob("*.safetensors")):
            cmd.extend(["--lora-model-dir", str(lora_dir)])
        if init_img is not None:
            cmd.extend(["-i", str(init_img), "--strength", f"{float(strength):.2f}"])
        return cmd

    def _parse_sd_segment(self, txt: str, pass_steps: int, t0: float, pass_num: int, total_passes: int) -> None:
        low = txt.lower()
        self.render_progress["elapsed_sec"] = round(time.monotonic() - t0, 1)
        base_pct = 0.0 if pass_num == 1 else 50.0
        span_pct = 100.0 if total_passes == 1 else 50.0

        if "loading" in low and "loaded" not in low:
            self.render_progress["phase"] = "loading_weights"
        elif "clip" in low or "conditioning" in low or "encoding" in low:
            self.render_progress["phase"] = "encoding_prompt"
            self.render_progress["percent"] = max(self.render_progress["percent"], round(base_pct + span_pct * 0.08, 1))
        elif "decoding" in low or ("vae" in low and "tiling" not in low and "cpu" not in low):
            self.render_progress["phase"] = "decoding_vae"
            self.render_progress["percent"] = max(self.render_progress["percent"], round(base_pct + span_pct * 0.94, 1))

        m_step = _STEP_RE.search(txt)
        if m_step and ("|" in txt or "it/s" in low or "s/it" in low or "step" in low):
            cur, tot = int(m_step.group(1)), int(m_step.group(2))
            if 0 < tot <= max(pass_steps * 2, 100) and cur <= tot:
                self.render_progress["phase"] = "hires_polish" if pass_num == 2 else "sampling"
                self.render_progress["step"] = cur
                self.render_progress["total_steps"] = tot
                self.render_progress["percent"] = round(base_pct + span_pct * (0.10 + (cur / tot) * 0.84), 1)
                m_rate = _RATE_RE.search(txt)
                if m_rate:
                    self.render_progress["rate"] = m_rate.group(1)
                if cur > 0:
                    self.render_progress["eta_sec"] = max(0, int((tot - cur) * ((time.monotonic() - t0) / cur)))

    async def _run_sd_pass(self, cmd: List[str], pass_steps: int, t0: float, pass_num: int, total_passes: int) -> Tuple[bool, List[str]]:
        self.active_proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        tail: List[str] = []
        buf = ""
        try:
            async def _read_loop() -> None:
                nonlocal buf
                if not self.active_proc or not self.active_proc.stdout:
                    return
                for _ in range(50000):
                    chunk = await self.active_proc.stdout.read(256)
                    if not chunk:
                        break
                    buf += chunk.decode(errors="ignore")
                    parts = re.split(r"[\r\n]+", buf)
                    buf = parts.pop() if parts else ""
                    for seg in parts:
                        txt = seg.strip()
                        if not txt:
                            continue
                        self._parse_sd_segment(txt, pass_steps, t0, pass_num, total_passes)
                        if not tail or tail[-1] != txt:
                            tail.append(txt)
                            if len(tail) > 15:
                                tail.pop(0)
                        if any(k in txt.lower() for k in ("loading", "vulkan", "error", "failed", "saved", "generating")):
                            self._logs.append(f"[sd-cli] {txt[:160]}")
                await self.active_proc.wait()

            await asyncio.wait_for(_read_loop(), timeout=self.settings.timeout_sec)
            return True, tail
        except asyncio.TimeoutError:
            if self.active_proc:
                self.active_proc.kill()
            return False, [f"Killed render after {self.settings.timeout_sec}s timeout."]
        finally:
            self.active_proc = None

    async def _deliver_output(
        self, job: RenderJob, model: ModelEntry, out_path: Path, elapsed: float, final_w: int, final_h: int
    ) -> None:
        meta = {
            "model": model.alias, "prompt": job.prompt, "negative": job.negative,
            "width": job.width, "height": job.height, "final_width": final_w, "final_height": final_h,
            "steps": job.steps, "cfg_scale": job.cfg_scale, "sampler": job.sampler,
            "scheduler": job.scheduler, "clip_skip": job.clip_skip,
            "vae_on_cpu": self.settings.vae_on_cpu if job.vae_on_cpu is None else bool(job.vae_on_cpu),
            "hires_fix": bool(job.hires_fix), "hires_scale": job.hires_scale,
            "hires_strength": job.hires_strength, "hires_steps": job.hires_steps,
            "seed": job.seed, "elapsed": elapsed, "spoiler": bool(model.spoiler),
            "source": job.source, "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        embed_png_metadata(out_path, meta)
        out_path.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        self.push_log(f"[DONE] Saved {out_path.name} ({final_w}x{final_h} in {elapsed}s, metadata embedded).")

        if job.chat_id and self.tg_app:
            with open(out_path, "rb") as img_file:
                await self.tg_app.bot.send_photo(
                    chat_id=job.chat_id, photo=img_file,
                    caption=f"[{model.alias}] {final_w}x{final_h} · {elapsed}s | {job.prompt[:165]}",
                    has_spoiler=bool(model.spoiler),
                )

    async def _run_single_job(self, job: RenderJob) -> None:
        sd_bin = find_sd_binary()
        model = self.registry.current()
        m_path = Path(model.local_path) if model else None
        ok, reason = self.guard.preflight_check(sd_bin, m_path)
        if not ok or not sd_bin or not model:
            await self.notify(job, f"[PC WARD BLOCKED] {reason}")
            return

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = OUTPUT_DIR / f"kiln_{model.alias}_{stamp}.png"
        pass1_path = OUTPUT_DIR / f".kiln_p1_{stamp}.png"
        up_path = OUTPUT_DIR / f".kiln_up_{stamp}.png"
        do_hires = bool(job.hires_fix)
        total_passes = 2 if do_hires else 1
        t0 = time.monotonic()

        self.render_progress = {
            "active": True, "phase": "loading_weights",
            "label": f"{'Pass 1/2 Base' if do_hires else 'Rendering'} · {model.alias} ({job.width}x{job.height})",
            "pass_num": 1, "total_passes": total_passes, "step": 0, "total_steps": job.steps,
            "percent": 3.0, "rate": "", "elapsed_sec": 0.0, "eta_sec": 0, "prompt": job.prompt[:160],
        }
        await self.notify(job, f"Rendering '{model.alias}' ({job.width}x{job.height}, {job.steps} steps, {job.sampler}/{job.scheduler}{', +Hires Polish' if do_hires else ''})...")

        try:
            p1_target = pass1_path if do_hires else out_path
            cmd1 = self._build_sd_cmd(sd_bin, model, job, p1_target, width=job.width, height=job.height, steps=job.steps)
            ok1, tail1 = await self._run_sd_pass(cmd1, job.steps, t0, 1, total_passes)
            if not ok1 or not p1_target.is_file():
                await self.notify(job, f"[ERROR] Pass 1 failed:\n" + ("\n".join(tail1[-6:]) or "No output."))
                return

            final_w, final_h = job.width, job.height
            if do_hires:
                cap = min(self.settings.max_res, 1024)
                final_w = max(job.width, min(cap, (int(round(job.width * job.hires_scale)) // 64) * 64))
                final_h = max(job.height, min(cap, (int(round(job.height * job.hires_scale)) // 64) * 64))
                self.render_progress.update({
                    "phase": "hires_polish", "pass_num": 2, "step": 0, "total_steps": job.hires_steps,
                    "percent": 52.0, "label": f"Pass 2/2 Hires Polish · {final_w}x{final_h} (str {job.hires_strength:.2f})",
                })
                if not await asyncio.to_thread(_upscale_for_hires, pass1_path, up_path, final_w, final_h):
                    pass1_path.replace(out_path)
                else:
                    self.push_log(f"[HIRES] Running Pass 2 detail polish at {final_w}x{final_h} (strength={job.hires_strength:.2f})...")
                    cmd2 = self._build_sd_cmd(
                        sd_bin, model, job, out_path, width=final_w, height=final_h,
                        steps=job.hires_steps, init_img=up_path, strength=job.hires_strength,
                    )
                    ok2, tail2 = await self._run_sd_pass(cmd2, job.hires_steps, time.monotonic(), 2, 2)
                    if not ok2 or not out_path.is_file():
                        self.push_log(f"[HIRES WARN] Pass 2 failed ({tail2[-1] if tail2 else 'unknown'}) — keeping Pass 1 image.")
                        pass1_path.replace(out_path)
                        final_w, final_h = job.width, job.height

            await self._deliver_output(job, model, out_path, round(time.monotonic() - t0, 1), final_w, final_h)
        finally:
            for tmp in (pass1_path, up_path):
                if tmp.is_file():
                    tmp.unlink()
            self.render_progress = self._idle_render_state()
            self.guard.mark_finished()

    async def worker_loop(self) -> None:
        while not self.stop_event.is_set():
            try:
                job = await asyncio.wait_for(self.queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            try:
                await self._run_single_job(job)
            finally:
                self.queue.task_done()




_EMBEDDED_LOCK = threading.Lock()
_EMBEDDED_SINGLETON: Optional[Dict[str, Any]] = None


def get_embedded_kiln() -> Dict[str, Any]:
    """Lazily boots ONE background asyncio worker loop + KilnOrchestrator inside Fieldkit LLM."""
    global _EMBEDDED_SINGLETON
    with _EMBEDDED_LOCK:
        if _EMBEDDED_SINGLETON is not None:
            return _EMBEDDED_SINGLETON
        loop = asyncio.new_event_loop()

        def _run_loop() -> None:
            asyncio.set_event_loop(loop)
            loop.run_forever()

        t_loop = threading.Thread(target=_run_loop, name="avs-kiln-loop", daemon=True)
        t_loop.start()
        orch = KilnOrchestrator()
        orch.registry.sync_untracked_image_weights()
        orch.push_log("[MEDIAKILN] Embedded KilnStudio v0.3.4 engine online inside Fieldkit LLM.")
        asyncio.run_coroutine_threadsafe(orch.worker_loop(), loop)
        _EMBEDDED_SINGLETON = {
            "orch": orch,
            "loop": loop,
            "dl_lock": threading.Lock(),
            "dl_cancel": threading.Event(),
            "dl_state": {
                "active": False, "phase": "idle", "label": "", "downloaded_mb": 0.0,
                "total_mb": 0.0, "percent": 0.0, "speed_mb_s": 0.0, "eta_sec": 0, "last_msg": "",
            },
        }
        return _EMBEDDED_SINGLETON
