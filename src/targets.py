"""Target functions for LangSmith evaluation.

Each target function:
- Takes inputs dict from LangSmith dataset: {"question": ...}
- Returns outputs dict: {"answer": str, "contexts": list[str]}
- Is decorated with @traceable for automatic LangSmith tracing

These wrap the existing pipeline functions to match LangSmith's
target function signature: def target(inputs: dict) -> dict.
"""
from langsmith import traceable


def make_conventional_target(retriever, llm):
    """Create a LangSmith-compatible target function for conventional RAG.

    Args:
        retriever: ChromaDB retriever.
        llm: ChatGroq instance.

    Returns:
        Target function: (inputs: dict) -> dict with answer and contexts.
    """
    from src.conventional_rag import conventional_rag

    @traceable(name="conventional_target")
    def target(inputs: dict) -> dict:
        result = conventional_rag(inputs["question"], retriever, llm)
        return {"answer": result["answer"], "contexts": result["contexts"]}

    return target


def make_agentic_target(retriever, llm):
    """Create a LangSmith-compatible target function for agentic RAG.

    Args:
        retriever: ChromaDB retriever.
        llm: ChatGroq instance.

    Returns:
        Target function: (inputs: dict) -> dict with answer and contexts.
    """
    from src.agentic_rag import build_agentic_rag

    agent_fn = build_agentic_rag(retriever, llm)

    @traceable(name="agentic_target")
    def target(inputs: dict) -> dict:
        result = agent_fn(inputs["question"])
        return {"answer": result["answer"], "contexts": result["contexts"]}

    return target
