"""
fieldkit/routers — Modular FastAPI APIRouter Package for Fieldkit LLM (AVS-910-A5).

Carves domain endpoints out of assistant_server.py into focused, independently auditable
router modules with zero circular imports and zero route path changes:
  - strongbox_routes.py     (14 routes: /api/strongbox/*)
  - mcp_routes.py           (10 routes: /api/mcp/*)
  - workspace_routes.py     (11 routes: /api/workspaces/*, /api/presets/*)
  - vram_routes.py          ( 2 routes: /api/vram/preflight)
  - tree_routes.py          ( 5 routes: /api/chat/tree/*, /api/chat/split_eval)
  - jobs_routes.py          ( 6 routes: /api/jobs/*)
  - error_ticket_routes.py  ( 4 routes: /api/errors/*, /self_heal/clear_errors)
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional


class _CompatRouter:
    """Minimal fallback router when running headless unit tests without FastAPI installed."""

    def __init__(self, tags: Optional[List[str]] = None) -> None:
        self.tags = list(tags or [])
        self.routes: Dict[Any, Callable[..., Any]] = {}

    def _reg(self, method: str, path: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        def _dec(fn: Callable[..., Any]) -> Callable[..., Any]:
            self.routes[(method.upper(), path)] = fn
            return fn
        return _dec

    def get(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._reg("GET", path)

    def post(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._reg("POST", path)

    def put(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._reg("PUT", path)

    def delete(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._reg("DELETE", path)

    def patch(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        return self._reg("PATCH", path)


def make_router(tags: Optional[List[str]] = None) -> Any:
    """Returns a real FastAPI APIRouter when available, or `_CompatRouter` under bare stdlib stubs."""
    try:
        import fastapi as _fa
        api_router_cls = getattr(_fa, "APIRouter", None)
        if api_router_cls is not None:
            return api_router_cls(tags=list(tags or []))
    except ImportError:
        return _CompatRouter(tags=tags)
    return _CompatRouter(tags=tags)


def mount_all_routers(app: Any, ctx: Dict[str, Any]) -> List[str]:
    """Builds and mounts all 13 modular domain routers onto `app`."""
    from fieldkit.routers import (
        error_ticket_routes,
        explorer_routes,
        file_hosts,
        jobs_routes,
        mcp_routes,
        strongbox_routes,
        tree_routes,
        vram_routes,
        workspace_routes,
        plugin_routes,
        specpulse_routes,
        theme_routes,
        world_routes,
    )

    builders = [
        ("strongbox", strongbox_routes.build_router),
        ("mcp", mcp_routes.build_router),
        ("workspace", workspace_routes.build_router),
        ("vram", vram_routes.build_router),
        ("tree", tree_routes.build_router),
        ("jobs", jobs_routes.build_router),
        ("error_tickets", error_ticket_routes.build_router),
        ("file_hosts", file_hosts.build_router),
        ("world_feeds", world_routes.build_router),
        ("specpulse", specpulse_routes.build_router),
        ("explorer", explorer_routes.build_router),
        ("themes_modes", theme_routes.build_router),
        ("plugins_wmw", plugin_routes.build_router),
    ]
    mounted: List[str] = []
    for name, fn in builders:
        router = fn(ctx)
        if isinstance(router, _CompatRouter):
            if hasattr(app, "routes") and isinstance(app.routes, dict):
                app.routes.update(router.routes)
            if hasattr(app, "include_router"):
                app.include_router(router)
        else:
            app.include_router(router)
        mounted.append(name)
    return mounted
