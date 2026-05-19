import pytest
from src.evaluate import load_eval_dataset


def test_load_eval_dataset():
    """Test that eval dataset loads with correct schema."""
    questions = load_eval_dataset("data/eval/eval_questions.jsonl")
    assert len(questions) >= 5
    for q in questions:
        assert "question" in q
        assert "ground_truth" in q
        assert isinstance(q["question"], str)
        assert isinstance(q["ground_truth"], str)
