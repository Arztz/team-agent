"""Graph RAG - entity and relationship indexing."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional
import json


class EntityType(Enum):
    """Entity types for the knowledge graph."""

    AGENT = "agent"
    FILE = "file"
    DECISION = "decision"
    ERROR = "error"
    SESSION = "session"


class RelationshipType(Enum):
    """Relationship types for the knowledge graph."""

    CREATED = "created"
    MODIFIED = "modified"
    FIXED = "fixed"
    AFFECTED = "affected"
    DEPENDENT_ON = "dependent_on"


@dataclass
class Entity:
    """
    A graph entity.
    """

    entity_id: str
    entity_type: str
    name: str
    properties: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "entity_id": self.entity_id,
            "entity_type": self.entity_type,
            "name": self.name,
            "properties": self.properties,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Entity":
        return cls(**data)


@dataclass
class Relationship:
    """
    A graph relationship.
    """

    relationship_id: str
    source_id: str
    target_id: str
    relationship_type: str
    properties: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "relationship_id": self.relationship_id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relationship_type": self.relationship_type,
            "properties": self.properties,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Relationship":
        return cls(**data)


class GraphRAG:
    """
    Graph RAG for entity and relationship queries.

    Uses in-memory storage with JSON persistence.
    """

    def __init__(self, index_dir: Path):
        """
        Initialize Graph RAG.

        Args:
            index_dir: Directory for storing graph data
        """
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.entities: dict[str, Entity] = {}
        self.relationships: list[Relationship] = []

        # Load existing data
        self._load_index()

    def _get_entities_file(self) -> Path:
        """Get the entities file path."""
        return self.index_dir / "entities.json"

    def _get_relationships_file(self) -> Path:
        """Get the relationships file path."""
        return self.index_dir / "relationships.json"

    def _load_index(self) -> None:
        """Load existing graph data from disk."""
        # Load entities
        entities_file = self._get_entities_file()
        if entities_file.exists():
            with open(entities_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for entity_data in data.get("entities", []):
                    entity = Entity.from_dict(entity_data)
                    self.entities[entity.entity_id] = entity

        # Load relationships
        relationships_file = self._get_relationships_file()
        if relationships_file.exists():
            with open(relationships_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for rel_data in data.get("relationships", []):
                    self.relationships.append(Relationship.from_dict(rel_data))

    def _save_index(self) -> None:
        """Save graph data to disk."""
        # Save entities
        entities_file = self._get_entities_file()
        with open(entities_file, "w", encoding="utf-8") as f:
            json.dump(
                {"entities": [e.to_dict() for e in self.entities.values()]},
                f,
                indent=2,
            )

        # Save relationships
        relationships_file = self._get_relationships_file()
        with open(relationships_file, "w", encoding="utf-8") as f:
            json.dump(
                {"relationships": [r.to_dict() for r in self.relationships]},
                f,
                indent=2,
            )

    def add_entity(self, entity: Entity) -> None:
        """Add an entity to the graph."""
        self.entities[entity.entity_id] = entity
        self._save_index()

    def add_relationship(self, relationship: Relationship) -> None:
        """Add a relationship to the graph."""
        self.relationships.append(relationship)
        self._save_index()

    def index_event(
        self,
        event_id: str,
        session_id: str,
        event_type: str,
        agent_id: str,
        payload: dict,
    ) -> list[Entity]:
        """
        Index an event, extracting entities and relationships.

        Args:
            event_id: Event ID
            session_id: Session ID
            event_type: Type of event
            agent_id: Agent ID
            payload: Event payload

        Returns:
            List of created entities
        """
        import uuid

        entities = []

        # Create session entity
        session_entity = Entity(
            entity_id=f"session_{session_id}",
            entity_type=EntityType.SESSION.value,
            name=session_id,
            properties={"created_at": datetime.now().isoformat()},
        )
        self.add_entity(session_entity)
        entities.append(session_entity)

        # Create agent entity if present
        if agent_id:
            agent_entity_id = f"agent_{agent_id}"
            if agent_entity_id not in self.entities:
                agent_entity = Entity(
                    entity_id=agent_entity_id,
                    entity_type=EntityType.AGENT.value,
                    name=agent_id,
                    properties={"first_seen": datetime.now().isoformat()},
                )
                self.add_entity(agent_entity)
                entities.append(agent_entity)

            # Relationship: agent participated in session
            self.add_relationship(
                Relationship(
                    relationship_id=str(uuid.uuid4()),
                    source_id=agent_entity_id,
                    target_id=f"session_{session_id}",
                    relationship_type=RelationshipType.AFFECTED.value,
                    properties={"event_id": event_id},
                )
            )

        # Extract file entities based on event type
        file_path = payload.get("file_path") or payload.get("file")
        if file_path and event_type in ("file_created", "file_changed", "file_deleted"):
            file_entity_id = f"file_{file_path}"
            file_entity = Entity(
                entity_id=file_entity_id,
                entity_type=EntityType.FILE.value,
                name=file_path,
                properties={
                    "event_type": event_type,
                    "event_id": event_id,
                },
            )
            self.add_entity(file_entity)
            entities.append(file_entity)

            # Relationship: agent created/modified/deleted file
            if agent_id:
                rel_type = {
                    "file_created": RelationshipType.CREATED.value,
                    "file_changed": RelationshipType.MODIFIED.value,
                    "file_deleted": RelationshipType.MODIFIED.value,
                }.get(event_type, RelationshipType.MODIFIED.value)

                self.add_relationship(
                    Relationship(
                        relationship_id=str(uuid.uuid4()),
                        source_id=f"agent_{agent_id}",
                        target_id=file_entity_id,
                        relationship_type=rel_type,
                        properties={"session_id": session_id, "event_id": event_id},
                    )
                )

        # Extract decision entities
        if event_type == "decision_made":
            decision_text = payload.get("decision", payload.get("summary", ""))
            decision_entity_id = f"decision_{event_id}"
            decision_entity = Entity(
                entity_id=decision_entity_id,
                entity_type=EntityType.DECISION.value,
                name=decision_text[:50] + ("..." if len(decision_text) > 50 else ""),
                properties={
                    "full_text": decision_text,
                    "event_id": event_id,
                },
            )
            self.add_entity(decision_entity)
            entities.append(decision_entity)

            # Relationship: agent made decision
            if agent_id:
                self.add_relationship(
                    Relationship(
                        relationship_id=str(uuid.uuid4()),
                        source_id=f"agent_{agent_id}",
                        target_id=decision_entity_id,
                        relationship_type=RelationshipType.CREATED.value,
                        properties={"session_id": session_id},
                    )
                )

        # Extract error entities
        if event_type == "error_resolved":
            error_desc = payload.get("error", payload.get("description", ""))
            error_entity_id = f"error_{event_id}"
            error_entity = Entity(
                entity_id=error_entity_id,
                entity_type=EntityType.ERROR.value,
                name=error_desc[:50] + ("..." if len(error_desc) > 50 else ""),
                properties={
                    "resolved": True,
                    "resolution": payload.get("resolution", ""),
                    "event_id": event_id,
                },
            )
            self.add_entity(error_entity)
            entities.append(error_entity)

            # Relationship: agent fixed error
            if agent_id:
                self.add_relationship(
                    Relationship(
                        relationship_id=str(uuid.uuid4()),
                        source_id=f"agent_{agent_id}",
                        target_id=error_entity_id,
                        relationship_type=RelationshipType.FIXED.value,
                        properties={"session_id": session_id},
                    )
                )

        return entities

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """Get an entity by ID."""
        return self.entities.get(entity_id)

    def get_entities_by_type(self, entity_type: str) -> list[Entity]:
        """Get all entities of a specific type."""
        return [e for e in self.entities.values() if e.entity_type == entity_type]

    def get_relationships(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship_type: Optional[str] = None,
    ) -> list[Relationship]:
        """Get relationships with optional filters."""
        results = self.relationships

        if source_id:
            results = [r for r in results if r.source_id == source_id]
        if target_id:
            results = [r for r in results if r.target_id == target_id]
        if relationship_type:
            results = [r for r in results if r.relationship_type == relationship_type]

        return results

    def query(
        self,
        query_text: str,
        entity_types: Optional[list[str]] = None,
    ) -> list[Entity]:
        """Query entities by name or properties."""
        query_lower = query_text.lower()
        results = []

        for entity in self.entities.values():
            # Filter by type if specified
            if entity_types and entity.entity_type not in entity_types:
                continue

            # Search in name and properties
            if query_lower in entity.name.lower():
                results.append(entity)
                continue

            # Search in properties values
            for prop_value in entity.properties.values():
                if isinstance(prop_value, str) and query_lower in prop_value.lower():
                    results.append(entity)
                    break

        return results

    def get_agent_activities(self, agent_id: str, limit: int = 20) -> list[dict]:
        """Get recent activities for an agent."""
        agent_entity_id = f"agent_{agent_id}"

        # Get relationships where agent is source
        relationships = self.get_relationships(source_id=agent_entity_id)

        activities = []
        for rel in relationships[:limit]:
            target_entity = self.entities.get(rel.target_id)
            if target_entity:
                activities.append(
                    {
                        "relationship": rel.relationship_type,
                        "target": target_entity.name,
                        "target_type": target_entity.entity_type,
                        "properties": rel.properties,
                    }
                )

        return activities

    def get_entity_count(self) -> int:
        """Get total entity count."""
        return len(self.entities)

    def get_relationship_count(self) -> int:
        """Get total relationship count."""
        return len(self.relationships)
