# Demo Sidang — Backend Implementation Plan

> **For agentic workers:** Backend changes completed. See spec at `docs/superpowers/specs/2026-07-29-demo-sidang-design.md`.

**Goal:** Menambahkan 3 field baru ke agentic RAG state untuk mendukung demo visualization: `grader_reasoning`, `raw_chunks`, `routing_log`.

**Architecture:** Perubahan additive-only pada `src/agentic_rag.py`. Tidak mengubah graph structure, prompts, routing logic, atau output evaluasi. Semua backward-compatible.

**Tech Stack:** Python, LangGraph, LangChain

---

## Perubahan yang sudah diimplementasi

### Task 1: Update `AgentState` — tambah field baru

**Files:** `src/agentic_rag.py:99-110`

Menambahkan:
```python
raw_chunks: list[dict]
routing_log: list[dict]
```

### Task 2: `search_handbook` tool — simpan per-chunk data

**Files:** `src/agentic_rag.py:136-156`

New closure variable `_last_raw_chunks` menyimpan tiap chunk individual dengan `{content, header_1, header_2, header_3}`.

### Task 3: `collect_contexts` — kumpulkan `raw_chunks`

**Files:** `src/agentic_rag.py:189-210`

Akumulasi `raw_chunks` dari `_last_raw_chunks` setiap retrieval.

### Task 4: `grade_sub_questions` — tambah reasoning + routing_log

**Files:** `src/agentic_rag.py:212-247`

- Setiap `sub_answers[i]` sekarang punya field `reasoning: response.content`
- `routing_log` mencatat: `{from: "grade", to: "rewrite"/"synthesize", reason, iteration}`

### Task 5: `rewrite_query` — tambah routing_log

**Files:** `src/agentic_rag.py:263-290`

- `routing_log` mencatat keputusan loop: continue ke `generate_query` atau stop ke `synthesize_answer`

### Task 6: `run()` + `stream_run()` — export field baru

**Files:** `src/agentic_rag.py:356-396`

- `run()` return dict sekarang include `raw_chunks` dan `routing_log`
- `stream_run()` initial_state include `raw_chunks: []`, `routing_log: []`

### Task 7: Verifikasi

**22/23 tests passed.** 1 failure pre-existing (placeholder check), unrelated.

---

## Output Data Structure (Final)

### `run(query)` return dict — tambahan field:

```json
{
  "raw_chunks": [
    {
      "content": "UKT untuk Program Sarjana Reguler...",
      "header_1": "Bab II",
      "header_2": "UKT",
      "header_3": null
    }
  ],
  "routing_log": [
    {
      "from": "grade_sub_questions",
      "to": "rewrite_query",
      "reason": "Sub-questions found: 1/2",
      "iteration": 0
    },
    {
      "from": "rewrite_query",
      "to": "generate_query",
      "reason": "Self-correction iteration 1/5",
      "iteration": 1
    },
    {
      "from": "grade_sub_questions",
      "to": "synthesize_answer",
      "reason": "Sub-questions found: 2/2",
      "iteration": 1
    }
  ],
  "sub_answers": [
    {
      "sub_q": "Apa syarat ujian akhir?",
      "found": true,
      "reasoning": "YA karena dokumen menyebutkan..."
    }
  ]
}
```

### `stream_run(query)` stream events — tambahan data di node updates:

| Node | Tambahan di output |
|------|-------------------|
| `collect_contexts` | `raw_chunks` |
| `grade_sub_questions` | `reasoning` di tiap `sub_answers[]`, `routing_log` |
| `rewrite_query` | `routing_log` |

---

## Untuk Frontend (Google AI Studio)

Gunakan spec di `docs/superpowers/specs/2026-07-29-demo-sidang-design.md` sebagai blueprint.

**Cara konek ke backend:**
1. Panggil `agent_fn.stream_run(question)` — dapat generator events
2. Parsing events: `type=updates` → state update per node, `type=messages` → token streaming
3. State akhir via `agent_fn.run(question)` setelah stream selesai

Atau untuk development tanpa backend langsung, replay dari `data/results/results_FINAL.json` dengan mock data.
