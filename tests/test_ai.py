"""Automated tests for GaragePilot AI reporting."""

import unittest
from unittest.mock import patch
from urllib.error import URLError
from ai.analyst import generate_report
from ai.analyst import validate_summary
from ai.metrics import build_verified_metrics
from ai.validator import validate_report


class TestAIReporting(unittest.TestCase):

    def setUp(self):
        self.summary = {
            "total_events": 32,
            "total_openings": 11,
            "automated_openings": 4,
            "manual_openings": 7,
            "automation_percentage": 36.36,
            "denied_events": 1,
            "duplicate_arrivals": 5,
        }

        self.duplicates = {
            "duplicate_arrivals": 5,
            "total_arrivals": 9,
            "duplicate_rate_pct": 55.56,
        }

    def test_valid_summary(self):
        validate_summary(self.summary)

    def test_incorrect_percentage(self):
        self.summary["automation_percentage"] = 99.99

        with self.assertRaises(ValueError):
            validate_summary(self.summary)

    def test_incorrect_opening_count(self):
        self.summary["total_openings"] = 500

        with self.assertRaises(ValueError):
            validate_summary(self.summary)

    def test_negative_openings(self):
        self.summary["automated_openings"] = -4

        with self.assertRaises(ValueError):
            validate_summary(self.summary)

    def test_verified_metrics(self):
        result = build_verified_metrics(
            self.summary,
            self.duplicates,
        )

        self.assertEqual(
            result["observations"][0],
            "Automated openings: 4 out of 11 (36.36%).",
        )

    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            validate_report({})

    def test_valid_report(self):
        report = {
            "executive_summary": "Operational summary.",
            "observations": ["Manual openings recorded."],
            "recommendations": ["Review event patterns."],
            "limitations": ["Limited sample size."],
        }

        self.assertTrue(validate_report(report))

    def test_ai_service_outage(self):
        analytics = {
            "summary": [self.summary],
            "duplicates": [self.duplicates],
        }

        with patch(
            "ai.analyst.ask_ai",
            side_effect=URLError("Service unavailable"),
        ):
            report = generate_report(analytics)

        self.assertIn(
            "AI-generated insights are currently unavailable.",
            report["limitations"],
        )

        self.assertIn(
            "36.36%",
            report["executive_summary"],
        )

    def test_ai_timeout(self):
        analytics = {
            "summary": [self.summary],
            "duplicates": [self.duplicates],
        }

        with patch(
            "ai.analyst.ask_ai",
            side_effect=TimeoutError("Request timed out"),
        ):
            report = generate_report(analytics)

        self.assertIn(
            "AI-generated insights are currently unavailable.",
            report["limitations"],
        )

    def test_invalid_ai_json(self):
        analytics = {
            "summary": [self.summary],
            "duplicates": [self.duplicates],
        }

        with patch(
            "ai.analyst.ask_ai",
            return_value="Invalid JSON response",
        ):
            report = generate_report(analytics)

        self.assertIn(
            "AI-generated insights are currently unavailable.",
            report["limitations"],
        )
if __name__ == "__main__":
    unittest.main()