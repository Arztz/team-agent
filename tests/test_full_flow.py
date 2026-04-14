"""Integration tests for full memory system flow."""

import json
from datetime import date
from pathlib import Path

import pytest

from team_agent.config import Config, ensure_memory_structure
from team_agent.event_logger import EventLogger, Event, EventType
from team_agent.compactor import Compactor
from team_agent.rag.knowledge import KnowledgeRAG
from team_agent.rag.graph import GraphRAG


class TestFullFlow:
    """Tests for full memory system flow."""

    @pytest.fixture
    def memory_system(self, temp_project):
        """Create initialized memory system."""
        memory_path = temp_project / ".team-agent" / "memory"

        return {
            "project": temp_project,
            "memory_path": memory_path,
            "config": Config.from_project(temp_project),
            "event_logger": EventLogger(memory_path / "events"),
            "knowledge_rag": KnowledgeRAG(memory_path / "index" / "knowledge"),
            "graph_rag": GraphRAG(memory_path / "index" / "graph"),
        }

    def test_log_event_and_index(self, memory_system):
        """Test logging an event and indexing it."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Log event
        event_id = ms["event_logger"].log_event(
            session_id=session_id,
            agent_id="backend-dev",
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "src/main.py", "description": "Main API file"},
        )

        assert event_id

        # Index in knowledge RAG
        knowledge_chunk = ms["knowledge_rag"].index_event(
            session_id=session_id,
            event_id=event_id,
            event_type=EventType.FILE_CREATED,
            payload={"file_path": "src/main.py"},
        )

        assert knowledge_chunk is not None
        assert knowledge_chunk.session_id == session_id

        # Index in graph RAG
        graph_entities = ms["graph_rag"].index_event(
            event_id=event_id,
            session_id=session_id,
            event_type=EventType.FILE_CREATED,
            agent_id="backend-dev",
            payload={"file_path": "src/main.py"},
        )

        assert len(graph_entities) > 0

    def test_query_knowledge_rag(self, memory_system):
        """Test querying knowledge RAG."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Add some chunks
        for i in range(5):
            ms["knowledge_rag"].index_event(
                session_id=session_id,
                event_id=f"evt-{i}",
                event_type=EventType.FILE_CREATED,
                payload={"file_path": f"file{i}.py", "description": f"File {i}"},
            )

        # Query
        results = ms["knowledge_rag"].query("file", limit=3)

        assert len(results) <= 3

    def test_query_graph_rag(self, memory_system):
        """Test querying graph RAG."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Index some events
        ms["graph_rag"].index_event(
            event_id="evt-1",
            session_id=session_id,
            event_type=EventType.FILE_CREATED,
            agent_id="backend-dev",
            payload={"file_path": "main.py"},
        )
        ms["graph_rag"].index_event(
            event_id="evt-2",
            session_id=session_id,
            event_type=EventType.DECISION_MADE,
            agent_id="backend-dev",
            payload={"decision": "Use FastAPI", "rationale": "Performance"},
        )

        # Query
        results = ms["graph_rag"].query("FastAPI")

        assert len(results) > 0

    def test_compact_session(self, memory_system):
        """Test compacting a session."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Log some events
        for i in range(3):
            ms["event_logger"].log_event(
                session_id=session_id,
                agent_id="test-agent",
                event_type=EventType.CUSTOM,
                payload={"index": i},
            )

        # Create compactor
        compactor = Compactor(ms["config"], ms["event_logger"])

        # Compact
        output_file = compactor.compact_session(session_id)

        assert output_file is not None
        assert output_file.exists()

        # Verify content
        content = output_file.read_text()
        assert f"Session {session_id}" in content

    def test_full_workflow(self, memory_system):
        """Test complete workflow: log -> index -> query -> compact."""
        ms = memory_system

        # 1. Log events
        events_logged = []
        for event_type, payload in [
            (
                EventType.FILE_CREATED,
                {"file_path": "api.py", "description": "API file"},
            ),
            (EventType.DECISION_MADE, {"decision": "Use FastAPI", "rationale": "Fast"}),
            (
                EventType.ERROR_RESOLVED,
                {"error": "Import error", "resolution": "Fixed import"},
            ),
        ]:
            event_id = ms["event_logger"].log_event(
                session_id="2026-04-14-001",
                agent_id="backend-dev",
                event_type=event_type,
                payload=payload,
            )
            events_logged.append(event_id)

        # 2. Index events
        for event_id, event_type, payload in [
            (events_logged[0], EventType.FILE_CREATED, {"file_path": "api.py"}),
            (events_logged[1], EventType.DECISION_MADE, {"decision": "Use FastAPI"}),
            (events_logged[2], EventType.ERROR_RESOLVED, {"error": "Import error"}),
        ]:
            ms["knowledge_rag"].index_event(
                session_id="2026-04-14-001",
                event_id=event_id,
                event_type=event_type,
                payload=payload,
            )
            ms["graph_rag"].index_event(
                event_id=event_id,
                session_id="2026-04-14-001",
                event_type=event_type,
                agent_id="backend-dev",
                payload=payload,
            )

        # 3. Query
        k_results = ms["knowledge_rag"].query("API", limit=5)
        g_results = ms["graph_rag"].query("API")

        assert ms["knowledge_rag"].get_chunk_count() == 3
        assert ms["graph_rag"].get_entity_count() > 0

        # 4. Compact
        compactor = Compactor(ms["config"], ms["event_logger"])
        output_file = compactor.compact_session("2026-04-14-001")

        assert output_file is not None
        content = output_file.read_text()
        assert len(content) > 0


class TestFullFlowEdgeCases:
    """Tests for edge cases in full flow."""

    @pytest.fixture
    def memory_system(self, temp_project):
        """Create initialized memory system."""
        memory_path = temp_project / ".team-agent" / "memory"
        return {
            "config": Config.from_project(temp_project),
            "event_logger": EventLogger(memory_path / "events"),
            "knowledge_rag": KnowledgeRAG(memory_path / "index" / "knowledge"),
            "graph_rag": GraphRAG(memory_path / "index" / "graph"),
        }

    def test_empty_session_compact(self, memory_system):
        """Test compacting session with no events."""
        ms = memory_system
        compactor = Compactor(ms["config"], ms["event_logger"])

        result = compactor.compact_session("nonexistent")

        assert result is None

    def test_query_nonexistent(self, memory_system):
        """Test querying with no results."""
        ms = memory_system

        k_results = ms["knowledge_rag"].query("nonexistent query")
        g_results = ms["graph_rag"].query("nonexistent")

        # May return empty or results depending on embedding
        # Just verify it doesn't crash
        assert isinstance(k_results, list)
        assert isinstance(g_results, list)

    def test_multiple_sessions(self, memory_system):
        """Test handling multiple sessions."""
        ms = memory_system

        # Log events in different sessions
        for session_id in ["2026-04-14-001", "2026-04-14-002", "2026-04-14-003"]:
            for _ in range(2):
                ms["event_logger"].log_event(
                    session_id=session_id,
                    agent_id="test-agent",
                    event_type=EventType.CUSTOM,
                    payload={},
                )

        # Get all events from today
        events = ms["event_logger"].get_events()

        assert len(events) == 6

    def test_persistence_across_instantiation(self, memory_system):
        """Test that data persists across RAG instantiations."""
        ms = memory_system

        # Add some data
        ms["event_logger"].log_event(
            session_id="2026-04-14-001",
            agent_id="test",
            event_type=EventType.CUSTOM,
            payload={},
        )

        # Create new instances with Path objects
        memory_path = Path(str(ms["config"].project.memory_path))

        new_event_logger = EventLogger(memory_path / "events")
        new_knowledge_rag = KnowledgeRAG(memory_path / "index" / "knowledge")
        new_graph_rag = GraphRAG(memory_path / "index" / "graph")

        # Check data is there
        events = new_event_logger.get_events()
        assert len(events) > 0


class TestMultiAgentFlow:
    """Tests for multi-agent scenarios."""

    @pytest.fixture
    def memory_system(self, temp_project):
        """Create initialized memory system."""
        memory_path = temp_project / ".team-agent" / "memory"
        return {
            "config": Config.from_project(temp_project),
            "event_logger": EventLogger(memory_path / "events"),
            "knowledge_rag": KnowledgeRAG(memory_path / "index" / "knowledge"),
            "graph_rag": GraphRAG(memory_path / "index" / "graph"),
        }

    def test_context_shared_between_agents(self, memory_system):
        """Test sharing context between agents."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Agent 1 logs a decision
        event_id = ms["event_logger"].log_event(
            session_id=session_id,
            agent_id="backend-dev",
            event_type=EventType.DECISION_MADE,
            payload={"decision": "Use PostgreSQL for database"},
        )
        ms["knowledge_rag"].index_event(
            session_id=session_id,
            event_id=event_id,
            event_type=EventType.DECISION_MADE,
            payload={"decision": "Use PostgreSQL"},
        )
        ms["graph_rag"].index_event(
            event_id=event_id,
            session_id=session_id,
            event_type=EventType.DECISION_MADE,
            agent_id="backend-dev",
            payload={"decision": "Use PostgreSQL"},
        )

        # Agent 2 logs a context_shared event
        event_id2 = ms["event_logger"].log_event(
            session_id=session_id,
            agent_id="frontend-dev",
            event_type=EventType.CONTEXT_SHARED,
            payload={
                "summary": "Backend decided to use PostgreSQL",
                "shared_with": "frontend-dev",
            },
        )

        # Query for the shared context
        results = ms["knowledge_rag"].query("PostgreSQL", limit=5)

        assert len(results) > 0

    def test_agents_with_activities(self, memory_system):
        """Test tracking agent activities."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Log multiple events from different agents
        for agent_id in ["agent-a", "agent-b", "agent-c"]:
            for i in range(2):
                ms["event_logger"].log_event(
                    session_id=session_id,
                    agent_id=agent_id,
                    event_type=EventType.FILE_CREATED,
                    payload={"file_path": f"{agent_id}_file_{i}.py"},
                )
                ms["graph_rag"].index_event(
                    event_id=f"evt-{agent_id}-{i}",
                    session_id=session_id,
                    event_type=EventType.FILE_CREATED,
                    agent_id=agent_id,
                    payload={"file_path": f"{agent_id}_file_{i}.py"},
                )

        # Get agent activities
        activities = ms["graph_rag"].get_agent_activities("agent-a")

        assert len(activities) > 0

    def test_file_entities_across_agents(self, memory_system):
        """Test file entities created by different agents."""
        ms = memory_system
        session_id = "2026-04-14-001"

        # Agent A creates a file
        ms["graph_rag"].index_event(
            event_id="evt-a",
            session_id=session_id,
            event_type=EventType.FILE_CREATED,
            agent_id="agent-a",
            payload={"file_path": "shared.py"},
        )

        # Agent B modifies the same file
        ms["graph_rag"].index_event(
            event_id="evt-b",
            session_id=session_id,
            event_type=EventType.FILE_CHANGED,
            agent_id="agent-b",
            payload={"file_path": "shared.py"},
        )

        # Get file entity
        file_entity = ms["graph_rag"].get_entity("file_shared.py")

        assert file_entity is not None
