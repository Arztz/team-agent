"""Unit tests for EventLogger module."""

import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from team_agent.event_logger import Event, EventLogger, EventType


class TestEventType:
    """Tests for EventType class."""

    def test_all_event_types_defined(self):
        """Test all expected event types are defined."""
        assert EventType.FILE_CREATED == "file_created"
        assert EventType.FILE_CHANGED == "file_changed"
        assert EventType.FILE_DELETED == "file_deleted"
        assert EventType.DECISION_MADE == "decision_made"
        assert EventType.ERROR_RESOLVED == "error_resolved"
        assert EventType.CONTEXT_SHARED == "context_shared"
        assert EventType.TASK_STARTED == "task_started"
        assert EventType.TASK_COMPLETED == "task_completed"
        assert EventType.CUSTOM == "custom"


class TestEvent:
    """Tests for Event class."""

    def test_defaults(self):
        """Test default values."""
        event = Event()

        assert event.event_id
        assert event.session_id == ""
        assert event.agent_id == ""
        assert event.timestamp
        assert event.event_type == EventType.CUSTOM
        assert event.payload == {}

    def test_custom_values(self):
        """Test custom values."""
        event = Event(
            session_id="2026-04-14-001",
            agent_id="test-agent",
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "test.py"},
        )

        assert event.session_id == "2026-04-14-001"
        assert event.agent_id == "test-agent"
        assert event.event_type == "file_created"
        assert event.payload == {"file_path": "test.py"}

    def test_to_dict(self):
        """Test dictionary conversion."""
        event = Event(
            session_id="test-session",
            agent_id="test-agent",
            event_type=EventType.DECISION_MADE,
            payload={"decision": "Use Python"},
        )

        d = event.to_dict()

        assert isinstance(d, dict)
        assert d["session_id"] == "test-session"
        assert d["agent_id"] == "test-agent"
        assert d["event_type"] == "decision_made"
        assert d["payload"] == {"decision": "Use Python"}

    def test_to_json(self):
        """Test JSON conversion."""
        event = Event(
            session_id="test-session",
            agent_id="test-agent",
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "main.py"},
        )

        json_str = event.to_json()

        # Should be valid JSON
        parsed = json.loads(json_str)
        assert parsed["session_id"] == "test-session"

    def test_from_dict(self):
        """Test creating from dictionary."""
        data = {
            "event_id": "test-123",
            "session_id": "session-1",
            "agent_id": "agent-1",
            "timestamp": "2026-04-14T10:00:00",
            "event_type": "file_created",
            "payload": {"file": "test.py"},
        }

        event = Event.from_dict(data)

        assert event.event_id == "test-123"
        assert event.session_id == "session-1"
        assert event.agent_id == "agent-1"
        assert event.event_type == "file_created"
        assert event.payload == {"file": "test.py"}

    def test_from_json(self):
        """Test creating from JSON string."""
        json_str = json.dumps(
            {
                "event_id": "abc-123",
                "session_id": "session-1",
                "agent_id": "agent-1",
                "timestamp": "2026-04-14T10:00:00",
                "event_type": "error_resolved",
                "payload": {"error": "bug", "resolution": "fixed"},
            }
        )

        event = Event.from_json(json_str)

        assert event.event_id == "abc-123"
        assert event.event_type == "error_resolved"
        assert event.payload["error"] == "bug"


class TestEventLogger:
    """Tests for EventLogger class."""

    def test_init_creates_directory(self, tmp_path):
        """Test that initialization creates events directory."""
        events_dir = tmp_path / "events"

        logger = EventLogger(events_dir)

        assert events_dir.exists()
        assert events_dir.is_dir()

    def test_log_event(self, event_logger, sample_events_today):
        """Test logging a single event."""
        event = sample_events_today[0]

        event_id = event_logger.log(event)

        assert event_id == event.event_id

    def test_log_event_saves_to_file(self, event_logger, sample_events_today):
        """Test that events are saved to the correct file."""
        event = sample_events_today[0]

        event_logger.log(event)

        # Check the file was created
        event_file = event_logger._get_event_file()
        assert event_file.exists()

        # Check the content
        with open(event_file, "r") as f:
            lines = [line for line in f if line.strip()]
            assert len(lines) == 1

            saved_event = Event.from_json(lines[0])
            assert saved_event.session_id == event.session_id
            assert saved_event.event_type == event.event_type

    def test_log_event_convenience_method(self, event_logger):
        """Test log_event convenience method."""
        event_id = event_logger.log_event(
            session_id="2026-04-14-001",
            agent_id="test-agent",
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "test.py"},
        )

        assert event_id

    def test_get_events_empty(self, event_logger):
        """Test getting events from empty store."""
        events = event_logger.get_events()

        assert events == []

    def test_get_events_today(self, event_logger, sample_events):
        """Test getting events for today."""
        for event in sample_events:
            event_logger.log(event)

        events = event_logger.get_events()

        assert len(events) == len(sample_events)

    def test_get_events_by_session(self, event_logger, sample_events):
        """Test filtering events by session."""
        for event in sample_events:
            event_logger.log(event)

        events = event_logger.get_events(session_id="2026-04-14-001")

        assert all(e.session_id == "2026-04-14-001" for e in events)
        assert len(events) == 5  # 5 events in session 001

    def test_get_events_by_date_range(self, event_logger, sample_events):
        """Test filtering events by date range."""
        for event in sample_events:
            event_logger.log(event)

        start = date.today()
        end = date.today()

        events = event_logger.get_events(start_date=start, end_date=end)

        assert len(events) > 0

    def test_get_events_by_agent(self, event_logger, sample_events):
        """Test filtering events by agent."""
        for event in sample_events:
            event_logger.log(event)

        events = event_logger.get_events_by_agent("backend-dev")

        assert all(e.agent_id == "backend-dev" for e in events)

    def test_get_events_by_agent_with_limit(self, event_logger, sample_events):
        """Test agent filter with limit."""
        for event in sample_events:
            event_logger.log(event)

        events = event_logger.get_events_by_agent("backend-dev", limit=2)

        assert len(events) <= 2

    def test_get_recent_events(self, event_logger, sample_events):
        """Test getting recent events."""
        for event in sample_events:
            event_logger.log(event)

        events = event_logger.get_recent_events(limit=3)

        assert len(events) <= 3

    def test_get_event_count(self, event_logger, sample_events):
        """Test getting total event count."""
        for event in sample_events[:3]:
            event_logger.log(event)

        count = event_logger.get_event_count()

        assert count == 3

    def test_get_event_count_empty(self, event_logger):
        """Test count from empty store."""
        count = event_logger.get_event_count()

        assert count == 0

    def test_multiple_events_same_session(self, event_logger):
        """Test logging multiple events to same session."""
        session_id = "2026-04-14-001"

        for i in range(5):
            event_logger.log_event(
                session_id=session_id,
                agent_id="agent-1",
                event_type=EventType.CUSTOM,
                payload={"index": i},
            )

        events = event_logger.get_events(session_id=session_id)

        assert len(events) == 5


class TestEventLoggerEdgeCases:
    """Tests for edge cases in EventLogger."""

    def test_get_events_invalid_json(self, tmp_path, event_logger):
        """Test handling of invalid JSON in event file."""
        # Write invalid JSON to the file
        event_file = event_logger._get_event_file()
        with open(event_file, "w") as f:
            f.write("not valid json\n")

        # Should return empty list, not raise
        events = event_logger.get_events()

        assert events == []

    def test_get_events_empty_lines(self, tmp_path, event_logger):
        """Test handling of empty lines in event file."""
        event_file = event_logger._get_event_file()
        with open(event_file, "w") as f:
            f.write(
                '{"event_id": "1", "session_id": "s", "agent_id": "a", "timestamp": "t", "event_type": "custom", "payload": {}}\n'
            )
            f.write("\n")
            f.write(
                '{"event_id": "2", "session_id": "s", "agent_id": "a", "timestamp": "t", "event_type": "custom", "payload": {}}\n'
            )

        events = event_logger.get_events()

        assert len(events) == 2

    def test_nonexistent_date_file(self, event_logger):
        """Test getting events for a date with no file."""
        # Use a far future date
        future_date = date(2099, 12, 31)

        events = event_logger.get_events(
            start_date=future_date,
            end_date=future_date,
        )

        assert events == []
