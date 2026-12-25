
"""Tests for local embeddings and cosine similarity."""

import io
import json
import math

import pytest

from agents.embeddings import (
    EmbeddingClient,
    cosine_similarity,
)


def test_identical_vectors():
    assert cosine_similarity(
        [1.0, 2.0], [1.0, 2.0]
    ) == pytest.approx(1.0)


def test_orthogonal_vectors():
    assert cosine_similarity(
        [1.0, 0.0], [0.0, 1.0]
    ) == pytest.approx(0.0)


def test_opposite_vectors():
    assert cosine_similarity(
        [1.0, 0.0], [-1.0, 0.0]
    ) == pytest.approx(-1.0)


def test_scaled_vectors():
    assert cosine_similarity(
        [1.0, 2.0], [2.0, 4.0]
    ) == pytest.approx(1.0)


def test_dimension_mismatch():
    with pytest.raises(ValueError):
        cosine_similarity([1.0], [1.0, 2.0])


def test_empty_vectors():
    with pytest.raises(ValueError):
        cosine_similarity([], [])


def test_zero_vector():
    with pytest.raises(ValueError):
        cosine_similarity(
            [0.0, 0.0], [1.0, 2.0]
        )


def test_invalid_vector_values():
    with pytest.raises(ValueError):
        cosine_similarity(
            [math.nan, 1.0], [1.0, 2.0]
        )


def test_empty_embedding_text():
    with pytest.raises(ValueError):
        EmbeddingClient().embed("   ")


@pytest.mark.parametrize(
    "query, prefix",
    [
        (True, "search_query: "),
        (False, "search_document: "),
    ],
)
def test_embedding_request(
    monkeypatch, query, prefix
):
    vector = [0.1] * 768

    def fake_response(request, timeout):
        payload = json.loads(request.data)

        assert payload["model"] == "nomic-embed-text"
        assert payload["input"] == prefix + "GaragePilot"
        assert payload["truncate"] is False

        return io.BytesIO(
            json.dumps({
                "embeddings": [vector]
            }).encode("utf-8")
        )

    monkeypatch.setattr(
        "agents.embeddings.urllib.request.urlopen",
        fake_response,
    )

    result = EmbeddingClient().embed(
        "GaragePilot", query=query
    )

    assert len(result) == 768
    assert result == vector


def test_invalid_embedding_dimensions(monkeypatch):
    def fake_response(request, timeout):
        return io.BytesIO(
            json.dumps({
                "embeddings": [[0.1, 0.2]]
            }).encode("utf-8")
        )

    monkeypatch.setattr(
        "agents.embeddings.urllib.request.urlopen",
        fake_response,
    )

    with pytest.raises(ValueError):
        EmbeddingClient().embed("GaragePilot")


def test_nonfinite_embedding(monkeypatch):
    vector = [0.1] * 768
    vector[0] = math.nan

    def fake_response(request, timeout):
        return io.BytesIO(
            json.dumps({
                "embeddings": [vector]
            }).encode("utf-8")
        )

    monkeypatch.setattr(
        "agents.embeddings.urllib.request.urlopen",
        fake_response,
    )

    with pytest.raises(ValueError):
        EmbeddingClient().embed("GaragePilot")
