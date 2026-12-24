"""
fieldkit/desktop_client.py — Native pywebview Standalone Desktop Client for Fieldkit LLM (v7.15 Lamppost).
Uses the OS's built-in modern WebView (Windows WebView2, macOS WebKit, Linux GTK/WebKit) via `pywebview`
(BSD-3-Clause, ~0.2 MB) — zero 160 MB Chromium download, zero Chrome-for-Testing warning banners,
persistent localStorage/cookies, and native Windows OS translucency + DWM Mica/Acrylic backdrops!
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def run_native_window(
    url: str,
    title: str = "Fieldkit LLM",
    width: int = 1360,
    height: int = 860,
    opacity_pct: int = 100,
    backdrop: str = "none",
    storage_dir: str = "",
) -> int:
    try:
        import webview  # type: ignore
    except ImportError:
        return 42  # Signal to launcher: pywebview not installed yet

    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

    s_dir = Path(storage_dir) if storage_dir else (ROOT_DIR / "stock_vault" / "webview_storage")
    try:
        s_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    window = webview.create_window(
        title=title,
        url=url,
        width=max(900, int(width)),
        height=max(600, int(height)),
        min_size=(860, 560),
        resizable=True,
        background_color="#0d0e12",
        text_select=True,
    )

    def _on_started():
        # Apply saved Windows OS translucency + DWM titlebar backdrop cleanly (keeps mouse clicks 100% active!)
        if os.name == "nt" and (int(opacity_pct) < 100 or (backdrop or "none") != "none"):
            try:
                from fieldkit import platform_bridge as _pb
                for _ in range(12):
                    time.sleep(0.35)
                    ok, _ = _pb.apply_studio_window_transparency(int(opacity_pct), str(backdrop or "none"), title_match=title)
                    if ok:
                        break
            except Exception:
                pass

    start_kwargs = {
        "private_mode": False,
        "storage_path": str(s_dir),
    }
    try:
        webview.start(_on_started, **start_kwargs)
    except TypeError:
        # Older pywebview fallback without storage_path kwarg
        webview.start(_on_started)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Fieldkit LLM Native Desktop Client")
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--title", default="Fieldkit LLM")
    ap.add_argument("--width", type=int, default=1360)
    ap.add_argument("--height", type=int, default=860)
    ap.add_argument("--opacity", type=int, default=100)
    ap.add_argument("--backdrop", default="none")
    ap.add_argument("--storage", default="")
    args = ap.parse_args()
    return run_native_window(
        url=args.url,
        title=args.title,
        width=args.width,
        height=args.height,
        opacity_pct=args.opacity,
        backdrop=args.backdrop,
        storage_dir=args.storage,
    )


if __name__ == "__main__":
    raise SystemExit(main())
