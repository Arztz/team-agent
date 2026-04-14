# Agents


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
