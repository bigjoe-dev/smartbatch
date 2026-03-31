"""
ML routes — CSV upload, model training, prediction, status.
"""

from __future__ import annotations

import traceback

from fastapi import APIRouter, File, UploadFile, HTTPException
from pydantic import BaseModel

from backend.services.ml_service import (
    ingest_csv,
    train_model,
    predict,
    get_model_metrics,
    get_dataset_stats,
)
from backend.database import (
    get_state,
    get_training_data_count,
    has_trained_model,
)

router = APIRouter(prefix="/ml", tags=["ml"])


# ── Request / Response schemas ────────────────────


class TrainRequest(BaseModel):
    test_size: float = 0.2
    grid_search: bool = True


class PredictRequest(BaseModel):
    menu_item_name: str
    restaurant_type: str
    meal_type: str
    weather_condition: str
    has_promotion: int = 0
    special_event: int = 0
    typical_ingredient_cost: float = 0.0
    observed_market_price: float = 0.0
    actual_selling_price: float = 0.0


class PredictBatchRequest(BaseModel):
    items: list[PredictRequest]


# ── Endpoints ────────────────────────────────────


@router.get("/status")
def ml_status():
    """
    Return the overall ML pipeline status:
    - whether data has been uploaded
    - whether a model exists
    - latest metrics
    """
    data_count = get_training_data_count()
    model_exists = has_trained_model()
    setup_step = get_state("setup_step", "none")

    result: dict = {
        "setup_step": setup_step,
        "training_data_rows": data_count,
        "model_trained": model_exists,
        "metrics": None,
        "dataset_stats": None,
    }

    if model_exists:
        model_info = get_model_metrics()
        if model_info:
            result["metrics"] = model_info["metrics"]

    if data_count > 0:
        result["dataset_stats"] = get_dataset_stats()

    return result


@router.post("/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    """Upload a CSV file containing restaurant sales data."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(400, "Please upload a .csv file.")

    try:
        contents = await file.read()
        stats = ingest_csv(contents)
        return {"status": "ok", **stats}
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(500, f"Failed to process CSV: {exc}")


@router.post("/train")
def train(body: TrainRequest | None = None):
    """
    Train the XGBoost model on stored training data.
    This is synchronous — fine for small/medium datasets.
    """
    if body is None:
        body = TrainRequest()
    try:
        result = train_model(
            test_size=body.test_size,
            do_grid_search=body.grid_search,
        )
        return {"status": "ok", **result}
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(500, f"Training failed: {exc}")


@router.post("/predict")
def make_prediction(body: PredictBatchRequest):
    """Predict quantity_sold for one or more input records."""
    try:
        inputs = [item.model_dump() for item in body.items]
        results = predict(inputs)
        return {"status": "ok", "predictions": results}
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(500, f"Prediction failed: {exc}")


@router.get("/metrics")
def model_metrics():
    """Return stored model metrics and feature importance."""
    info = get_model_metrics()
    if info is None:
        raise HTTPException(404, "No trained model found.")
    return info
