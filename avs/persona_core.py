"""
avs/persona_core.py — PersonaCore v1.0.0 Optional Plug-In Cartridge (MIT License).
100% Python Standard Library · NASA/JPL Power-of-10 Compliant.

Bundles all personality, tone, roleplay & memory-graph tooling into one cleanly
detachable cartridge that can be snapped into Full AVS, MYOF Hello-WMW, or any
custom fork — or stripped out completely for pure coding/utility runtimes:
  - Custom Modes (`avs/mode_kit.py` + `custom_modes/*.json`)
  - Ruffle Opt-In Roleplay Mood/Vibe Engine (`avs/vibe_state.py`, strictly OFF in Assistant mode)
  - Memory Normalization & Keyword Mind-Map (`avs/memory_graph.py`)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from avs import memory_graph as avs_mem_graph
from avs import mode_kit as avs_mode_kit
from avs import vibe_state as avs_vibe

PERSONA_CORE_VERSION = "1.0.0"
MAX_CUSTOM_MODES = 64

STOCK_MINI_MODES: List[Dict[str, Any]] = [
    {
        "id": "assistant",
        "name": "Assistant (Default)",
        "icon": "🛠️",
        "base_engine": "assistant",
        "temperature": 0.65,
        "top_p": 0.9,
        "description": "Sharp, grounded local workstation assistant (Ruffle vibe strictly OFF).",
        "system_prompt": "",
        "vibe_enabled": False,
        "source": "stock",
    },
    {
        "id": "roleplay",
        "name": "Companion / Roleplay",
        "icon": "🎭",
        "base_engine": "roleplay",
        "temperature": 0.85,
        "top_p": 0.95,
        "description": "Expressive storytelling & companion mode with opt-in Ruffle homeostatic mood.",
        "system_prompt": "Stay expressive, natural, and in-character. Respect user boundaries and memory continuity.",
        "vibe_enabled": True,
        "source": "stock",
    },
]


def list_persona_modes(base_dir: Path) -> List[Dict[str, Any]]:
    """Lists stock + drop-in `custom_modes/*.json` modes cleanly."""
    root = Path(base_dir).resolve()
    modes: List[Dict[str, Any]] = [dict(m) for m in STOCK_MINI_MODES]
    seen = {m["id"] for m in modes}
    cdir = root / "custom_modes"
    if cdir.is_dir():
        for jf in sorted(cdir.glob("*.json"))[:MAX_CUSTOM_MODES]:
            if jf.name.startswith("_"):
                continue
            try:
                raw = json.loads(jf.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    norm = avs_mode_kit.normalize_mode_dict(raw, jf.stem, source="custom")
                    if norm["id"] not in seen:
                        modes.append(norm)
                        seen.add(norm["id"])
            except Exception:
                continue
    return modes


def get_mode_by_id(base_dir: Path, mode_id: str) -> Dict[str, Any]:
    target = str(mode_id or "assistant").strip().lower()
    modes = list_persona_modes(base_dir)
    for m in modes:
        if m.get("id") == target:
            return m
    return modes[0]


def get_vibe_snapshot(base_dir: Path) -> Dict[str, Any]:
    """Reads the Ruffle 4-drive homeostatic vibe state safely."""
    try:
        return avs_vibe.load_vibe_state(Path(base_dir))
    except Exception:
        return avs_vibe.default_state()


def reset_vibe_snapshot(base_dir: Path) -> Dict[str, Any]:
    """Resets Ruffle mood drives back to calm neutral baseline."""
    return avs_vibe.reset_vibe_state(Path(base_dir))


def build_persona_prompt_overlay(
    base_dir: Path,
    *,
    mode_id: str = "assistant",
    vibe_enabled: bool = False,
) -> str:
    """Returns compact mode + optional Ruffle mood overlay (0 tokens for Assistant default)."""
    root = Path(base_dir)
    mode = get_mode_by_id(root, mode_id)
    parts: List[str] = []
    sp = str(mode.get("system_prompt") or "").strip()
    if sp:
        parts.append(f"[PersonaCore Mode: {mode.get('name', mode_id)}]\n{sp}")
    if vibe_enabled and mode.get("base_engine") == "roleplay":
        st = get_vibe_snapshot(root)
        cue = avs_vibe.build_vibe_prompt_cue(st, enabled=True, workspace_mode="roleplay")
        if cue:
            parts.append(cue)
    return "\n\n".join(parts)


def build_persona_status(
    base_dir: Path,
    *,
    active_mode: str = "assistant",
    vibe_enabled: bool = False,
    memories: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    root = Path(base_dir)
    modes = list_persona_modes(root)
    active = get_mode_by_id(root, active_mode)
    vibe_st = get_vibe_snapshot(root)
    mem_cnt = len(memories) if isinstance(memories, list) else 0
    top_terms: List[str] = []
    if memories:
        joined = " ".join(str(m.get("fact") or "") for m in memories[:50])
        top_terms = list(avs_mem_graph.extract_terms(joined))[:8]
    return {
        "ok": True,
        "cartridge": "persona_core",
        "name": "PersonaCore",
        "version": PERSONA_CORE_VERSION,
        "active_mode": active["id"],
        "active_mode_name": active.get("name", active["id"]),
        "base_engine": active.get("base_engine", "assistant"),
        "vibe_codename": "Ruffle",
        "vibe_enabled": bool(vibe_enabled and active.get("base_engine") == "roleplay"),
        "vibe_drives": vibe_st.get("drives", dict(avs_vibe.BASELINES)),
        "modes": modes,
        "memory_count": mem_cnt,
        "memory_keywords": top_terms,
    }


def run_self_test() -> str:
    root = Path(__file__).resolve().parent.parent
    st = build_persona_status(root, active_mode="assistant", memories=[{"fact": "Creator builds modular Granite AI studios"}])
    assert st["ok"] and st["name"] == "PersonaCore" and len(st["modes"]) >= 2
    assert len(st["memory_keywords"]) >= 1
    return "PERSONA_CORE_SELFTEST_OK"
