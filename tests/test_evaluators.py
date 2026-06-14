import pytest
from unittest.mock import MagicMock, patch
from src.evaluators import correctness, relevance, groundedness, _get_grader_llm


def test_correctness_returns_evaluation_result():
    """Test that correctness evaluator returns an EvaluationResult."""
    with patch("src.evaluators._get_grader_llm") as mock_llm_factory:
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value.invoke.return_value = {
            "explanation": "The answer matches",
            "correct": True,
        }
        mock_llm_factory.return_value = mock_llm

        result = correctness(
            inputs={"question": "What is X?"},
            outputs={"answer": "X is Y."},
            reference_outputs={"answer": "X is Y."},
        )
        assert result.key == "correctness"
        assert result.score is True


def test_correctness_skips_without_ground_truth():
    """Test that correctness returns None score when no ground truth."""
    result = correctness(
        inputs={"question": "What is X?"},
        outputs={"answer": "X is Y."},
        reference_outputs={},
    )
    assert result.key == "correctness"
    assert result.score is None


def test_relevance_returns_evaluation_result():
    """Test that relevance evaluator returns an EvaluationResult."""
    with patch("src.evaluators._get_grader_llm") as mock_llm_factory:
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value.invoke.return_value = {
            "explanation": "The answer is relevant",
            "relevant": True,
        }
        mock_llm_factory.return_value = mock_llm

        result = relevance(
            inputs={"question": "What is X?"},
            outputs={"answer": "X is Y."},
        )
        assert result.key == "relevance"
        assert result.score is True


def test_groundedness_returns_evaluation_result():
    """Test that groundedness evaluator returns an EvaluationResult."""
    with patch("src.evaluators._get_grader_llm") as mock_llm_factory:
        mock_llm = MagicMock()
        mock_llm.with_structured_output.return_value.invoke.return_value = {
            "explanation": "The answer is grounded",
            "grounded": True,
        }
        mock_llm_factory.return_value = mock_llm

        result = groundedness(
            inputs={"question": "What is X?"},
            outputs={"answer": "X is Y.", "contexts": ["X is indeed Y."]},
        )
        assert result.key == "groundedness"
        assert result.score is True


def test_get_grader_llm_returns_same_instance():
    """Test that _get_grader_llm returns the same instance on repeated calls."""
    llm1 = _get_grader_llm()
    llm2 = _get_grader_llm()
    assert llm1 is llm2
