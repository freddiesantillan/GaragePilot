
"""Safe repository discovery for GaragePilot agents."""

import subprocess
from pathlib import Path


class RepositoryScanner:

    ALLOWED_SUFFIXES = {
        ".py",
        ".md",
        ".sql",
    }

    ALLOWED_DIRECTORIES = {
        "agents",
        "ai",
        "analytics",
        "dashboard",
        "docs",
        "simulator",
        "tests",
    }

    BLOCKED_DIRECTORIES = {
        ".git",
        ".venv",
        "__pycache__",
        "secrets",
        "credentials",
    }

    BLOCKED_NAMES = {
        "secrets.py",
        "credentials.py",
        "config.py",
        "settings.py",
    }

    MAX_FILE_BYTES = 128 * 1024

    def __init__(self, root):

        self.root = Path(root).resolve()

        if not self.root.is_dir():
            raise ValueError(
                "Repository directory does not exist."
            )

    def tracked_files(self):

        result = subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "ls-files",
                "-z",
            ],
            capture_output=True,
            check=True,
            timeout=15,
        )

        return [
            name
            for name in result.stdout.decode(
                "utf-8"
            ).split("\0")
            if name
        ]

    def is_allowed(self, filename):

        relative = Path(filename)

        if relative.anchor or ".." in relative.parts:
            return False

        if not relative.parts:
            return False

        if relative.suffix.lower() not in self.ALLOWED_SUFFIXES:
            return False

        if any(
            part.startswith(".")
            or part.lower() in self.BLOCKED_DIRECTORIES
            for part in relative.parts
        ):
            return False

        if relative.name.lower() in self.BLOCKED_NAMES:
            return False

        if filename != "README.md":
            if relative.parts[0] not in self.ALLOWED_DIRECTORIES:
                return False

        path = self.root / relative

        if path.is_symlink():
            return False

        resolved = path.resolve()

        if not resolved.is_relative_to(self.root):
            return False

        if resolved != path:
            return False

        if not resolved.is_file():
            return False

        if resolved.stat().st_size > self.MAX_FILE_BYTES:
            return False

        return True

    def scan(self):

        return sorted({
            filename
            for filename in self.tracked_files()
            if self.is_allowed(filename)
        })


if __name__ == "__main__":

    scanner = RepositoryScanner(".")

    files = scanner.scan()

    print("\nREPOSITORY SCAN")
    print("=" * 60)

    total_bytes = 0

    for filename in files:

        path = scanner.root / filename
        size = path.stat().st_size

        total_bytes += size

        print(f"{size:>8,} bytes | {filename}")

    print("\nSCAN SUMMARY")
    print("=" * 60)
    print("Candidate files:", len(files))
    print("Total bytes:", f"{total_bytes:,}")
    print("Total KB:", round(total_bytes / 1024, 2))
