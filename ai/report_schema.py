"""Structured output schema for GaragePilot AI reports."""

REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "executive_summary": {
            "type": "string",
            "minLength": 1,
        },
        "observations": {
            "type": "array",
            "items": {"type": "string", "minLength": 1},
            "minItems": 1,
            "maxItems": 5,
        },
        "recommendations": {
            "type": "array",
            "items": {"type": "string", "minLength": 1},
            "minItems": 1,
            "maxItems": 3,
        },
        "limitations": {
            "type": "array",
            "items": {"type": "string", "minLength": 1},
            "minItems": 1,
            "maxItems": 5,
        },
    },
    "required": [
        "executive_summary",
        "observations",
        "recommendations",
        "limitations",
    ],
    "additionalProperties": False,
}