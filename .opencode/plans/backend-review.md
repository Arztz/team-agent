# Backend Review: Agent Memory System Implementation

**Review Date:** 2026-04-14  
**Based on:** 
- Plan: `.opencode/plans/2026-04-14-agent-memory-plan.md`
- Spec: `docs/superpowers/specs/2026-04-14-agent-memory-design.md`

---

## 1. Feasibility Assessment: ✅ Developable

**Verdict: YES, this is achievable with standard tools.**

The plan uses mature, well-understood technologies:
- **JSONL for event storage** — Industry standard for append-only logging
- **NetworkX for graph** — Mature Python library
- **In-memory vector store** — Simple array + cosine similarity for Phase 1
- **YAML config** — Standard across languages

---

## 2. Completeness: ⚠️ Missing Details

### Critical Gaps:

| Gap | Impact | Recommendation |
|-----|--------|----------------|
| **Programming Language** | Can't start implementation | Choose: **Python** (recommended for RAG/embedding work) or **TypeScript/Node.js** |
| **Session ID Management** | How is session_id tracked across CLI calls? | Need a `.team-agent/session-id` file or environment variable |
| **AGENTS.md Handling** | What if file doesn't exist? | Create with header + append, or warn + create new |
| **Auto-load Mechanism** | How does agent actually load summaries? | Document in skill that agent reads `sessions/*.md` on start |

### Minor Gaps:

1. **Embedding API Key** — Need to specify how to handle OpenAI API key (env var, config)
2. **Graceful Degradation** — What if embedding service fails? Log event but skip indexing
3. **Concurrent Access** — JSONL + in-memory isn't safe for parallel agents
4. **Index Persistence** — In-memory index is lost on restart; need file-based backup

---

## 3. Complexity Concerns: ⚠️ Consider Simplifications

### High Complexity Items:

1. **Dual RAG (Knowledge + Graph)**
   - **Issue:** Two separate indexes with different query patterns
   - **Simplification:** Start with Knowledge RAG only; add Graph if proven useful

2. **Entity/Relationship Extraction**
   - **Issue:** Extracting structured entities from freeform events requires NLP or careful prompting
   - **Simplification:** Use simple rule-based extraction (regex for file names, agent IDs) instead of ML

3. **Hybrid Query Merging**
   - **Issue:** How to combine and rank results from two different indexes
   - **Simplification:** Return Knowledge results by default; Graph for "who → what" queries

4. **Session Compaction Timing**
   - **Issue:** 30-min idle timeout requires background process/daemon
   - **Simplification:** Trigger on explicit `compact-session` call only; skip auto-timeout for MVP

---

## 4. Dependencies: 🔍 Needs External Libraries

### Recommended Tech Stack (Python):

| Component | Library | Justification |
|-----------|---------|---------------|
| CLI Framework | **Typer** or **Click** | Standard, easy to build `team-agent init` |
| Config | **PyYAML** | Already in plan (config.yaml) |
| JSONL | Built-in **json** | Native Python |
| Graph | **NetworkX** | In plan, mature |
| Vector Store | **numpy** (simple) or **FAISS** (future) | For embeddings |
| Embeddings | **openai** Python SDK | For `text-embedding-3-small` |
| Markdown | **markdown-it-py** or native | For session summaries |

### External Services:

1. **OpenAI API** — For embeddings (can swap for local model later)
2. *(Future)* **Qdrant/Chroma** — For persistent vector store

---

## 5. Questions & Concerns

### Technical Questions:

1. **How does the agent actually USE the skill file?** 
   - Is there a runtime that reads `.team-agent/skills/memory-agent.md`?
   
2. **What's the target runtime?** 
   - Is this meant to run alongside an LLM? How is skill execution triggered?

3. **JSONL concurrent writes?** 
   - If multiple agents run simultaneously, JSONL will corrupt
   - **Fix:** Use file locking or single-writer design

### Design Concerns:

1. **No delete/cleanup mechanism** — Events accumulate forever
   - Need: `max_sessions_to_keep` enforcement in compaction

2. **In-memory index lost on restart** — Re-indexing required each startup
   - Fix: Serialize knowledge index to file on write, load on startup

3. **Missing error responses** — No spec for error handling in skill tools

---

## 6. Suggested Simplifications (MVP)

**Recommended approach for Phase 1:**

```
Phase 1 (MVP):
├── team-agent init (folder + config + skill file)
├── JSONL event logging (append-only)
├── Session compaction → markdown
├── In-memory Knowledge RAG only (skip Graph)
└── Single-agent use (no concurrency)

Phase 2 (Future):
├── Graph RAG
├── Qdrant/Chroma backend
├── Concurrent access handling
└── Background compaction daemon
```

### Drop from MVP:
- ❌ Graph RAG (too complex for v1)
- ❌ Auto-timeout compaction (manual trigger only)
- ❌ Hybrid query (Knowledge-only)
- ❌ Auto-load on session start (document in skill instead)

---

## 7. Technology Recommendations

### Language: **Python 3.11+** (Recommended)

**Rationale:**
- Best ecosystem for RAG/embeddings (OpenAI SDK, NumPy, NetworkX)
- Easy CLI development with Typer
- Rich data processing libraries

### Alternative: **TypeScript/Node.js**

**Use if:**
- Team prefers TypeScript
- Need tighter integration with existing JS tooling
- Easier to package as npm CLI

### File Structure Recommendation:

```
team-agent/
├── src/
│   ├── cli.py              # team-agent init
│   ├── event_logger.py    # JSONL operations
│   ├── compactor.py        # Session → markdown
│   ├── rag/
│   │   ├── knowledge.py    # Knowledge RAG
│   │   └── graph.py       # Graph RAG (Phase 2)
│   └── skills/
│       └── memory_agent.py # Tool implementations
├── config.yaml
└── pyproject.toml
```

---

## 8. Final Assessment

| Aspect | Rating | Notes |
|--------|--------|-------|
| Feasibility | ✅ 9/10 | Achievable with standard tools |
| Completeness | ⚠️ 6/10 | Needs language decision + session mgmt |
| Complexity | ⚠️ 7/10 | Consider Graph RAG deferral |
| Dependencies | ✅ Clear | Python ecosystem is ready |

### Recommendation:

**Proceed with development**, but:
1. Choose **Python** as implementation language
2. Start with **Knowledge RAG only** (skip Graph for MVP)
3. Add **file locking** for concurrent safety
4. Clarify **how skills are executed** by the agent runtime

---

*End of Review*
