from fastapi import APIRouter, Depends

from backend.dependencies import get_dish_service
from backend.models import Cafeteria, Dish
from backend.services.base import DishService

router = APIRouter(prefix="/dishes", tags=["dishes"])


@router.get("", response_model=list[Dish])
def list_dishes(svc: DishService = Depends(get_dish_service)):
    return svc.get_dishes()


@router.get("/cafeteria", response_model=Cafeteria)
def get_cafeteria(svc: DishService = Depends(get_dish_service)):
    return svc.get_cafeteria()


@router.get("/{dish_id}", response_model=Dish)
def get_dish(dish_id: str, svc: DishService = Depends(get_dish_service)):
    dish = svc.get_dish(dish_id)
    if not dish:
        from fastapi import HTTPException
        raise HTTPException(404, f"Dish '{dish_id}' not found")
    return dish
