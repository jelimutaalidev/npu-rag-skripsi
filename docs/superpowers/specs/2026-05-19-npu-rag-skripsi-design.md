# NPU RAG Agent - Skripsi Comparison Design

**Date:** 2026-05-19
**Status:** Draft
**Author:** opencode

## Problem Statement

Membuktikan bahwa Agentic RAG menghasilkan akurasi lebih tinggi dibanding Conventional RAG pada dokumen Buku Pedoman Akademik Universitas Nusa Putra, menggunakan framework RAGAS untuk evaluasi.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    DATA PIPELINE                     │
│  LlamaParse → Markdown → Chunks → ChromaDB Index    │
└──────────────────────┬──────────────────────────────┘
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
┌──────────────────┐      ┌──────────────────┐
│  CONVENTIONAL    │      │   AGENTIC RAG    │
│       RAG        │      │                  │
│  Chain:          │      │  create_agent:   │
│  Retriever → LLM │      │  Retriever Tool  │
│  → Answer        │      │  → Agent Loop    │
└────────┬─────────┘      └────────┬─────────┘
         │                         │
         └────────────┬────────────┘
                      ▼
            ┌──────────────────┐
            │   RAGAS EVAL     │
            │  - Faithfulness  │
            │  - Answer Rel.   │
            │  - Context Prec. │
            │  - Context Rec.  │
            │  - Answer Corr.  │
            └──────────────────┘
```

## Controlled Variables

| Variable | Value | Rationale |
|---|---|---|
| LLM | Groq (llama-3.1-70b) | Cepat, murah, konsisten |
| Embeddings | all-MiniLM-L6-v2 | Lokal, reproducible |
| Vector Store | ChromaDB | Persisten, lokal |
| Index | Shared ChromaDB collection `npu_handbook` | Fair comparison — kedua pipeline load dari path yang sama |
| Dataset Eval | Ground truth QA pairs | Sudah ada |
| Top-K (per call) | 4 | Default yang reasonable |
| System Prompt | Identik untuk kedua pipeline | Fair comparison — lihat section Prompt Templates |
| Temperature | 0 | Reproducibility untuk skripsi |

### Note on Agentic Retrieval Volume

Agentic pipeline dapat memanggil tool berkali-kali, sehingga total dokumen yang diretrieval bisa >4. Ini **bukan confounding variable** — ini adalah bagian dari yang diuji: kemampuan agent untuk retrieve lebih banyak/kontekstual vs single-shot retrieval. Yang dikontrol adalah top-K per panggilan (4), bukan total panggilan.

## Independent Variable

**Pipeline type:** Conventional RAG vs Agentic RAG

## Prompt Templates

**System prompt (identik untuk kedua pipeline):**

```
Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia.
```

**Conventional RAG user prompt:**
```
Context:
{context}

Question: {question}

Answer:
```

**Agentic RAG:** Agent menerima system prompt di atas + tool `search_handbook`. User question dikirim langsung sebagai user message. Tool return context, agentsynthesize answer.

## Conventional RAG Pipeline

```python
def conventional_rag(query: str, retriever, llm) -> dict:
    """
    Args:
        query: User question string
        retriever: ChromaDB retriever (search_kwargs={"k": 4})
        llm: Groq ChatGroq instance
    
    Returns:
        dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): Retrieved document contents
    """
    docs = retriever.invoke(query)
    contexts = [doc.page_content for doc in docs]
    context_text = "\n\n".join(contexts)
    
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Context:\n{context_text}\n\nQuestion: {query}\n\nAnswer:"}
    ]
    response = llm.invoke(messages)
    
    return {"answer": response.content, "contexts": contexts}
```

**Characteristics:**
- Single retrieval step
- No query rewriting
- No self-correction
- Deterministic flow

## Agentic RAG Pipeline

```python
from langchain.agents import create_agent
from langchain.tools import tool

def build_agentic_rag(retriever, llm) -> Callable:
    """
    Args:
        retriever: ChromaDB retriever (search_kwargs={"k": 4})
        llm: Groq ChatGroq instance
    
    Returns:
        Callable that takes query string and returns dict with keys:
            - answer (str): Generated answer
            - contexts (list[str]): All retrieved document contents across tool calls
    """
    @tool
    def search_handbook(query: str) -> str:
        """Search the NPU academic handbook for information."""
        docs = retriever.invoke(query)
        return "\n\n".join(doc.page_content for doc in docs)
    
    agent = create_agent(
        model=llm,
        tools=[search_handbook],
        system_prompt=SYSTEM_PROMPT,
    )
    
    def run(query: str) -> dict:
        result = agent.invoke({"messages": [{"role": "user", "content": query}]})
        # Extract contexts from tool calls in message history
        contexts = extract_contexts_from_messages(result["messages"])
        return {"answer": result["messages"][-1].content, "contexts": contexts}
    
    return run
```

**Characteristics:**
- Multi-step reasoning: agent decides when/how many times to call retriever
- Query rewriting: agent naturally rephrases queries between tool calls
- Self-correction: agent can retry with different queries if results insufficient
- Agent loop: model → tool call → observation → model → ... → final answer

## Chunking Strategy

| Parameter | Value | Rationale |
|---|---|---|
| Splitter | MarkdownHeaderTextSplitter | Preserves document hierarchy |
| Headers to split on | ["#", "##", "###"] | Matches NPU handbook structure |
| Chunk size | 1000 tokens | Balance context vs precision |
| Chunk overlap | 200 tokens | Prevent boundary loss |

## Eval Dataset Schema

**Format:** JSON Lines (`.jsonl`)
**Source:** Copy from `E:\Dev\langchain-project\npu-rag-agent\data\eval\` (jika ada) atau buat baru di `data/eval/eval_questions.jsonl`

```json
{"question": "Berapa batas nilai untuk Grade A?", "ground_truth": "Grade A diberikan untuk nilai 85-100."}
{"question": "Berapa SKS maksimal per semester?", "ground_truth": "Beban studi maksimal adalah 24 SKS per semester."}
```

**Fields:**
- `question` (str): Pertanyaan dalam Bahasa Indonesia
- `ground_truth` (str): Jawaban referensi yang benar

**RAGAS input construction:**
- `question`: dari dataset
- `answer`: output dari pipeline
- `contexts`: list of strings dari retriever
- `ground_truth`: dari dataset

## RAGAS Metrics

| Metric | What it measures | Why it matters |
|---|---|---|
| Faithfulness | Answer grounded in context | Prevent hallucination |
| Answer Relevance | Answer addresses the question | Quality of response |
| Context Precision | Retrieved context is relevant | Retrieval quality |
| Context Recall | All relevant context retrieved | Completeness of retrieval |
| Answer Correctness | Answer matches ground truth | Overall accuracy |

**Version:** ragas>=0.2.0 (latest stable)

## Project Structure

```
E:\Dev\npu-rag-skripsi/
├── .env                          # GROQ_API_KEY, LLAMA_API_KEY
├── requirements.txt              # Dependencies
├── data/
│   ├── raw/                      # PDF source (copy from npu-rag-agent)
│   └── eval/                     # Ground truth QA pairs (JSONL)
├── src/
│   ├── parse.py                  # LlamaParse → markdown (reuse llama_test.py logic)
│   ├── ingest.py                 # Markdown → MarkdownHeaderTextSplitter → ChromaDB
│   ├── conventional_rag.py       # Simple RAG chain: retrieve → generate
│   ├── agentic_rag.py            # create_agent with search_handbook tool
│   └── evaluate.py               # Load eval dataset → run both pipelines → RAGAS metrics
├── notebooks/
│   └── comparison.ipynb          # Analysis + visualization (bar charts, tables)
└── tests/
    └── test_pipelines.py         # Smoke test: 5 questions, non-empty answers, valid scores
```

## Results Persistence

`evaluate.py` saves results to:
- `data/results/conventional_results.jsonl` — per-question results (question, answer, contexts, ground_truth, metrics)
- `data/results/agentic_results.jsonl` — same format
- `data/results/summary.json` — aggregated metrics comparison

Notebook reads from these files for visualization.

## Dependencies

```
langchain>=0.3.0
langchain-groq>=0.2.0
chromadb>=0.5.0
ragas>=0.2.0
llama-cloud>=2.1
python-dotenv>=1.0.0
pytest>=8.0.0
```

Untuk reproducibility skripsi, pin versi exact setelah semua dependencies resolved: jalankan `pip freeze > requirements.txt` setelah install berhasil.

## Reproducibility

- **LLM temperature:** 0 (deterministic output)
- **Random seeds:** numpy, torch, dan python random seed di-set di `evaluate.py`
- **Embedding model:** Fixed `all-MiniLM-L6-v2` (tidak berubah)
- **ChromaDB:** Collection di-rebuild dari scratch setiap run (tidak ada state lama)

## Error Handling

- **Invalid/missing API keys:** Fail fast dengan pesan jelas di startup
- **LlamaParse failure:** Retry 3x dengan exponential backoff (1s, 2s, 4s)
- **Empty/malformed output:** Log warning, skip page, continue
- **ChromaDB load failure:** Delete collection dan rebuild dari scratch
- **Groq API rate limit:** Retry dengan backoff, log failures
- **Empty eval dataset:** Raise ValueError dengan pesan jelas
- **ChromaDB collection conflicts:** Gunakan unique collection name, delete sebelum rebuild
- **RAGAS eval failure:** Skip failed rows, report partial results dengan count successful evals

## Testing Strategy

1. **Unit tests:** Setiap pipeline component bekerja independen (parse, ingest, retrieve)
2. **Integration tests:** Full pipeline run pada 5 sample questions dari eval dataset
3. **Smoke test criteria:**
   - Semua 5 questions menghasilkan non-empty answers
   - RAGAS metrics return valid float scores (0.0-1.0)
   - No exceptions raised
4. **Framework:** pytest

## Success Criteria

- Both pipelines produce answers untuk semua eval questions
- RAGAS metrics computed untuk kedua pipeline
- Results menunjukkan measurable difference dengan statistical significance (paired t-test, p < 0.05)
- Notebook menghasilkan clear comparison visualization (bar chart per metric)
