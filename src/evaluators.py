"""Custom LangSmith evaluators for RAG pipeline evaluation.

Each evaluator follows the LangSmith evaluator signature:
    def evaluator(inputs, outputs, reference_outputs) -> EvaluationResult

Three evaluation dimensions (per LangSmith RAG tutorial):
- correctness: response vs reference answer (requires ground truth)
- relevance: response vs input question (no reference needed)
- groundedness: response vs retrieved contexts (no reference needed)
"""
import os
from typing_extensions import Annotated, TypedDict
from langsmith.evaluation import EvaluationResult
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter


_rate_limiter = None


def _get_rate_limiter():
    """Get singleton rate limiter (30 RPM)."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = InMemoryRateLimiter(
            requests_per_second=30 / 60,
            check_every_n_seconds=0.1,
            max_bucket_size=30,
        )
    return _rate_limiter


# Grade output schemas
class CorrectnessGrade(TypedDict):
    explanation: Annotated[str, ..., "Explain your reasoning for the score"]
    correct: Annotated[bool, ..., "True if the answer is correct, False otherwise"]


class RelevanceGrade(TypedDict):
    explanation: Annotated[str, ..., "Explain your reasoning for the score"]
    relevant: Annotated[bool, ..., "True if the answer addresses the question"]


class GroundedGrade(TypedDict):
    explanation: Annotated[str, ..., "Explain your reasoning for the score"]
    grounded: Annotated[bool, ..., "True if the answer is grounded in the contexts"]


# Grade prompts
CORRECTNESS_INSTRUCTIONS = """You are a teacher grading a quiz. You will be given a QUESTION, the GROUND TRUTH (correct) ANSWER, and the STUDENT ANSWER. Here is the grade criteria to follow:
(1) Grade the student answers based ONLY on their factual accuracy relative to the ground truth answer.
(2) Ensure that the student answer does not contain any conflicting statements.
(3) It is OK if the student answer contains more information than the ground truth answer, as long as it is factually accurate relative to the ground truth answer.
Correctness: True means the student's answer meets all criteria. False means it does not.
Explain your reasoning in a step-by-step manner."""

RELEVANCE_INSTRUCTIONS = """You are a teacher grading a quiz. You will be given a QUESTION and a STUDENT ANSWER. Here is the grade criteria to follow:
(1) Ensure the STUDENT ANSWER is concise and relevant to the QUESTION.
(2) Ensure the STUDENT ANSWER helps to answer the QUESTION.
Relevance: True means the student's answer meets all criteria. False means it does not.
Explain your reasoning in a step-by-step manner."""

GROUNDED_INSTRUCTIONS = """You are a teacher grading a quiz. You will be given FACTS (retrieved context) and a STUDENT ANSWER. Here is the grade criteria to follow:
(1) Ensure the STUDENT ANSWER is grounded in the FACTS.
(2) Ensure the STUDENT ANSWER does not contain hallucinated information outside the scope of the FACTS.
Grounded: True means the student's answer meets all criteria. False means it does not.
Explain your reasoning in a step-by-step manner."""


# Lazy LLM initialization to avoid unnecessary API calls during import
_grader_llm = None


def _get_grader_llm():
    """Get or create the grader LLM instance.

    Uses llama-3.3-70b-versatile which supports json_schema structured output
    on Groq. The 8b-instant model does NOT support json_schema.
    See: https://console.groq.com/docs/structured-outputs#supported-models

    Rate limited to 30 RPM via InMemoryRateLimiter.
    """
    global _grader_llm
    if _grader_llm is None:
        _grader_llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            temperature=0,
            rate_limiter=_get_rate_limiter(),
        )
    return _grader_llm


def correctness(
    inputs: dict,
    outputs: dict,
    reference_outputs: dict,
) -> EvaluationResult:
    """Evaluate RAG answer accuracy against ground truth.

    Args:
        inputs: {"question": ...}
        outputs: {"answer": ..., "contexts": [...]}
        reference_outputs: {"answer": ...} (ground truth)

    Returns:
        EvaluationResult with key="correctness" and score=bool.
    """
    if not reference_outputs.get("answer"):
        return EvaluationResult(key="correctness", score=None, comment="No ground truth provided")

    grader_llm = _get_grader_llm().with_structured_output(
        CorrectnessGrade, method="json_schema", strict=True
    )

    prompt = f"""QUESTION: {inputs['question']}
GROUND TRUTH ANSWER: {reference_outputs['answer']}
STUDENT ANSWER: {outputs['answer']}"""

    grade = grader_llm.invoke([
        {"role": "system", "content": CORRECTNESS_INSTRUCTIONS},
        {"role": "user", "content": prompt},
    ])
    return EvaluationResult(key="correctness", score=grade["correct"])


def relevance(
    inputs: dict,
    outputs: dict,
) -> EvaluationResult:
    """Evaluate whether the answer addresses the question.

    Args:
        inputs: {"question": ...}
        outputs: {"answer": ..., "contexts": [...]}

    Returns:
        EvaluationResult with key="relevance" and score=bool.
    """
    grader_llm = _get_grader_llm().with_structured_output(
        RelevanceGrade, method="json_schema", strict=True
    )

    prompt = f"""QUESTION: {inputs['question']}
STUDENT ANSWER: {outputs['answer']}"""

    grade = grader_llm.invoke([
        {"role": "system", "content": RELEVANCE_INSTRUCTIONS},
        {"role": "user", "content": prompt},
    ])
    return EvaluationResult(key="relevance", score=grade["relevant"])


def groundedness(
    inputs: dict,
    outputs: dict,
) -> EvaluationResult:
    """Evaluate whether the answer is grounded in retrieved contexts.

    Args:
        inputs: {"question": ...}
        outputs: {"answer": ..., "contexts": [...]}

    Returns:
        EvaluationResult with key="groundedness" and score=bool.
    """
    grader_llm = _get_grader_llm().with_structured_output(
        GroundedGrade, method="json_schema", strict=True
    )

    contexts = "\n\n".join(outputs.get("contexts", []))
    prompt = f"""FACTS: {contexts}
STUDENT ANSWER: {outputs['answer']}"""

    grade = grader_llm.invoke([
        {"role": "system", "content": GROUNDED_INSTRUCTIONS},
        {"role": "user", "content": prompt},
    ])
    return EvaluationResult(key="groundedness", score=grade["grounded"])
