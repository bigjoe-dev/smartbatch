"""
Abstract base classes for all SmartBatch services.

To add a real ML backend later, create new classes that inherit from these
bases and implement the abstract methods. Then swap them in via the
service registry in backend/dependencies.py.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from backend.models import (
    Batch,
    BatchStatus,
    Cafeteria,
    CookPlan,
    CookPlanAdjustment,
    DailyWasteSummary,
    Dish,
    DishForecast,
    ImpactMetrics,
    PrepItem,
    RedirectItem,
    WasteEntry,
    WasteReason,
    WeeklyImpact,
)


class DishService(ABC):
    """Provides dish & cafeteria metadata."""

    @abstractmethod
    def get_cafeteria(self) -> Cafeteria: ...

    @abstractmethod
    def get_dishes(self) -> list[Dish]: ...

    @abstractmethod
    def get_dish(self, dish_id: str) -> Dish | None: ...


class ForecastService(ABC):
    """
    Generates demand forecasts.

    Replace with a real ML model by subclassing and implementing
    `get_forecasts()` to call your model inference endpoint.
    """

    @abstractmethod
    def get_forecasts(self, date: str) -> list[DishForecast]: ...

    @abstractmethod
    def get_forecast_for_dish(self, dish_id: str, date: str) -> DishForecast | None: ...


class CookPlanService(ABC):
    """
    Manages cook plans: batch scheduling, status updates, tray adjustments.

    Replace with an optimisation model by subclassing and implementing
    `generate_cook_plan()`.
    """

    @abstractmethod
    def get_cook_plan(self, date: str) -> CookPlan: ...

    @abstractmethod
    def update_batch_status(self, batch_id: str, status: BatchStatus) -> Batch | None: ...

    @abstractmethod
    def adjust_trays(self, dish_id: str, new_trays: int, reason: str) -> CookPlanAdjustment: ...


class PrepListService(ABC):
    """Manages prep list items."""

    @abstractmethod
    def get_prep_items(self, date: str) -> list[PrepItem]: ...

    @abstractmethod
    def toggle_prep_item(self, item_id: str, completed: bool) -> PrepItem | None: ...


class WasteService(ABC):
    """Tracks food waste entries and generates summaries."""

    @abstractmethod
    def get_entries(self, date: str | None = None) -> list[WasteEntry]: ...

    @abstractmethod
    def add_entry(self, dish_id: str, kg: float, reason: WasteReason) -> WasteEntry: ...

    @abstractmethod
    def remove_entry(self, entry_id: str) -> bool: ...

    @abstractmethod
    def get_weekly_summary(self) -> list[DailyWasteSummary]: ...


class ImpactService(ABC):
    """Calculates environmental and financial impact metrics."""

    @abstractmethod
    def get_current_impact(self) -> ImpactMetrics: ...

    @abstractmethod
    def get_weekly_impact(self) -> list[WeeklyImpact]: ...

    @abstractmethod
    def get_redirect_items(self) -> list[RedirectItem]: ...
