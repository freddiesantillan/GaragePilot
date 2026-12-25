
"""Tests for persistent agent memory and execution."""

import pytest

from agents.memory import AgentMemory
from agents.runner import AgentRunner
from agents.task import Task, TaskResult


@pytest.fixture
def memory(tmp_path):
    return AgentMemory(tmp_path / "test_memory.db")


@pytest.fixture
def assignment():
    task = Task(
        instruction="Review source code.",
        files=("ai/metrics.py",),
    )

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status="completed",
        output="Review completed.",
        performance={"output_tokens": 100},
    )

    return task, result


@pytest.fixture
def validated_assignment(memory, assignment):
    task, result = assignment

    result.performance.update({
        "response_valid": True,
        "generation_done": True,
        "stop_reason": "stop",
        "output_limit_reached": False,
    })

    memory.save(task, result)

    return task, result


def test_empty_memory(memory):
    assert memory.recent_tasks() == []


def test_save_and_retrieve(memory, assignment):
    task, result = assignment

    memory.save(task, result)
    saved = memory.get_task(task.task_id)

    assert saved["task_id"] == task.task_id
    assert saved["instruction"] == task.instruction
    assert saved["agent_id"] == result.agent_id
    assert saved["status"] == "completed"
    assert saved["output"] == result.output
    assert saved["files"] == ["ai/metrics.py"]
    assert saved["performance"]["output_tokens"] == 100
    assert saved["performance"]["verification_status"] == "unverified"


def test_persistence_after_reopen(memory, assignment):
    task, result = assignment
    memory.save(task, result)

    reopened = AgentMemory(memory.db_path)

    assert reopened.get_task(task.task_id) is not None


def test_missing_task(memory):
    assert memory.get_task("nonexistent") is None


def test_failed_task(memory):
    task = Task(instruction="Test failure.")

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status="failed",
        error="Ollama unavailable",
    )

    memory.save(task, result)
    saved = memory.get_task(task.task_id)

    assert saved["status"] == "failed"
    assert saved["error"] == "Ollama unavailable"


def test_mismatched_task_id(memory, assignment):
    task, result = assignment
    result.task_id = "incorrect-id"

    with pytest.raises(ValueError):
        memory.save(task, result)


def test_recent_task_limit(memory):
    for index in range(3):
        task = Task(instruction=f"Assignment {index}")

        result = TaskResult(
            task_id=task.task_id,
            agent_id="GP-DEV-01",
            status="completed",
        )

        memory.save(task, result)

    assert len(memory.recent_tasks(limit=2)) == 2
    assert len(memory.recent_tasks()) == 3


def test_invalid_limit(memory):
    with pytest.raises(ValueError):
        memory.recent_tasks(limit=0)

    with pytest.raises(ValueError):
        memory.recent_tasks(limit=101)


def test_runner_saves_result(memory):
    class FakeAgent:
        def run(self, task):
            return TaskResult(
                task_id=task.task_id,
                agent_id="GP-DEV-01",
                status="completed",
                output="Test completed.",
            )

    runner = AgentRunner(FakeAgent(), memory)
    task = Task(instruction="Test runner.")

    result = runner.run(task)
    saved = memory.get_task(task.task_id)

    assert result.status == "completed"
    assert saved["output"] == "Test completed."


def test_new_tasks_default_unverified(
    memory, validated_assignment
):
    task, result = validated_assignment
    saved = memory.get_task(task.task_id)

    assert saved["performance"]["response_valid"] is True
    assert saved["performance"]["verification_status"] == "unverified"


def test_agent_cannot_self_verify(memory, assignment):
    task, result = assignment

    result.performance.update({
        "response_valid": True,
        "verification_status": "verified",
        "verification_evidence": "Self-approved",
        "verified_by": "GP-DEV-01",
        "verified_at": "fake timestamp",
    })

    memory.save(task, result)

    performance = memory.get_task(
        task.task_id
    )["performance"]

    assert performance["verification_status"] == "unverified"
    assert "verification_evidence" not in performance
    assert "verified_by" not in performance
    assert "verified_at" not in performance


def test_approve_validated_task(
    memory, validated_assignment
):
    task, result = validated_assignment

    reviewed = memory.review_task(
        task.task_id,
        approved=True,
        evidence="Simulated independent review.",
        reviewer="test-reviewer",
    )

    performance = reviewed["performance"]

    assert performance["verification_status"] == "verified"
    assert performance["verified_by"] == "test-reviewer"
    assert performance["verification_evidence"] == (
        "Simulated independent review."
    )
    assert performance["verified_at"]
    assert reviewed["output"] == result.output


def test_reject_task(memory, validated_assignment):
    task, result = validated_assignment

    reviewed = memory.review_task(
        task.task_id,
        approved=False,
        evidence="Simulated incorrect technical claim.",
        reviewer="test-reviewer",
    )

    assert reviewed["performance"]["verification_status"] == "rejected"


def test_failed_task_cannot_be_verified(memory):
    task = Task(instruction="Failed assignment.")

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status="failed",
        output="Incomplete response.",
        performance={"response_valid": True},
    )

    memory.save(task, result)

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved=True,
            evidence="Test evidence.",
            reviewer="test-reviewer",
        )


def test_unvalidated_task_cannot_be_verified(
    memory, assignment
):
    task, result = assignment
    memory.save(task, result)

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved=True,
            evidence="Test evidence.",
            reviewer="test-reviewer",
        )


def test_review_requires_evidence(
    memory, validated_assignment
):
    task, result = validated_assignment

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved=True,
            evidence=" ",
            reviewer="test-reviewer",
        )


def test_review_requires_reviewer(
    memory, validated_assignment
):
    task, result = validated_assignment

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved=True,
            evidence="Test evidence.",
            reviewer="",
        )


def test_review_missing_task(memory):
    with pytest.raises(KeyError):
        memory.review_task(
            "nonexistent",
            approved=True,
            evidence="Test evidence.",
            reviewer="test-reviewer",
        )


def test_verification_persists_after_reopen(
    memory, validated_assignment
):
    task, result = validated_assignment

    memory.review_task(
        task.task_id,
        approved=True,
        evidence="Simulated independent review.",
        reviewer="test-reviewer",
    )

    reopened = AgentMemory(memory.db_path)

    saved = reopened.get_task(task.task_id)

    assert saved["performance"]["verification_status"] == "verified"


def test_verified_task_can_be_rejected(
    memory, validated_assignment
):
    task, result = validated_assignment

    memory.review_task(
        task.task_id,
        approved=True,
        evidence="Initial simulated review.",
        reviewer="test-reviewer",
    )

    memory.review_task(
        task.task_id,
        approved=False,
        evidence="New evidence contradicts previous findings.",
        reviewer="test-reviewer",
    )

    saved = memory.get_task(task.task_id)

    assert saved["performance"]["verification_status"] == "rejected"


def test_review_requires_boolean(
    memory, validated_assignment
):
    task, result = validated_assignment

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved="yes",
            evidence="Test evidence.",
            reviewer="test-reviewer",
        )


def test_empty_response_cannot_be_verified(memory):
    task = Task(instruction="Empty response test.")

    result = TaskResult(
        task_id=task.task_id,
        agent_id="GP-DEV-01",
        status="completed",
        output=" ",
        performance={"response_valid": True},
    )

    memory.save(task, result)

    with pytest.raises(ValueError):
        memory.review_task(
            task.task_id,
            approved=True,
            evidence="Test evidence.",
            reviewer="test-reviewer",
        )
