
"""Regression tests for project-aware agent orchestration."""

from unittest.mock import Mock

import pytest

from agents.project_agent import ProjectAgent
from agents.task import TaskResult
from agents.workspace import Workspace
from agents.verifier import DeterministicVerifier
from agents.evidence_summary import EvidenceSummary


TARGET = "simulator.logic.should_open_garage"
SOURCE = "simulator/logic.py"


@pytest.fixture
def setup_agent():
    memory = Mock()
    builder = Mock()
    developer = Mock()

    developer.AGENT_ID = "GP-DEV-01"

    builder.build.return_value = {
        "files": ["ai/metrics.py"],
        "evidence": [],
        "skipped": [],
        "total_bytes": 0,
    }

    def complete(task):
        performance = {
            "response_valid": True,
            "verification_status": "unverified",
        }

        if task.verification_target is not None:
            report = DeterministicVerifier.verify(
                task.verification_target
            )

            performance["deterministic_evidence"] = report
            performance["deterministic_summary"] = (
                EvidenceSummary.render(report)
            )

        return TaskResult(
            task_id=task.task_id,
            agent_id=developer.AGENT_ID,
            status="completed",
            output="Example AI analysis.",
            performance=performance,
        )

    developer.run.side_effect = complete

    agent = ProjectAgent(
        workspace=Workspace("."),
        memory=memory,
        builder=builder,
        developer=developer,
    )

    return agent, memory, builder, developer


def test_regular_assignment(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run("Explain metrics.")

    assert result.status == "completed"
    assert result.performance["verification_requested"] is False

    task = developer.run.call_args.args[0]

    assert task.files == ("ai/metrics.py",)
    assert task.verification_target is None


def test_verification_target_forwarded(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    task = developer.run.call_args.args[0]

    assert result.status == "completed"
    assert task.verification_target == TARGET


def test_required_source_prioritized(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    task = developer.run.call_args.args[0]

    assert task.files[0] == SOURCE
    assert result.performance["selected_files"][0] == SOURCE


def test_required_source_without_search_matches(setup_agent):
    agent, memory, builder, developer = setup_agent

    builder.build.return_value["files"] = []

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    assert result.status == "completed"

    task = developer.run.call_args.args[0]

    assert task.files == (SOURCE,)


def test_required_source_not_duplicated(setup_agent):
    agent, memory, builder, developer = setup_agent

    builder.build.return_value["files"] = [
        "ai/metrics.py",
        SOURCE,
        SOURCE,
    ]

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    assert result.status == "completed"

    task = developer.run.call_args.args[0]

    assert task.files.count(SOURCE) == 1


def test_unapproved_target_rejected(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Run unsupported verification.",
        verification_target="os.system",
    )

    assert result.status == "failed"

    developer.run.assert_not_called()
    builder.build.assert_not_called()


def test_missing_evidence_rejected(setup_agent):
    agent, memory, builder, developer = setup_agent

    def incomplete(task):
        return TaskResult(
            task_id=task.task_id,
            agent_id=developer.AGENT_ID,
            status="completed",
            output="Unsupported AI claim.",
        )

    developer.run.side_effect = incomplete

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    assert result.status == "failed"
    assert result.performance["response_valid"] is False
    assert "evidence is missing" in result.error


def test_authoritative_summary_preserved(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    report = result.performance["deterministic_evidence"]

    assert result.performance["deterministic_summary"] == (
        EvidenceSummary.render(report)
    )


def test_task_saved_to_memory(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    memory.save.assert_called_once()

    saved_task, saved_result = memory.save.call_args.args

    assert saved_task.task_id == result.task_id
    assert saved_task.verification_target == TARGET
    assert saved_result is result


def test_empty_assignment_rejected(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run("")

    assert result.status == "failed"

    developer.run.assert_not_called()


def test_no_relevant_files_rejected(setup_agent):
    agent, memory, builder, developer = setup_agent

    builder.build.return_value["files"] = []

    result = agent.run("Unrelated assignment.")

    assert result.status == "failed"

    developer.run.assert_not_called()


def test_workflow_metadata(setup_agent):
    agent, memory, builder, developer = setup_agent

    result = agent.run(
        "Analyze garage safety.",
        verification_target=TARGET,
    )

    performance = result.performance

    assert performance["automatic_discovery"] is True
    assert performance["verification_requested"] is True
    assert performance["verification_target"] == TARGET
    assert performance["required_verification_source"] == SOURCE
    assert performance["workflow_seconds"] >= 0
    assert performance["source_bytes"] > 0
    assert performance["verification_status"] == "unverified"
