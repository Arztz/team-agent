"""Knowledge RAG - semantic search over indexed events."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
import json
import hashlib


@dataclass
class Chunk:
    """
    A semantic chunk associated with an embedding.

    Attributes:
        chunk_id: Unique identifier
        session_id: Associated session
        event_id: Source event ID
        text: Semantic content
        embedding: Vector embedding
        metadata: Additional metadata
    """

    chunk_id: str
    session_id: str
    event_id: str
    text: str
    embedding: list[float] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "chunk_id": self.chunk_id,
            "session_id": self.session_id,
            "event_id": self.event_id,
            "text": self.text,
            "embedding": self.embedding,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Chunk":
        """Create from dictionary."""
        return cls(**data)


class EmbeddingProvider:
    """Abstract interface for embedding providers."""

    def embed(self, text: str) -> list[float]:
        """Generate embedding for text."""
        raise NotImplementedError


class MockEmbeddingProvider(EmbeddingProvider):
    """Simple mock embedding for testing."""

    def embed(self, text: str) -> list[float]:
        """Generate a simple deterministic embedding."""
        # Generate 384-dimensional embedding (matches text-embedding-3-small)
        embedding = []
        text_hash = hashlib.sha256(text.encode()).hexdigest()

        for i in range(384):
            hex_val = text_hash[i % len(text_hash) : i % len(text_hash) + 2]
            if hex_val:
                val = int(hex_val, 16) % 10000
                embedding.append(val / 5000.0 - 1.0)
            else:
                embedding.append(0.0)

        return embedding


class KnowledgeRAG:
    """
    Knowledge RAG for semantic search.

    Uses in-memory vector storage for Phase 1.
    """

    def __init__(
        self,
        index_dir: Path,
        embedding_provider: Optional[EmbeddingProvider] = None,
    ):
        """
        Initialize Knowledge RAG.

        Args:
            index_dir: Directory for storing index
            embedding_provider: Embedding provider (default: mock)
        """
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.embedding_provider = embedding_provider or MockEmbeddingProvider()
        self.chunks: list[Chunk] = []

        # Load existing chunks
        self._load_index()

    def _get_index_file(self) -> Path:
        """Get the index file path."""
        return self.index_dir / "chunks.json"

    def _load_index(self) -> None:
        """Load existing index from disk."""
        index_file = self._get_index_file()
        if not index_file.exists():
            return

        with open(index_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        for chunk_data in data.get("chunks", []):
            self.chunks.append(Chunk.from_dict(chunk_data))

    def _save_index(self) -> None:
        """Save index to disk."""
        index_file = self._get_index_file()

        data = {
            "version": "1.0",
            "chunks": [chunk.to_dict() for chunk in self.chunks],
        }

        with open(index_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def add_chunk(self, chunk: Chunk) -> None:
        """
        Add a chunk to the index.

        Args:
            chunk: Chunk to add
        """
        # Generate embedding if not present
        if not chunk.embedding and chunk.text:
            chunk.embedding = self.embedding_provider.embed(chunk.text)

        self.chunks.append(chunk)
        self._save_index()

    def index_event(
        self,
        session_id: str,
        event_id: str,
        event_type: str,
        payload: dict,
    ) -> Chunk:
        """
        Index an event as a semantic chunk.

        Args:
            session_id: Session ID
            event_id: Event ID
            event_type: Type of event
            payload: Event payload

        Returns:
            Created chunk
        """
        import uuid

        # Generate semantic text
        text = self._generate_chunk_text(event_type, payload)

        chunk = Chunk(
            chunk_id=str(uuid.uuid4()),
            session_id=session_id,
            event_id=event_id,
            text=text,
            metadata={
                "event_type": event_type,
                "timestamp": datetime.now().isoformat(),
            },
        )

        self.add_chunk(chunk)
        return chunk

    def _generate_chunk_text(self, event_type: str, payload: dict) -> str:
        """Generate semantic text from event."""
        lines = [f"Event: {event_type}"]

        for key, value in payload.items():
            if isinstance(value, str):
                lines.append(f"{key}: {value}")
            else:
                lines.append(f"{key}: {json.dumps(value)}")

        return ". ".join(lines)

    def query(
        self,
        query_text: str,
        limit: int = 5,
    ) -> list["ChunkWithScore"]:
        """
        Perform semantic search.

        Args:
            query_text: Query text
            limit: Maximum results

        Returns:
            Matching chunks with scores
        """
        if not self.chunks:
            return []

        # Generate query embedding
        query_embedding = self.embedding_provider.embed(query_text)

        # Calculate similarities
        results = []
        for chunk in self.chunks:
            if not chunk.embedding:
                continue

            score = self._cosine_similarity(query_embedding, chunk.embedding)
            results.append(ChunkWithScore(chunk=chunk, score=score))

        # Sort by score and return top N
        results.sort(key=lambda x: -x.score)

        return results[:limit]

    def _cosine_similarity(
        self,
        a: list[float],
        b: list[float],
    ) -> float:
        """Calculate cosine similarity."""
        dot_product = sum(x * y for x, y in zip(a, b))
        magnitude_a = sum(x * x for x in a) ** 0.5
        magnitude_b = sum(x * x for x in b) ** 0.5

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (magnitude_a * magnitude_b)

    def get_chunk_count(self) -> int:
        """Get total chunk count."""
        return len(self.chunks)

    def get_recent_chunks(self, limit: int = 10) -> list[Chunk]:
        """Get recent chunks."""
        return sorted(
            self.chunks,
            key=lambda x: x.metadata.get("timestamp", ""),
            reverse=True,
        )[:limit]


@dataclass
class ChunkWithScore:
    """A chunk with its search score."""

    chunk: Chunk
    score: float
