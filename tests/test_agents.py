
"""Automated tests for GaragePilot agent permissions."""

import pytest

from agents.workspace import Workspace


@pytest.fixture
def workspace(tmp_path):
    (tmp_path / "example.py").write_text(
        "print('Hello')", encoding="utf-8"
    )

    (tmp_path / ".env").write_text(
        "TEST_SECRET=example", encoding="utf-8"
    )

    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text(
        "test config", encoding="utf-8"
    )

    (tmp_path / "config.py").write_text(
        "PASSWORD = 'example'", encoding="utf-8"
    )

    (tmp_path / "data.db").write_bytes(b"test database")

    (tmp_path / "large.py").write_text(
        "x" * 9000, encoding="utf-8"
    )

    return Workspace(tmp_path)


def test_read_allowed_file(workspace):
    assert workspace.read_file("example.py") == "print('Hello')"


def test_block_path_traversal(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file("../example.py")


def test_block_absolute_path(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file(str(workspace.root / "example.py"))


def test_block_env_file(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file(".env")


def test_block_git_directory(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file(".git/config")


def test_block_sensitive_python_file(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file("config.py")


def test_block_database_file(workspace):
    with pytest.raises(PermissionError):
        workspace.read_file("data.db")


def test_block_oversized_file(workspace):
    with pytest.raises(ValueError):
        workspace.read_file("large.py")


def test_missing_file(workspace):
    with pytest.raises(FileNotFoundError):
        workspace.read_file("missing.py")


def test_invalid_workspace(tmp_path):
    with pytest.raises(ValueError):
        Workspace(tmp_path / "nonexistent")

from agents.developer import DeveloperAgent
from agents.task import Task


def test_developer_success(workspace, monkeypatch):
    def fake_ai(prompt, **kwargs):
        assert "print('Hello')" in prompt
        assert kwargs["model"] == "qwen3:8b"
        kwargs["metrics"]["output_tokens"] = 10
        return "Analysis completed."

    monkeypatch.setattr("agents.developer.ask_ai", fake_ai)

    agent = DeveloperAgent(workspace)
    task = Task(
        instruction="Analyze this file.",
        files=("example.py",),
    )

    result = agent.run(task)

    assert result.status == "completed"
    assert result.task_id == task.task_id
    assert result.agent_id == "GP-DEV-01"
    assert result.output == "Analysis completed."
    assert result.performance["output_tokens"] == 10


def test_developer_empty_instruction(workspace):
    agent = DeveloperAgent(workspace)
    result = agent.run(Task(instruction=""))

    assert result.status == "failed"
    assert result.error is not None


def test_developer_restricted_file(workspace):
    agent = DeveloperAgent(workspace)

    result = agent.run(
        Task(
            instruction="Analyze this file.",
            files=(".env",),
        )
    )

    assert result.status == "failed"
    assert result.error is not None


def test_developer_context_limit(workspace):
    agent = DeveloperAgent(workspace)
    result = agent.run(Task(instruction="x" * 9000))

    assert result.status == "failed"
    assert "context budget" in result.error


def test_developer_ai_failure(workspace, monkeypatch):
    def failing_ai(*args, **kwargs):
        raise ConnectionError("Ollama unavailable")

    monkeypatch.setattr("agents.developer.ask_ai", failing_ai)

    agent = DeveloperAgent(workspace)
    result = agent.run(Task(instruction="Analyze project."))

    assert result.status == "failed"
    assert "Ollama unavailable" in result.error


def test_unique_task_ids():
    first = Task(instruction="First assignment")
    second = Task(instruction="Second assignment")

    assert first.task_id != second.task_id
