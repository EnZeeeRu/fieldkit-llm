"""
fieldkit/routers/inference_routes.py — Modular FastAPI Router #16: Native C++ llama-server Sidecar,
Disk KV Prompt Cache, Lazy GBNF Tool Decoding, GGUF MoE Offloading & Distributed LAN Model API
(/v1/completions, /v1/embeddings, /api/extra/tokencount, /v1/fieldkit/*, /api/lan_server/*).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

import hashlib
import math
import secrets
from typing import Any, Dict, List, Optional

from fieldkit import api_gateway as avs_gw, inference_boost as avs_ib, rack_ops as avs_rack, vram_guard as avs_vg
from fieldkit.routers import make_router


def _json_resp(status_code: int, content: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> Any:
    try:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=status_code, content=content, headers=headers or {})
    except Exception:
        return content


def _sse_resp(gen: Any) -> Any:
    try:
        from fastapi.responses import StreamingResponse
        return StreamingResponse(gen, media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
    except Exception:
        return list(gen)


def _deterministic_embed(text: str, dims: int = 128) -> List[float]:
    vec = [0.0] * dims
    tokens = [t for t in str(text or "").lower().split() if t][:512]
    if not tokens:
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8", errors="ignore")).digest()
        idx = int.from_bytes(digest[:2], "big") % dims
        sign = 1.0 if (digest[2] & 1) == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _normalize_stop(stop_raw: Any) -> List[str]:
    if isinstance(stop_raw, str) and stop_raw:
        return [stop_raw]
    if isinstance(stop_raw, list):
        return [str(s) for s in stop_raw if str(s)][:16]
    return []


def _mask_lan_key(raw: str) -> str:
    s = str(raw or "").strip()
    if not s:
        return ""
    return (s[:7] + "..." + s[-4:]) if len(s) > 12 else (s[:3] + "***")


def _stream_embedded_text_completion(
    llm: Any, llm_lock: Any, prompt: str, max_t: int, temp: float, top_p: float, stop_list: List[str], extra: Dict[str, Any],
) -> Any:
    kw: Dict[str, Any] = {
        "prompt": prompt, "max_tokens": max_t, "temperature": temp,
        "top_p": top_p, "stop": stop_list, "stream": True,
    }
    for k in ("top_k", "min_p", "typical_p", "tfs_z", "repeat_penalty", "presence_penalty", "frequency_penalty",
              "mirostat_mode", "mirostat_tau", "mirostat_eta", "seed", "logit_bias"):
        if k in extra:
            kw[k] = extra[k]
    with llm_lock:
        for ch in llm.create_completion(**kw):
            yield ch


def _run_text_completion_stream(ctx: Dict[str, Any], payload: Dict[str, Any]) -> Any:
    cfg = ctx["get_cfg"]()
    sidecar = ctx["llama_sidecar"]
    prompt = payload.get("prompt")
    prompt_str = "\n".join(str(x) for x in prompt) if isinstance(prompt, list) else str(prompt or "")
    max_t = max(1, min(32768, int(payload.get("max_tokens") or 512)))
    temp = float(payload.get("temperature") if payload.get("temperature") is not None else 0.7)
    top_p = float(payload.get("top_p") if payload.get("top_p") is not None else 0.95)
    stop_list = _normalize_stop(payload.get("stop"))
    extra = avs_gw.extract_local_sampler_kwargs(payload)
    if str(cfg.get("local_engine_mode") or "embedded_python").lower() == "native_sidecar":
        if sidecar.health(timeout=0.6).get("online"):
            return sidecar.stream_text_completion(
                prompt_str, max_tokens=max_t, temperature=temp, top_p=top_p,
                stop=stop_list, extra_samplers=extra,
            )
    llm = ctx["state"].get("llm")
    if llm is None and ctx.get("load_failsafe_if_needed"):
        ctx["load_failsafe_if_needed"]()
        llm = ctx["state"].get("llm")
    if llm is not None and hasattr(llm, "create_completion"):
        return _stream_embedded_text_completion(llm, ctx["llm_lock"], prompt_str, max_t, temp, top_p, stop_list, extra)
    dispatch_fn = ctx.get("dispatch_brain_stream")
    if dispatch_fn is not None:
        return dispatch_fn(
            messages=[{"role": "user", "content": prompt_str}],
            max_tokens=max_t, temperature=temp, top_p=top_p, stop=stop_list or None, extra_samplers=extra,
        )
    raise RuntimeError("No active local GGUF or brain provider is available for /v1/completions.")


def _collect_text_stream(stream_iter: Any) -> Dict[str, Any]:
    parts: List[str] = []
    finish = "stop"
    for ch in stream_iter:
        if not isinstance(ch, dict):
            continue
        c0 = (ch.get("choices") or [{}])[0]
        if c0.get("text"):
            parts.append(str(c0["text"]))
        elif isinstance(c0.get("delta"), dict) and c0["delta"].get("content"):
            parts.append(str(c0["delta"]["content"]))
        if c0.get("finish_reason"):
            finish = str(c0["finish_reason"])
    return {"text": "".join(parts), "finish_reason": finish}


def _build_lan_status(ctx: Dict[str, Any], reveal_token: str = "") -> Dict[str, Any]:
    cfg = ctx["get_cfg"]()
    vault = ctx["load_api_vault"]()
    lan_key = str(vault.get("lan_api_key") or "").strip()
    lan_ip = ctx["get_local_lan_ip"]()
    port = int(ctx["get_server_port"]())
    base_v1 = f"http://{lan_ip}:{port}/v1"
    return {
        "ok": True,
        "lan_api_enabled": bool(cfg.get("lan_api_enabled", False)),
        "lan_api_allow_trusted_no_auth": bool(cfg.get("lan_api_allow_trusted_no_auth", False)),
        "lan_api_expose_waterfall": bool(cfg.get("lan_api_expose_waterfall", False)),
        "lan_api_parallel_slots": int(cfg.get("lan_api_parallel_slots") or 1),
        "has_lan_key": bool(lan_key),
        "lan_key_masked": _mask_lan_key(lan_key),
        "revealed_token": reveal_token,
        "lan_ip": lan_ip,
        "port": port,
        "base_url": base_v1,
        "local_engine_mode": str(cfg.get("local_engine_mode") or "embedded_python"),
        "active_model": str(ctx["state"].get("current_model") or cfg.get("last_loaded_model") or ""),
        "sillytavern_chat_url": base_v1,
        "sillytavern_text_url": base_v1,
        "firewall_cmd_win": f'netsh advfirewall firewall add rule name="Fieldkit LLM LAN API ({port})" dir=in action=allow protocol=TCP localport={port}',
    }


def _compute_rig_status(ctx: Dict[str, Any]) -> Dict[str, Any]:
    cfg = ctx["get_cfg"]()
    sidecar = ctx["llama_sidecar"]
    list_models = ctx.get("list_local_models")
    models = list(list_models()) if callable(list_models) else []
    ram_fn = ctx.get("get_system_ram_info")
    ram_info = ram_fn() if callable(ram_fn) else {}
    return {
        "ok": True,
        "rig_name": str(cfg.get("app_title") or "Fieldkit LLM"),
        "local_engine_mode": str(cfg.get("local_engine_mode") or "embedded_python"),
        "active_model": str(ctx["state"].get("current_model") or ""),
        "llm_loaded": bool(ctx["state"].get("llm") is not None),
        "sidecar_online": bool(sidecar.health(timeout=0.4).get("online")),
        "generating": bool(ctx["state"].get("generating", False)),
        "loading_model": bool(ctx["state"].get("loading_model", False)),
        "gpu_offload": bool(ctx["state"].get("gpu_offload", False)),
        "local_ctx_size": int(cfg.get("local_ctx_size") or 4096),
        "lan_api_parallel_slots": int(cfg.get("lan_api_parallel_slots") or 1),
        "available_models": models,
        "ram": ram_info,
    }


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["inference_boost"])
    get_cfg = ctx["get_cfg"]
    save_cfg = ctx["save_cfg"]
    sidecar = ctx["llama_sidecar"]

    @router.get("/api/inference/status")
    def api_inference_status() -> Dict[str, Any]:
        cfg = get_cfg()
        return {
            "ok": True,
            "local_engine_mode": str(cfg.get("local_engine_mode") or "embedded_python"),
            "llama_sidecar_url": str(cfg.get("llama_sidecar_url") or sidecar.url),
            "llama_sidecar_kv_cache": bool(cfg.get("llama_sidecar_kv_cache", True)),
            "lazy_gbnf_tools": bool(cfg.get("lazy_gbnf_tools", False)),
            "gbnf_triggers": list(avs_ib.LAZY_TOOL_TRIGGERS),
            "lan_api_parallel_slots": int(cfg.get("lan_api_parallel_slots") or 1),
            "sidecar": sidecar.status(),
        }

    @router.post("/api/inference/engine")
    def api_inference_engine_update(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        cfg = get_cfg()
        mode = str(p.get("local_engine_mode") or cfg.get("local_engine_mode") or "embedded_python").strip().lower()
        if mode not in ("embedded_python", "native_sidecar"):
            return {"ok": False, "error": "local_engine_mode must be 'embedded_python' or 'native_sidecar'."}
        cfg["local_engine_mode"] = mode
        if "llama_sidecar_kv_cache" in p:
            cfg["llama_sidecar_kv_cache"] = bool(p["llama_sidecar_kv_cache"])
        if "lazy_gbnf_tools" in p:
            cfg["lazy_gbnf_tools"] = bool(p["lazy_gbnf_tools"])
        if "lan_api_parallel_slots" in p:
            cfg["lan_api_parallel_slots"] = max(1, min(8, int(p.get("lan_api_parallel_slots") or 1)))
        save_cfg(cfg)
        act = str(p.get("action") or "").strip().lower()
        action_res: Dict[str, Any] = {}
        if act == "stop":
            action_res = sidecar.stop()
        elif act == "start":
            m_name = str(p.get("model") or ctx["state"].get("current_model") or cfg.get("last_loaded_model") or "").strip()
            m_path = ctx["resolve_local_model_path"](m_name) if m_name else None
            if m_path is None or not m_path.is_file():
                return {"ok": False, "error": "Select a downloaded .gguf model before starting Native Sidecar."}
            action_res = sidecar.start(
                m_path, n_ctx=int(cfg.get("local_ctx_size") or 4096),
                parallel_slots=int(cfg.get("lan_api_parallel_slots") or 1),
            )
        return {"ok": True, "local_engine_mode": mode, "action_result": action_res, "sidecar": sidecar.status()}

    @router.post("/api/inference/kv_slots")
    def api_inference_kv_slots(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        return sidecar.slot_action(
            str(p.get("action") or "save"),
            slot_id=int(p.get("slot_id") or 0),
            filename=str(p.get("filename") or "default_prefix.bin"),
        )

    @router.post("/api/inference/moe_inspect")
    def api_inference_moe_inspect(payload: dict) -> Dict[str, Any]:
        p = payload or {}
        m_name = str(p.get("model") or ctx["state"].get("current_model") or get_cfg().get("last_loaded_model") or "").strip()
        m_path = ctx["resolve_local_model_path"](m_name) if m_name else None
        if m_path is None or not m_path.is_file():
            return {"ok": False, "error": f"Local GGUF model not found: {m_name or '(none selected)'}"}
        free_v = float(p["free_vram_gb"]) if p.get("free_vram_gb") is not None else None
        return avs_vg.inspect_gguf_moe_profile(m_path, free_vram_gb=free_v)

    @router.post("/v1/completions")
    def openai_v1_text_completions(payload: dict) -> Any:
        p = payload if isinstance(payload, dict) else {}
        if avs_rack.is_draining():
            return _json_resp(503, {"error": {"message": "Server is shutting down cleanly.", "type": "server_draining"}}, {"Retry-After": "5"})
        req_model = str(p.get("model") or ctx["state"].get("current_model") or "fieldkit-local")
        guard = ctx["local_inference_guard"]
        if not guard.try_acquire(timeout=2.5):
            return _json_resp(503, {"error": {"message": "Local inference slot busy. Retry shortly.", "type": "rate_limit_busy"}}, {"Retry-After": "3"})
        def _guarded(it: Any) -> Any:
            try:
                for item in it:
                    yield item
            finally:
                guard.release()
        try:
            raw_iter = _run_text_completion_stream(ctx, p)
        except Exception as exc:
            guard.release()
            return _json_resp(503, {"error": {"message": str(exc), "type": "model_unavailable"}})
        stream_iter = _guarded(raw_iter)
        if bool(p.get("stream", False)):
            return _sse_resp(avs_gw.iter_openai_text_completion_sse(stream_iter, model_name=req_model))
        res = _collect_text_stream(stream_iter)
        prompt_s = str(p.get("prompt") or "")
        return avs_gw.build_openai_text_completion_response(
            res["text"], req_model,
            prompt_tokens=max(1, len(prompt_s) // 4),
            completion_tokens=max(1, len(res["text"]) // 4),
            finish_reason=res["finish_reason"],
        )

    @router.post("/v1/embeddings")
    def openai_v1_embeddings(payload: dict) -> Any:
        p = payload if isinstance(payload, dict) else {}
        raw_in = p.get("input")
        texts = [str(x) for x in raw_in] if isinstance(raw_in, list) else [str(raw_in or "")]
        req_model = str(p.get("model") or ctx["state"].get("current_model") or "fieldkit-embed")
        vecs: Optional[List[List[float]]] = None
        if str(get_cfg().get("local_engine_mode") or "").lower() == "native_sidecar" and sidecar.health(timeout=0.5).get("online"):
            vecs = sidecar.create_embeddings(texts)
        if vecs is None and ctx["state"].get("llm") is not None and hasattr(ctx["state"]["llm"], "create_embedding"):
            try:
                with ctx["llm_lock"]:
                    emb = ctx["state"]["llm"].create_embedding(texts)
                rows = (emb or {}).get("data") or []
                cand = [r.get("embedding") for r in rows if isinstance(r, dict) and isinstance(r.get("embedding"), list)]
                if len(cand) == len(texts):
                    vecs = cand
            except Exception:
                vecs = None
        if vecs is None:
            vecs = [_deterministic_embed(t) for t in texts]
        est_toks = max(1, sum(len(t) for t in texts) // 4)
        return avs_gw.build_openai_embeddings_response(vecs, req_model, prompt_tokens=est_toks)

    @router.post("/api/extra/tokencount")
    def kobold_extra_tokencount(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        text = str(p.get("prompt") or p.get("text") or "")
        llm = ctx["state"].get("llm")
        if llm is not None and hasattr(llm, "tokenize"):
            try:
                with ctx["llm_lock"]:
                    toks = llm.tokenize(text.encode("utf-8", errors="replace"))
                return {"value": len(toks), "ids": list(toks[:512]), "exact": True}
            except Exception:
                pass
        return {"value": max(0, (len(text) + 3) // 4), "exact": False}

    @router.get("/v1/fieldkit/rig_status")
    def v1_fieldkit_rig_status() -> Dict[str, Any]:
        return _compute_rig_status(ctx)

    @router.post("/v1/fieldkit/load")
    def v1_fieldkit_load_model(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        m_name = str(p.get("model") or "").strip()
        if not m_name:
            return {"ok": False, "error": "Provide a local .gguf filename in 'model'."}
        m_path = ctx["resolve_local_model_path"](m_name)
        if m_path is None or not m_path.is_file():
            return {"ok": False, "error": f"Model not found on Desktop Rig: {m_name}"}
        guard_fn = getattr(avs_vg, "evaluate_pc_ward_load_guard", None)
        if callable(guard_fn):
            ward = guard_fn(m_path, n_ctx=int(get_cfg().get("local_ctx_size") or 4096))
            if isinstance(ward, dict) and ward.get("blocked"):
                return {"ok": False, "blocked_by_pc_ward": True, "error": str(ward.get("reason") or "Blocked by SpecPulse PC Ward OOM guard."), "ward": ward}
        loader = ctx.get("load_local_model")
        if not callable(loader):
            return {"ok": False, "error": "Local model loader unavailable."}
        res = loader(m_path.name)
        return {"ok": True, "model": m_path.name, "result": res, "rig": _compute_rig_status(ctx)}

    @router.post("/v1/fieldkit/unload")
    def v1_fieldkit_unload_model() -> Dict[str, Any]:
        sc_res = sidecar.stop()
        unloader = ctx.get("unload_local_model")
        loc_res = unloader() if callable(unloader) else {"ok": True}
        return {"ok": True, "local": loc_res, "sidecar": sc_res, "rig": _compute_rig_status(ctx)}

    @router.get("/api/lan_server/status")
    def api_lan_server_status() -> Dict[str, Any]:
        return _build_lan_status(ctx)

    @router.post("/api/lan_server/config")
    def api_lan_server_config(payload: dict) -> Dict[str, Any]:
        p = payload if isinstance(payload, dict) else {}
        cfg = get_cfg()
        if "lan_api_enabled" in p:
            cfg["lan_api_enabled"] = bool(p["lan_api_enabled"])
        if "lan_api_allow_trusted_no_auth" in p:
            cfg["lan_api_allow_trusted_no_auth"] = bool(p["lan_api_allow_trusted_no_auth"])
        if "lan_api_expose_waterfall" in p:
            cfg["lan_api_expose_waterfall"] = bool(p["lan_api_expose_waterfall"])
        if "lan_api_parallel_slots" in p:
            cfg["lan_api_parallel_slots"] = max(1, min(8, int(p.get("lan_api_parallel_slots") or 1)))
        save_cfg(cfg)
        revealed = ""
        save_vault = ctx.get("save_api_vault")
        vault = ctx["load_api_vault"]()
        if bool(p.get("rotate_key")) or (cfg.get("lan_api_enabled") and not str(vault.get("lan_api_key") or "").strip()):
            revealed = "fk_lan_" + secrets.token_urlsafe(24)
            vault["lan_api_key"] = revealed
            if callable(save_vault):
                save_vault(vault)
        elif bool(p.get("clear_key")):
            vault["lan_api_key"] = ""
            if callable(save_vault):
                save_vault(vault)
        return _build_lan_status(ctx, reveal_token=revealed)

    @router.get("/v1/fieldkit/sync/manifest")
    def v1_fieldkit_sync_manifest() -> Dict[str, Any]:
        from fieldkit import lan_sync
        return lan_sync.build_sync_manifest(ctx["base_dir"])

    @router.post("/v1/fieldkit/sync/pull")
    def v1_fieldkit_sync_pull(payload: dict) -> Dict[str, Any]:
        from fieldkit import lan_sync
        p = payload if isinstance(payload, dict) else {}
        wanted = p.get("paths") if isinstance(p.get("paths"), list) else None
        return lan_sync.read_sync_bundle(ctx["base_dir"], wanted_paths=wanted)

    @router.post("/v1/fieldkit/sync/push")
    def v1_fieldkit_sync_push(payload: dict) -> Dict[str, Any]:
        from fieldkit import lan_sync
        p = payload if isinstance(payload, dict) else {}
        items = p.get("items") if isinstance(p.get("items"), list) else []
        return lan_sync.apply_sync_bundle(ctx["base_dir"], items)

    return router
