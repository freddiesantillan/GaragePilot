"""Deterministic reporting of GaragePilot SQL metrics."""


def build_verified_metrics(
    summary: dict,
    duplicates: dict,
) -> dict:
    total_events = summary["total_events"]
    total_openings = summary["total_openings"]
    automated = summary["automated_openings"]
    manual = summary["manual_openings"]
    denied = summary["denied_events"]
    automation_rate = summary["automation_percentage"]

    duplicate_count = duplicates["duplicate_arrivals"]
    arrivals = duplicates["total_arrivals"]
    duplicate_rate = duplicates["duplicate_rate_pct"]

    automation_text = (
        f"{automation_rate:.2f}%"
        if automation_rate is not None
        else "Unavailable"
    )

    duplicate_text = (
        f"{duplicate_rate:.2f}%"
        if duplicate_rate is not None
        else "Unavailable"
    )

    return {
        "executive_summary": (
            f"GaragePilot recorded {total_events} events and "
            f"{total_openings} successful openings. "
            f"Automation adoption: {automation_text}. "
            f"Duplicate arrival rate: {duplicate_text}."
        ),
        "observations": [
            (
                f"Automated openings: {automated} out of "
                f"{total_openings} ({automation_text})."
            ),
            f"Manual openings: {manual}.",
            (
                f"Duplicate arrivals: {duplicate_count} out"
                f" {arrivals} ({duplicate_text})."
            ),
            f"Denied events: {denied}.",
        ],
    }