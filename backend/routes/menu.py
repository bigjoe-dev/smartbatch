"""
Menu configuration routes.

Lets the user pick today's menu items, set conditions
(weather, promotions, etc.), and generate ML predictions.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.database import has_trained_model, get_training_data_count
from backend.services.ml_backed import (
    get_available_menu_items,
    get_menu_config,
    save_menu_config,
    generate_predictions_for_menu,
)

router = APIRouter(prefix="/menu", tags=["menu"])


class MenuConfigRequest(BaseModel):
    selected_items: list[str]
    restaurant_type: str = "Casual Dining"
    meal_type: str = "Lunch"
    weather_condition: str = "Sunny"
    has_promotion: bool = False
    special_event: bool = False


@router.get("/available")
def available_items():
    """
    Return all unique menu items and context options from training data
    so the frontend can present a picker.
    """
    if get_training_data_count() == 0:
        raise HTTPException(400, "No training data. Upload a CSV first.")
    return get_available_menu_items()


@router.get("/config")
def current_config():
    """Return the current menu configuration and predictions."""
    config = get_menu_config()
    if config is None:
        return {"configured": False}
    return {"configured": True, **config}


@router.post("/configure")
def configure_menu(body: MenuConfigRequest):
    """
    Configure today's menu and run ML predictions.
    This generates the dishes, forecasts, and cook plan batches.
    """
    if not has_trained_model():
        raise HTTPException(400, "No trained model. Train a model first.")

    if not body.selected_items:
        raise HTTPException(400, "Select at least one menu item.")

    # Get cost defaults from training data
    available = get_available_menu_items()
    cost_defaults = available.get("cost_defaults", {})

    # Validate selected items
    valid_items = set(available["menu_items"])
    invalid = [i for i in body.selected_items if i not in valid_items]
    if invalid:
        raise HTTPException(400, f"Unknown menu items: {', '.join(invalid)}")

    config = {
        "selected_items": body.selected_items,
        "restaurant_type": body.restaurant_type,
        "meal_type": body.meal_type,
        "weather_condition": body.weather_condition,
        "has_promotion": body.has_promotion,
        "special_event": body.special_event,
        "cost_defaults": cost_defaults,
    }

    # Run predictions
    predictions = generate_predictions_for_menu(config)
    config["predictions"] = predictions

    save_menu_config(config)

    # Return summary
    return {
        "status": "ok",
        "items": [
            {
                "menu_item_name": p["menu_item_name"],
                "predicted_quantity": p["predicted_quantity"],
            }
            for p in predictions
        ],
        "config": {
            "restaurant_type": body.restaurant_type,
            "meal_type": body.meal_type,
            "weather_condition": body.weather_condition,
            "has_promotion": body.has_promotion,
            "special_event": body.special_event,
        },
    }
