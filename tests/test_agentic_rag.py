import pytest
from src.agentic_rag import build_agentic_rag, SYSTEM_PROMPT, _extract_contexts, MAX_ITERATIONS
from unittest.mock import MagicMock, patch


def test_build_agentic_rag_returns_callable():
    """Test that build_agentic_rag returns a callable function."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Test context"),
    ]

    mock_llm = MagicMock()

    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)


def test_extract_contexts_from_tool_messages():
    """Test that _extract_contexts correctly extracts tool message content."""
    tool_msg = MagicMock()
    tool_msg.type = "tool"
    tool_msg.content = "Retrieved context here"

    ai_msg = MagicMock()
    ai_msg.type = "ai"
    ai_msg.content = "Final answer"

    contexts = _extract_contexts([ai_msg, tool_msg, ai_msg])
    assert contexts == ["Retrieved context here"]


def test_extract_contexts_ignores_non_tool_messages():
    """Test that _extract_contexts ignores non-tool messages."""
    ai_msg = MagicMock()
    ai_msg.type = "ai"
    ai_msg.content = "Some answer"

    human_msg = MagicMock()
    human_msg.type = "human"
    human_msg.content = "Some question"

    contexts = _extract_contexts([ai_msg, human_msg])
    assert contexts == []


def test_max_iterations_constant():
    """Test that MAX_ITERATIONS is set to prevent runaway loops."""
    assert MAX_ITERATIONS == 5


def test_system_prompt_defined():
    """Test that SYSTEM_PROMPT is defined and non-empty."""
    assert SYSTEM_PROMPT
    assert isinstance(SYSTEM_PROMPT, str)
    assert len(SYSTEM_PROMPT) > 50


def test_rewrite_prompt_includes_placeholders():
    """Test that REWRITE_PROMPT includes required placeholders."""
    from src.agentic_rag import REWRITE_PROMPT
    assert "{previous_queries}" in REWRITE_PROMPT
    assert "Previous search queries" in REWRITE_PROMPT
    assert "{unanswered_info}" in REWRITE_PROMPT
    assert "Unanswered sub-questions" in REWRITE_PROMPT


def test_grade_prompt_checks_for_answer():
    """Test that GRADE_SUB_PROMPT checks for specific answer per sub-question."""
    from src.agentic_rag import GRADE_SUB_PROMPT
    assert "JAWABAN spesifik" in GRADE_SUB_PROMPT
    assert "Sub-pertanyaan" in GRADE_SUB_PROMPT
    assert "YA" in GRADE_SUB_PROMPT
