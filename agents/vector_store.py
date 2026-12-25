
"""Persistent semantic knowledge index for GaragePilot."""

import hashlib
import json
import sqlite3

from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone

from agents.embeddings import (
    EmbeddingClient,
    cosine_similarity,
)


DEFAULT_DB = (
    Path(__file__).resolve().parent / "vectors.db"
)


class VectorStore:

    def __init__(
        self,
        db_path=DEFAULT_DB,
        client=None,
    ):
        self.db_path = Path(db_path)
        self.client = client or EmbeddingClient()
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(
            self.db_path,
            timeout=10,
        )
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS documents (
                        document_id TEXT PRIMARY KEY,
                        source TEXT NOT NULL,
                        content TEXT NOT NULL,
                        content_hash TEXT NOT NULL,
                        embedding TEXT NOT NULL,
                        model TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                """)

    def add(self, document_id, source, content):

        if not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        if not content.strip():
            raise ValueError("Content cannot be empty.")

        content_hash = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        with closing(self.connect()) as connection:
            existing = connection.execute("""
                SELECT content_hash, model, source
                FROM documents
                WHERE document_id = ?
            """, (document_id,)).fetchone()

        if (
            existing
            and existing["content_hash"] == content_hash
            and existing["model"] == self.client.MODEL
            and existing["source"] == source
        ):
            return False

        vector = self.client.embed(content)

        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    INSERT INTO documents (
                        document_id,
                        source,
                        content,
                        content_hash,
                        embedding,
                        model,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(document_id)
                    DO UPDATE SET
                        source = excluded.source,
                        content = excluded.content,
                        content_hash = excluded.content_hash,
                        embedding = excluded.embedding,
                        model = excluded.model,
                        updated_at = excluded.updated_at
                """, (
                    document_id,
                    source,
                    content,
                    content_hash,
                    json.dumps(vector),
                    self.client.MODEL,
                    datetime.now(timezone.utc).isoformat(),
                ))

        return True

    def search(self, query, limit=5, *, repository_only=False):

        if not 1 <= limit <= 20:
            raise ValueError(
                "Limit must be between 1 and 20."
            )

        query_vector = self.client.embed(
            query,
            query=True,
        )

        with closing(self.connect()) as connection:
            rows = connection.execute("""
                SELECT document_id, source,
                       content, embedding
                FROM documents
                WHERE model = ?
AND (? = 0 OR document_id LIKE 'repo:%')
""", (
    self.client.MODEL,
    int(repository_only),
)).fetchall()

        results = []

        for row in rows:
            vector = json.loads(row["embedding"])

            score = cosine_similarity(
                query_vector,
                vector,
            )

            results.append({
                "document_id": row["document_id"],
                "source": row["source"],
                "content": row["content"],
                "score": score,
            })

        results.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return results[:limit]

    def count(self):
        with closing(self.connect()) as connection:
            return connection.execute(
                "SELECT COUNT(*) FROM documents"
            ).fetchone()[0]

    def delete(self, document_id):
        with closing(self.connect()) as connection:
            with connection:
                cursor = connection.execute("""
                    DELETE FROM documents
                    WHERE document_id = ?
                """, (document_id,))

                return cursor.rowcount > 0

    def source_documents(self, source):
        """List indexed document IDs for a source."""

        with closing(self.connect()) as connection:

            rows = connection.execute("""
                SELECT document_id
                FROM documents
                WHERE source = ?
                ORDER BY document_id
            """, (source,)).fetchall()

        return [
            row["document_id"]
            for row in rows
        ]

    def prune_source(self, source, active_ids):
        """Remove obsolete repository chunks."""

        active_ids = set(active_ids)

        with closing(self.connect()) as connection:
            with connection:

                rows = connection.execute("""
                    SELECT document_id
                    FROM documents
                    WHERE source = ?
                """, (source,)).fetchall()

                obsolete = [
                    row["document_id"]
                    for row in rows
                    if row["document_id"].startswith("repo:")
                    and row["document_id"] not in active_ids
                ]

                connection.executemany("""
                    DELETE FROM documents
                    WHERE document_id = ?
                    AND source = ?
                """, [
                    (document_id, source)
                    for document_id in obsolete
                ])

        return len(obsolete)
