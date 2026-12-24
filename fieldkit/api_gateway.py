"""
fieldkit/api_gateway.py — Clean-Room Dual Protocol API Gateway for AetherVault Studio (v7.15 Lamppost).
Translates Anthropic Messages API (`/v1/messages`, streaming SSE & non-streaming) and OpenAI
Chat Completions (`/v1/chat/completions`, streaming SSE & non-streaming) over AetherVault's
Zero-Drop BYOK Waterfall (NVIDIA NIM, Groq, OpenRouter, Gemini, Cerebras, SambaNova) & Local GGUFs.
100% original standard-library code.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple


def _gen_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:20]}"


def _extract_text_blocks(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for blk in content:
            if isinstance(blk, str):
                parts.append(blk)
            elif isinstance(blk, dict):
                btype = str(blk.get("type") or "").lower()
                if btype == "text":
                    parts.append(str(blk.get("text") or ""))
                elif btype == "thinking":
                    continue
                elif "text" in blk:
                    parts.append(str(blk.get("text") or ""))
        return "\n".join(p for p in parts if p)
    return str(content or "")


def anthropic_to_openai_request(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translates an Anthropic Messages API request body into OpenAI Chat Completions arguments:
      - `system` (str or text block array) -> leading `role: "system"` message
      - `messages[]` with `text`, `image`, `tool_use`, `tool_result` blocks -> OpenAI messages + `role: "tool"` turns
      - `tools[]` (`name`, `description`, `input_schema`) -> OpenAI `tools[]` (`type: "function"`)
      - `tool_choice` (`auto`, `any`, `none`, `tool`) -> OpenAI `tool_choice`
      - `stop_sequences`, `temperature`, `top_p`, `max_tokens`, `stream`
    """
    oai_messages: List[Dict[str, Any]] = []

    sys_raw = payload.get("system")
    sys_txt = _extract_text_blocks(sys_raw).strip() if sys_raw is not None else ""
    if sys_txt:
        oai_messages.append({"role": "system", "content": sys_txt})

    for msg in (payload.get("messages") or []):
        if not isinstance(msg, dict):
            continue
        role = str(msg.get("role") or "user").strip().lower()
        content = msg.get("content")

        if isinstance(content, str):
            oai_messages.append({"role": role, "content": content})
            continue

        if not isinstance(content, list):
            oai_messages.append({"role": role, "content": str(content or "")})
            continue

        if role == "assistant":
            text_parts: List[str] = []
            tool_calls: List[Dict[str, Any]] = []
            for blk in content:
                if not isinstance(blk, dict):
                    continue
                btype = str(blk.get("type") or "").lower()
                if btype == "text":
                    t = str(blk.get("text") or "")
                    if t:
                        text_parts.append(t)
                elif btype == "tool_use":
                    tc_id = str(blk.get("id") or _gen_id("toolu"))
                    tc_name = str(blk.get("name") or "tool")
                    tc_in = blk.get("input")
                    args_str = json.dumps(tc_in if tc_in is not None else {}, ensure_ascii=False) if not isinstance(tc_in, str) else tc_in
                    tool_calls.append({
                        "id": tc_id,
                        "type": "function",
                        "function": {"name": tc_name, "arguments": args_str},
                    })
            asst_msg: Dict[str, Any] = {"role": "assistant", "content": "\n".join(text_parts) if text_parts else ""}
            if tool_calls:
                asst_msg["tool_calls"] = tool_calls
            oai_messages.append(asst_msg)
        else:
            # User turn may contain tool_result blocks (which map to OpenAI `role: "tool"` messages) + text/images
            tool_result_msgs: List[Dict[str, Any]] = []
            user_parts: List[Any] = []
            has_image = False
            for blk in content:
                if isinstance(blk, str):
                    user_parts.append({"type": "text", "text": blk})
                    continue
                if not isinstance(blk, dict):
                    continue
                btype = str(blk.get("type") or "").lower()
                if btype == "tool_result":
                    t_uid = str(blk.get("tool_use_id") or "")
                    tr_content = _extract_text_blocks(blk.get("content"))
                    if blk.get("is_error"):
                        tr_content = f"[ERROR] {tr_content}"
                    tool_result_msgs.append({
                        "role": "tool",
                        "tool_call_id": t_uid,
                        "content": tr_content or "(empty tool output)",
                    })
                elif btype == "text":
                    t = str(blk.get("text") or "")
                    if t:
                        user_parts.append({"type": "text", "text": t})
                elif btype == "image":
                    src = blk.get("source") or {}
                    if src.get("type") == "base64" and src.get("data"):
                        mtype = src.get("media_type") or "image/png"
                        user_parts.append({"type": "image_url", "image_url": {"url": f"data:{mtype};base64,{src['data']}"}})
                        has_image = True
                    elif src.get("url"):
                        user_parts.append({"type": "image_url", "image_url": {"url": str(src["url"])}})
                        has_image = True

            for tm in tool_result_msgs:
                oai_messages.append(tm)
            if user_parts:
                if has_image:
                    oai_messages.append({"role": "user", "content": user_parts})
                else:
                    joined = "\n".join(p["text"] for p in user_parts if isinstance(p, dict) and p.get("text"))
                    oai_messages.append({"role": "user", "content": joined})

    # Convert Anthropic tools[] -> OpenAI tools[]
    oai_tools: Optional[List[Dict[str, Any]]] = None
    raw_tools = payload.get("tools")
    if isinstance(raw_tools, list) and raw_tools:
        oai_tools = []
        for t in raw_tools:
            if not isinstance(t, dict):
                continue
            if t.get("type") == "function" and isinstance(t.get("function"), dict):
                oai_tools.append(t)
            elif t.get("name"):
                oai_tools.append({
                    "type": "function",
                    "function": {
                        "name": str(t["name"]),
                        "description": str(t.get("description") or ""),
                        "parameters": t.get("input_schema") if isinstance(t.get("input_schema"), dict) else {"type": "object", "properties": {}},
                    },
                })
        if not oai_tools:
            oai_tools = None

    # Convert Anthropic tool_choice -> OpenAI tool_choice
    oai_tool_choice: Any = None
    tc_raw = payload.get("tool_choice")
    if isinstance(tc_raw, dict):
        ttype = str(tc_raw.get("type") or "auto").lower()
        if ttype == "any":
            oai_tool_choice = "required"
        elif ttype == "none":
            oai_tool_choice = "none"
        elif ttype == "tool" and tc_raw.get("name"):
            oai_tool_choice = {"type": "function", "function": {"name": str(tc_raw["name"])}}
        else:
            oai_tool_choice = "auto"
    elif isinstance(tc_raw, str) and tc_raw.strip():
        oai_tool_choice = tc_raw.strip()

    try:
        max_tokens = max(16, min(32768, int(payload.get("max_tokens") or 4096)))
    except Exception:
        max_tokens = 4096

    try:
        temperature = float(payload.get("temperature")) if payload.get("temperature") is not None else 0.7
    except Exception:
        temperature = 0.7

    try:
        top_p = float(payload.get("top_p")) if payload.get("top_p") is not None else 0.95
    except Exception:
        top_p = 0.95

    stops = payload.get("stop_sequences")
    stop_list = [str(s) for s in stops[:4] if s] if isinstance(stops, list) else []

    est_in_chars = sum(len(str(m.get("content") or "")) for m in oai_messages)
    return {
        "messages": oai_messages or [{"role": "user", "content": "Hello"}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
        "stop": stop_list,
        "tools": oai_tools,
        "tool_choice": oai_tool_choice,
        "stream": bool(payload.get("stream", False)),
        "requested_model": str(payload.get("model") or "aethervault-auto"),
        "est_input_tokens": max(1, est_in_chars // 4),
    }


def _safe_parse_json_obj(raw_args: str) -> Dict[str, Any]:
    s = (raw_args or "").strip()
    if not s:
        return {}
    try:
        parsed = json.loads(s)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except Exception:
        return {"raw_arguments": s}


def collect_openai_stream_to_result(chunk_iter: Iterable[Dict[str, Any]], est_input_tokens: int = 1) -> Dict[str, Any]:
    """Consumes an OpenAI-shaped delta stream (including chunked tool_calls & reasoning_content) into one structured result."""
    text_parts: List[str] = []
    think_parts: List[str] = []
    tc_acc: Dict[int, Dict[str, str]] = {}
    finish_reason = "stop"
    usage = {"prompt_tokens": est_input_tokens, "completion_tokens": 0}

    for ch in chunk_iter:
        if not isinstance(ch, dict):
            continue
        if isinstance(ch.get("usage"), dict):
            u = ch["usage"]
            if u.get("prompt_tokens"):
                usage["prompt_tokens"] = int(u["prompt_tokens"])
            if u.get("completion_tokens"):
                usage["completion_tokens"] = int(u["completion_tokens"])
        choices = ch.get("choices") or []
        if not choices:
            continue
        c0 = choices[0]
        if c0.get("finish_reason"):
            finish_reason = str(c0["finish_reason"])
        delta = c0.get("delta") or {}
        if delta.get("reasoning_content"):
            think_parts.append(str(delta["reasoning_content"]))
        if delta.get("content"):
            text_parts.append(str(delta["content"]))
        for tc in (delta.get("tool_calls") or []):
            if not isinstance(tc, dict):
                continue
            idx = int(tc.get("index", 0))
            slot = tc_acc.setdefault(idx, {"id": "", "name": "", "arguments": ""})
            if tc.get("id"):
                slot["id"] = str(tc["id"])
            fn = tc.get("function") or {}
            if fn.get("name"):
                slot["name"] += str(fn["name"])
            if fn.get("arguments"):
                slot["arguments"] += str(fn["arguments"])

    tool_calls: List[Dict[str, Any]] = []
    for idx in sorted(tc_acc.keys()):
        raw = tc_acc[idx]
        tool_calls.append({
            "id": raw["id"] or _gen_id("toolu"),
            "name": raw["name"] or "tool",
            "arguments_raw": raw["arguments"],
            "input": _safe_parse_json_obj(raw["arguments"]),
        })

    full_text = "".join(text_parts)
    full_think = "".join(think_parts)
    if usage["completion_tokens"] <= 0:
        usage["completion_tokens"] = max(1, (len(full_text) + len(full_think) + sum(len(t["arguments_raw"]) for t in tool_calls)) // 4)
    if tool_calls and finish_reason in ("stop", ""):
        finish_reason = "tool_calls"

    return {
        "text": full_text,
        "thinking": full_think,
        "tool_calls": tool_calls,
        "finish_reason": finish_reason,
        "usage": usage,
    }


def _map_finish_to_anthropic_stop(finish_reason: str, has_tools: bool) -> str:
    fr = (finish_reason or "").lower()
    if has_tools or fr in ("tool_calls", "function_call"):
        return "tool_use"
    if fr == "length":
        return "max_tokens"
    return "end_turn"


def build_anthropic_message_response(result: Dict[str, Any], model_name: str, msg_id: Optional[str] = None) -> Dict[str, Any]:
    """Formats a collected completion result as an exact Anthropic `/v1/messages` JSON response."""
    blocks: List[Dict[str, Any]] = []
    if result.get("thinking"):
        blocks.append({"type": "thinking", "thinking": result["thinking"]})
    if result.get("text") or not result.get("tool_calls"):
        blocks.append({"type": "text", "text": result.get("text") or ""})
    for tc in (result.get("tool_calls") or []):
        blocks.append({
            "type": "tool_use",
            "id": tc["id"],
            "name": tc["name"],
            "input": tc["input"],
        })
    u = result.get("usage") or {}
    return {
        "id": msg_id or _gen_id("msg"),
        "type": "message",
        "role": "assistant",
        "model": model_name,
        "content": blocks,
        "stop_reason": _map_finish_to_anthropic_stop(result.get("finish_reason", "stop"), bool(result.get("tool_calls"))),
        "stop_sequence": None,
        "usage": {
            "input_tokens": int(u.get("prompt_tokens") or 1),
            "output_tokens": int(u.get("completion_tokens") or 1),
        },
    }


def build_openai_completion_response(result: Dict[str, Any], model_name: str, cmpl_id: Optional[str] = None) -> Dict[str, Any]:
    """Formats a collected completion result as an exact OpenAI `/v1/chat/completions` JSON response."""
    msg: Dict[str, Any] = {"role": "assistant", "content": result.get("text") or (None if result.get("tool_calls") else "")}
    if result.get("thinking"):
        msg["reasoning_content"] = result["thinking"]
    if result.get("tool_calls"):
        msg["tool_calls"] = [
            {
                "id": tc["id"],
                "type": "function",
                "function": {"name": tc["name"], "arguments": tc["arguments_raw"] or json.dumps(tc["input"])},
            }
            for tc in result["tool_calls"]
        ]
    u = result.get("usage") or {}
    pt = int(u.get("prompt_tokens") or 1)
    ct = int(u.get("completion_tokens") or 1)
    return {
        "id": cmpl_id or _gen_id("chatcmpl"),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model_name,
        "choices": [{"index": 0, "message": msg, "finish_reason": result.get("finish_reason") or "stop"}],
        "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct},
    }


def _sse_frame(event_name: str, data_obj: Dict[str, Any]) -> str:
    return f"event: {event_name}\ndata: {json.dumps(data_obj, ensure_ascii=False)}\n\n"


def iter_anthropic_sse_events(
    chunk_iter: Iterable[Dict[str, Any]],
    model_name: str,
    input_tokens: int = 1,
    msg_id: Optional[str] = None,
) -> Iterator[str]:
    """
    Streams true Anthropic Messages API Server-Sent Events:
      message_start -> (content_block_start / content_block_delta / content_block_stop)* -> message_delta -> message_stop
    Handles thinking_delta, text_delta, and multi-tool input_json_delta seamlessly!
    """
    mid = msg_id or _gen_id("msg")
    yield _sse_frame("message_start", {
        "type": "message_start",
        "message": {
            "id": mid,
            "type": "message",
            "role": "assistant",
            "model": model_name,
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": int(input_tokens), "output_tokens": 0},
        },
    })

    next_block_idx = 0
    active_block_type: Optional[str] = None
    active_block_idx: Optional[int] = None
    tool_block_map: Dict[int, int] = {}
    has_any_tool = False
    finish_reason = "stop"
    out_chars = 0
    reported_out_toks = 0

    def _close_active():
        nonlocal active_block_type, active_block_idx
        if active_block_idx is not None:
            idx_c = active_block_idx
            active_block_type = None
            active_block_idx = None
            return _sse_frame("content_block_stop", {"type": "content_block_stop", "index": idx_c})
        return ""

    try:
        for ch in chunk_iter:
            if not isinstance(ch, dict):
                continue
            if isinstance(ch.get("usage"), dict) and ch["usage"].get("completion_tokens"):
                reported_out_toks = int(ch["usage"]["completion_tokens"])
            choices = ch.get("choices") or []
            if not choices:
                continue
            c0 = choices[0]
            if c0.get("finish_reason"):
                finish_reason = str(c0["finish_reason"])
            delta = c0.get("delta") or {}

            # 1. Thinking / reasoning delta
            th_txt = delta.get("reasoning_content") or ""
            if th_txt:
                out_chars += len(th_txt)
                if active_block_type != "thinking":
                    c_ev = _close_active()
                    if c_ev:
                        yield c_ev
                    active_block_idx = next_block_idx
                    next_block_idx += 1
                    active_block_type = "thinking"
                    yield _sse_frame("content_block_start", {
                        "type": "content_block_start",
                        "index": active_block_idx,
                        "content_block": {"type": "thinking", "thinking": ""},
                    })
                yield _sse_frame("content_block_delta", {
                    "type": "content_block_delta",
                    "index": active_block_idx,
                    "delta": {"type": "thinking_delta", "thinking": th_txt},
                })

            # 2. Text delta
            txt = delta.get("content") or ""
            if txt:
                out_chars += len(txt)
                if active_block_type != "text":
                    c_ev = _close_active()
                    if c_ev:
                        yield c_ev
                    active_block_idx = next_block_idx
                    next_block_idx += 1
                    active_block_type = "text"
                    yield _sse_frame("content_block_start", {
                        "type": "content_block_start",
                        "index": active_block_idx,
                        "content_block": {"type": "text", "text": ""},
                    })
                yield _sse_frame("content_block_delta", {
                    "type": "content_block_delta",
                    "index": active_block_idx,
                    "delta": {"type": "text_delta", "text": txt},
                })

            # 3. Tool call deltas
            for tc in (delta.get("tool_calls") or []):
                if not isinstance(tc, dict):
                    continue
                has_any_tool = True
                oai_idx = int(tc.get("index", 0))
                fn = tc.get("function") or {}
                if oai_idx not in tool_block_map:
                    c_ev = _close_active()
                    if c_ev:
                        yield c_ev
                    b_idx = next_block_idx
                    next_block_idx += 1
                    tool_block_map[oai_idx] = b_idx
                    active_block_idx = b_idx
                    active_block_type = f"tool_{oai_idx}"
                    yield _sse_frame("content_block_start", {
                        "type": "content_block_start",
                        "index": b_idx,
                        "content_block": {
                            "type": "tool_use",
                            "id": str(tc.get("id") or _gen_id("toolu")),
                            "name": str(fn.get("name") or "tool"),
                            "input": {},
                        },
                    })
                arg_frag = fn.get("arguments") or ""
                if arg_frag:
                    out_chars += len(arg_frag)
                    yield _sse_frame("content_block_delta", {
                        "type": "content_block_delta",
                        "index": tool_block_map[oai_idx],
                        "delta": {"type": "input_json_delta", "partial_json": str(arg_frag)},
                    })

        c_ev = _close_active()
        if c_ev:
            yield c_ev
        out_toks = reported_out_toks if reported_out_toks > 0 else max(1, out_chars // 4)
        yield _sse_frame("message_delta", {
            "type": "message_delta",
            "delta": {"stop_reason": _map_finish_to_anthropic_stop(finish_reason, has_any_tool), "stop_sequence": None},
            "usage": {"output_tokens": out_toks},
        })
        yield _sse_frame("message_stop", {"type": "message_stop"})
    except Exception as e:
        yield _sse_frame("error", {"type": "error", "error": {"type": "api_error", "message": f"{type(e).__name__}: {e}"}})


def iter_openai_sse_events(chunk_iter: Iterable[Dict[str, Any]], model_name: str, cmpl_id: Optional[str] = None) -> Iterator[str]:
    """Streams true OpenAI Chat Completions SSE (`data: {...}\\n\\n` + `data: [DONE]\\n\\n`)."""
    cid = cmpl_id or _gen_id("chatcmpl")
    created = int(time.time())
    sent_role = False
    try:
        for ch in chunk_iter:
            if not isinstance(ch, dict):
                continue
            choices = ch.get("choices") or []
            if not choices:
                continue
            c0 = choices[0]
            delta = dict(c0.get("delta") or {})
            if not sent_role:
                delta.setdefault("role", "assistant")
                sent_role = True
            frame = {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model_name,
                "choices": [{"index": 0, "delta": delta, "finish_reason": c0.get("finish_reason")}],
            }
            if isinstance(ch.get("usage"), dict):
                frame["usage"] = ch["usage"]
            yield f"data: {json.dumps(frame, ensure_ascii=False)}\n\n"
    except Exception as e:
        err_frame = {"error": {"message": f"{type(e).__name__}: {e}", "type": "server_error"}}
        yield f"data: {json.dumps(err_frame, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


KOBOLD_LOCAL_SAMPLER_SPECS = {
    "top_k": (int, 0, 500),
    "min_p": (float, 0.0, 1.0),
    "typical_p": (float, 0.0, 1.0),
    "tfs_z": (float, 0.0, 2.0),
    "repeat_penalty": (float, 0.5, 2.5),
    "presence_penalty": (float, -2.0, 2.0),
    "frequency_penalty": (float, -2.0, 2.0),
    "repeat_last_n": (int, -1, 8192),
    "mirostat_mode": (int, 0, 2),
    "mirostat_tau": (float, 0.0, 20.0),
    "mirostat_eta": (float, 0.0, 2.0),
    "dry_multiplier": (float, 0.0, 5.0),
    "dry_base": (float, 1.0, 4.0),
    "dry_allowed_length": (int, 0, 128),
    "dry_penalty_last_n": (int, -1, 8192),
    "xtc_probability": (float, 0.0, 1.0),
    "xtc_threshold": (float, 0.0, 1.0),
    "seed": (int, -1, 2147483647),
}


def extract_local_sampler_kwargs(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Extracts and clamps KoboldCPP / SillyTavern / llama.cpp local sampler kwargs cleanly."""
    p = payload if isinstance(payload, dict) else {}
    out: Dict[str, Any] = {}
    for key, (caster, lo, hi) in KOBOLD_LOCAL_SAMPLER_SPECS.items():
        if p.get(key) is not None:
            try:
                val = caster(p[key])
                out[key] = max(lo, min(hi, val))
            except Exception:
                continue
    if "repeat_penalty" not in out and p.get("rep_pen") is not None:
        try:
            out["repeat_penalty"] = max(0.5, min(2.5, float(p["rep_pen"])))
        except Exception:
            pass
    if isinstance(p.get("logit_bias"), dict) and p["logit_bias"]:
        out["logit_bias"] = dict(p["logit_bias"])
    if isinstance(p.get("response_format"), dict) and p["response_format"]:
        out["response_format"] = dict(p["response_format"])
    if isinstance(p.get("grammar"), str) and p["grammar"].strip():
        out["grammar"] = p["grammar"]
    return out


def build_openai_text_completion_response(
    text: str,
    model_name: str,
    *,
    prompt_tokens: int = 1,
    completion_tokens: int = 1,
    finish_reason: str = "stop",
    cmpl_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Formats a raw Text Completion result for OpenAI / SillyTavern `/v1/completions`."""
    pt = max(1, int(prompt_tokens or 1))
    ct = max(1, int(completion_tokens or 1))
    return {
        "id": cmpl_id or _gen_id("cmpl"),
        "object": "text_completion",
        "created": int(time.time()),
        "model": model_name,
        "choices": [{
            "text": str(text or ""),
            "index": 0,
            "logprobs": None,
            "finish_reason": finish_reason or "stop",
        }],
        "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct},
    }


def iter_openai_text_completion_sse(
    chunk_iter: Iterable[Dict[str, Any]],
    model_name: str,
    cmpl_id: Optional[str] = None,
) -> Iterator[str]:
    """Streams OpenAI / SillyTavern `/v1/completions` SSE (`text_completion` chunks + `[DONE]`)."""
    cid = cmpl_id or _gen_id("cmpl")
    created = int(time.time())
    try:
        for ch in chunk_iter:
            if not isinstance(ch, dict):
                continue
            choices = ch.get("choices") or []
            if not choices:
                continue
            c0 = choices[0]
            txt = c0.get("text")
            if txt is None and isinstance(c0.get("delta"), dict):
                txt = c0["delta"].get("content")
            frame = {
                "id": cid,
                "object": "text_completion",
                "created": created,
                "model": model_name,
                "choices": [{
                    "text": str(txt or ""),
                    "index": 0,
                    "logprobs": None,
                    "finish_reason": c0.get("finish_reason"),
                }],
            }
            yield f"data: {json.dumps(frame, ensure_ascii=False)}\n\n"
    except Exception as e:
        err_frame = {"error": {"message": f"{type(e).__name__}: {e}", "type": "server_error"}}
        yield f"data: {json.dumps(err_frame, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


def build_openai_embeddings_response(
    vectors: List[List[float]],
    model_name: str,
    prompt_tokens: int = 1,
) -> Dict[str, Any]:
    """Formats vectors as a standard OpenAI `/v1/embeddings` response."""
    pt = max(1, int(prompt_tokens or 1))
    return {
        "object": "list",
        "data": [
            {"object": "embedding", "embedding": vec, "index": idx}
            for idx, vec in enumerate(vectors)
        ],
        "model": model_name,
        "usage": {"prompt_tokens": pt, "total_tokens": pt},
    }


def run_protocol_self_test() -> Dict[str, Any]:
    """Fast in-process conformance verification of Anthropic & OpenAI protocol translation, tool calls, and SSE framing."""
    checks: List[Dict[str, str]] = []
    # 1. Request translation (system blocks + tools + tool_use/tool_result history)
    req = anthropic_to_openai_request({
        "model": "claude-sonnet-4-6",
        "system": [{"type": "text", "text": "Be concise."}],
        "max_tokens": 512,
        "tools": [{"name": "get_weather", "description": "Fetch weather", "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}}}],
        "tool_choice": {"type": "auto"},
        "messages": [
            {"role": "user", "content": "Weather in Posadas?"},
            {"role": "assistant", "content": [{"type": "tool_use", "id": "toolu_1", "name": "get_weather", "input": {"city": "Posadas"}}]},
            {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "28C Sunny"}]},
        ],
    })
    assert req["messages"][0]["role"] == "system" and req["messages"][0]["content"] == "Be concise."
    assert req["messages"][2]["tool_calls"][0]["function"]["name"] == "get_weather"
    assert req["messages"][3]["role"] == "tool" and req["messages"][3]["tool_call_id"] == "toolu_1"
    assert req["tools"][0]["function"]["name"] == "get_weather"
    checks.append({"name": "Anthropic -> OpenAI Request & Tool Round-Trip", "status": "PASS", "detail": "system, tool_use, tool_result & input_schema verified"})

    # 2. Anthropic SSE event sequence (thinking + text + chunked tool_use JSON)
    mock_chunks = [
        {"choices": [{"delta": {"reasoning_content": "Checking..."}, "finish_reason": None}]},
        {"choices": [{"delta": {"content": "Running tool."}, "finish_reason": None}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "call_99", "function": {"name": "read_file", "arguments": "{\"path\":"}}]}, "finish_reason": None}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": "\"main.py\"}"}}]}, "finish_reason": "tool_calls"}]},
    ]
    sse_raw = "".join(iter_anthropic_sse_events(mock_chunks, "nvidia_nim/nemotron", input_tokens=42))
    for must in ("event: message_start", "thinking_delta", "text_delta", '"type": "tool_use"', "input_json_delta", '"stop_reason": "tool_use"', "event: message_stop"):
        assert must in sse_raw, f"Missing SSE frame token: {must}"
    checks.append({"name": "Anthropic SSE Wire Framing (/v1/messages)", "status": "PASS", "detail": "message_start -> thinking -> text -> tool_use -> message_stop OK"})

    # 3. Non-streaming JSON assembly
    collected = collect_openai_stream_to_result(mock_chunks, est_input_tokens=42)
    msg_json = build_anthropic_message_response(collected, "nvidia_nim/nemotron")
    assert msg_json["stop_reason"] == "tool_use" and msg_json["content"][-1]["input"] == {"path": "main.py"}
    checks.append({"name": "Anthropic JSON Assembly & Parsed tool_use.input", "status": "PASS", "detail": "Parsed JSON input object & stop_reason=tool_use verified"})

    # 4. OpenAI SSE wire framing
    oai_sse = "".join(iter_openai_sse_events(mock_chunks, "aethervault-auto"))
    assert "chat.completion.chunk" in oai_sse and "data: [DONE]" in oai_sse
    checks.append({"name": "OpenAI SSE Wire Framing (/v1/chat/completions)", "status": "PASS", "detail": "chat.completion.chunk + [DONE] verified"})

    return {"ok": True, "checks": checks}
