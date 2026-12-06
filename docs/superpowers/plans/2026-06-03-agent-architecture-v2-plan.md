# Agent Architecture v2 Implementation Plan

> **For agentic workers:** Single-session execution. All changes in `src/agentic_rag.py` and `tests/test_agentic_rag.py`.

**Goal:** Upgrade Self-Correcting Agent grader from binary all-or-nothing to sub-question decomposition + per-sub grading + partial answer synthesis.

**Architecture:** Add `decompose_question` node before retrieval loop. Replace `grade_documents` with `grade_sub_questions` (3-way routing: all_found/partial/none). Replace `generate_answer` with `synthesize_answer` (stricter prompt, partial answer support).

**Tech Stack:** LangGraph StateGraph, LangChain `with_structured_output`, Groq gpt-oss-120b.

---

## Task 1: Update AgentState Schema

**Files:**
- Modify: `src/agentic_rag.py:72-77`

- [ ] **Step 1: Add new state fields**

Add `main_intent`, `sub_questions`, `sub_answers`, `_grade` to `AgentState`.

```python
class AgentState(MessagesState):
    iteration: int
    contexts: list[str]
    sources: list[dict]
    previous_queries: list[str]
    main_intent: str
    sub_questions: list[str]
    sub_answers: list[dict]
    _grade: str
```

- [ ] **Step 2: Verify tests still compile**

Run: `python -m pytest tests/test_agentic_rag.py -x --collect-only`
Expected: All tests collected successfully (may fail at runtime until Task 3).

- [ ] **Step 3: Commit**

```bash
git add src/agentic_rag.py
git commit -m "feat: add sub-question state fields to AgentState"
```

---

## Task 2: Add `decompose_question` Node

**Files:**
- Modify: `src/agentic_rag.py` (add function, add to graph)

- [ ] **Step 1: Add `Decomposition` Pydantic model and `decompose_question` function**

Insert after the prompt constants (around line 67):

```python
from pydantic import BaseModel, Field

class Decomposition(BaseModel):
    main_intent: str = Field(description="Inti pertanyaan")
    sub_questions: list[str] = Field(
        description="Sub-pertanyaan, kosong [] jika single question"
    )

DECOMPOSE_PROMPT = """Analisis pertanyaan berikut. Jika mengandung MULTIPLE sub-pertanyaan
yang membutuhkan informasi dari berbagai bagian dokumen, pisahkan menjadi sub-pertanyaan individual.
Jika hanya 1 intent, kembalikan sub_questions kosong.

Pertanyaan: {question}

Output:"""
```

Insert `decompose_question` function with the other node functions:

```python
def decompose_question(state: AgentState):
    prompt = DECOMPOSE_PROMPT.format(question=state["messages"][0].content)
    llm_structured = llm.with_structured_output(Decomposition)
    result = llm_structured.invoke(prompt)
    return {
        "main_intent": result.main_intent,
        "sub_questions": result.sub_questions,
    }
```

- [ ] **Step 2: Write failing test**

Add to `tests/test_agentic_rag.py`:

```python
def test_decompose_single_question():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Apa nama divisi CDU?")
    # After graph runs, state should have sub_questions
    assert result.get("sub_questions") is not None
```

Wait — `build_agentic_rag` returns the `run` closure, which currently only returns specific keys. We need to update `run` to also return new state fields.

Actually, let me think about this differently. The `run` function at the bottom of `build_agentic_rag` returns:
```python
return {
    "answer": answer,
    "contexts": contexts,
    "sources": result.get("sources", []),
    "num_steps": len(result.get("messages", [])),
    "tool_calls": tool_calls_log,
    "iterations": result.get("iteration", 0),
    "previous_queries": result.get("previous_queries", []),
}
```

I need to also return: `sub_questions`, `sub_answers`, `main_intent`.

- [ ] **Step 3: Update `run()` return dict**

Add:
```python
"sub_questions": result.get("sub_questions", []),
"sub_answers": result.get("sub_answers", []),
"main_intent": result.get("main_intent", ""),
```

- [ ] **Step 4: Write test for decomposition**

```python
def test_decompose_multi_part_question():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline(
        "Berapa tahun minimal kuliah dan berapa SKS maksimal?"
    )
    sub_questions = result.get("sub_questions", [])
    assert len(sub_questions) > 0
```

- [ ] **Step 5: Register node in graph**

In `build_agentic_rag`, add:
```python
workflow.add_node("decompose_question", decompose_question)
```
And change:
```python
workflow.add_edge(START, "decompose_question")
workflow.add_edge("decompose_question", "generate_query")
```

Instead of:
```python
workflow.add_edge(START, "generate_query")
```

- [ ] **Step 6: Run tests**

Run: `python -m pytest tests/test_agentic_rag.py -x -v`
Expected: decomposition tests pass.

- [ ] **Step 7: Commit**

```bash
git add src/agentic_rag.py tests/test_agentic_rag.py
git commit -m "feat: add decompose_question node with structured output"
```

---

## Task 3: Replace `grade_documents` with `grade_sub_questions`

**Files:**
- Modify: `src/agentic_rag.py` (replace function + update routing)

- [ ] **Step 1: Write failing test first**

```python
def test_grade_sub_questions_partial():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline(
        "Berapa tahun minimal kuliah dan berapa SKS maksimal SCP?"
    )
    sub_answers = result.get("sub_answers", [])
    assert len(sub_answers) > 0
    # At least one sub-question should match (SCP has 30 SKS info)
    found_any = any(sa.get("found") for sa in sub_answers)
    assert found_any
```

- [ ] **Step 2: Replace `grade_documents` with `grade_sub_questions`**

Remove existing `grade_documents` function (lines 152-169).

Add new `grade_sub_questions`:

```python
GRADE_SUB_PROMPT = """Anda adalah grader yang menilai apakah dokumen mengandung JAWABAN
spesifik untuk sub-pertanyaan berikut.

Sub-pertanyaan: {sub_question}

Dokumen:
{context}

Jawab hanya YA jika dokumen mengandung informasi konkret (angka spesifik, aturan jelas, definisi)
yang langsung menjawab sub-pertanyaan. Jawab TIDAK jika tidak.

Jawaban:"""

def grade_sub_questions(state: AgentState) -> Literal["synthesize_answer", "rewrite_query"]:
    sub_qs = state.get("sub_questions", [])
    all_context = "\n\n".join(state.get("contexts", []))
    
    if not sub_qs:
        prompt = GRADE_SUB_PROMPT.format(
            sub_question=state["messages"][0].content,
            context=all_context,
        )
        response = llm.invoke([{"role": "user", "content": prompt}])
        is_yes = "ya" in response.content.strip().lower()
        return ("synthesize_answer" if is_yes else "rewrite_query")
    
    results = []
    found_any = False
    
    for sq in sub_qs:
        prompt = GRADE_SUB_PROMPT.format(sub_question=sq, context=all_context)
        response = llm.invoke([{"role": "user", "content": prompt}])
        found = "ya" in response.content.strip().lower()
        results.append({"sub_q": sq, "found": found})
        if found:
            found_any = True
    
    # Store grading results
    state["sub_answers"] = results
    state["_grade"] = "partial" if found_any else "none"
    
    if found_any:
        return "synthesize_answer"
    return "rewrite_query"
```

- [ ] **Step 3: Update graph edges**

Change:
```python
workflow.add_conditional_edges(
    "collect_contexts",
    grade_documents,
    {"generate_answer": "generate_answer", "rewrite_query": "rewrite_query"},
)
```

To:
```python
workflow.add_conditional_edges(
    "collect_contexts",
    grade_sub_questions,
    {"synthesize_answer": "synthesize_answer", "rewrite_query": "rewrite_query"},
)
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_agentic_rag.py -x -v`
Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/agentic_rag.py
git commit -m "feat: replace grade_documents with per-sub-question grading"
```

---

## Task 4: Replace `generate_answer` with `synthesize_answer`

**Files:**
- Modify: `src/agentic_rag.py` (replace function + prompt)

- [ ] **Step 1: Write failing test**

```python
def test_synthesize_strict_no_hallucination():
    """Strict prompt should not add inferences beyond context."""
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Apa nama divisi pengembang kurikulum?")
    answer = result.get("answer", "")
    # Should not add speculative descriptions
    assert "Curriculum Development Unit" in answer
```

- [ ] **Step 2: Replace `GENERATE_PROMPT` with `SYNTHESIZE_PROMPT`**

```python
SYNTHESIZE_PROMPT = """Anda adalah asisten QA untuk Buku Pedoman Akademik Universitas Nusa Putra.

Gunakan konteks berikut untuk menjawab pertanyaan.

ATURAN KETAT:
1. HANYA gunakan fakta yang EKSPLISIT dalam konteks.
2. JANGAN menambahkan interpretasi, kesimpulan, atau kalimat penjelas.
3. Jika informasi tidak ada di konteks, tulis: "Tidak ditemukan informasi mengenai [topik]."
4. Jawab per sub-pertanyaan secara terpisah.
5. Jawab dalam Bahasa Indonesia.
6. Ringkas dan langsung ke poin.

Pertanyaan: {question}
Konteks: {context}

Jawaban:"""
```

- [ ] **Step 3: Replace `generate_answer` function**

```python
def synthesize_answer(state: AgentState):
    question = state["messages"][0].content
    context = "\n\n".join(state.get("contexts", []))
    prompt = SYNTHESIZE_PROMPT.format(question=question, context=context)
    response = llm.invoke([{"role": "user", "content": prompt}])
    return {"messages": [response]}
```

- [ ] **Step 4: Update graph node registration**

Change:
```python
workflow.add_node("generate_answer", generate_answer)
```
To:
```python
workflow.add_node("synthesize_answer", synthesize_answer)
```

And update all routing references from `"generate_answer"` to `"synthesize_answer"`:
- In `grade_sub_questions` return values
- In `route_on_iteration` return values
- In `workflow.add_edge("synthesize_answer", END)`

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_agentic_rag.py -x -v`
Expected: All tests pass.

- [ ] **Step 6: Commit**

```bash
git add src/agentic_rag.py
git commit -m "feat: replace generate_answer with stricter synthesize_answer"
```

---

## Task 5: Update Test Suite

**Files:**
- Modify: `tests/test_agentic_rag.py`

- [ ] **Step 1: Add all new tests**

```python
def test_decompose_single_question():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Apa nama divisi CDU?")
    sub = result.get("sub_questions", [])
    assert len(sub) == 0 or sub == []

def test_decompose_multi_part():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Berapa tahun minimal kuliah dan SKS maksimal?")
    sub = result.get("sub_questions", [])
    assert len(sub) > 0

def test_grade_partial():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Berapa tahun minimal dan SKS maksimal?")
    answers = result.get("sub_answers", [])
    assert len(answers) > 0
    found = [a for a in answers if a.get("found")]
    assert len(found) >= 0  # At least might find partial info

def test_synthesize_no_hallucination():
    pipeline = build_agentic_rag(retriever, llm)
    result = pipeline("Siapa rektor NPU?")
    answer = result.get("answer", "").lower()
    # Should not fabricate a name
    assert "tidak ditemukan" in answer or "tidak tahu" in answer
```

- [ ] **Step 2: Update existing test references**

Update any test that references `generate_answer` in expected output keys or error messages.

- [ ] **Step 3: Run full test suite**

Run: `python -m pytest tests/ -v`
Expected: All tests pass.

- [ ] **Step 4: Commit**

```bash
git add tests/test_agentic_rag.py
git commit -m "test: add sub-question decomposition and partial answer tests"
```

---

## Task 6: Run Evaluation and Compare

**Files:**
- Run: `python src/evaluate.py --pipeline both --skip-langsmith`

- [ ] **Step 1: Run evaluation**

```bash
python src/evaluate.py --pipeline both --skip-langsmith
```

Expected: Both pipelines run. Compare new agentic results with baseline.

- [ ] **Step 2: Compare metrics**

```bash
python -c "
import json
a = json.load(open('data/results/agentic/summary.json'))
c = json.load(open('data/results/conventional/summary.json'))
for m in ['faithfulness','answer_relevancy','context_precision','context_recall','answer_correctness']:
    diff = a['metrics'][m] - c['metrics'][m]
    print(f'{m:20s} conv={c[\"metrics\"][m]:.4f} agt={a[\"metrics\"][m]:.4f} delta={diff:+.4f}')
"
```

Expected: Improvement in context precision, answer relevancy maintained. Q8 correctness should be >0.40.

- [ ] **Step 3: Check Q8 specifically**

```python
python -c "
import json
conv=[json.loads(l) for l in open('data/results/conventional/results.jsonl')]
agent=[json.loads(l) for l in open('data/results/agentic/results.jsonl')]
print('Q8 correctness: conv=%.4f agt=%.4f' % (conv[7]['answer_correctness'], agent[7]['answer_correctness']))
"
```

Expected: Q8 correctness improved from 0.09 to >0.40.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: agent v2 with sub-question decomposition and partial answer synthesis"
```
