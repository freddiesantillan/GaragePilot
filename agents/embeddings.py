
"""Local semantic embeddings for GaragePilot."""

import json
import math
import urllib.request


class EmbeddingClient:
    MODEL = "nomic-embed-text"
    URL = "http://localhost:11434/api/embed"
    DIMENSIONS = 768

    def embed(
        self,
        text: str,
        *,
        query: bool = False,
    ) -> list[float]:

        if not text.strip():
            raise ValueError("Embedding text cannot be empty.")

        prefix = (
            "search_query: "
            if query
            else "search_document: "
        )

        payload = {
            "model": self.MODEL,
            "input": prefix + text,
            "truncate": False,
        }

        request = urllib.request.Request(
            self.URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json"
            },
            method="POST",
        )

        with urllib.request.urlopen(
            request,
            timeout=60,
        ) as response:
            result = json.load(response)

        vector = result["embeddings"][0]

        if len(vector) != self.DIMENSIONS:
            raise ValueError(
                "Unexpected embedding dimensions."
            )

        if not all(math.isfinite(v) for v in vector):
            raise ValueError("Invalid embedding values.")

        return vector


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:

    if not first or len(first) != len(second):
        raise ValueError(
            "Vectors must have equal, nonzero dimensions."
        )

    if not all(
        math.isfinite(v) for v in first + second
    ):
        raise ValueError("Invalid vector values.")

    dot_product = sum(
        a * b for a, b in zip(first, second)
    )

    first_norm = math.sqrt(
        sum(a * a for a in first)
    )

    second_norm = math.sqrt(
        sum(b * b for b in second)
    )

    if first_norm == 0 or second_norm == 0:
        raise ValueError("Zero-length vector.")

    score = dot_product / (
        first_norm * second_norm
    )

    return max(-1.0, min(1.0, score))


if __name__ == "__main__":
    client = EmbeddingClient()

    query = "Prevent repeated garage openings"

    documents = [
        "Duplicate arrival detection and automation safety",
        "Prevent multiple garage door activation events",
        "Python database connection management",
        "Pineapple pizza with extra cheese",
    ]

    query_vector = client.embed(query, query=True)

    results = []

    for document in documents:
        vector = client.embed(document)

        score = cosine_similarity(
            query_vector,
            vector,
        )

        results.append((document, score))

    results.sort(
        key=lambda item: item[1],
        reverse=True,
    )

    print("\nSEMANTIC SEARCH RESULTS")
    print("=" * 60)
    print("Query:", query)
    print("Dimensions:", len(query_vector))
    print()

    for document, score in results:
        print(f"{score:.4f} | {document}")
