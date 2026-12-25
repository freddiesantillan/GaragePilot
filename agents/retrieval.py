
"""Keyword-based retrieval of verified agent knowledge."""

import re

from agents.memory import AgentMemory


class MemoryRetriever:
    STOP_WORDS = {
        "the", "a", "an", "is", "are", "to",
        "of", "and", "in", "for", "with",
        "this", "that", "it", "on", "be",
    }

    def __init__(self, memory: AgentMemory):
        self.memory = memory

    @classmethod
    def tokenize(cls, text: str) -> set[str]:
        words = re.findall(r"[a-z0-9_]+", text.lower())

        return {
            word for word in words
            if word not in cls.STOP_WORDS
            and len(word) > 2
        }

    @staticmethod
    def is_verified(record: dict) -> bool:
        performance = record.get("performance", {})

        if record.get("status") != "completed":
            return False

        if performance.get("response_valid") is not True:
            return False

        if performance.get("verification_status") != "verified":
            return False

        for field in (
            "verification_evidence",
            "verified_by",
            "verified_at",
        ):
            value = performance.get(field)

            if not isinstance(value, str) or not value.strip():
                return False

        return bool(record.get("output", "").strip())

    def search(self, query: str, limit: int = 3):
        if not 1 <= limit <= 10:
            raise ValueError("Limit must be between 1 and 10.")

        query_words = self.tokenize(query)

        if not query_words:
            return []

        matches = []

        for record in self.memory.recent_tasks(limit=100):

            if not self.is_verified(record):
                continue

            searchable_text = " ".join([
                record["instruction"],
                record["output"],
                " ".join(record["files"]),
            ])

            record_words = self.tokenize(searchable_text)
            overlap = query_words & record_words

            if not overlap:
                continue

            score = len(overlap) / len(query_words)

            matches.append({
                "task_id": record["task_id"],
                "agent_id": record["agent_id"],
                "instruction": record["instruction"],
                "output": record["output"],
                "score": round(score, 4),
                "matched_words": sorted(overlap),
                "verification_status": "verified",
                "verification_evidence": record[
                    "performance"
                ]["verification_evidence"],
                "verified_by": record[
                    "performance"
                ]["verified_by"],
                "verified_at": record[
                    "performance"
                ]["verified_at"],
            })

        matches.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return matches[:limit]
