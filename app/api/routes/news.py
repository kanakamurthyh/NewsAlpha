"""News and announcement endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_pipeline, pagination
from app.schemas.common import Page
from app.schemas.news import CollectedItem
from app.services.pipeline import NewsAlphaPipeline

router = APIRouter(prefix="/api/v1", tags=["news"])


@router.get("/news", response_model=Page[CollectedItem])
def list_news(
    page: tuple[int, int] = Depends(pagination),
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> Page[CollectedItem]:
    limit, offset = page
    items = [item for item in pipeline.latest_state().items if item.item_type == "news"]
    return Page(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)


@router.get("/announcements", response_model=Page[CollectedItem])
def list_announcements(
    page: tuple[int, int] = Depends(pagination),
    pipeline: NewsAlphaPipeline = Depends(get_pipeline),
) -> Page[CollectedItem]:
    limit, offset = page
    items = [item for item in pipeline.latest_state().items if item.item_type == "announcement"]
    return Page(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)
