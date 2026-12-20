"""GaragePilot AI-powered business intelligence analyst."""

import os 
import json
import urllib.request
import sqlite3
from datetime import datetime, timezone
from ai.performance_db import save_performance
from ai.ollama_client import MODEL
from decimal import Decimal, ROUND_HALF_UP
from ai.fallback import build_fallback_report
from urllib.error import URLError
from ai.validator import validate_report
from ai.metrics import build_verified_metrics
from ai.ollama_client import ask_ai
from ai.report_schema import REPORT_SCHEMA

ANALYTICS_URL = os.getenv(
    "GARAGEPILOT_ANALYTICS_URL",
    "http://localhost:5000/api/analytics"
)


def fetch_analytics():
    """Retrieve analytics from the GaragePilot server."""

    with urllib.request.urlopen(
        ANALYTICS_URL, timeout=15
    ) as response:
        return json.load(response)


def validate_summary(summary):
    """Check the reported automation metrics."""

    automated = summary["automated_openings"]
    manual = summary["manual_openings"]
    total = summary["total_openings"]

    for value in (automated, manual, total):
        if type(value) is not int or value < 0:
            raise ValueError("Invalid opening count.")

    if automated + manual != total:
        raise ValueError("Opening counts do not reconcile.")

    if total == 0:
        if summary["automation_percentage"] is not None:
            raise ValueError("Expected an undefined automation rate.")
        return

    expected = (
        Decimal(automated) * 100 / Decimal(total)
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    reported = Decimal(str(summary["automation_percentage"]))

    if expected != reported:
        raise ValueError("Automation percentage mismatch.")


def generate_report(analytics, *, log_performance=False):
    """Generate a report grounded in selected SQL results."""

    summary = analytics["summary"][0]
    duplicates = analytics["duplicates"][0]

    validate_summary(summary)

    if summary["duplicate_arrivals"] != duplicates["duplicate_arrivals"]:
        raise ValueError("Duplicate counts do not match.")

    metrics = {
        "summary": summary,
        "duplicate_analysis": duplicates,
    }

    prompt = f"""
    Generate a concise business intelligence report for GaragePilot.

    Use only these SQL-generated metrics:

    {json.dumps(metrics, indent=2)}

    Metric definitions:
    - Automation adoption is automated successful openings
      divided by all successful openings.
    - Duplicate arrival rate is duplicate arrivals divided
      by total arrivals in the duplicate report.
    - Denied events are not necessarily system failures.
    - Duplicate arrivals are not necessarily malfunctions.
    - Automated openings are triggered by simulated arrivals.

    Rules:
    - Never invent statistics.
    - Do not assume this data represents a specific month.
    - Do not claim performance improved or declined.
    - Do not infer causation.
    - Do not assume customer or revenue information.
    - Acknowledge the small sample size.
    - Distinguish observations from recommendations.

       Return a JSON object matching the provided schema.

    executive_summary:
    Summarize the verified operational metrics.

    observations:
    Include only directly supported factual observations.

    recommendations:
    Suggest reasonable next steps without assuming
    existing problems or their causes.

    limitations:
    Identify missing information, sample size limitations,
    and conclusions that cannot be established.

    Additional rules:
    - Never classify denied events as failures or non-failures
      without supporting evidence.
    - Never describe metrics as high or low without benchmarks.
    - Never assume duplicate arrivals require reduction.
    - Never claim reliability or efficiency improvements
      without comparable historical evidence.
    - Preserve all supplied numerical values accurately.
    - Do not include Markdown or reasoning.
    - Keep the complete report under 250 words.
    """

    metrics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": MODEL,
        "fallback_used": False,
        "error_type": None,
    }

    try:
        response = ask_ai(
            prompt,
            schema=REPORT_SCHEMA,
            metrics=metrics,
        )

        report = json.loads(response)
        validate_report(report)

    except (URLError, TimeoutError, ValueError, KeyError) as error:

        print(f"AI service error: {error}")
        print("Switching to SQL fallback reporting.")

        metrics["fallback_used"] = True
        metrics["error_type"] = type(error).__name__

        report = build_fallback_report(
            summary,
            duplicates,
        )

    verified_metrics = build_verified_metrics(
        summary,
        duplicates,
    )

    report.update(verified_metrics)
    validate_report(report)

    print("Report structure validated successfully.")
    print("Numerical report sections generated from SQL metrics.")

    if log_performance:
        try:
            save_performance(metrics)
            print("Performance metrics saved to SQLite.")
        except sqlite3.Error as error:
            print(f"Performance logging unavailable: {error}")

    return report


def main():
    print("\nGARAGEPILOT AI ANALYST")
    print("=" * 50)

    print("\nConnecting to analytics server...")
    analytics = fetch_analytics()

    print("Analytics retrieved successfully.")

    print("\nValidating metrics and generating report...")
    report = generate_report(analytics, log_performance=True)

    print("\nAI-GENERATED REPORT")
    print("=" * 50)
    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()