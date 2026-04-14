"""Team Agent Memory System - Python 3.11+ implementation."""

__version__ = "1.0.0"

from team_agent.event_logger import EventLogger, Event
from team_agent.compactor import Compactor
from team_agent.config import Config
from team_agent.rag.knowledge import KnowledgeRAG
from team_agent.rag.graph import GraphRAG

__all__ = [
    "EventLogger",
    "Event",
    "Compactor",
    "Config",
    "KnowledgeRAG",
    "GraphRAG",
]
