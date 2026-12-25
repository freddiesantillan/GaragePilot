
"""Persistent task history for GaragePilot agents."""

import json
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from agents.task import Task, TaskResult


DEFAULT_DB = Path(__file__).resolve().parent / "memory.db"


class AgentMemory:
    REVIEW_FIELDS = {
        "verification_status",
        "verification_evidence",
        "verified_at",
        "verified_by",
    }

    def __init__(self, db_path: str | Path = DEFAULT_DB):
        self.db_path = Path(db_path)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS task_history (
                        task_id TEXT PRIMARY KEY,
                        agent_id TEXT NOT NULL,
                        instruction TEXT NOT NULL,
                        files TEXT NOT NULL,
                        status TEXT NOT NULL,
                        output TEXT NOT NULL,
                        performance TEXT NOT NULL,
                        error TEXT,
                        created_at TEXT NOT NULL,
                        completed_at TEXT NOT NULL
                    )
                """)

    def save(self, task: Task, result: TaskResult):
        """Persist a completed or failed assignment."""

        if task.task_id != result.task_id:
            raise ValueError("Task and result IDs do not match.")

        performance = dict(result.performance)

        # Prevent generated results from granting themselves
        # verified status.
        for field in self.REVIEW_FIELDS:
            performance.pop(field, None)

        performance["verification_status"] = "unverified"

        with closing(self.connect()) as connection:
            with connection:
                connection.execute("""
                    INSERT INTO task_history (
                        task_id,
                        agent_id,
                        instruction,
                        files,
                        status,
                        output,
                        performance,
                        error,
                        created_at,
                        completed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    task.task_id,
                    result.agent_id,
                    task.instruction,
                    json.dumps(task.files),
                    result.status,
                    result.output,
                    json.dumps(performance),
                    result.error,
                    task.created_at,
                    result.completed_at,
                ))

    @staticmethod
    def decode(row):
        record = dict(row)
        record["files"] = json.loads(record["files"])
        record["performance"] = json.loads(
            record["performance"]
        )

        record["performance"].setdefault(
            "verification_status",
            "unverified",
        )

        return record

    def get_task(self, task_id: str):
        """Retrieve an individual historical assignment."""

        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT * FROM task_history WHERE task_id = ?",
                (task_id,),
            ).fetchone()

        return self.decode(row) if row else None

    def recent_tasks(self, limit: int = 10):
        """Retrieve the most recent assignments."""

        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100.")

        with closing(self.connect()) as connection:
            rows = connection.execute("""
                SELECT * FROM task_history
                ORDER BY completed_at DESC, task_id DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [self.decode(row) for row in rows]

    def review_task(
        self,
        task_id: str,
        *,
        approved: bool,
        evidence: str,
        reviewer: str,
    ):
        """Record an explicit review of a historical response."""

        if type(approved) is not bool:
            raise ValueError("Approved must be a boolean.")

        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Review evidence is required.")

        if not isinstance(reviewer, str) or not reviewer.strip():
            raise ValueError("Reviewer identity is required.")

        with closing(self.connect()) as connection:
            with connection:
                connection.execute("BEGIN IMMEDIATE")

                row = connection.execute(
                    """
                    SELECT * FROM task_history
                    WHERE task_id = ?
                    """,
                    (task_id,),
                ).fetchone()

                if row is None:
                    raise KeyError("Task does not exist.")

                record = self.decode(row)
                performance = record["performance"]

                if approved:
                    if record["status"] != "completed":
                        raise ValueError(
                            "Failed tasks cannot be verified."
                        )

                    if performance.get("response_valid") is not True:
                        raise ValueError(
                            "Response must pass validation "
                            "before verification."
                        )

                    if not record["output"].strip():
                        raise ValueError(
                            "Empty responses cannot be verified."
                        )

                performance.update({
                    "verification_status": (
                        "verified" if approved else "rejected"
                    ),
                    "verification_evidence": evidence.strip(),
                    "verified_by": reviewer.strip(),
                    "verified_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                })

                connection.execute("""
                    UPDATE task_history
                    SET performance = ?
                    WHERE task_id = ?
                """, (
                    json.dumps(performance),
                    task_id,
                ))

        return self.get_task(task_id)
