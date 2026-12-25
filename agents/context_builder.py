
"""Automatic source discovery for GaragePilot agents."""

import hashlib

from agents.hybrid_search import HybridSearch
from agents.workspace import Workspace


class ContextBuilder:

    MAX_FILES = 3
    MAX_SOURCE_BYTES = 5000
    MIN_SCORE = 0.45

    def __init__(self, workspace, search=None):

        self.workspace = workspace

        self.search = (
            search if search is not None
            else HybridSearch()
        )

    def build(self, instruction):

        if not instruction.strip():
            raise ValueError("Instruction cannot be empty.")

        matches = self.search.search(
            instruction,
            limit=10,
        )

        selected = []
        evidence = []
        skipped = []
        seen = set()
        total_bytes = 0

        for match in matches:

            source = match["source"]
            score = match["hybrid_score"]

            if source in seen:
                continue

            if score < self.MIN_SCORE:
                continue

            if len(selected) >= self.MAX_FILES:
                break

            seen.add(source)

            try:

                content = self.workspace.read_file(
                    source
                )

            except (OSError, ValueError) as exc:

                skipped.append({
                    "source": source,
                    "reason": str(exc),
                })

                continue

            size = len(content.encode("utf-8"))

            if total_bytes + size > self.MAX_SOURCE_BYTES:

                skipped.append({
                    "source": source,
                    "reason": "Source budget exceeded.",
                })

                continue

            selected.append(source)

            total_bytes += size

            evidence.append({
                "source": source,
                "document_id": match["document_id"],
                "score": round(score, 4),
                "bytes": size,
                "sha256": hashlib.sha256(
                    content.encode("utf-8")
                ).hexdigest(),
            })

        return {
            "instruction": instruction,
            "files": selected,
            "evidence": evidence,
            "skipped": skipped,
            "total_bytes": total_bytes,
        }


if __name__ == "__main__":

    import argparse
    import json

    parser = argparse.ArgumentParser()

    parser.add_argument("instruction")

    args = parser.parse_args()

    builder = ContextBuilder(
        workspace=Workspace(".")
    )

    context = builder.build(
        args.instruction
    )

    print("\nAUTOMATIC CONTEXT DISCOVERY")
    print("=" * 60)

    print(
        json.dumps(context, indent=4)
    )
