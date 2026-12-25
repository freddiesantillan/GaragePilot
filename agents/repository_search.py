
"""Natural language search of GaragePilot source code."""

import argparse
import time

from agents.vector_store import VectorStore


class RepositorySearch:

    def __init__(self, store=None):

        self.store = (
            store if store is not None
            else VectorStore()
        )

    def search(self, query, limit=5):

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        return self.store.search(
            query,
            limit=limit,
            repository_only=True,
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Search GaragePilot source code."
    )

    parser.add_argument("query")

    parser.add_argument(
        "--limit",
        type=int,
        default=3,
    )

    args = parser.parse_args()

    started = time.perf_counter()

    search = RepositorySearch()

    results = search.search(
        args.query,
        limit=args.limit,
    )

    elapsed = time.perf_counter() - started

    print("\nGARAGEPILOT REPOSITORY SEARCH")
    print("=" * 60)
    print("Query:", args.query)
    print("Results:", len(results))
    print("Elapsed seconds:", round(elapsed, 3))

    for rank, result in enumerate(results, 1):

        print("\n" + "=" * 60)
        print(f"RESULT {rank}")
        print("Source:", result["source"])
        print("Document:", result["document_id"])
        print(f"Similarity: {result['score']:.4f}")
        print("-" * 60)
        print(result["content"])
