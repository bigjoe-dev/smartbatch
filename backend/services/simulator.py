"""
Simulated implementations of all services.

These return realistic mock data. When you're ready to add real ML,
create new service classes (e.g., MLForecastService) that inherit from
the abstract bases and swap them in dependencies.py.
"""

from __future__ import annotations

import random
import uuid
from datetime import datetime

from backend.models import (
    Batch,
    BatchStatus,
    Cafeteria,
    CafeteriaLine,
    CookPlan,
    CookPlanAdjustment,
    DailyWasteSummary,
    Dish,
    DishForecast,
    DishLine,
    ConfidenceLevel,
    ForecastFactor,
    ImpactMetrics,
    OperatingHours,
    PrepItem,
    RedirectItem,
    RedirectStatus,
    StaffOnDuty,
    TimeBlock,
    WasteEntry,
    WasteReason,
    WeeklyImpact,
)
from backend.services.base import (
    CookPlanService,
    DishService,
    ForecastService,
    ImpactService,
    PrepListService,
    WasteService,
)


# ──────────────────────────────────────────────
#  Static seed data (mirrors frontend mock data)
# ──────────────────────────────────────────────

_CAFETERIA = Cafeteria(
    name="TU Munich Mensa Garching",
    daily_capacity=1200,
    operating_hours=OperatingHours(start="11:00", end="14:00"),
    lines=[
        CafeteriaLine(id="main", name="Main"),
        CafeteriaLine(id="veggie", name="Veggie"),
        CafeteriaLine(id="soup", name="Soup/Salad"),
    ],
    staff_on_duty=StaffOnDuty(cooks=8, prep_assistants=4),
)

_DISHES: list[Dish] = [
    Dish(id="schweinebraten", name="Roast Pork with Dumplings", line=DishLine.MAIN, tray_size=40, max_trays=12, shelf_life="2h hot-hold"),
    Dish(id="haehnchen-curry", name="Chicken Curry with Rice", line=DishLine.MAIN, tray_size=35, max_trays=10, shelf_life="3h hot-hold"),
    Dish(id="gemuese-lasagne", name="Vegetable Lasagna", line=DishLine.VEGGIE, tray_size=30, max_trays=8, shelf_life="2.5h hot-hold"),
    Dish(id="kartoffelsuppe", name="Potato Soup", line=DishLine.SOUP, tray_size=50, max_trays=6, shelf_life="4h hot-hold"),
    Dish(id="salatteller", name="Mixed Salad Plate", line=DishLine.SALAD, tray_size=25, max_trays=10, shelf_life="6h cold"),
]

_DISH_MAP: dict[str, Dish] = {d.id: d for d in _DISHES}

TODAY = "2026-03-19"


# ──────────────────────────────────────────────
#  Dish Service
# ──────────────────────────────────────────────


class SimulatedDishService(DishService):
    def get_cafeteria(self) -> Cafeteria:
        return _CAFETERIA

    def get_dishes(self) -> list[Dish]:
        return list(_DISHES)

    def get_dish(self, dish_id: str) -> Dish | None:
        return _DISH_MAP.get(dish_id)


# ──────────────────────────────────────────────
#  Forecast Service
# ──────────────────────────────────────────────

_BASE_FORECASTS: dict[str, dict] = {
    "schweinebraten": dict(
        predicted_demand=320, confidence=87, confidence_level=ConfidenceLevel.HIGH,
        recommended_trays=8, backup_trays=2,
        factors=[
            ForecastFactor(label="Thursday — typical high demand", impact="positive"),
            ForecastFactor(label="18°C partly cloudy", impact="neutral"),
            ForecastFactor(label="No special events", impact="neutral"),
            ForecastFactor(label="Semester in session", impact="positive"),
        ],
        historical_demand=[290, 310, 305, 330, 315, 325, 320],
    ),
    "haehnchen-curry": dict(
        predicted_demand=245, confidence=82, confidence_level=ConfidenceLevel.HIGH,
        recommended_trays=7, backup_trays=1,
        factors=[
            ForecastFactor(label="Curry consistently popular", impact="positive"),
            ForecastFactor(label="Thursday — average for curry", impact="neutral"),
            ForecastFactor(label="Semester in session", impact="positive"),
        ],
        historical_demand=[230, 250, 240, 255, 235, 248, 245],
    ),
    "gemuese-lasagne": dict(
        predicted_demand=180, confidence=74, confidence_level=ConfidenceLevel.MEDIUM,
        recommended_trays=6, backup_trays=2,
        factors=[
            ForecastFactor(label="Veggie demand growing trend", impact="positive"),
            ForecastFactor(label="Thursday — lower veggie demand", impact="negative"),
            ForecastFactor(label="Competing with strong main dishes", impact="negative"),
        ],
        historical_demand=[160, 175, 185, 170, 190, 178, 180],
    ),
    "kartoffelsuppe": dict(
        predicted_demand=290, confidence=91, confidence_level=ConfidenceLevel.HIGH,
        recommended_trays=6, backup_trays=0,
        factors=[
            ForecastFactor(label="18°C — good soup weather", impact="positive"),
            ForecastFactor(label="Kartoffelsuppe is a staple", impact="positive"),
            ForecastFactor(label="High historical consistency", impact="positive"),
        ],
        historical_demand=[280, 295, 285, 300, 288, 292, 290],
    ),
    "salatteller": dict(
        predicted_demand=150, confidence=68, confidence_level=ConfidenceLevel.LOW,
        recommended_trays=6, backup_trays=2,
        factors=[
            ForecastFactor(label="18°C — moderate salad weather", impact="neutral"),
            ForecastFactor(label="Thursday — variable salad demand", impact="negative"),
            ForecastFactor(label="Salad demand is volatile", impact="negative"),
        ],
        historical_demand=[120, 165, 140, 180, 130, 155, 150],
    ),
}


class SimulatedForecastService(ForecastService):
    """
    Returns simulated forecasts with slight random jitter so the data
    feels dynamic. Replace this class with an ML-backed implementation.
    """

    def _jitter(self, value: int, pct: float = 0.05) -> int:
        """Add random jitter within ±pct of value."""
        delta = int(value * pct)
        return value + random.randint(-delta, delta)

    def get_forecasts(self, date: str) -> list[DishForecast]:
        return [self._build(dish_id, date) for dish_id in _BASE_FORECASTS]

    def get_forecast_for_dish(self, dish_id: str, date: str) -> DishForecast | None:
        if dish_id not in _BASE_FORECASTS:
            return None
        return self._build(dish_id, date)

    def _build(self, dish_id: str, date: str) -> DishForecast:
        base = _BASE_FORECASTS[dish_id]
        demand = self._jitter(base["predicted_demand"])
        dish = _DISH_MAP[dish_id]
        rec_trays = max(1, round(demand / dish.tray_size))
        return DishForecast(
            dish_id=dish_id,
            date=date,
            predicted_demand=demand,
            confidence=base["confidence"],
            confidence_level=base["confidence_level"],
            recommended_trays=rec_trays,
            backup_trays=base["backup_trays"],
            factors=base["factors"],
            historical_demand=base["historical_demand"],
        )


# ──────────────────────────────────────────────
#  Cook Plan Service
# ──────────────────────────────────────────────


def _generate_batches() -> list[Batch]:
    """Generate batches matching the frontend seed data."""
    batches: list[Batch] = []
    configs = [
        ("schweinebraten", 8, 2, "07:30"),
        ("haehnchen-curry", 7, 1, "08:00"),
        ("gemuese-lasagne", 6, 2, "07:30"),
        ("kartoffelsuppe", 6, 0, "08:00"),
        ("salatteller", 6, 2, "08:00"),
    ]
    for dish_id, main_trays, backup_trays, start_str in configs:
        prefix = dish_id[:2]
        hour, minute = map(int, start_str.split(":"))
        for i in range(1, main_trays + 1):
            st = f"{hour:02d}:{minute:02d}"
            eh = hour + 1 + (minute + 30) // 60
            em = (minute + 30) % 60
            et = f"{eh:02d}:{em:02d}"
            # First ~40% done, next ~20% in-progress, rest upcoming
            if i <= int(main_trays * 0.4):
                status = BatchStatus.DONE
            elif i <= int(main_trays * 0.6):
                status = BatchStatus.IN_PROGRESS
            else:
                status = BatchStatus.UPCOMING
            batches.append(Batch(
                id=f"{prefix}-{i}",
                dish_id=dish_id,
                tray_number=i,
                total_trays=main_trays,
                start_time=st,
                end_time=et,
                status=status,
                is_backup=False,
            ))
            minute += 30
            if minute >= 60:
                minute -= 60
                hour += 1
        for j in range(1, backup_trays + 1):
            batches.append(Batch(
                id=f"{prefix}-b{j}",
                dish_id=dish_id,
                tray_number=main_trays + j,
                total_trays=main_trays + backup_trays,
                start_time="12:00",
                end_time="13:00",
                status=BatchStatus.UPCOMING,
                is_backup=True,
            ))
    return batches


class SimulatedCookPlanService(CookPlanService):
    def __init__(self) -> None:
        self._batches: list[Batch] = _generate_batches()
        self._adjustments: list[CookPlanAdjustment] = []

    def get_cook_plan(self, date: str) -> CookPlan:
        return CookPlan(
            date=date,
            batches=self._batches,
            adjustments=self._adjustments,
        )

    def update_batch_status(self, batch_id: str, status: BatchStatus) -> Batch | None:
        for i, b in enumerate(self._batches):
            if b.id == batch_id:
                updated = b.model_copy(update={"status": status})
                self._batches[i] = updated
                return updated
        return None

    def adjust_trays(self, dish_id: str, new_trays: int, reason: str) -> CookPlanAdjustment:
        current = len([b for b in self._batches if b.dish_id == dish_id and not b.is_backup])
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


# ──────────────────────────────────────────────
#  Prep List Service
# ──────────────────────────────────────────────


def _generate_prep_items() -> list[PrepItem]:
    return [
        PrepItem(id="p1", ingredient="Peel & cut potatoes", quantity="25 kg", associated_dishes=["schweinebraten", "kartoffelsuppe"], time_block=TimeBlock.EARLY_AM, estimated_minutes=45, completed=True, is_shared=True),
        PrepItem(id="p2", ingredient="Dice onions", quantity="8 kg", associated_dishes=["haehnchen-curry", "kartoffelsuppe", "gemuese-lasagne"], time_block=TimeBlock.EARLY_AM, estimated_minutes=30, completed=True, is_shared=True),
        PrepItem(id="p3", ingredient="Marinate pork roast", quantity="35 kg", associated_dishes=["schweinebraten"], time_block=TimeBlock.EARLY_AM, estimated_minutes=20, completed=True, is_shared=False),
        PrepItem(id="p4", ingredient="Prepare dumpling dough", quantity="15 kg", associated_dishes=["schweinebraten"], time_block=TimeBlock.EARLY_AM, estimated_minutes=40, completed=True, is_shared=False),
        PrepItem(id="p5", ingredient="Cut vegetables (peppers, zucchini, eggplant)", quantity="12 kg", associated_dishes=["gemuese-lasagne"], time_block=TimeBlock.MID_AM, estimated_minutes=35, completed=True, is_shared=False),
        PrepItem(id="p6", ingredient="Cook curry sauce", quantity="20 L", associated_dishes=["haehnchen-curry"], time_block=TimeBlock.MID_AM, estimated_minutes=25, completed=False, is_shared=False),
        PrepItem(id="p7", ingredient="Wash & soak rice", quantity="18 kg", associated_dishes=["haehnchen-curry"], time_block=TimeBlock.MID_AM, estimated_minutes=10, completed=False, is_shared=False),
        PrepItem(id="p8", ingredient="Béchamel sauce for lasagna", quantity="15 L", associated_dishes=["gemuese-lasagne"], time_block=TimeBlock.MID_AM, estimated_minutes=20, completed=False, is_shared=False),
        PrepItem(id="p9", ingredient="Wash & portion salad", quantity="10 kg", associated_dishes=["salatteller"], time_block=TimeBlock.BEFORE_SERVICE, estimated_minutes=30, completed=False, is_shared=False),
        PrepItem(id="p10", ingredient="Mix dressings", quantity="5 L", associated_dishes=["salatteller"], time_block=TimeBlock.BEFORE_SERVICE, estimated_minutes=15, completed=False, is_shared=False),
        PrepItem(id="p11", ingredient="Season soup & keep warm", quantity="50 L", associated_dishes=["kartoffelsuppe"], time_block=TimeBlock.BEFORE_SERVICE, estimated_minutes=10, completed=False, is_shared=False),
        PrepItem(id="p12", ingredient="Check tray setup", quantity="All trays", associated_dishes=["schweinebraten", "haehnchen-curry", "gemuese-lasagne", "kartoffelsuppe", "salatteller"], time_block=TimeBlock.BEFORE_SERVICE, estimated_minutes=15, completed=False, is_shared=True),
    ]


class SimulatedPrepListService(PrepListService):
    def __init__(self) -> None:
        self._items: list[PrepItem] = _generate_prep_items()

    def get_prep_items(self, date: str) -> list[PrepItem]:
        return self._items

    def toggle_prep_item(self, item_id: str, completed: bool) -> PrepItem | None:
        for i, item in enumerate(self._items):
            if item.id == item_id:
                updated = item.model_copy(update={"completed": completed})
                self._items[i] = updated
                return updated
        return None


# ──────────────────────────────────────────────
#  Waste Service
# ──────────────────────────────────────────────


def _generate_waste_entries() -> list[WasteEntry]:
    return [
        WasteEntry(id="w1", dish_id="schweinebraten", date="2026-03-18", kg=4.2, reason=WasteReason.OVERPRODUCTION, timestamp="2026-03-18T14:30:00"),
        WasteEntry(id="w2", dish_id="haehnchen-curry", date="2026-03-18", kg=2.1, reason=WasteReason.PLATE_WASTE, timestamp="2026-03-18T14:30:00"),
        WasteEntry(id="w3", dish_id="gemuese-lasagne", date="2026-03-18", kg=5.8, reason=WasteReason.OVERPRODUCTION, timestamp="2026-03-18T14:45:00"),
        WasteEntry(id="w4", dish_id="kartoffelsuppe", date="2026-03-18", kg=1.5, reason=WasteReason.PLATE_WASTE, timestamp="2026-03-18T14:30:00"),
        WasteEntry(id="w5", dish_id="salatteller", date="2026-03-18", kg=4.6, reason=WasteReason.SPOILED, timestamp="2026-03-18T15:00:00"),
        WasteEntry(id="w6", dish_id="schweinebraten", date="2026-03-17", kg=3.5, reason=WasteReason.OVERPRODUCTION, timestamp="2026-03-17T14:30:00"),
        WasteEntry(id="w7", dish_id="haehnchen-curry", date="2026-03-17", kg=6.2, reason=WasteReason.OVERPRODUCTION, timestamp="2026-03-17T14:45:00"),
        WasteEntry(id="w8", dish_id="salatteller", date="2026-03-17", kg=8.5, reason=WasteReason.SPOILED, timestamp="2026-03-17T15:00:00"),
        WasteEntry(id="w9", dish_id="gemuese-lasagne", date="2026-03-16", kg=2.3, reason=WasteReason.PLATE_WASTE, timestamp="2026-03-16T14:30:00"),
        WasteEntry(id="w10", dish_id="kartoffelsuppe", date="2026-03-16", kg=7.0, reason=WasteReason.OVERPRODUCTION, timestamp="2026-03-16T14:30:00"),
    ]


def _generate_weekly_summary() -> list[DailyWasteSummary]:
    return [
        DailyWasteSummary(date="2026-03-13", total_kg=23.5, cost_eur=82.25, co2_avoided_kg=35.25),
        DailyWasteSummary(date="2026-03-14", total_kg=18.2, cost_eur=63.70, co2_avoided_kg=27.30),
        DailyWasteSummary(date="2026-03-15", total_kg=31.0, cost_eur=108.50, co2_avoided_kg=46.50),
        DailyWasteSummary(date="2026-03-16", total_kg=15.8, cost_eur=55.30, co2_avoided_kg=23.70),
        DailyWasteSummary(date="2026-03-17", total_kg=27.3, cost_eur=95.55, co2_avoided_kg=40.95),
        DailyWasteSummary(date="2026-03-18", total_kg=18.2, cost_eur=63.70, co2_avoided_kg=27.30),
        DailyWasteSummary(date="2026-03-19", total_kg=0, cost_eur=0, co2_avoided_kg=0),
    ]


class SimulatedWasteService(WasteService):
    def __init__(self) -> None:
        self._entries: list[WasteEntry] = _generate_waste_entries()
        self._summary: list[DailyWasteSummary] = _generate_weekly_summary()

    def get_entries(self, date: str | None = None) -> list[WasteEntry]:
        if date:
            return [e for e in self._entries if e.date == date]
        return self._entries

    def add_entry(self, dish_id: str, kg: float, reason: WasteReason) -> WasteEntry:
        entry = WasteEntry(
            id=f"w-{uuid.uuid4().hex[:8]}",
            dish_id=dish_id,
            date=TODAY,
            kg=kg,
            reason=reason,
            timestamp=datetime.now().isoformat(),
        )
        self._entries.append(entry)
        return entry

    def remove_entry(self, entry_id: str) -> bool:
        for i, e in enumerate(self._entries):
            if e.id == entry_id:
                self._entries.pop(i)
                return True
        return False

    def get_weekly_summary(self) -> list[DailyWasteSummary]:
        return self._summary


# ──────────────────────────────────────────────
#  Impact Service
# ──────────────────────────────────────────────


class SimulatedImpactService(ImpactService):
    def get_current_impact(self) -> ImpactMetrics:
        return ImpactMetrics(
            period="March 2026",
            waste_avoided_kg=342,
            money_saved_eur=1197,
            co2_avoided_kg=513,
            meals_redirected=89,
            forecast_accuracy=84,
        )

    def get_weekly_impact(self) -> list[WeeklyImpact]:
        return [
            WeeklyImpact(week_label="W1 Mar", waste_avoided_kg=78, money_saved_eur=273, co2_avoided_kg=117),
            WeeklyImpact(week_label="W2 Mar", waste_avoided_kg=92, money_saved_eur=322, co2_avoided_kg=138),
            WeeklyImpact(week_label="W3 Mar", waste_avoided_kg=85, money_saved_eur=298, co2_avoided_kg=128),
            WeeklyImpact(week_label="W4 Feb", waste_avoided_kg=65, money_saved_eur=228, co2_avoided_kg=98),
            WeeklyImpact(week_label="W3 Feb", waste_avoided_kg=71, money_saved_eur=249, co2_avoided_kg=107),
            WeeklyImpact(week_label="W2 Feb", waste_avoided_kg=58, money_saved_eur=203, co2_avoided_kg=87),
            WeeklyImpact(week_label="W1 Feb", waste_avoided_kg=62, money_saved_eur=217, co2_avoided_kg=93),
            WeeklyImpact(week_label="W4 Jan", waste_avoided_kg=55, money_saved_eur=193, co2_avoided_kg=83),
        ]

    def get_redirect_items(self) -> list[RedirectItem]:
        return [
            RedirectItem(id="r1", dish_id="schweinebraten", quantity=15, time_remaining="1h 30m", status=RedirectStatus.AVAILABLE),
            RedirectItem(id="r2", dish_id="gemuese-lasagne", quantity=22, time_remaining="45m", status=RedirectStatus.CLAIMED, partner_org="Münchner Tafel"),
            RedirectItem(id="r3", dish_id="kartoffelsuppe", quantity=30, time_remaining="2h 15m", status=RedirectStatus.AVAILABLE),
            RedirectItem(id="r4", dish_id="salatteller", quantity=8, time_remaining="0m", status=RedirectStatus.EXPIRED),
        ]
