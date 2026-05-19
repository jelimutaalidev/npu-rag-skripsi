import pytest
from src.agentic_rag import build_agentic_rag, SYSTEM_PROMPT
from unittest.mock import MagicMock

def test_build_agentic_rag_returns_callable():
    """Test that build_agentic_rag returns a callable function."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Test context"),
    ]
    
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Test answer")
    
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)

def test_agentic_rag_full_loop():
    """Test the full agentic RAG loop with mocks."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.side_effect = [
        [MagicMock(page_content="Context from first retrieval")],
        [MagicMock(page_content="Context from second retrieval")],
    ]
    
    mock_llm = MagicMock()
    mock_llm.invoke.side_effect = [
        MagicMock(content="rewritten query"),
        MagicMock(content="Final answer based on context"),
    ]
    
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    result = agent_fn("Test question?")
    
    assert "answer" in result
    assert "contexts" in result
    assert len(result["contexts"]) == 2
    assert mock_retriever.invoke.call_count == 2
    assert mock_llm.invoke.call_count == 2
