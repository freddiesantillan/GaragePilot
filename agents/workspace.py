
"""Restricted, read-only workspace access for GaragePilot agents."""

from pathlib import Path


class Workspace:
    ALLOWED_SUFFIXES = {".py", ".md", ".sql"}
    BLOCKED_DIRECTORIES = {
        ".git", ".venv", "__pycache__", "secrets", "credentials"
    }
    BLOCKED_NAMES = {
        "secrets.py", "credentials.py", "config.py", "settings.py"
    }
    MAX_FILE_BYTES = 8192

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

        if not self.root.is_dir():
            raise ValueError("Workspace directory does not exist.")

    def read_file(self, relative_path: str) -> str:
        """Read an approved file inside the project workspace."""

        requested = Path(relative_path)

        if requested.anchor or ".." in requested.parts:
            raise PermissionError("Unsafe file path.")

        path = (self.root / requested).resolve()

        if not path.is_relative_to(self.root):
            raise PermissionError("Access outside workspace denied.")

        relative = path.relative_to(self.root)

        for parts in (requested.parts, relative.parts):
            if any(
                part.startswith(".")
                or part.lower() in self.BLOCKED_DIRECTORIES
                for part in parts
            ):
                raise PermissionError("Restricted path.")

        if path.name.lower() in self.BLOCKED_NAMES:
            raise PermissionError("Restricted file.")

        if path.suffix.lower() not in self.ALLOWED_SUFFIXES:
            raise PermissionError("File type not permitted.")

        if not path.is_file():
            raise FileNotFoundError(relative_path)

        with path.open("rb") as file:
            content = file.read(self.MAX_FILE_BYTES + 1)

        if len(content) > self.MAX_FILE_BYTES:
            raise ValueError("File exceeds maximum permitted size.")

        return content.decode("utf-8-sig")
