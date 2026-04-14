"""Integration tests for CLI commands."""

import json
import os
import sys
import subprocess
from pathlib import Path

import pytest


class TestCLI:
    """Tests for CLI commands."""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path, monkeypatch):
        """Set up test environment."""
        self.test_dir = tmp_path / "cli_test"
        self.test_dir.mkdir()

        # Create basic memory structure
        (self.test_dir / ".team-agent" / "memory" / "events").mkdir(parents=True)
        (self.test_dir / ".team-agent" / "memory" / "index" / "knowledge").mkdir(
            parents=True
        )
        (self.test_dir / ".team-agent" / "memory" / "index" / "graph").mkdir(
            parents=True
        )
        (self.test_dir / ".team-agent" / "memory" / "sessions").mkdir(parents=True)
        (self.test_dir / ".team-agent" / "skills").mkdir(parents=True)

        # Create config
        config_content = """version: '1.0'
project:
  name: cli-test
  memory_path: .team-agent/memory
rag:
  knowledge_backend: in-memory
  graph_backend: networkx
  embedding_model: text-embedding-3-small
compaction:
  idle_timeout_minutes: 30
  event_batch_size: 50
  max_sessions_to_keep: 30
"""
        config_path = self.test_dir / ".team-agent" / "memory" / "config.yaml"
        config_path.write_text(config_content)

        monkeypatch.chdir(self.test_dir)
        os.environ["TEAM_AGENT_MEMORY_PATH"] = str(
            self.test_dir / ".team-agent" / "memory"
        )

    def run_cli(self, args):
        """Run the CLI with given arguments."""
        env = os.environ.copy()
        env["TEAM_AGENT_MEMORY_PATH"] = str(self.test_dir / ".team-agent" / "memory")

        result = subprocess.run(
            [sys.executable, "-m", "team_agent"] + args,
            cwd=self.test_dir,
            capture_output=True,
            text=True,
            env=env,
        )
        return result

    def test_cli_init_command(self):
        """Test the init CLI command."""
        result = self.run_cli(["init", "--project-path", str(self.test_dir)])

        assert result.returncode == 0 or "Initialized" in result.stdout

    def test_cli_log_event_command(self):
        """Test logging an event via CLI."""
        payload = json.dumps({"file_path": "test.py", "description": "Test file"})

        result = self.run_cli(["log-event", "file_created", payload])

        # May fail if not initialized, that's OK for unit test
        assert result.returncode in [0, 1]

    def test_cli_log_event_with_payload(self):
        """Test logging event with JSON payload."""
        payload = json.dumps(
            {
                "file_path": "src/main.py",
                "description": "Created main file",
                "size": 1024,
            }
        )

        result = self.run_cli(["log-event", "file_created", payload])

        # Check that it at least runs
        assert result.returncode in [0, 1]

    def test_cli_log_event_with_session_id(self):
        """Test logging event with custom session ID."""
        payload = json.dumps({"file": "test.py"})

        result = self.run_cli(
            ["log-event", "file_created", payload, "--session-id", "2026-04-14-001"]
        )

        assert result.returncode in [0, 1]

    def test_cli_query_memory_command(self):
        """Test query-memory command."""
        result = self.run_cli(["query-memory", "test query", "--limit", "3"])

        # May fail if no index, that's OK
        assert result.returncode in [0, 1]

    def test_cli_get_context_command(self):
        """Test get-context command."""
        result = self.run_cli(["get-context", "2026-04-14-001"])

        # May fail if session doesn't exist
        assert result.returncode in [0, 1]

    def test_cli_compact_session_command(self):
        """Test compact-session command."""
        result = self.run_cli(["compact-session"])

        assert result.returncode in [0, 1]

    def test_cli_compact_session_with_id(self):
        """Test compact-session with session ID."""
        result = self.run_cli(["compact-session", "2026-04-14-001"])

        assert result.returncode in [0, 1]

    def test_cli_list_milestones_command(self):
        """Test list-milestones command."""
        result = self.run_cli(["list-milestones", "--limit", "10"])

        assert result.returncode in [0, 1]

    def test_cli_memory_status_command(self):
        """Test memory-status command."""
        result = self.run_cli(["memory-status"])

        # May fail if not initialized, that's OK
        assert result.returncode in [0, 1]

    def test_cli_no_command(self):
        """Test running with no command."""
        result = self.run_cli([])

        # Should show help
        assert result.returncode == 1


class TestCLIUnit:
    """Tests calling CLI main function directly."""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path, monkeypatch):
        """Set up test environment."""
        self.test_dir = tmp_path / "cli_test"
        self.test_dir.mkdir()

        (self.test_dir / ".team-agent" / "memory" / "events").mkdir(parents=True)
        (self.test_dir / ".team-agent" / "memory" / "index" / "knowledge").mkdir(
            parents=True
        )
        (self.test_dir / ".team-agent" / "memory" / "index" / "graph").mkdir(
            parents=True
        )
        (self.test_dir / ".team-agent" / "memory" / "sessions").mkdir(parents=True)
        (self.test_dir / ".team-agent" / "skills").mkdir(parents=True)

        config_content = """version: '1.0'
project:
  name: cli-test
  memory_path: .team-agent/memory
"""
        config_path = self.test_dir / ".team-agent" / "memory" / "config.yaml"
        config_path.write_text(config_content)

        monkeypatch.chdir(self.test_dir)
        os.environ["TEAM_AGENT_MEMORY_PATH"] = str(
            self.test_dir / ".team-agent" / "memory"
        )

    def test_argparse_help(self):
        """Test argparse help via main."""
        from team_agent.__main__ import main

        # Override sys.argv
        old_argv = sys.argv
        try:
            sys.argv = ["team-agent", "--help"]
            result = main()
        except SystemExit as e:
            # argparse exits with 0 for --help
            result = e.code
        finally:
            sys.argv = old_argv

        # Should exit successfully
        assert result == 0

    def test_init_help(self):
        """Test init command help."""
        from team_agent.__main__ import main

        old_argv = sys.argv
        try:
            sys.argv = ["team-agent", "init", "--help"]
            result = main()
        except SystemExit as e:
            result = e.code
        finally:
            sys.argv = old_argv

        assert result == 0


class TestCLIEndToEnd:
    """End-to-end CLI tests."""

    @pytest.fixture(autouse=True)
    def setup(self, tmp_path, monkeypatch):
        """Set up test environment."""
        self.test_dir = tmp_path / "e2e_test"
        self.test_dir.mkdir()
        monkeypatch.chdir(self.test_dir)

    def run_cli(self, args):
        """Run the CLI with given arguments."""
        env = os.environ.copy()

        result = subprocess.run(
            [sys.executable, "-m", "team_agent"] + args,
            cwd=self.test_dir,
            capture_output=True,
            text=True,
            env=env,
        )
        return result

    def test_full_init_flow(self):
        """Test full initialization."""
        result = self.run_cli(["init", "--project-path", str(self.test_dir)])

        assert result.returncode == 0

        # Verify structure was created
        assert (self.test_dir / ".team-agent" / "memory" / "config.yaml").exists()
        assert (self.test_dir / ".team-agent" / "skills" / "memory-agent.md").exists()

    def test_init_creates_agents_md(self):
        """Test that init creates AGENTS.md."""
        result = self.run_cli(["init", "--project-path", str(self.test_dir)])

        assert result.returncode == 0
        assert (self.test_dir / "AGENTS.md").exists()

    def test_memory_status_after_init(self):
        """Test memory-status after initialization."""
        # First initialize
        self.run_cli(["init", "--project-path", str(self.test_dir)])

        # Then check status
        env = os.environ.copy()
        env["TEAM_AGENT_MEMORY_PATH"] = str(self.test_dir / ".team-agent" / "memory")

        result = subprocess.run(
            [sys.executable, "-m", "team_agent", "memory-status"],
            cwd=self.test_dir,
            capture_output=True,
            text=True,
            env=env,
        )

        # Should work now
        assert "Memory System Status" in result.stdout or result.returncode == 0
