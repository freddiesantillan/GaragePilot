
"""Automated tests for hybrid repository retrieval."""

import pytest

from agents.hybrid_search import HybridSearch


class FakeRepositorySearch:

    def __init__(self, candidates=None):

        self.candidates = (
            candidates if candidates is not None
            else [
                {
                    "document_id": "repo:ai/metrics.py:1-40",
                    "source": "ai/metrics.py",
                    "content": "Duplicate arrival reporting metrics",
                    "score": 0.6734,
                },
                {
                    "document_id": "repo:tests/test_logic.py:1-27",
                    "source": "tests/test_logic.py",
                    "content": "Unit tests for duplicate arrivals",
                    "score": 0.6540,
                },
            ]
        )

    def search(self, query, limit=20):

        return self.candidates[:limit]


@pytest.fixture
def engine():

    return HybridSearch(
        repository_search=FakeRepositorySearch()
    )


def test_weights_sum_to_one(engine):

    total = (
        engine.SEMANTIC_WEIGHT
        + engine.KEYWORD_WEIGHT
        + engine.INTENT_WEIGHT
    )

    assert total == pytest.approx(1.0)


def test_tokenization(engine):

    result = engine.tokenize(
        "Unit tests for duplicate arrivals"
    )

    assert result == {
        "unit", "test", "duplicate", "arrival"
    }


def test_keyword_exact_match(engine):

    score = engine.keyword_score(
        "duplicate arrivals",
        "Duplicate arrival detection",
    )

    assert score == 1.0


def test_keyword_no_match(engine):

    score = engine.keyword_score(
        "garage automation",
        "pineapple pizza",
    )

    assert score == 0.0


def test_keyword_empty_query(engine):

    assert engine.keyword_score("", "garage") == 0.0


def test_test_file_intent(engine):

    assert engine.intent_score(
        "unit tests",
        "tests/test_logic.py",
    ) == 1.0


def test_documentation_intent(engine):

    assert engine.intent_score(
        "documentation guide",
        "README.md",
    ) == 1.0


def test_sql_intent(engine):

    assert engine.intent_score(
        "SQL query",
        "analytics/sql/summary.sql",
    ) == 1.0


def test_unrelated_intent(engine):

    assert engine.intent_score(
        "garage opening",
        "tests/test_logic.py",
    ) == 0.0


def test_hybrid_ranking(engine):

    results = engine.search(
        "Unit tests for duplicate arrivals"
    )

    assert results[0]["source"] == (
        "tests/test_logic.py"
    )

    assert (
        results[0]["hybrid_score"]
        > results[1]["hybrid_score"]
    )


def test_combined_score(engine):

    results = engine.search(
        "Unit tests for duplicate arrivals"
    )

    result = results[0]

    expected = (
        result["semantic_score"] * 0.80
        + result["keyword_score"] * 0.10
        + result["intent_score"] * 0.10
    )

    assert result["hybrid_score"] == pytest.approx(
        expected
    )


def test_result_limit(engine):

    assert len(
        engine.search("duplicate arrivals", limit=1)
    ) == 1


def test_invalid_limit(engine):

    with pytest.raises(ValueError):

        engine.search("garage", limit=0)


def test_empty_query(engine):

    with pytest.raises(ValueError):

        engine.search("   ")


def test_empty_repository():

    engine = HybridSearch(
        repository_search=FakeRepositorySearch([])
    )

    assert engine.search("garage") == []
1