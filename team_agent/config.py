"""Configuration handling for Team Agent Memory System."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


@dataclass
class ProjectConfig:
    """Project-specific configuration."""

    name: str = "auto-detect"
    memory_path: str = ".team-agent/memory"


@dataclass
class RAGConfig:
    """RAG configuration."""

    knowledge_backend: str = "in-memory"
    graph_backend: str = "networkx"
    embedding_model: str = "text-embedding-3-small"


@dataclass
class CompactionConfig:
    """Compaction settings."""

    idle_timeout_minutes: int = 30
    event_batch_size: int = 50
    max_sessions_to_keep: int = 30


@dataclass
class Config:
    """Main configuration class."""

    version: str = "1.0"
    project: ProjectConfig = field(default_factory=ProjectConfig)
    rag: RAGConfig = field(default_factory=RAGConfig)
    compaction: CompactionConfig = field(default_factory=CompactionConfig)

    @classmethod
    def from_file(cls, path: Path) -> "Config":
        """Load configuration from a YAML file."""
        if not path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        project_data = data.get("project", {})
        rag_data = data.get("rag", {})
        compaction_data = data.get("compaction", {})

        return cls(
            version=data.get("version", "1.0"),
            project=ProjectConfig(**project_data) if project_data else ProjectConfig(),
            rag=RAGConfig(**rag_data) if rag_data else RAGConfig(),
            compaction=CompactionConfig(**compaction_data)
            if compaction_data
            else CompactionConfig(),
        )

    @classmethod
    def from_project(cls, project_path: Path) -> "Config":
        """Load configuration from a project directory."""
        config_path = project_path / ".team-agent" / "memory" / "config.yaml"
        if config_path.exists():
            return cls.from_file(config_path)
        return cls()

    def to_yaml(self) -> str:
        """Serialize configuration to YAML string."""
        return yaml.dump(
            {
                "version": self.version,
                "project": {
                    "name": self.project.name,
                    "memory_path": self.project.memory_path,
                },
                "rag": {
                    "knowledge_backend": self.rag.knowledge_backend,
                    "graph_backend": self.rag.graph_backend,
                    "embedding_model": self.rag.embedding_model,
                },
                "compaction": {
                    "idle_timeout_minutes": self.compaction.idle_timeout_minutes,
                    "event_batch_size": self.compaction.event_batch_size,
                    "max_sessions_to_keep": self.compaction.max_sessions_to_keep,
                },
            },
            default_flow_style=False,
            sort_keys=False,
        )

    @property
    def memory_dir(self) -> Path:
        """Get the memory directory path."""
        return Path(self.project.memory_path)

    @property
    def events_dir(self) -> Path:
        """Get the events directory path."""
        return self.memory_dir / "events"

    @property
    def index_knowledge_dir(self) -> Path:
        """Get the knowledge index directory path."""
        return self.memory_dir / "index" / "knowledge"

    @property
    def index_graph_dir(self) -> Path:
        """Get the graph index directory path."""
        return self.memory_dir / "index" / "graph"

    @property
    def sessions_dir(self) -> Path:
        """Get the sessions directory path."""
        return self.memory_dir / "sessions"


def get_project_root() -> Path:
    """Get the project root directory."""
    # Start from current directory and look for .team-agent or pyproject.toml
    current = Path.cwd()

    # Check for .team-agent folder
    if (current / ".team-agent").exists():
        return current

    # Walk up to find project root
    for parent in current.parents:
        if (parent / ".team-agent").exists():
            return parent
        if (parent / "pyproject.toml").exists() or (parent / "package.json").exists():
            return parent

    return current


def ensure_memory_structure(base_path: Path) -> None:
    """Ensure all memory directories exist."""
    dirs = [
        base_path / ".team-agent" / "memory" / "events",
        base_path / ".team-agent" / "memory" / "index" / "knowledge",
        base_path / ".team-agent" / "memory" / "index" / "graph",
        base_path / ".team-agent" / "memory" / "sessions",
        base_path / ".team-agent" / "skills",
    ]

    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
