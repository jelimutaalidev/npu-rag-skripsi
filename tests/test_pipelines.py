"""Smoke tests: verify both pipelines produce valid output on sample questions."""
import pytest
from unittest.mock import MagicMock

SAMPLE_QUESTIONS = [
    "Berapa batas nilai untuk Grade A?",
    "Berapa SKS maksimal per semester?",
]

def test_conventional_rag_smoke():
    """Conventional RAG produces non-empty answers for sample questions."""
    from src.conventional_rag import conventional_rag
    
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Grade A: 85-100, Grade B: 70-84"),
        MagicMock(page_content="SKS maksimal: 24"),
    ]
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Grade A adalah 85-100.")
    
    for q in SAMPLE_QUESTIONS:
        result = conventional_rag(q, mock_retriever, mock_llm)
        assert result["answer"], f"Empty answer for: {q}"
        assert len(result["contexts"]) > 0, f"No contexts for: {q}"

def test_agentic_rag_smoke():
    """Agentic RAG builder returns a callable."""
    from src.agentic_rag import build_agentic_rag
    
    mock_retriever = MagicMock()
    mock_llm = MagicMock()
    
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)

def test_load_eval_dataset():
    """Eval dataset has at least 5 questions."""
    from src.evaluate import load_eval_dataset
    
    questions = load_eval_dataset("data/eval/eval_questions.jsonl")
    assert len(questions) >= 5
