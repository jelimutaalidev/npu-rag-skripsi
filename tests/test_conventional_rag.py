import pytest
from src.conventional_rag import conventional_rag, SYSTEM_PROMPT
from unittest.mock import MagicMock


def test_conventional_rag_returns_answer():
    """Test that conventional RAG produces an answer from mock context."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Grade A diberikan untuk nilai 85-100."),
        MagicMock(page_content="Skala nilai: A=85-100, B=70-84, C=55-69."),
    ]

    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Grade A diberikan untuk nilai 85-100.")

    result = conventional_rag("Berapa nilai untuk Grade A?", mock_retriever, mock_llm)

    assert "answer" in result
    assert "contexts" in result
    assert len(result["contexts"]) == 2
    assert isinstance(result["answer"], str)
    assert len(result["answer"]) > 0
