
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
