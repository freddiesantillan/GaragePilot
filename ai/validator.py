"""Validation layer for GaragePilot AI reports."""

from ai.report_schema import REPORT_SCHEMA


def validate_report(report: dict) -> bool:
    """Validate the structure of an AI-generated report."""

    if not isinstance(report, dict):
        raise ValueError("Report must be a JSON object.")

    required_fields = set(REPORT_SCHEMA["required"])

    if set(report) != required_fields:
        raise ValueError("Missing or unexpected report fields.")

    summary = report["executive_summary"]

    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("Invalid executive summary.")

    for field in ("observations", "recommendations", "limitations"):

        items = report[field]
        rules = REPORT_SCHEMA["properties"][field]

        if not isinstance(items, list):
            raise ValueError(f"{field} must be a list.")

        if not rules["minItems"] <= len(items) <= rules["maxItems"]:
            raise ValueError(f"Invalid number of items in {field}.")

        for item in items:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"Invalid content in {field}.")

    return True