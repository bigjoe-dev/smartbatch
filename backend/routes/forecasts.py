from fastapi import APIRouter, Depends, Query

from backend.dependencies import get_forecast_service
from backend.models import DishForecast
from backend.services.base import ForecastService

router = APIRouter(prefix="/forecasts", tags=["forecasts"])

TODAY = "2026-03-19"


@router.get("", response_model=list[DishForecast])
def list_forecasts(
    date: str = Query(default=TODAY),
    svc: ForecastService = Depends(get_forecast_service),
):
    return svc.get_forecasts(date)


@router.get("/{dish_id}", response_model=DishForecast)
def get_forecast(
    dish_id: str,
    date: str = Query(default=TODAY),
    svc: ForecastService = Depends(get_forecast_service),
):
    fc = svc.get_forecast_for_dish(dish_id, date)
    if not fc:
        from fastapi import HTTPException
        raise HTTPException(404, f"No forecast for dish '{dish_id}'")
    return fc
