#!/usr/bin/env bash
# Fieldkit LLM - Evergreen Cross-Platform Bootstrapper (macOS / Linux)
set -u
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR" || exit 1
export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
export AVS_ROOT="$ROOT_DIR"

find_python() {
    if [ -x "$ROOT_DIR/.venv/bin/python" ] && "$ROOT_DIR/.venv/bin/python" -c "import sys; assert sys.version_info >= (3, 10)" >/dev/null 2>&1; then
        PY_CMD="$ROOT_DIR/.venv/bin/python"
        return 0
    fi
    for cand in python3.13 python3.12 python3.11 python3.10 python3 python; do
        if command -v "$cand" >/dev/null 2>&1; then
            if "$cand" -c "import sys; assert sys.version_info >= (3, 10)" >/dev/null 2>&1; then
                PY_CMD="$(command -v "$cand")"
                return 0
            fi
        fi
    done
    return 1
}

has_gui() {
    for arg in "$@"; do
        case "$arg" in
            --cli|--headless|--boot-check-only|--help|-h|--version|--verify) return 1 ;;
        esac
    done
    if [ "$(uname -s)" = "Darwin" ]; then
        return 0
    fi
    [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]
}

detect_install_cmd() {
    if command -v brew >/dev/null 2>&1; then
        echo "brew install python@3.11 python-tk@3.11"
    elif command -v apt-get >/dev/null 2>&1; then
        echo "sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip python3-tk"
    elif command -v dnf >/dev/null 2>&1; then
        echo "sudo dnf install -y python3 python3-pip python3-tkinter"
    elif command -v pacman >/dev/null 2>&1; then
        echo "sudo pacman -Sy --noconfirm python python-pip tk"
    elif command -v zypper >/dev/null 2>&1; then
        echo "sudo zypper install -y python3 python3-pip python3-tk"
    else
        echo ""
    fi
}

install_python_gui() {
    local cmd="$1"
    local no_sudo_cmd="${cmd//sudo /}"
    if [ "$(uname -s)" = "Darwin" ] && command -v osascript >/dev/null 2>&1; then
        osascript -e 'display dialog "Python 3.10+ is required to run Fieldkit LLM.

Install Python 3.11 automatically now?" with title "Fieldkit LLM Setup" buttons {"Cancel", "Install Python"} default button "Install Python"' >/dev/null 2>&1 || return 1
        osascript -e 'display notification "Installing Python 3.11 - Fieldkit LLM will launch automatically when finished." with title "Fieldkit LLM"' >/dev/null 2>&1 || true
        sh -c "$cmd"
        return $?
    elif command -v zenity >/dev/null 2>&1; then
        zenity --question --title="Fieldkit LLM Setup" --width=420 --text="Python 3.10+ was not found.

Install Python 3 + Tk automatically now?" || return 1
        (
            echo "# Installing Python 3.10+ and GUI runtime..."
            if command -v pkexec >/dev/null 2>&1 && [[ "$cmd" == sudo\ * ]]; then
                pkexec sh -c "$no_sudo_cmd"
            else
                sh -c "$cmd"
            fi
        ) | zenity --progress --pulsate --auto-close --no-cancel --width=420 --title="Fieldkit LLM - Installing Python" --text="Setting up Python environment..."
        return "${PIPESTATUS[0]}"
    elif command -v kdialog >/dev/null 2>&1; then
        kdialog --yesno "Python 3.10+ was not found.

Install Python 3 + Tk automatically now?" --title "Fieldkit LLM Setup" || return 1
        local dbus_ref
        dbus_ref="$(kdialog --progressbar "Installing Python 3.10+ for Fieldkit LLM..." 0 --title "Fieldkit LLM Setup" 2>/dev/null || true)"
        if command -v pkexec >/dev/null 2>&1 && [[ "$cmd" == sudo\ * ]]; then
            pkexec sh -c "$no_sudo_cmd"
        else
            sh -c "$cmd"
        fi
        local rc=$?
        if [ -n "$dbus_ref" ]; then
            read -r -a _dbus_parts <<< "$dbus_ref"
            qdbus "${_dbus_parts[@]}" close >/dev/null 2>&1 || true
        fi
        return $rc
    fi
    return 2
}

PY_CMD=""
if ! find_python; then
    echo "======================================================================="
    echo " [FIELDKIT LLM BOOTSTRAPPER] Python 3.10+ was not found."
    echo "======================================================================="
    INSTALL_CMD="$(detect_install_cmd)"
    if [ -n "$INSTALL_CMD" ]; then
        GUI_RC=2
        if has_gui "$@"; then
            install_python_gui "$INSTALL_CMD"
            GUI_RC=$?
        fi
        if [ "$GUI_RC" -eq 0 ]; then
            find_python
        elif [ "$GUI_RC" -eq 2 ] && [ -t 0 ]; then
            printf "Install Python now via '%s'? (y/N): " "$INSTALL_CMD"
            read -r ans
            if [ "$ans" = "y" ] || [ "$ans" = "Y" ]; then
                sh -c "$INSTALL_CMD"
                find_python
            fi
        elif [ "$GUI_RC" -eq 2 ]; then
            echo "[HINT] Install Python 3.10+ using: $INSTALL_CMD"
        fi
    fi

    if [ -z "$PY_CMD" ]; then
        echo "[ERROR] Python 3.10+ is required. Please install it and re-run ./Launch.sh"
        exit 1
    fi
fi

if [ ! -f "$ROOT_DIR/manager.py" ]; then
    echo "======================================================================="
    echo " [FIELDKIT LLM] manager.py not found in this folder."
    echo " Downloading latest full Fieldkit LLM release from GitHub..."
    echo "======================================================================="
    "$PY_CMD" - "$ROOT_DIR" <<'PYEOF'
import io, os, pathlib, sys, urllib.request, zipfile

root = pathlib.Path(sys.argv[1]).resolve()
repo = os.environ.get("AVS_GITHUB_REPO", "EnZeeeRu/fieldkit-llm").strip().strip("/")
urls = [
    f"https://api.github.com/repos/{repo}/zipball/main",
    f"https://codeload.github.com/{repo}/zip/refs/heads/main",
]
raw = b""
for u in urls:
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "FieldkitLLMBootstrapper/1.0"})
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read()
        if raw:
            break
    except Exception as exc:
        print(f"[BOOTSTRAP WARN] {u}: {exc}")
if not raw:
    print("[BOOTSTRAP ERROR] Could not download release archive from GitHub.")
    sys.exit(1)

keep_user = {"memory_core.db", "workspace_config.json", "api_keys_vault.json", "user_profile_card.json", "error_audit.log", "strongbox.vault"}
preserve_existing_prefixes = ("custom_tools/", "custom_themes/", "custom_modes/", "custom_locales/", "custom_ui/", "custom_wiki/", "tag_lists/", "presets/")
count = 0
with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
    for info in zf.infolist():
        if info.is_dir():
            continue
        parts = info.filename.replace("\\", "/").split("/", 1)
        if len(parts) != 2 or not parts[1]:
            continue
        rel = parts[1].strip("/")
        segs = rel.split("/")
        if ".." in segs or any(s.startswith(".") for s in segs) or rel.startswith("MYOF/") or rel in keep_user:
            continue
        dest = (root / rel).resolve()
        if root not in dest.parents and dest != root:
            continue
        if dest.exists() and rel.startswith(preserve_existing_prefixes):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = zf.read(info.filename)
        if rel == "Launch.sh":
            data = data.replace(b"\r\n", b"\n")
        tmp = dest.parent / f".hyd_{dest.name}.tmp"
        tmp.write_bytes(data)
        os.replace(str(tmp), str(dest))
        count += 1
print(f"[BOOTSTRAP OK] Downloaded and installed {count} release files from {repo}!")
PYEOF
    HYD_RC=$?
    if [ -f "$ROOT_DIR/Launch.sh" ]; then
        chmod +x "$ROOT_DIR/Launch.sh" 2>/dev/null || true
    fi
    if [ "$HYD_RC" -ne 0 ] || [ ! -f "$ROOT_DIR/manager.py" ]; then
        echo "[ERROR] Could not download manager.py from GitHub. Check your internet connection."
        exit 1
    fi
fi

for _avs_arg in "$@"; do
    if [ "$_avs_arg" = "--safe" ]; then
        export AVS_SAFE_MODE=1
    fi
done
exec "$PY_CMD" "$ROOT_DIR/manager.py" "$@"
