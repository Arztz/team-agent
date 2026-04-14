"""Unit tests for Graph RAG module."""

import json
from pathlib import Path

import pytest

from team_agent.rag.graph import (
    Entity,
    Relationship,
    EntityType,
    RelationshipType,
    GraphRAG,
)


class TestEntityType:
    """Tests for EntityType enum."""

    def test_all_entity_types(self):
        """Test all entity types are defined."""
        assert EntityType.AGENT.value == "agent"
        assert EntityType.FILE.value == "file"
        assert EntityType.DECISION.value == "decision"
        assert EntityType.ERROR.value == "error"
        assert EntityType.SESSION.value == "session"


class TestRelationshipType:
    """Tests for RelationshipType enum."""

    def test_all_relationship_types(self):
        """Test all relationship types are defined."""
        assert RelationshipType.CREATED.value == "created"
        assert RelationshipType.MODIFIED.value == "modified"
        assert RelationshipType.FIXED.value == "fixed"
        assert RelationshipType.AFFECTED.value == "affected"
        assert RelationshipType.DEPENDENT_ON.value == "dependent_on"


class TestEntity:
    """Tests for Entity class."""

    def test_defaults(self):
        """Test entity default values."""
        entity = Entity(
            entity_id="ent-1",
            entity_type="agent",
            name="test-agent",
        )

        assert entity.entity_id == "ent-1"
        assert entity.entity_type == "agent"
        assert entity.name == "test-agent"
        assert entity.properties == {}

    def test_with_properties(self):
        """Test entity with properties."""
        entity = Entity(
            entity_id="ent-1",
            entity_type="file",
            name="main.py",
            properties={"size": 100, "modified": "2026-04-14"},
        )

        assert entity.properties["size"] == 100

    def test_to_dict(self):
        """Test entity serialization."""
        entity = Entity(
            entity_id="ent-1",
            entity_type="agent",
            name="test",
            properties={"key": "value"},
        )

        d = entity.to_dict()

        assert d["entity_id"] == "ent-1"
        assert d["properties"]["key"] == "value"

    def test_from_dict(self):
        """Test entity deserialization."""
        data = {
            "entity_id": "e-1",
            "entity_type": "file",
            "name": "test.py",
            "properties": {"size": 50},
        }

        entity = Entity.from_dict(data)

        assert entity.entity_id == "e-1"
        assert entity.properties["size"] == 50


class TestRelationship:
    """Tests for Relationship class."""

    def test_defaults(self):
        """Test relationship default values."""
        rel = Relationship(
            relationship_id="rel-1",
            source_id="source-1",
            target_id="target-1",
            relationship_type="created",
        )

        assert rel.relationship_id == "rel-1"
        assert rel.source_id == "source-1"
        assert rel.target_id == "target-1"
        assert rel.relationship_type == "created"
        assert rel.properties == {}

    def test_with_properties(self):
        """Test relationship with properties."""
        rel = Relationship(
            relationship_id="rel-1",
            source_id="agent-1",
            target_id="file-1",
            relationship_type="created",
            properties={"session_id": "sess-1"},
        )

        assert rel.properties["session_id"] == "sess-1"

    def test_to_dict(self):
        """Test relationship serialization."""
        rel = Relationship(
            relationship_id="rel-1",
            source_id="a",
            target_id="b",
            relationship_type="created",
        )

        d = rel.to_dict()

        assert d["relationship_id"] == "rel-1"
        assert d["source_id"] == "a"

    def test_from_dict(self):
        """Test relationship deserialization."""
        data = {
            "relationship_id": "r-1",
            "source_id": "source",
            "target_id": "target",
            "relationship_type": "modified",
            "properties": {},
        }

        rel = Relationship.from_dict(data)

        assert rel.relationship_id == "r-1"
        assert rel.relationship_type == "modified"


class TestGraphRAG:
    """Tests for GraphRAG class."""

    def test_init_creates_directories(self, tmp_path):
        """Test initialization creates directories."""
        index_dir = tmp_path / "index"

        rag = GraphRAG(index_dir)

        assert index_dir.exists()

    def test_add_entity(self, graph_rag):
        """Test adding an entity."""
        entity = Entity(
            entity_id="agent-1",
            entity_type="agent",
            name="test-agent",
        )

        graph_rag.add_entity(entity)

        assert graph_rag.get_entity_count() == 1

    def test_add_relationship(self, graph_rag):
        """Test adding a relationship."""
        # First add two entities
        source = Entity(entity_id="a1", entity_type="agent", name="agent-1")
        target = Entity(entity_id="f1", entity_type="file", name="file-1")
        graph_rag.add_entity(source)
        graph_rag.add_entity(target)

        # Then add relationship
        rel = Relationship(
            relationship_id="rel-1",
            source_id="a1",
            target_id="f1",
            relationship_type="created",
        )
        graph_rag.add_relationship(rel)

        assert graph_rag.get_relationship_count() == 1

    def test_index_event_creates_session_entity(self, graph_rag):
        """Test indexing event creates session entity."""
        entities = graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="file_created",
            agent_id="agent-1",
            payload={"file_path": "test.py"},
        )

        # Should create session entity
        session_entity = graph_rag.get_entity("session_sess-1")

        assert session_entity is not None
        assert session_entity.entity_type == "session"

    def test_index_event_creates_agent_entity(self, graph_rag):
        """Test indexing event creates agent entity."""
        graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="file_created",
            agent_id="backend-dev",
            payload={"file_path": "main.py"},
        )

        agent_entity = graph_rag.get_entity("agent_backend-dev")

        assert agent_entity is not None
        assert agent_entity.entity_type == "agent"

    def test_index_event_file_created(self, graph_rag):
        """Test indexing file_created event."""
        entities = graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="file_created",
            agent_id="agent-1",
            payload={"file_path": "src/main.py"},
        )

        # Should create file entity
        file_entity = graph_rag.get_entity("file_src/main.py")

        assert file_entity is not None
        assert file_entity.entity_type == "file"

    def test_index_event_file_changed(self, graph_rag):
        """Test indexing file_changed event."""
        graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="file_changed",
            agent_id="agent-1",
            payload={"file_path": "test.py"},
        )

        file_entity = graph_rag.get_entity("file_test.py")

        assert file_entity is not None
        assert file_entity.entity_type == "file"

    def test_index_event_decision_made(self, graph_rag):
        """Test indexing decision_made event."""
        entities = graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="decision_made",
            agent_id="agent-1",
            payload={"decision": "Use FastAPI for the API", "rationale": "Performance"},
        )

        # Should create decision entity
        decision_entity = graph_rag.get_entity("decision_evt-1")

        assert decision_entity is not None
        assert decision_entity.entity_type == "decision"
        # Should include decision text (the actual decision content, not the word "decision")
        assert (
            "FastAPI" in decision_entity.name
            or "FastAPI" in decision_entity.properties.get("full_text", "")
        )

    def test_index_event_error_resolved(self, graph_rag):
        """Test indexing error_resolved event."""
        entities = graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="error_resolved",
            agent_id="agent-1",
            payload={
                "error": "Null pointer exception",
                "resolution": "Added null check",
            },
        )

        # Should create error entity
        error_entity = graph_rag.get_entity("error_evt-1")

        assert error_entity is not None
        assert error_entity.entity_type == "error"

    def test_get_entity(self, graph_rag):
        """Test getting an entity by ID."""
        entity = Entity(entity_id="test", entity_type="agent", name="test")
        graph_rag.add_entity(entity)

        result = graph_rag.get_entity("test")

        assert result is not None
        assert result.name == "test"

    def test_get_entity_not_found(self, graph_rag):
        """Test getting non-existent entity."""
        result = graph_rag.get_entity("nonexistent")

        assert result is None

    def test_get_entities_by_type(self, graph_rag):
        """Test getting entities by type."""
        # Add various entities
        for i in range(3):
            graph_rag.add_entity(
                Entity(entity_id=f"agent-{i}", entity_type="agent", name=f"agent-{i}")
            )

        for i in range(2):
            graph_rag.add_entity(
                Entity(entity_id=f"file-{i}", entity_type="file", name=f"file-{i}")
            )

        agents = graph_rag.get_entities_by_type("agent")
        files = graph_rag.get_entities_by_type("file")

        assert len(agents) == 3
        assert len(files) == 2

    def test_get_relationships_no_filter(self, graph_rag):
        """Test getting all relationships."""
        # Add entities and relationships
        graph_rag.add_entity(Entity(entity_id="a1", entity_type="agent", name="a"))
        graph_rag.add_entity(Entity(entity_id="f1", entity_type="file", name="f"))

        graph_rag.add_relationship(
            Relationship(
                relationship_id="r1",
                source_id="a1",
                target_id="f1",
                relationship_type="created",
            )
        )

        rels = graph_rag.get_relationships()

        assert len(rels) == 1

    def test_get_relationships_by_source(self, graph_rag):
        """Test filtering relationships by source."""
        graph_rag.add_entity(Entity(entity_id="a1", entity_type="agent", name="a"))
        graph_rag.add_entity(Entity(entity_id="f1", entity_type="file", name="f"))
        graph_rag.add_entity(Entity(entity_id="f2", entity_type="file", name="f2"))

        graph_rag.add_relationship(
            Relationship(
                relationship_id="r1",
                source_id="a1",
                target_id="f1",
                relationship_type="created",
            )
        )
        graph_rag.add_relationship(
            Relationship(
                relationship_id="r2",
                source_id="a1",
                target_id="f2",
                relationship_type="modified",
            )
        )

        rels = graph_rag.get_relationships(source_id="a1")

        assert len(rels) == 2

    def test_get_relationships_by_type(self, graph_rag):
        """Test filtering relationships by type."""
        graph_rag.add_entity(Entity(entity_id="a1", entity_type="agent", name="a"))
        graph_rag.add_entity(Entity(entity_id="f1", entity_type="file", name="f"))

        graph_rag.add_relationship(
            Relationship(
                relationship_id="r1",
                source_id="a1",
                target_id="f1",
                relationship_type="created",
            )
        )
        graph_rag.add_relationship(
            Relationship(
                relationship_id="r2",
                source_id="a1",
                target_id="f1",
                relationship_type="modified",
            )
        )

        created_rels = graph_rag.get_relationships(relationship_type="created")

        assert len(created_rels) == 1

    def test_query_by_name(self, graph_rag):
        """Test querying by entity name."""
        graph_rag.add_entity(
            Entity(entity_id="agent-1", entity_type="agent", name="backend-dev")
        )
        graph_rag.add_entity(
            Entity(entity_id="file-1", entity_type="file", name="main.py")
        )

        results = graph_rag.query("backend")

        assert len(results) > 0
        assert any(e.name == "backend-dev" for e in results)

    def test_query_by_property(self, graph_rag):
        """Test querying by property value."""
        graph_rag.add_entity(
            Entity(
                entity_id="file-1",
                entity_type="file",
                name="test.py",
                properties={"language": "Python"},
            )
        )

        results = graph_rag.query("Python")

        assert len(results) > 0

    def test_query_by_entity_type_filter(self, graph_rag):
        """Test query with type filter."""
        graph_rag.add_entity(
            Entity(entity_id="agent-1", entity_type="agent", name="test")
        )
        graph_rag.add_entity(
            Entity(entity_id="file-1", entity_type="file", name="test")
        )

        results = graph_rag.query("test", entity_types=["agent"])

        assert len(results) == 1
        assert results[0].entity_type == "agent"

    def test_get_agent_activities(self, graph_rag):
        """Test getting agent activities."""
        # Index some events
        graph_rag.index_event(
            event_id="evt-1",
            session_id="sess-1",
            event_type="file_created",
            agent_id="backend-dev",
            payload={"file_path": "main.py"},
        )

        activities = graph_rag.get_agent_activities("backend-dev")

        assert len(activities) > 0

    def test_get_entity_count(self, graph_rag):
        """Test getting entity count."""
        assert graph_rag.get_entity_count() == 0

        for i in range(5):
            graph_rag.add_entity(
                Entity(entity_id=f"ent-{i}", entity_type="agent", name=f"e-{i}")
            )

        assert graph_rag.get_entity_count() == 5

    def test_get_relationship_count(self, graph_rag):
        """Test getting relationship count."""
        assert graph_rag.get_relationship_count() == 0

        # Add entities
        graph_rag.add_entity(Entity(entity_id="a1", entity_type="agent", name="a"))
        graph_rag.add_entity(Entity(entity_id="f1", entity_type="file", name="f"))

        # Add relationships
        for i in range(3):
            graph_rag.add_relationship(
                Relationship(
                    relationship_id=f"r{i}",
                    source_id="a1",
                    target_id="f1",
                    relationship_type="created",
                )
            )

        assert graph_rag.get_relationship_count() == 3


class TestGraphRAGPersistence:
    """Tests for Graph RAG persistence."""

    def test_loads_existing_entities(self, graph_rag):
        """Test loading existing entities."""
        # Add an entity
        graph_rag.add_entity(
            Entity(entity_id="test", entity_type="agent", name="test-agent")
        )

        # Create new instance
        rag2 = GraphRAG(graph_rag.index_dir)

        assert rag2.get_entity_count() == 1

    def test_loads_existing_relationships(self, graph_rag):
        """Test loading existing relationships."""
        # Add entities
        graph_rag.add_entity(Entity(entity_id="a1", entity_type="agent", name="a"))
        graph_rag.add_entity(Entity(entity_id="f1", entity_type="file", name="f"))

        # Add relationship
        graph_rag.add_relationship(
            Relationship(
                relationship_id="r1",
                source_id="a1",
                target_id="f1",
                relationship_type="created",
            )
        )

        # Create new instance
        rag2 = GraphRAG(graph_rag.index_dir)

        assert rag2.get_relationship_count() == 1

    def test_empty_index_not_exists(self, tmp_path):
        """Test handling when index doesn't exist."""
        rag = GraphRAG(tmp_path / "index")

        # Should not cause errors
        assert rag.get_entity_count() == 0
        assert rag.get_relationship_count() == 0
