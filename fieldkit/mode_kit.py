"""
fieldkit/mode_kit.py — Fieldkit LLM Modular Custom Modes Engine & Mode Studio Backend.
100% Python standard library.
- Loads stock OTA-managed modes from `fieldkit/modes/` (`assistant`, `roleplay`, `worldbuilder`, `architect`)
- Hot-loads user/modder modes from `custom_modes/` (files starting with `_` are ignored; never wiped by OTA)
- Supports base_engine (`assistant` vs `roleplay`), custom system prompt overlay, sampling temperature,
  lore RAG toggle, workbench tools toggle, pinned model hint, vibe toggle, and optional theme override
- CLI validator: `python -m fieldkit.mode_kit test custom_modes/<mode>.json`
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

FALLBACK_MODES: Dict[str, Dict[str, Any]] = {
    "assistant": {
        "id": "assistant",
        "name": "Assistant",
        "icon": "🛠️",
        "tagline": "PC Workbench, FieldOS Toolbox & zero lore bleed",
        "author": "Enzeru (EnZeeeRu)",
        "version": "1.0.0",
        "base_engine": "assistant",
        "enable_workbench": True,
        "enable_lore": False,
        "enable_vibe": False,
        "temperature": 0.65,
        "system_prompt": "",
        "allowed_tools": [],
        "model_pin": "",
        "theme_override": "",
        "order": 1,
        "source": "builtin",
    },
    "roleplay": {
        "id": "roleplay",
        "name": "Roleplay & Lore",
        "icon": "🎭",
        "tagline": "Full Persona, Priority Lore RAG & optional Vibe pacing",
        "author": "Enzeru (EnZeeeRu)",
        "version": "1.0.0",
        "base_engine": "roleplay",
        "enable_workbench": False,
        "enable_lore": True,
        "enable_vibe": True,
        "temperature": 0.85,
        "system_prompt": "",
        "allowed_tools": [],
        "model_pin": "",
        "theme_override": "",
        "order": 2,
        "source": "builtin",
    },
}


def sanitize_mode_id(raw_id: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(raw_id or "").strip().lower()).strip("_-")
    return clean[:48]


def normalize_mode_dict(raw: Dict[str, Any], fallback_id: str, source: str = "custom") -> Dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("Mode JSON root must be an object.")
    mid = sanitize_mode_id(raw.get("id") or fallback_id)
    if not mid:
        raise ValueError("Mode 'id' must contain alphanumeric characters.")
    base_eng = str(raw.get("base_engine") or "assistant").strip().lower()
    if base_eng not in ("assistant", "roleplay"):
        base_eng = "assistant"
    try:
        temp_v = float(raw.get("temperature", 0.72 if base_eng == "assistant" else 0.85))
    except Exception:
        temp_v = 0.72
    temp_v = round(max(0.05, min(1.5, temp_v)), 2)

    raw_tools = raw.get("allowed_tools")
    allowed_tools: List[str] = []
    if isinstance(raw_tools, list):
        allowed_tools = [str(x).strip() for x in raw_tools if str(x).strip()][:24]
    elif isinstance(raw_tools, str) and raw_tools.strip():
        allowed_tools = [x.strip() for x in raw_tools.split(",") if x.strip()][:24]

    return {
        "id": mid,
        "name": str(raw.get("name") or mid.replace("_", " ").title()).strip()[:40],
        "icon": str(raw.get("icon") or ("🛠️" if base_eng == "assistant" else "🎭")).strip()[:8],
        "tagline": str(raw.get("tagline") or raw.get("description") or "Custom workspace mode").strip()[:110],
        "author": str(raw.get("author") or "Local Creator").strip()[:64],
        "version": str(raw.get("version") or "1.0.0").strip()[:24],
        "base_engine": base_eng,
        "enable_workbench": bool(raw.get("enable_workbench", base_eng == "assistant")),
        "enable_lore": bool(raw.get("enable_lore", base_eng == "roleplay")),
        "enable_vibe": bool(raw.get("enable_vibe", base_eng == "roleplay")),
        "temperature": temp_v,
        "system_prompt": str(raw.get("system_prompt") or "").strip()[:3000],
        "allowed_tools": allowed_tools,
        "model_pin": str(raw.get("model_pin") or "").strip()[:120],
        "theme_override": str(raw.get("theme_override") or "").strip()[:48],
        "order": int(raw.get("order") or (100 if source == "custom" else 50)),
        "source": source,
    }


class ModeManager:
    """Manages stock modes (`fieldkit/modes/`) + hot-reloaded user/modder modes (`custom_modes/`)."""

    def __init__(self, code_dir: Path, base_dir: Path):
        self.code_dir = Path(code_dir).resolve()
        self.base_dir = Path(base_dir).resolve()
        self.stock_dir = self.code_dir / "fieldkit" / "modes"
        self.custom_dir = self.base_dir / "custom_modes"
        self.modes: Dict[str, Dict[str, Any]] = {}
        self.errors: Dict[str, str] = {}
        self._dir_fingerprint: Any = None
        self.reload()

    def _scan_dir(self, root_dir: Path, source: str) -> None:
        if not root_dir.exists() or not root_dir.is_dir():
            return
        for jf in sorted(root_dir.glob("*.json")):
            if jf.is_symlink() or jf.name.startswith("_"):
                continue
            try:
                raw = json.loads(jf.read_text(encoding="utf-8"))
                m = normalize_mode_dict(raw, jf.stem, source=source)
                self.modes[m["id"]] = m
            except Exception as exc:
                self.errors[jf.name] = f"{type(exc).__name__}: {exc}"

    def _compute_dir_fingerprint(self) -> Any:
        items: List[Any] = []
        for root in (self.stock_dir, self.code_dir / "custom_modes", self.custom_dir):
            if not root.exists() or not root.is_dir():
                continue
            try:
                for p in sorted(root.glob("*.json")):
                    if p.name.startswith("_"):
                        continue
                    try:
                        st = p.stat()
                        items.append((str(p), int(st.st_mtime_ns), int(st.st_size)))
                    except OSError:
                        pass
            except OSError:
                pass
        return tuple(items)

    def sync_if_changed(self) -> bool:
        """Zero-click hot-reload: detects newly dropped or edited custom_modes/*.json files automatically."""
        fp = self._compute_dir_fingerprint()
        if self._dir_fingerprint is None or fp != self._dir_fingerprint:
            self.reload()
            return True
        return False

    def reload(self) -> Dict[str, Dict[str, Any]]:
        self.modes = {}
        self.errors = {}
        self._scan_dir(self.stock_dir, source="stock")
        code_custom = self.code_dir / "custom_modes"
        if code_custom != self.custom_dir:
            self._scan_dir(code_custom, source="custom")
        self._scan_dir(self.custom_dir, source="custom")
        for req_id, fb in FALLBACK_MODES.items():
            if req_id not in self.modes:
                self.modes[req_id] = dict(fb)
        self._dir_fingerprint = self._compute_dir_fingerprint()
        return self.modes

    def list_public(self) -> List[Dict[str, Any]]:
        return sorted(
            self.modes.values(),
            key=lambda x: (0 if x.get("source") == "stock" else 1, int(x.get("order") or 50), str(x.get("name") or "").lower()),
        )

    def get_mode(self, mode_id: str) -> Dict[str, Any]:
        key = sanitize_mode_id(mode_id)
        if key in self.modes:
            return dict(self.modes[key])
        return dict(self.modes.get("assistant") or FALLBACK_MODES["assistant"])

    def save_custom_mode(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        p = dict(payload or {})
        raw_id = str(p.get("id") or p.get("name") or "").strip()
        mid = sanitize_mode_id(raw_id)
        if not mid:
            raise ValueError("Mode name must contain letters or numbers.")
        if mid in self.modes and self.modes[mid].get("source") == "stock":
            mid = f"{mid}_custom"
        p["id"] = mid
        norm = normalize_mode_dict(p, mid, source="custom")
        save_obj = {k: v for k, v in norm.items() if k != "source"}
        self.custom_dir.mkdir(parents=True, exist_ok=True)
        out_p = self.custom_dir / f"{mid}.json"
        out_p.write_text(json.dumps(save_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        self.reload()
        return {"ok": True, "id": mid, "path": str(out_p), "mode": self.modes.get(mid)}

    def delete_custom_mode(self, mode_id: str) -> Dict[str, Any]:
        mid = sanitize_mode_id(mode_id)
        if not mid:
            return {"ok": False, "error": "Invalid mode ID."}
        existing = self.modes.get(mid)
        if existing and existing.get("source") == "stock":
            return {"ok": False, "error": f"Stock mode '{mid}' cannot be deleted (clone it instead)."}
        target = (self.custom_dir / f"{mid}.json").resolve()
        if self.custom_dir.resolve() not in target.parents or not target.exists():
            return {"ok": False, "error": f"Custom mode '{mid}.json' not found in custom_modes/."}
        target.unlink()
        self.reload()
        return {"ok": True, "deleted": mid}


def verify_mode_file(target_path: Path) -> Dict[str, Any]:
    p = Path(target_path).resolve()
    if not p.exists() or not p.is_file():
        return {"ok": False, "path": str(p), "error": f"Mode file not found: {p}"}
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        fb_id = p.stem.lstrip("_") or "template_mode"
        norm = normalize_mode_dict(raw, fb_id, source="custom")
        return {
            "ok": True,
            "id": norm["id"],
            "name": norm["name"],
            "base_engine": norm["base_engine"],
            "output": f"PASS · {norm['icon']} {norm['name']} (id={norm['id']} · base={norm['base_engine']} · temp={norm['temperature']} · lore={'ON' if norm['enable_lore'] else 'OFF'} · tools={'ON' if norm['enable_workbench'] else 'OFF'})",
        }
    except Exception as exc:
        return {"ok": False, "path": str(p), "error": f"{type(exc).__name__}: {exc}"}


def _cli_main(argv: List[str]) -> int:
    if len(argv) >= 2 and argv[0] in ("test", "verify", "check"):
        all_ok = True
        for a in argv[1:]:
            res = verify_mode_file(Path(a))
            if res.get("ok"):
                print(f"[PASS] {res['output']}")
            else:
                all_ok = False
                print(f"[FAIL] {a} -> {res.get('error')}")
        return 0 if all_ok else 1
    print("Usage: python -m fieldkit.mode_kit test custom_modes/<mode>.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
