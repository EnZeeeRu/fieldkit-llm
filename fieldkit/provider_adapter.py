"""
fieldkit/provider_adapter.py — Normalized BYOK Provider Adapter, Socket Cancellation & Pre-Flight Probe (AVS-860-03).

100% Portable (Windows / macOS / Linux / USB). Isolates all vendor quirks behind one canonical
streaming interface so core chat logic never parses provider-specific wire formats:
  - OpenAI-compatible (OpenAI, NVIDIA NIM, Groq, OpenRouter, DeepSeek, Cerebras, SambaNova, HF Router, Mistral)
  - Anthropic Messages API (`/v1/messages`, `x-api-key`, `anthropic-version`, `thinking_delta`, `tool_use`)
  - Google Gemini (both `/v1beta/openai` OpenAI-compat and native `:streamGenerateContent?alt=sse`)
  - Ollama (native `/api/chat` NDJSON or `/v1/chat/completions`, Host-header safe)
  - LM Studio (`/v1/chat/completions`, graceful `stream_options` fallback, `<think>` extraction)
  - KoboldCpp (`/v1/chat/completions` + async `/api/extra/abort` on Stop)

Also provides:
  - `ActiveStreamRegistry`: tracks live upstream HTTP sockets & local generators and tears them down
    in < 100 ms when the user hits Stop Generating.
  - `probe_provider_connection()`: pre-flight diagnostic probe detecting DNS errors, port collisions,
    CORS rejections, strict Host-header 403 errors (Ollama v0.40+ / Tailscale / reverse proxy), and auth issues.

CLI Self-Test: `python -m fieldkit.provider_adapter selftest`
"""
from __future__ import annotations

import http.client
import json
import re
import secrets
import socket
import sys
import threading
import time
import urllib.parse
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

try:
    import requests
    HAS_REQUESTS = True
except Exception:
    requests = None  # type: ignore[assignment]
    HAS_REQUESTS = False


# =============================================================================
# 1. ACTIVE STREAM & SOCKET CANCELLATION REGISTRY (< 100 ms Stop)
# =============================================================================
class ActiveStreamRegistry:
    """
    Tracks active upstream HTTP responses/sockets and local model stream generators.
    `abort_all()` executes in two passes:
      Pass 1 (< 5 ms): sets all abort events & force-shuts raw sockets (`SHUT_RDWR` + `close`).
      Pass 2: fires registered provider/generator abort callbacks.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._entries: Dict[str, Dict[str, Any]] = {}

    def register(
        self,
        *,
        label: str = "stream",
        abort_event: Optional[threading.Event] = None,
        on_abort: Optional[Callable[[], None]] = None,
    ) -> str:
        sid = f"str_{secrets.token_hex(6)}"
        with self._lock:
            self._entries[sid] = {
                "label": str(label or "stream"),
                "abort_event": abort_event or threading.Event(),
                "on_abort": on_abort,
                "resp": None,
                "created_at": time.monotonic(),
            }
        return sid

    def attach_response(self, sid: str, resp: Any) -> None:
        with self._lock:
            ent = self._entries.get(sid)
            if ent is not None:
                ent["resp"] = resp

    def attach_callback(self, sid: str, on_abort: Callable[[], None]) -> None:
        with self._lock:
            ent = self._entries.get(sid)
            if ent is not None:
                ent["on_abort"] = on_abort

    def unregister(self, sid: str) -> None:
        with self._lock:
            self._entries.pop(sid, None)

    def active_count(self) -> int:
        with self._lock:
            return len(self._entries)

    @staticmethod
    def _force_close_response_socket(resp: Any) -> None:
        if resp is None:
            return
        try:
            raw = getattr(resp, "raw", None)
            conn = getattr(raw, "_connection", None)
            sock = getattr(conn, "sock", None)
            if sock is None:
                fp = getattr(raw, "_fp", None)
                fp_inner = getattr(fp, "fp", fp)
                fp_raw = getattr(fp_inner, "raw", fp_inner)
                sock = getattr(fp_raw, "_sock", None)
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    sock.close()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            resp.close()
        except Exception:
            pass

    def abort_all(self) -> int:
        with self._lock:
            items = list(self._entries.values())
        count = len(items)
        # Pass 1: Signal all abort events & tear down raw HTTP sockets immediately (< 5 ms)
        for ent in items:
            ev = ent.get("abort_event")
            if isinstance(ev, threading.Event):
                ev.set()
            resp = ent.get("resp")
            if resp is not None:
                self._force_close_response_socket(resp)
        # Pass 2: Fire registered cleanup/abort callbacks
        for ent in items:
            cb = ent.get("on_abort")
            if callable(cb):
                try:
                    cb()
                except Exception:
                    pass
        return count


ACTIVE_STREAMS = ActiveStreamRegistry()


def abort_active_streams() -> int:
    """Immediately cancels all active upstream HTTP streams and local generators (< 100 ms)."""
    return ACTIVE_STREAMS.abort_all()


# =============================================================================
# 2. THINK-TAG STREAM SPLITTER (Normalizes <think> / <|think|> across all vendors)
# =============================================================================
class _ReasoningTagSplitter:
    """Incrementally splits inline `<think>...</think>` or `<|think|>...<|/think|>` into reasoning vs content."""

    _OPEN_TAGS = ("<think>", "<|think|>")
    _CLOSE_TAGS = ("</think>", "<|/think|>")

    def __init__(self) -> None:
        self.in_think = False
        self._buf = ""

    def feed(self, text: str) -> Tuple[str, str]:
        if not text:
            return "", ""
        self._buf += text
        out_content: List[str] = []
        out_reason: List[str] = []

        while self._buf:
            if not self.in_think:
                idx, tag = self._find_earliest(self._buf, self._OPEN_TAGS)
                if idx != -1:
                    if idx > 0:
                        out_content.append(self._buf[:idx])
                    self._buf = self._buf[idx + len(tag):]
                    self.in_think = True
                    continue
                safe_len = self._safe_flush_len(self._buf, self._OPEN_TAGS)
                if safe_len > 0:
                    out_content.append(self._buf[:safe_len])
                    self._buf = self._buf[safe_len:]
                break
            else:
                idx, tag = self._find_earliest(self._buf, self._CLOSE_TAGS)
                if idx != -1:
                    if idx > 0:
                        out_reason.append(self._buf[:idx])
                    self._buf = self._buf[idx + len(tag):]
                    self.in_think = False
                    continue
                safe_len = self._safe_flush_len(self._buf, self._CLOSE_TAGS)
                if safe_len > 0:
                    out_reason.append(self._buf[:safe_len])
                    self._buf = self._buf[safe_len:]
                break

        return "".join(out_content), "".join(out_reason)

    def flush(self) -> Tuple[str, str]:
        rem = self._buf
        self._buf = ""
        if not rem:
            return "", ""
        return ("", rem) if self.in_think else (rem, "")

    @staticmethod
    def _find_earliest(text: str, tags: Tuple[str, ...]) -> Tuple[int, str]:
        best_i = -1
        best_t = ""
        low = text.lower()
        for t in tags:
            i = low.find(t)
            if i != -1 and (best_i == -1 or i < best_i):
                best_i = i
                best_t = t
        return best_i, best_t

    @staticmethod
    def _safe_flush_len(text: str, tags: Tuple[str, ...]) -> int:
        max_hold = max(len(t) for t in tags) - 1
        if len(text) <= max_hold:
            low = text.lower()
            for t in tags:
                for k in range(1, min(len(low), len(t))):
                    if t.startswith(low[-k:]):
                        return len(text) - k
            return len(text)
        tail = text[-max_hold:].lower()
        for k in range(max_hold, 0, -1):
            sub = tail[-k:]
            if any(t.startswith(sub) for t in tags):
                return len(text) - k
        return len(text)


# =============================================================================
# 3. CANONICAL CHUNK BUILDER & ADAPTER BASE CLASS
# =============================================================================
def _canonical_chunk(
    *,
    content: str = "",
    reasoning: str = "",
    tool_calls: Optional[List[Dict[str, Any]]] = None,
    finish_reason: Optional[str] = None,
    usage: Optional[Dict[str, int]] = None,
    provider: str = "",
) -> Dict[str, Any]:
    delta: Dict[str, Any] = {}
    if reasoning:
        delta["reasoning_content"] = reasoning
    if content:
        delta["content"] = content
    if tool_calls:
        delta["tool_calls"] = tool_calls
    out: Dict[str, Any] = {"choices": [{"delta": delta, "finish_reason": finish_reason}]}
    if usage:
        out["usage"] = dict(usage)
    if provider:
        out["provider"] = provider
    return out


def normalize_provider_base_url(raw_url: str, *, provider: str = "") -> str:
    u = (raw_url or "").strip().rstrip("/")
    if not u:
        return ""
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    for suffix in ("/chat/completions", "/completions", "/messages", "/api/chat", "/api/generate"):
        if u.endswith(suffix):
            u = u[:-len(suffix)].rstrip("/")
            break
    p_low = str(provider or "").strip().lower()
    if p_low in ("anthropic", "ollama", "koboldcpp", "gemini_native") or (":streamGenerateContent" in raw_url):
        return u
    if not re.search(r"/v\d+(?:beta)?(?:/openai)?$", u, re.IGNORECASE):
        u = u + "/v1"
    return u


def _format_http_error(resp: Any) -> str:
    err_body = ""
    try:
        err_body = (resp.text or "")[:240]
    except Exception:
        pass
    retry_after = (resp.headers.get("Retry-After") or resp.headers.get("retry-after") or "").strip()
    ra_note = f" [retry-after={retry_after}]" if retry_after else ""
    return f"HTTP {resp.status_code}{ra_note}: {err_body}"


_OPENAI_REASONING_RE = re.compile(r"(?:^|/)(?:o1|o3|o4|gpt-5)(?:[-._]|$)", re.I)
_ANTHROPIC_REASONING_RE = re.compile(r"claude.*(?:thinking|3-7|sonnet-4|opus-4)", re.I)


def is_reasoning_model(model_name: str) -> bool:
    """Detects cloud reasoning models requiring max_completion_tokens / restricted sampler params."""
    m = str(model_name or "").strip()
    return bool(_OPENAI_REASONING_RE.search(m) or _ANTHROPIC_REASONING_RE.search(m) or "deepseek-r1" in m.lower())


def apply_reasoning_param_guard(body: Dict[str, Any], model_name: str, *, provider: str = "openai_compat") -> Dict[str, Any]:
    """Safely maps max_tokens->max_completion_tokens & strips unsupported samplers on reasoning slots."""
    m = str(model_name or body.get("model") or "").strip()
    p_low = str(provider or "").strip().lower()
    if p_low != "anthropic" and _OPENAI_REASONING_RE.search(m):
        if "max_tokens" in body and "max_completion_tokens" not in body:
            body["max_completion_tokens"] = body.pop("max_tokens")
        for drop_k in ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "presence_penalty", "frequency_penalty"):
            body.pop(drop_k, None)
    elif p_low == "anthropic" and isinstance(body.get("thinking"), dict) and body["thinking"].get("type") == "enabled":
        body["temperature"] = 1.0
        body.pop("top_p", None)
    return body


def check_byok_usd_budget(spent_usd: float, soft_cap_usd: float = 0.0, hard_cap_usd: float = 0.0) -> Dict[str, Any]:
    """Evaluates soft-warn / hard-stop USD spend guards for paid BYOK slots (ECO-03)."""
    spent = max(0.0, float(spent_usd or 0.0))
    soft_c = max(0.0, float(soft_cap_usd or 0.0))
    hard_c = max(0.0, float(hard_cap_usd or 0.0))
    if hard_c > 0.0 and spent >= hard_c:
        return {"ok": False, "level": "hard_stop", "spent_usd": round(spent, 4), "hard_cap_usd": hard_c,
                "message": f"BYOK hard USD cap reached (${spent:.2f} / ${hard_c:.2f})."}
    if soft_c > 0.0 and spent >= soft_c:
        return {"ok": True, "level": "soft_warn", "spent_usd": round(spent, 4), "soft_cap_usd": soft_c,
                "message": f"BYOK soft USD budget warning (${spent:.2f} / ${soft_c:.2f})."}
    return {"ok": True, "level": "ok", "spent_usd": round(spent, 4)}


class BaseProviderAdapter:
    name: str = "openai_compat"

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        raise NotImplementedError

    @staticmethod
    def _is_aborted(abort_event: Optional[threading.Event], stop_check: Optional[Callable[[], bool]]) -> bool:
        if abort_event is not None and abort_event.is_set():
            return True
        if callable(stop_check):
            try:
                if stop_check():
                    return True
            except Exception:
                pass
        return False


class OpenAICompatAdapter(BaseProviderAdapter):
    """Handles OpenAI, NVIDIA NIM, Groq, OpenRouter, DeepSeek, Cerebras, SambaNova, HF Router, Mistral, LM Studio."""

    name = "openai_compat"

    def __init__(self, *, allow_stream_options: bool = True, adapter_name: str = "openai_compat") -> None:
        self.allow_stream_options = bool(allow_stream_options)
        self.name = adapter_name

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        if not HAS_REQUESTS:
            raise RuntimeError("The 'requests' library is required for BYOK HTTP streaming.")
        base_url = normalize_provider_base_url(slot.get("base_url", ""), provider=self.name)
        url = f"{base_url}/chat/completions"
        auth_type = (slot.get("auth_type") or "bearer").lower()
        headers = {"Content-Type": "application/json"}
        if api_key:
            if auth_type == "x-api-key":
                headers["x-api-key"] = api_key
            elif auth_type != "none":
                headers["Authorization"] = f"Bearer {api_key}"

        body: Dict[str, Any] = {
            "model": slot.get("model") or "gpt-4o-mini",
            "messages": messages,
            "temperature": float(temperature),
            "top_p": float(top_p),
            "stream": True,
        }
        if self.allow_stream_options:
            body["stream_options"] = {"include_usage": True}
        if int(max_tokens or 0) > 0:
            body["max_tokens"] = int(max_tokens)
        apply_reasoning_param_guard(body, str(body.get("model") or ""), provider=self.name)
        if stop:
            body["stop"] = list(stop)[:4]
        if tools:
            body["tools"] = tools
            body["tool_choice"] = tool_choice or "auto"

        reg = registry or ACTIVE_STREAMS
        ev = abort_event or threading.Event()
        sid = reg.register(label=f"{self.name}:{slot.get('model', '')}", abort_event=ev)

        prompt_chars = sum(len(str(m.get("content", ""))) for m in messages)
        reply_chars = 0
        rep_p_toks = 0
        rep_c_toks = 0
        resp_headers: Dict[str, str] = {}
        http_ok = False
        splitter = _ReasoningTagSplitter()
        resp = None

        try:
            resp = requests.post(url, headers=headers, json=body, stream=True, timeout=timeout)
            reg.attach_response(sid, resp)

            if resp.status_code == 400 and "stream_options" in body:
                err_probe = ""
                try:
                    err_probe = (resp.text or "")[:300].lower()
                except Exception:
                    pass
                if any(k in err_probe for k in ("stream_options", "extra_forbidden", "unknown field", "unrecognized")):
                    resp.close()
                    body.pop("stream_options", None)
                    resp = requests.post(url, headers=headers, json=body, stream=True, timeout=timeout)
                    reg.attach_response(sid, resp)

            if resp.status_code != 200:
                raise RuntimeError(_format_http_error(resp))

            resp_headers = dict(resp.headers)
            http_ok = True
            for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
                if self._is_aborted(ev, stop_check):
                    break
                if not raw_line:
                    continue
                line = raw_line.strip()
                if not line.startswith("data:"):
                    continue
                payload_str = line[5:].strip()
                if payload_str == "[DONE]":
                    break
                try:
                    obj = json.loads(payload_str)
                except Exception:
                    continue
                usage = obj.get("usage")
                if isinstance(usage, dict):
                    rep_p_toks = int(usage.get("prompt_tokens") or rep_p_toks)
                    rep_c_toks = int(usage.get("completion_tokens") or rep_c_toks)
                choices = obj.get("choices") or []
                if choices:
                    delta_obj = choices[0].get("delta") or {}
                    fin_reason = choices[0].get("finish_reason")
                    raw_txt = delta_obj.get("content") or ""
                    r_txt = delta_obj.get("reasoning_content") or delta_obj.get("reasoning") or ""
                    tc_deltas = delta_obj.get("tool_calls") or None

                    c_txt, split_r = splitter.feed(raw_txt) if raw_txt else ("", "")
                    merged_r = (r_txt + split_r) if (r_txt or split_r) else ""
                    if c_txt or merged_r or tc_deltas or fin_reason:
                        reply_chars += len(c_txt) + len(merged_r)
                        u_out = {"prompt_tokens": rep_p_toks, "completion_tokens": rep_c_toks} if (rep_p_toks or rep_c_toks) else None
                        yield _canonical_chunk(
                            content=c_txt,
                            reasoning=merged_r,
                            tool_calls=tc_deltas,
                            finish_reason=fin_reason,
                            usage=u_out,
                            provider=self.name,
                        )
            fl_c, fl_r = splitter.flush()
            if (fl_c or fl_r) and not self._is_aborted(ev, stop_check):
                reply_chars += len(fl_c) + len(fl_r)
                yield _canonical_chunk(content=fl_c, reasoning=fl_r, provider=self.name)
        except Exception:
            if not self._is_aborted(ev, stop_check):
                raise
        finally:
            reg.unregister(sid)
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            if http_ok and callable(usage_callback):
                final_p = rep_p_toks if rep_p_toks > 0 else max(1, prompt_chars // 4)
                final_c = rep_c_toks if rep_c_toks > 0 else max(1, reply_chars // 4)
                try:
                    usage_callback(final_p, final_c, resp_headers)
                except Exception:
                    pass


class AnthropicAdapter(BaseProviderAdapter):
    """Native Anthropic `/v1/messages` adapter isolating system separation, thinking blocks, and tool_use SSE."""

    name = "anthropic"

    @staticmethod
    def _convert_messages(messages: List[Dict[str, Any]]) -> Tuple[str, List[Dict[str, Any]]]:
        sys_parts: List[str] = []
        out_msgs: List[Dict[str, Any]] = []
        for m in messages:
            role = str(m.get("role") or "user").lower()
            content = m.get("content")
            text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
            if role == "system":
                if text.strip():
                    sys_parts.append(text.strip())
                continue
            if role == "tool":
                out_msgs.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": str(m.get("tool_call_id") or "tool_0"),
                        "content": text,
                    }],
                })
                continue
            a_role = "assistant" if role == "assistant" else "user"
            if out_msgs and out_msgs[-1]["role"] == a_role and isinstance(out_msgs[-1]["content"], str):
                out_msgs[-1]["content"] += "\n" + text
            else:
                out_msgs.append({"role": a_role, "content": text})
        if not out_msgs:
            out_msgs = [{"role": "user", "content": "Hello"}]
        return "\n\n".join(sys_parts), out_msgs

    @staticmethod
    def _convert_tools(tools: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for t in (tools or []):
            fn = t.get("function") if isinstance(t, dict) and t.get("type") == "function" else t
            if not isinstance(fn, dict) or not fn.get("name"):
                continue
            out.append({
                "name": str(fn["name"]),
                "description": str(fn.get("description") or ""),
                "input_schema": fn.get("parameters") or {"type": "object", "properties": {}},
            })
        return out

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        if not HAS_REQUESTS:
            raise RuntimeError("The 'requests' library is required for Anthropic HTTP streaming.")
        base_url = normalize_provider_base_url(slot.get("base_url") or "https://api.anthropic.com", provider="anthropic")
        url = f"{base_url}/messages" if base_url.endswith("/v1") else f"{base_url}/v1/messages"

        headers = {
            "Content-Type": "application/json",
            "anthropic-version": str(slot.get("anthropic_version") or "2023-06-01"),
        }
        if api_key:
            headers["x-api-key"] = api_key

        sys_prompt, conv_msgs = self._convert_messages(messages)
        body: Dict[str, Any] = {
            "model": slot.get("model") or "claude-3-5-sonnet-latest",
            "max_tokens": max(64, int(max_tokens or 1024)),
            "temperature": float(temperature),
            "messages": conv_msgs,
            "stream": True,
        }
        if sys_prompt:
            body["system"] = sys_prompt
        if stop:
            body["stop_sequences"] = list(stop)[:4]
        ant_tools = self._convert_tools(tools)
        if ant_tools:
            body["tools"] = ant_tools
        apply_reasoning_param_guard(body, str(body.get("model") or ""), provider="anthropic")

        reg = registry or ACTIVE_STREAMS
        ev = abort_event or threading.Event()
        sid = reg.register(label=f"anthropic:{body['model']}", abort_event=ev)

        prompt_chars = sum(len(str(m.get("content", ""))) for m in messages)
        reply_chars = 0
        rep_p_toks = 0
        rep_c_toks = 0
        resp_headers: Dict[str, str] = {}
        http_ok = False
        resp = None
        tc_index = -1

        try:
            resp = requests.post(url, headers=headers, json=body, stream=True, timeout=timeout)
            reg.attach_response(sid, resp)
            if resp.status_code != 200:
                raise RuntimeError(_format_http_error(resp))

            resp_headers = dict(resp.headers)
            http_ok = True
            for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
                if self._is_aborted(ev, stop_check):
                    break
                if not raw_line:
                    continue
                line = raw_line.strip()
                if not line.startswith("data:"):
                    continue
                payload_str = line[5:].strip()
                if not payload_str or payload_str == "[DONE]":
                    continue
                try:
                    obj = json.loads(payload_str)
                except Exception:
                    continue
                ev_type = str(obj.get("type") or "")
                if ev_type == "message_start":
                    u = (obj.get("message") or {}).get("usage") or {}
                    rep_p_toks = int(u.get("input_tokens") or rep_p_toks)
                elif ev_type == "content_block_start":
                    cb = obj.get("content_block") or {}
                    if cb.get("type") == "tool_use":
                        tc_index += 1
                        yield _canonical_chunk(
                            tool_calls=[{
                                "index": tc_index,
                                "id": str(cb.get("id") or f"call_{tc_index}"),
                                "type": "function",
                                "function": {"name": str(cb.get("name") or ""), "arguments": ""},
                            }],
                            provider=self.name,
                        )
                elif ev_type == "content_block_delta":
                    delta = obj.get("delta") or {}
                    dtype = str(delta.get("type") or "")
                    if dtype == "text_delta":
                        txt = str(delta.get("text") or "")
                        if txt:
                            reply_chars += len(txt)
                            yield _canonical_chunk(content=txt, provider=self.name)
                    elif dtype == "thinking_delta":
                        th = str(delta.get("thinking") or "")
                        if th:
                            reply_chars += len(th)
                            yield _canonical_chunk(reasoning=th, provider=self.name)
                    elif dtype == "input_json_delta":
                        pj = str(delta.get("partial_json") or "")
                        if pj and tc_index >= 0:
                            yield _canonical_chunk(
                                tool_calls=[{"index": tc_index, "function": {"arguments": pj}}],
                                provider=self.name,
                            )
                elif ev_type == "message_delta":
                    u = obj.get("usage") or {}
                    rep_c_toks = int(u.get("output_tokens") or rep_c_toks)
                    stop_r = (obj.get("delta") or {}).get("stop_reason")
                    fin = "tool_calls" if stop_r == "tool_use" else ("length" if stop_r == "max_tokens" else "stop")
                    yield _canonical_chunk(
                        finish_reason=fin,
                        usage={"prompt_tokens": rep_p_toks, "completion_tokens": rep_c_toks},
                        provider=self.name,
                    )
                elif ev_type == "message_stop":
                    break
        except Exception:
            if not self._is_aborted(ev, stop_check):
                raise
        finally:
            reg.unregister(sid)
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            if http_ok and callable(usage_callback):
                final_p = rep_p_toks if rep_p_toks > 0 else max(1, prompt_chars // 4)
                final_c = rep_c_toks if rep_c_toks > 0 else max(1, reply_chars // 4)
                try:
                    usage_callback(final_p, final_c, resp_headers)
                except Exception:
                    pass


class GeminiNativeAdapter(BaseProviderAdapter):
    """Native Google Gemini `:streamGenerateContent?alt=sse` adapter (translating thought parts & functionCall)."""

    name = "gemini_native"

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        if not HAS_REQUESTS:
            raise RuntimeError("The 'requests' library is required for Gemini HTTP streaming.")
        base_url = (slot.get("base_url") or "https://generativelanguage.googleapis.com/v1beta").strip().rstrip("/")
        model = str(slot.get("model") or "gemini-2.5-flash").strip()
        if ":streamGenerateContent" in base_url:
            url = base_url
        else:
            url = f"{base_url}/models/{model}:streamGenerateContent?alt=sse"
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["x-goog-api-key"] = api_key

        sys_parts: List[str] = []
        contents: List[Dict[str, Any]] = []
        for m in messages:
            role = str(m.get("role") or "user").lower()
            txt = str(m.get("content") or "")
            if role == "system":
                if txt.strip():
                    sys_parts.append(txt.strip())
                continue
            g_role = "model" if role == "assistant" else "user"
            contents.append({"role": g_role, "parts": [{"text": txt}]})
        if not contents:
            contents = [{"role": "user", "parts": [{"text": "Hello"}]}]

        body: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": float(temperature),
                "topP": float(top_p),
                "maxOutputTokens": max(64, int(max_tokens or 1024)),
            },
        }
        if sys_parts:
            body["systemInstruction"] = {"parts": [{"text": "\n\n".join(sys_parts)}]}
        if stop:
            body["generationConfig"]["stopSequences"] = list(stop)[:4]

        reg = registry or ACTIVE_STREAMS
        ev = abort_event or threading.Event()
        sid = reg.register(label=f"gemini:{model}", abort_event=ev)

        prompt_chars = sum(len(str(m.get("content", ""))) for m in messages)
        reply_chars = 0
        rep_p_toks = 0
        rep_c_toks = 0
        resp_headers: Dict[str, str] = {}
        http_ok = False
        resp = None

        try:
            resp = requests.post(url, headers=headers, json=body, stream=True, timeout=timeout)
            reg.attach_response(sid, resp)
            if resp.status_code != 200:
                raise RuntimeError(_format_http_error(resp))
            resp_headers = dict(resp.headers)
            http_ok = True
            for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
                if self._is_aborted(ev, stop_check):
                    break
                if not raw_line:
                    continue
                line = raw_line.strip()
                if not line.startswith("data:"):
                    continue
                payload_str = line[5:].strip()
                if not payload_str or payload_str == "[DONE]":
                    continue
                try:
                    obj = json.loads(payload_str)
                except Exception:
                    continue
                um = obj.get("usageMetadata") or {}
                if um:
                    rep_p_toks = int(um.get("promptTokenCount") or rep_p_toks)
                    rep_c_toks = int(um.get("candidatesTokenCount") or rep_c_toks)
                cands = obj.get("candidates") or []
                if cands:
                    c0 = cands[0]
                    parts = (c0.get("content") or {}).get("parts") or []
                    fin_raw = c0.get("finishReason")
                    fin = "stop" if fin_raw == "STOP" else ("length" if fin_raw == "MAX_TOKENS" else None)
                    for p in parts:
                        if p.get("thought") and p.get("text"):
                            th = str(p["text"])
                            reply_chars += len(th)
                            yield _canonical_chunk(reasoning=th, provider=self.name)
                        elif p.get("text"):
                            txt = str(p["text"])
                            reply_chars += len(txt)
                            yield _canonical_chunk(content=txt, provider=self.name)
                        elif p.get("functionCall"):
                            fc = p["functionCall"]
                            yield _canonical_chunk(
                                tool_calls=[{
                                    "index": 0,
                                    "id": f"call_{secrets.token_hex(4)}",
                                    "type": "function",
                                    "function": {
                                        "name": str(fc.get("name") or ""),
                                        "arguments": json.dumps(fc.get("args") or {}, ensure_ascii=False),
                                    },
                                }],
                                provider=self.name,
                            )
                    if fin:
                        yield _canonical_chunk(
                            finish_reason=fin,
                            usage={"prompt_tokens": rep_p_toks, "completion_tokens": rep_c_toks},
                            provider=self.name,
                        )
        except Exception:
            if not self._is_aborted(ev, stop_check):
                raise
        finally:
            reg.unregister(sid)
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            if http_ok and callable(usage_callback):
                final_p = rep_p_toks if rep_p_toks > 0 else max(1, prompt_chars // 4)
                final_c = rep_c_toks if rep_c_toks > 0 else max(1, reply_chars // 4)
                try:
                    usage_callback(final_p, final_c, resp_headers)
                except Exception:
                    pass


class OllamaAdapter(BaseProviderAdapter):
    """Handles Ollama both via OpenAI-compat `/v1/chat/completions` and native `/api/chat` NDJSON."""

    name = "ollama"

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        raw_base = (slot.get("base_url") or "http://127.0.0.1:11434").strip().rstrip("/")
        if raw_base.endswith("/v1") or "/v1/" in raw_base:
            oa = OpenAICompatAdapter(allow_stream_options=False, adapter_name="ollama")
            yield from oa.stream_chat(
                slot, api_key, messages,
                max_tokens=max_tokens, temperature=temperature, top_p=top_p, stop=stop,
                tools=tools, tool_choice=tool_choice, abort_event=abort_event,
                stop_check=stop_check, usage_callback=usage_callback, registry=registry, timeout=timeout,
            )
            return

        if not HAS_REQUESTS:
            raise RuntimeError("The 'requests' library is required for Ollama HTTP streaming.")
        base_clean = normalize_provider_base_url(raw_base, provider="ollama")
        url = f"{base_clean}/api/chat"
        headers = {"Content-Type": "application/json"}
        if api_key and (slot.get("auth_type") or "none").lower() != "none":
            headers["Authorization"] = f"Bearer {api_key}"

        body: Dict[str, Any] = {
            "model": slot.get("model") or "llama3.2",
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": float(temperature),
                "top_p": float(top_p),
                "num_predict": max(64, int(max_tokens or 1024)),
            },
        }
        if stop:
            body["options"]["stop"] = list(stop)[:4]
        if tools:
            body["tools"] = tools

        reg = registry or ACTIVE_STREAMS
        ev = abort_event or threading.Event()
        sid = reg.register(label=f"ollama:{body['model']}", abort_event=ev)

        prompt_chars = sum(len(str(m.get("content", ""))) for m in messages)
        reply_chars = 0
        rep_p_toks = 0
        rep_c_toks = 0
        resp_headers: Dict[str, str] = {}
        http_ok = False
        splitter = _ReasoningTagSplitter()
        resp = None

        try:
            resp = requests.post(url, headers=headers, json=body, stream=True, timeout=timeout)
            reg.attach_response(sid, resp)
            if resp.status_code != 200:
                raise RuntimeError(_format_http_error(resp))
            resp_headers = dict(resp.headers)
            http_ok = True
            for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
                if self._is_aborted(ev, stop_check):
                    break
                if not raw_line:
                    continue
                try:
                    obj = json.loads(raw_line)
                except Exception:
                    continue
                msg = obj.get("message") or {}
                raw_txt = str(msg.get("content") or "")
                th_txt = str(msg.get("thinking") or "")
                tc = msg.get("tool_calls") or None
                c_txt, split_r = splitter.feed(raw_txt) if raw_txt else ("", "")
                merged_r = th_txt + split_r
                done = bool(obj.get("done", False))
                if done:
                    rep_p_toks = int(obj.get("prompt_eval_count") or rep_p_toks)
                    rep_c_toks = int(obj.get("eval_count") or rep_c_toks)
                if c_txt or merged_r or tc or done:
                    reply_chars += len(c_txt) + len(merged_r)
                    u_out = {"prompt_tokens": rep_p_toks, "completion_tokens": rep_c_toks} if done else None
                    yield _canonical_chunk(
                        content=c_txt,
                        reasoning=merged_r,
                        tool_calls=tc,
                        finish_reason=("stop" if done else None),
                        usage=u_out,
                        provider=self.name,
                    )
                if done:
                    break
        except Exception:
            if not self._is_aborted(ev, stop_check):
                raise
        finally:
            reg.unregister(sid)
            if resp is not None:
                try:
                    resp.close()
                except Exception:
                    pass
            if http_ok and callable(usage_callback):
                final_p = rep_p_toks if rep_p_toks > 0 else max(1, prompt_chars // 4)
                final_c = rep_c_toks if rep_c_toks > 0 else max(1, reply_chars // 4)
                try:
                    usage_callback(final_p, final_c, resp_headers)
                except Exception:
                    pass


class KoboldCppAdapter(BaseProviderAdapter):
    """Handles KoboldCpp via `/v1/chat/completions` and fires async `/api/extra/abort` immediately on Stop."""

    name = "koboldcpp"

    def stream_chat(
        self,
        slot: Dict[str, Any],
        api_key: str,
        messages: List[Dict[str, Any]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.78,
        top_p: float = 0.95,
        stop: Optional[List[str]] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
        abort_event: Optional[threading.Event] = None,
        stop_check: Optional[Callable[[], bool]] = None,
        usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
        registry: Optional[ActiveStreamRegistry] = None,
        timeout: Tuple[float, float] = (10.0, 90.0),
    ) -> Iterator[Dict[str, Any]]:
        raw_base = (slot.get("base_url") or "http://127.0.0.1:5001/v1").strip().rstrip("/")
        parsed_kb = urllib.parse.urlparse(raw_base if raw_base.startswith(("http://", "https://")) else f"http://{raw_base}")
        origin_url = f"{parsed_kb.scheme}://{parsed_kb.netloc}" if parsed_kb.netloc else raw_base

        def _fire_kobold_abort() -> None:
            if not HAS_REQUESTS:
                return
            def _bg():
                try:
                    requests.post(f"{origin_url}/api/extra/abort", json={}, timeout=(0.5, 0.5))
                except Exception:
                    pass
            threading.Thread(target=_bg, daemon=True).start()

        reg = registry or ACTIVE_STREAMS
        ev = abort_event or threading.Event()
        kb_sid = reg.register(label="koboldcpp:abort_hook", abort_event=ev, on_abort=_fire_kobold_abort)
        try:
            oa = OpenAICompatAdapter(allow_stream_options=False, adapter_name="koboldcpp")
            yield from oa.stream_chat(
                slot, api_key, messages,
                max_tokens=max_tokens, temperature=temperature, top_p=top_p, stop=stop,
                tools=tools, tool_choice=tool_choice, abort_event=ev,
                stop_check=stop_check, usage_callback=usage_callback, registry=reg, timeout=timeout,
            )
        finally:
            reg.unregister(kb_sid)


def resolve_provider_adapter(slot: Dict[str, Any]) -> BaseProviderAdapter:
    """Selects the dedicated provider adapter from slot provider key, auth_type, or base_url."""
    prov = str(slot.get("provider") or "").strip().lower()
    url = str(slot.get("base_url") or "").strip().lower()
    auth = str(slot.get("auth_type") or "").strip().lower()

    if prov in ("anthropic", "claude") or "api.anthropic.com" in url or url.endswith("/messages") or (auth == "x-api-key" and "anthropic" in url):
        return AnthropicAdapter()
    if prov in ("gemini_native",) or ("generativelanguage.googleapis.com" in url and "/openai" not in url):
        return GeminiNativeAdapter()
    if prov == "ollama" or ":11434" in url or "/api/chat" in url:
        return OllamaAdapter()
    if prov in ("lm_studio", "lmstudio") or ":1234" in url:
        return OpenAICompatAdapter(allow_stream_options=False, adapter_name="lm_studio")
    if prov in ("koboldcpp", "kobold") or ":5001" in url:
        return KoboldCppAdapter()
    return OpenAICompatAdapter(allow_stream_options=True, adapter_name=(prov or "openai_compat"))


def stream_provider_slot(
    slot: Dict[str, Any],
    api_key: str,
    messages: List[Dict[str, Any]],
    *,
    max_tokens: int = 1024,
    temperature: float = 0.78,
    top_p: float = 0.95,
    stop: Optional[List[str]] = None,
    tools: Optional[List[Dict[str, Any]]] = None,
    tool_choice: Optional[str] = None,
    abort_event: Optional[threading.Event] = None,
    stop_check: Optional[Callable[[], bool]] = None,
    usage_callback: Optional[Callable[[int, int, Dict[str, str]], None]] = None,
    registry: Optional[ActiveStreamRegistry] = None,
    timeout: Tuple[float, float] = (10.0, 90.0),
) -> Iterator[Dict[str, Any]]:
    """Single canonical entry point used by assistant_server.py to stream any BYOK / local provider."""
    adapter = resolve_provider_adapter(slot)
    yield from adapter.stream_chat(
        slot,
        api_key,
        messages,
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
        stop=stop,
        tools=tools,
        tool_choice=tool_choice,
        abort_event=abort_event,
        stop_check=stop_check,
        usage_callback=usage_callback,
        registry=registry,
        timeout=timeout,
    )


# =============================================================================
# 4. LOCALHOST / HOST-HEADER / CORS / PORT-COLLISION PRE-FLIGHT PROBE
# =============================================================================
def probe_provider_connection(
    base_url: str,
    *,
    provider: str = "",
    api_key: str = "",
    auth_type: str = "bearer",
    origin: str = "http://127.0.0.1:8000",
    custom_host_header: str = "",
    timeout_sec: float = 4.0,
) -> Dict[str, Any]:
    """
    Pre-flight connection probe diagnosing:
      1. DNS resolution failures
      2. TCP connect refused / timeout
      3. Strict Host-header 403 Forbidden rejections (Ollama v0.40+ / Tailscale / reverse proxies)
      4. CORS preflight rejections / missing Access-Control-Allow-Origin
      5. Port collisions (non-LLM service answering HTML/unrelated banner on the target port)
      6. Auth failures (401/403 invalid API key) and live model discovery
    """
    raw = str(base_url or "").strip()
    if not raw:
        return {
            "ok": False,
            "diagnosis": "invalid_url",
            "message": "Base URL is empty.",
            "remediation": "Enter a valid http:// or https:// endpoint URL (e.g. http://127.0.0.1:11434/v1).",
            "checks": [],
        }
    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw
    parsed = urllib.parse.urlparse(raw)
    host = parsed.hostname or ""
    scheme = parsed.scheme.lower()
    port = parsed.port or (443 if scheme == "https" else 80)
    is_local = host in ("127.0.0.1", "localhost", "::1") or host.endswith(".local") or host.startswith(("10.", "192.168.", "100."))
    checks: List[Dict[str, Any]] = []

    t0 = time.monotonic()
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        resolved_ip = infos[0][4][0] if infos else host
        checks.append({"step": "dns", "ok": True, "detail": f"Resolved {host} -> {resolved_ip}"})
    except Exception as exc:
        return {
            "ok": False,
            "diagnosis": "dns_failure",
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"DNS lookup failed for '{host}': {exc}",
            "remediation": (
                f"Verify hostname '{host}'. For local runners use http://127.0.0.1:{port}; "
                "for Tailscale MagicDNS ensure Tailscale is connected and DNS is enabled."
            ),
            "checks": [{"step": "dns", "ok": False, "detail": str(exc)}],
        }

    try:
        sock = socket.create_connection((host, port), timeout=timeout_sec)
        sock.close()
        checks.append({"step": "tcp", "ok": True, "detail": f"TCP {host}:{port} reachable"})
    except Exception as exc:
        return {
            "ok": False,
            "diagnosis": "port_unreachable",
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"Cannot open TCP connection to {host}:{port} ({exc}).",
            "remediation": (
                f"Start your local server on port {port} (Ollama: 11434, LM Studio: 1234, KoboldCpp: 5001) "
                "or verify Windows Firewall / LAN bind address (e.g. OLLAMA_HOST=0.0.0.0)."
            ),
            "checks": checks + [{"step": "tcp", "ok": False, "detail": str(exc)}],
        }

    p_low = str(provider or "").strip().lower()
    base_path = parsed.path.rstrip("/")
    if p_low == "ollama" and not base_path.endswith("/v1"):
        probe_path = f"{base_path}/api/tags" if base_path else "/api/tags"
    elif p_low == "anthropic":
        probe_path = f"{base_path}/models" if base_path.endswith("/v1") else f"{base_path}/v1/models"
    else:
        probe_path = f"{base_path}/models" if base_path.endswith("/v1") else (f"{base_path}/models" if "/v1" in base_path else f"{base_path}/v1/models")

    def _raw_http(method: str, path: str, hdrs: Dict[str, str]) -> Tuple[int, Dict[str, str], str]:
        conn_cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
        conn = conn_cls(host, port, timeout=timeout_sec)
        try:
            conn.request(method, path, headers=hdrs)
            r = conn.getresponse()
            raw_body = r.read(4096).decode("utf-8", errors="replace")
            r_hdrs = {k.lower(): v for k, v in r.getheaders()}
            return int(r.status), r_hdrs, raw_body
        finally:
            conn.close()

    req_hdrs: Dict[str, str] = {"Accept": "application/json", "User-Agent": "AetherVault-PreFlight/8.6.0"}
    if custom_host_header.strip():
        req_hdrs["Host"] = custom_host_header.strip()
    if origin:
        req_hdrs["Origin"] = origin
    if api_key:
        if auth_type.lower() == "x-api-key" or p_low == "anthropic":
            req_hdrs["x-api-key"] = api_key
            if p_low == "anthropic":
                req_hdrs["anthropic-version"] = "2023-06-01"
        elif auth_type.lower() != "none":
            req_hdrs["Authorization"] = f"Bearer {api_key}"

    try:
        st_code, r_hdrs, r_body = _raw_http("GET", probe_path, req_hdrs)
    except Exception as exc:
        return {
            "ok": False,
            "diagnosis": "http_protocol_error",
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"Port {port} accepted TCP but failed HTTP handshake ({exc}) — likely a non-HTTP port collision.",
            "remediation": f"Another non-HTTP service is bound to {host}:{port}. Change the LLM runner port or stop the conflicting process.",
            "checks": checks + [{"step": "http_get", "ok": False, "detail": str(exc)}],
        }

    body_low = r_body.lower()
    if st_code == 403 and (
        "host" in body_low
        or "origin" in body_low
        or "forbidden" in body_low
        or custom_host_header
        or is_local
    ):
        retry_ok = False
        try:
            st_retry, _, _ = _raw_http("GET", probe_path, {**req_hdrs, "Host": f"localhost:{port}"})
            retry_ok = st_retry in (200, 401)
        except Exception:
            retry_ok = False
        if retry_ok or "host" in body_low or "origin" in body_low:
            return {
                "ok": False,
                "diagnosis": "host_header_403",
                "http_status": st_code,
                "host": host,
                "port": port,
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "message": f"Server at {host}:{port} returned HTTP 403 due to strict Host/Origin header validation.",
                "remediation": (
                    "For Ollama (v0.40+) / Tailscale / reverse proxies: set OLLAMA_ORIGINS='*' (or your Studio origin) "
                    "and ensure your reverse proxy rewrites `Host: localhost:11434`, or connect directly via http://127.0.0.1."
                ),
                "checks": checks + [{"step": "host_header", "ok": False, "status": st_code, "retry_localhost_ok": retry_ok}],
            }

    cors_status = None
    cors_ok = True
    cors_detail = "Not required for server-side call"
    if origin:
        try:
            opt_hdrs = {
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            }
            if custom_host_header.strip():
                opt_hdrs["Host"] = custom_host_header.strip()
            c_st, c_hdrs, _ = _raw_http("OPTIONS", probe_path, opt_hdrs)
            cors_status = c_st
            acao = c_hdrs.get("access-control-allow-origin", "")
            if c_st == 403 or (c_st in (200, 204) and acao and acao not in ("*", origin)):
                cors_ok = False
                cors_detail = f"OPTIONS returned HTTP {c_st} (Access-Control-Allow-Origin={acao!r})"
            else:
                cors_detail = f"OPTIONS HTTP {c_st} (ACAO={acao or 'none'})"
        except Exception as exc:
            cors_detail = f"OPTIONS probe skipped ({exc})"
    checks.append({"step": "cors_preflight", "ok": cors_ok, "status": cors_status, "detail": cors_detail})

    if not cors_ok:
        return {
            "ok": False,
            "diagnosis": "cors_rejected",
            "http_status": cors_status,
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"CORS preflight rejected for Origin '{origin}' ({cors_detail}).",
            "remediation": (
                f"Allow '{origin}' in your runner's CORS policy (e.g. set OLLAMA_ORIGINS='{origin}' "
                "or enable CORS in LM Studio / reverse proxy)."
            ),
            "checks": checks,
        }

    ct_hdr = r_hdrs.get("content-type", "").lower()
    if st_code == 404 or ("text/html" in ct_hdr and "<html" in body_low):
        return {
            "ok": False,
            "diagnosis": "port_collision_or_wrong_path",
            "http_status": st_code,
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"Service on {host}:{port} responded HTTP {st_code} ({ct_hdr or 'unknown'}) on {probe_path} — possible port collision or wrong base URL.",
            "remediation": (
                f"Another web app may already occupy port {port}, or the base URL is missing '/v1'. "
                "Check running services on this port and confirm the provider's API base path."
            ),
            "checks": checks + [{"step": "http_get", "ok": False, "status": st_code, "content_type": ct_hdr}],
        }

    if st_code == 401:
        return {
            "ok": False,
            "diagnosis": "auth_invalid",
            "http_status": 401,
            "host": host,
            "port": port,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "message": f"Endpoint {host}:{port} is reachable, but rejected credentials with HTTP 401 Unauthorized.",
            "remediation": "Verify your API key and auth header mode (Bearer vs x-api-key) in the Smart API Vault.",
            "checks": checks + [{"step": "auth", "ok": False, "status": 401}],
        }

    models_found: List[str] = []
    try:
        parsed_j = json.loads(r_body)
        if isinstance(parsed_j, dict):
            for item in (parsed_j.get("data") or parsed_j.get("models") or []):
                if isinstance(item, dict):
                    mid = str(item.get("id") or item.get("name") or "").strip()
                    if mid:
                        models_found.append(mid)
    except Exception:
        pass
    checks.append({"step": "http_get", "ok": (200 <= st_code < 300), "status": st_code, "models_found": len(models_found)})

    return {
        "ok": 200 <= st_code < 300,
        "diagnosis": "healthy" if (200 <= st_code < 300) else f"http_{st_code}",
        "http_status": st_code,
        "host": host,
        "port": port,
        "adapter": resolve_provider_adapter({"provider": provider, "base_url": base_url, "auth_type": auth_type}).name,
        "models": models_found[:30],
        "elapsed_ms": int((time.monotonic() - t0) * 1000),
        "message": f"Connected cleanly to {host}:{port}{probe_path} (HTTP {st_code}, {len(models_found)} model(s)).",
        "remediation": "",
        "checks": checks,
    }


# =============================================================================
# 5. BUILT-IN SELF-TEST (Mock Servers: All 6 Adapters + <100ms Abort + Probes)
# =============================================================================
def run_self_test() -> str:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    if not HAS_REQUESTS:
        assert resolve_provider_adapter({"provider": "anthropic"}).name == "anthropic"
        assert resolve_provider_adapter({"provider": "ollama"}).name == "ollama"
        assert resolve_provider_adapter({"provider": "koboldcpp"}).name == "koboldcpp"
        assert resolve_provider_adapter({"provider": "lm_studio"}).name == "lm_studio"
        assert resolve_provider_adapter({"base_url": "https://generativelanguage.googleapis.com/v1beta"}).name == "gemini_native"
        return "PROVIDER_ADAPTER_SELFTEST_OK"

    kobold_aborted = threading.Event()
    stall_stop = threading.Event()

    class _MockProviderHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_OPTIONS(self):
            if self.path.startswith("/cors_reject"):
                self.send_response(403)
                self.end_headers()
                return
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

        def do_GET(self):
            host_h = (self.headers.get("Host") or "").lower()
            if self.path.startswith("/host403") and not host_h.startswith("localhost"):
                self.send_response(403)
                self.end_headers()
                self.wfile.write(b"Forbidden: Host header rejected by Ollama")
                return
            if self.path.startswith("/collision"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html><body>Not an LLM Server</body></html>")
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"data": [{"id": "mock-model-1"}]}).encode("utf-8"))

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            _ = self.rfile.read(length) if length > 0 else b""
            if self.path == "/api/extra/abort":
                kobold_aborted.set()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"success":true}')
                return
            if self.path.startswith("/stall"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(b'data: {"choices":[{"delta":{"content":"first "}}]}\n\n')
                self.wfile.flush()
                stall_stop.wait(timeout=10.0)
                return
            if self.path.endswith("/v1/messages"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                frames = [
                    'data: {"type":"message_start","message":{"usage":{"input_tokens":12}}}\n\n',
                    'data: {"type":"content_block_delta","delta":{"type":"thinking_delta","thinking":"plan"}}\n\n',
                    'data: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Hello from Claude"}}\n\n',
                    'data: {"type":"message_delta","delta":{"stop_reason":"end_turn"},"usage":{"output_tokens":5}}\n\n',
                    'data: {"type":"message_stop"}\n\n',
                ]
                for f in frames:
                    self.wfile.write(f.encode("utf-8"))
                    self.wfile.flush()
                return
            if ":streamGenerateContent" in self.path:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                frames = [
                    'data: {"candidates":[{"content":{"parts":[{"thought":true,"text":"hmm"},{"text":"Hello from Gemini"}]},"finishReason":"STOP"}],"usageMetadata":{"promptTokenCount":10,"candidatesTokenCount":4}}\n\n',
                ]
                for f in frames:
                    self.wfile.write(f.encode("utf-8"))
                    self.wfile.flush()
                return
            if self.path.endswith("/api/chat"):
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson")
                self.end_headers()
                lines = [
                    '{"message":{"role":"assistant","content":"<think>step</think>Hello from Ollama"},"done":false}\n',
                    '{"message":{"role":"assistant","content":"!"},"done":true,"prompt_eval_count":9,"eval_count":4}\n',
                ]
                for ln in lines:
                    self.wfile.write(ln.encode("utf-8"))
                    self.wfile.flush()
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            frames = [
                'data: {"choices":[{"delta":{"content":"<think>check</think>Hello OpenAI"}}]}\n\n',
                'data: {"choices":[{"delta":{},"finish_reason":"stop"}],"usage":{"prompt_tokens":8,"completion_tokens":3}}\n\n',
                'data: [DONE]\n\n',
            ]
            for f in frames:
                self.wfile.write(f.encode("utf-8"))
                self.wfile.flush()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _MockProviderHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        msgs = [{"role": "system", "content": "Be brief"}, {"role": "user", "content": "Hi"}]
        # 1. OpenAI-compat + inline <think> splitting
        oa_chunks = list(stream_provider_slot({"provider": "openai", "base_url": f"http://127.0.0.1:{port}/v1", "model": "gpt-4o-mini"}, "sk-test", msgs))
        assert "".join(c["choices"][0]["delta"].get("content", "") for c in oa_chunks) == "Hello OpenAI"
        assert "".join(c["choices"][0]["delta"].get("reasoning_content", "") for c in oa_chunks) == "check"

        # 2. Anthropic native /v1/messages
        ant_chunks = list(stream_provider_slot({"provider": "anthropic", "base_url": f"http://127.0.0.1:{port}", "model": "claude-3-5-sonnet"}, "sk-ant-test", msgs))
        assert "".join(c["choices"][0]["delta"].get("content", "") for c in ant_chunks) == "Hello from Claude"
        assert "".join(c["choices"][0]["delta"].get("reasoning_content", "") for c in ant_chunks) == "plan"

        # 3. Gemini native :streamGenerateContent
        gem_chunks = list(stream_provider_slot({"provider": "gemini_native", "base_url": f"http://127.0.0.1:{port}/v1beta", "model": "gemini-2.5-flash"}, "AIza-test", msgs))
        assert "".join(c["choices"][0]["delta"].get("content", "") for c in gem_chunks) == "Hello from Gemini"
        assert "".join(c["choices"][0]["delta"].get("reasoning_content", "") for c in gem_chunks) == "hmm"

        # 4. Ollama native /api/chat NDJSON
        ol_chunks = list(stream_provider_slot({"provider": "ollama", "base_url": f"http://127.0.0.1:{port}", "model": "llama3.2"}, "", msgs))
        assert "".join(c["choices"][0]["delta"].get("content", "") for c in ol_chunks) == "Hello from Ollama!"
        assert "".join(c["choices"][0]["delta"].get("reasoning_content", "") for c in ol_chunks) == "step"

        # 5. Real < 100 ms socket abort on stalled KoboldCpp/OpenAI stream + async /api/extra/abort!
        reg = ActiveStreamRegistry()
        got_first = threading.Event()
        abort_done = threading.Event()

        def _consume_stalled():
            for ch in stream_provider_slot(
                {"provider": "koboldcpp", "base_url": f"http://127.0.0.1:{port}/stall/v1", "model": "local"},
                "", msgs, registry=reg, timeout=(5.0, 15.0),
            ):
                if ch["choices"][0]["delta"].get("content"):
                    got_first.set()
            abort_done.set()

        ct = threading.Thread(target=_consume_stalled, daemon=True)
        ct.start()
        assert got_first.wait(timeout=3.0), "Stalled stream never yielded first token!"
        t0 = time.monotonic()
        aborted_cnt = reg.abort_all()
        assert aborted_cnt >= 1
        assert abort_done.wait(timeout=1.0), "Socket abort did not unblock stalled stream!"
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        assert elapsed_ms < 100.0, f"Socket abort took {elapsed_ms:.1f} ms (must be < 100 ms)!"
        assert kobold_aborted.wait(timeout=1.5), "KoboldCpp /api/extra/abort notification was not received!"

        # 6. Pre-flight diagnostics: healthy, Host-header 403, CORS rejection, port collision
        p_ok = probe_provider_connection(f"http://127.0.0.1:{port}/v1", provider="openai")
        assert p_ok["ok"] and p_ok["diagnosis"] == "healthy" and "mock-model-1" in p_ok["models"], p_ok

        p_h403 = probe_provider_connection(f"http://127.0.0.1:{port}/host403/v1", provider="ollama", custom_host_header="my-rig.ts.net:11434")
        assert not p_h403["ok"] and p_h403["diagnosis"] == "host_header_403" and "OLLAMA_ORIGINS" in p_h403["remediation"], p_h403

        p_cors = probe_provider_connection(f"http://127.0.0.1:{port}/cors_reject/v1", provider="openai", origin="http://127.0.0.1:8000")
        assert not p_cors["ok"] and p_cors["diagnosis"] == "cors_rejected", p_cors

        p_col = probe_provider_connection(f"http://127.0.0.1:{port}/collision/v1", provider="openai")
        assert not p_col["ok"] and p_col["diagnosis"] == "port_collision_or_wrong_path", p_col
    finally:
        stall_stop.set()
        srv.shutdown()
        srv.server_close()

    return "PROVIDER_ADAPTER_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    if len(argv) >= 2 and argv[0] == "probe":
        res = probe_provider_connection(argv[1])
        print(json.dumps(res, indent=2))
        return 0 if res.get("ok") else 1
    print("Usage: python -m fieldkit.provider_adapter [selftest | probe <base_url>]")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))
