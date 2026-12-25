"""Fallback reporting when AI services are unavailable."""
from ai.metrics import build_verified_metrics


def build_fallback_report(summary, duplicates):
    """Generate a report without relying on Ollama."""

    report = build_verified_metrics(
        summary,
        duplicates,
    )

    report["recommendations"] = [
        "Review the available SQL-generated metrics.",
        "Retry AI analysis when the service is available.",
    ]

    report["limitations"] = [
        "AI-generated insights are currently unavailable.",
        "This report contains SQL-derived observations only.",
    ]

    return report