"""
fieldkit/platform_bridge.py — Cross-platform OS bridge for Fieldkit LLM.
Supports Windows, macOS, and Linux with safe fallbacks and zero hard crashes.
"""
import os
import sys
import ctypes
import shutil
import platform
import re
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

IS_WINDOWS = (os.name == "nt")
IS_MAC = (sys.platform == "darwin")
IS_LINUX = sys.platform.startswith("linux")


def get_initial_pc_roots(base_dir: Path) -> List[str]:
    """Returns sensible default local directories to allow file scanning."""
    roots: List[str] = []
    home = Path.home()
    candidates = [
        Path(base_dir).resolve(),
        home / "Desktop",
        home / "Documents",
        home / "Downloads",
    ]
    if IS_WINDOWS:
        for drv in ("G:/My Drive", "H:/My Drive", "C:/Program Files (x86)/Steam/steamapps/common", "D:/SteamLibrary/steamapps/common"):
            candidates.append(Path(drv))
    for p in candidates:
        try:
            if p.exists():
                s = str(p.resolve())
                if s not in roots:
                    roots.append(s)
        except Exception:
            pass
    return roots or [str(Path(base_dir).resolve())]


def is_process_elevated() -> bool:
    """Returns True if the current process already runs as Windows Administrator or Unix root (euid 0)."""
    if IS_WINDOWS:
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return bool(hasattr(os, "geteuid") and os.geteuid() == 0)


def can_passwordless_sudo() -> bool:
    """Non-blocking probe (<1.5s) checking whether `sudo -n true` works without prompting for a password."""
    if IS_WINDOWS:
        return False
    if is_process_elevated():
        return True
    sudo_bin = shutil.which("sudo")
    if not sudo_bin:
        return False
    try:
        p = subprocess.run([sudo_bin, "-n", "true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1.5)
        return p.returncode == 0
    except Exception:
        return False


def get_os_terminal_capabilities() -> Dict[str, object]:
    """Reports host OS shells, package managers, privilege state, and safe elevation pathways."""
    shells: List[str] = []
    cand_shells = ("powershell", "pwsh", "cmd", "wsl", "bash") if IS_WINDOWS else ("bash", "zsh", "sh", "fish", "pwsh")
    for s in cand_shells:
        if s == "cmd" and IS_WINDOWS:
            shells.append("cmd")
        elif shutil.which(s):
            shells.append(s)
    elev_methods: List[str] = []
    if is_process_elevated():
        elev_methods.append("already_elevated")
    if IS_WINDOWS:
        elev_methods.append("uac_runas")
    else:
        if can_passwordless_sudo():
            elev_methods.append("sudo_nopasswd")
        if IS_MAC and shutil.which("osascript"):
            elev_methods.append("osascript_admin")
        if (not IS_MAC) and shutil.which("pkexec") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            elev_methods.append("pkexec_gui")
        if shutil.which("sudo"):
            elev_methods.append("sudo_interactive_hint")
    poly_candidates = ("python", "python3", "node", "deno", "bash", "zsh", "fish", "pwsh", "powershell", "cmd", "ruby", "php", "lua", "perl")
    poly_runtimes = [rt for rt in poly_candidates if shutil.which(rt) or (IS_WINDOWS and rt == "cmd" and shutil.which("cmd.exe")) or (IS_WINDOWS and rt == "powershell" and shutil.which("powershell.exe"))]
    elev_now = is_process_elevated()
    return {
        "ok": True,
        "os": platform.system(),
        "platform": sys.platform,
        "is_admin": elev_now,
        "is_elevated": elev_now,
        "can_passwordless_sudo": can_passwordless_sudo(),
        "shells": shells,
        "package_managers": detect_package_managers(),
        "polyglot_runtimes": poly_runtimes,
        "elevation_methods": elev_methods,
    }


PERMISSION_ERROR_RE = re.compile(
    r"(?:permission\s+denied|access\s+is\s+denied|operation\s+not\s+permitted|"
    r"requires\s+elevation|requested\s+operation\s+requires\s+elevation|"
    r"administrator\s+privileges|run\s+as\s+administrator|must\s+be\s+root|"
    r"are\s+you\s+root|permissionerror|unauthorizedaccessexception|"
    r"eacces|eperm|0x80070005|not\s+in\s+the\s+sudoers\s+file|sudo:\s+a\s+password\s+is\s+required)",
    re.IGNORECASE,
)


def looks_like_permission_error(output: str, exit_code: int = 1) -> bool:
    """Detects OS/filesystem/admin permission failures across Windows, Linux, and macOS."""
    if int(exit_code or 0) == 0:
        return False
    return bool(PERMISSION_ERROR_RE.search(str(output or "")))


def _resolve_shell_argv(command: str, shell: str = "auto") -> Tuple[Optional[List[str]], str]:
    """Resolves explicit cross-platform shell argv without shell=True (PowerShell, pwsh, cmd, wsl, bash, zsh, fish, sh)."""
    req = str(shell or "auto").strip().lower()
    if req in ("powershell", "ps", "pwsh"):
        if req == "pwsh":
            ps_bin = shutil.which("pwsh") or (shutil.which("powershell") if IS_WINDOWS else None)
        else:
            ps_bin = ("powershell" if IS_WINDOWS else None) or shutil.which("pwsh") or shutil.which("powershell")
        if not ps_bin:
            return None, "PowerShell (pwsh/powershell) is not installed on this machine."
        return [ps_bin, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command], "powershell"
    if req in ("cmd", "cmd.exe"):
        if not IS_WINDOWS:
            return None, "cmd.exe is only available on Windows."
        return ["cmd.exe", "/c", command], "cmd"
    if req == "wsl":
        wsl_bin = shutil.which("wsl") or shutil.which("wsl.exe")
        if not wsl_bin:
            return None, "WSL (wsl.exe) is not installed on this machine."
        return [wsl_bin, "bash", "-lc", command], "wsl"
    if req in ("bash", "zsh", "sh", "fish"):
        s_bin = shutil.which(req) or (shutil.which("bash") or shutil.which("sh") or ("/bin/sh" if not IS_WINDOWS else None))
        if not s_bin:
            return None, f"Shell '{req}' not found on PATH."
        return [s_bin, "-c", command], Path(s_bin).name
    if IS_WINDOWS:
        return ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", command], "powershell"
    s_bin = shutil.which("bash") or shutil.which("zsh") or shutil.which("sh") or "/bin/sh"
    return [s_bin, "-c", command], Path(s_bin).name


def _run_elevated_windows(command: str, shell: str, timeout: float, cwd: Optional[str]) -> Dict[str, object]:
    """Runs an elevated Windows PowerShell/CMD command via native UAC Start-Process -Verb RunAs and captures output."""
    import tempfile as _tf_win
    if is_process_elevated():
        return run_hidden_shell(command, timeout=timeout, shell=shell, cwd=cwd or "", elevate=False)
    td = Path(_tf_win.mkdtemp(prefix="fk_uac_"))
    out_f = td / "out.txt"
    ec_f = td / "exit.txt"
    script_f = td / ("run.bat" if shell in ("cmd", "cmd.exe") else "run.ps1")
    try:
        if shell in ("cmd", "cmd.exe"):
            lines = ["@echo off"]
            if cwd:
                lines.append(f'cd /d "{cwd}"')
            lines.append(f'{command} > "{out_f}" 2>&1')
            lines.append(f'echo %ERRORLEVEL% > "{ec_f}"')
            script_f.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
            launch_ps = f"$p = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','{script_f}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        else:
            ps_lines = []
            if cwd:
                ps_lines.append(f"Set-Location -LiteralPath '{cwd}'")
            ps_lines.append(
                f"try {{ $res = & {{ {command} }} 2>&1 | Out-String; Set-Content -Path '{out_f}' -Value $res -Encoding UTF8; "
                f"Set-Content -Path '{ec_f}' -Value ($LASTEXITCODE -as [int]) }} "
                f"catch {{ Set-Content -Path '{out_f}' -Value ($_ | Out-String) -Encoding UTF8; Set-Content -Path '{ec_f}' -Value 1 }}"
            )
            script_f.write_text("\n".join(ps_lines) + "\n", encoding="utf-8")
            launch_ps = f"$p = Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','{script_f}' -Verb RunAs -Wait -PassThru; exit $p.ExitCode"
        proc = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", launch_ps], capture_output=True, text=True, timeout=timeout)
        out_txt = out_f.read_text(encoding="utf-8", errors="replace").strip() if out_f.is_file() else (proc.stderr or proc.stdout or "").strip()
        ec_raw = ec_f.read_text(encoding="utf-8").strip() if ec_f.is_file() else ""
        ec_val = int(ec_raw) if ec_raw.lstrip("-").isdigit() else int(proc.returncode)
        return {"ok": ec_val == 0, "exit_code": ec_val, "shell": f"{shell}:uac", "elevated": True, "output": out_txt}
    except Exception as e:
        return {"ok": False, "exit_code": -1, "shell": f"{shell}:uac", "elevated": True, "needs_elevation": True, "output": f"Windows UAC elevation failed or was cancelled: {type(e).__name__}: {e}"}
    finally:
        shutil.rmtree(td, ignore_errors=True)


def _run_elevated_unix(command: str, args: List[str], resolved_shell: str, timeout: float, cwd: Optional[str]) -> Dict[str, object]:
    """Runs an elevated Unix command cleanly via root / sudo -n / pkexec / osascript without ever hanging on hidden stdin."""
    if is_process_elevated():
        return run_hidden_shell(command, timeout=timeout, shell=resolved_shell, cwd=cwd or "", elevate=False)
    eff_cmd = re.sub(r"^\s*sudo\s+(?:-[a-zA-Z]+\s+)*", "", command).strip()
    eff_args, eff_sh = _resolve_shell_argv(eff_cmd, shell=resolved_shell)
    if not eff_args:
        return {"ok": False, "exit_code": -1, "shell": resolved_shell, "elevated": True, "output": eff_sh}
    run_kw: Dict[str, object] = {
        "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT,
        "text": True, "encoding": "utf-8", "errors": "replace", "timeout": timeout,
    }
    if cwd and Path(cwd).is_dir():
        run_kw["cwd"] = str(Path(cwd).resolve())
    if can_passwordless_sudo():
        proc = subprocess.run([shutil.which("sudo") or "sudo", "-n", "--"] + eff_args, **run_kw)
        return {"ok": proc.returncode == 0, "exit_code": int(proc.returncode), "shell": f"{eff_sh}:sudo", "elevated": True, "output": (proc.stdout or "").strip()}
    if IS_MAC and shutil.which("osascript"):
        esc_cmd = eff_cmd.replace("\\", "\\\\").replace('"', '\\"')
        proc = subprocess.run(["osascript", "-e", f'do shell script "{esc_cmd}" with administrator privileges'], **run_kw)
        return {"ok": proc.returncode == 0, "exit_code": int(proc.returncode), "shell": f"{eff_sh}:osascript", "elevated": True, "output": (proc.stdout or "").strip()}
    if (not IS_MAC) and shutil.which("pkexec") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        proc = subprocess.run([shutil.which("pkexec") or "pkexec"] + eff_args, **run_kw)
        return {"ok": proc.returncode == 0, "exit_code": int(proc.returncode), "shell": f"{eff_sh}:pkexec", "elevated": True, "output": (proc.stdout or "").strip()}
    return {
        "ok": False,
        "exit_code": 126,
        "shell": f"{eff_sh}:sudo",
        "elevated": False,
        "needs_elevation": True,
        "command": f"sudo {eff_cmd}",
        "output": (
            "Elevation required (non-interactive sudo is not active and no GUI polkit/osascript prompt is available). "
            f"Run directly in your host terminal:\n  sudo {eff_cmd}"
        ),
    }


def run_hidden_shell(
    command: str,
    timeout: float = 30.0,
    shell: str = "auto",
    *,
    cwd: str = "",
    elevate: bool = False,
) -> Dict[str, object]:
    """Executes a background shell command cleanly (PowerShell/pwsh/CMD/WSL on Windows; bash/zsh/fish/sh/pwsh on Unix; optional UAC/sudo elevation)."""
    cmd = (command or "").strip()
    if not cmd:
        return {"ok": False, "exit_code": -1, "shell": shell, "output": "Empty command."}
    eff_timeout = max(1.0, min(300.0, float(timeout or 30.0)))
    wants_elev = bool(elevate) or bool((not IS_WINDOWS) and re.match(r"^\s*sudo(?:\s|$)", cmd))
    if wants_elev and IS_WINDOWS:
        return _run_elevated_windows(cmd, str(shell or "powershell"), eff_timeout, cwd or None)
    args, resolved_shell = _resolve_shell_argv(cmd, shell=shell)
    if not args:
        return {"ok": False, "exit_code": -1, "shell": shell, "output": resolved_shell}
    if wants_elev and not IS_WINDOWS:
        return _run_elevated_unix(cmd, args, resolved_shell, eff_timeout, cwd or None)
    try:
        kwargs: Dict[str, object] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "timeout": eff_timeout,
        }
        if cwd and Path(cwd).is_dir():
            kwargs["cwd"] = str(Path(cwd).resolve())
        if IS_WINDOWS:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            kwargs["startupinfo"] = si
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        proc = subprocess.run(args, **kwargs)
        out_txt = (proc.stdout or "").strip()
        is_elev = is_process_elevated()
        perm_denied = (proc.returncode != 0) and (not is_elev) and looks_like_permission_error(out_txt, int(proc.returncode))
        res_dict: Dict[str, object] = {
            "ok": proc.returncode == 0,
            "exit_code": int(proc.returncode),
            "shell": resolved_shell,
            "elevated": is_elev,
            "permission_denied": perm_denied,
            "needs_elevation": perm_denied,
            "output": out_txt,
        }
        if perm_denied:
            res_dict["elevation_prompt"] = (
                "Permission denied while running as a standard user. "
                "Ask the user if they want to elevate to Administrator/Root and retry with elevate=True."
            )
            res_dict["suggested_elevated_call"] = f"vault.run_cmd({cmd!r}, shell={resolved_shell!r}, elevate=True)"
        return res_dict
    except subprocess.TimeoutExpired:
        return {"ok": False, "exit_code": -1, "shell": resolved_shell, "output": f"Command timed out after {eff_timeout:.0f}s."}
    except Exception as e:
        return {"ok": False, "exit_code": -1, "shell": resolved_shell, "output": f"{type(e).__name__}: {e}"}


def send_media_key(action: str) -> bool:
    """Sends a cross-platform hardware/OS media key (play_pause, pause, resume, next, prev)."""
    act = (action or "").strip().lower()
    if IS_WINDOWS and hasattr(ctypes, "windll"):
        vk_map = {
            "play_pause": 0xB3,
            "pause": 0xB3,
            "resume": 0xB3,
            "play": 0xB3,
            "next": 0xB0,
            "prev": 0xB1,
            "previous": 0xB1,
            "stop": 0xB2,
        }
        vk = vk_map.get(act)
        if not vk:
            return False
        try:
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 0x0002, 0)
            return True
        except Exception:
            return False

    if IS_MAC:
        script_map = {
            "play_pause": 'tell application "Spotify" to playpause',
            "pause": 'tell application "Spotify" to pause',
            "resume": 'tell application "Spotify" to play',
            "next": 'tell application "Spotify" to next track',
            "prev": 'tell application "Spotify" to previous track',
            "previous": 'tell application "Spotify" to previous track',
        }
        sc = script_map.get(act)
        if sc and shutil.which("osascript"):
            try:
                r = subprocess.run(["osascript", "-e", sc], capture_output=True, timeout=4)
                return r.returncode == 0
            except Exception:
                return False
        return False

    if IS_LINUX and shutil.which("playerctl"):
        p_map = {
            "play_pause": "play-pause",
            "pause": "pause",
            "resume": "play",
            "next": "next",
            "prev": "previous",
            "previous": "previous",
        }
        arg = p_map.get(act)
        if arg:
            try:
                r = subprocess.run(["playerctl", arg], capture_output=True, timeout=4)
                return r.returncode == 0
            except Exception:
                return False
    return False


def open_path_or_uri(target: str) -> Tuple[bool, str]:
    """Opens a local folder, file, or URI using the host OS default handler."""
    raw = (target or "").strip()
    if not raw:
        return False, "Empty path or URI."
    try:
        if IS_WINDOWS and hasattr(os, "startfile"):
            os.startfile(raw)
            return True, f"Opened '{raw}'."
        if IS_MAC:
            subprocess.Popen(["open", raw], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Opened '{raw}'."
        opener = shutil.which("xdg-open")
        if opener:
            subprocess.Popen([opener, raw], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Opened '{raw}'."
        return False, f"No OS file opener found on {platform.system()}."
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"
UNGOOGLED_CHROMIUM_WIN_API = "https://api.github.com/repos/ungoogled-software/ungoogled-chromium-windows/releases/latest"
CHROME_FOR_TESTING_API = UNGOOGLED_CHROMIUM_WIN_API


def reveal_in_file_explorer(target: str) -> Tuple[bool, str]:
    """Cross-platform 'Reveal / Show in File Explorer / Finder / File Manager' (Windows, macOS, Linux/Unix)."""
    raw = (target or "").strip()
    if not raw:
        return False, "Empty path."
    p = Path(raw).expanduser()
    if not p.exists():
        return False, f"Path does not exist: '{raw}'."
    try:
        res = p.resolve()
        if IS_WINDOWS:
            if res.is_file():
                subprocess.Popen(["explorer", f"/select,{str(res)}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(["explorer", str(res)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Revealed '{res.name}' in Windows Explorer."
        if IS_MAC:
            args = ["open", "-R", str(res)] if res.is_file() else ["open", str(res)]
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Revealed '{res.name}' in Finder."
        parent = res.parent if res.is_file() else res
        for fm in ("xdg-open", "nautilus", "dolphin", "thunar", "nemo", "pcmanfm"):
            bin_p = shutil.which(fm)
            if bin_p:
                if fm in ("nautilus", "dolphin") and res.is_file():
                    subprocess.Popen([bin_p, "--select", str(res)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    subprocess.Popen([bin_p, str(parent)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True, f"Opened '{parent}' in {fm}."
        return False, f"No file manager found on {platform.system()}."
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def get_cft_platform_key() -> str:
    """Maps host OS + CPU architecture to official Google Chrome for Testing platform key."""
    mach = (platform.machine() or "").lower()
    is_arm = any(k in mach for k in ("arm64", "aarch64"))
    is_64 = (sys.maxsize > 2**32) or any(k in mach for k in ("64", "amd64", "x86_64", "arm64", "aarch64"))
    if IS_WINDOWS:
        return "win64" if is_64 else "win32"
    if IS_MAC:
        return "mac-arm64" if is_arm else "mac-x64"
    return "linux-arm64" if is_arm else "linux64"


def is_pywebview_installed(python_exe: Optional[str] = None) -> bool:
    """Checks whether `pywebview` is importable in the active Python or `.venv` runtime."""
    if python_exe and Path(python_exe).exists() and str(Path(python_exe).resolve()) != str(Path(sys.executable).resolve()):
        try:
            r = subprocess.run([str(python_exe), "-c", "import webview"], capture_output=True, timeout=6)
            return r.returncode == 0
        except Exception:
            return False
    try:
        import importlib.util as _ilu
        return _ilu.find_spec("webview") is not None
    except Exception:
        return False


def launch_native_webview_window(
    url: str,
    base_dir: Path,
    python_exe: Optional[str] = None,
    title: str = "Fieldkit LLM",
    opacity_pct: int = 100,
    backdrop: str = "none",
) -> Tuple[bool, str]:
    """
    Launches Fieldkit LLM inside a true native OS window via `pywebview`
    (Windows WebView2 / macOS WebKit / Linux GTK WebKit — zero Chromium download & zero testing banner!).
    """
    py_bin = str(python_exe or sys.executable)
    if IS_WINDOWS and py_bin.lower().endswith("python.exe"):
        pyw = Path(py_bin).with_name("pythonw.exe")
        if pyw.exists():
            py_bin = str(pyw)

    client_script = Path(base_dir).resolve() / "fieldkit" / "desktop_client.py"
    if not client_script.exists():
        return False, "fieldkit/desktop_client.py not found."
    if not is_pywebview_installed(str(python_exe or sys.executable)):
        return False, "pywebview is not installed in .venv yet."

    try:
        args = [
            py_bin,
            str(client_script),
            "--url", str(url),
            "--title", str(title),
            "--opacity", str(max(65, min(100, int(opacity_pct or 100)))),
            "--backdrop", str(backdrop or "none"),
            "--storage", str((Path(base_dir).resolve() / "stock_vault" / "webview_storage")),
        ]
        kwargs: Dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL, "cwd": str(base_dir)}
        if IS_WINDOWS:
            kwargs["creationflags"] = (
                getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
                | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            )
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(args, **kwargs)
        return True, "Launched native pywebview desktop window (zero testing banner)."
    except Exception as e:
        return False, f"Native pywebview launch failed: {type(e).__name__}: {e}"


def find_portable_chromium(base_dir: Path, custom_browser_path: str = "") -> Tuple[Optional[str], str]:
    """
    Locates a portable Chromium-family browser (Helium, Ungoogled Chromium, Brave, Thorium, Chrome):
      1. Explicit `portable_browser_path` (workspace_config.json, ${FIELDKIT_ROOT}-portable)
      2. User-dropped `FIELDKIT_ROOT/portable_browser/` folder (no DLL injection; runs via --user-data-dir)
      3. Managed `stock_vault/ungoogled_chromium/` or `stock_vault/chromium/`
    """
    import json as _json
    # 1. Explicit configured executable path
    cand_cfg = str(custom_browser_path or "").strip()
    if not cand_cfg:
        try:
            cfg_p = Path(base_dir) / "workspace_config.json"
            if cfg_p.exists():
                raw_cfg = _json.loads(cfg_p.read_text(encoding="utf-8"))
                cand_cfg = str(raw_cfg.get("portable_browser_path") or "").strip()
                if cand_cfg.startswith("${FIELDKIT_ROOT}"):
                    rel_b = cand_cfg[len("${FIELDKIT_ROOT}"):].replace("\\", "/").lstrip("/")
                    cand_cfg = str((Path(base_dir) / rel_b).resolve())
        except Exception:
            cand_cfg = ""
    if cand_cfg:
        cp = Path(cand_cfg).expanduser()
        if cp.is_file():
            return str(cp.resolve()), f"Custom Portable Browser ({cp.stem})"

    # 2. User-dropped `FIELDKIT_ROOT/portable_browser/` (Cross-platform: Windows .exe, macOS .app, Linux .AppImage / bin)
    drop_dir = Path(base_dir) / "portable_browser"
    if drop_dir.exists() and drop_dir.is_dir():
        if IS_WINDOWS:
            for ename in ("helium.exe", "chrome.exe", "brave.exe", "thorium.exe", "chromium.exe", "msedge.exe"):
                for hit in drop_dir.rglob(ename):
                    if hit.is_file():
                        return str(hit.resolve()), f"Portable {hit.stem.title()} (FIELDKIT_ROOT/portable_browser)"
        elif IS_MAC:
            for app_dir in sorted(drop_dir.rglob("*.app")):
                macos_dir = app_dir / "Contents" / "MacOS"
                if macos_dir.is_dir():
                    for cand in sorted(macos_dir.iterdir()):
                        if cand.is_file() and os.access(cand, os.X_OK):
                            return str(cand.resolve()), f"Portable {app_dir.stem} (FIELDKIT_ROOT/portable_browser)"
            for ename in ("helium", "chrome", "brave", "chromium", "thorium"):
                for hit in drop_dir.rglob(ename):
                    if hit.is_file():
                        return str(hit.resolve()), f"Portable {hit.stem.title()} (FIELDKIT_ROOT/portable_browser)"
        else:
            # Linux: support executable .AppImage (Helium / Ungoogled Chromium) AND extracted portable tarballs
            for ai in sorted(drop_dir.rglob("*.AppImage")):
                if ai.is_file():
                    return str(ai.resolve()), f"Portable {ai.stem} AppImage (FIELDKIT_ROOT/portable_browser)"
            for ename in ("helium", "chrome", "brave", "chromium", "chromium-browser", "thorium"):
                for hit in drop_dir.rglob(ename):
                    if hit.is_file():
                        return str(hit.resolve()), f"Portable {hit.stem.title()} (FIELDKIT_ROOT/portable_browser)"
    for sub in ("ungoogled_chromium", "chromium"):
        cdir = Path(base_dir) / "stock_vault" / sub
        meta_p = cdir / "current.json"
        if meta_p.exists():
            try:
                meta = _json.loads(meta_p.read_text(encoding="utf-8"))
                exe = Path(meta.get("executable") or "")
                if exe.exists() and exe.is_file():
                    lbl = meta.get("brand") or ("Ungoogled Chromium" if sub == "ungoogled_chromium" else "Portable Chromium")
                    return str(exe), f"{lbl} {meta.get('version', '')}".strip()
            except Exception:
                pass
        if cdir.exists():
            hits = list(cdir.rglob("chrome.exe")) if IS_WINDOWS else [p for p in cdir.rglob("chrome") if p.is_file()]
            for h in hits:
                if h.is_file():
                    return str(h.resolve()), ("Ungoogled Chromium" if sub == "ungoogled_chromium" else "Portable Chromium")
    return None, ""


def download_portable_chromium(
    base_dir: Path,
    log_fn: Optional[Callable[[str], None]] = None,
    progress_cb: Optional[Callable[[int, float], None]] = None,
) -> Dict[str, Any]:
    """
    Downloads the latest open-source portable Ungoogled Chromium ZIP from
    `ungoogled-software/ungoogled-chromium-windows` GitHub Releases (BSD-3-Clause, zero Google telemetry,
    zero Chrome-for-Testing warning banner) into `stock_vault/ungoogled_chromium/`.
    """
    import json as _json
    import urllib.request as _ureq
    import zipfile as _zf
    import stat as _stat

    log = log_fn or (lambda _m: None)
    mach = (platform.machine() or "").lower()
    is_arm = any(k in mach for k in ("arm64", "aarch64"))
    is_64 = (sys.maxsize > 2**32) or any(k in mach for k in ("64", "amd64", "x86_64", "arm64", "aarch64"))
    if not IS_WINDOWS and not os.environ.get("AVS_CHROMIUM_API_URL"):
        return {"ok": False, "error": "Optional Ungoogled Chromium auto-download targets Windows portable ZIPs. On macOS/Linux, use the default Native pywebview Window or Firefox/system browser!"}

    arch_tag = "windows_arm64.zip" if is_arm else ("windows_x64.zip" if is_64 else "windows_x86.zip")
    api_url = os.environ.get("AVS_CHROMIUM_API_URL", os.environ.get("AVS_CFT_API_URL", UNGOOGLED_CHROMIUM_WIN_API)).strip()
    cdir = Path(base_dir).resolve() / "stock_vault" / "ungoogled_chromium"
    cdir.mkdir(parents=True, exist_ok=True)

    try:
        log(f"[UNGOOGLED] Checking latest open-source Ungoogled Chromium ({arch_tag})...")
        req = _ureq.Request(api_url, headers={"User-Agent": "AetherVaultStudio/7.15", "Accept": "application/vnd.github+json"})
        with _ureq.urlopen(req, timeout=20) as resp:
            payload = _json.loads(resp.read().decode("utf-8"))

        ver = str(payload.get("tag_name") or payload.get("name") or "latest").strip()
        dl_url = ""
        for asset in (payload.get("assets") or []):
            aname = str(asset.get("name") or "").lower()
            if aname.endswith(arch_tag) and asset.get("browser_download_url"):
                dl_url = str(asset["browser_download_url"])
                break
        if not dl_url:
            for asset in (payload.get("assets") or []):
                aname = str(asset.get("name") or "").lower()
                if aname.endswith(".zip") and "windows" in aname and asset.get("browser_download_url"):
                    dl_url = str(asset["browser_download_url"])
                    break
        if not dl_url:
            return {"ok": False, "error": f"No portable Ungoogled Chromium ZIP found for '{arch_tag}'."}

        zip_tmp = cdir / f"ungoogled_{ver}.zip"
        log(f"[UNGOOGLED] Downloading Ungoogled Chromium {ver} from GitHub Releases...")
        dreq = _ureq.Request(dl_url, headers={"User-Agent": "AetherVaultStudio/7.15"})
        with _ureq.urlopen(dreq, timeout=240) as r, open(zip_tmp, "wb") as out_f:
            total = int(r.headers.get("Content-Length") or 0)
            done = 0
            last_pct = -1
            while True:
                chunk = r.read(262144)
                if not chunk:
                    break
                out_f.write(chunk)
                done += len(chunk)
                if total > 0:
                    pct = int((done / total) * 100)
                    if progress_cb:
                        progress_cb(pct, done / (1024 * 1024))
                    if pct >= last_pct + 15:
                        last_pct = pct
                        log(f"[UNGOOGLED] Downloading... {pct}% ({done / (1024*1024):.1f} MB)")

        ver_dir = cdir / ver
        if ver_dir.exists():
            shutil.rmtree(ver_dir, ignore_errors=True)
        ver_dir.mkdir(parents=True, exist_ok=True)
        with _zf.ZipFile(zip_tmp, "r") as zf:
            for member in zf.infolist():
                out_m = (ver_dir / member.filename).resolve()
                if ver_dir.resolve() not in out_m.parents and out_m != ver_dir.resolve():
                    continue
                zf.extract(member, ver_dir)
        try:
            zip_tmp.unlink()
        except Exception:
            pass

        cands = list(ver_dir.rglob("chrome.exe")) if IS_WINDOWS else [p for p in ver_dir.rglob("chrome") if p.is_file()]
        exe_found = cands[0].resolve() if cands else None
        if not exe_found or not exe_found.exists():
            return {"ok": False, "error": "Extracted Ungoogled Chromium archive, but could not locate chrome executable."}
        if not IS_WINDOWS:
            try:
                exe_found.chmod(exe_found.stat().st_mode | _stat.S_IXUSR | _stat.S_IXGRP | _stat.S_IXOTH)
            except Exception:
                pass

        (cdir / "current.json").write_text(_json.dumps({
            "brand": "Ungoogled Chromium",
            "version": ver,
            "arch": arch_tag,
            "executable": str(exe_found),
            "source": dl_url,
        }, indent=2), encoding="utf-8")

        for sibling in cdir.iterdir():
            if sibling.is_dir() and sibling.name != ver:
                shutil.rmtree(sibling, ignore_errors=True)

        log(f"[UNGOOGLED OK] Ungoogled Chromium {ver} ready at {exe_found}")
        return {"ok": True, "brand": "Ungoogled Chromium", "version": ver, "executable": str(exe_found)}
    except Exception as e:
        return {"ok": False, "error": f"Ungoogled Chromium download failed: {type(e).__name__}: {e}"}


def detect_chromium_browser(base_dir: Optional[Path] = None) -> Tuple[Optional[str], str]:
    """
    Finds the best standalone Chromium runtime:
      1. Portable official Google Chrome for Testing inside `stock_vault/chromium/` (zero OS browser needed!)
      2. Already-installed system Chromium browser (Brave, Chrome, Edge, Chromium, Vivaldi) if present
    """
    if base_dir is not None:
        p_exe, p_lbl = find_portable_chromium(base_dir)
        if p_exe:
            return p_exe, p_lbl

    candidates: List[Tuple[str, str]] = []
    if IS_WINDOWS:
        pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        lad = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            (os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"), "Google Chrome"),
            (os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"), "Google Chrome"),
            (os.path.join(lad, "Google", "Chrome", "Application", "chrome.exe"), "Google Chrome"),
            (os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"), "Microsoft Edge"),
            (os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"), "Microsoft Edge"),
            (os.path.join(lad, "Chromium", "Application", "chrome.exe"), "Chromium"),
            (os.path.join(lad, "Vivaldi", "Application", "vivaldi.exe"), "Vivaldi"),
            (os.path.join(pf, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"), "Brave"),
            (os.path.join(pf86, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"), "Brave"),
            (os.path.join(lad, "BraveSoftware", "Brave-Browser", "Application", "brave.exe"), "Brave"),
            (os.path.join(lad, "Programs", "Opera", "opera.exe"), "Opera"),
            (os.path.join(lad, "Programs", "Opera GX", "opera.exe"), "Opera GX"),
        ]
        for exe_name, label in (("chrome", "Google Chrome"), ("msedge", "Microsoft Edge"), ("chromium", "Chromium"), ("vivaldi", "Vivaldi"), ("brave", "Brave")):
            found = shutil.which(exe_name)
            if found:
                candidates.append((found, label))
    elif IS_MAC:
        candidates = [
            ("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser", "Brave"),
            ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "Google Chrome"),
            ("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "Microsoft Edge"),
            ("/Applications/Chromium.app/Contents/MacOS/Chromium", "Chromium"),
            ("/Applications/Vivaldi.app/Contents/MacOS/Vivaldi", "Vivaldi"),
        ]
    else:
        for exe_name, label in (
            ("brave-browser", "Brave"), ("brave", "Brave"),
            ("google-chrome", "Google Chrome"), ("google-chrome-stable", "Google Chrome"),
            ("chromium", "Chromium"), ("chromium-browser", "Chromium"),
            ("microsoft-edge", "Microsoft Edge"), ("microsoft-edge-stable", "Microsoft Edge"),
            ("vivaldi", "Vivaldi"),
        ):
            found = shutil.which(exe_name)
            if found:
                candidates.append((found, label))

    for path_s, label in candidates:
        try:
            if path_s and Path(path_s).exists():
                return str(path_s), label
        except Exception:
            continue
    return None, ""


def _seed_quiet_chromium_profile(profile_dir: Path):
    """Pre-seeds First Run sentinel & quiet preferences so Brave/Chrome skip onboarding popups."""
    try:
        profile_dir.mkdir(parents=True, exist_ok=True)
        fr = profile_dir / "First Run"
        if not fr.exists():
            fr.write_text("", encoding="utf-8")
        def_dir = profile_dir / "Default"
        def_dir.mkdir(parents=True, exist_ok=True)
        prefs_p = def_dir / "Preferences"
        if not prefs_p.exists():
            import json as _json
            prefs_p.write_text(_json.dumps({
                "browser": {"has_seen_welcome_page": True, "check_default_browser": False},
                "brave": {"welcome_page_shown": True, "p3a": {"enabled": False}, "today": {"opted_in": False}},
                "distribution": {"skip_first_run_ui": True, "suppress_first_run_bubble": True},
            }), encoding="utf-8")
    except Exception:
        pass


def apply_studio_window_transparency(opacity_pct: int = 100, backdrop: str = "none", title_match: str = "Fieldkit LLM") -> Tuple[bool, str]:
    """
    Applies true OS-level window translucency (SetLayeredWindowAttributes, 65%-100%) and optional
    Windows 11 DWM Titlebar Backdrop (Mica=2 / Acrylic=3) to the standalone Fieldkit LLM desktop window.
    Safe, non-destructive no-op on macOS/Linux.
    """
    pct = max(65, min(100, int(opacity_pct or 100)))
    bd = (backdrop or "none").strip().lower()
    if not IS_WINDOWS or not hasattr(ctypes, "windll"):
        return True, f"Saved window opacity ({pct}%) — native OS window alpha is applied on Windows 10/11 desktop."

    try:
        user32 = ctypes.windll.user32
        dwmapi = getattr(ctypes.windll, "dwmapi", None)
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        LWA_ALPHA = 0x00000002
        DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        DWMWA_SYSTEMBACKDROP_TYPE = 38
        bd_map = {"none": 1, "mica": 2, "acrylic": 3, "tabbed": 4}
        bd_val = bd_map.get(bd, 1)
        alpha_byte = int(round((pct / 100.0) * 255))

        matched_hwnds: List[int] = []
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def _enum_cb(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if title_match.lower() in buf.value.lower():
                    matched_hwnds.append(int(hwnd))
            return True

        user32.EnumWindows(WNDENUMPROC(_enum_cb), 0)
        if not matched_hwnds:
            return False, "No open Fieldkit LLM desktop window found yet (will auto-apply on launch)."

        for hwnd in matched_hwnds:
            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            if pct < 100:
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED)
                user32.SetLayeredWindowAttributes(hwnd, 0, alpha_byte, LWA_ALPHA)
            else:
                if ex_style & WS_EX_LAYERED:
                    user32.SetLayeredWindowAttributes(hwnd, 0, 255, LWA_ALPHA)
                    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style & (~WS_EX_LAYERED))
            if dwmapi is not None:
                try:
                    dark_v = ctypes.c_int(1)
                    dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(dark_v), ctypes.sizeof(dark_v))
                    b_v = ctypes.c_int(bd_val)
                    dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, ctypes.byref(b_v), ctypes.sizeof(b_v))
                except Exception:
                    pass
        return True, f"Applied {pct}% window opacity & '{bd}' DWM backdrop to {len(matched_hwnds)} Fieldkit LLM window(s)!"
    except Exception as e:
        return False, f"Window transparency error: {type(e).__name__}: {e}"


def launch_chromium_app_window(
    url: str,
    profile_dir: Path,
    prefer_app_mode: bool = True,
    base_dir: Optional[Path] = None,
    prefer_portable_only: bool = False,
    client_engine: str = "system_chromium",
    python_exe: Optional[str] = None,
    opacity_pct: int = 100,
    backdrop: str = "none",
) -> Tuple[bool, str]:
    import webbrowser
    target_url = (url or "").strip()
    if not target_url:
        return False, "Missing URL."
    eng = (client_engine or "system_chromium").strip().lower()
    if eng == "portable_chromium":
        eng = "system_chromium"
    if not prefer_app_mode or eng == "default_browser":
        try:
            webbrowser.open(target_url)
            return True, "Opened in default system browser."
        except Exception as e:
            return False, f"Could not launch browser: {e}"

    # 1. Optional Native pywebview Window (if explicitly selected)
    if eng == "native_webview" and base_dir is not None:
        w_ok, w_msg = launch_native_webview_window(
            target_url, base_dir=base_dir, python_exe=python_exe, opacity_pct=opacity_pct, backdrop=backdrop
        )
        if w_ok:
            return True, w_msg

    # 2. Installed Chromium-Based Browser (Chrome / Edge / Chromium / Vivaldi / Brave / Opera) OR Optional Ungoogled Chromium
    exe, label = (None, "")
    if eng == "ungoogled_chromium" or prefer_portable_only:
        if base_dir is not None:
            exe, label = find_portable_chromium(base_dir)
    else:
        exe, label = detect_chromium_browser(base_dir)

    if exe:
        try:
            p_dir = Path(profile_dir).resolve()
            _seed_quiet_chromium_profile(p_dir)
            args = [
                exe,
                f"--app={target_url}",
                f"--user-data-dir={str(p_dir)}",
                "--window-size=1360,860",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-default-apps",
                "--disable-sync",
                "--disable-component-update",
                "--disable-session-crashed-bubble",
                "--disable-features=BraveNews,BraveRewards,BraveWallet,BraveVPN,BraveAIChat",
            ]
            kwargs: Dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if IS_WINDOWS:
                kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            else:
                kwargs["start_new_session"] = True
            subprocess.Popen(args, **kwargs)
            return True, f"Launched standalone App Window via {label}."
        except Exception:
            pass
    try:
        webbrowser.open(target_url)
        return True, "Opened in default system browser."
    except Exception as e:
        return False, f"Could not launch browser: {e}"


def is_pid_running(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        if IS_WINDOWS:
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, timeout=4)
            return str(pid) in (out.stdout or "")
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def list_computer_drives_and_places() -> List[Dict[str, str]]:
    """Cross-platform Computer-Wide Explorer root discovery (Windows drives, macOS /Volumes, Linux/Unix /mnt & /media)."""
    places: List[Dict[str, str]] = []
    seen_paths = set()
    home = Path.home()

    def _add(rid: str, label: str, icon: str, path_obj: Path):
        try:
            if not path_obj.exists() or not path_obj.is_dir():
                return
            res_s = str(path_obj.resolve())
            key = res_s.lower() if IS_WINDOWS else res_s
            if key in seen_paths:
                return
            seen_paths.add(key)
            places.append({"id": rid, "label": label[:42], "icon": icon, "path": res_s})
        except Exception:
            pass

    _add("pc_home", "Home", "🏠", home)
    for rid, lbl, ico, folder in (
        ("pc_desktop", "Desktop", "🖥️", "Desktop"),
        ("pc_downloads", "Downloads", "⬇️", "Downloads"),
        ("pc_pictures", "Pictures", "🖼️", "Pictures"),
        ("pc_videos", "Videos", "🎬", "Movies" if IS_MAC else "Videos"),
        ("pc_music", "Music", "🎵", "Music"),
        ("pc_documents", "Documents", "📁", "Documents"),
    ):
        _add(rid, lbl, ico, home / folder)

    if IS_WINDOWS:
        import string
        for letter in string.ascii_uppercase:
            drv = Path(f"{letter}:\\")
            if drv.exists():
                _add(f"pc_drive_{letter.lower()}", f"Drive ({letter}:)", "💿", drv)
    elif IS_MAC:
        vols = Path("/Volumes")
        if vols.exists():
            for v in sorted(vols.iterdir()):
                if v.is_dir():
                    _add(f"pc_vol_{v.name.lower().replace(' ', '_')[:24]}", v.name, "💿", v)
        _add("pc_root", "Macintosh HD (/)", "💿", Path("/"))
    else:
        for mount_base in (Path("/mnt"), Path("/media"), Path("/run/media")):
            if mount_base.exists() and mount_base.is_dir():
                try:
                    for sub in sorted(mount_base.iterdir())[:12]:
                        if sub.is_dir():
                            _add(f"pc_mnt_{sub.name.lower().replace(' ', '_')[:24]}", f"{mount_base.name}/{sub.name}", "💿", sub)
                except Exception:
                    pass
        _add("pc_root", "Filesystem (/)", "💿", Path("/"))

    return places


_SAFE_PKG_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+@:/-]{0,95}$")


def clipboard_read() -> Tuple[bool, str]:
    """Cross-platform clipboard read (Windows PowerShell, macOS pbpaste, Linux wl-paste/xclip/xsel)."""
    if IS_WINDOWS:
        res = run_hidden_shell("Get-Clipboard", timeout=6.0, shell="powershell")
        return bool(res.get("ok")), str(res.get("output") or "")
    candidates = [["pbpaste"]] if IS_MAC else [["wl-paste", "-n"], ["xclip", "-o", "-selection", "clipboard"], ["xsel", "--clipboard", "--output"]]
    for argv in candidates:
        if shutil.which(argv[0]):
            try:
                p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
                if p.returncode == 0:
                    return True, p.stdout
            except Exception:
                continue
    return False, "No clipboard utility found (install wl-clipboard or xclip on Linux)."


def clipboard_write(text: str) -> Tuple[bool, str]:
    """Cross-platform clipboard write (Windows PowerShell, macOS pbcopy, Linux wl-copy/xclip/xsel)."""
    val = str(text or "")
    if IS_WINDOWS:
        try:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            p = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", "$input | Set-Clipboard"],
                input=val, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=6,
                startupinfo=si, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            )
            return p.returncode == 0, "Copied text to Windows clipboard!" if p.returncode == 0 else (p.stderr or p.stdout or "Clipboard error")
        except Exception as exc:
            return False, str(exc)
    candidates = [["pbcopy"]] if IS_MAC else [["wl-copy"], ["xclip", "-i", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for argv in candidates:
        if shutil.which(argv[0]):
            try:
                p = subprocess.run(argv, input=val, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
                if p.returncode == 0:
                    return True, f"Copied text to clipboard via {argv[0]}!"
            except Exception:
                continue
    return False, "No clipboard utility found (install wl-clipboard or xclip on Linux)."


def send_desktop_notification(title: str = "Fieldkit LLM", message: str = "") -> Tuple[bool, str]:
    """Cross-platform desktop toast notification (Windows Toast, macOS osascript, Linux notify-send)."""
    t_clean = str(title or "Fieldkit LLM").replace('"', "").replace("'", "")[:64]
    m_clean = str(message or "Ping from Fieldkit LLM!").replace('"', "").replace("'", "")[:200]
    try:
        if IS_WINDOWS:
            ps = (
                "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
                "$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
                f"$t.GetElementsByTagName('text')[0].AppendChild($t.CreateTextNode('{t_clean}')) | Out-Null;"
                f"$t.GetElementsByTagName('text')[1].AppendChild($t.CreateTextNode('{m_clean}')) | Out-Null;"
                "$n = [Windows.UI.Notifications.ToastNotification]::new($t);"
                "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Fieldkit LLM').Show($n);"
            )
            run_hidden_shell(ps, timeout=6.0, shell="powershell")
            return True, f"Sent Windows notification: '{t_clean} — {m_clean}'"
        if IS_MAC and shutil.which("osascript"):
            subprocess.Popen(["osascript", "-e", f'display notification "{m_clean}" with title "{t_clean}"'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Sent macOS notification: '{t_clean} — {m_clean}'"
        if shutil.which("notify-send"):
            subprocess.Popen(["notify-send", t_clean, m_clean], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True, f"Sent Linux notification: '{t_clean} — {m_clean}'"
    except Exception:
        pass
    return True, f"[NOTIFY] {t_clean}: {m_clean}"


def launch_unix_app(app_query: str) -> Tuple[bool, str]:
    """Cross-platform macOS & Linux desktop application launcher."""
    raw = str(app_query or "").strip().strip("'\"")
    if not raw:
        return False, "Missing application name."
    p_dir = Path(raw).expanduser()
    if p_dir.exists():
        return open_path_or_uri(str(p_dir))
    if IS_MAC:
        proc = subprocess.run(["open", "-a", raw], capture_output=True, text=True, timeout=6)
        if proc.returncode == 0:
            return True, f"Launched macOS app '{raw}'."
    bin_p = shutil.which(raw) or shutil.which(raw.lower())
    if bin_p:
        subprocess.Popen([bin_p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, f"Launched '{bin_p}'."
    if shutil.which("gtk-launch"):
        p_g = subprocess.run(["gtk-launch", raw.lower()], capture_output=True, text=True, timeout=5)
        if p_g.returncode == 0:
            return True, f"Launched desktop entry '{raw}'."
    return False, f"Could not find application '{raw}' on {platform.system()}."


def detect_package_managers() -> List[str]:
    """Detects installed OS package managers cleanly in priority order."""
    if IS_WINDOWS:
        order = ("winget", "choco", "scoop")
    elif IS_MAC:
        order = ("brew", "port")
    else:
        order = ("flatpak", "apt-get", "dnf", "pacman", "zypper", "apk", "yay", "paru", "brew", "snap")
    return [pm for pm in order if shutil.which(pm)]


def _validate_pkg_token(raw: str) -> Optional[str]:
    tok = str(raw or "").strip()
    if not tok or not _SAFE_PKG_NAME_RE.fullmatch(tok) or tok.startswith("-"):
        return None
    return tok


def search_system_app(query: str, manager: str = "auto") -> Dict[str, object]:
    """Searches the native OS package manager (winget/choco/scoop/brew/flatpak/apt/dnf/pacman) safely."""
    q = _validate_pkg_token(query)
    if not q:
        return {"ok": False, "error": "Provide a valid package/app name (letters, digits, '.', '-', '_', '/', '+')."}
    avail = detect_package_managers()
    mgr = str(manager or "auto").strip().lower()
    chosen = (mgr if mgr in avail else (avail[0] if avail else ""))
    if not chosen:
        return {"ok": False, "available_managers": avail, "error": f"No supported package manager found on {platform.system()}."}
    cmd_map = {
        "winget": ["winget", "search", "--name", q, "--accept-source-agreements"],
        "choco": ["choco", "search", q],
        "scoop": ["scoop", "search", q],
        "brew": ["brew", "search", q],
        "flatpak": ["flatpak", "search", q],
        "apt-get": ["apt-cache", "search", q],
        "dnf": ["dnf", "search", q],
        "pacman": ["pacman", "-Ss", q],
        "zypper": ["zypper", "search", q],
        "apk": ["apk", "search", q],
        "yay": ["yay", "-Ss", q],
        "paru": ["paru", "-Ss", q],
        "port": ["port", "search", q],
        "snap": ["snap", "find", q],
    }
    argv = cmd_map.get(chosen)
    if not argv or not shutil.which(argv[0]):
        return {"ok": False, "manager": chosen, "error": f"Search tool for '{chosen}' is unavailable."}
    try:
        kwargs: Dict[str, object] = {"capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace", "timeout": 25}
        if IS_WINDOWS:
            si = subprocess.STARTUPINFO(); si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            kwargs["startupinfo"] = si
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        p = subprocess.run(argv, **kwargs)
        out = (p.stdout or p.stderr or "").strip()
        return {"ok": p.returncode == 0, "manager": chosen, "query": q, "command": " ".join(argv), "output": out[:3000]}
    except Exception as exc:
        return {"ok": False, "manager": chosen, "error": f"{type(exc).__name__}: {exc}"}


def install_system_app(
    package: str,
    manager: str = "auto",
    *,
    dry_run: bool = False,
    elevate: bool = False,
    timeout: float = 180.0,
) -> Dict[str, object]:
    """
    Cross-platform OS app installer (winget/choco/scoop on Windows; brew/port on macOS;
    flatpak/apt-get/dnf/pacman/zypper/apk/yay/paru/snap on Linux).
    Supports clean elevation (passwordless sudo -n, desktop pkexec/osascript, or Windows UAC RunAs)
    without ever hanging on a hidden password prompt.
    """
    pkg = _validate_pkg_token(package)
    if not pkg:
        return {"ok": False, "error": "Invalid package identifier (only letters, digits, '.', '-', '_', '/', '+' allowed)."}
    avail = detect_package_managers()
    mgr = str(manager or "auto").strip().lower()
    if mgr == "apt":
        mgr = "apt-get"
    chosen = (mgr if mgr in avail else (avail[0] if avail else ""))
    if not chosen:
        return {"ok": False, "available_managers": avail, "error": f"No supported package manager found on {platform.system()}."}
    cmd_map = {
        "winget": ["winget", "install", "--id", pkg, "-e", "--accept-package-agreements", "--accept-source-agreements"],
        "choco": ["choco", "install", pkg, "-y"],
        "scoop": ["scoop", "install", pkg],
        "brew": ["brew", "install", pkg],
        "port": ["port", "install", pkg],
        "flatpak": ["flatpak", "install", "-y", "--user", pkg],
        "apt-get": ["apt-get", "install", "-y", pkg],
        "dnf": ["dnf", "install", "-y", pkg],
        "pacman": ["pacman", "-S", "--noconfirm", pkg],
        "zypper": ["zypper", "--non-interactive", "install", pkg],
        "apk": ["apk", "add", pkg],
        "yay": ["yay", "-S", "--noconfirm", pkg],
        "paru": ["paru", "-S", "--noconfirm", pkg],
        "snap": ["snap", "install", pkg],
    }
    argv = cmd_map.get(chosen)
    if not argv:
        return {"ok": False, "manager": chosen, "error": f"Unsupported package manager '{chosen}'."}
    cmd_str = " ".join(argv)
    needs_root_unix = (not IS_WINDOWS) and (chosen in ("apt-get", "dnf", "pacman", "zypper", "apk", "snap", "port")) and (not is_process_elevated())
    needs_uac_win = IS_WINDOWS and (bool(elevate) or chosen == "choco") and (not is_process_elevated())
    if dry_run:
        display_cmd = (f"sudo {cmd_str}" if needs_root_unix else cmd_str)
        return {
            "ok": True, "dry_run": True, "manager": chosen, "package": pkg,
            "command": display_cmd, "needs_elevation": bool(needs_root_unix or needs_uac_win),
            "output": f"[DRY RUN] Would run: {display_cmd}",
        }
    if needs_root_unix:
        if can_passwordless_sudo() or bool(elevate):
            res_el = _run_elevated_unix(cmd_str, argv, "sh", max(10.0, min(300.0, float(timeout or 180.0))), None)
            res_el.update({"manager": chosen, "package": pkg, "command": f"sudo {cmd_str}"})
            if not res_el.get("ok") and not res_el.get("error"):
                res_el["error"] = str(res_el.get("output") or f"Elevated install via '{chosen}' failed.")
            return res_el
        return {
            "ok": False,
            "needs_elevation": True,
            "manager": chosen,
            "package": pkg,
            "command": f"sudo {cmd_str}",
            "error": f"'{chosen}' requires root privileges. Pass elevate=True (uses sudo -n / pkexec / osascript) or run: sudo {cmd_str}",
        }
    if needs_uac_win:
        res_uac = _run_elevated_windows(cmd_str, "powershell", max(10.0, min(300.0, float(timeout or 180.0))), None)
        res_uac.update({"manager": chosen, "package": pkg, "command": cmd_str})
        if not res_uac.get("ok") and not res_uac.get("error"):
            res_uac["error"] = str(res_uac.get("output") or f"Elevated Windows install via '{chosen}' failed.")
        return res_uac
    try:
        kwargs: Dict[str, object] = {"stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "text": True, "encoding": "utf-8", "errors": "replace", "timeout": max(10.0, min(300.0, float(timeout or 180.0)))}
        if IS_WINDOWS:
            si = subprocess.STARTUPINFO(); si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            kwargs["startupinfo"] = si
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        p = subprocess.run(argv, **kwargs)
        out = (p.stdout or "").strip()
        return {"ok": p.returncode == 0, "exit_code": int(p.returncode), "manager": chosen, "package": pkg, "command": cmd_str, "output": out[:3500]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "manager": chosen, "package": pkg, "command": cmd_str, "error": f"Install timed out after {timeout:.0f}s."}
    except Exception as exc:
        return {"ok": False, "manager": chosen, "package": pkg, "command": cmd_str, "error": f"{type(exc).__name__}: {exc}"}


# Native 4-Mode OSWorld Control Architecture & Privacy Capture Exclusions (v12.0.0 Relay blueprint)
OSWORLD_MODES: Tuple[str, ...] = ("dry_run", "guide", "background", "drive")
DEFAULT_CAPTURE_EXCLUSIONS: Tuple[str, ...] = (
    "1password", "bitwarden", "keepass", "keepassxc", "dashlane", "lastpass",
    "proton pass", "strongbox", "keychain access", "credential manager",
    "metamask", "phantom", "exodus", "ledger live", "trezor",
    "online banking", "bank", "incognito", "inprivate",
)


def is_window_capture_excluded(window_title: str, custom_exclusions: Optional[List[str]] = None) -> bool:
    """Returns True if a window title matches sensitive password-manager, Strongbox, or banking exclusions."""
    low = str(window_title or "").strip().lower()
    if not low:
        return False
    checks = list(DEFAULT_CAPTURE_EXCLUSIONS) + [str(x).strip().lower() for x in (custom_exclusions or []) if str(x).strip()]
    return any(tok in low for tok in checks)
