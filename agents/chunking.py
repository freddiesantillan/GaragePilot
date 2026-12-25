
"""Line-aware document chunking for GaragePilot."""

import hashlib

from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentChunk:

    source: str
    start_line: int
    end_line: int
    content: str

    @property
    def document_id(self):

        return (
            f"repo:{self.source}:"
            f"{self.start_line}-{self.end_line}"
        )

    @property
    def content_hash(self):

        return hashlib.sha256(
            self.content.encode("utf-8")
        ).hexdigest()

    @property
    def embedding_text(self):

        return (
            f"Source: {self.source}\n"
            f"Lines: {self.start_line}-{self.end_line}\n\n"
            f"{self.content}"
        )


class DocumentChunker:

    def __init__(
        self,
        max_lines=40,
        overlap=10,
        max_bytes=4096,
    ):

        if max_lines < 1:
            raise ValueError("Invalid maximum lines.")

        if not 0 <= overlap < max_lines:
            raise ValueError("Invalid overlap.")

        if max_bytes < 1:
            raise ValueError("Invalid byte limit.")

        self.max_lines = max_lines
        self.overlap = overlap
        self.max_bytes = max_bytes

    def split(self, source, content):

        if not content.strip():
            return []

        lines = content.splitlines(keepends=True)

        chunks = []
        start = 0

        while start < len(lines):

            end = start
            size = 0

            while (
                end < len(lines)
                and end - start < self.max_lines
            ):

                line_size = len(
                    lines[end].encode("utf-8")
                )

                if line_size > self.max_bytes:
                    raise ValueError(
                        f"Oversized line in {source}: "
                        f"{end + 1}"
                    )

                if size + line_size > self.max_bytes:
                    break

                size += line_size
                end += 1

            chunk_content = "".join(
                lines[start:end]
            )

            if chunk_content.strip():

                chunks.append(
                    DocumentChunk(
                        source=source,
                        start_line=start + 1,
                        end_line=end,
                        content=chunk_content,
                    )
                )

            if end == len(lines):
                break

            start = max(
                start + 1,
                end - self.overlap,
            )

        return chunks


if __name__ == "__main__":

    from pathlib import Path

    source = "ai/analyst.py"

    content = Path(source).read_text(
        encoding="utf-8-sig"
    )

    chunker = DocumentChunker()

    chunks = chunker.split(source, content)

    print("\nDOCUMENT CHUNKING")
    print("=" * 60)
    print("Source:", source)
    print("Total lines:", len(content.splitlines()))
    print("Total chunks:", len(chunks))

    for chunk in chunks:

        print(
            f"\n{chunk.document_id} | "
            f"{len(chunk.content.encode('utf-8'))} bytes"
        )

        print(
            "Hash:",
            chunk.content_hash[:16],
        )

    if chunks:

        print("\nFIRST CHUNK PREVIEW")
        print("=" * 60)
        print(chunks[0].embedding_text)
