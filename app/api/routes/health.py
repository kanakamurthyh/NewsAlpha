"""Health endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_pipeline
from app.config import get_settings
from app.services.pipeline import NewsAlphaPipeline

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {"status": "ok", "app": settings.app_name, "demo_mode": settings.demo_mode}


@router.get("/ready")
def ready() -> dict[str, object]:
    settings = get_settings()
    return {
        "status": "ready",
        "checks": {
            "configuration": "ok",
            "pipeline_mode": "deterministic_demo" if settings.demo_mode else "external_adapters",
            "database": "not_required_in_demo" if settings.demo_mode else "not_checked",
            "worker_queue": "not_configured",
        },
    }


@router.get("/api/v1/metrics")
def metrics(pipeline: NewsAlphaPipeline = Depends(get_pipeline)) -> dict[str, int]:
    return pipeline.metrics.snapshot()
