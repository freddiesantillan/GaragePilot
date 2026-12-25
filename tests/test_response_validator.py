
from agents.response_validator import ResponseValidator


def complete_metrics():
    return {
        "generation_done": True,
        "stop_reason": "stop",
        "output_limit_reached": False,
    }


def test_valid_response():
    result = ResponseValidator.validate(
        "The answer is 4.",
        complete_metrics(),
    )
    assert result.valid
    assert result.errors == ()


def test_incomplete_generation():
    metrics = complete_metrics()
    metrics["generation_done"] = False

    result = ResponseValidator.validate(
        "Partial answer",
        metrics,
    )
    assert not result.valid


def test_token_limit_reached():
    metrics = complete_metrics()
    metrics["stop_reason"] = "length"
    metrics["output_limit_reached"] = True

    result = ResponseValidator.validate(
        "Unfinished answer",
        metrics,
    )
    assert not result.valid
    assert "Output token limit was reached." in result.errors


def test_empty_response():
    result = ResponseValidator.validate(
        "",
        complete_metrics(),
    )
    assert not result.valid


def test_whitespace_response():
    result = ResponseValidator.validate(
        "   \n",
        complete_metrics(),
    )
    assert not result.valid


def test_missing_metadata():
    result = ResponseValidator.validate(
        "Some answer",
        {},
    )
    assert not result.valid


def test_leaked_reasoning():
    result = ResponseValidator.validate(
        "<think>Internal reasoning</think>Answer",
        complete_metrics(),
    )
    assert not result.valid


def test_unfinished_code_block():
    result = ResponseValidator.validate(
        "Example:\n```python\nprint('Hello')",
        complete_metrics(),
    )
    assert not result.valid


def test_finished_code_block():
    result = ResponseValidator.validate(
        "Example:\n```python\nprint('Hello')\n```",
        complete_metrics(),
    )
    assert result.valid


def test_unfinished_tilde_code_block():
    result = ResponseValidator.validate(
        "~~~python\nprint('Hello')",
        complete_metrics(),
    )
    assert not result.valid


def test_invalid_output_type():
    result = ResponseValidator.validate(
        None,
        complete_metrics(),
    )
    assert not result.valid


def test_unknown_stop_reason():
    metrics = complete_metrics()
    metrics["stop_reason"] = "unknown"

    result = ResponseValidator.validate(
        "Some answer",
        metrics,
    )
    assert not result.valid
