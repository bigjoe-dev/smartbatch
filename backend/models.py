"""
Pydantic models mirroring the frontend TypeScript types.
These serve as the API contract between frontend and backend.
All models serialize to camelCase JSON to match the TypeScript interfaces.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict


def _to_camel(s: str) -> str:
    parts = s.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


class CamelModel(BaseModel):
    """Base model that serializes field names to camelCase."""
    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
    )


# === Cafeteria & Kitchen ===


class OperatingHours(BaseModel):
    start: str
    end: str


class CafeteriaLine(BaseModel):
    id: str
    name: str


class StaffOnDuty(CamelModel):
    cooks: int
    prep_assistants: int


class Cafeteria(CamelModel):
    name: str
    daily_capacity: int
    operating_hours: OperatingHours
    lines: list[CafeteriaLine]
    staff_on_duty: StaffOnDuty


# === Dishes ===


class DishLine(str, Enum):
    MAIN = "Main"
    VEGGIE = "Veggie"
    SOUP = "Soup"
    SALAD = "Salad"


class Dish(CamelModel):
    id: str
    name: str
    line: DishLine
    tray_size: int
    max_trays: int
    shelf_life: str
    image_url: Optional[str] = None


# === Forecasts ===


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ForecastFactor(BaseModel):
    label: str
    impact: str  # "positive" | "negative" | "neutral"


class DishForecast(CamelModel):
    dish_id: str
    date: str
    predicted_demand: int
    confidence: int
    confidence_level: ConfidenceLevel
    recommended_trays: int
    backup_trays: int
    factors: list[ForecastFactor]
    historical_demand: list[int]


# === Cook Plans ===


class BatchStatus(str, Enum):
    UPCOMING = "upcoming"
    IN_PROGRESS = "in-progress"
    DONE = "done"


class Batch(CamelModel):
    id: str
    dish_id: str
    tray_number: int
    total_trays: int
    start_time: str
    end_time: str
    status: BatchStatus
    is_backup: bool


class CookPlanAdjustment(CamelModel):
    id: str
    dish_id: str
    previous_trays: int
    new_trays: int
    reason: str
    timestamp: str


class CookPlan(CamelModel):
    date: str
    batches: list[Batch]
    adjustments: list[CookPlanAdjustment]


# === Prep List ===


class TimeBlock(str, Enum):
    EARLY_AM = "early-am"
    MID_AM = "mid-am"
    BEFORE_SERVICE = "before-service"


class PrepItem(CamelModel):
    id: str
    ingredient: str
    quantity: str
    associated_dishes: list[str]
    time_block: TimeBlock
    estimated_minutes: int
    completed: bool
    is_shared: bool


# === Waste Tracking ===


class WasteReason(str, Enum):
    OVERPRODUCTION = "overproduction"
    SPOILED = "spoiled"
    PLATE_WASTE = "plate-waste"
    OTHER = "other"


class WasteEntry(CamelModel):
    id: str
    dish_id: str
    date: str
    kg: float
    reason: WasteReason
    timestamp: str


class DailyWasteSummary(CamelModel):
    date: str
    total_kg: float
    cost_eur: float
    co2_avoided_kg: float


class WasteCreateRequest(CamelModel):
    dish_id: str
    kg: float
    reason: WasteReason


# === Impact Metrics ===


class ImpactMetrics(CamelModel):
    period: str
    waste_avoided_kg: float
    money_saved_eur: float
    co2_avoided_kg: float
    meals_redirected: int
    forecast_accuracy: float


class WeeklyImpact(CamelModel):
    week_label: str
    waste_avoided_kg: float
    money_saved_eur: float
    co2_avoided_kg: float


# === Meal Redirect ===


class RedirectStatus(str, Enum):
    AVAILABLE = "available"
    CLAIMED = "claimed"
    EXPIRED = "expired"


class RedirectItem(CamelModel):
    id: str
    dish_id: str
    quantity: int
    time_remaining: str
    status: RedirectStatus
    partner_org: Optional[str] = None


# === Request models ===


class BatchStatusUpdate(CamelModel):
    status: BatchStatus


class TrayAdjustment(CamelModel):
    dish_id: str
    new_trays: int
    reason: str


class TogglePrepItem(CamelModel):
    completed: bool
