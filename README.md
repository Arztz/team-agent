# Team Agent Memory System

Persistent context storage for multi-agent workflows. Enables agents to share context, query history, and maintain continuity across sessions.

## Features

- **Event-Sourced Chronicle** — All significant actions logged as events
- **Dual RAG** — Knowledge RAG (semantic search) + Graph RAG (entity relationships)
- **Session Compaction** — Automatic markdown summaries on session end
- **Per-Project Setup** — `team-agent init` bootstraps each project

## Installation

```bash
# Clone or copy to your project
cd your-project
pip install -e .
```

Or run directly without installation:
```bash
python -m team_agent <command>
```

## Quick Start

### 1. Initialize Project

```bash
python -m team_agent init
```

Creates:
```
.team-agent/
├── memory/
│   ├── config.yaml
│   ├── events/          # JSONL event logs
│   ├── index/knowledge/ # Semantic search
│   ├── index/graph/    # Entity relationships
│   └── sessions/       # Markdown summaries
└── skills/
    └── memory-agent.md # Skill definitions
```

Also appends to `AGENTS.md` with memory workflow instructions.

### 2. Log Events

Record significant actions during your session:

```bash
# File created
python -m team_agent log-event file_created '{"file_path": "src/api/user.ts", "description": "Created user API endpoint"}'

# Decision made
python -m team_agent log-event decision_made '{"decision": "use_prisma_orm", "rationale": "Type-safe database queries"}'

# Context shared (agent-to-agent)
python -m team_agent log-event context_shared '{"summary": "Backend API ready", "details": "GET /users/:id now returns full profile", "shared_with": ["frontend_agent"]}'

# Error resolved
python -m team_agent log-event error_resolved '{"error_message": "connection_timeout", "root_cause": "missing_database_url", "fix_applied": "Added env var"}'
```

### 3. Query Memory

Search past events semantically:

```bash
python -m team_agent query-memory "what did backend change"
```

Output:
```
Knowledge RAG results for 'what did backend change':
  [0.923] Created user API endpoint at src/api/user.ts...
  [0.887] Fixed connection_timeout error...

Graph RAG results:
  agent: backend_agent
  file: src/api/user.ts
  error: connection_timeout
```

### 4. Get Session Context

```bash
python -m team_agent get-context 2026-04-14-001
```

### 5. Compact Session

Generate markdown summary:

```bash
python -m team_agent compact-session
# or specific session:
python -m team_agent compact-session 2026-04-14-001
```

### 6. List Milestones

```bash
python -m team_agent list-milestones --limit 10
```

### 7. Check Status

```bash
python -m team_agent memory-status
```

## Event Types

| Event Type | Description | Payload |
|------------|-------------|---------|
| `file_created` | New file created | `{file_path, description}` |
| `file_changed` | File modified | `{file_path, change_type, description}` |
| `file_deleted` | File removed | `{file_path}` |
| `decision_made` | Key decision | `{decision, rationale, alternatives?}` |
| `error_resolved` | Bug fixed | `{error_message, root_cause, fix_applied}` |
| `context_shared` | Share with other agents | `{summary, details?, shared_with}` |
| `task_started` | Task began | `{task_name, description}` |
| `task_completed` | Task finished | `{task_name, result}` |
| `custom` | Agent-defined | `{custom_type, ...}` |

## Configuration

Edit `.team-agent/memory/config.yaml`:

```yaml
version: "1.0"
project:
  name: my-project
rag:
  knowledge_backend: in-memory
  graph_backend: networkx
  embedding_model: text-embedding-3-small
compaction:
  idle_timeout_minutes: 30
  event_batch_size: 50
  max_sessions_to_keep: 30
```

## Project Structure

```
team_agent/
├── __main__.py        # CLI entry point
├── config.py          # Config handling
├── event_logger.py    # JSONL event storage
├── compactor.py       # Session → markdown
├── rag/
│   ├── knowledge.py   # Knowledge RAG (semantic)
│   └── graph.py      # Graph RAG (entities)
└── skill/
    └── memory_agent.py # Skill file generator
```

## How It Works

1. **Init** — Create folder structure, config, skill file
2. **Log** — Agent actions → events → JSONL + RAG index
3. **Query** — Semantic + graph search across events
4. **Compact** — Session end → markdown summary

## Development

### Run Tests

```bash
pip install pytest pytest-cov
pytest tests/ -v
```

### Run with Coverage

```bash
pytest tests/ --cov=team_agent --cov-report=html
```

## License

MIT# team-agent
# team-agent
