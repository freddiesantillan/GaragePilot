
"""Demonstrate persistent semantic retrieval."""

from agents.vector_store import VectorStore


store = VectorStore()

documents = {
    "demo-001": (
        "Duplicate arrival detection "
        "and automation safety"
    ),
    "demo-002": (
        "Prevent multiple garage door "
        "activation events"
    ),
    "demo-003": (
        "Python database connection management"
    ),
    "demo-004": (
        "Pineapple pizza with extra cheese"
    ),
}

print("\nINDEXING DOCUMENTS")
print("=" * 50)

for document_id, content in documents.items():

    changed = store.add(
        document_id=document_id,
        source="demo",
        content=content,
    )

    status = "Indexed" if changed else "Cached"

    print(f"{status}: {document_id}")

print("\nTotal stored documents:", store.count())

query = "Prevent repeated garage openings"

print("\nSEMANTIC SEARCH")
print("=" * 50)
print("Query:", query)

for result in store.search(query):

    print(
        f"{result['score']:.4f} | "
        f"{result['content']}"
    )
