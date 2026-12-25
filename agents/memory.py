
"""Persistent task history for GaragePilot agents."""

import json
import sqlite3

from contextlib import closing
from pathlib import Path

from agents.task import Task, TaskResult


DEFAULT_DB = Path(__file__).resolve().parent / "memory.db"


class AgentMemory:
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
                    json.dumps(result.performance),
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
