
"""Tests for agent memory retrieval and integration."""

import json
import pytest

from agents.memory import AgentMemory
from agents.retrieval import MemoryRetriever
from agents.developer import DeveloperAgent
from agents.workspace import Workspace
from agents.task import Task, TaskResult


@pytest.fixture
def memory(tmp_path):
    return AgentMemory(tmp_path / "retrieval.db")


def save_record(memory, instruction, output,
                status="completed"):
    task = Task(instruction=instruction)

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status=status,
        output=output,
    )

    memory.save(task, result)
    return task.task_id


def test_relevant_retrieval(memory):
    task_id = save_record(
        memory,
        "Review metrics reliability",
        "Input validation is recommended.",
    )

    results = MemoryRetriever(memory).search(
        "metrics reliability validation"
    )

    assert len(results) == 1
    assert results[0]["task_id"] == task_id
    assert results[0]["score"] == 1.0


def test_unrelated_query(memory):
    save_record(memory, "Review metrics", "Validation")

    assert MemoryRetriever(memory).search(
        "pineapple helicopter volcano"
    ) == []


def test_empty_query(memory):
    assert MemoryRetriever(memory).search("") == []


def test_stop_words(memory):
    assert MemoryRetriever(memory).search(
        "the and for"
    ) == []


def test_failed_tasks_excluded(memory):
    save_record(
        memory,
        "Review metrics",
        "Validation failed",
        status="failed",
    )

    assert MemoryRetriever(memory).search(
        "metrics"
    ) == []


def test_relevance_ranking(memory):
    save_record(memory, "Review metrics", "Report")

    best_id = save_record(
        memory,
        "Review metrics reliability",
        "Validation",
    )

    results = MemoryRetriever(memory).search(
        "metrics reliability validation"
    )

    assert results[0]["task_id"] == best_id
    assert results[0]["score"] > results[1]["score"]


def test_search_limit(memory):
    for index in range(4):
        save_record(
            memory,
            f"Metrics review {index}",
            "Validation",
        )

    results = MemoryRetriever(memory).search(
        "metrics",
        limit=2,
    )

    assert len(results) == 2


def test_invalid_search_limit(memory):
    with pytest.raises(ValueError):
        MemoryRetriever(memory).search(
            "metrics", limit=0
        )

    with pytest.raises(ValueError):
        MemoryRetriever(memory).search(
            "metrics", limit=11
        )


def test_agent_receives_memory(
    memory, tmp_path, monkeypatch
):
    previous_id = save_record(
        memory,
        "Review metrics",
        "Validate inputs.",
    )

    source = tmp_path / "metrics.py"
    source.write_text(
        "def calculate():\n    return 10\n",
        encoding="utf-8",
    )

    def fake_ai(prompt, **kwargs):
        context = json.loads(prompt)

        assert "metrics.py" in context["source_files"]
        assert len(context["historical_memory"]) == 1

        recalled = context["historical_memory"][0]

        assert recalled["task_id"] == previous_id
        assert "Validate inputs." in recalled["output_excerpt"]

        return "Memory-aware review completed."

    monkeypatch.setattr(
        "agents.developer.ask_ai",
        fake_ai,
    )

    agent = DeveloperAgent(
        Workspace(tmp_path),
        retriever=MemoryRetriever(memory),
    )

    result = agent.run(Task(
        instruction="Review metrics",
        files=("metrics.py",),
    ))

    assert result.status == "completed"
    assert result.performance["memory_matches"] == 1
    assert result.performance["memory_task_ids"] == [
        previous_id
    ]


def test_agent_without_matching_memory(
    memory, tmp_path, monkeypatch
):
    save_record(
        memory,
        "Review metrics",
        "Validation",
    )

    def fake_ai(prompt, **kwargs):
        context = json.loads(prompt)

        assert "historical_memory" not in context

        return "Independent response."

    monkeypatch.setattr(
        "agents.developer.ask_ai",
        fake_ai,
    )

    agent = DeveloperAgent(
        Workspace(tmp_path),
        retriever=MemoryRetriever(memory),
    )

    result = agent.run(Task(
        instruction="Pineapple helicopter volcano"
    ))

    assert result.status == "completed"
    assert result.performance["memory_matches"] == 0
