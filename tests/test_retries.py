
"""Tests for controlled developer agent retries."""

import pytest

from agents.developer import DeveloperAgent
from agents.workspace import Workspace
from agents.task import Task


@pytest.fixture
def agent(tmp_path):
    return DeveloperAgent(Workspace(tmp_path))


def complete_metrics():
    return {
        "generation_done": True,
        "stop_reason": "stop",
        "output_limit_reached": False,
        "input_tokens": 100,
        "output_tokens": 50,
        "total_duration_seconds": 2.5,
    }


def truncated_metrics():
    metrics = complete_metrics()

    metrics.update({
        "stop_reason": "length",
        "output_limit_reached": True,
    })

    return metrics


def test_success_without_retry(agent, monkeypatch):
    def fake_ai(prompt, **kwargs):
        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["attempt_count"] == 1
    assert result.performance["retry_count"] == 0


def test_recover_from_truncation(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(kwargs["system_prompt"])

        if len(calls) == 1:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.output == "Complete response."
    assert result.performance["attempt_count"] == 2
    assert result.performance["retry_count"] == 1
    assert "Use fewer words" in calls[1]


def test_retry_limit_enforced(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)
        kwargs["metrics"].update(truncated_metrics())
        return "Incomplete response"

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "failed"
    assert len(calls) == 3
    assert result.performance["attempt_count"] == 3
    assert result.performance["retry_count"] == 2
    assert result.performance["failure_reason"] == (
        "retry_limit_reached"
    )


def test_recover_on_final_attempt(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)

        if len(calls) < 3:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["attempt_count"] == 3
    assert result.performance["retry_count"] == 2


def test_recover_from_empty_response(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(kwargs["system_prompt"])
        kwargs["metrics"].update(complete_metrics())

        if len(calls) == 1:
            return ""

        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["retry_count"] == 1
    assert "non-empty final answer" in calls[1]


def test_recover_from_unfinished_code(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(kwargs["system_prompt"])
        kwargs["metrics"].update(complete_metrics())

        if len(calls) == 1:
            return "```python\nprint('Hello')"

        return "```python\nprint('Hello')\n```"

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["retry_count"] == 1
    assert "Close every Markdown code block" in calls[1]


def test_recover_from_reasoning_tags(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(kwargs["system_prompt"])
        kwargs["metrics"].update(complete_metrics())

        if len(calls) == 1:
            return "<think>Reasoning</think>Answer"

        return "Final answer."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["retry_count"] == 1
    assert "without reasoning tags" in calls[1]


def test_missing_metadata_not_retried(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)
        return "Response without metadata."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "failed"
    assert len(calls) == 1
    assert result.performance["retry_count"] == 0
    assert result.performance["failure_reason"] == (
        "non_retryable_response"
    )


def test_connection_failure_not_retried(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)
        raise ConnectionError("Ollama unavailable")

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "failed"
    assert len(calls) == 1
    assert result.performance["retry_count"] == 0
    assert "Ollama unavailable" in result.error


def test_permission_failure_never_calls_ai(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)
        raise AssertionError("AI should not be called.")

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(
        instruction="Read restricted file.",
        files=(".env",),
    ))

    assert result.status == "failed"
    assert calls == []
    assert result.performance["attempt_count"] == 0


def test_context_failure_never_calls_ai(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)
        raise AssertionError("AI should not be called.")

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="x" * 9000))

    assert result.status == "failed"
    assert calls == []
    assert result.performance["attempt_count"] == 0


def test_cumulative_performance(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)

        if len(calls) == 1:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    performance = result.performance

    assert result.status == "completed"
    assert performance["total_input_tokens"] == 200
    assert performance["total_output_tokens"] == 100
    assert performance["cumulative_inference_seconds"] == 5.0
    assert len(performance["attempt_history"]) == 2
    assert performance["agent_duration_seconds"] >= 0


def test_attempt_history_records_failures(agent, monkeypatch):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)

        if len(calls) == 1:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    history = result.performance["attempt_history"]

    assert history[0]["attempt"] == 1
    assert history[0]["response_valid"] is False
    assert history[0]["validation_errors"]
    assert history[0]["retry_instruction"] == ""

    assert history[1]["attempt"] == 2
    assert history[1]["response_valid"] is True
    assert history[1]["validation_errors"] == []
    assert history[1]["retry_instruction"]


def test_retry_preserves_original_assignment(agent, monkeypatch):
    prompts = []

    def fake_ai(prompt, **kwargs):
        prompts.append(prompt)

        if len(prompts) == 1:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert len(prompts) == 2
    assert prompts[0] == prompts[1]


def test_recovered_response_remains_unverified(
    agent, monkeypatch
):
    calls = []

    def fake_ai(prompt, **kwargs):
        calls.append(prompt)

        if len(calls) == 1:
            kwargs["metrics"].update(truncated_metrics())
            return "Incomplete response"

        kwargs["metrics"].update(complete_metrics())
        return "Complete response."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "completed"
    assert result.performance["response_valid"] is True
    assert result.performance["verification_status"] == (
        "unverified"
    )
