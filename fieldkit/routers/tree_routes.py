"""Modular FastAPI routes for Branching Conversation Trees & Side-by-Side Split-Chat Diff."""
from __future__ import annotations

from typing import Any, Dict

from fieldkit import conversation_tree as avs_conv_tree
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["chat_tree"])

    @router.get("/api/chat/tree/{session_id}")
    def api_get_chat_tree(session_id: str):
        return avs_conv_tree.get_conversation_tree(ctx["db_path"], session_id)

    @router.get("/api/chat/tree/{session_id}/branch/{branch_id}")
    def api_get_chat_branch(session_id: str, branch_id: str):
        return avs_conv_tree.get_branch_timeline(ctx["db_path"], session_id, branch_id)

    @router.post("/api/chat/tree/{session_id}/fork")
    def api_fork_chat_turn(session_id: str, payload: dict):
        p = payload or {}
        if p.get("fork_from_message_id") is None and p.get("message_id") is None:
            return {"ok": False, "error": "Missing fork_from_message_id."}
        mid = int(p.get("fork_from_message_id") if p.get("fork_from_message_id") is not None else p.get("message_id"))
        return avs_conv_tree.fork_from_turn(
            ctx["db_path"],
            session_id,
            mid,
            branch_label=str(p.get("branch_label") or p.get("label") or ""),
            new_role=str(p.get("role") or "user"),
            new_content=str(p.get("content") or ""),
            thought_trace=str(p.get("thought_trace") or ""),
        )

    @router.post("/api/chat/tree/{session_id}/append")
    def api_append_chat_branch_turn(session_id: str, payload: dict):
        p = payload or {}
        return avs_conv_tree.append_branch_turn(
            ctx["db_path"],
            session_id,
            str(p.get("branch_id") or "main"),
            str(p.get("role") or "user"),
            str(p.get("content") or ""),
            parent_id=(int(p["parent_id"]) if p.get("parent_id") is not None else None),
            thought_trace=str(p.get("thought_trace") or ""),
            is_partial=int(bool(p.get("is_partial", False))),
        )

    @router.post("/api/chat/split_eval")
    def api_chat_split_eval(payload: dict):
        """Concurrently dispatches one prompt to two providers with synchronized tok/s, latency & tool-call diff counters."""
        p = payload or {}
        prompt_txt = str(p.get("prompt") or p.get("message") or "").strip()
        if not prompt_txt:
            return {"ok": False, "error": "Prompt is required for split-chat evaluation."}

        vault = ctx["load_api_vault"]()
        vault_slots = {str(sl.get("id") or ""): sl for sl in (vault.get("slots") or []) if isinstance(sl, dict)}

        def _hydrate_side(raw_side: object, fallback_label: str) -> dict:
            side = dict(raw_side) if isinstance(raw_side, dict) else {}
            slot_id = str(side.get("slot_id") or "").strip()
            if slot_id and slot_id in vault_slots:
                vsl = dict(vault_slots[slot_id])
                keys = [k.strip() for k in (vsl.get("keys") or []) if str(k).strip()]
                return {
                    "mode": "provider",
                    "label": side.get("label") or vsl.get("label") or vsl.get("provider") or fallback_label,
                    "slot": vsl,
                    "api_key": side.get("api_key") or (keys[0] if keys else ""),
                }
            if not side.get("label"):
                side["label"] = side.get("provider") or fallback_label
            return side

        left_spec = _hydrate_side(p.get("left"), "Provider A")
        right_spec = _hydrate_side(p.get("right"), "Provider B")
        state = ctx["state"]
        llm_lock = ctx["llm_lock"]

        def _local_gguf_runner(msgs: list, max_t: int, temp: float, top_p_v: float):
            if state.get("llm") is None:
                raise RuntimeError("No local GGUF model is loaded in RAM/VRAM.")
            with llm_lock:
                return state["llm"].create_chat_completion(
                    messages=msgs,
                    max_tokens=int(max_t),
                    temperature=float(temp),
                    top_p=float(top_p_v),
                    stream=True,
                )

        return avs_conv_tree.run_split_chat_diff(
            prompt_txt,
            left_spec,
            right_spec,
            system_prompt=str(p.get("system_prompt") or ""),
            history_messages=p.get("history_messages") if isinstance(p.get("history_messages"), list) else None,
            max_tokens=max(32, min(4096, int(p.get("max_tokens") or 512))),
            temperature=float(p.get("temperature") if p.get("temperature") is not None else 0.72),
            top_p=float(p.get("top_p") if p.get("top_p") is not None else 0.95),
            local_runner_fn=_local_gguf_runner,
            db_path=ctx["db_path"],
            session_id=str(p.get("session_id") or ""),
            save_as_branches=bool(p.get("save_as_branches", False)),
        )

    return router
