"""Event logging system for Team Agent Memory."""

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Any


# Event types
class EventType:
    """System-defined event types."""

    FILE_CREATED = "file_created"
    FILE_CHANGED = "file_changed"
    FILE_DELETED = "file_deleted"
    DECISION_MADE = "decision_made"
    ERROR_RESOLVED = "error_resolved"
    CONTEXT_SHARED = "context_shared"
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    CUSTOM = "custom"


@dataclass
class Event:
    """
    Core event structure.

    Attributes:
        event_id: Unique identifier for this event
        session_id: Session identifier (YYYY-MM-DD-### format)
        agent_id: Agent identifier
        timestamp: ISO timestamp
        event_type: Type of event
        payload: Event-specific data
    """

    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    agent_id: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    event_type: str = EventType.CUSTOM
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert event to dictionary."""
        return asdict(self)

    def to_json(self) -> str:
        """Convert event to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, data: dict) -> "Event":
        """Create event from dictionary."""
        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> "Event":
        """Create event from JSON string."""
        return cls.from_dict(json.loads(json_str))


class EventLogger:
    """
    Handles event logging to JSONL storage.

    Storage format: One file per day (YYYY-MM-DD.jsonl)
    Each line is a JSON event.
    """

    def __init__(self, events_dir: Path):
        """
        Initialize the event logger.

        Args:
            events_dir: Directory to store event files
        """
        self.events_dir = Path(events_dir)
        self.events_dir.mkdir(parents=True, exist_ok=True)

    def _get_event_file(self, dt: Optional[date] = None) -> Path:
        """Get the event file path for a given date."""
        if dt is None:
            dt = date.today()
        return self.events_dir / f"{dt.isoformat()}.jsonl"

    def log(self, event: Event) -> str:
        """
        Log an event to storage.

        Args:
            event: Event to log

        Returns:
            Event ID
        """
        event_file = self._get_event_file()

        with open(event_file, "a", encoding="utf-8") as f:
            f.write(event.to_json() + "\n")

        return event.event_id

    def log_event(
        self,
        session_id: str,
        agent_id: str,
        event_type: str,
        payload: dict,
    ) -> str:
        """
        Convenience method to create and log an event.

        Args:
            session_id: Session identifier
            agent_id: Agent identifier
            event_type: Type of event
            payload: Event data

        Returns:
            Event ID
        """
        event = Event(
            session_id=session_id,
            agent_id=agent_id,
            event_type=event_type,
            payload=payload,
        )
        return self.log(event)

    def get_events(
        self,
        session_id: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> list[Event]:
        """
        Get events, optionally filtered by session and/or date range.

        Args:
            session_id: Filter by session ID
            start_date: Start date for filtering
            end_date: End date for filtering

        Returns:
            List of events
        """
        events = []

        # Determine date range
        if start_date is None and end_date is None:
            # Default to today
            dates = [date.today()]
        else:
            if start_date is None:
                start_date = date(2000, 1, 1)
            if end_date is None:
                end_date = date.today()

            # Generate all dates in range
            dates = []
            current = start_date
            while current <= end_date:
                dates.append(current)
                # Go to next day
                if current.month == 12:
                    current = date(current.year + 1, 1, 1)
                else:
                    next_month = current.month + 1
                    next_year = current.year
                    # Handle days
                    max_day = 28  # Safe for all months
                    day = min(current.day, max_day)
                    current = date(next_year, next_month, day)

        for dt in dates:
            event_file = self._get_event_file(dt)
            if not event_file.exists():
                continue

            with open(event_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = Event.from_json(line)

                        # Apply filters
                        if session_id and event.session_id != session_id:
                            continue

                        events.append(event)
                    except json.JSONDecodeError:
                        continue

        return events

    def get_events_by_agent(
        self,
        agent_id: str,
        limit: int = 100,
    ) -> list[Event]:
        """
        Get events for a specific agent.

        Args:
            agent_id: Agent identifier
            limit: Maximum number of events to return

        Returns:
            List of events
        """
        events = []

        # Get events from last 30 days
        end_date = date.today()
        start_date = date(
            end_date.year, end_date.month - 1 if end_date.month > 1 else 12, 1
        )

        all_events = self.get_events(start_date=start_date, end_date=end_date)

        for event in all_events:
            if event.agent_id == agent_id:
                events.append(event)
                if len(events) >= limit:
                    break

        return events

    def get_recent_events(self, limit: int = 50) -> list[Event]:
        """
        Get most recent events across all sessions.

        Args:
            limit: Maximum number of events to return

        Returns:
            List of events, most recent first
        """
        events = []

        # Get today's file first, then go backwards
        for dt in self._get_recent_dates(limit):
            event_file = self._get_event_file(dt)
            if not event_file.exists():
                continue

            with open(event_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = Event.from_json(line)
                        events.append(event)
                        if len(events) >= limit:
                            return events
                    except json.JSONDecodeError:
                        continue

        return events

    def _get_recent_dates(self, count: int) -> list[date]:
        """Get the most recent N dates."""
        dates = []
        current = date.today()

        for _ in range(count):
            dates.append(current)
            # Go to previous day
            if current.day == 1:
                if current.month == 1:
                    current = date(current.year - 1, 12, 31)
                else:
                    current = date(current.year, current.month - 1, 28)
            else:
                current = date(current.year, current.month, current.day - 1)

        return dates

    def get_event_count(self) -> int:
        """Get total event count."""
        count = 0
        for f in self.events_dir.glob("*.jsonl"):
            with open(f, "r", encoding="utf-8") as fp:
                count += sum(1 for line in fp if line.strip())
        return count
