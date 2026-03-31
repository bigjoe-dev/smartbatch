from fastapi import APIRouter, Depends, Query

from backend.dependencies import get_prep_list_service
from backend.models import PrepItem, TogglePrepItem
from backend.services.base import PrepListService

router = APIRouter(prefix="/prep-list", tags=["prep-list"])

TODAY = "2026-03-19"


@router.get("", response_model=list[PrepItem])
def list_prep_items(
    date: str = Query(default=TODAY),
    svc: PrepListService = Depends(get_prep_list_service),
):
    return svc.get_prep_items(date)


@router.patch("/{item_id}", response_model=PrepItem)
def toggle_prep_item(
    item_id: str,
    body: TogglePrepItem,
    svc: PrepListService = Depends(get_prep_list_service),
):
    result = svc.toggle_prep_item(item_id, body.completed)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(404, f"Prep item '{item_id}' not found")
    return result
