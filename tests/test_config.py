"""Unit tests for Config module."""

import tempfile
from pathlib import Path

import pytest
import yaml

from team_agent.config import (
    Config,
    ProjectConfig,
    RAGConfig,
    CompactionConfig,
    get_project_root,
    ensure_memory_structure,
)


class TestProjectConfig:
    """Tests for ProjectConfig."""

    def test_defaults(self):
        """Test default values."""
        config = ProjectConfig()
        assert config.name == "auto-detect"
        assert config.memory_path == ".team-agent/memory"

    def test_custom_values(self):
        """Test custom values."""
        config = ProjectConfig(name="my-project", memory_path=".memory")
        assert config.name == "my-project"
        assert config.memory_path == ".memory"


class TestRAGConfig:
    """Tests for RAGConfig."""

    def test_defaults(self):
        """Test default values."""
        config = RAGConfig()
        assert config.knowledge_backend == "in-memory"
        assert config.graph_backend == "networkx"
        assert config.embedding_model == "text-embedding-3-small"


class TestCompactionConfig:
    """Tests for CompactionConfig."""

    def test_defaults(self):
        """Test default values."""
        config = CompactionConfig()
        assert config.idle_timeout_minutes == 30
        assert config.event_batch_size == 50
        assert config.max_sessions_to_keep == 30


class TestConfig:
    """Tests for main Config class."""

    def test_defaults(self):
        """Test default configuration."""
        config = Config()

        assert config.version == "1.0"
        assert isinstance(config.project, ProjectConfig)
        assert isinstance(config.rag, RAGConfig)
        assert isinstance(config.compaction, CompactionConfig)

    def test_from_file_not_found(self):
        """Test loading from non-existent file."""
        with pytest.raises(FileNotFoundError):
            Config.from_file(Path("/nonexistent/config.yaml"))

    def test_from_file_with_data(self, tmp_path):
        """Test loading from valid YAML file."""
        config_data = {
            "version": "1.0",
            "project": {
                "name": "test-project",
                "memory_path": ".custom-memory",
            },
            "rag": {
                "knowledge_backend": "qdrant",
                "graph_backend": "networkx",
                "embedding_model": "text-embedding-3-large",
            },
            "compaction": {
                "idle_timeout_minutes": 60,
                "event_batch_size": 100,
                "max_sessions_to_keep": 15,
            },
        }

        config_file = tmp_path / "config.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config_data, f)

        config = Config.from_file(config_file)

        assert config.version == "1.0"
        assert config.project.name == "test-project"
        assert config.project.memory_path == ".custom-memory"
        assert config.rag.knowledge_backend == "qdrant"
        assert config.rag.embedding_model == "text-embedding-3-large"
        assert config.compaction.idle_timeout_minutes == 60
        assert config.compaction.max_sessions_to_keep == 15

    def test_from_file_partial_data(self, tmp_path):
        """Test loading from partial YAML file."""
        config_file = tmp_path / "config.yaml"
        with open(config_file, "w") as f:
            yaml.dump({"project": {"name": "minimal"}}, f)

        config = Config.from_file(config_file)

        assert config.project.name == "minimal"
        # Defaults should be used for missing sections
        assert config.rag.knowledge_backend == "in-memory"

    def test_from_project_not_exists(self, tmp_path):
        """Test loading from non-initialized project."""
        config = Config.from_project(tmp_path)

        # Should return default config
        assert config.version == "1.0"
        assert config.project.name == "auto-detect"

    def test_from_project_with_config(self, temp_project):
        """Test loading from initialized project."""
        config_path = temp_project / ".team-agent" / "memory" / "config.yaml"
        config_path.parent.mkdir(parents=True, exist_ok=True)

        config_data = {"project": {"name": "initialized-project"}}
        with open(config_path, "w") as f:
            yaml.dump(config_data, f)

        config = Config.from_project(temp_project)

        assert config.project.name == "initialized-project"

    def test_to_yaml(self):
        """Test YAML serialization."""
        config = Config()
        config.project.name = "test-project"

        yaml_str = config.to_yaml()

        assert "version: '1.0'" in yaml_str
        assert "name: test-project" in yaml_str

    def test_memory_dir_property(self):
        """Test memory_dir property."""
        config = Config()
        config.project.memory_path = ".team-agent/memory"

        assert config.memory_dir == Path(".team-agent/memory")

    def test_events_dir_property(self):
        """Test events_dir property."""
        config = Config()

        assert config.events_dir == Path(".team-agent/memory/events")

    def test_index_knowledge_dir_property(self):
        """Test index_knowledge_dir property."""
        config = Config()

        assert config.index_knowledge_dir == Path(".team-agent/memory/index/knowledge")

    def test_index_graph_dir_property(self):
        """Test index_graph_dir property."""
        config = Config()

        assert config.index_graph_dir == Path(".team-agent/memory/index/graph")

    def test_sessions_dir_property(self):
        """Test sessions_dir property."""
        config = Config()

        assert config.sessions_dir == Path(".team-agent/memory/sessions")


class TestEnsureMemoryStructure:
    """Tests for ensure_memory_structure function."""

    def test_creates_all_directories(self, tmp_path):
        """Test all required directories are created."""
        base_path = tmp_path / "project"
        base_path.mkdir()

        ensure_memory_structure(base_path)

        expected_dirs = [
            base_path / ".team-agent" / "memory" / "events",
            base_path / ".team-agent" / "memory" / "index" / "knowledge",
            base_path / ".team-agent" / "memory" / "index" / "graph",
            base_path / ".team-agent" / "memory" / "sessions",
            base_path / ".team-agent" / "skills",
        ]

        for d in expected_dirs:
            assert d.exists(), f"Expected directory {d} not found"
            assert d.is_dir(), f"Expected {d} to be a directory"

    def test_idempotent(self, tmp_path):
        """Test running multiple times doesn't fail."""
        base_path = tmp_path / "project"
        base_path.mkdir()

        # Run twice
        ensure_memory_structure(base_path)
        ensure_memory_structure(base_path)

        # Should still work
        assert (base_path / ".team-agent" / "memory" / "events").exists()


class TestGetProjectRoot:
    """Tests for get_project_root function."""

    def test_no_project(self, tmp_path, monkeypatch):
        """Test when no project is found."""
        monkeypatch.chdir(tmp_path)

        root = get_project_root()

        assert root == tmp_path

    def test_with_team_agent_folder(self, tmp_path, monkeypatch):
        """Test when .team-agent folder exists."""
        monkeypatch.chdir(tmp_path)

        team_agent = tmp_path / ".team-agent"
        team_agent.mkdir()

        root = get_project_root()

        assert root == tmp_path

    def test_with_pyproject_toml(self, tmp_path, monkeypatch):
        """Test when pyproject.toml exists."""
        # Change to subdirectory
        subdir = tmp_path / "src"
        subdir.mkdir()
        monkeypatch.chdir(subdir)

        pyproject = tmp_path / "pyproject.toml"
        pyproject.touch()

        root = get_project_root()

        assert root == tmp_path
