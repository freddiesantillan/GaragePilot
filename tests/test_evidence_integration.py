
"""Tests for evidence-grounded developer assignments."""

import json
from unittest.mock import patch

from agents.developer import DeveloperAgent
from agents.evidence_summary import EvidenceSummary
from agents.verifier import DeterministicVerifier
from agents.workspace import Workspace
from agents.task import Task


TARGET = "simulator.logic.should_open_garage"


def successful_ai(prompt, metrics=None, **kwargs):
    metrics.update({
        "generation_done": True,
        "stop_reason": "stop",
        "output_limit_reached": False,
        "input_tokens": 100,
        "output_tokens": 20,
        "total_duration_seconds": 1.0,
    })

    return "Example unverified AI analysis."


def make_task(target=TARGET, files=("simulator/logic.py",)):
    return Task(
        instruction="Analyze the garage logic.",
        files=files,
        verification_target=target,
    )


def test_summary_counts():
    report = DeterministicVerifier.verify(TARGET)
    summary = EvidenceSummary.render(report)

    assert f"Tested cases: {report['total_cases']}" in summary
    assert f"Passed cases: {report['passed_cases']}" in summary
    assert f"Failed cases: {report['failed_cases']}" in summary


def test_summary_safety_decision():
    report = DeterministicVerifier.verify(TARGET)
    summary = EvidenceSummary.render(report)

    if report["policy_passed"]:
        assert "SAFETY DECISION: TESTED POLICY PASSED" in summary
    else:
        assert "SAFETY DECISION: REJECTED" in summary


def test_evidence_injected_into_prompt():
    agent = DeveloperAgent(Workspace("."))

    with patch(
        "agents.developer.ask_ai",
        side_effect=successful_ai,
    ) as mocked:
        result = agent.run(make_task())

    assert result.status == "completed"

    prompt = json.loads(mocked.call_args.args[0])
    evidence = prompt["deterministic_evidence"]

    assert evidence["total_cases"] == 27
    assert "unsafe_cases" in evidence
    assert "incorrect_return_types" in evidence


def test_evidence_preserved():
    agent = DeveloperAgent(Workspace("."))

    with patch(
        "agents.developer.ask_ai",
        side_effect=successful_ai,
    ):
        result = agent.run(make_task())

    assert result.status == "completed"

    evidence = result.performance["deterministic_evidence"]

    assert len(evidence["cases"]) == 27
    assert evidence["total_cases"] == 27


def test_authoritative_summary_preserved():
    agent = DeveloperAgent(Workspace("."))

    with patch(
        "agents.developer.ask_ai",
        side_effect=successful_ai,
    ):
        result = agent.run(make_task())

    assert result.status == "completed"

    evidence = result.performance["deterministic_evidence"]
    summary = result.performance["deterministic_summary"]

    assert summary == EvidenceSummary.render(evidence)


def test_ai_analysis_remains_unverified():
    agent = DeveloperAgent(Workspace("."))

    with patch(
        "agents.developer.ask_ai",
        side_effect=successful_ai,
    ):
        result = agent.run(make_task())

    assert result.status == "completed"
    assert result.performance["verification_status"] == "unverified"


def test_unapproved_target_blocks_inference():
    agent = DeveloperAgent(Workspace("."))

    with patch("agents.developer.ask_ai") as mocked:
        result = agent.run(make_task(target="os.system"))

    assert result.status == "failed"
    mocked.assert_not_called()


def test_missing_source_blocks_inference():
    agent = DeveloperAgent(Workspace("."))

    with patch("agents.developer.ask_ai") as mocked:
        result = agent.run(make_task(files=()))

    assert result.status == "failed"
    mocked.assert_not_called()


def test_source_mismatch_blocks_inference():
    agent = DeveloperAgent(Workspace("."))

    with patch.object(
        agent.workspace,
        "read_file",
        return_value="def unrelated(): return True",
    ):
        with patch("agents.developer.ask_ai") as mocked:
            result = agent.run(make_task())

    assert result.status == "failed"
    assert "source does not match" in result.error
    mocked.assert_not_called()


def test_regular_assignment_still_works():
    agent = DeveloperAgent(Workspace("."))

    task = Task(
        instruction="Explain the metrics module.",
        files=("ai/metrics.py",),
    )

    with patch(
        "agents.developer.ask_ai",
        side_effect=successful_ai,
    ) as mocked:
        result = agent.run(task)

    assert result.status == "completed"

    prompt = json.loads(mocked.call_args.args[0])

    assert "deterministic_evidence" not in prompt
    assert "deterministic_summary" not in result.performance
