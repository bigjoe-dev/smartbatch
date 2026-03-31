"""
ML service: XGBoost-based demand prediction.

Mirrors the notebook workflow:
- Load CSV data into SQLite
- Preprocess with OneHotEncoder
- Train XGBoost Regressor with GridSearchCV
- Serialize model + preprocessor to DB
- Predict on demand
"""

from __future__ import annotations

import io
import pickle
import json
import sqlite3
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from xgboost import XGBRegressor

from backend.database import get_connection, set_state, get_state

# ── Feature config (matches the notebook) ────────

TARGET = "quantity_sold"

NUMERIC_FEATURES = [
    "typical_ingredient_cost",
    "observed_market_price",
    "actual_selling_price",
]

CATEGORICAL_FEATURES = [
    "menu_item_name",
    "restaurant_type",
    "meal_type",
    "weather_condition",
    "has_promotion",
    "special_event",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


# ── CSV ingestion ────────────────────────────────

def ingest_csv(csv_bytes: bytes) -> dict:
    """
    Parse CSV, validate columns, store rows in SQLite.
    Returns summary stats.
    """
    df = pd.read_csv(io.BytesIO(csv_bytes))

    # Normalize column names
    df.columns = [c.strip() for c in df.columns]

    # Validate required columns
    required = set(ALL_FEATURES + [TARGET, "date", "restaurant_id"])
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"CSV is missing required columns: {', '.join(sorted(missing))}"
        )

    # Convert boolean-like columns
    for col in ["has_promotion", "special_event"]:
        if df[col].dtype == object:
            df[col] = df[col].map(
                {"TRUE": 1, "FALSE": 0, "True": 1, "False": 0}
            ).fillna(0).astype(int)
        else:
            df[col] = df[col].astype(int)

    conn = get_connection()
    # Clear old data
    conn.execute("DELETE FROM training_data")

    # Insert rows
    df_db = df[[
        "date", "restaurant_id", "restaurant_type",
        "menu_item_name", "meal_type", "key_ingredients_tags",
        "typical_ingredient_cost", "observed_market_price",
        "actual_selling_price", "quantity_sold",
        "has_promotion", "special_event", "weather_condition",
    ]]

    df_db.to_sql("training_data", conn, if_exists="append", index=False)
    conn.commit()

    # Save dataset metadata
    menu_items = sorted(df["menu_item_name"].unique().tolist())
    restaurant_types = sorted(df["restaurant_type"].unique().tolist())
    meal_types = sorted(df["meal_type"].unique().tolist())
    weather_conditions = sorted(df["weather_condition"].unique().tolist())

    set_state("dataset_menu_items", menu_items)
    set_state("dataset_restaurant_types", restaurant_types)
    set_state("dataset_meal_types", meal_types)
    set_state("dataset_weather_conditions", weather_conditions)
    set_state("dataset_rows", len(df))
    set_state("setup_step", "data_uploaded")

    conn.close()

    return {
        "rows": len(df),
        "menu_items": menu_items,
        "restaurant_types": restaurant_types,
        "meal_types": meal_types,
        "weather_conditions": weather_conditions,
        "columns": list(df.columns),
    }


# ── Training ─────────────────────────────────────

def _load_training_df() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM training_data", conn)
    conn.close()
    return df


def train_model(
    test_size: float = 0.2,
    do_grid_search: bool = True,
) -> dict:
    """
    Train XGBoost model (mirrors notebook workflow).
    Stores model artifacts in SQLite. Returns metrics.
    """
    df = _load_training_df()
    if len(df) == 0:
        raise ValueError("No training data. Upload a CSV first.")

    X = df[ALL_FEATURES].copy()
    y = df[TARGET].copy()

    # Build preprocessor
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    X_processed = preprocessor.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(
        X_processed, y, test_size=test_size, random_state=42
    )

    if do_grid_search:
        param_grid = {
            "n_estimators": [200, 300],
            "learning_rate": [0.1, 0.2],
            "max_depth": [3, 5],
        }
        grid = GridSearchCV(
            XGBRegressor(
                objective="reg:squarederror", random_state=42
            ),
            param_grid,
            cv=3,
            scoring="neg_mean_squared_error",
            n_jobs=-1,
        )
        grid.fit(X_train, y_train)
        model = grid.best_estimator_
        best_params = grid.best_params_
    else:
        model = XGBRegressor(
            objective="reg:squarederror",
            n_estimators=200,
            learning_rate=0.1,
            max_depth=5,
            random_state=42,
        )
        model.fit(X_train, y_train)
        best_params = {
            "n_estimators": 200,
            "learning_rate": 0.1,
            "max_depth": 5,
        }

    # Evaluate
    y_pred = model.predict(X_test)
    metrics = {
        "mae": round(float(mean_absolute_error(y_test, y_pred)), 4),
        "rmse": round(
            float(mean_squared_error(y_test, y_pred) ** 0.5), 4
        ),
        "r2": round(float(r2_score(y_test, y_pred)), 4),
        "train_samples": int(X_train.shape[0]),
        "test_samples": int(X_test.shape[0]),
        "best_params": best_params,
    }

    # Feature importance
    ohe_names = (
        preprocessor.named_transformers_["cat"]
        .get_feature_names_out(CATEGORICAL_FEATURES)
    )
    all_names = NUMERIC_FEATURES + list(ohe_names)
    importance = sorted(
        [
            {"feature": name, "importance": round(float(imp), 6)}
            for name, imp in zip(all_names, model.feature_importances_)
        ],
        key=lambda x: x["importance"],
        reverse=True,
    )

    # Serialize and store
    model_blob = pickle.dumps(model)
    preprocessor_blob = pickle.dumps(preprocessor)

    conn = get_connection()
    conn.execute("DELETE FROM model_artifacts")  # keep only latest
    conn.execute(
        """INSERT INTO model_artifacts
           (model_blob, preprocessor_blob, metrics,
            feature_importance, config)
           VALUES (?, ?, ?, ?, ?)""",
        (
            model_blob,
            preprocessor_blob,
            json.dumps(metrics),
            json.dumps(importance[:30]),
            json.dumps({"features": ALL_FEATURES}),
        ),
    )
    conn.commit()
    conn.close()

    set_state("setup_step", "model_trained")
    set_state("model_metrics", metrics)

    return {
        "metrics": metrics,
        "feature_importance": importance[:20],
    }


# ── Prediction ───────────────────────────────────

def _load_model_and_preprocessor():
    conn = get_connection()
    row = conn.execute(
        "SELECT model_blob, preprocessor_blob FROM model_artifacts "
        "ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if row is None:
        raise ValueError("No trained model found. Train a model first.")
    model = pickle.loads(row["model_blob"])
    preprocessor = pickle.loads(row["preprocessor_blob"])
    return model, preprocessor


def predict(inputs: list[dict]) -> list[dict]:
    """
    Predict quantity_sold for one or more input records.
    Each dict should have the feature columns.
    """
    model, preprocessor = _load_model_and_preprocessor()
    df = pd.DataFrame(inputs)

    # Ensure boolean columns are int
    for col in ["has_promotion", "special_event"]:
        if col in df.columns:
            df[col] = df[col].astype(int)

    X = preprocessor.transform(df[ALL_FEATURES])
    preds = model.predict(X)

    results = []
    for i, pred in enumerate(preds):
        results.append({
            **inputs[i],
            "predicted_quantity": round(float(max(0, pred)), 1),
        })

    # Store predictions
    conn = get_connection()
    for r in results:
        conn.execute(
            """INSERT INTO predictions
               (menu_item_name, restaurant_type, meal_type,
                weather_condition, has_promotion, special_event,
                typical_ingredient_cost, observed_market_price,
                actual_selling_price, predicted_quantity)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                r.get("menu_item_name"),
                r.get("restaurant_type"),
                r.get("meal_type"),
                r.get("weather_condition"),
                int(r.get("has_promotion", 0)),
                int(r.get("special_event", 0)),
                r.get("typical_ingredient_cost"),
                r.get("observed_market_price"),
                r.get("actual_selling_price"),
                r["predicted_quantity"],
            ),
        )
    conn.commit()
    conn.close()

    return results


def get_model_metrics() -> dict | None:
    """Return stored model metrics or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT metrics, feature_importance FROM model_artifacts "
        "ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return {
        "metrics": json.loads(row["metrics"]),
        "feature_importance": json.loads(
            row["feature_importance"] or "[]"
        ),
    }


def get_dataset_stats() -> dict | None:
    """Return basic stats about the training dataset."""
    conn = get_connection()
    count = conn.execute(
        "SELECT COUNT(*) as cnt FROM training_data"
    ).fetchone()["cnt"]
    if count == 0:
        conn.close()
        return None

    items = conn.execute(
        "SELECT DISTINCT menu_item_name FROM training_data "
        "ORDER BY menu_item_name"
    ).fetchall()
    types = conn.execute(
        "SELECT DISTINCT restaurant_type FROM training_data "
        "ORDER BY restaurant_type"
    ).fetchall()

    conn.close()
    return {
        "rows": count,
        "menu_items": [r["menu_item_name"] for r in items],
        "restaurant_types": [r["restaurant_type"] for r in types],
    }


def has_trained_model() -> bool:
    """Return True if a trained model exists in the database."""
    return get_state("setup_step") == "model_trained"
