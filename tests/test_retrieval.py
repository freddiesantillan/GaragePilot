
"""Tests for verified agent memory retrieval and integration."""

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


def save_record(
    memory,
    instruction,
    output,
    status="completed",
    verified=True,
):
    task = Task(instruction=instruction)

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status=status,
        output=output,
        performance={
            "response_valid": status == "completed",
        },
    )

    memory.save(task, result)

    if verified and status == "completed":
        memory.review_task(
            task.task_id,
            approved=True,
            evidence="Simulated verified test fixture.",
            reviewer="test-reviewer",
        )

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
    assert results[0]["verification_status"] == "verified"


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
        verified=False,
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

        kwargs["metrics"].update({
            "generation_done": True,
            "stop_reason": "stop",
            "output_limit_reached": False,
        })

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
    assert result.performance["response_valid"] is True
    assert result.performance["verification_status"] == "unverified"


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

        kwargs["metrics"].update({
            "generation_done": True,
            "stop_reason": "stop",
            "output_limit_reached": False,
        })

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
    assert result.performance["memory_task_ids"] == []
    assert result.performance["response_valid"] is True
    assert result.performance["verification_status"] == "unverified"


def test_unverified_tasks_excluded(memory):
    save_record(
        memory,
        "Review metrics",
        "Unverified technical claim.",
        verified=False,
    )

    assert MemoryRetriever(memory).search(
        "metrics"
    ) == []


def test_rejected_tasks_excluded(memory):
    task_id = save_record(
        memory,
        "Review metrics",
        "Incorrect technical claim.",
    )

    memory.review_task(
        task_id,
        approved=False,
        evidence="Simulated contradiction.",
        reviewer="test-reviewer",
    )

    assert MemoryRetriever(memory).search(
        "metrics"
    ) == []


def test_only_verified_matches_returned(memory):
    verified_id = save_record(
        memory,
        "Review metrics",
        "Verified finding.",
    )

    save_record(
        memory,
        "Review metrics reliability validation",
        "Unverified finding.",
        verified=False,
    )

    results = MemoryRetriever(memory).search(
        "metrics reliability validation"
    )

    assert len(results) == 1
    assert results[0]["task_id"] == verified_id


def test_retrieval_includes_review_metadata(memory):
    task_id = save_record(
        memory,
        "Review metrics",
        "Verified finding.",
    )

    result = MemoryRetriever(memory).search(
        "metrics"
    )[0]

    assert result["task_id"] == task_id
    assert result["verification_status"] == "verified"
    assert result["verified_by"] == "test-reviewer"
    assert result["verification_evidence"]
    assert result["verified_at"]


def test_agent_does_not_receive_unverified_memory(
    memory, tmp_path, monkeypatch
):
    save_record(
        memory,
        "Review metrics",
        "Unverified technical claim.",
        verified=False,
    )

    def fake_ai(prompt, **kwargs):
        context = json.loads(prompt)

        assert "historical_memory" not in context

        kwargs["metrics"].update({
            "generation_done": True,
            "stop_reason": "stop",
            "output_limit_reached": False,
        })

        return "Independent analysis completed."

    monkeypatch.setattr(
        "agents.developer.ask_ai",
        fake_ai,
    )

    agent = DeveloperAgent(
        Workspace(tmp_path),
        retriever=MemoryRetriever(memory),
    )

    result = agent.run(Task(
        instruction="Review metrics"
    ))

    assert result.status == "completed"
    assert result.performance["memory_matches"] == 0
    assert result.performance["memory_task_ids"] == []


def test_legacy_record_without_verification_excluded(memory):
    task = Task(instruction="Review metrics.")

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status="completed",
        output="Historical finding.",
    )

    memory.save(task, result)

    with memory.connect() as connection:
        connection.execute(
            "UPDATE task_history SET performance = ? WHERE task_id = ?",
            ("{}", task.task_id),
        )

    saved = memory.get_task(task.task_id)

    assert saved["performance"]["verification_status"] == "unverified"
    assert MemoryRetriever(memory).search("metrics") == []


def test_incomplete_verification_metadata_excluded(memory):
    task_id = save_record(
        memory,
        "Review metrics",
        "Historical finding.",
    )

    record = memory.get_task(task_id)
    performance = record["performance"]

    del performance["verification_evidence"]

    assert MemoryRetriever.is_verified(record) is False
