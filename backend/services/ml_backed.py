"""
ML-backed service implementations.

When a trained model exists and the user has configured today's menu,
these services generate dishes, forecasts, and cook plans from real
ML predictions instead of simulated data.
"""

from __future__ import annotations

import json
import math
import uuid
from datetime import datetime

from backend.database import get_connection, get_state, set_state, has_trained_model
from backend.models import (
    Batch,
    BatchStatus,
    Cafeteria,
    CafeteriaLine,
    CookPlan,
    CookPlanAdjustment,
    ConfidenceLevel,
    Dish,
    DishForecast,
    DishLine,
    ForecastFactor,
    OperatingHours,
    StaffOnDuty,
)
from backend.services.base import CookPlanService, DishService, ForecastService


# ── Helpers ──────────────────────────────────────

def _slugify(name: str) -> str:
    """Turn a menu item name into a url-safe id."""
    return name.lower().replace(" ", "-").replace("'", "")


def _assign_line(name: str, idx: int) -> DishLine:
    """Heuristic line assignment based on name keywords."""
    lower = name.lower()
    soup_kw = ["soup", "broth", "bisque", "chowder", "stew"]
    salad_kw = ["salad", "slaw", "greens"]
    veggie_kw = ["veg", "tofu", "mushroom", "paneer", "falafel", "tempeh"]
    if any(k in lower for k in soup_kw):
        return DishLine.SOUP
    if any(k in lower for k in salad_kw):
        return DishLine.SALAD
    if any(k in lower for k in veggie_kw):
        return DishLine.VEGGIE
    # Alternate main lines for variety
    return DishLine.MAIN


def _confidence_from_r2(r2: float, spread_factor: float = 1.0) -> tuple[int, ConfidenceLevel]:
    """
    Derive a confidence score from the model's R² and a per-dish spread.
    """
    base = max(40, min(95, int(r2 * 100 * spread_factor)))
    if base >= 80:
        return base, ConfidenceLevel.HIGH
    if base >= 65:
        return base, ConfidenceLevel.MEDIUM
    return base, ConfidenceLevel.LOW


# ── Menu configuration storage ───────────────────

def get_menu_config() -> dict | None:
    """Return stored menu configuration, or None."""
    return get_state("menu_config", None)


def save_menu_config(config: dict) -> None:
    set_state("menu_config", config)


def get_available_menu_items() -> dict:
    """Return unique menu items and context options from training data."""
    conn = get_connection()
    items = conn.execute(
        "SELECT DISTINCT menu_item_name FROM training_data ORDER BY menu_item_name"
    ).fetchall()
    rtypes = conn.execute(
        "SELECT DISTINCT restaurant_type FROM training_data ORDER BY restaurant_type"
    ).fetchall()
    mtypes = conn.execute(
        "SELECT DISTINCT meal_type FROM training_data ORDER BY meal_type"
    ).fetchall()
    weather = conn.execute(
        "SELECT DISTINCT weather_condition FROM training_data ORDER BY weather_condition"
    ).fetchall()

    # Get avg costs per menu item for default values
    costs = conn.execute("""
        SELECT menu_item_name,
               AVG(typical_ingredient_cost) as avg_ingredient_cost,
               AVG(observed_market_price)   as avg_market_price,
               AVG(actual_selling_price)    as avg_selling_price
        FROM training_data
        GROUP BY menu_item_name
        ORDER BY menu_item_name
    """).fetchall()
    conn.close()

    cost_map = {}
    for row in costs:
        cost_map[row["menu_item_name"]] = {
            "typical_ingredient_cost": round(row["avg_ingredient_cost"], 2),
            "observed_market_price": round(row["avg_market_price"], 2),
            "actual_selling_price": round(row["avg_selling_price"], 2),
        }

    return {
        "menu_items": [r["menu_item_name"] for r in items],
        "restaurant_types": [r["restaurant_type"] for r in rtypes],
        "meal_types": [r["meal_type"] for r in mtypes],
        "weather_conditions": [r["weather_condition"] for r in weather],
        "cost_defaults": cost_map,
    }


def generate_predictions_for_menu(config: dict) -> list[dict]:
    """
    Run ML predictions for the configured menu.
    config = {
        selected_items: [...],
        restaurant_type: str,
        meal_type: str,
        weather_condition: str,
        ...
    }
    Returns list of {menu_item_name, predicted_quantity, ...}
    """
    from backend.services.ml_service import predict

    items_input = []
    for item_name in config["selected_items"]:
        cost_defaults = config.get("cost_defaults", {}).get(item_name, {})
        items_input.append({
            "menu_item_name": item_name,
            "restaurant_type": config.get("restaurant_type", "Casual Dining"),
            "meal_type": config.get("meal_type", "Lunch"),
            "weather_condition": config.get("weather_condition", "Sunny"),
            "has_promotion": int(config.get("has_promotion", 0)),
            "special_event": int(config.get("special_event", 0)),
            "typical_ingredient_cost": cost_defaults.get("typical_ingredient_cost", 5.0),
            "observed_market_price": cost_defaults.get("observed_market_price", 12.0),
            "actual_selling_price": cost_defaults.get("actual_selling_price", 10.0),
        })

    results = predict(items_input)
    return results


# ── ML-Backed Dish Service ───────────────────────

_TRAY_SIZE_DEFAULT = 30
_MAX_TRAYS_DEFAULT = 12


class MLDishService(DishService):
    """Generates Dish objects from the menu config + training data."""

    def get_cafeteria(self) -> Cafeteria:
        return Cafeteria(
            name="SmartBatch Kitchen",
            daily_capacity=1500,
            operating_hours=OperatingHours(start="11:00", end="14:00"),
            lines=[
                CafeteriaLine(id="main", name="Main"),
                CafeteriaLine(id="veggie", name="Veggie"),
                CafeteriaLine(id="soup", name="Soup/Salad"),
            ],
            staff_on_duty=StaffOnDuty(cooks=8, prep_assistants=4),
        )

    def get_dishes(self) -> list[Dish]:
        config = get_menu_config()
        if not config:
            return []
        return self._build_dishes(config["selected_items"])

    def get_dish(self, dish_id: str) -> Dish | None:
        for d in self.get_dishes():
            if d.id == dish_id:
                return d
        return None

    def _build_dishes(self, item_names: list[str]) -> list[Dish]:
        dishes = []
        for i, name in enumerate(item_names):
            dishes.append(Dish(
                id=_slugify(name),
                name=name,
                line=_assign_line(name, i),
                tray_size=_TRAY_SIZE_DEFAULT,
                max_trays=_MAX_TRAYS_DEFAULT,
                shelf_life="3h hot-hold",
            ))
        return dishes


# ── ML-Backed Forecast Service ───────────────────

class MLForecastService(ForecastService):
    """Generates forecasts from ML predictions."""

    def get_forecasts(self, date: str) -> list[DishForecast]:
        config = get_menu_config()
        if not config or "predictions" not in config:
            return []
        return [self._build_forecast(p, date) for p in config["predictions"]]

    def get_forecast_for_dish(self, dish_id: str, date: str) -> DishForecast | None:
        for fc in self.get_forecasts(date):
            if fc.dish_id == dish_id:
                return fc
        return None

    def _build_forecast(self, prediction: dict, date: str) -> DishForecast:
        name = prediction["menu_item_name"]
        dish_id = _slugify(name)
        demand = max(1, int(round(prediction["predicted_quantity"])))
        trays_needed = max(1, math.ceil(demand / _TRAY_SIZE_DEFAULT))
        backup = max(0, math.ceil(trays_needed * 0.15))  # 15% backup

        # Get model R² for confidence
        from backend.services.ml_service import get_model_metrics
        model_info = get_model_metrics()
        r2 = model_info["metrics"]["r2"] if model_info else 0.5
        conf, conf_level = _confidence_from_r2(r2)

        # Build factors from context
        factors = []
        weather = prediction.get("weather_condition", "")
        if weather:
            factors.append(ForecastFactor(label=f"Weather: {weather}", impact="neutral"))
        if prediction.get("has_promotion"):
            factors.append(ForecastFactor(label="Promotion active", impact="positive"))
        if prediction.get("special_event"):
            factors.append(ForecastFactor(label="Special event today", impact="positive"))
        factors.append(ForecastFactor(
            label=f"ML prediction (R²={r2:.2f})",
            impact="positive" if r2 > 0.7 else "neutral",
        ))

        # Synthetic historical — slight variation around predicted
        import random
        hist = [max(1, demand + random.randint(-int(demand * 0.1), int(demand * 0.1))) for _ in range(7)]

        return DishForecast(
            dish_id=dish_id,
            date=date,
            predicted_demand=demand,
            confidence=conf,
            confidence_level=conf_level,
            recommended_trays=trays_needed,
            backup_trays=backup,
            factors=factors,
            historical_demand=hist,
        )


# ── ML-Backed Cook Plan Service ──────────────────

class MLCookPlanService(CookPlanService):
    """Generates cook plan batches from ML predictions."""

    def __init__(self) -> None:
        self._adjustments: list[CookPlanAdjustment] = []
        self._batch_overrides: dict[str, BatchStatus] = {}

    def get_cook_plan(self, date: str) -> CookPlan:
        config = get_menu_config()
        if not config or "predictions" not in config:
            return CookPlan(date=date, batches=[], adjustments=[])

        batches = self._generate_batches(config["predictions"])
        return CookPlan(date=date, batches=batches, adjustments=self._adjustments)

    def update_batch_status(self, batch_id: str, status: BatchStatus) -> Batch | None:
        self._batch_overrides[batch_id] = status
        # Regenerate and find
        config = get_menu_config()
        if not config or "predictions" not in config:
            return None
        batches = self._generate_batches(config["predictions"])
        for b in batches:
            if b.id == batch_id:
                return b
        return None

    def adjust_trays(self, dish_id: str, new_trays: int, reason: str) -> CookPlanAdjustment:
        config = get_menu_config()
        current = 0
        if config and "predictions" in config:
            batches = self._generate_batches(config["predictions"])
            current = len([b for b in batches if b.dish_id == dish_id and not b.is_backup])

        adj = CookPlanAdjustment(
            id=f"adj-{uuid.uuid4().hex[:8]}",
            dish_id=dish_id,
            previous_trays=current,
            new_trays=new_trays,
            reason=reason,
            timestamp=datetime.now().isoformat(),
        )
        self._adjustments.append(adj)
        return adj

    def _generate_batches(self, predictions: list[dict]) -> list[Batch]:
        batches: list[Batch] = []
        for pred in predictions:
            name = pred["menu_item_name"]
            dish_id = _slugify(name)
            demand = max(1, int(round(pred["predicted_quantity"])))
            main_trays = max(1, math.ceil(demand / _TRAY_SIZE_DEFAULT))
            backup_trays = max(0, math.ceil(main_trays * 0.15))
            prefix = dish_id[:4]

            hour, minute = 7, 30
            for i in range(1, main_trays + 1):
                batch_id = f"{prefix}-{i}"
                status = self._batch_overrides.get(batch_id, BatchStatus.UPCOMING)
                st = f"{hour:02d}:{minute:02d}"
                eh = hour + (minute + 30) // 60
                em = (minute + 30) % 60
                batches.append(Batch(
                    id=batch_id,
                    dish_id=dish_id,
                    tray_number=i,
                    total_trays=main_trays,
                    start_time=st,
                    end_time=f"{eh:02d}:{em:02d}",
                    status=status,
                    is_backup=False,
                ))
                minute += 20
                if minute >= 60:
                    minute -= 60
                    hour += 1

            for j in range(1, backup_trays + 1):
                batch_id = f"{prefix}-b{j}"
                status = self._batch_overrides.get(batch_id, BatchStatus.UPCOMING)
                batches.append(Batch(
                    id=batch_id,
                    dish_id=dish_id,
                    tray_number=main_trays + j,
                    total_trays=main_trays + backup_trays,
                    start_time="12:00",
                    end_time="13:00",
                    status=status,
                    is_backup=True,
                ))
        return batches
