# Agent Architecture v2: Sub-question Decomposition with Partial Answer Synthesis

> **Design document for Self-Correcting Agent architecture upgrade**

## Problem Statement

Evaluation of the current agentic RAG pipeline (v1) revealed four systematic weaknesses:

1. **All-or-nothing grader (Critical)**: `grade_documents` applies binary yes/no to the ENTIRE multi-part question. If one sub-question lacks an answer in context, ALL accumulated context is rejected — even though useful information exists. Evidence: Q8 (alih jenjang D3→S1) scored 0.09 vs conventional's 0.39.

2. **Over-engineering for simple questions (Medium)**: The same pipeline processes S1 (single-hop) and S3 (multi-hop cross-section) questions identically. Simple questions suffer from unnecessary retrieval rounds. Evidence: Q1 correctness 0.67 (vs 0.95 conv), Q2 correctness 0.66 (vs 0.93 conv).

3. **Subtle hallucination in generation (Medium)**: The `GENERATE_PROMPT` permits inferences beyond explicit context. Agentic added imprecise wording ("14 semester termasuk cuti" instead of "14 + cuti terpisah"), causing faithfulness drop from 0.75 to 0.25 on Q4.

4. **No partial answer capability (Critical)**: Even when context contains correct information (Q8: "30 SKS" was retrieved correctly), the all-or-nothing approach throws everything away, producing "Saya tidak tahu."

## Proposed Architecture

### Overview

Add a **sub-question decomposition** node before the retrieval loop, modify grading to evaluate **per sub-question**, and update answer generation to support **partial answer synthesis**. This transforms the grader from binary all-or-nothing to a more granular evaluation that can answer what it knows and note what it doesn't.

### Current Graph (v1)

```
START → generate_query → retrieve → collect_contexts → grade_documents
                                                       ├─ "yes" → generate_answer → END
                                                       └─ "no"  → rewrite_query → loop (max 3)
```

### Proposed Graph (v2)

```
START → decompose_question
         ↓
    generate_query (ReAct tool-calling, unchanged)
         ↓
    retrieve (ToolNode, unchanged)
         ↓
    collect_contexts (unchanged)
         ↓
    grade_sub_questions (replaces grade_documents)
       ├── all_found → synthesize_answer → END
       ├── partial → note findings → rewrite_query → loop (adaptive max)
       └── none → rewrite_query → loop (max 5)
```

### State Changes

```python
class AgentState(MessagesState):
    iteration: int
    contexts: list[str]
    sources: list[dict]
    previous_queries: list[str]
    # NEW FIELDS
    main_intent: str                    # Core question intent
    sub_questions: list[str]            # Decomposed sub-questions
    sub_answers: list[dict]             # [{sub_q, found, context, answer}]
```

---

## Component Details

### 1. Node: `decompose_question`

**Purpose**: Decompose multi-part questions into atomic sub-questions. For single-intent questions, return empty sub-questions list.

**Implementation**: Uses `with_structured_output` (LangChain's latest structured output pattern) with Pydantic schema.

```python
from pydantic import BaseModel, Field

class Decomposition(BaseModel):
    """Hasil pemecahan pertanyaan menjadi sub-pertanyaan."""
    main_intent: str = Field(description="Inti pertanyaan dalam 1-2 kalimat")
    sub_questions: list[str] = Field(
        description="Daftar sub-pertanyaan. Kosong [] jika pertanyaan hanya memiliki 1 intent."
    )

def decompose_question(state: AgentState):
    llm_structured = llm.with_structured_output(Decomposition)
    question = state["messages"][0].content
    result = llm_structured.invoke(
        f"Analisis pertanyaan berikut. Jika mengandung MULTIPLE sub-pertanyaan "
        f"yang membutuhkan informasi dari berbagai bagian dokumen yang berbeda, "
        f"pisahkan menjadi sub-pertanyaan individual.\n\n"
        f"Pertanyaan: {question}"
    )
    return {
        "main_intent": result.main_intent,
        "sub_questions": result.sub_questions,
    }
```

**Running once**: This node runs once at graph START, not in the retrieval loop.

### 2. Node: `grade_sub_questions` (replaces `grade_documents`)

**Purpose**: Evaluate whether accumulated context answers EACH sub-question independently, instead of a binary decision on the whole question.

```python
GRADE_PROMPT = """Anda adalah grader yang menilai apakah dokumen mengandung JAWABAN spesifik
untuk sub-pertanyaan berikut.

Sub-pertanyaan: {sub_question}

Dokumen:
{context}

Jawab hanya YA jika dokumen mengandung informasi konkret (angka spesifik, aturan jelas, definisi)
yang langsung menjawab sub-pertanyaan tersebut. Jawab TIDAK jika tidak.

Jawaban:"""

def grade_sub_questions(state: AgentState):
    sub_qs = state.get("sub_questions", [])
    all_context = "\n\n".join(state.get("contexts", []))
    
    # Single question path — unchanged behavior
    if not sub_qs:
        prompt = GRADE_PROMPT.format(sub_question=state["messages"][0].content, context=all_context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        is_yes = "ya" in response.content.strip().lower()
        return {"_grade": "all_found" if is_yes else "none"}
    
    # Multi-part question path — per sub-question evaluation
    results = []
    findings = []
    
    for sq in sub_qs:
        prompt = GRADE_PROMPT.format(sub_question=sq, context=all_context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        found = "ya" in response.content.strip().lower()
        results.append({"sub_q": sq, "found": found})
        if found:
            findings.append(sq)

    any_found = len(findings) > 0
    all_found = len(findings) == len(sub_qs)
    
    grade = "all_found" if all_found else "partial" if any_found else "none"
    
    return {
        "sub_answers": results,
        "_grade": grade,
    }
```

**Routing logic:**
- `all_found` → `synthesize_answer` (all sub-questions answerable)
- `partial` → `rewrite_query` for unfound sub-questions, but RETAIN findings for synthesis
- `none` → `rewrite_query` (standard rewrite, no findings retained)

### 3. Node: `synthesize_answer` (replaces `generate_answer`)

**Purpose**: Generate answer with explicit grounding in context. For partial answers, respond with what's found and note what's not.

```python
SYNTHESIZE_PROMPT = """Anda adalah asisten QA untuk Buku Pedoman Akademik Universitas Nusa Putra.

Gunakan KONTEKS berikut untuk menjawab PERTANYAAN.

ATURAN KETAT:
1. HANYA gunakan fakta yang EKSPLISIT dalam konteks.
2. JANGAN menambahkan interpretasi, kesimpulan, atau kalimat penjelas yang tidak ada di konteks.
3. Jika konteks TIDAK memiliki informasi untuk suatu sub-pertanyaan, tulis:
   "Tidak ditemukan informasi mengenai [topik] dalam dokumen."
4. Jawab per sub-pertanyaan secara terpisah jika pertanyaan memiliki beberapa bagian.
5. Jawab dalam Bahasa Indonesia.
6. Ringkas dan langsung ke poin.

Pertanyaan: {question}
Konteks: {context}

Jawaban:"""

def synthesize_answer(state: AgentState):
    question = state["messages"][0].content
    context = "\n\n".join(state.get("contexts", []))
    
    prompt = SYNTHESIZE_PROMPT.format(question=question, context=context)
    response = llm.invoke([{"role": "user", "content": prompt}])
    
    return {"messages": [response]}
```

---

## Graph Wiring

```python
from langgraph.graph import StateGraph, START, END

workflow = StateGraph(AgentState)

# Nodes
workflow.add_node("decompose_question", decompose_question)
workflow.add_node("generate_query", generate_query)
workflow.add_node("retrieve", tool_node)
workflow.add_node("collect_contexts", collect_contexts)
workflow.add_node("grade_sub_questions", grade_sub_questions)  # replaces grade_documents
workflow.add_node("rewrite_query", rewrite_query)
workflow.add_node("synthesize_answer", synthesize_answer)  # replaces generate_answer

# Edges
workflow.add_edge(START, "decompose_question")
workflow.add_edge("decompose_question", "generate_query")

workflow.add_conditional_edges(
    "generate_query",
    route_on_tool_calls,
    {"retrieve": "retrieve", END: END},
)

workflow.add_edge("retrieve", "collect_contexts")

workflow.add_conditional_edges(
    "collect_contexts",
    grade_sub_questions,
    {
        "synthesize_answer": "synthesize_answer",
        "rewrite_query": "rewrite_query",
    },
)

workflow.add_conditional_edges(
    "rewrite_query",
    route_on_iteration,
    {"generate_query": "generate_query", "synthesize_answer": "synthesize_answer"},
)

workflow.add_edge("synthesize_answer", END)
```

---

## Test Plan

### Unit Tests

1. **`test_decompose_single_question`**: Single-intent question → `sub_questions` is `[]`
2. **`test_decompose_multi_part_question`**: Multi-part question → decomposed into N sub-questions
3. **`test_grade_sub_questions_all_found`**: Context contains all answers → routing `all_found`
4. **`test_grade_sub_questions_partial`**: Context contains some answers → routing `partial`
5. **`test_grade_sub_questions_none`**: Context contains no answers → routing `none`
6. **`test_synthesize_partial_answer`**: Only partial info available → answers what it can, notes missing
7. **`test_synthesize_strict_no_hallucination`**: Context has info but prompt tries inference → rejects inference
8. **`test_multi_part_q8_improvement`**: Q8 (alih jenjang) → correctness target >0.40

### Existing Tests to Preserve

All existing tests in `tests/test_agentic_rag.py` should continue passing unless they test `grade_documents` or `generate_answer` directly (those nodes are replaced).

---

## Success Criteria

| Metric | Baseline (v1) | Target (v2) |
|--------|:-------------:|:-----------:|
| Q8 correctness | 0.09 | >0.40 |
| Q1 + Q2 avg correctness | 0.81 | >0.85 |
| Q4 faithfulness | 0.25 | >0.60 |
| Aggregate answer correctness | 0.554 | >0.600 |
| Aggregate faithfulness | 0.609 | >0.630 |

All existing tests pass. No regression on single-hop questions.
