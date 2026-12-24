"""Modular FastAPI routes for Hardware Monitor -> VRAM + KV-Cache Pre-Flight Advisor."""
from __future__ import annotations

from typing import Any, Dict, Optional

try:
    from fastapi import Body
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw):  # type: ignore[misc]
        return default

from fieldkit import vram_guard as avs_vram_guard
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["vram"])

    @router.get("/api/vram/preflight")
    def api_get_vram_preflight(
        model: str = "",
        n_ctx: int = 0,
        kv_quant: str = "",
        offload_kqv: bool = True,
    ):
        """Pre-flight VRAM + KV-cache advisor using live Hardware Monitor telemetry."""
        state = ctx["state"]
        cfg = ctx["get_cfg"]()
        m_name = str(model or state.get("current_model") or cfg.get("last_loaded_model") or "").strip()
        m_path = ctx["resolve_local_model_path"](m_name) if m_name else None
        eff_ctx = int(n_ctx) if int(n_ctx or 0) > 0 else int(cfg.get("local_ctx_size") or 4096)
        eff_q = str(kv_quant or ("q8_0" if cfg.get("kv_cache_q8") else "fp16")).strip()
        return avs_vram_guard.preflight_vram_kv_advisor(
            model_path=(m_path if (m_path and m_path.exists()) else None),
            model_name=m_name,
            n_ctx=eff_ctx,
            kv_quant=eff_q,
            offload_kqv=bool(offload_kqv),
        )

    @router.post("/api/vram/preflight")
    def api_post_vram_preflight(payload: Optional[dict] = Body(default=None)):
        """Pre-flight VRAM + KV-cache advisor supporting explicit model/context/quant & what-if VRAM overrides."""
        p = payload or {}
        state = ctx["state"]
        cfg = ctx["get_cfg"]()
        m_name = str(p.get("model") or p.get("model_name") or state.get("current_model") or "").strip()
        m_path = ctx["resolve_local_model_path"](m_name) if m_name else None
        eff_ctx = int(p.get("n_ctx") or cfg.get("local_ctx_size") or 4096)
        eff_q = str(p.get("kv_quant") or ("q8_0" if cfg.get("kv_cache_q8") else "fp16")).strip()
        return avs_vram_guard.preflight_vram_kv_advisor(
            model_path=(m_path if (m_path and m_path.exists()) else None),
            model_name=m_name,
            model_size_gb=(float(p["model_size_gb"]) if p.get("model_size_gb") is not None else None),
            n_ctx=eff_ctx,
            kv_quant=eff_q,
            offload_kqv=bool(p.get("offload_kqv", not bool(cfg.get("kv_cache_in_ram", False)))),
            total_vram_gb=(float(p["total_vram_gb"]) if p.get("total_vram_gb") is not None else None),
            free_vram_gb=(float(p["free_vram_gb"]) if p.get("free_vram_gb") is not None else None),
            used_vram_mb=(float(p["used_vram_mb"]) if p.get("used_vram_mb") is not None else None),
            free_ram_gb=(float(p["free_ram_gb"]) if p.get("free_ram_gb") is not None else None),
        )

    return router
