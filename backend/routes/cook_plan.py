from fastapi import APIRouter, Depends, Query

from backend.dependencies import get_cook_plan_service
from backend.models import (
    BatchStatusUpdate,
    Batch,
    CookPlan,
    CookPlanAdjustment,
    TrayAdjustment,
)
from backend.services.base import CookPlanService

router = APIRouter(prefix="/cook-plan", tags=["cook-plan"])

TODAY = "2026-03-19"


@router.get("", response_model=CookPlan)
def get_cook_plan(
    date: str = Query(default=TODAY),
    svc: CookPlanService = Depends(get_cook_plan_service),
):
    return svc.get_cook_plan(date)


@router.patch("/batch/{batch_id}", response_model=Batch)
def update_batch_status(
    batch_id: str,
    body: BatchStatusUpdate,
    svc: CookPlanService = Depends(get_cook_plan_service),
):
    result = svc.update_batch_status(batch_id, body.status)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(404, f"Batch '{batch_id}' not found")
    return result


@router.post("/adjust", response_model=CookPlanAdjustment)
def adjust_trays(
    body: TrayAdjustment,
    svc: CookPlanService = Depends(get_cook_plan_service),
):
    return svc.adjust_trays(body.dish_id, body.new_trays, body.reason)
