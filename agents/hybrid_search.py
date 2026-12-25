
"""Hybrid semantic and lexical repository retrieval."""

import re
import argparse
import time

from agents.repository_search import RepositorySearch


class HybridSearch:

    SEMANTIC_WEIGHT = 0.80
    KEYWORD_WEIGHT = 0.10
    INTENT_WEIGHT = 0.10

    STOP_WORDS = {
        "the", "a", "an", "is", "are",
        "to", "of", "and", "in", "for",
        "with", "this", "that", "it",
        "on", "be", "how", "do", "we",
    }

    def __init__(self, repository_search=None):

        self.repository_search = (
            repository_search
            if repository_search is not None
            else RepositorySearch()
        )

    @classmethod
    def tokenize(cls, text):

        words = re.findall(
            r"[a-z0-9]+",
            text.lower(),
        )

        normalized = set()

        for word in words:

            if word in cls.STOP_WORDS:
                continue

            if len(word) < 3:
                continue

            if len(word) > 3 and word.endswith("s"):
                word = word[:-1]

            normalized.add(word)

        return normalized

    def keyword_score(self, query, content):

        query_words = self.tokenize(query)

        if not query_words:
            return 0.0

        content_words = self.tokenize(content)

        overlap = query_words & content_words

        return len(overlap) / len(query_words)

    def intent_score(self, query, source):

        words = self.tokenize(query)

        source = source.lower().replace("\\", "/")

        if words & {"test", "unittest", "pytest"}:

            return float(
                source.startswith("tests/")
            )

        if words & {"documentation", "readme", "guide"}:

            return float(
                source.endswith(".md")
            )

        if words & {"sql", "query"}:

            return float(
                source.endswith(".sql")
            )

        return 0.0

    def search(self, query, limit=5):

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        if not 1 <= limit <= 20:
            raise ValueError("Invalid result limit.")

        candidates = self.repository_search.search(
            query,
            limit=20,
        )

        results = []

        for candidate in candidates:

            semantic = max(
                0.0,
                candidate["score"],
            )

            keyword = self.keyword_score(
                query,
                candidate["content"],
            )

            intent = self.intent_score(
                query,
                candidate["source"],
            )

            combined = (
                semantic * self.SEMANTIC_WEIGHT
                + keyword * self.KEYWORD_WEIGHT
                + intent * self.INTENT_WEIGHT
            )

            results.append({
                **candidate,
                "semantic_score": semantic,
                "keyword_score": keyword,
                "intent_score": intent,
                "hybrid_score": combined,
            })

        results.sort(
            key=lambda item: item["hybrid_score"],
            reverse=True,
        )

        return results[:limit]


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("query")

    parser.add_argument(
        "--limit",
        type=int,
        default=3,
    )

    args = parser.parse_args()

    started = time.perf_counter()

    search = HybridSearch()

    results = search.search(
        args.query,
        limit=args.limit,
    )

    print("\nGARAGEPILOT HYBRID SEARCH")
    print("=" * 60)
    print("Query:", args.query)

    for rank, result in enumerate(results, 1):

        print(f"\nRESULT {rank}")
        print("Source:", result["source"])
        print("Document:", result["document_id"])

        print(
            f"Semantic: {result['semantic_score']:.4f}"
        )

        print(
            f"Keyword:  {result['keyword_score']:.4f}"
        )

        print(
            f"Intent:   {result['intent_score']:.4f}"
        )

        print(
            f"Combined: {result['hybrid_score']:.4f}"
        )

    print(
        "\nElapsed seconds:",
        round(time.perf_counter() - started, 3),
    )
