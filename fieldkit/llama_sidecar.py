"""
fieldkit/llama_sidecar.py — Optional Native C++ `llama-server` Sidecar Supervisor & Disk KV Slot Cache (v11.1.0).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant · Zero `shell=True`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from fieldkit import inference_boost as avs_ib, vram_guard as avs_vg

DEFAULT_SIDECAR_HOST = "127.0.0.1"
DEFAULT_SIDECAR_PORT = 8080
KV_SLOTS_REL = Path("temp_cache") / "kv_slots"
MAX_SSE_LINES = 200_000


def find_llama_server_binary(base_dir: Path) -> Optional[Path]:
    """Locates a local `llama-server` executable inside bin/llama/, bin/, or PATH."""
    root = Path(base_dir).resolve()
    exe = "llama-server.exe" if os.name == "nt" else "llama-server"
    for cand in (
        root / "bin" / "llama" / exe,
        root / "bin" / exe,
        root / "llama.cpp" / exe,
    ):
        if cand.is_file():
            return cand
    found = shutil.which(exe) or shutil.which("llama-server")
    return Path(found).resolve() if found else None


def _validate_loopback_base_url(raw_url: str) -> str:
    u = str(raw_url or f"http://{DEFAULT_SIDECAR_HOST}:{DEFAULT_SIDECAR_PORT}").strip().rstrip("/")
    parsed = urllib.parse.urlparse(u)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError(f"Blocked non-loopback llama-server URL: {u}")
    return u


def _safe_slot_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name or "default_prefix")).strip("._")
    if not clean:
        clean = "default_prefix"
    return clean if clean.endswith(".bin") else f"{clean}.bin"


class LlamaSidecarSupervisor:
    """Supervises a local `llama-server` child process with disk-backed KV slot caching and instant VRAM teardown."""

    def __init__(self, base_dir: Path, url: str = f"http://{DEFAULT_SIDECAR_HOST}:{DEFAULT_SIDECAR_PORT}") -> None:
        self.base_dir = Path(base_dir).resolve()
        self.kv_dir = (self.base_dir / KV_SLOTS_REL).resolve()
        self.kv_dir.mkdir(parents=True, exist_ok=True)
        self.url = _validate_loopback_base_url(url)
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen] = None
        self._active_model: str = ""
        self._started_at: float = 0.0

    def kv_slots_list(self) -> List[Dict[str, Any]]:
        self.kv_dir.mkdir(parents=True, exist_ok=True)
        out: List[Dict[str, Any]] = []
        for fp in sorted(self.kv_dir.glob("*.bin"))[:64]:
            st = fp.stat()
            out.append({"name": fp.name, "size_mb": round(st.st_size / (1024 * 1024), 2), "mtime": int(st.st_mtime)})
        return out

    def health(self, timeout: float = 1.2) -> Dict[str, Any]:
        base = _validate_loopback_base_url(self.url)
        try:
            req = urllib.request.Request(f"{base}/health", method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
                return {"online": resp.status == 200, "status": body.get("status", "ok"), "url": base}
        except Exception as exc:
            return {"online": False, "status": "offline", "url": base, "error": str(exc)[:140]}

    def status(self) -> Dict[str, Any]:
        bin_p = find_llama_server_binary(self.base_dir)
        hl = self.health(timeout=0.5)
        with self._lock:
            running = bool(self._proc is not None and self._proc.poll() is None)
            pid = int(self._proc.pid) if running and self._proc is not None else 0
            model = self._active_model
        return {
            "ok": True,
            "binary_installed": bin_p is not None,
            "binary_path": str(bin_p) if bin_p else "",
            "url": self.url,
            "managed_running": running,
            "pid": pid,
            "active_model": model,
            "online": bool(hl.get("online")),
            "health_status": hl.get("status", "offline"),
            "kv_slots_dir": str(self.kv_dir),
            "kv_slots": self.kv_slots_list(),
        }

    def build_launch_cmd(
        self,
        model_path: Path,
        *,
        n_ctx: int = 4096,
        n_gpu_layers: int = -1,
        free_vram_gb: Optional[float] = None,
        parallel_slots: int = 1,
    ) -> Tuple[Optional[List[str]], str]:
        bin_p = find_llama_server_binary(self.base_dir)
        if bin_p is None:
            return None, "llama-server binary not found in bin/llama/, bin/, or PATH."
        mp = Path(model_path).resolve()
        if not mp.is_file():
            return None, f"Model GGUF not found: {mp}"
        parsed = urllib.parse.urlparse(_validate_loopback_base_url(self.url))
        host = parsed.hostname or DEFAULT_SIDECAR_HOST
        port = int(parsed.port or DEFAULT_SIDECAR_PORT)
        self.kv_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(bin_p), "-m", str(mp), "--host", host, "--port", str(port),
            "-c", str(max(1024, int(n_ctx or 4096))),
            "-ngl", str(int(n_gpu_layers)),
            "--slots", "--slot-save-path", str(self.kv_dir),
            "-np", str(max(1, min(8, int(parallel_slots or 1)))),
        ]
        moe = avs_vg.inspect_gguf_moe_profile(mp, free_vram_gb=free_vram_gb)
        if moe.get("ok") and moe.get("llama_cpp_args"):
            cmd.extend(moe["llama_cpp_args"])
        return cmd, ""

    def start(
        self,
        model_path: Path,
        *,
        n_ctx: int = 4096,
        n_gpu_layers: int = -1,
        free_vram_gb: Optional[float] = None,
        parallel_slots: int = 1,
    ) -> Dict[str, Any]:
        cmd, err = self.build_launch_cmd(
            model_path, n_ctx=n_ctx, n_gpu_layers=n_gpu_layers,
            free_vram_gb=free_vram_gb, parallel_slots=parallel_slots,
        )
        if cmd is None:
            return {"ok": False, "error": err}
        self.stop()
        kwargs: Dict[str, Any] = {"cwd": str(self.base_dir), "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000 | 0x00000200
        with self._lock:
            self._proc = subprocess.Popen(cmd, **kwargs)
            self._active_model = Path(model_path).name
            self._started_at = time.time()
            pid = int(self._proc.pid)
        return {"ok": True, "pid": pid, "model": Path(model_path).name, "url": self.url, "cmd": cmd}

    def stop(self) -> Dict[str, Any]:
        """Hard-terminates the managed sidecar process to reclaim 100% of GPU VRAM immediately."""
        with self._lock:
            proc = self._proc
            prev = self._active_model
            self._proc = None
            self._active_model = ""
        if proc is None:
            return {"ok": True, "stopped": False, "previous_model": prev}
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=4.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2.0)
        except Exception:
            pass
        return {"ok": True, "stopped": True, "previous_model": prev}

    def slot_action(self, action: str, slot_id: int = 0, filename: str = "default_prefix.bin") -> Dict[str, Any]:
        act = str(action or "").strip().lower()
        if act == "clear":
            removed = 0
            for fp in list(self.kv_dir.glob("*.bin")):
                fp.unlink(missing_ok=True)
                removed += 1
            return {"ok": True, "action": "clear", "removed": removed}
        if act not in ("save", "restore"):
            return {"ok": False, "error": f"Unsupported KV slot action: {act}"}
        fname = _safe_slot_filename(filename)
        base = _validate_loopback_base_url(self.url)
        url = f"{base}/slots/{max(0, int(slot_id))}?action={act}"
        req = urllib.request.Request(
            url,
            data=json.dumps({"filename": fname}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20.0) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace") or "{}")
                return {"ok": True, "action": act, "filename": fname, "result": data}
        except Exception as exc:
            return {"ok": False, "action": act, "filename": fname, "error": f"llama-server slot {act} failed: {exc}"}

    def stream_chat_completion(
        self,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        min_p: float = 0.12,
        repeat_penalty: float = 1.15,
        stop: Optional[List[str]] = None,
        lazy_gbnf: bool = False,
        cache_prompt: bool = True,
        extra_samplers: Optional[Dict[str, Any]] = None,
    ) -> Iterator[Dict[str, Any]]:
        base = _validate_loopback_base_url(self.url)
        payload: Dict[str, Any] = {
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "top_p": float(top_p),
            "min_p": float(min_p),
            "repeat_penalty": float(repeat_penalty),
            "stop": list(stop or []),
            "stream": True,
            "cache_prompt": bool(cache_prompt),
        }
        if isinstance(extra_samplers, dict):
            payload.update(extra_samplers)
        if lazy_gbnf:
            payload.update(avs_ib.build_lazy_gbnf_payload(enabled=True, engine="native_sidecar")["params"])
        req = urllib.request.Request(
            f"{base}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120.0) as resp:
            for _ in range(MAX_SSE_LINES):
                raw_ln = resp.readline()
                if not raw_ln:
                    break
                ln = raw_ln.decode("utf-8", errors="replace").strip()
                if not ln.startswith("data:"):
                    continue
                body = ln[5:].strip()
                if body == "[DONE]":
                    break
                try:
                    yield json.loads(body)
                except Exception:
                    continue


    def stream_text_completion(
        self,
        prompt: str,
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        extra_samplers: Optional[Dict[str, Any]] = None,
    ) -> Iterator[Dict[str, Any]]:
        base = _validate_loopback_base_url(self.url)
        payload: Dict[str, Any] = {
            "prompt": str(prompt or ""),
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
            "top_p": float(top_p),
            "stop": list(stop or []),
            "stream": True,
        }
        if isinstance(extra_samplers, dict):
            payload.update(extra_samplers)
        req = urllib.request.Request(
            f"{base}/v1/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120.0) as resp:
            for _ in range(MAX_SSE_LINES):
                raw_ln = resp.readline()
                if not raw_ln:
                    break
                ln = raw_ln.decode("utf-8", errors="replace").strip()
                if not ln.startswith("data:"):
                    continue
                body = ln[5:].strip()
                if body == "[DONE]":
                    break
                try:
                    yield json.loads(body)
                except Exception:
                    continue

    def create_embeddings(self, texts: List[str], timeout: float = 20.0) -> Optional[List[List[float]]]:
        base = _validate_loopback_base_url(self.url)
        req = urllib.request.Request(
            f"{base}/v1/embeddings",
            data=json.dumps({"input": list(texts)}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            rows = data.get("data") or []
            vecs = [r.get("embedding") for r in rows if isinstance(r, dict) and isinstance(r.get("embedding"), list)]
            return vecs if len(vecs) == len(texts) else None
        except Exception:
            return None

def run_self_test() -> str:
    import tempfile as _tf_sc
    with _tf_sc.TemporaryDirectory(prefix="sidecar_st_") as td:
        sup = LlamaSidecarSupervisor(Path(td))
        assert _safe_slot_filename("../evil name") == "evil_name.bin"
        try:
            _validate_loopback_base_url("http://169.254.169.254:8080")
            raise AssertionError("Non-loopback URL must be blocked!")
        except ValueError:
            pass
        (sup.kv_dir / "test_slot.bin").write_bytes(b"KVDATA")
        assert len(sup.kv_slots_list()) == 1
        clr = sup.slot_action("clear")
        assert clr["ok"] and clr["removed"] == 1
        assert sup.stop()["ok"]
    return "LLAMA_SIDECAR_SELFTEST_OK"
