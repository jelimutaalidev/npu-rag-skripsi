import pytest
from src.agentic_rag import build_agentic_rag, SYSTEM_PROMPT
from unittest.mock import MagicMock, patch


def test_build_agentic_rag_returns_callable():
    """Test that build_agentic_rag returns a callable function."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Test context"),
    ]

    mock_llm = MagicMock()

    # We can't test the full agent invoke without a real LLM,
    # but we can verify the builder returns a callable
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)
