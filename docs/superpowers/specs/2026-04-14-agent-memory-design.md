# Agent Memory System Design

**Date:** 2026-04-14  
**Status:** Draft for Review

---

## 1. Overview

**Problem:** Multiple agents (backend + frontend) need to share context. Sessions often end abruptly, losing important context.

**Solution:** Event-sourced chronicle with dual RAG (Knowledge + Graph), per-project setup via `team-agent init`. All memory operations via SKILL.md.

---

## 2. Project Structure

```
<project-root>/
├── .team-agent/
│   ├── memory/
│   │   ├── config.yaml
│   │   ├── events/YYYY-MM-DD.jsonl
│   │   ├── index/knowledge/ + graph/
│   │   └── sessions/YYYY-MM-DD-session.md
│   └── skills/
│       └── memory-agent.md    # ALL memory operations here
```

---

## 3. CLI Only

**Command:** `team-agent init`

Does:
1. Creates `.team-agent/memory/` folder structure
2. Creates `.team-agent/skills/memory-agent.md`
3. Appends memory workflow to `AGENTS.md`

---

## 4. Event Schema

**Core Events (system-defined):**
- `file_created`, `file_changed`, `file_deleted`
- `decision_made`, `error_resolved`
- `context_shared` — for agent-to-agent sharing
- `task_started`, `task_completed`

**Custom Events (agent-defined):**
- `custom` type with agent-defined payload

Each event includes: `event_id`, `session_id`, `agent_id`, `timestamp`, `event_type`, `payload`

---

## 5. RAG Implementation

### Knowledge RAG
- Chunks: semantic summaries of milestones
- Query: "what happened?"

### Graph RAG
- Entities: agent, file, decision, error, session
- Relationships: created, modified, fixed, affected, dependent_on
- Query: "who → did what → affected what?"

---

## 6. Session Flow

1. **`team-agent init`** → creates folders + skill file + appends to AGENTS.md
2. **Session start** → auto-load 3 recent session summaries
3. **Agent acts** → logs events via skill tools
4. **Milestone hit** → indexed to both RAG layers
5. **Session timeout/close** → compact-session runs → markdown export
6. **On-demand** → agent queries full context, pulls diffs

---

## 7. SKILL.md Tools

All memory operations in `memory-agent.md`:

| Tool | Purpose |
|------|---------|
| `log_event` | Record milestone event |
| `query_memory` | Search event history |
| `get_context` | Get detailed context + diffs |
| `compact_session` | Manually trigger compaction |
| `list_milestones` | Show recent events |
| `memory_status` | Show memory stats |

---

## 8. AGENTS.md Addition

Append this to existing AGENTS.md on `team-agent init`:

```markdown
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
```

---

## 9. Implementation Phases

1. **Core:** folder structure, event logging, compaction, `team-agent init`
2. **RAG:** Knowledge + Graph indexing, query interface
3. **Skill:** `memory-agent.md` with all tool implementations
4. **Polish:** auto-load, timeout compaction

---

## 10. Implementation Technology

| Component | Technology |
|-----------|------------|
| Language | **Python 3.11+** |
| RAG | Knowledge RAG + Graph RAG (full) |
| Compaction | Auto-timeout (30min) + manual |
| Embedding | text-embedding-3-small |

## 11. Open Questions

1. **RAG backend:** Qdrant / Chroma / FAISS / in-memory?

---

## 11. Designer's Notes & Questions

### 11.1 Clarification on "session_id"

**Decision:** `YYYY-MM-DD-###` format (e.g., `2026-04-14-001`)

### 11.2 Event Cleanup

**Decision:** Keep last N sessions (configurable, default: 30)

### context_shared Event

Key fields for sharing info between agents:
- `summary`: short description of shared info
- `details`: full context (optional)
- `shared_with`: target agent(s)