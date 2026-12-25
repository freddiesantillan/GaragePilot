
"""Index approved GaragePilot repository files."""

from agents.repository import RepositoryScanner
from agents.chunking import DocumentChunker
from agents.vector_store import VectorStore


class RepositoryIndexer:

    def __init__(
        self,
        root=".",
        store=None,
        chunker=None,
    ):

        self.scanner = RepositoryScanner(root)

        self.store = (
            store if store is not None
            else VectorStore()
        )

        self.chunker = (
            chunker if chunker is not None
            else DocumentChunker()
        )

    def index(self, approved_files):

        candidates = set(self.scanner.scan())

        approved = sorted(set(approved_files))

        stats = {
    "files_processed": 0,
    "files_skipped": 0,
    "chunks_indexed": 0,
    "chunks_cached": 0,
    "chunks_removed": 0,
    "errors": [],
},
        }

        for filename in approved:

            if filename not in candidates:

                stats["files_skipped"] += 1

                stats["errors"].append({
                    "file": filename,
                    "error": "File is not eligible.",
                })

                continue

            try:

                if not self.scanner.is_allowed(filename):
                    raise PermissionError(
                        "File no longer eligible."
                    )

                path = self.scanner.root / filename

                with path.open("rb") as file:

                    raw = file.read(
                        self.scanner.MAX_FILE_BYTES + 1
                    )

                if len(raw) > self.scanner.MAX_FILE_BYTES:
                    raise ValueError("File too large.")

                content = raw.decode("utf-8-sig")

                chunks = self.chunker.split(
                    filename,
                    content,
                )

                if not chunks:

    stats["chunks_removed"] += (
        self.store.prune_source(filename, [])
    )

    stats["files_skipped"] += 1
    continue

                for chunk in chunks:

                    changed = self.store.add(
                        document_id=chunk.document_id,
                        source=chunk.source,
                        content=chunk.embedding_text,
                    )

                    if changed:

                        stats["chunks_indexed"] += 1

                    else:

                        stats["chunks_cached"] += 1

                active_ids = {
    chunk.document_id
    for chunk in chunks
}

stats["chunks_removed"] += (
    self.store.prune_source(
        filename,
        active_ids,
    )
)

stats["files_processed"] += 1

            except Exception as exc:

                stats["errors"].append({
                    "file": filename,
                    "error": str(exc),
                })

        return stats


if __name__ == "__main__":

    import json
    import argparse
    import time

    parser = argparse.ArgumentParser(
        description="Index approved repository files."
    )

    parser.add_argument(
        "files",
        nargs="+",
        help="Reviewed files approved for indexing.",
    )

    args = parser.parse_args()

    started = time.perf_counter()

    indexer = RepositoryIndexer()

    stats = indexer.index(args.files)

    elapsed = time.perf_counter() - started

    print("\nREPOSITORY INDEXING RESULTS")
    print("=" * 60)

    print(json.dumps(stats, indent=4))

    print(
        "\nTotal stored documents:",
        indexer.store.count(),
    )

    print(
        "Elapsed seconds:",
        round(elapsed, 3),
    )

    if stats["errors"]:
        raise SystemExit(1)
