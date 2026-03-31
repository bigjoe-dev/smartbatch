"""
Admin routes — demo reset, system status.
"""

from __future__ import annotations

from fastapi import APIRouter

from backend.database import (
    reset_database,
    get_training_data_count,
    has_trained_model,
    get_state,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/reset")
def reset_demo():
    """Reset the entire demo — drops all data, models, and state."""
    reset_database()
    return {
        "status": "ok",
        "message": "All data has been reset. Please upload new data to start again.",
    }


@router.get("/info")
def system_info():
    """Return system / database info for the admin panel."""
    return {
        "training_data_rows": get_training_data_count(),
        "model_trained": has_trained_model(),
        "setup_step": get_state("setup_step", "none"),
        "model_metrics": get_state("model_metrics", None),
    }
