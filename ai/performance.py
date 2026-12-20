"""Performance monitoring for GaragePilot AI inference."""

from datetime import datetime, timezone


def extract_performance(result: dict) -> dict:
    """Extract performance metrics from an Ollama response."""

    output_tokens = result.get("eval_count")
    input_tokens = result.get("prompt_eval_count")

    generation_ns = result.get("eval_duration")
    total_ns = result.get("total_duration")
    load_ns = result.get("load_duration")

    tokens_per_second = None

    if generation_ns and output_tokens is not None:
        tokens_per_second = round(
            output_tokens / (generation_ns / 1_000_000_000),
            2,
        )

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model": result.get("model", "unknown"),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "tokens_per_second": tokens_per_second,
        "total_duration_seconds": (
            round(total_ns / 1_000_000_000, 3)
            if total_ns is not None
            else None
        ),
        "load_duration_seconds": (
            round(load_ns / 1_000_000_000, 3)
            if load_ns is not None
            else None
        ),
    }