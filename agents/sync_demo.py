
"""Demonstrate safe removal of obsolete chunks."""

from pathlib import Path
from tempfile import TemporaryDirectory

from agents.vector_store import VectorStore


with TemporaryDirectory() as directory:

    store = VectorStore(
        Path(directory) / "sync_test.db"
    )

    source = "example.py"

    print("\nINITIAL INDEX")
    print("=" * 50)

    for index in range(1, 4):

        store.add(
            document_id=f"repo:example.py:{index}",
            source=source,
            content=f"Garage automation section {index}",
        )

    print("Documents:", store.count())
    print("IDs:", store.source_documents(source))

    print("\nSYNCHRONIZING UPDATED FILE")
    print("=" * 50)

    removed = store.prune_source(
        source,
        {"repo:example.py:1"},
    )

    print("Obsolete chunks removed:", removed)
    print("Remaining documents:", store.count())
    print("Remaining IDs:", store.source_documents(source))

    assert removed == 2
    assert store.count() == 1

    print("\nSynchronization test passed.")
