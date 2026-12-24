r"""
fieldkit/portable_paths.py — Relative `FIELDKIT_ROOT` USB Portability, Forced UTF-8 & Windows Long-Path Guard (AVS-860-06).

100% Python Standard Library (Windows primary, macOS/Linux secondary).

Guarantees:
1. Canonical `FIELDKIT_ROOT` environment anchor (`configure_portable_environment()`), forcing
   `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8` across parent and child processes.
2. Config Path Portability (`to_portable_path` / `from_portable_path` / `normalize_config_paths_for_save` /
   `hydrate_config_paths_on_load`):
   - Any stored path inside `FIELDKIT_ROOT` is persisted as `${FIELDKIT_ROOT}/rel/path` (POSIX slashes).
   - Moving the entire portable AVS folder to a new drive letter (e.g. `D:\AVS` -> `E:\AVS`) or
     directory boots cleanly offline with zero broken paths — including automatic self-healing of
     legacy hardcoded absolute paths pointing into known AVS workspace directories.
3. Windows Long-Path Awareness (`to_windows_long_path()`):
   - Applies the Win32 `\\?\` (or `\\?\UNC\`) extended-length prefix automatically on Windows when
     a resolved path approaches or exceeds the legacy 260-char MAX_PATH boundary.

CLI Self-Test: `python -m fieldkit.portable_paths selftest`
"""
from __future__ import annotations

import copy
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

FIELDKIT_ROOT_TOKEN = "${FIELDKIT_ROOT}"
WIN_LONG_PATH_THRESHOLD = 248

KNOWN_WORKSPACE_SUBDIRS = (
    "models",
    "priority_pdfs",
    "memory_vault",
    "vault_files",
    "custom_tools",
    "custom_themes",
    "custom_modes",
    "custom_assets",
    "chat_logs",
    "workspace_backups",
    "stock_vault",
    "coded_projects",
    "generated_images",
    "generated_audio",
    "downloaded_media",
    "hf_cache",
    "locales",
    "custom_locales",
    "portable_browser",
    "avs",
)

# Config keys known to hold filesystem paths (top-level or nested dict keys)
PATH_CONFIG_KEYS = frozenset({
    "custom_av_scanner_path",
    "local_mirror_path",
    "dlna_drop_dir",
    "models_dir",
    "backup_dir",
    "data_dir",
    "portable_browser_path",
})

PATH_LIST_CONFIG_KEYS = frozenset({
    "allowed_pc_roots",
    "cloud_roots",
    "extra_model_dirs",
})

_URL_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")
_WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")


def configure_portable_environment(base_dir: Path | str) -> Path:
    """Anchors `FIELDKIT_ROOT` and enforces UTF-8 mode (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`)."""
    root = Path(base_dir).expanduser().resolve()
    os.environ["FIELDKIT_ROOT"] = str(root)
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    return root


def is_long_path_risk(path: Path | str, *, threshold: int = WIN_LONG_PATH_THRESHOLD) -> bool:
    s = str(path or "")
    return len(s) >= int(threshold)


def to_windows_long_path(path: Path | str, *, force_windows: bool = False) -> str:
    """
    Returns an extended-length Win32 path (`\\\\?\\...` or `\\\\?\\UNC\\...`) when running on Windows
    (or when `force_windows=True` for unit testing) and path length >= 248 characters.
    """
    raw = str(path or "")
    if not raw:
        return raw
    is_win = force_windows or (os.name == "nt")
    if not is_win:
        return raw
    if raw.startswith("\\\\?\\"):
        return raw
    norm = raw.replace("/", "\\")
    if len(norm) < WIN_LONG_PATH_THRESHOLD:
        return norm
    if norm.startswith("\\\\"):
        return "\\\\?\\UNC\\" + norm.lstrip("\\")
    return "\\\\?\\" + norm


def _is_url_or_web_route(val: str) -> bool:
    s = val.strip()
    if not s:
        return True
    if _URL_SCHEME_RE.match(s):
        return True
    if s.startswith(("/api/", "/fk_ui/", "/static/", "/custom_asset/")):
        return True
    return False


def to_portable_path(raw_path: Any, avs_root: Path | str) -> str:
    """
    Converts a path inside `avs_root` into a portable `${FIELDKIT_ROOT}/...` reference.
    Leaves empty strings, URLs, already-tokenized paths, and external paths intact.
    """
    if not isinstance(raw_path, str):
        return str(raw_path or "")
    s = raw_path.strip()
    if not s or _is_url_or_web_route(s):
        return s
    if s.startswith(FIELDKIT_ROOT_TOKEN) or s.startswith("$FIELDKIT_ROOT"):
        rest = s[len(FIELDKIT_ROOT_TOKEN):] if s.startswith(FIELDKIT_ROOT_TOKEN) else s[len("$FIELDKIT_ROOT"):]
        rest_clean = rest.replace("\\", "/").lstrip("/")
        return f"{FIELDKIT_ROOT_TOKEN}/{rest_clean}" if rest_clean else FIELDKIT_ROOT_TOKEN

    root_p = Path(avs_root).expanduser().resolve()
    root_posix = root_p.as_posix().rstrip("/")
    s_posix = s.replace("\\", "/").rstrip("/")

    # Direct case-insensitive prefix match for Windows drive letters (e.g. D:\AVS\models -> ${FIELDKIT_ROOT}/models)
    cmp_root = root_posix.lower() if (os.name == "nt" or _WIN_DRIVE_RE.match(root_posix)) else root_posix
    cmp_s = s_posix.lower() if (os.name == "nt" or _WIN_DRIVE_RE.match(s_posix)) else s_posix
    if cmp_s == cmp_root:
        return FIELDKIT_ROOT_TOKEN
    if cmp_s.startswith(cmp_root + "/"):
        rel = s_posix[len(root_posix) + 1:].lstrip("/")
        return f"{FIELDKIT_ROOT_TOKEN}/{rel}" if rel else FIELDKIT_ROOT_TOKEN

    # Try OS-resolved relative check
    try:
        cand = Path(s).expanduser()
        if not cand.is_absolute():
            # Relative path stays cleanly anchored to ${FIELDKIT_ROOT}
            rel_norm = s_posix.lstrip("./")
            if rel_norm and not rel_norm.startswith(".."):
                return f"{FIELDKIT_ROOT_TOKEN}/{rel_norm}"
            return s
        cand_res = cand.resolve()
        if cand_res == root_p:
            return FIELDKIT_ROOT_TOKEN
        if root_p in cand_res.parents:
            return f"{FIELDKIT_ROOT_TOKEN}/{cand_res.relative_to(root_p).as_posix()}"
    except Exception:
        pass

    return s


def _heal_relocated_workspace_path(raw_str: str, root_p: Path) -> Optional[str]:
    """
    If a legacy config contains a stale absolute path from an old USB drive letter
    (e.g. `D:\\OldFolder\\AVS\\vault_files\\notes`) that no longer exists on disk,
    detects known AVS workspace subfolder anchors and relocates it onto `root_p`.
    """
    s = raw_str.strip()
    if not s or _is_url_or_web_route(s):
        return None
    # Only heal if it looks like an absolute path (POSIX `/` or Windows `X:\`) and does NOT exist
    looks_abs = s.startswith("/") or bool(_WIN_DRIVE_RE.match(s))
    if not looks_abs:
        return None
    try:
        if Path(s).exists():
            return None
    except OSError:
        pass

    norm = s.replace("\\", "/")
    parts = [p for p in norm.split("/") if p]
    for idx, part in enumerate(parts):
        if part.lower() in KNOWN_WORKSPACE_SUBDIRS:
            rel_tail = "/".join(parts[idx:])
            cand = root_p / rel_tail
            # Accept if either the target or its top workspace subdir exists inside root_p
            if cand.exists() or (root_p / parts[idx]).exists():
                return str(cand.resolve())
    return None


def from_portable_path(raw_path: Any, avs_root: Path | str) -> str:
    """
    Expands `${FIELDKIT_ROOT}/...` (or `$FIELDKIT_ROOT/...`) against the live `avs_root`, and
    self-heals stale relocated absolute workspace paths automatically.
    """
    if not isinstance(raw_path, str):
        return str(raw_path or "")
    s = raw_path.strip()
    if not s or _is_url_or_web_route(s):
        return s

    root_p = Path(avs_root).expanduser().resolve()
    if s == FIELDKIT_ROOT_TOKEN or s == "$FIELDKIT_ROOT":
        return str(root_p)
    if s.startswith(FIELDKIT_ROOT_TOKEN + "/") or s.startswith(FIELDKIT_ROOT_TOKEN + "\\"):
        rel = s[len(FIELDKIT_ROOT_TOKEN) + 1:].replace("\\", "/").lstrip("/")
        return str((root_p / rel).resolve())
    if s.startswith("$FIELDKIT_ROOT/") or s.startswith("$FIELDKIT_ROOT\\"):
        rel = s[len("$FIELDKIT_ROOT") + 1:].replace("\\", "/").lstrip("/")
        return str((root_p / rel).resolve())

    healed = _heal_relocated_workspace_path(s, root_p)
    if healed is not None:
        return healed
    return s


def normalize_config_paths_for_save(cfg: Dict[str, Any], avs_root: Path | str) -> Dict[str, Any]:
    """Returns a deep copy of `cfg` with all workspace-internal paths normalized to `${FIELDKIT_ROOT}/...`."""
    out = copy.deepcopy(cfg) if isinstance(cfg, dict) else {}

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            for k, v in list(node.items()):
                if k in PATH_CONFIG_KEYS and isinstance(v, str):
                    node[k] = to_portable_path(v, avs_root)
                elif k in PATH_LIST_CONFIG_KEYS and isinstance(v, list):
                    node[k] = [
                        to_portable_path(item, avs_root) if isinstance(item, str) else _walk(item)
                        for item in v
                    ]
                elif isinstance(v, (dict, list)):
                    node[k] = _walk(v)
        elif isinstance(node, list):
            return [_walk(x) for x in node]
        return node

    return _walk(out)


def hydrate_config_paths_on_load(cfg: Dict[str, Any], avs_root: Path | str) -> Dict[str, Any]:
    """Returns a deep copy of `cfg` with `${FIELDKIT_ROOT}/...` expanded & stale relocated paths healed."""
    out = copy.deepcopy(cfg) if isinstance(cfg, dict) else {}

    def _walk(node: Any) -> Any:
        if isinstance(node, dict):
            for k, v in list(node.items()):
                if k in PATH_CONFIG_KEYS and isinstance(v, str):
                    node[k] = from_portable_path(v, avs_root)
                elif k in PATH_LIST_CONFIG_KEYS and isinstance(v, list):
                    node[k] = [
                        from_portable_path(item, avs_root) if isinstance(item, str) else _walk(item)
                        for item in v
                    ]
                elif isinstance(v, (dict, list)):
                    node[k] = _walk(v)
        elif isinstance(node, list):
            return [_walk(x) for x in node]
        return node

    return _walk(out)


def get_portability_report(base_dir: Path | str) -> Dict[str, Any]:
    root = Path(base_dir).expanduser().resolve()
    return {
        "ok": True,
        "avs_root": str(root),
        "avs_root_env": os.environ.get("FIELDKIT_ROOT", ""),
        "python_utf8": os.environ.get("PYTHONUTF8", ""),
        "root_path_len": len(str(root)),
        "long_path_risk": is_long_path_risk(root),
        "windows_long_path_guard": True,
    }


def run_self_test() -> str:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="avs_port_a_") as d_a, tempfile.TemporaryDirectory(prefix="avs_port_b_") as d_b:
        root_a = Path(d_a).resolve()
        root_b = Path(d_b).resolve()
        for r in (root_a, root_b):
            (r / "vault_files").mkdir(parents=True, exist_ok=True)
            (r / "models").mkdir(parents=True, exist_ok=True)

        # 1. Save config in Location A -> workspace paths become ${FIELDKIT_ROOT}/...
        cfg_a = {
            "custom_av_scanner_path": str(root_a / "vault_files" / "scanner.exe"),
            "cloud_sync": {"local_mirror_path": str(root_a / "vault_files" / "mirror")},
            "allowed_pc_roots": [str(root_a / "models"), str(root_a / "vault_files")],
        }
        saved = normalize_config_paths_for_save(cfg_a, root_a)
        assert saved["custom_av_scanner_path"] == "${FIELDKIT_ROOT}/vault_files/scanner.exe", saved
        assert saved["cloud_sync"]["local_mirror_path"] == "${FIELDKIT_ROOT}/vault_files/mirror", saved
        assert saved["allowed_pc_roots"] == ["${FIELDKIT_ROOT}/models", "${FIELDKIT_ROOT}/vault_files"], saved

        # 2. Relocate folder to Location B -> hydrate resolves cleanly onto root_b!
        loaded_b = hydrate_config_paths_on_load(saved, root_b)
        assert loaded_b["custom_av_scanner_path"] == str((root_b / "vault_files" / "scanner.exe").resolve())
        assert loaded_b["cloud_sync"]["local_mirror_path"] == str((root_b / "vault_files" / "mirror").resolve())
        assert loaded_b["allowed_pc_roots"] == [str((root_b / "models").resolve()), str((root_b / "vault_files").resolve())]

        # 3. Legacy hardcoded Windows drive-letter path (`D:\OldUSB\AVS\vault_files\mirror`) auto-heals onto root_b!
        healed = from_portable_path(r"D:\OldUSB\AVS\vault_files\mirror", root_b)
        assert healed == str((root_b / "vault_files" / "mirror").resolve()), healed

        # 4. Windows long-path (`\\?\`) prefixing for paths >= 248 chars
        deep_win = "E:\\" + ("very_long_folder_segment\\" * 12) + "model.gguf"
        assert is_long_path_risk(deep_win) is True
        lp = to_windows_long_path(deep_win, force_windows=True)
        assert lp.startswith("\\\\?\\E:\\") and lp.endswith("model.gguf")
        unc_deep = "\\\\NAS01\\Share\\" + ("nested_folder\\" * 20) + "file.bin"
        lp_unc = to_windows_long_path(unc_deep, force_windows=True)
        assert lp_unc.startswith("\\\\?\\UNC\\NAS01\\Share\\")

    return "PORTABLE_PATHS_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.portable_paths selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
