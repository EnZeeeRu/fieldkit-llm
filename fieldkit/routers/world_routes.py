"""
fieldkit/routers/world_routes.py — Standalone Modular FastAPI Router for World Eye v2.0.0 (/worldeye & /api/world/*).
NASA/JPL Power-of-10 Compliant.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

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

from fieldkit import error_hub as avs_error_hub
from fieldkit import world_eye_ui as avs_world_eye_ui
from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["world_eye"])

    @router.get("/worldeye", response_class=HTMLResponse)
    def serve_world_eye_dashboard() -> Any:
        """Serves standalone World Eye v2.0.0 OSINT & Aviation Radar cockpit."""
        return HTMLResponse(content=avs_world_eye_ui.WORLD_EYE_V2_HTML)

    @router.get("/api/world/layers")
    def api_world_layers() -> Dict[str, Any]:
        wf = ctx["world_feeds"]
        return {
            "ok": True,
            "version": avs_world_eye_ui.WORLD_EYE_VERSION,
            "offline": bool(ctx["state"].get("offline_mode", False)),
            "layers": wf.list_layers(),
            "credits": wf.list_credits(),
        }

    @router.get("/api/world/credits")
    def api_world_credits() -> Dict[str, Any]:
        return {"ok": True, "credits": ctx["world_feeds"].list_credits()}

    @router.get("/api/world/search")
    def api_world_search(q: str = "") -> Dict[str, Any]:
        try:
            return ctx["world_feeds"].search_global(q)
        except Exception as exc:
            return {"ok": False, "places": [], "flight": None, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.get("/api/world/flight/{ident}")
    def api_world_flight_detail(ident: str, callsign: str = "") -> Dict[str, Any]:
        try:
            return ctx["world_feeds"].enrich_flight(ident, callsign=callsign)
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.get("/api/world/feed/{layer}")
    def api_world_feed_layer(
        layer: str,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_km: float = 250.0,
        query: str = "",
        limit: int = 40,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        try:
            return ctx["world_feeds"].fetch_layer(
                layer,
                lat=lat,
                lon=lon,
                radius_km=radius_km,
                query=query,
                limit=limit,
                force_refresh=bool(force_refresh),
            )
        except Exception as exc:
            return {"ok": False, "layer": layer, "items": [], "error": avs_error_hub.scrub_secrets(str(exc))}

    @router.post("/api/world/briefing")
    def api_world_briefing(payload: Optional[dict] = Body(default=None)) -> Dict[str, Any]:
        p = payload or {}
        try:
            lat = float(p["lat"]) if p.get("lat") is not None else None
            lon = float(p["lon"]) if p.get("lon") is not None else None
            return ctx["world_feeds"].build_regional_briefing(
                lat=lat,
                lon=lon,
                radius_km=float(p.get("radius_km") or 250.0),
                layers=p.get("layers") if isinstance(p.get("layers"), list) else None,
                query=str(p.get("query") or ""),
            )
        except Exception as exc:
            return {"ok": False, "error": avs_error_hub.scrub_secrets(str(exc))}

    return router
