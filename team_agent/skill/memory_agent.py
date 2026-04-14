"""Skill package for memory-agent."""

from pathlib import Path


def generate_memory_agent_skill(skill_dir: Path) -> Path:
    """Generate the memory-agent.md skill file."""
    skill_path = skill_dir / "memory-agent.md"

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

### query_memory

Search events semantically using the Knowledge RAG.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "query": {"type": "string"},
    "limit": {"type": "integer", "default": 5}
  },
  "required": ["query"]
}
```

### get_context

Get detailed context for a specific session.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "session_id": {"type": "string"}
  },
  "required": ["session_id"]
}
```

### compact_session

Manually trigger session compaction.

**Parameters:**
```json
{
  "type": "object",
  "properties": {
    "session_id": {"type": "string"}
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
    "limit": {"type": "integer", "default": 20},
    "session_id": {"type": "string"}
  }
}
```

### memory_status

Get memory system statistics.

**Parameters:** None
"""
    skill_path.parent.mkdir(parents=True, exist_ok=True)
    with open(skill_path, "w", encoding="utf-8") as f:
        f.write(content)

    return skill_path
