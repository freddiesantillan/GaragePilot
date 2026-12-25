
"""GaragePilot local AI client."""

import json
import urllib.request

from ai.performance import extract_performance

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:4b"


def ask_ai(
    prompt: str,
    schema: dict | None = None,
    metrics: dict | None = None,
    *,
    model: str | None = None,
    system_prompt: str | None = None,
    context_length: int | None = None,
    temperature: float | None = None,
    max_output_tokens: int | None = None,
) -> str:
    """Send a prompt to our local AI model."""

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are GaragePilot's business intelligence analyst. "
                    "Use only the information provided. "
                    "Never invent statistics or operational data. "
                    "Clearly identify missing information."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0,
            "num_ctx": 4096,
        },
    }

    if schema is not None:
        payload["format"] = schema

    if model is not None:
        payload["model"] = model

    if system_prompt is not None:
        payload["messages"][0]["content"] = system_prompt

    if context_length is not None:
        payload["options"]["num_ctx"] = context_length

    if temperature is not None:
        payload["options"]["temperature"] = temperature

    if max_output_tokens is not None:
        if (
            type(max_output_tokens) is not int
            or max_output_tokens < 1
        ):
            raise ValueError(
                "max_output_tokens must be a positive integer."
            )

        payload["options"]["num_predict"] = max_output_tokens

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)

    performance = extract_performance(result)

    message = result.get("message")
    content = (
        message.get("content")
        if isinstance(message, dict)
        else None
    )

    done = result.get("done") is True
    stop_reason = result.get("done_reason")

    has_content = (
        isinstance(content, str)
        and bool(content.strip())
    )

    performance.update({
        "generation_done": done,
        "stop_reason": stop_reason,
        "output_token_limit": max_output_tokens,
        "context_length": payload["options"]["num_ctx"],
        "output_limit_reached": stop_reason == "length",
        "has_content": has_content,
        "generation_complete": (
            done
            and stop_reason == "stop"
            and has_content
        ),
    })

    if metrics is not None:
        metrics.update(performance)

    print("\nAI PERFORMANCE METRICS")
    print("=" * 50)
    print(json.dumps(performance, indent=4))

    if not isinstance(content, str):
        raise ValueError("Ollama returned invalid message content.")

    return content


if __name__ == "__main__":
    print("\nGaragePilot AI Analyst")
    print("-" * 40)

    answer = ask_ai(
        "We recorded 1,200 arrivals and 960 successful automatic "
        "openings this month. Last month's automation rate was 72%. "
        "Calculate the current automation rate and improvement. "
        "Can we conclude that reliability improved?"
    )

    print(answer)
