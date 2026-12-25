
"""Tests for deterministic project verification."""

import json
import hashlib
import inspect

from itertools import product

import pytest

from agents.verifier import DeterministicVerifier
from simulator.logic import should_open_garage


TARGET = "simulator.logic.should_open_garage"


@pytest.fixture
def report():
    return DeterministicVerifier.verify(TARGET)


def safe_garage_logic(authorized, away, garage_open):
    return (
        authorized is True
        and away is True
        and garage_open is False
    )


def unsafe_garage_logic(authorized, away, garage_open):
    return True


def invalid_garage_logic(authorized, away, garage_open):
    return None


def exception_garage_logic(authorized, away, garage_open):
    raise TypeError("Simulated function failure.")


def test_approved_target(report):
    assert report["target"] == TARGET


def test_unapproved_target():
    with pytest.raises(ValueError):
        DeterministicVerifier.verify("os.system")


def test_empty_target():
    with pytest.raises(ValueError):
        DeterministicVerifier.verify("")


def test_verification_method(report):
    assert report["verification_method"] == (
        "deterministic_function_execution"
    )


def test_total_combinations(report):
    assert report["total_cases"] == 27
    assert len(report["cases"]) == 27


def test_all_combinations_covered(report):
    actual = {
        (
            case["inputs"]["authorized"],
            case["inputs"]["away"],
            case["inputs"]["garage_open"],
        )
        for case in report["cases"]
    }

    expected = set(
        product((True, False, None), repeat=3)
    )

    assert actual == expected


def test_case_accounting(report):
    assert (
        report["passed_cases"]
        + report["failed_cases"]
        == report["total_cases"]
    )


def test_failure_accounting(report):
    assert len(report["failures"]) == (
        report["failed_cases"]
    )


def test_unsafe_case_accounting(report):
    assert len(report["unsafe_cases"]) == (
        report["unsafe_openings"]
    )


def test_expected_policy(report):
    for case in report["cases"]:
        inputs = case["inputs"]

        expected = (
            inputs["authorized"] is True
            and inputs["away"] is True
            and inputs["garage_open"] is False
        )

        assert case["expected"] is expected


def test_source_hash(report):
    source = inspect.getsource(should_open_garage)

    expected_hash = hashlib.sha256(
        source.encode("utf-8")
    ).hexdigest()

    assert report["source_sha256"] == expected_hash


def test_json_serializable(report):
    encoded = json.dumps(report)
    decoded = json.loads(encoded)

    assert decoded == report


def test_safe_function_passes(monkeypatch):
    monkeypatch.setitem(
        DeterministicVerifier.ALLOWED_TARGETS,
        TARGET,
        safe_garage_logic,
    )

    report = DeterministicVerifier.verify(TARGET)

    assert report["policy_passed"] is True
    assert report["passed_cases"] == 27
    assert report["failed_cases"] == 0
    assert report["unsafe_openings"] == 0


def test_unsafe_function_detected(monkeypatch):
    monkeypatch.setitem(
        DeterministicVerifier.ALLOWED_TARGETS,
        TARGET,
        unsafe_garage_logic,
    )

    report = DeterministicVerifier.verify(TARGET)

    assert report["policy_passed"] is False
    assert report["passed_cases"] == 1
    assert report["failed_cases"] == 26
    assert report["unsafe_openings"] == 26


def test_invalid_return_type_detected(monkeypatch):
    monkeypatch.setitem(
        DeterministicVerifier.ALLOWED_TARGETS,
        TARGET,
        invalid_garage_logic,
    )

    report = DeterministicVerifier.verify(TARGET)

    assert report["policy_passed"] is False
    assert report["failed_cases"] == 27
    assert report["unsafe_openings"] == 0

    assert all(
        case["actual_type"] == "NoneType"
        for case in report["cases"]
    )


def test_function_exceptions_detected(monkeypatch):
    monkeypatch.setitem(
        DeterministicVerifier.ALLOWED_TARGETS,
        TARGET,
        exception_garage_logic,
    )

    report = DeterministicVerifier.verify(TARGET)

    assert report["policy_passed"] is False
    assert report["exception_count"] == 27
    assert report["failed_cases"] == 27

    assert all(
        case["error"] == "TypeError"
        for case in report["cases"]
    )


def test_repeatable_results():
    first = DeterministicVerifier.verify(TARGET)
    second = DeterministicVerifier.verify(TARGET)

    first.pop("verified_at")
    second.pop("verified_at")

    assert first == second
