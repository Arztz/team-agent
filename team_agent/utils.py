"""Utility functions for Team Agent Memory System."""

import os
import sys
from datetime import datetime, date
from pathlib import Path
from typing import Optional


def get_memory_path() -> Path:
    """Get the memory directory path."""
    # Check environment variable first
    env_path = os.environ.get("TEAM_AGENT_MEMORY_PATH")
    if env_path:
        return Path(env_path)

    # Look for .team-agent in current directory or parents
    current = Path.cwd()

    # Check current directory
    memory_path = current / ".team-agent" / "memory"
    if memory_path.exists():
        return memory_path

    # Walk up the tree
    for parent in current.parents:
        memory_path = parent / ".team-agent" / "memory"
        if memory_path.exists():
            return memory_path

    # Default to current directory structure
    return current / ".team-agent" / "memory"


def generate_session_id(dt: Optional[date] = None) -> str:
    """Generate a session ID in YYYY-MM-DD-### format."""
    if dt is None:
        dt = date.today()

    date_str = dt.isoformat()

    # Count existing sessions for this date
    events_dir = get_memory_path() / "events"

    session_count = 1
    event_file = events_dir / f"{dt.isoformat()}.jsonl"
    if event_file.exists():
        try:
            with open(event_file, "r", encoding="utf-8") as f:
                session_count = sum(1 for line in f if line.strip()) + 1
        except Exception:
            pass

    return f"{date_str}-{session_count:03d}"


def get_project_name() -> str:
    """Get the project name."""
    # Check for known project markers
    markers = [
        "pyproject.toml",
        "package.json",
        "Cargo.toml",
        "go.mod",
        "pom.xml",
    ]

    current = Path.cwd()
    for parent in [current] + list(current.parents):
        for marker in markers:
            if (parent / marker).exists():
                return parent.name

    # Default to current directory name
    return current.name


def format_timestamp(timestamp: str) -> str:
    """Format an ISO timestamp to readable string."""
    try:
        dt = datetime.fromisoformat(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return timestamp


def truncate_text(text: str, max_length: int = 100) -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def ensure_dir(path: Path) -> None:
    """Ensure a directory exists."""
    path.mkdir(parents=True, exist_ok=True)


def read_file(path: Path) -> Optional[str]:
    """Read a file, return None if not found."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def write_file(path: Path, content: str) -> None:
    """Write content to a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def append_file(path: Path, content: str) -> None:
    """Append content to a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(content)


def get_memory_stats() -> dict:
    """Get memory system statistics."""
    memory_path = get_memory_path()

    stats = {
        "memory_path": str(memory_path),
        "exists": memory_path.exists(),
        "event_files": 0,
        "session_files": 0,
    }

    if not memory_path.exists():
        return stats

    # Count event files
    events_dir = memory_path / "events"
    if events_dir.exists():
        stats["event_files"] = len(list(events_dir.glob("*.jsonl")))

    # Count session files
    sessions_dir = memory_path / "sessions"
    if sessions_dir.exists():
        stats["session_files"] = len(list(sessions_dir.glob("*.md")))

    return stats


def parse_args() -> dict:
    """Parse command line arguments."""
    args = {}
    current_key = None

    for arg in sys.argv[1:]:
        if arg.startswith("--"):
            current_key = arg[2:].replace("-", "_")
            args[current_key] = True
        elif current_key:
            args[current_key] = arg
            current_key = None
        else:
            if "positional" not in args:
                args["positional"] = []
            args["positional"].append(arg)

    return args
