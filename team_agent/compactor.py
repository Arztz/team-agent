"""Session compaction system - converts events to markdown summaries."""

from datetime import datetime
from pathlib import Path
from typing import Optional

from team_agent.config import Config
from team_agent.event_logger import Event, EventLogger, EventType


class Compactor:
    """
    Compacts session events into markdown summaries.

    Process:
    1. Fetch events for a session
    2. Group by type
    3. Generate markdown summary
    4. Save to sessions/
    """

    def __init__(self, config: Config, event_logger: EventLogger):
        """
        Initialize the compactor.

        Args:
            config: Configuration
            event_logger: Event logger instance
        """
        self.config = config
        self.event_logger = event_logger
        self.sessions_dir = config.sessions_dir

    def compact_session(self, session_id: str) -> Optional[Path]:
        """
        Compact all events for a session into a markdown file.

        Args:
            session_id: Session to compact

        Returns:
            Path to the generated markdown file, or None if no events
        """
        events = self.event_logger.get_events(session_id=session_id)

        if not events:
            return None

        # Generate markdown content
        content = self._events_to_markdown(session_id, events)

        # Write to file
        output_file = self.sessions_dir / f"{session_id}.md"
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)

        return output_file

    def _events_to_markdown(self, session_id: str, events: list[Event]) -> str:
        """Convert events to markdown summary."""
        lines = [
            f"# Session {session_id}",
            "",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"**Event Count:** {len(events)}",
            "",
            "---",
            "",
            "## Summary",
            "",
        ]

        # Group events by type
        events_by_type: dict[str, list[Event]] = {}
        for event in events:
            if event.event_type not in events_by_type:
                events_by_type[event.event_type] = []
            events_by_type[event.event_type].append(event)

        # Add summary section
        event_types = sorted(events_by_type.keys())
        for event_type in event_types:
            type_events = events_by_type[event_type]
            lines.append(f"- **{event_type}**: {len(type_events)} event(s)")

        lines.extend(["", "## Events", ""])

        # Add event details grouped by type
        for event_type in event_types:
            type_events = events_by_type[event_type]
            lines.append(f"### {event_type}")
            lines.append("")

            for event in type_events:
                lines.append(f"**{event.timestamp}** (`{event.event_id[:8]}`)")
                lines.append("")

                # Format payload
                if event.payload:
                    for key, value in event.payload.items():
                        lines.append(f"- **{key}**: {value}")
                    lines.append("")

            lines.append("---")
            lines.append("")

        # Add agents section
        agents = set(e.agent_id for e in events)
        if agents:
            lines.extend(["", "## Participants", ""])
            for agent in sorted(agents):
                lines.append(f"- {agent}")

        lines.append("")
        return "\n".join(lines)

    def get_session_summary(self, session_id: str) -> Optional[str]:
        """
        Get a compact summary for a session without writing a file.

        Args:
            session_id: Session identifier

        Returns:
            Summary string or None
        """
        events = self.event_logger.get_events(session_id=session_id)

        if not events:
            return None

        # Generate brief summary
        lines = [
            f"# Session {session_id}",
            "",
            f"**Events:** {len(events)}",
            "",
        ]

        # Count by type
        events_by_type: dict[str, int] = {}
        for event in events:
            events_by_type[event.event_type] = (
                events_by_type.get(event.event_type, 0) + 1
            )

        for event_type, count in sorted(events_by_type.items(), key=lambda x: -x[1]):
            lines.append(f"- {event_type}: {count}")

        return "\n".join(lines)

    def get_recent_sessions(self, limit: int = 3) -> list[tuple[str, str]]:
        """
        Get recent session summaries.

        Args:
            limit: Number of recent sessions to return

        Returns:
            List of (session_id, summary_path) tuples
        """
        sessions = []

        # Get all session files sorted by name (newest first)
        if not self.sessions_dir.exists():
            return []

        session_files = sorted(
            self.sessions_dir.glob("*.md"),
            key=lambda x: x.name,
            reverse=True,
        )

        for f in session_files[:limit]:
            session_id = f.stem
            sessions.append((session_id, str(f)))

        return sessions

    def cleanup_old_sessions(self) -> int:
        """
        Remove old session files beyond max_sessions_to_keep.

        Returns:
            Number of sessions removed
        """
        max_keep = self.config.compaction.max_sessions_to_keep

        if not self.sessions_dir.exists():
            return 0

        session_files = sorted(
            self.sessions_dir.glob("*.md"),
            key=lambda x: x.name,
            reverse=True,
        )

        removed = 0
        for f in session_files[max_keep:]:
            f.unlink()
            removed += 1

        return removed

    def compact_all_pending(self) -> int:
        """
        Compact all sessions that haven't been compacted yet.

        Returns:
            Number of sessions compacted
        """
        # Get all unique session IDs from recent events
        events = self.event_logger.get_recent_events(limit=1000)

        session_ids = set(e.session_id for e in events if e.session_id)
        compacted = 0

        for session_id in sorted(session_ids, reverse=True):
            # Check if already compacted
            session_file = self.sessions_dir / f"{session_id}.md"
            if not session_file.exists():
                if self.compact_session(session_id):
                    compacted += 1

        return compacted
