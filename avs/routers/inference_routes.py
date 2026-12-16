"""
avs/routers/inference_routes.py — Modular FastAPI Router #16: Native C++ llama-server Sidecar,
Disk KV Prompt Cache, Lazy GBNF Tool Decoding & Pure-Python GGUF MoE Expert Offloading (v11.1.0).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

from typing import Any, Dict

from avs import inference_boost as avs_ib, vram_guard as avs_vg
from avs.routers import make_router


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
            action_res = sidecar.start(m_path, n_ctx=int(cfg.get("local_ctx_size") or 4096))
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

    return router
