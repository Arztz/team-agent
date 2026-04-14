# Agent Memory System Tests

This directory contains comprehensive tests for the Team Agent Memory System.

## Test Coverage

### Unit Tests
- **`test_config.py`** - Configuration loading/parsing tests (21 tests)
- **`test_event_logger.py`** - Event logging and retrieval tests (23 tests)
- **`test_compactor.py`** - Session to markdown conversion tests (23 tests)
- **`test_rag_knowledge.py`** - Knowledge RAG indexing and query tests (24 tests)
- **`test_rag_graph.py`** - Graph RAG entities and relationships tests (40 tests)

### Integration Tests
- **`test_cli.py`** - CLI commands end-to-end tests (14 tests)
- **`test_init.py`** - Full init flow tests (13 tests)
- **`test_full_flow.py`** - Log → index → query → compact flow tests (8 tests)

## Test Fixtures

The `conftest.py` file provides shared fixtures:
- `temp_project` - Temporary directory with memory structure
- `memory_path` - Path to memory directory
- `config` - Config instance
- `event_logger` - EventLogger instance
- `compactor` - Compactor instance
- `knowledge_rag` - KnowledgeRAG instance
- `graph_rag` - GraphRAG instance
- `sample_events` - Sample events for testing
- `sample_events_today` - Events for current date

## Running Tests

### Run all tests:
```bash
cd /home/rut/Project/team-agent
python -m pytest tests/ -v
```

### Run specific test file:
```bash
python -m pytest tests/test_config.py -v
```

### Run with coverage:
```bash
python -m pytest tests/ --cov=team_agent --cov-report=html
```

### Run specific test class:
```bash
python -m pytest tests/test_event_logger.py::TestEventLogger -v
```

### Run specific test:
```bash
python -m pytest tests/test_config.py::TestConfig::test_from_file_with_data -v
```

## Test Results

All 166 tests pass:
- 21 configuration tests
- 23 event logger tests
- 23 compactor tests
- 24 knowledge RAG tests
- 40 graph RAG tests
- 14 CLI tests
- 13 init tests
- 8 full flow tests

## Requirements

- Python 3.10+
- pytest
- click (for CLI tests)
- pyyaml

Install dependencies:
```bash
pip install pytest pytest-cov click pyyaml
```