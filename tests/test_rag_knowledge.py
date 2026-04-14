"""Unit tests for Knowledge RAG module."""

import json
from pathlib import Path

import pytest

from team_agent.rag.knowledge import (
    Chunk,
    KnowledgeRAG,
    MockEmbeddingProvider,
    ChunkWithScore,
)


class TestChunk:
    """Tests for Chunk class."""

    def test_defaults(self):
        """Test chunk default values."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test text",
        )

        assert chunk.chunk_id == "test-1"
        assert chunk.session_id == "sess-1"
        assert chunk.event_id == "evt-1"
        assert chunk.text == "Test text"
        assert chunk.embedding == []
        assert chunk.metadata == {}

    def test_with_optional_fields(self):
        """Test chunk with all fields."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test text",
            embedding=[0.1, 0.2, 0.3],
            metadata={"key": "value"},
        )

        assert chunk.embedding == [0.1, 0.2, 0.3]
        assert chunk.metadata == {"key": "value"}

    def test_to_dict(self):
        """Test chunk serialization to dict."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test",
        )

        d = chunk.to_dict()

        assert isinstance(d, dict)
        assert d["chunk_id"] == "test-1"
        assert d["text"] == "Test"

    def test_from_dict(self):
        """Test chunk deserialization from dict."""
        data = {
            "chunk_id": "c-1",
            "session_id": "s-1",
            "event_id": "e-1",
            "text": "text",
            "embedding": [0.5],
            "metadata": {"a": 1},
        }

        chunk = Chunk.from_dict(data)

        assert chunk.chunk_id == "c-1"
        assert chunk.embedding == [0.5]


class TestMockEmbeddingProvider:
    """Tests for MockEmbeddingProvider."""

    def test_embed_returns_list(self):
        """Test that embed returns a list."""
        provider = MockEmbeddingProvider()

        result = provider.embed("test text")

        assert isinstance(result, list)
        assert len(result) > 0

    def test_embed_dimension(self):
        """Test embedding dimension matches model."""
        provider = MockEmbeddingProvider()

        result = provider.embed("hello world")

        # text-embedding-3-small produces 384-dim embeddings
        assert len(result) == 384

    def test_embed_deterministic(self):
        """Test that embeddings are deterministic."""
        provider = MockEmbeddingProvider()

        result1 = provider.embed("same text")
        result2 = provider.embed("same text")

        assert result1 == result2

    def test_embed_different_text_different_embedding(self):
        """Test different text produces different embedding."""
        provider = MockEmbeddingProvider()

        result1 = provider.embed("text A")
        result2 = provider.embed("text B")

        assert result1 != result2


class TestKnowledgeRAG:
    """Tests for KnowledgeRAG class."""

    def test_init_creates_directory(self, tmp_path):
        """Test initialization creates index directory."""
        index_dir = tmp_path / "index"

        rag = KnowledgeRAG(index_dir)

        assert index_dir.exists()

    def test_add_chunk(self, knowledge_rag):
        """Test adding a chunk."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test chunk content",
        )

        knowledge_rag.add_chunk(chunk)

        assert knowledge_rag.get_chunk_count() == 1

    def test_add_chunk_generates_embedding(self, knowledge_rag):
        """Test that chunk gets embedding if not present."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test chunk content",
        )

        knowledge_rag.add_chunk(chunk)

        # The chunk in storage should have an embedding now
        stored_chunk = knowledge_rag.chunks[0]
        assert len(stored_chunk.embedding) > 0

    def test_add_chunk_saves_to_disk(self, knowledge_rag):
        """Test that chunks are saved to disk."""
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="Test",
        )

        knowledge_rag.add_chunk(chunk)

        # Check file exists
        index_file = knowledge_rag._get_index_file()
        assert index_file.exists()

    def test_index_event(self, knowledge_rag):
        """Test indexing an event."""
        chunk = knowledge_rag.index_event(
            session_id="sess-1",
            event_id="evt-1",
            event_type="file_created",
            payload={"file": "main.py"},
        )

        assert chunk is not None
        assert chunk.session_id == "sess-1"
        assert chunk.event_id == "evt-1"
        # Text should be generated from event
        assert len(chunk.text) > 0

    def test_index_event_generates_semantic_text(self, knowledge_rag):
        """Test that semantic text is generated from event."""
        chunk = knowledge_rag.index_event(
            session_id="sess-1",
            event_id="evt-1",
            event_type="decision_made",
            payload={"decision": "Use FastAPI", "rationale": "Performance"},
        )

        # The generated text should contain event info
        assert "decision_made" in chunk.text
        assert "decision" in chunk.text.lower()

    def test_query_empty_index(self, knowledge_rag):
        """Test querying empty index."""
        results = knowledge_rag.query("test query")

        assert results == []

    def test_query_with_chunks(self, knowledge_rag):
        """Test querying with some chunks."""
        # Add chunks with known text
        chunks = [
            Chunk(
                chunk_id="1",
                session_id="sess-1",
                event_id="evt-1",
                text="Python FastAPI web api",
            ),
            Chunk(
                chunk_id="2",
                session_id="sess-1",
                event_id="evt-2",
                text="JavaScript React frontend",
            ),
            Chunk(
                chunk_id="3",
                session_id="sess-1",
                event_id="evt-3",
                text="Python data analysis",
            ),
        ]

        for chunk in chunks:
            knowledge_rag.add_chunk(chunk)

        # Query for Python
        results = knowledge_rag.query("Python", limit=2)

        assert len(results) <= 2
        # Should find Python-related chunks
        texts = [r.chunk.text for r in results]
        assert any("Python" in t for t in texts)

    def test_query_limit(self, knowledge_rag):
        """Test query respects limit."""
        for i in range(10):
            knowledge_rag.add_chunk(
                Chunk(
                    chunk_id=f"{i}",
                    session_id="sess-1",
                    event_id=f"evt-{i}",
                    text=f"text number {i}",
                )
            )

        results = knowledge_rag.query("text", limit=3)

        assert len(results) == 3

    def test_query_returns_chunk_with_score(self, knowledge_rag):
        """Test query returns ChunkWithScore objects."""
        knowledge_rag.add_chunk(
            Chunk(
                chunk_id="1",
                session_id="sess-1",
                event_id="evt-1",
                text="test query match",
            )
        )

        results = knowledge_rag.query("test")

        assert len(results) > 0
        assert isinstance(results[0], ChunkWithScore)
        assert hasattr(results[0], "score")

    def test_cosine_similarity(self, knowledge_rag):
        """Test cosine similarity calculation."""
        # Same vectors
        vec = [1.0, 0.0, 0.0]

        score = knowledge_rag._cosine_similarity(vec, vec)

        assert score == pytest.approx(1.0)

        # Orthogonal vectors
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 1.0, 0.0]

        score = knowledge_rag._cosine_similarity(vec_a, vec_b)

        assert score == pytest.approx(0.0)

        # Opposite vectors
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [-1.0, 0.0, 0.0]

        score = knowledge_rag._cosine_similarity(vec_a, vec_b)

        assert score == pytest.approx(-1.0)

    def test_get_chunk_count(self, knowledge_rag):
        """Test getting chunk count."""
        assert knowledge_rag.get_chunk_count() == 0

        for i in range(5):
            knowledge_rag.add_chunk(
                Chunk(
                    chunk_id=f"{i}",
                    session_id="sess-1",
                    event_id=f"evt-{i}",
                    text=f"text {i}",
                )
            )

        assert knowledge_rag.get_chunk_count() == 5

    def test_get_recent_chunks(self, knowledge_rag):
        """Test getting recent chunks."""
        timestamps = [
            "2026-04-10T10:00:00",
            "2026-04-12T10:00:00",
            "2026-04-14T10:00:00",
        ]

        for i, ts in enumerate(timestamps):
            knowledge_rag.add_chunk(
                Chunk(
                    chunk_id=f"{i}",
                    session_id="sess-1",
                    event_id=f"evt-{i}",
                    text=f"text {i}",
                    metadata={"timestamp": ts},
                )
            )

        recent = knowledge_rag.get_recent_chunks(limit=2)

        assert len(recent) <= 2
        # Most recent first
        # (Sorted by timestamp descending)


class TestKnowledgeRAGPersistence:
    """Tests for Knowledge RAG persistence."""

    def test_loads_existing_index(self, knowledge_rag):
        """Test loading existing index."""
        # Add a chunk
        chunk = Chunk(
            chunk_id="test-1",
            session_id="sess-1",
            event_id="evt-1",
            text="test",
        )
        knowledge_rag.add_chunk(chunk)

        # Create new RAG instance with same directory
        rag2 = KnowledgeRAG(knowledge_rag.index_dir)

        assert rag2.get_chunk_count() == 1

    def test_empty_index_not_exists(self, tmp_path):
        """Test handling when index file doesn't exist."""
        rag = KnowledgeRAG(tmp_path / "index")

        # Should not cause errors
        assert rag.get_chunk_count() == 0
        assert rag.query("test") == []
