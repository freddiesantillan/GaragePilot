"""GaragePilot AI-powered business intelligence analyst."""

import os 
import json
import urllib.request
from decimal import Decimal, ROUND_HALF_UP

from ai.ollama_client import ask_ai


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


def generate_report(analytics):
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

    Structure your response using these sections:

    1. Executive Summary
    2. Key Performance Indicators
    3. Operational Observations
    4. Recommendations
    5. Data Limitations

    Keep the report under 250 words.
    """

    return ask_ai(prompt)


def main():
    print("\nGARAGEPILOT AI ANALYST")
    print("=" * 50)

    print("\nConnecting to analytics server...")
    analytics = fetch_analytics()

    print("Analytics retrieved successfully.")

    print("\nValidating metrics and generating report...")
    report = generate_report(analytics)

    print("\nAI-GENERATED REPORT")
    print("=" * 50)
    print(report)


if __name__ == "__main__":
    main()