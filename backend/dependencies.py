"""
Dependency injection for FastAPI.

Dynamically selects ML-backed or simulated services
based on whether a trained model and menu config exist.
"""

from backend.services.base import (
    CookPlanService,
    DishService,
    ForecastService,
    ImpactService,
    PrepListService,
    WasteService,
)
from backend.services.simulator import (
    SimulatedCookPlanService,
    SimulatedDishService,
    SimulatedForecastService,
    SimulatedImpactService,
    SimulatedPrepListService,
    SimulatedWasteService,
)
from backend.services.ml_backed import (
    MLDishService,
    MLForecastService,
    MLCookPlanService,
    get_menu_config,
)
from backend.services.ml_service import has_trained_model

# ── Simulated singletons (always available) ──────
_sim_dish = SimulatedDishService()
_sim_forecast = SimulatedForecastService()
_sim_cook_plan = SimulatedCookPlanService()
_sim_prep_list = SimulatedPrepListService()
_sim_waste = SimulatedWasteService()
_sim_impact = SimulatedImpactService()

# ── ML singletons (lazy, created once) ───────────
_ml_dish = MLDishService()
_ml_forecast = MLForecastService()
_ml_cook_plan = MLCookPlanService()


def _use_ml() -> bool:
    """Return True when an ML model is trained AND the menu is configured."""
    return has_trained_model() and get_menu_config() is not None


# ── FastAPI dependency functions ─────────────────

def get_dish_service() -> DishService:
    return _ml_dish if _use_ml() else _sim_dish


def get_forecast_service() -> ForecastService:
    return _ml_forecast if _use_ml() else _sim_forecast


def get_cook_plan_service() -> CookPlanService:
    return _ml_cook_plan if _use_ml() else _sim_cook_plan


def get_prep_list_service() -> PrepListService:
    return _sim_prep_list


def get_waste_service() -> WasteService:
    return _sim_waste


def get_impact_service() -> ImpactService:
    return _sim_impact
