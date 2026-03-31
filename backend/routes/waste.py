from fastapi import APIRouter, Depends, Query

from backend.dependencies import get_waste_service
from backend.models import DailyWasteSummary, WasteCreateRequest, WasteEntry
from backend.services.base import WasteService

router = APIRouter(prefix="/waste", tags=["waste"])


@router.get("", response_model=list[WasteEntry])
def list_waste(
    date: str | None = Query(default=None),
    svc: WasteService = Depends(get_waste_service),
):
    return svc.get_entries(date)


@router.post("", response_model=WasteEntry, status_code=201)
def add_waste(
    body: WasteCreateRequest,
    svc: WasteService = Depends(get_waste_service),
):
    return svc.add_entry(body.dish_id, body.kg, body.reason)


@router.delete("/{entry_id}", status_code=204)
def remove_waste(
    entry_id: str,
    svc: WasteService = Depends(get_waste_service),
):
    deleted = svc.remove_entry(entry_id)
    if not deleted:
        from fastapi import HTTPException
        raise HTTPException(404, f"Waste entry '{entry_id}' not found")


@router.get("/summary", response_model=list[DailyWasteSummary])
def weekly_summary(svc: WasteService = Depends(get_waste_service)):
    return svc.get_weekly_summary()
