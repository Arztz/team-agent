"""Pytest configuration and shared fixtures."""

import json
import os
import tempfile
from datetime import date, datetime
from pathlib import Path

import pytest

from team_agent.config import Config, ensure_memory_structure
from team_agent.event_logger import Event, EventLogger, EventType
from team_agent.compactor import Compactor
from team_agent.rag.knowledge import KnowledgeRAG, Chunk
from team_agent.rag.graph import (
    GraphRAG,
    Entity,
    Relationship,
    EntityType,
    RelationshipType,
)


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_project(tmp_path):
    """Create a temporary project directory with memory structure."""
    # Create the basic .team-agent structure
    base_path = tmp_path / "test_project"
    base_path.mkdir()
    ensure_memory_structure(base_path)
    yield base_path


@pytest.fixture
def memory_path(temp_project):
    """Get the memory directory path."""
    return temp_project / ".team-agent" / "memory"


@pytest.fixture
def config(temp_project):
    """Create a Config instance."""
    return Config()


@pytest.fixture
def event_logger(memory_path):
    """Create an EventLogger instance."""
    return EventLogger(memory_path / "events")


@pytest.fixture
def compactor(config, event_logger):
    """Create a Compactor instance."""
    return Compactor(config, event_logger)


@pytest.fixture
def knowledge_rag(memory_path):
    """Create a KnowledgeRAG instance."""
    return KnowledgeRAG(memory_path / "index" / "knowledge")


@pytest.fixture
def graph_rag(memory_path):
    """Create a GraphRAG instance."""
    return GraphRAG(memory_path / "index" / "graph")


# =============================================================================
# Sample Events
# =============================================================================


@pytest.fixture
def sample_events():
    """Provide sample events for testing."""
    return [
        Event(
            session_id="2026-04-14-001",
            agent_id="backend-dev",
            event_type=EventType.FILE_CREATED,
            payload={
                "file_path": "src/api/main.py",
                "description": "Created main API file",
            },
        ),
        Event(
            session_id="2026-04-14-001",
            agent_id="backend-dev",
            event_type=EventType.DECISION_MADE,
            payload={
                "decision": "Use FastAPI for REST endpoints",
                "rationale": "Better performance",
            },
        ),
        Event(
            session_id="2026-04-14-001",
            agent_id="backend-dev",
            event_type=EventType.ERROR_RESOLVED,
            payload={
                "error": "Import error in main.py",
                "resolution": "Added missing import",
            },
        ),
        Event(
            session_id="2026-04-14-001",
            agent_id="frontend-dev",
            event_type=EventType.FILE_CREATED,
            payload={
                "file_path": "src/ui/App.js",
                "description": "Created main React app",
            },
        ),
        Event(
            session_id="2026-04-14-001",
            agent_id="frontend-dev",
            event_type=EventType.CONTEXT_SHARED,
            payload={
                "summary": "Shared API endpoint specs",
                "shared_with": "backend-dev",
            },
        ),
        Event(
            session_id="2026-04-14-002",
            agent_id="backend-dev",
            event_type=EventType.FILE_CHANGED,
            payload={
                "file_path": "src/api/main.py",
                "changes": "Added /health endpoint",
            },
        ),
        Event(
            session_id="2026-04-14-002",
            agent_id="test-agent",
            event_type=EventType.TASK_COMPLETED,
            payload={"task": "Write unit tests", "coverage": "85%"},
        ),
        Event(
            session_id="2026-04-14-002",
            agent_id="backend-dev",
            event_type=EventType.FILE_DELETED,
            payload={"file_path": "src/api/old_main.py"},
        ),
    ]


@pytest.fixture
def sample_events_today():
    """Provide sample events for the current date."""
    today = date.today().isoformat()
    return [
        Event(
            session_id=f"{today}-001",
            agent_id="test-agent",
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "test.py", "description": "Test file"},
        ),
    ]
