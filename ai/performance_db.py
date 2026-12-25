"""Persistent storage for GaragePilot AI performance metrics."""

import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "performance.db"


def initialize_performance_db(db_path=DB_PATH):
    """Create the AI performance table if it does not exist."""

    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS ai_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    tokens_per_second REAL,
                    total_duration_seconds REAL,
                    load_duration_seconds REAL,
                    fallback_used INTEGER NOT NULL DEFAULT 0
                        CHECK (fallback_used IN (0, 1)),
                    error_type TEXT
                )
            """)


def save_performance(metrics, db_path=DB_PATH):
    """Save one AI performance record."""

    initialize_performance_db(db_path)

    with closing(sqlite3.connect(db_path)) as connection:
        with connection:
            connection.execute("""
                INSERT INTO ai_performance (
                    timestamp,
                    model,
                    input_tokens,
                    output_tokens,
                    tokens_per_second,
                    total_duration_seconds,
                    load_duration_seconds,
                    fallback_used,
                    error_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                metrics["timestamp"],
                metrics["model"],
                metrics.get("input_tokens"),
                metrics.get("output_tokens"),
                metrics.get("tokens_per_second"),
                metrics.get("total_duration_seconds"),
                metrics.get("load_duration_seconds"),
                int(metrics.get("fallback_used", False)),
                metrics.get("error_type"),
            ))


if __name__ == "__main__":
    initialize_performance_db()
    print("AI performance database initialized successfully.")