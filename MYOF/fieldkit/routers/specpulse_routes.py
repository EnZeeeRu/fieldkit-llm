"""
fieldkit/routers/specpulse_routes.py — Standalone Modular FastAPI Router for SpecPulse 2.0 + PC Ward Safeguard.
Decouples SpecPulse hardware telemetry, Vulkan/GPU diagnostics, live SVG dashboard, benchmarks,
and PC Ward OOM/VRAM/Disk safeguards from assistant_server.py with zero circular imports.
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Optional

try:
    from fastapi import Body
    from fastapi.responses import HTMLResponse
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw: Any) -> Any:  # type: ignore[misc]
        return default

    class HTMLResponse:  # type: ignore[no-redef]
        def __init__(self, content: str = "", status_code: int = 200, **_kw: Any) -> None:
            self.content = content
            self.body = content.encode("utf-8") if isinstance(content, str) else content
            self.status_code = status_code

from fieldkit import hardware_monitor as avs_hw
from fieldkit import specpulse_ui as avs_specpulse_ui
from fieldkit.hardware_monitor import default_gpu_diag, normalize_telemetry_payload
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["specpulse"])
    gpu_diag_fn: Optional[Callable[[], Dict[str, Any]]] = ctx.get("build_gpu_vulkan_diagnostics")
    temp_dir: Optional[Path] = ctx.get("temp_session_dir")
    base_dir: Optional[Path] = ctx.get("base_dir")
    resolve_model = ctx.get("resolve_local_model_path")

    @router.get("/api/specpulse/gpu_diag")
    def api_specpulse_gpu_diag() -> Dict[str, Any]:
        if callable(gpu_diag_fn):
            return gpu_diag_fn()
        return default_gpu_diag(specpulse_version=avs_specpulse_ui.SPECPULSE_VERSION)

    @router.get("/specpulse", response_class=HTMLResponse)
    def serve_specpulse_dashboard() -> Any:
        """Serves SpecPulse 2.0: Living SVG Hardware Architecture, Spinning Fans, Data Buses & PC Ward."""
        return HTMLResponse(content=avs_specpulse_ui.SPECPULSE_V2_HTML)

    @router.get("/api/specpulse/specs")
    def api_specpulse_specs() -> Dict[str, Any]:
        return avs_hw.get_cached_static_specs()

    @router.get("/api/specpulse/telemetry")
    def api_specpulse_telemetry() -> Any:
        return normalize_telemetry_payload(avs_hw.get_live_telemetry_payload() or {})

    @router.get("/api/specpulse/ward")
    def api_specpulse_ward_get(
        model: str = "",
        size_gb: Optional[float] = None,
        n_ctx: int = 4096,
        kv_quant: str = "fp16",
        mmproj_gb: float = 0.0,
        download_bytes: int = 0,
    ) -> Dict[str, Any]:
        """SpecPulse PC Ward Safeguard: live VRAM/RAM/Disk safety check before loading or downloading models."""
        m_path = resolve_model(model) if (model and callable(resolve_model)) else None
        return avs_specpulse_ui.check_pc_ward(
            model_path=(m_path if (m_path and m_path.exists()) else None),
            model_name=model,
            model_size_gb=size_gb,
            n_ctx=n_ctx,
            kv_quant=kv_quant,
            mmproj_size_gb=mmproj_gb,
            disk_dir=base_dir,
            download_bytes=download_bytes,
        )

    @router.post("/api/specpulse/ward")
    def api_specpulse_ward_post(payload: Optional[dict] = Body(default=None)) -> Dict[str, Any]:
        p = payload or {}
        m_name = str(p.get("model") or p.get("model_name") or "").strip()
        m_path = resolve_model(m_name) if (m_name and callable(resolve_model)) else None
        return avs_specpulse_ui.check_pc_ward(
            model_path=(m_path if (m_path and m_path.exists()) else None),
            model_name=m_name,
            model_size_gb=(float(p["size_gb"]) if p.get("size_gb") is not None else None),
            n_ctx=int(p.get("n_ctx") or 4096),
            kv_quant=str(p.get("kv_quant") or "fp16"),
            mmproj_size_gb=float(p.get("mmproj_gb") or 0.0),
            disk_dir=base_dir,
            download_bytes=int(p.get("download_bytes") or 0),
            force_override=bool(p.get("force_override", False)),
        )

    @router.post("/api/specpulse/benchmark/start")
    def api_specpulse_bench_start() -> Dict[str, Any]:
        return avs_hw.start_benchmark(temp_dir=temp_dir)

    @router.get("/api/specpulse/benchmark/status")
    def api_specpulse_bench_status() -> Dict[str, Any]:
        return avs_hw.get_benchmark_status()

    return router
