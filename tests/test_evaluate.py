import pytest
from src.evaluate import load_eval_dataset, create_langsmith_dataset


def test_load_eval_dataset():
    """Test that eval dataset loads with correct schema."""
    questions = load_eval_dataset("data/eval/eval_questions.jsonl")
    assert len(questions) >= 1
    for q in questions:
        assert "question" in q
        assert "ground_truth" in q
        assert isinstance(q["question"], str)
        assert isinstance(q["ground_truth"], str)


def test_create_langsmith_dataset_returns_dataset():
    """Test that create_langsmith_dataset creates a LangSmith dataset."""
    from unittest.mock import MagicMock, patch

    questions = [
        {"question": "Test Q?", "ground_truth": "Test A."},
    ]

    with patch("langsmith.Client") as MockClient:
        mock_client = MagicMock()
        mock_dataset = MagicMock()
        mock_dataset.id = "test-dataset-id"
        mock_dataset.name = "test-dataset"
        mock_client.create_dataset.return_value = mock_dataset
        mock_client.read_dataset.side_effect = Exception("not found")
        MockClient.return_value = mock_client

        dataset = create_langsmith_dataset(questions, "test-dataset")

        mock_client.create_dataset.assert_called_once()
        mock_client.create_examples.assert_called_once()
        assert dataset == mock_dataset


def test_get_evaluators_returns_list():
    """Test that get_evaluators returns a list of evaluators."""
    from src.evaluate import get_evaluators

    evaluators = get_evaluators()
    assert isinstance(evaluators, list)
    assert len(evaluators) == 3


def test_setup_pipeline_components_returns_tuple():
    """Test that setup_pipeline_components returns (llm, retriever, embeddings).

    This test requires a working ChromaDB and HF token, so it's skipped
    if the chroma_db directory doesn't exist.
    """
    import os
    if not os.path.exists("data/chroma_db"):
        pytest.skip("ChromaDB not initialized")

    from src.evaluate import setup_pipeline_components

    llm, retriever, embeddings = setup_pipeline_components()
    assert llm is not None
    assert retriever is not None
    assert embeddings is not None
