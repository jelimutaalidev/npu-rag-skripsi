# Self-Correcting RAG — Skripsi

**Sistem Temu Kembali Informasi dengan Self-Correcting Agent dan Iterative Retrieval** untuk Buku Pedoman Akademik dan Kemahasiswaan Universitas Nusa Putra.

## Fitur Utama

- **Conventional RAG** — Single retrieve → generate baseline.
- **Self-Correcting Agent** — LangGraph-based agent dengan sub-question decomposition, relevance grading, query rewriting, dan iterative retrieval.
- **Iterative Retrieval** — Maksimal 5 iterasi; agent secara otomatis mengevaluasi kecukupan konteks dan menyusun ulang query jika informasi belum ditemukan.
- **Evaluasi RAGAS** — Pipeline evaluasi otomatis dengan metrik faithfulness, answer relevancy, context precision, dan context recall.
- **Demo Streamlit** — Visualisasi real-time ReAct trace dan token streaming untuk sidang skripsi.

## Arsitektur

```mermaid
graph TD
    START --> decompose
    decompose[decompose_question] --> generate[generate_query]
    generate --> route_tool{Tool call?}
    route_tool -->|Ya| retrieve[retrieve]
    route_tool -->|Tidak| END
    retrieve --> collect[collect_contexts]
    collect --> grade{grade_sub_questions}
    grade -->|Lengkap| synthesize[synthesize_answer]
    grade -->|Kurang| rewrite[rewrite_query]
    rewrite --> route_iter{Iterasi < 5?}
    route_iter -->|Ya| generate
    route_iter -->|Tidak| synthesize
    synthesize --> END
```

**Dua jalur eksekusi:**
1. **Langsung ke synthesize** — jika context sudah cukup (grade: YA)
2. **Loop rewrite → generate → retrieve → grade** — jika context belum cukup, maksimal 5 iterasi

## Prasyarat

- Python 3.10+
- Virtual environment (direkomendasikan)
- API keys (lihat `.env.example`):
  - Groq (`GROQ_API_KEY`) — LLM inference
  - Google AI (`GOOGLE_API_KEY`) — RAGAS evaluation
  - HuggingFace (`HF_TOKEN`) — Embeddings (BAAI/bge-m3)
  - LlamaCloud (`LLAMA_CLOUD_API_KEY`) — PDF parsing
  - LangSmith (`LANGSMITH_API_KEY`) — Tracing (opsional)

## Setup

```bash
# 1. Clone repository
git clone https://github.com/jelimutaalidev/npu-rag-skripsi.git
cd npu-rag-skripsi

# 2. Virtual environment
python -m venv venv
# Windows: .\venv\Scripts\activate
# Linux/macOS: source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
pip install -r demo/requirements-demo.txt    # untuk demo Streamlit saja

# 4. Environment variables
cp .env.example .env
# Isi .env dengan API key yang valid
```

## Pipeline Data

```mermaid
graph LR
    PDF[Buku Pedoman PDF] --> parse[LlamaParse]
    parse --> markdown[Markdown]
    markdown --> split[Header Splitter<br/>H1/H2/H3]
    split --> chunk[RecursiveCharacter<br/>chunk_size=1000<br/>chunk_overlap=200]
    chunk --> embed[bge-m3 embeddings]
    embed --> chroma[ChromaDB<br/>518 chunks]

    style chroma fill:#4CAF50,color:#fff
    style chunk fill:#2196F3,color:#fff
```

## Struktur Direktori

```
npu-rag-skripsi/
├── data/
│   ├── chroma_db/           # ChromaDB vector store (518 chunks)
│   ├── eval/                # Evaluasi questions (JSONL)
│   ├── raw/                 # Source PDF dokumen
│   └── results/             # Hasil evaluasi per pipeline
├── demo/
│   ├── demo.py              # Entry point Streamlit
│   ├── components.py        # UI components
│   ├── utils.py             # Parser dan utilities
│   └── requirements-demo.txt
├── docs/                    # Dokumentasi arsitektur
├── notebooks/               # Jupyter notebook (comparison)
├── src/
│   ├── agentic_rag.py       # Self-Correcting Agent (LangGraph)
│   ├── conventional_rag.py  # Baseline RAG pipeline
│   ├── evaluate.py          # RAGAS evaluation pipeline
│   ├── ingest.py            # PDF → chunking → ChromaDB
│   ├── parse.py             # PDF → Markdown (LlamaParse)
│   └── rate_limiter.py      # TPM/RPM rate limiter
├── tests/                   # Unit tests + evaluation scripts
├── .env.example             # Template environment variables
├── requirements.txt         # Python dependencies
└── README.md
```

## Penggunaan

### Pipeline Konvensional

```python
from src.conventional_rag import conventional_rag
from src.ingest import load_chroma, get_embeddings
from langchain_groq import ChatGroq

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
retriever = load_chroma().as_retriever(search_kwargs={"k": 3})
result = conventional_rag("Apa saja kelas perkuliahan di NPU?", retriever, llm)
print(result["answer"])
```

### Self-Correcting Agent

```python
from src.agentic_rag import build_agentic_rag
from src.ingest import load_chroma, get_embeddings
from langchain_groq import ChatGroq

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
retriever = load_chroma().as_retriever(search_kwargs={"k": 3})
agent = build_agentic_rag(retriever, llm)

# Synchronous
result = agent("Berapa biaya UKT, SKS, dan herregistrasi?")
print(result["answer"])

# Streaming (real-time trace)
for chunk in agent.stream_run("Apa syarat mengikuti ujian akhir?"):
    print(chunk)  # StreamPart dicts
```

### Evaluasi RAGAS

```bash
# Evaluasi kedua pipeline sekaligus
python -m src.evaluate --pipeline both

# Pipeline spesifik
python -m src.evaluate --pipeline conventional
python -m src.evaluate --pipeline agentic
```

### Demo Streamlit

```bash
streamlit run demo/demo.py
```

Tampilkan real-time ReAct trace dan token streaming dari Self-Correcting Agent. Cocok untuk presentasi sidang skripsi.

## Detail Chunking

| Parameter | Nilai |
|-----------|-------|
| Splitter level 1 | `MarkdownHeaderTextSplitter` (H1/H2/H3) |
| Splitter level 2 | `RecursiveCharacterTextSplitter` |
| **chunk_size** | **1000** karakter |
| **chunk_overlap** | **200** karakter |
| **Total chunks** | **518** |
| Rata-rata panjang | 699 karakter |
| Median | 745 karakter |
| Embedding | `BAAI/bge-m3` (HuggingFace) |

## Evaluasi

Pipeline evaluasi menggunakan **RAGAS** dengan 4 metrik inti:

- **Faithfulness** — Seberapa setia jawaban terhadap konteks
- **Answer Relevancy** — Seberapa relevan jawaban terhadap pertanyaan
- **Context Precision** — Presisi konteks yang diretrieve
- **Context Recall** — Recall konteks yang diretrieve

## Keamanan

- Semua API key disimpan di `.env` (tidak tercommit)
- `.env` sudah tercantum di `.gitignore`
- Tidak ada kredensial hardcoded di source code
- Seluruh akses API menggunakan environment variables
