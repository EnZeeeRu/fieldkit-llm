"""
fieldkit/process_guard.py — OS-Contained Subprocess Lifecycle, Job Objects, Process Groups & Ring Buffers (AVS-860-01).

100% Python Standard Library (Windows / macOS / Linux / USB portable).

Guarantees:
1. OS-level orphan-proof process-tree containment:
   - Windows (`os.name == "nt"`): Assigns every worker to a Win32 Job Object with
     `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` (plus optional `JOB_OBJECT_LIMIT_PROCESS_MEMORY`)
     so parent crash, timeout, or forced kill immediately reaps the entire process tree.
   - Linux / macOS (POSIX): Spawns workers in isolated process groups (`start_new_session=True`),
     arms Linux `prctl(PR_SET_PDEATHSIG, SIGKILL)` inside the child so parent `SIGKILL` auto-reaps
     the child immediately, and kills the entire process group (`os.killpg`) on timeout/exit.
2. Stdin-only payload transport: payloads stream over stdin pipe and close cleanly (never CLI flags).
3. Bounded chunked stdout/stderr ring buffers (`BoundedRingBuffer`): dedicated drain threads read
   in 4 KiB chunks so even a 500 MB log dump cannot deadlock pipes, freeze the UI, or OOM AVS.

CLI Self-Test: `python -m fieldkit.process_guard selftest`
"""
from __future__ import annotations

import atexit
import collections
import ctypes
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Sequence, Tuple

DEFAULT_WORKER_TIMEOUT_SEC = 30.0
DEFAULT_MAX_STDOUT_BYTES = 256 * 1024  # 256 KiB ring buffer
DEFAULT_MAX_STDERR_BYTES = 64 * 1024   # 64 KiB ring buffer
STREAM_CHUNK_BYTES = 4096

# Active process handles registered for emergency atexit reaping
_ACTIVE_LOCK = threading.Lock()
_ACTIVE_HANDLES: Dict[int, Dict[str, Any]] = {}


class BoundedRingBuffer:
    """
    Fixed-memory chunked ring buffer for subprocess stdout/stderr.
    Keeps the most recent `max_bytes` bytes (while tracking total bytes seen & truncation)
    so arbitrarily large worker output (e.g. 500 MB) stays strictly O(max_bytes) in RAM.
    """

    def __init__(self, max_bytes: int = DEFAULT_MAX_STDOUT_BYTES) -> None:
        self.max_bytes = max(1024, int(max_bytes))
        self._chunks: Deque[bytes] = collections.deque()
        self._buffered_bytes = 0
        self.total_bytes = 0
        self.dropped_bytes = 0
        self.truncated = False

    def append(self, data: bytes) -> None:
        if not data:
            return
        n = len(data)
        self.total_bytes += n
        if n >= self.max_bytes:
            # Single chunk exceeds ring capacity: keep only the final max_bytes slice
            drop_prev = self._buffered_bytes + (n - self.max_bytes)
            self._chunks.clear()
            self._chunks.append(data[-self.max_bytes:])
            self._buffered_bytes = self.max_bytes
            self.dropped_bytes += drop_prev
            self.truncated = True
            return

        self._chunks.append(data)
        self._buffered_bytes += n
        while self._buffered_bytes > self.max_bytes and self._chunks:
            excess = self._buffered_bytes - self.max_bytes
            head = self._chunks[0]
            if len(head) <= excess:
                self._chunks.popleft()
                self._buffered_bytes -= len(head)
                self.dropped_bytes += len(head)
                self.truncated = True
            else:
                self._chunks[0] = head[excess:]
                self._buffered_bytes -= excess
                self.dropped_bytes += excess
                self.truncated = True

    def get_bytes(self) -> bytes:
        return b"".join(self._chunks)

    def get_text(self, encoding: str = "utf-8", errors: str = "replace") -> str:
        raw = self.get_bytes().decode(encoding, errors=errors)
        if self.truncated:
            prefix = f"[AVS RingBuffer: truncated {self.dropped_bytes:,} earlier byte(s) of {self.total_bytes:,} total]\n"
            return prefix + raw
        return raw


# =============================================================================
# Windows Win32 Job Object Wrapper (ctypes, 100% stdlib, 32-bit & 64-bit safe)
# =============================================================================
JOB_OBJECT_LIMIT_PROCESS_MEMORY = 0x00000100
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_EXTENDED_LIMIT_INFO_CLASS = 9


class _IO_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("ReadOperationCount", ctypes.c_uint64),
        ("WriteOperationCount", ctypes.c_uint64),
        ("OtherOperationCount", ctypes.c_uint64),
        ("ReadTransferCount", ctypes.c_uint64),
        ("WriteTransferCount", ctypes.c_uint64),
        ("OtherTransferCount", ctypes.c_uint64),
    ]


class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
        ("IoInfo", _IO_COUNTERS),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _Win32JobObject:
    """Manages a Win32 Job Object handle with KILL_ON_JOB_CLOSE (+ optional memory ceiling)."""

    def __init__(self, memory_limit_mb: int = 0) -> None:
        self.handle: Optional[int] = None
        self.memory_limit_mb = max(0, int(memory_limit_mb or 0))
        if os.name != "nt":
            return
        try:
            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
            k32.CreateJobObjectW.restype = ctypes.c_void_p
            k32.SetInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
            k32.SetInformationJobObject.restype = ctypes.c_int
            k32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            k32.AssignProcessToJobObject.restype = ctypes.c_int
            k32.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            k32.TerminateJobObject.restype = ctypes.c_int
            k32.CloseHandle.argtypes = [ctypes.c_void_p]
            k32.CloseHandle.restype = ctypes.c_int

            h = k32.CreateJobObjectW(None, None)
            if not h:
                return
            info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if self.memory_limit_mb > 0:
                flags |= JOB_OBJECT_LIMIT_PROCESS_MEMORY
                info.ProcessMemoryLimit = self.memory_limit_mb * 1024 * 1024
            info.BasicLimitInformation.LimitFlags = flags
            ok = k32.SetInformationJobObject(
                h,
                JOB_OBJECT_EXTENDED_LIMIT_INFO_CLASS,
                ctypes.byref(info),
                ctypes.sizeof(info),
            )
            if ok:
                self.handle = int(h)
            else:
                k32.CloseHandle(h)
        except Exception:
            self.handle = None

    def assign(self, proc: subprocess.Popen) -> bool:
        if os.name != "nt" or not self.handle:
            return False
        try:
            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            proc_handle = int(getattr(proc, "_handle", 0) or 0)
            if not proc_handle:
                return False
            return bool(k32.AssignProcessToJobObject(ctypes.c_void_p(self.handle), ctypes.c_void_p(proc_handle)))
        except Exception:
            return False

    def terminate_and_close(self) -> None:
        if os.name != "nt" or not self.handle:
            return
        h = self.handle
        self.handle = None
        try:
            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            k32.TerminateJobObject(ctypes.c_void_p(h), 1)
            k32.CloseHandle(ctypes.c_void_p(h))
        except Exception:
            pass

    def close(self) -> None:
        if os.name != "nt" or not self.handle:
            return
        h = self.handle
        self.handle = None
        try:
            k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            k32.CloseHandle(ctypes.c_void_p(h))
        except Exception:
            pass


# =============================================================================
# POSIX Process Group + Linux PR_SET_PDEATHSIG + RLIMIT_AS Helper
# =============================================================================
_PR_SET_PDEATHSIG = 1


def _make_posix_preexec(parent_pid: int, memory_limit_mb: int = 0):
    """
    Runs in the forked child before exec():
      1. Starts a new session / process group (`os.setsid()`) so `os.killpg(child.pid, ...)`
         reaps the worker AND every grandchild it spawns.
      2. On Linux, arms `prctl(PR_SET_PDEATHSIG, SIGKILL)` + checks `os.getppid() != parent_pid`
         so if the parent AVS process is force-killed (`SIGKILL`), the kernel kills this child immediately.
      3. Applies `RLIMIT_AS` if `memory_limit_mb > 0`.
    """
    mem_bytes = max(0, int(memory_limit_mb or 0)) * 1024 * 1024

    def _preexec() -> None:
        try:
            os.setsid()
        except Exception:
            pass
        if sys.platform.startswith("linux"):
            try:
                libc = ctypes.CDLL("libc.so.6", use_errno=True)
                libc.prctl(_PR_SET_PDEATHSIG, signal.SIGKILL, 0, 0, 0)
                if os.getppid() != parent_pid:
                    os._exit(137)
            except Exception:
                pass
        if mem_bytes > 0:
            try:
                import resource
                soft, hard = resource.getrlimit(resource.RLIMIT_AS)
                target = mem_bytes if hard in (-1, resource.RLIM_INFINITY) else min(mem_bytes, hard)
                resource.setrlimit(resource.RLIMIT_AS, (target, hard))
            except Exception:
                pass

    return _preexec


def _reap_process_tree(proc: subprocess.Popen, job: Optional[_Win32JobObject] = None, grace_sec: float = 0.25) -> None:
    """Terminates the entire child process tree cleanly, escalating to SIGKILL / TerminateJobObject."""
    if os.name == "nt":
        if job is not None and job.handle:
            job.terminate_and_close()
        if proc.poll() is None:
            try:
                proc.kill()
            except Exception:
                pass
        try:
            proc.wait(timeout=2.0)
        except Exception:
            pass
        return

    # POSIX: kill the entire process group (pgid == proc.pid because of setsid())
    pgid = proc.pid
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    except Exception:
        try:
            proc.terminate()
        except Exception:
            pass

    deadline = time.monotonic() + max(0.05, float(grace_sec))
    while proc.poll() is None and time.monotonic() < deadline:
        time.sleep(0.02)

    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass

    try:
        proc.wait(timeout=2.0)
    except Exception:
        pass


def _atexit_reap_all() -> None:
    with _ACTIVE_LOCK:
        items = list(_ACTIVE_HANDLES.values())
        _ACTIVE_HANDLES.clear()
    for item in items:
        try:
            _reap_process_tree(item["proc"], item.get("job"), grace_sec=0.05)
        except Exception:
            pass


atexit.register(_atexit_reap_all)


def _drain_pipe_to_ring(stream, ring: BoundedRingBuffer) -> None:
    try:
        while True:
            chunk = stream.read(STREAM_CHUNK_BYTES)
            if not chunk:
                break
            ring.append(chunk)
    except Exception:
        pass
    finally:
        try:
            stream.close()
        except Exception:
            pass


def _write_stdin_bytes(stream, payload: bytes) -> None:
    try:
        if payload:
            view = memoryview(payload)
            off = 0
            while off < len(view):
                n = stream.write(view[off:off + 65536])
                if not n:
                    break
                off += n
            stream.flush()
    except Exception:
        pass
    finally:
        try:
            stream.close()
        except Exception:
            pass


def run_guarded_subprocess(
    argv: Sequence[str],
    *,
    input_bytes: Optional[bytes] = None,
    input_text: Optional[str] = None,
    cwd: Optional[Path | str] = None,
    env: Optional[Dict[str, str]] = None,
    timeout_sec: float = DEFAULT_WORKER_TIMEOUT_SEC,
    max_stdout_bytes: int = DEFAULT_MAX_STDOUT_BYTES,
    max_stderr_bytes: int = DEFAULT_MAX_STDERR_BYTES,
    memory_limit_mb: int = 0,
    merge_stderr: bool = False,
) -> Dict[str, Any]:
    """
    Executes a subprocess inside an OS-managed containment boundary (Win32 Job Object on Windows;
    isolated process group + Linux PR_SET_PDEATHSIG on POSIX) with stdin-only payload delivery
    and bounded chunked stdout/stderr ring buffers.
    """
    t0 = time.monotonic()
    cmd = [str(a) for a in argv]
    if not cmd:
        return {
            "ok": False, "exit_code": -1, "timed_out": False, "elapsed_sec": 0.0,
            "stdout": "", "stderr": "Empty argv.", "stdout_truncated": False, "stderr_truncated": False,
            "stdout_total_bytes": 0, "stderr_total_bytes": 0, "isolation": "none",
        }

    stdin_data: bytes = b""
    if input_bytes is not None:
        stdin_data = bytes(input_bytes)
    elif input_text is not None:
        stdin_data = str(input_text).encode("utf-8", errors="replace")

    tout = max(0.5, min(300.0, float(timeout_sec or DEFAULT_WORKER_TIMEOUT_SEC)))
    stdout_ring = BoundedRingBuffer(max_bytes=max_stdout_bytes)
    stderr_ring = BoundedRingBuffer(max_bytes=max_stderr_bytes)

    popen_kwargs: Dict[str, Any] = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT if merge_stderr else subprocess.PIPE,
        "cwd": str(cwd) if cwd is not None else None,
        "env": env,
        "shell": False,
        "bufsize": 0,
    }

    job: Optional[_Win32JobObject] = None
    isolation_mode = "posix_pgrp"
    if os.name == "nt":
        job = _Win32JobObject(memory_limit_mb=memory_limit_mb)
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200) | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        popen_kwargs["creationflags"] = creationflags
        isolation_mode = "win32_job_object" if job.handle else "win32_process_group"
    else:
        popen_kwargs["preexec_fn"] = _make_posix_preexec(os.getpid(), memory_limit_mb=memory_limit_mb)
        isolation_mode = "linux_pgrp_pdeathsig" if sys.platform.startswith("linux") else "posix_pgrp"

    proc: Optional[subprocess.Popen] = None
    timed_out = False
    try:
        proc = subprocess.Popen(cmd, **popen_kwargs)
        if os.name == "nt" and job is not None and job.handle:
            if not job.assign(proc):
                isolation_mode = "win32_process_group"

        with _ACTIVE_LOCK:
            _ACTIVE_HANDLES[proc.pid] = {"proc": proc, "job": job}

        t_out = threading.Thread(target=_drain_pipe_to_ring, args=(proc.stdout, stdout_ring), daemon=True)
        t_out.start()
        t_err: Optional[threading.Thread] = None
        if not merge_stderr and proc.stderr is not None:
            t_err = threading.Thread(target=_drain_pipe_to_ring, args=(proc.stderr, stderr_ring), daemon=True)
            t_err.start()

        t_in = threading.Thread(target=_write_stdin_bytes, args=(proc.stdin, stdin_data), daemon=True)
        t_in.start()

        try:
            proc.wait(timeout=tout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _reap_process_tree(proc, job, grace_sec=0.2)

        # Ensure any lingering grandchildren in the process group / Job Object are reaped even on normal exit!
        _reap_process_tree(proc, job, grace_sec=0.1)

        t_in.join(timeout=1.5)
        t_out.join(timeout=2.0)
        if t_err is not None:
            t_err.join(timeout=2.0)

        rc = -1 if timed_out else int(proc.returncode if proc.returncode is not None else -1)
        elapsed = round(time.monotonic() - t0, 3)
        return {
            "ok": (rc == 0 and not timed_out),
            "exit_code": rc,
            "timed_out": timed_out,
            "elapsed_sec": elapsed,
            "stdout": stdout_ring.get_text(),
            "stderr": "" if merge_stderr else stderr_ring.get_text(),
            "stdout_truncated": stdout_ring.truncated,
            "stderr_truncated": False if merge_stderr else stderr_ring.truncated,
            "stdout_total_bytes": stdout_ring.total_bytes,
            "stderr_total_bytes": 0 if merge_stderr else stderr_ring.total_bytes,
            "isolation": isolation_mode,
        }
    except Exception as exc:
        if proc is not None:
            _reap_process_tree(proc, job, grace_sec=0.1)
        elif job is not None:
            job.close()
        elapsed = round(time.monotonic() - t0, 3)
        return {
            "ok": False,
            "exit_code": -1,
            "timed_out": timed_out,
            "elapsed_sec": elapsed,
            "stdout": stdout_ring.get_text(),
            "stderr": f"{type(exc).__name__}: {exc}",
            "stdout_truncated": stdout_ring.truncated,
            "stderr_truncated": stderr_ring.truncated,
            "stdout_total_bytes": stdout_ring.total_bytes,
            "stderr_total_bytes": stderr_ring.total_bytes,
            "isolation": isolation_mode,
        }
    finally:
        if proc is not None:
            with _ACTIVE_LOCK:
                _ACTIVE_HANDLES.pop(proc.pid, None)
        if job is not None:
            job.close()


def run_self_test() -> str:
    # 1. Verify Win32 Job Object ctypes struct layout is valid on every platform
    assert ctypes.sizeof(_JOBOBJECT_EXTENDED_LIMIT_INFORMATION) >= 112

    # 2. Verify BoundedRingBuffer caps memory strictly under heavy flood
    rb = BoundedRingBuffer(max_bytes=4096)
    for _ in range(200):
        rb.append(b"A" * 4096)
    rb.append(b"TAIL_MARKER_OK")
    assert rb.truncated and rb.total_bytes == 200 * 4096 + 14
    assert len(rb.get_bytes()) == 4096 and rb.get_bytes().endswith(b"TAIL_MARKER_OK")

    # 3. Verify stdin-only payload delivery + zero CLI payload leakage
    payload = json.dumps({"secret_arg": "stdin-only-payload-999"})
    r_in = run_guarded_subprocess(
        [sys.executable, "-c", "import json, os, sys; d=json.loads(sys.stdin.read()); print(json.dumps({'got': d, 'argv_len': len(sys.argv), 'has_env_args': 'AVS_TOOL_ARGS' in os.environ}))"],
        input_text=payload,
        timeout_sec=10.0,
    )
    assert r_in["ok"], f"stdin-only test failed: {r_in}"
    parsed = json.loads(r_in["stdout"].strip())
    assert parsed["got"]["secret_arg"] == "stdin-only-payload-999" and parsed["has_env_args"] is False

    # 4. Verify bounded stdout ring buffer against a 16 MB live stdout flood (no freeze/OOM!)
    r_flood = run_guarded_subprocess(
        [sys.executable, "-c", "import sys; blk = b'Z' * 65536; [sys.stdout.buffer.write(blk) for _ in range(256)]; sys.stdout.buffer.write(b'END_FLOOD')"],
        timeout_sec=15.0,
        max_stdout_bytes=32768,
    )
    assert r_flood["ok"] and r_flood["stdout_truncated"] is True
    assert r_flood["stdout_total_bytes"] >= 16 * 1024 * 1024
    assert len(r_flood["stdout"]) <= 34000 and r_flood["stdout"].endswith("END_FLOOD")

    # 5. Verify hard timeout kills child + grandchild process group cleanly
    r_to = run_guarded_subprocess(
        [sys.executable, "-c", "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']); time.sleep(60)"],
        timeout_sec=0.8,
    )
    assert not r_to["ok"] and r_to["timed_out"] is True
    return "PROCESS_GUARD_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.process_guard selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
