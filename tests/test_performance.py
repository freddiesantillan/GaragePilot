"""Automated tests for AI performance monitoring."""

import sqlite3
import tempfile
import unittest

from contextlib import closing
from pathlib import Path

from ai.performance import extract_performance
from ai.performance_db import save_performance


class TestPerformanceMonitoring(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"

        self.metrics = {
            "timestamp": "2026-12-19T12:00:00+00:00",
            "model": "qwen3:4b",
            "input_tokens": 500,
            "output_tokens": 200,
            "tokens_per_second": 50.0,
            "total_duration_seconds": 5.0,
            "load_duration_seconds": 1.0,
            "fallback_used": False,
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_token_speed_calculation(self):
        result = extract_performance({
            "model": "qwen3:4b",
            "eval_count": 200,
            "eval_duration": 4_000_000_000,
        })

        self.assertEqual(result["tokens_per_second"], 50.0)

    def test_zero_generation_duration(self):
        result = extract_performance({
            "eval_count": 200,
            "eval_duration": 0,
        })

        self.assertIsNone(result["tokens_per_second"])

    def test_database_storage(self):
        save_performance(self.metrics, self.db_path)

        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("""
                SELECT model, output_tokens, fallback_used
                FROM ai_performance
            """).fetchone()

        self.assertEqual(row, ("qwen3:4b", 200, 0))

    def test_fallback_storage(self):
        self.metrics["fallback_used"] = True
        self.metrics["error_type"] = "TimeoutError"

        save_performance(self.metrics, self.db_path)

        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("""
                SELECT fallback_used, error_type
                FROM ai_performance
            """).fetchone()

        self.assertEqual(row, (1, "TimeoutError"))

    def test_sql_performance_summary(self):
        save_performance(self.metrics, self.db_path)

        fallback = {
            "timestamp": "2026-12-19T13:00:00+00:00",
            "model": "qwen3:4b",
            "fallback_used": True,
            "error_type": "TimeoutError",
        }

        save_performance(fallback, self.db_path)

        query_path = (
            Path(__file__).resolve().parents[1]
            / "ai"
            / "sql"
            / "performance_summary.sql"
        )

        with closing(sqlite3.connect(self.db_path)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(query_path.read_text()).fetchone()

        self.assertEqual(row["total_requests"], 2)
        self.assertEqual(row["successful_reports"], 1)
        self.assertEqual(row["fallback_requests"], 1)
        self.assertEqual(row["fallback_percentage"], 50.0)
        self.assertEqual(row["avg_tokens_per_second"], 50.0)