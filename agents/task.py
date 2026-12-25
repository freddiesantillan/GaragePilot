
"""Standard task and result structures for GaragePilot agents."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class Task:
    instruction: str
    files: tuple[str, ...] = ()
    task_id: str = field(
        default_factory=lambda: str(uuid4())
    )
    created_at: str = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        ).isoformat()
    )
    verification_target: str | None = None


@dataclass
class TaskResult:
    task_id: str
    agent_id: str
    status: str
    output: str = ""
    performance: dict = field(default_factory=dict)
    error: str | None = None
    completed_at: str = field(
        default_factory=lambda: datetime.now(
            timezone.utc
        ).isoformat()
    )
