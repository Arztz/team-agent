#!/usr/bin/env python3
"""Team Agent Memory System - CLI entry point.

Usage:
    python -m team_agent init [--project-path PATH]
    python -m team_agent log-event <type> <payload_json>
    python -m team_agent query-memory <query>
    python -m team_agent get-context <session_id>
    python -m team_agent compact-session [session_id]
    python -m team_agent list-milestones [--limit N]
    python -m team_agent memory-status

"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from team_agent.config import Config, ensure_memory_structure, get_project_root
from team_agent.event_logger import Event, EventLogger, EventType
from team_agent.compactor import Compactor
from team_agent.rag.knowledge import KnowledgeRAG
from team_agent.rag.graph import GraphRAG
from team_agent.utils import generate_session_id, get_memory_path


# ============================================================================
# Initialization
# ============================================================================


def cmd_init(args: argparse.Namespace) -> int:
    """Initialize the memory system in a project."""
    project_path = Path(args.project_path) if args.project_path else get_project_root()

    print(f"Initializing Team Agent Memory System in: {project_path}")

    # Create folder structure
    ensure_memory_structure(project_path)
    print("  Created folder structure")

    # Create config.yaml
    config_path = project_path / ".team-agent" / "memory" / "config.yaml"
    config = Config()
    config.project.name = project_path.name

    with open(config_path, "w", encoding="utf-8") as f:
        f.write(config.to_yaml())
    print(f"  Created config.yaml")

    # Create memory-agent.md skill file
    skill_path = project_path / ".team-agent" / "skills" / "memory-agent.md"
    create_skill_file(skill_path)
    print(f"  Created memory-agent.md")

    # Append to AGENTS.md
    agents_path = project_path / "AGENTS.md"
    append_to_agents_md(agents_path)
    print(f"  Updated AGENTS.md")

    print("\nMemory system initialized successfully!")
    return 0


def create_skill_file(skill_path: Path) -> None:
    """Create the memory-agent.md skill file."""
    content = """# Memory Agent Skill

Tools for interacting with the Team Agent Memory System.

## Overview

The memory system provides persistent context storage with dual RAG (Knowledge + Graph) for semantic and relational queries.

## Tools

### log_event

Record a milestone event to the memory system.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "event_type": {
      "type": "string",
      "enum": ["file_created", "file_changed", "file_deleted", "decision_made", "error_resolved", "context_shared", "task_started", "task_completed", "custom"],
      "description": "Type of event"
    },
    "payload": {
      "type": "object",
      "description": "Event payload (key-value pairs)"
    },
    "session_id": {
      "type": "string",
      "description": "Session ID (auto-generated if not provided)"
    }
  },
  "required": ["event_type", "payload"]
}
```

**Example:**
```json
{
  "event_type": "file_created",
  "payload": {
    "file_path": "src/main.py",
    "description": "Created main application entry point"
  }
}
```

### query_memory

Search events semantically using the Knowledge RAG.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "query": {
      "type": "string",
      "description": "Natural language query"
    },
    "limit": {
      "type": "integer",
      "default": 5,
      "description": "Maximum results"
    }
  },
  "required": ["query"]
}
```

### get_context

Get detailed context including events and diffs for a specific session.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "session_id": {
      "type": "string",
      "description": "Session ID to retrieve"
    }
  },
  "required": ["session_id"]
}
```

### compact_session

Manually trigger session compaction to generate markdown summary.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "session_id": {
      "type": "string",
      "description": "Session to compact (compacts all if not specified)"
    }
  }
}
```

### list_milestones

List recent milestone events.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "limit": {
      "type": "integer",
      "default": 20,
      "description": "Number of events to return"
    },
    "session_id": {
      "type": "string",
      "description": "Filter by session"
    }
  }
}
```

### memory_status

Get memory system statistics.

**Parameters:** None

**Returns:**
```json
{
  "event_count": 0,
  "session_count": 0,
  "knowledge_chunks": 0,
  "graph_entities": 0,
  "graph_relationships": 0
}
```
"""
    skill_path.parent.mkdir(parents=True, exist_ok=True)
    with open(skill_path, "w", encoding="utf-8") as f:
        f.write(content)


def append_to_agents_md(agents_path: Path) -> None:
    """Append memory system section to AGENTS.md."""
    memory_section = """

## Memory System

This project uses the Team Agent Memory System for persistent context.

### Session Start
- Read `.team-agent/memory/sessions/` for recent markdown summaries
- Load 3 most recent summaries into context

### Recording Milestones
- Use `memory-agent` skill for logging events
- Log events: file_created, file_changed, decision_made, error_resolved, context_shared, custom

### Context Query
- Use `query_memory` to search past events
- Use `get_context` for full details including diffs
"""

    if agents_path.exists():
        with open(agents_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Only append if not already present
        if "Memory System" not in content:
            with open(agents_path, "a", encoding="utf-8") as f:
                f.write(memory_section)
    else:
        # Create new AGENTS.md
        with open(agents_path, "w", encoding="utf-8") as f:
            f.write("# Agents\n")
            f.write(memory_section)


# ============================================================================
# Event Logging
# ============================================================================


def cmd_log_event(args: argparse.Namespace) -> int:
    """Log an event to the memory system."""
    memory_path = get_memory_path()

    config = Config.from_project(memory_path.parent.parent)
    event_logger = EventLogger(memory_path / "events")
    knowledge_rag = KnowledgeRAG(memory_path / "index" / "knowledge")
    graph_rag = GraphRAG(memory_path / "index" / "graph")

    # Get or generate session ID
    session_id = args.session_id or generate_session_id()
    agent_id = args.agent_id or "cli"

    # Parse event type
    event_type = args.event_type

    # Parse payload
    try:
        payload = json.loads(args.payload) if args.payload else {}
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON payload: {e}", file=sys.stderr)
        return 1

    # Log event
    event_id = event_logger.log_event(
        session_id=session_id,
        agent_id=agent_id,
        event_type=event_type,
        payload=payload,
    )

    # Index in RAG systems
    knowledge_rag.index_event(session_id, event_id, event_type, payload)
    graph_rag.index_event(event_id, session_id, event_type, agent_id, payload)

    print(f"Logged event {event_id} to session {session_id}")
    return 0


# ============================================================================
# Query
# ============================================================================


def cmd_query_memory(args: argparse.Namespace) -> int:
    """Query the memory system."""
    memory_path = get_memory_path()

    config = Config.from_project(memory_path.parent.parent)
    knowledge_rag = KnowledgeRAG(memory_path / "index" / "knowledge")
    graph_rag = GraphRAG(memory_path / "index" / "graph")

    # Query Knowledge RAG
    knowledge_results = knowledge_rag.query(args.query, limit=args.limit)

    # Query Graph RAG
    graph_results = graph_rag.query(args.query)

    # Print results
    print(f"Knowledge RAG results for '{args.query}':")
    print("-" * 40)
    for result in knowledge_results:
        print(f"  [{result.score:.3f}] {result.chunk.text[:80]}...")

    print(f"\nGraph RAG results:")
    print("-" * 40)
    for entity in graph_results[: args.limit]:
        print(f"  {entity.entity_type}: {entity.name}")

    return 0


def cmd_get_context(args: argparse.Namespace) -> int:
    """Get context for a session."""
    memory_path = get_memory_path()

    event_logger = EventLogger(memory_path / "events")
    compactor = Compactor(Config.from_project(memory_path.parent.parent), event_logger)

    # Get events
    events = event_logger.get_events(session_id=args.session_id)

    if not events:
        print(f"No events found for session {args.session_id}")
        return 1

    # Print summary
    print(f"Session: {args.session_id}")
    print(f"Event count: {len(events)}")
    print("-" * 40)

    # Show events
    for event in events:
        print(f"[{event.event_type}] {event.timestamp}")
        print(f"  Session: {event.session_id}, Agent: {event.agent_id}")
        for key, value in event.payload.items():
            print(f"  {key}: {value}")
        print()

    return 0


# ============================================================================
# Compaction
# ============================================================================


def cmd_compact_session(args: argparse.Namespace) -> int:
    """Compact session events to markdown."""
    memory_path = get_memory_path()

    config = Config.from_project(memory_path.parent.parent)
    event_logger = EventLogger(memory_path / "events")
    compactor = Compactor(config, event_logger)

    if args.session_id:
        # Compact specific session
        output_file = compactor.compact_session(args.session_id)
        if output_file:
            print(f"Compacted session to: {output_file}")
        else:
            print(f"No events found for session {args.session_id}")
    else:
        # Compact all pending
        count = compactor.compact_all_pending()
        print(f"Compacted {count} sessions")

    return 0


# ============================================================================
# List / Status
# ============================================================================


def cmd_list_milestones(args: argparse.Namespace) -> int:
    """List recent milestone events."""
    memory_path = get_memory_path()

    event_logger = EventLogger(memory_path / "events")

    events = event_logger.get_recent_events(limit=args.limit)

    if args.session_id:
        events = [e for e in events if e.session_id == args.session_id]

    print(f"Recent events (showing {len(events)} of {args.limit}):")
    print("-" * 60)

    for event in events:
        print(f"[{event.event_type}] {event.timestamp}")
        print(f"  Session: {event.session_id}, Agent: {event.agent_id}")
        for key, value in event.payload.items():
            print(f"  {key}: {value}")
        print()

    return 0


def cmd_memory_status(args: argparse.Namespace) -> int:
    """Show memory system statistics."""
    memory_path = get_memory_path()

    if not memory_path.exists():
        print("Memory system not initialized. Run 'python -m team_agent init' first.")
        return 1

    config = Config.from_project(memory_path.parent.parent)
    event_logger = EventLogger(memory_path / "events")
    knowledge_rag = KnowledgeRAG(memory_path / "index" / "knowledge")
    graph_rag = GraphRAG(memory_path / "index" / "graph")

    print("Memory System Status")
    print("=" * 40)
    print(f"Memory path: {memory_path}")
    print(f"Event files: {len(list((memory_path / 'events').glob('*.jsonl')))}")
    print(f"Session files: {len(list((memory_path / 'sessions').glob('*.md')))}")
    print()
    print(f"Total events: {event_logger.get_event_count()}")
    print(f"Knowledge chunks: {knowledge_rag.get_chunk_count()}")
    print(f"Graph entities: {graph_rag.get_entity_count()}")
    print(f"Graph relationships: {graph_rag.get_relationship_count()}")

    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Team Agent Memory System CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize memory system")
    init_parser.add_argument(
        "--project-path",
        help="Project path (default: auto-detect)",
    )

    # log-event command
    log_parser = subparsers.add_parser("log-event", help="Log an event")
    log_parser.add_argument("event_type", help="Event type")
    log_parser.add_argument("payload", help="Event payload (JSON)")
    log_parser.add_argument("--session-id", help="Session ID")
    log_parser.add_argument("--agent-id", help="Agent ID")

    # query-memory command
    query_parser = subparsers.add_parser("query-memory", help="Query memory")
    query_parser.add_argument("query", help="Query text")
    query_parser.add_argument("--limit", type=int, default=5, help="Result limit")

    # get-context command
    context_parser = subparsers.add_parser("get-context", help="Get session context")
    context_parser.add_argument("session_id", help="Session ID")

    # compact-session command
    compact_parser = subparsers.add_parser("compact-session", help="Compact session")
    compact_parser.add_argument("session_id", nargs="?", help="Session ID (optional)")

    # list-milestones command
    list_parser = subparsers.add_parser("list-milestones", help="List events")
    list_parser.add_argument("--limit", type=int, default=20, help="Event limit")
    list_parser.add_argument("--session-id", help="Filter by session")

    # memory-status command
    subparsers.add_parser("memory-status", help="Show status")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Dispatch to command handlers
    commands = {
        "init": cmd_init,
        "log-event": cmd_log_event,
        "query-memory": cmd_query_memory,
        "get-context": cmd_get_context,
        "compact-session": cmd_compact_session,
        "list-milestones": cmd_list_milestones,
        "memory-status": cmd_memory_status,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
