"""
custom_tools/council.py — Fieldkit LLM v8.0.0 FieldOS Flagship POC Plugin: The 5-Agent Council.
Demonstrates:
  - `@fieldkit_tool(...)` auto-registration + automatic JSON parameter schema
  - Tier 1 declarative `CONFIG_SCHEMA` auto-popup (`Settings -> Plugins -> Configure`)
  - Bounded-context rolling brief compression (safe on local 4B GGUFs like Gemma 4 E4B & Nemotron Bolt E4B)
  - Optional parallel Smart API execution, 0ms dual-resident casting, live step streaming & Stop awareness
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

from fieldkit.tool_sdk import fieldkit_tool, get_toolbox

PLUGIN_META = {
    "title": "The Council (5-Agent Debate)",
    "codename": "Parliament",
    "tag": "council",
    "version": "1.0.0",
    "author": "Enzeru (EnZeeeRu)",
    "icon": "🏛️",
    "category": "reasoning",
    "description": "Convenes 5 orthogonal advisors (Pros, Cons, Expansionist, Outsider, Executor) for structured Stage 1 pitches and Stage 2 cross-exam rounds before final synthesis.",
    "default_arg": "Evaluate the current question from all 5 Council perspectives.",
    "synthesis_hint": "Present the key takeaways from the 5 advisors (Pros, Cons, Expansionist, Outsider, Executor), highlight the sharpest tension, and give a clear final recommendation.",
    "ai_instructions": "Call consult_council at most once per user turn with a focused topic string. Summarize the 5 perspectives cleanly instead of pasting raw walls of text.",
    "examples": ["toolbox.call_tool('consult_council', {'topic': 'Should we migrate our notes to SQLite?', 'rounds': 1})"],
}

CONFIG_SCHEMA = [
    {"key": "default_rounds", "type": "slider", "label": "Stage 2 Discussion Rounds", "description": "1 round is fast & sharp for local 4B GGUFs; use 2-3 on GPU or parallel Smart API.", "min": 1, "max": 3, "step": 1, "default": 1},
    {"key": "parallel_api", "type": "toggle", "label": "Run 5 Voices in Parallel (Smart API)", "description": "Fires all 5 agents concurrently when Smart API / Hybrid is active.", "default": True},
    {"key": "max_tokens_per_voice", "type": "number", "label": "Token Cap per Voice", "min": 80, "max": 512, "default": 160},
    {"key": "creative_model", "type": "model_picker", "label": "Expansionist & Outsider Model", "description": "Optional model override for lateral/creative seats (auto uses Roleplay pin when resident).", "default": "auto_roleplay"},
    {"key": "tactical_model", "type": "model_picker", "label": "Pros, Cons & Executor Model", "description": "Optional model override for analytical/tactical seats (auto uses Assistant pin when resident).", "default": "auto_assistant"},
]

COUNCIL_ROLES = [
    ("Pros", "tactical", "Put the strongest, most concrete cards on the table for why this idea succeeds. Be specific, crisp, and grounded in 2-4 bullets."),
    ("Cons", "tactical", "Stress-test every flaw, hidden cost, failure mode, and reason this idea could backfire. Be blunt and specific in 2-4 bullets."),
    ("Expansionist", "creative", "Dig to the root of the topic and uncover uncharted upside, leverage points, or unexpected directions nobody mentioned yet in 2-4 bullets."),
    ("Outsider", "creative", "Look at this with zero insider bias and call out the obvious elephant in the room or hidden assumption everyone else overlooks in 2-3 direct bullets."),
    ("Executor", "tactical", "Ignore abstract theory. Give the tightest, lowest-friction next concrete steps to test or ship this right now in 2-4 numbered actions."),
]


def _compress_board(entries: Dict[str, str], max_chars_each: int = 240) -> str:
    lines = []
    for role, _, _ in COUNCIL_ROLES:
        txt = " ".join(str(entries.get(role) or "").split())
        if len(txt) > max_chars_each:
            txt = txt[:max_chars_each].rsplit(" ", 1)[0] + "..."
        lines.append(f"- {role}: {txt}")
    return "\n".join(lines)


def _ask_seat(
    vault: Any,
    role_name: str,
    seat_kind: str,
    role_prompt: str,
    user_prompt: str,
    cfg: Dict[str, Any],
) -> str:
    model_hint = cfg.get("creative_model") if seat_kind == "creative" else cfg.get("tactical_model")
    if model_hint in ("auto", "auto_roleplay", "auto_assistant", None):
        role_hint = "roleplay" if seat_kind == "creative" else "assistant"
        model_hint = ""
    else:
        role_hint = "auto"
    out = vault.complete(
        prompt=user_prompt,
        system=f"You are the {role_name} advisor on a 5-member Council. {role_prompt} Keep your answer concise (under 110 words).",
        max_tokens=int(cfg.get("max_tokens_per_voice") or 160),
        role=role_hint,
        model_hint=str(model_hint or ""),
        temperature=0.78 if seat_kind == "creative" else 0.58,
    )
    return str(out or "").strip() or "(No statement returned)"


@fieldkit_tool(
    name="consult_council",
    description="Convene the 5-agent Council (Pros, Cons, Expansionist, Outsider, Executor) for a structured multi-round debate on any topic or idea.",
    trust_tier="safe_auto",
    aliases=("council", "parliament", "ask_council", "debate_council"),
    category="reasoning",
    timeout=240,
    tag="council",
)
def consult_council(topic: str, rounds: Optional[int] = None, toolbox: Any = None, vault: Any = None) -> Dict[str, Any]:
    """Runs Stage 1 (5 opening briefs) + Stage 2 (1-3 bounded discussion rounds) and returns a crisp dossier for final synthesis."""
    v = toolbox or vault or get_toolbox()
    clean_topic = str(topic or "").strip()
    if not clean_topic:
        return {"ok": False, "error": "Provide a non-empty topic for the Council to debate."}
    if v is None or not hasattr(v, "complete"):
        return {"ok": False, "error": "Council requires an active AVS vault runtime with vault.complete(...)."}

    cfg = v.plugin_config("council") if hasattr(v, "plugin_config") else {}
    n_rounds = max(1, min(3, int(rounds if rounds is not None else (cfg.get("default_rounds") or 1))))
    can_parallel = bool(cfg.get("parallel_api", True)) and bool(getattr(v, "brain_is_parallel_safe", lambda: False)())

    def _emit(msg: str) -> None:
        if hasattr(v, "emit_step"):
            try:
                v.emit_step(msg)
            except Exception:
                pass

    def _stopped() -> bool:
        return bool(hasattr(v, "stop_requested") and v.stop_requested())

    def _run_wave(stage_label: str, prompt_builder) -> Dict[str, str]:
        results: Dict[str, str] = {}
        if can_parallel:
            _emit(f"🏛️ Council [{stage_label}] Running all 5 advisors in parallel...")
            with ThreadPoolExecutor(max_workers=5) as ex:
                futs = {
                    ex.submit(_ask_seat, v, r_name, r_kind, r_sys, prompt_builder(r_name), cfg): r_name
                    for r_name, r_kind, r_sys in COUNCIL_ROLES
                }
                for fut in as_completed(futs):
                    rn = futs[fut]
                    try:
                        results[rn] = fut.result()
                    except Exception as exc:
                        results[rn] = f"(Advisor error: {exc})"
        else:
            for idx, (r_name, r_kind, r_sys) in enumerate(COUNCIL_ROLES, 1):
                if _stopped():
                    results[r_name] = "(Cancelled by Stop button)"
                    break
                _emit(f"🏛️ Council [{stage_label} · {idx}/5] {r_name} weighing in...")
                results[r_name] = _ask_seat(v, r_name, r_kind, r_sys, prompt_builder(r_name), cfg)
        return results

    # Stage 1: Opening Pitches
    opening = _run_wave("Stage 1 · Opening Board", lambda _rn: f"TOPIC FOR THE COUNCIL:\n{clean_topic}\n\nGive your opening position.")
    rolling_brief = _compress_board(opening)
    rounds_log: List[Dict[str, Any]] = [{"stage": "Stage 1 · Opening Board", "statements": opening}]

    # Stage 2: Bounded Cross-Exam Discussion Rounds
    aborted = _stopped()
    for r_idx in range(1, n_rounds + 1):
        if aborted:
            break
        stage_lbl = f"Stage 2 · Round {r_idx}/{n_rounds}"
        wave = _run_wave(
            stage_lbl,
            lambda rn, br=rolling_brief, ri=r_idx: (
                f"TOPIC: {clean_topic}\n\n"
                f"COMPRESSED COUNCIL BOARD SO FAR:\n{br}\n\n"
                f"Discussion Round {ri}: Respond directly to the strongest or weakest points raised by the other advisors from your {rn} lens. Do not repeat yourself."
            ),
        )
        rounds_log.append({"stage": stage_lbl, "statements": wave})
        rolling_brief = _compress_board(wave)
        aborted = _stopped()

    final_board = rounds_log[-1]["statements"]
    summary_lines = [
        f"=== COUNCIL DOSSIER: {clean_topic} ===",
        f"(Completed Stage 1 + {len(rounds_log) - 1}/{n_rounds} Stage 2 round(s){' · stopped early' if aborted else ''})",
        "",
        "### Stage 1 — Opening Positions",
    ]
    for r_name, _, _ in COUNCIL_ROLES:
        summary_lines.append(f"**{r_name}:** {opening.get(r_name, '')}")
    summary_lines.append("")
    summary_lines.append(f"### Stage 2 — Final Round Positions ({rounds_log[-1]['stage']})")
    for r_name, _, _ in COUNCIL_ROLES:
        summary_lines.append(f"**{r_name}:** {final_board.get(r_name, '')}")
    summary_lines.append("")
    summary_lines.append("Synthesize these 5 perspectives into one clear verdict and concrete recommendation for the user.")

    return {
        "ok": True,
        "topic": clean_topic,
        "rounds_completed": len(rounds_log) - 1,
        "parallel": can_parallel,
        "aborted": aborted,
        "summary": "\n".join(summary_lines),
        "rounds": rounds_log,
    }


def self_test() -> str:
    """Offline mock verification run by `python -m fieldkit.tool_sdk test custom_tools/council.py`."""
    class _MockVault:
        def plugin_config(self, _name):
            return {"default_rounds": 1, "parallel_api": False, "max_tokens_per_voice": 100}
        def emit_step(self, _txt):
            pass
        def stop_requested(self):
            return False
        def brain_is_parallel_safe(self):
            return False
        def complete(self, prompt, system="", max_tokens=100, role="auto", model_hint="", temperature=0.7):
            tag = system.split("You are the ")[1].split(" advisor")[0] if "You are the " in system else "Advisor"
            return f"[{tag}] concise point for test."

    res = consult_council("Test topic", rounds=1, toolbox=_MockVault())
    assert res.get("ok") is True and res.get("rounds_completed") == 1
    assert "Pros" in res.get("summary", "") and "Executor" in res.get("summary", "")
    return "COUNCIL_SELF_TEST_OK (5 seats x 2 stages)"
