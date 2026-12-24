"""
fieldkit/vibe_state.py — Opt-In Roleplay Character-State / Vibe Module · Codename: Ruffle (v8.0.0 Aries).
Design guarantees:
  1. Strictly OFF by default (`vibe_state_enabled: false`) and strictly Roleplay-only.
     Never runs in Assistant/Tool mode or during Workbench tool rounds.
  2. Homeostatic baseline decay: 4 bounded numeric drives (0.0-1.0) automatically drift back
     toward a calm neutral baseline every turn so moody or existential spirals CANNOT snowball.
  3. Zero-tax prompting: injects at most ONE compact cue line only when a drive crosses a threshold.
  4. Fully transparent & reversible: live JSON readout + 1-click Reset Vibe anytime.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, Optional

VIBE_STATE_FILENAME = "vibe_state.json"

BASELINES: Dict[str, float] = {
    "energy": 0.50,
    "warmth": 0.55,
    "curiosity": 0.50,
    "tension": 0.20,
}

# Hard ceilings/floors prevent runaway emotional loops (especially tension)
BOUNDS: Dict[str, tuple[float, float]] = {
    "energy": (0.15, 0.92),
    "warmth": (0.20, 0.92),
    "curiosity": (0.15, 0.95),
    "tension": (0.05, 0.72),
}

DECAY_RATE = 0.28  # 28% pull back toward calm baseline on every turn

_WARM_RE = re.compile(r"\b(thanks|thank you|awesome|love|haha|lol|nice|great|appreciate|buddy|friend|gracias|genial|jaja)\b", re.I)
_ENERGY_RE = re.compile(r"(!{1,}|let'?s go|exciting|hyped|ready|adventure|action|fast|vamos|dale)", re.I)
_CURIOSITY_RE = re.compile(r"(\?|why|how|what if|wonder|theory|imagine|lore|secret|mystery|por qu[eé]|c[oó]mo)", re.I)
_TENSION_RE = re.compile(r"\b(urgent|danger|careful|warning|stuck|broken|angry|worried|storm|dark|threat|peligro|cuidado)\b", re.I)
_CALM_RE = re.compile(r"\b(relax|chill|calm|rest|sleep|peace|quiet|breathe|tranqui|descansa)\b", re.I)


def _clamp(drive: str, val: float) -> float:
    lo, hi = BOUNDS.get(drive, (0.0, 1.0))
    return round(max(lo, min(hi, float(val))), 3)


def default_state() -> Dict[str, Any]:
    return {
        "drives": dict(BASELINES),
        "turns_tracked": 0,
        "last_updated": 0.0,
        "last_cue": "",
    }


def load_vibe_state(base_dir: Path) -> Dict[str, Any]:
    p = Path(base_dir) / VIBE_STATE_FILENAME
    st = default_state()
    if p.exists():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                drv = raw.get("drives") or {}
                for k, base_v in BASELINES.items():
                    st["drives"][k] = _clamp(k, drv.get(k, base_v))
                st["turns_tracked"] = int(raw.get("turns_tracked") or 0)
                st["last_updated"] = float(raw.get("last_updated") or 0.0)
                st["last_cue"] = str(raw.get("last_cue") or "")[:180]
        except Exception:
            pass
    return st


def save_vibe_state(base_dir: Path, state: Dict[str, Any]) -> Path:
    p = Path(base_dir) / VIBE_STATE_FILENAME
    clean = {
        "drives": {k: _clamp(k, (state.get("drives") or {}).get(k, v)) for k, v in BASELINES.items()},
        "turns_tracked": int(state.get("turns_tracked") or 0),
        "last_updated": float(state.get("last_updated") or time.time()),
        "last_cue": str(state.get("last_cue") or "")[:180],
    }
    p.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def reset_vibe_state(base_dir: Path) -> Dict[str, Any]:
    st = default_state()
    st["last_updated"] = time.time()
    save_vibe_state(base_dir, st)
    return st


def step_vibe_from_turn(
    base_dir: Path,
    user_text: str,
    enabled: bool = False,
    workspace_mode: str = "assistant",
    is_tool_turn: bool = False,
) -> Dict[str, Any]:
    """
    Applies homeostatic decay toward calm baseline + bounded user-message nudges.
    NOTE: Deliberately scores ONLY the user's message (never the AI's own previous output)
    so the model can NEVER self-reinforce a brooding or existential feedback loop.
    """
    st = load_vibe_state(base_dir)
    if not enabled or str(workspace_mode or "").strip().lower() != "roleplay" or is_tool_turn:
        return st

    txt = str(user_text or "").strip()
    drives = dict(st["drives"])

    # 1. Homeostatic pull back to calm baseline FIRST (guarantees convergence)
    for k, base_v in BASELINES.items():
        drives[k] = drives[k] + (base_v - drives[k]) * DECAY_RATE

    # 2. Small bounded nudges strictly from user cues
    if _WARM_RE.search(txt):
        drives["warmth"] += 0.10
        drives["tension"] -= 0.06
    if _ENERGY_RE.search(txt):
        drives["energy"] += 0.11
    if _CURIOSITY_RE.search(txt):
        drives["curiosity"] += 0.12
    if _TENSION_RE.search(txt):
        drives["tension"] += 0.10
    if _CALM_RE.search(txt):
        drives["energy"] -= 0.10
        drives["tension"] -= 0.12

    for k in BASELINES:
        drives[k] = _clamp(k, drives[k])

    st["drives"] = drives
    st["turns_tracked"] = int(st.get("turns_tracked") or 0) + 1
    st["last_updated"] = time.time()
    st["last_cue"] = build_vibe_prompt_cue(st, enabled=True, workspace_mode="roleplay", is_tool_turn=False)
    save_vibe_state(base_dir, st)
    return st


def build_vibe_prompt_cue(
    state: Optional[Dict[str, Any]],
    enabled: bool = False,
    workspace_mode: str = "assistant",
    is_tool_turn: bool = False,
) -> str:
    """
    Returns either "" (when off, non-roleplay, tool turn, or all drives near baseline)
    or ONE compact, grounded roleplay pacing hint (<= 140 chars). Never claims literal feelings.
    """
    if not enabled or str(workspace_mode or "").strip().lower() != "roleplay" or is_tool_turn:
        return ""
    drives = (state or {}).get("drives") or BASELINES
    tags = []
    if float(drives.get("energy", 0.5)) >= 0.72:
        tags.append("lively pacing")
    elif float(drives.get("energy", 0.5)) <= 0.30:
        tags.append("relaxed, unhurried pacing")
    if float(drives.get("warmth", 0.55)) >= 0.74:
        tags.append("warm banter")
    if float(drives.get("curiosity", 0.5)) >= 0.72:
        tags.append("inquisitive angle")
    if float(drives.get("tension", 0.2)) >= 0.52:
        tags.append("focused, alert tone")
    if not tags:
        return ""
    return f"[ROLEPLAY VIBE CUE — Subtle delivery nudge only: {', '.join(tags[:2])}. Stay grounded.]"
