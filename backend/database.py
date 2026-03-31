"""
SQLite database setup and management for SmartBatch.
Stores uploaded training data, trained model state, and application state.
"""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(
    os.environ.get("SMARTBATCH_DB_PATH", str(Path(__file__).parent / "smartbatch.db"))
)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS app_state (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS training_data (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            date                  TEXT,
            restaurant_id         INTEGER,
            restaurant_type       TEXT,
            menu_item_name        TEXT,
            meal_type             TEXT,
            key_ingredients_tags  TEXT,
            typical_ingredient_cost REAL,
            observed_market_price REAL,
            actual_selling_price  REAL,
            quantity_sold         INTEGER,
            has_promotion         INTEGER,
            special_event         INTEGER,
            weather_condition     TEXT
        );

        CREATE TABLE IF NOT EXISTS model_artifacts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at  TEXT NOT NULL DEFAULT (datetime('now')),
            model_blob  BLOB NOT NULL,
            preprocessor_blob BLOB NOT NULL,
            metrics     TEXT NOT NULL,
            feature_importance TEXT,
            config      TEXT
        );

        CREATE TABLE IF NOT EXISTS predictions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at      TEXT NOT NULL DEFAULT (datetime('now')),
            menu_item_name  TEXT NOT NULL,
            restaurant_type TEXT,
            meal_type       TEXT,
            weather_condition TEXT,
            has_promotion   INTEGER DEFAULT 0,
            special_event   INTEGER DEFAULT 0,
            typical_ingredient_cost REAL,
            observed_market_price   REAL,
            actual_selling_price    REAL,
            predicted_quantity      REAL,
            confidence              REAL
        );
    """)
    conn.commit()
    conn.close()


def get_state(key: str, default: Any = None) -> Any:
    conn = get_connection()
    row = conn.execute(
        "SELECT value FROM app_state WHERE key = ?", (key,)
    ).fetchone()
    conn.close()
    if row is None:
        return default
    try:
        return json.loads(row["value"])
    except (json.JSONDecodeError, TypeError):
        return row["value"]


def set_state(key: str, value: Any) -> None:
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO app_state (key, value) VALUES (?, ?)",
        (key, json.dumps(value)),
    )
    conn.commit()
    conn.close()


def reset_database() -> None:
    """Drop all data and recreate tables."""
    conn = get_connection()
    conn.executescript("""
        DROP TABLE IF EXISTS training_data;
        DROP TABLE IF EXISTS model_artifacts;
        DROP TABLE IF EXISTS predictions;
        DROP TABLE IF EXISTS app_state;
    """)
    conn.commit()
    conn.close()
    init_db()


def get_training_data_count() -> int:
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) as cnt FROM training_data").fetchone()
    conn.close()
    return row["cnt"]


def has_trained_model() -> bool:
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM model_artifacts"
    ).fetchone()
    conn.close()
    return row["cnt"] > 0
