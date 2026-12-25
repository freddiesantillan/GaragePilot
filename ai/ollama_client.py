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

    # Update model
    if model is not None:
        payload["model"] = model

    # Update system prompt
    if system_prompt is not None:
        payload["messages"][0]["content"] = system_prompt

    # Update context length
    if context_length is not None:
        payload["options"]["num_ctx"] = context_length

    # Update temperature
    if temperature is not None:
        payload["options"]["temperature"] = temperature

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)

        performance = extract_performance(result)
    
    if metrics is not None:
        metrics.update(performance)
        
    print("\nAI PERFORMANCE METRICS")
    print("=" * 50)
    print(json.dumps(performance, indent=4))

    return result["message"]["content"]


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