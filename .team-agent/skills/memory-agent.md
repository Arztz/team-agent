# Memory Agent Skill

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
