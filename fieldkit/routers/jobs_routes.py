"""Modular FastAPI routes for Crash-Resilient SQLite Background Job Queue (/api/jobs/*)."""
from __future__ import annotations

from typing import Any, Dict, Optional

try:
    from fastapi import Body
except ImportError:  # pragma: no cover
    def Body(default=None, **_kw):  # type: ignore[misc]
        return default

from fieldkit.routers import make_router


def build_router(ctx: Dict[str, Any]) -> Any:
    router = make_router(tags=["jobs"])

    @router.get("/api/jobs")
    def api_list_jobs(status: str = "", limit: int = 50):
        jq = ctx["job_queue"]
        return {
            "ok": True,
            "summary": jq.summary(),
            "jobs": jq.list_jobs(status=status, limit=limit),
        }

    @router.get("/api/jobs/{job_id}")
    def api_get_job_detail(job_id: str):
        j = ctx["job_queue"].get_job(job_id)
        if not j:
            return {"ok": False, "error": f"Job '{job_id}' not found."}
        return {"ok": True, "job": j}

    @router.post("/api/jobs/enqueue")
    def api_enqueue_background_job(payload: dict):
        p = payload or {}
        jq = ctx["job_queue"]
        jtype = str(p.get("job_type") or "").strip().lower()
        jpayload = p.get("payload") if isinstance(p.get("payload"), dict) else {}
        res = jq.enqueue_job(jtype, jpayload)
        if res.get("ok") and bool(p.get("start_now", True)):
            if bool(p.get("sync", False)):
                return jq.run_job_sync(res["job_id"])
            jq.start_job_background(res["job_id"])
            res["started"] = True
        return res

    @router.post("/api/jobs/{job_id}/run")
    def api_run_background_job(job_id: str, payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        jq = ctx["job_queue"]
        if bool(p.get("sync", False)):
            return jq.run_job_sync(job_id)
        return jq.start_job_background(job_id)

    @router.post("/api/jobs/{job_id}/cancel")
    def api_cancel_background_job(job_id: str):
        return ctx["job_queue"].cancel_job(job_id)

    @router.post("/api/jobs/recover")
    def api_recover_background_jobs(payload: Optional[dict] = Body(default=None)):
        p = payload or {}
        return ctx["job_queue"].resume_all_pending(background=not bool(p.get("sync", False)))

    return router
