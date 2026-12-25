
"""Tests for persistent semantic vector storage."""

import pytest

from agents.vector_store import VectorStore


class FakeEmbeddingClient:
    MODEL = "test-embedding-model"

    def __init__(self):
        self.calls = 0

    def embed(self, text, *, query=False):
        self.calls += 1

        if "garage" in text.lower():
            return [1.0, 0.0, 0.0]

        if "database" in text.lower():
            return [0.0, 1.0, 0.0]

        return [0.0, 0.0, 1.0]


@pytest.fixture
def store(tmp_path):
    return VectorStore(
        tmp_path / "vectors.db",
        client=FakeEmbeddingClient(),
    )


def test_empty_store(store):
    assert store.count() == 0


def test_add_document(store):
    assert store.add(
        "doc-1", "test", "Garage automation"
    ) is True

    assert store.count() == 1


def test_cached_embedding(store):
    store.add("doc-1", "test", "Garage automation")

    calls = store.client.calls

    assert store.add(
        "doc-1", "test", "Garage automation"
    ) is False

    assert store.client.calls == calls
    assert store.count() == 1


def test_updated_document(store):
    store.add("doc-1", "test", "Garage automation")

    assert store.add(
        "doc-1", "test", "Database management"
    ) is True

    assert store.client.calls == 2
    assert store.count() == 1

    results = store.search("database")

    assert results[0]["content"] == "Database management"


def test_persistence(store):
    store.add("doc-1", "test", "Garage automation")

    reopened = VectorStore(
        store.db_path,
        client=FakeEmbeddingClient(),
    )

    assert reopened.count() == 1

    assert reopened.add(
        "doc-1", "test", "Garage automation"
    ) is False

    assert reopened.client.calls == 0


def test_search_ranking(store):
    store.add("doc-1", "test", "Garage automation")
    store.add("doc-2", "test", "Database management")
    store.add("doc-3", "test", "Pizza recipe")

    results = store.search("garage safety")

    assert results[0]["document_id"] == "doc-1"
    assert results[0]["score"] == pytest.approx(1.0)


def test_search_limit(store):
    for index in range(5):
        store.add(
            f"doc-{index}",
            "test",
            f"Garage document {index}",
        )

    assert len(store.search("garage", limit=2)) == 2


def test_delete_document(store):
    store.add("doc-1", "test", "Garage automation")

    assert store.delete("doc-1") is True
    assert store.count() == 0
    assert store.delete("doc-1") is False


def test_empty_content(store):
    with pytest.raises(ValueError):
        store.add("doc-1", "test", " ")


def test_empty_document_id(store):
    with pytest.raises(ValueError):
        store.add("", "test", "Garage automation")


def test_invalid_search_limit(store):
    with pytest.raises(ValueError):
        store.search("garage", limit=0)

    with pytest.raises(ValueError):
        store.search("garage", limit=21)


def test_empty_search_results(store):
    assert store.search("garage") == []


def test_model_change_reindexes(store):
    store.add("doc-1", "test", "Garage automation")

    store.client.MODEL = "new-embedding-model"

    assert store.add(
        "doc-1", "test", "Garage automation"
    ) is True

    assert store.client.calls == 2
    assert store.count() == 1
