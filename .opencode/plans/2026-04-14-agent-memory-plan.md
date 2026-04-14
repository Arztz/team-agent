# Agent Memory System - Implementation Plan

**Date:** 2026-04-14  
**Based on:** `docs/superpowers/specs/2026-04-14-agent-memory-design.md`

---

## Phase 1: Core Infrastructure

### 1.1 Project Setup & CLI

- [ ] **1.1.1** Create `team-agent init` CLI command
  - Input: `--project-path` (optional), `--rag-backend` (optional)
  - Output: Folder structure at `.team-agent/memory/`
  
- [ ] **1.1.2** Create folder structure:
  - `.team-agent/memory/config.yaml`
  - `.team-agent/memory/events/`
  - `.team-agent/memory/index/knowledge/`
  - `.team-agent/memory/index/graph/`
  - `.team-agent/memory/sessions/`

- [ ] **1.1.3** Create `config.yaml` template:
  ```yaml
  version: "1.0"
  project:
    name: <project-name>
    memory_path: .team-agent/memory
  rag:
    knowledge_backend: in-memory
    graph_backend: networkx
    embedding_model: text-embedding-3-small
  compaction:
    idle_timeout_minutes: 30
    event_batch_size: 50
  ```

### 1.2 Event Logging System

- [ ] **1.2.1** Define event schemas (TypeScript/types)
- [ ] **1.2.2** Create event logger class
  - Methods: `log(event)`, `getEvents(sessionId)`, `getEventsByAgent(agentId)`
- [ ] **1.2.3** Implement JSONL storage
  - One file per session: `events/YYYY-MM-DD.jsonl`
  - Append-only for performance

### 1.3 Session Compaction

- [ ] **1.3.1** Create compactor class
  - Input: session events
  - Output: markdown summary
- [ ] **1.3.2** Implement timeout-based trigger (30 min default)
- [ ] **1.3.3** Implement manual trigger (`compact-session` tool)

---

## Phase 2: RAG Integration

### 2.1 Knowledge RAG

- [ ] **2.1.1** Create chunk generator
  - Input: event
  - Output: semantic chunk with embedding
- [ ] **2.1.2** Implement vector store interface
  - Support: in-memory (Phase 1), Qdrant/Chroma (future)
- [ ] **2.1.3** Implement semantic query method

### 2.2 Graph RAG

- [ ] **2.2.1** Define entity types
- [ ] **2.2.2** Define relationship types
- [ ] **2.2.3** Create graph indexer
  - On event: extract entities + relationships
  - Write to graph store
- [ ] **2.2.4** Implement graph query method

### 2.3 Hybrid Query

- [ ] **2.3.1** Create query interface
  - Input: natural language query
  - Output: combined Knowledge + Graph results

---

## Phase 3: SKILL.md

### 3.1 Skill File Creation

- [ ] **3.1.1** Create `.team-agent/skills/memory-agent.md`
- [ ] **3.1.2** Document all tools in SKILL format
- [ ] **3.1.3** Include tool schemas (JSON schema)

### 3.2 Tool Implementations

- [ ] **3.2.1** `log_event` — record milestone
- [ ] **3.2.2** `query_memory` — search events
- [ ] **3.2.3** `get_context` — full details + diffs
- [ ] **3.2.4** `compact_session` — manual trigger
- [ ] **3.2.5** `list_milestones` — recent events
- [ ] **3.2.6** `memory_status` — stats

---

## Phase 4: AGENTS.md Integration

### 4.1 Append to AGENTS.md

- [ ] **4.1.1** Create memory system section text
- [ ] **4.1.2** Implement append in `team-agent init`
- [ ] **4.1.3** Include:
  - Session start instructions
  - Milestone logging guide
  - Context query examples

---

## Phase 5: Polish

### 5.1 Auto-Load

- [ ] **5.1.1** Implement session start loader
  - Load 3 recent summaries
  - Prepend to context

### 5.2 Configuration

- [ ] **5.2.1** Add `memory_path` config option
- [ ] **5.2.2** Support custom RAG backends
- [ ] **5.2.3** Add timeout configuration

---

## Implementation Order

```
1. folder structure + config → 2. event logging → 3. compaction
4. Knowledge RAG → 5. Graph RAG → 6. skill tools
7. AGENTS.md append → 8. auto-load → 9. config options
```

---

## Decisions Made

- **Language:** Python 3.11+
- **RAG:** Knowledge RAG + Graph RAG (full implementation)
- **Compaction:** Auto-timeout (30min) + manual trigger
- **AGENTS.md:** Create if doesn't exist, then append

## Open Questions (to decide during implementation)

1. **RAG backend:** Start with in-memory, add Qdrant later?
2. **Embedding:** Use API calls or local model?
3. **Testing:** Add tests alongside or after?

---

## Implementation Notes

### Session ID Format
`YYYY-MM-DD-###` (e.g., `2026-04-14-001`)

### Event Storage
- Format: JSONL (one JSON per line)
- Files: `events/2026-04-14.jsonl` (one file per day)
- Reason: Append-only is fast, easy to parse

### RAG Indexing Timing
- Knowledge RAG: On milestone hit (immediate)
- Graph RAG: On milestone hit (immediate)
- This ensures data is indexed even if session ends abruptly

### config.yaml defaults
```yaml
version: "1.0"
project:
  name: auto-detect
rag:
  knowledge_backend: in-memory
  graph_backend: networkx
  embedding_model: text-embedding-3-small
compaction:
  idle_timeout_minutes: 30
  event_batch_size: 50
  max_sessions_to_keep: 30
```

### context_shared Event
```typescript
interface ContextSharedEvent {
  event_type: "context_shared";
  payload: {
    summary: string;        // short description
    details?: string;       // full context
    shared_with: string[];  // target agent(s)
  };
}
```