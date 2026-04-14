"""Integration tests for initialization flow."""

import json
from pathlib import Path

import pytest

from team_agent.config import Config, ensure_memory_structure
from team_agent.__main__ import cmd_init


class TestInit:
    """Tests for the initialization flow."""

    def test_ensure_memory_structure(self, temp_project):
        """Test that ensure_memory_structure creates all directories."""
        ensure_memory_structure(temp_project)

        expected_dirs = [
            temp_project / ".team-agent" / "memory" / "events",
            temp_project / ".team-agent" / "memory" / "index" / "knowledge",
            temp_project / ".team-agent" / "memory" / "index" / "graph",
            temp_project / ".team-agent" / "memory" / "sessions",
            temp_project / ".team-agent" / "skills",
        ]

        for d in expected_dirs:
            assert d.exists()
            assert d.is_dir()

    def test_cmd_init_creates_config(self, temp_project):
        """Test that cmd_init creates config.yaml."""

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        config_path = temp_project / ".team-agent" / "memory" / "config.yaml"
        assert config_path.exists()

        # Verify config content
        content = config_path.read_text()
        assert "version:" in content
        assert "project:" in content
        assert "rag:" in content
        assert "compaction:" in content

    def test_cmd_init_creates_skill_file(self, temp_project):
        """Test that cmd_init creates memory-agent.md."""

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        skill_path = temp_project / ".team-agent" / "skills" / "memory-agent.md"
        assert skill_path.exists()

        content = skill_path.read_text()
        assert "Memory Agent Skill" in content
        assert "log_event" in content
        assert "query_memory" in content
        assert "get_context" in content

    def test_cmd_init_creates_agents_md(self, temp_project):
        """Test that cmd_init creates/updates AGENTS.md."""

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        agents_path = temp_project / "AGENTS.md"
        assert agents_path.exists()

        content = agents_path.read_text()
        assert "Memory System" in content

    def test_cmd_init_idempotent(self, temp_project):
        """Test that running init twice doesn't fail."""

        class Args:
            project_path = str(temp_project)

        result1 = cmd_init(Args())
        result2 = cmd_init(Args())

        assert result1 == 0
        assert result2 == 0

    def test_cmd_init_project_name(self, temp_project):
        """Test that project name is set correctly."""

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        config_path = temp_project / ".team-agent" / "memory" / "config.yaml"
        content = config_path.read_text()

        # Should contain the project name
        assert "test_project" in content


class TestInitEdgeCases:
    """Tests for edge cases in initialization."""

    def test_init_without_existing_agents_md(self, temp_project):
        """Test init when AGENTS.md doesn't exist."""

        class Args:
            project_path = str(temp_project)

        # Ensure no AGENTS.md exists
        agents_path = temp_project / "AGENTS.md"
        if agents_path.exists():
            agents_path.unlink()

        result = cmd_init(Args())

        assert result == 0
        assert agents_path.exists()

    def test_init_with_existing_agents_md_without_memory_section(self, temp_project):
        """Test init when AGENTS.md exists but no memory section."""
        agents_path = temp_project / "AGENTS.md"
        agents_path.write_text("# Agents\n\n## Other Section\nSome content\n")

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        content = agents_path.read_text()
        assert "Memory System" in content

    def test_init_with_existing_agents_md_with_memory_section(self, temp_project):
        """Test init when AGENTS.md already has memory section."""
        agents_path = temp_project / "AGENTS.md"
        existing_content = "# Agents\n\n## Memory System\nAlready configured\n"
        agents_path.write_text(existing_content)

        class Args:
            project_path = str(temp_project)

        result = cmd_init(Args())

        assert result == 0

        # Should not duplicate the section
        content = agents_path.read_text()
        assert content.count("## Memory System") == 1


class TestInitDirectories:
    """Tests for directory structure created by init."""

    def test_events_directory(self, temp_project):
        """Test that events directory is created."""

        class Args:
            project_path = str(temp_project)

        cmd_init(Args())

        events_dir = temp_project / ".team-agent" / "memory" / "events"
        assert events_dir.exists()
        assert events_dir.is_dir()

    def test_index_knowledge_directory(self, temp_project):
        """Test that knowledge index directory is created."""

        class Args:
            project_path = str(temp_project)

        cmd_init(Args())

        knowledge_dir = temp_project / ".team-agent" / "memory" / "index" / "knowledge"
        assert knowledge_dir.exists()
        assert knowledge_dir.is_dir()

    def test_index_graph_directory(self, temp_project):
        """Test that graph index directory is created."""

        class Args:
            project_path = str(temp_project)

        cmd_init(Args())

        graph_dir = temp_project / ".team-agent" / "memory" / "index" / "graph"
        assert graph_dir.exists()
        assert graph_dir.is_dir()

    def test_sessions_directory(self, temp_project):
        """Test that sessions directory is created."""

        class Args:
            project_path = str(temp_project)

        cmd_init(Args())

        sessions_dir = temp_project / ".team-agent" / "memory" / "sessions"
        assert sessions_dir.exists()
        assert sessions_dir.is_dir()

    def test_skills_directory(self, temp_project):
        """Test that skills directory is created."""

        class Args:
            project_path = str(temp_project)

        cmd_init(Args())

        skills_dir = temp_project / ".team-agent" / "skills"
        assert skills_dir.exists()
        assert skills_dir.is_dir()
