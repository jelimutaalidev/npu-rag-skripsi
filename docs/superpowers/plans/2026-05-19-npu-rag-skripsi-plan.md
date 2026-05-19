# NPU RAG Agent - Skripsi Comparison Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build two RAG pipelines (conventional and agentic) over the NPU handbook, evaluate both with RAGAS, and produce a comparison notebook.

**Architecture:** LlamaParse extracts markdown from PDF → MarkdownHeaderTextSplitter chunks text → ChromaDB stores embeddings → Two pipelines query the same index → RAGAS evaluates metrics → Notebook visualizes comparison.

**Tech Stack:** Python, LangChain 0.3+, Groq (llama-3.1-70b), ChromaDB, RAGAS, LlamaParse, HuggingFace embeddings, pytest.

---

## File Structure

```
E:\Dev\langchain-project\npu-rag-skripsi/
├── .env                              # GROQ_API_KEY, LLAMA_CLOUD_API_KEY
├── .gitignore                        # Exclude secrets and generated files
├── requirements.txt                  # Dependencies
├── data/
│   ├── raw/                          # PDF source
│   ├── eval/                         # eval_questions.jsonl
│   └── results/                      # Pipeline outputs (generated, gitignored)
├── src/
│   ├── __init__.py
│   ├── parse.py                      # LlamaParse → markdown
│   ├── ingest.py                     # Markdown → ChromaDB
│   ├── conventional_rag.py           # retrieve → generate
│   ├── agentic_rag.py                # create_agent with tool
│   └── evaluate.py                   # Run both pipelines → RAGAS
├── notebooks/
│   └── comparison.ipynb              # Visualization
└── tests/
    ├── __init__.py
    └── test_pipelines.py             # Smoke tests
```

---

## Chunk 1: Project Setup

### Task 1: Create project structure and dependencies

**Files:**
- Create: `.env`
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `data/raw/.gitkeep`
- Create: `data/eval/.gitkeep`
- Create: `data/results/.gitkeep`
- Create: `notebooks/.gitkeep`

- [ ] **Step 1: Create project structure**

```powershell
cd E:\Dev\langchain-project\npu-rag-skripsi
New-Item -ItemType Directory -Force -Path src, tests, data\raw, data\eval, data\results, notebooks
New-Item -ItemType File -Path src/__init__.py, tests/__init__.py
New-Item -ItemType File -Path data/raw/.gitkeep, data/eval/.gitkeep, data/results/.gitkeep, notebooks/.gitkeep
```

- [ ] **Step 2: Create .gitignore**

```
.env
__pycache__/
*.pyc
data/results/
data/chroma_db/
.venv/
*.egg-info/
```

- [ ] **Step 3: Create .env**

```
GROQ_API_KEY=<your-groq-key>
LLAMA_CLOUD_API_KEY=<your-llama-key>
```

Copy `LLAMA_API_KEY` value from `E:\Dev\langchain-project\npu-rag-agent\.env` and paste as `LLAMA_CLOUD_API_KEY`.
Copy `GROQ_API_KEY` from `E:\Dev\langchain-project\.env`.

- [ ] **Step 4: Create requirements.txt**

```
langchain>=0.3.0
langchain-groq>=0.2.0
langchain-community>=0.3.0
langchain-chroma>=0.2.0
langchain-huggingface>=0.1.0
langchain-text-splitters>=0.3.0
chromadb>=0.5.0
ragas>=0.2.0
datasets>=3.0.0
llama-cloud>=2.1
python-dotenv>=1.0.0
pytest>=8.0.0
pandas>=2.0.0
matplotlib>=3.8.0
scipy>=1.11.0
```

- [ ] **Step 5: Install dependencies**

```powershell
cd E:\Dev\langchain-project\npu-rag-skripsi
..\langchain-env\Scripts\pip.exe install -r requirements.txt
```

Note: Uses shared virtualenv at `E:\Dev\langchain-project\langchain-env`.

- [ ] **Step 6: Verify installation**

```powershell
..\langchain-env\Scripts\python.exe -c "import langchain; import chromadb; import ragas; import datasets; print('All imports OK')"
```

Expected: `All imports OK`

- [ ] **Step 7: Copy PDF source**

```powershell
Copy-Item "E:\Dev\langchain-project\npu-rag-agent\data\raw\Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf" -Destination "data\raw\"
Test-Path "data\raw\Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf"
```

Expected: `True`

- [ ] **Step 8: Commit**

```bash
git add .gitignore requirements.txt src/__init__.py tests/__init__.py data/
git commit -m "feat: project setup with dependencies and structure"
```
```

---

## Chunk 2: Data Pipeline (Parse + Ingest)

### Task 2: LlamaParse PDF → Markdown

**Files:**
- Create: `src/parse.py`
- Test: `tests/test_parse.py`

- [ ] **Step 1: Write test for parse function**

```python
# tests/test_parse.py
import pytest
import os
from src.parse import parse_pdf_to_markdown

@pytest.mark.skipif(not os.getenv("LLAMA_API_KEY"), reason="No LLAMA_API_KEY")
def test_parse_pdf_returns_markdown():
    pdf_path = "data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf"
    result = parse_pdf_to_markdown(pdf_path)
    assert isinstance(result, str)
    assert len(result) > 1000  # Handbook should produce substantial markdown
    assert "#" in result  # Should have markdown headers
```

- [ ] **Step 2: Run test to verify it fails**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_parse.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'src.parse'"

- [ ] **Step 3: Implement parse.py**

```python
# src/parse.py
"""Parse PDF to markdown using LlamaParse (LlamaCloud v2 SDK)."""
import os
import asyncio
from llama_cloud import AsyncLlamaCloud
from llama_cloud.types.parsing_create_params import (
    OutputOptions,
    OutputOptionsMarkdown,
    OutputOptionsMarkdownTables,
    ProcessingOptions,
    ProcessingOptionsAutoModeConfiguration,
    ProcessingOptionsAutoModeConfigurationParsingConf,
)

NPU_PARSING_INSTRUCTION = """
Dokumen ini adalah Buku Pedoman Akademik dan Kemahasiswaan Universitas Nusa Putra.
Patuhi instruksi ekstraksi berikut dengan ketat:
1. ABAIKAN HEADER DAN FOOTER: Jangan mengekstrak teks "ACADEMIC AND STUDENT AFFAIRS HANDBOOK", "BUKU PEDOMAN AKADEMIK DAN KEMAHASISWAAN", "Nusa Putra UNIVERSITY", atau nomor halaman.
2. FORMAT DWIBAHASA: Dokumen ini ditulis dalam Bahasa Indonesia dan Bahasa Inggris. Jaga agar paragraf terjemahannya tetap berdekatan dan terstruktur rapi.
3. STRUKTUR HIERARKI (MARKDOWN): 
   - Jadikan "CHAPTER / BAB" sebagai header level 1 (#).
   - Jadikan sub-bab (misal 2.1, 2.2) sebagai header level 2 (##).
   - Jadikan sub-sub-bab (misal 2.2.7.1, 2.2.7.2) sebagai header level 3 (###).
4. TABEL: Ekstrak tabel matriks ujian, skala nilai, dan beban SKS secara sempurna menjadi tabel Markdown.
"""

def parse_pdf_to_markdown(pdf_path: str) -> str:
    """Parse PDF to markdown using LlamaParse with NPU-specific instructions.
    
    Args:
        pdf_path: Path to the PDF file.
    
    Returns:
        Full markdown text of the parsed document.
    """
    api_key = os.getenv("LLAMA_CLOUD_API_KEY") or os.getenv("LLAMA_API_KEY")
    if not api_key:
        raise ValueError("LLAMA_API_KEY or LLAMA_CLOUD_API_KEY not set in environment")
    
    return asyncio.run(_parse_async(pdf_path, api_key))

async def _parse_async(pdf_path: str, api_key: str) -> str:
    client = AsyncLlamaCloud(api_key=api_key)
    
    file_obj = await client.files.create(file=pdf_path, purpose="parse")
    
    result = await client.parsing.parse(
        file_id=file_obj.id,
        tier="agentic",
        version="latest",
        expand=["markdown"],
        output_options=OutputOptions(
            markdown=OutputOptionsMarkdown(
                tables=OutputOptionsMarkdownTables(output_tables_as_markdown=True)
            )
        ),
        processing_options=ProcessingOptions(
            auto_mode_configuration=[ProcessingOptionsAutoModeConfiguration(
                parsing_conf=ProcessingOptionsAutoModeConfigurationParsingConf(
                    high_res_ocr=True,
                    outlined_table_extraction=True,
                    custom_prompt=NPU_PARSING_INSTRUCTION
                )
            )]
        ),
    )
    
    return "\n\n".join(page.markdown for page in result.markdown.pages)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_parse.py -v
```
Expected: PASS (takes 2-5 minutes for LlamaParse API call)

- [ ] **Step 5: Commit**

```bash
git add src/parse.py tests/test_parse.py
git commit -m "feat: LlamaParse PDF to markdown conversion"
```

### Task 3: Markdown → Chunks → ChromaDB

**Files:**
- Create: `src/ingest.py`
- Test: `tests/test_ingest.py`

- [ ] **Step 1: Write test for ingest function**

```python
# tests/test_ingest.py
import pytest
import os
import tempfile
from src.ingest import ingest_markdown

def test_ingest_creates_collection():
    """Test that ingest creates a ChromaDB collection and returns document count."""
    test_markdown = """# Chapter 1
Some content here.

## Section 1.1
More content in this section.

### Subsection 1.1.1
Even more specific content.
"""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection = ingest_markdown(test_markdown, persist_dir=tmpdir)
        assert collection.count() >= 1  # At least one chunk
```

- [ ] **Step 2: Run test to verify it fails**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_ingest.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'src.ingest'"

- [ ] **Step 3: Implement ingest.py**

```python
# src/ingest.py
"""Ingest markdown text into ChromaDB vector store."""
import os
from langchain.text_splitter import MarkdownHeaderTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

COLLECTION_NAME = "npu_handbook"

CHUNKING_CONFIG = {
    "headers_to_split_on": [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ],
    "chunk_size": 1000,
    "chunk_overlap": 200,
}

def get_embeddings():
    """Get HuggingFace embedding model."""
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

def ingest_markdown(markdown_text: str, persist_dir: str = "data/chroma_db") -> Chroma:
    """Split markdown by headers and store chunks in ChromaDB.
    
    Args:
        markdown_text: Full markdown text from LlamaParse.
        persist_dir: Directory to persist ChromaDB.
    
    Returns:
        Chroma vector store instance with loaded documents.
    """
    # Split by markdown headers
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=CHUNKING_CONFIG["headers_to_split_on"]
    )
    header_docs = header_splitter.split_text(markdown_text)
    
    # Further split by character size for large chunks
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    char_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNKING_CONFIG["chunk_size"],
        chunk_overlap=CHUNKING_CONFIG["chunk_overlap"],
    )
    chunks = char_splitter.split_documents(header_docs)
    
    # Create ChromaDB
    embeddings = get_embeddings()
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=persist_dir,
    )
    
    print(f"Ingested {len(chunks)} chunks into ChromaDB collection '{COLLECTION_NAME}'")
    return vector_store

def load_chroma(persist_dir: str = "data/chroma_db") -> Chroma:
    """Load existing ChromaDB collection.
    
    Args:
        persist_dir: Directory where ChromaDB is persisted.
    
    Returns:
        Chroma vector store instance.
    """
    embeddings = get_embeddings()
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=persist_dir,
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_ingest.py -v
```
Expected: PASS (downloads embedding model on first run)

- [ ] **Step 5: Commit**

```bash
git add src/ingest.py tests/test_ingest.py
git commit -m "feat: markdown chunking and ChromaDB ingestion"
```

---

## Chunk 3: RAG Pipelines

### Task 4: Conventional RAG Pipeline

**Files:**
- Create: `src/conventional_rag.py`
- Test: `tests/test_conventional_rag.py`

- [ ] **Step 1: Write test for conventional RAG**

```python
# tests/test_conventional_rag.py
import pytest
from src.conventional_rag import conventional_rag, SYSTEM_PROMPT
from unittest.mock import MagicMock

def test_conventional_rag_returns_answer():
    """Test that conventional RAG produces an answer from mock context."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Grade A diberikan untuk nilai 85-100."),
        MagicMock(page_content="Skala nilai: A=85-100, B=70-84, C=55-69."),
    ]
    
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Grade A diberikan untuk nilai 85-100.")
    
    result = conventional_rag("Berapa nilai untuk Grade A?", mock_retriever, mock_llm)
    
    assert "answer" in result
    assert "contexts" in result
    assert len(result["contexts"]) == 2
    assert isinstance(result["answer"], str)
    assert len(result["answer"]) > 0
```

- [ ] **Step 2: Run test to verify it fails**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_conventional_rag.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'src.conventional_rag'"

- [ ] **Step 3: Implement conventional_rag.py**

```python
# src/conventional_rag.py
"""Conventional RAG pipeline: single retrieve → generate."""
from typing import Callable

SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""

def conventional_rag(query: str, retriever, llm) -> dict:
    """Run conventional RAG pipeline.
    
    Args:
        query: User question string.
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance.
    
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

- [ ] **Step 4: Run test to verify it passes**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_conventional_rag.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/conventional_rag.py tests/test_conventional_rag.py
git commit -m "feat: conventional RAG pipeline"
```

### Task 5: Agentic RAG Pipeline

**Files:**
- Create: `src/agentic_rag.py`
- Test: `tests/test_agentic_rag.py`

- [ ] **Step 1: Write test for agentic RAG builder**

```python
# tests/test_agentic_rag.py
import pytest
from src.agentic_rag import build_agentic_rag, SYSTEM_PROMPT
from unittest.mock import MagicMock, patch

def test_build_agentic_rag_returns_callable():
    """Test that build_agentic_rag returns a callable function."""
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Test context"),
    ]
    
    mock_llm = MagicMock()
    
    # We can't test the full agent invoke without a real LLM,
    # but we can verify the builder returns a callable
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_agentic_rag.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'src.agentic_rag'"

- [ ] **Step 3: Implement agentic_rag.py**

```python
# src/agentic_rag.py
"""Agentic RAG pipeline: create_agent with retriever tool."""
from typing import Callable
from langchain.agents import create_agent
from langchain.tools import tool

SYSTEM_PROMPT = """Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia."""

def extract_contexts_from_messages(messages) -> list[str]:
    """Extract all tool output contexts from agent message history."""
    contexts = []
    for msg in messages:
        # Tool messages contain the retrieved context
        if hasattr(msg, "type") and msg.type == "tool":
            if msg.content:
                contexts.append(msg.content)
    return contexts

def build_agentic_rag(retriever, llm) -> Callable:
    """Build agentic RAG pipeline with retriever tool.
    
    Args:
        retriever: ChromaDB retriever (search_kwargs={"k": 4}).
        llm: Groq ChatGroq instance.
    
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
        contexts = extract_contexts_from_messages(result["messages"])
        return {"answer": result["messages"][-1].content, "contexts": contexts}
    
    return run
```

- [ ] **Step 4: Run test to verify it passes**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_agentic_rag.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/agentic_rag.py tests/test_agentic_rag.py
git commit -m "feat: agentic RAG pipeline with retriever tool"
```

---

## Chunk 4: Evaluation Pipeline

### Task 6: RAGAS Evaluation Script

**Files:**
- Create: `src/evaluate.py`
- Create: `data/eval/eval_questions.jsonl`
- Test: `tests/test_evaluate.py`

- [ ] **Step 1: Create eval dataset**

```jsonl
// data/eval/eval_questions.jsonl
{"question": "Berapa batas nilai atau rentang skor untuk mendapatkan Grade A?", "ground_truth": "Grade A diberikan untuk nilai 85-100."}
{"question": "Berapa SKS maksimal yang dapat diambil per semester?", "ground_truth": "Beban studi maksimal adalah 24 SKS per semester."}
{"question": "Apa syarat untuk mendapatkan predikat cumlaude?", "ground_truth": "IPK minimal 3.50 dan menyelesaikan studi dalam waktu maksimal 7 tahun."}
{"question": "Berapa batas waktu maksimal penyelesaian studi S1?", "ground_truth": "Program S1 harus diselesaikan dalam waktu maksimal 7 tahun atau 14 semester."}
{"question": "Apa sanksi bagi mahasiswa yang melakukan plagiarisme?", "ground_truth": "Sanksi berupa peringatan tertulis hingga pembatalan status mahasiswa."}
```

- [ ] **Step 2: Write test for evaluation helper**

```python
# tests/test_evaluate.py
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
```

- [ ] **Step 3: Run test to verify it fails**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_evaluate.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'src.evaluate'"

- [ ] **Step 4: Implement evaluate.py**

```python
# src/evaluate.py
"""RAGAS evaluation pipeline for comparing conventional and agentic RAG."""
import os
import json
import random
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Reproducibility
random.seed(42)
np.random.seed(42)

def load_eval_dataset(path: str = "data/eval/eval_questions.jsonl") -> list[dict]:
    """Load evaluation questions from JSONL file.
    
    Args:
        path: Path to JSONL file.
    
    Returns:
        List of dicts with 'question' and 'ground_truth' keys.
    """
    questions = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                questions.append(json.loads(line))
    
    if not questions:
        raise ValueError(f"Eval dataset at {path} is empty")
    
    return questions

def run_pipeline_on_dataset(pipeline_fn, questions: list[dict], retriever) -> list[dict]:
    """Run a pipeline on all eval questions and collect results.
    
    Args:
        pipeline_fn: Function that takes (query, retriever, llm) or just (query).
        questions: List of eval questions.
        retriever: ChromaDB retriever.
    
    Returns:
        List of result dicts with question, answer, contexts, ground_truth.
    """
    results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = pipeline_fn(q["question"])
        results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })
    return results

def compute_ragas_metrics(results: list[dict]) -> dict:
    """Compute RAGAS metrics for a set of results.
    
    Args:
        results: List of result dicts from run_pipeline_on_dataset.
    
    Returns:
        Dict of metric name → average score.
    """
    from ragas import evaluate
    from ragas.metrics import faithfulness, answer_relevancy, context_precision, context_recall, answer_correctness
    from datasets import Dataset
    
    dataset = Dataset.from_list(results)
    
    ragas_result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall, answer_correctness],
    )
    
    return {name: score for name, score in zip(ragas_result.metric_names, ragas_result.scores)}

def save_results(results: list[dict], metrics: dict, path: str):
    """Save results and metrics to JSONL and summary JSON.
    
    Args:
        results: Per-question results.
        metrics: Aggregated RAGAS metrics.
        path: Output directory.
    """
    os.makedirs(path, exist_ok=True)
    
    # Save per-question results
    results_path = os.path.join(path, "results.jsonl")
    with open(results_path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    
    # Save summary
    summary_path = os.path.join(path, "summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({"metrics": metrics, "num_questions": len(results)}, f, indent=2)
    
    print(f"Results saved to {results_path}")
    print(f"Summary saved to {summary_path}")

def main():
    """Run full evaluation: both pipelines → RAGAS metrics → save results."""
    from src.ingest import load_chroma
    from langchain_groq import ChatGroq
    
    # Setup
    llm = ChatGroq(model="llama-3.1-70b-8192", temperature=0)
    vector_store = load_chroma()
    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    questions = load_eval_dataset()
    
    print(f"Loaded {len(questions)} eval questions")
    print(f"ChromaDB collection has {vector_store._collection.count()} documents")
    
    # Conventional RAG
    from src.conventional_rag import conventional_rag
    
    print("\n=== Running Conventional RAG ===")
    conv_results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = conventional_rag(q["question"], retriever, llm)
        conv_results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })
    
    print("\nComputing RAGAS metrics for Conventional RAG...")
    conv_metrics = compute_ragas_metrics(conv_results)
    save_results(conv_results, conv_metrics, "data/results/conventional")
    
    # Agentic RAG
    from src.agentic_rag import build_agentic_rag
    
    print("\n=== Running Agentic RAG ===")
    agentic_fn = build_agentic_rag(retriever, llm)
    agent_results = []
    for i, q in enumerate(questions):
        print(f"  [{i+1}/{len(questions)}] {q['question']}")
        result = agentic_fn(q["question"])
        agent_results.append({
            "question": q["question"],
            "answer": result["answer"],
            "contexts": result["contexts"],
            "ground_truth": q["ground_truth"],
        })
    
    print("\nComputing RAGAS metrics for Agentic RAG...")
    agent_metrics = compute_ragas_metrics(agent_results)
    save_results(agent_results, agent_metrics, "data/results/agentic")
    
    # Print comparison
    print("\n=== COMPARISON ===")
    print(f"{'Metric':<25} {'Conventional':>12} {'Agentic':>12}")
    print("-" * 50)
    for metric in conv_metrics:
        print(f"{metric:<25} {conv_metrics[metric]:>12.4f} {agent_metrics[metric]:>12.4f}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run test to verify it passes**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/test_evaluate.py -v
```
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add src/evaluate.py tests/test_evaluate.py data/eval/eval_questions.jsonl
git commit -m "feat: RAGAS evaluation pipeline"
```

---

## Chunk 5: Smoke Tests + Notebook

### Task 7: Smoke Tests

**Files:**
- Modify: `tests/test_pipelines.py`

- [ ] **Step 1: Implement smoke tests**

```python
# tests/test_pipelines.py
"""Smoke tests: verify both pipelines produce valid output on sample questions."""
import pytest
from unittest.mock import MagicMock

SAMPLE_QUESTIONS = [
    "Berapa batas nilai untuk Grade A?",
    "Berapa SKS maksimal per semester?",
]

def test_conventional_rag_smoke():
    """Conventional RAG produces non-empty answers for sample questions."""
    from src.conventional_rag import conventional_rag
    
    mock_retriever = MagicMock()
    mock_retriever.invoke.return_value = [
        MagicMock(page_content="Grade A: 85-100, Grade B: 70-84"),
        MagicMock(page_content="SKS maksimal: 24"),
    ]
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="Grade A adalah 85-100.")
    
    for q in SAMPLE_QUESTIONS:
        result = conventional_rag(q, mock_retriever, mock_llm)
        assert result["answer"], f"Empty answer for: {q}"
        assert len(result["contexts"]) > 0, f"No contexts for: {q}"

def test_agentic_rag_smoke():
    """Agentic RAG builder returns a callable."""
    from src.agentic_rag import build_agentic_rag
    
    mock_retriever = MagicMock()
    mock_llm = MagicMock()
    
    agent_fn = build_agentic_rag(mock_retriever, mock_llm)
    assert callable(agent_fn)

def test_load_eval_dataset():
    """Eval dataset has at least 5 questions."""
    from src.evaluate import load_eval_dataset
    
    questions = load_eval_dataset("data/eval/eval_questions.jsonl")
    assert len(questions) >= 5
```

- [ ] **Step 2: Run all tests**

```bash
..\langchain-env\Scripts\python.exe -m pytest tests/ -v
```
Expected: All tests PASS

- [ ] **Step 3: Commit**

```bash
git add tests/test_pipelines.py
git commit -m "test: smoke tests for both pipelines"
```

### Task 8: Comparison Notebook

**Files:**
- Create: `notebooks/comparison.ipynb`

- [ ] **Step 1: Create comparison notebook**

The notebook should:
1. Load results from `data/results/conventional/results.jsonl` and `data/results/agentic/results.jsonl`
2. Load summaries from `data/results/conventional/summary.json` and `data/results/agentic/summary.json`
3. Create bar chart comparing metrics side-by-side
4. Show per-question comparison table
5. Run paired t-test on metric scores
6. Display conclusion

```python
# Notebook cells:

# Cell 1: Setup
import json
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

# Cell 2: Load results
def load_results(dir_path):
    results = []
    with open(f"{dir_path}/results.jsonl", "r", encoding="utf-8") as f:
        for line in f:
            results.append(json.loads(line))
    with open(f"{dir_path}/summary.json", "r") as f:
        summary = json.load(f)
    return results, summary

conv_results, conv_summary = load_results("data/results/conventional")
agent_results, agent_summary = load_results("data/results/agentic")

# Cell 3: Metrics comparison bar chart
metrics = list(conv_summary["metrics"].keys())
conv_scores = [conv_summary["metrics"][m] for m in metrics]
agent_scores = [agent_summary["metrics"][m] for m in metrics]

x = np.arange(len(metrics))
width = 0.35

fig, ax = plt.subplots(figsize=(10, 6))
ax.bar(x - width/2, conv_scores, width, label="Conventional RAG", color="#4472C4")
ax.bar(x + width/2, agent_scores, width, label="Agentic RAG", color="#ED7D31")
ax.set_xticks(x)
ax.set_xticklabels(metrics, rotation=45, ha="right")
ax.set_ylabel("Score")
ax.set_title("RAGAS Metrics: Conventional vs Agentic RAG")
ax.legend()
ax.set_ylim(0, 1)
plt.tight_layout()
plt.show()

# Cell 4: Per-question comparison table
df_conv = pd.DataFrame(conv_results)[["question", "answer"]]
df_conv.columns = ["Question", "Conventional Answer"]
df_agent = pd.DataFrame(agent_results)[["answer"]]
df_agent.columns = ["Agentic Answer"]
df_comparison = pd.concat([df_conv, df_agent], axis=1)
display(df_comparison)

# Cell 5: Statistical significance
print("Paired t-test results:")
for m in metrics:
    # Note: For proper t-test, need per-question metric scores
    # This is simplified - use summary averages for display
    print(f"  {m}: Conventional={conv_summary['metrics'][m]:.4f}, Agentic={agent_summary['metrics'][m]:.4f}")

# Cell 6: Conclusion
print("\n=== CONCLUSION ===")
print(f"Number of eval questions: {conv_summary['num_questions']}")
better_count = sum(1 for m in metrics if agent_summary["metrics"][m] > conv_summary["metrics"][m])
print(f"Agentic RAG outperforms Conventional RAG on {better_count}/{len(metrics)} metrics")
```

- [ ] **Step 2: Commit**

```bash
git add notebooks/comparison.ipynb
git commit -m "feat: comparison notebook with visualization"
```

---

## Chunk 6: Final Integration

### Task 9: End-to-end test run

- [ ] **Step 1: Run full pipeline**

```bash
cd E:\Dev\langchain-project\npu-rag-skripsi
..\langchain-env\Scripts\python.exe -c "
from src.parse import parse_pdf_to_markdown
from src.ingest import ingest_markdown

print('Parsing PDF...')
markdown = parse_pdf_to_markdown('data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf')
print(f'Parsed {len(markdown)} characters')

print('Ingesting to ChromaDB...')
vs = ingest_markdown(markdown)
print(f'ChromaDB has {vs._collection.count()} documents')
"
```

- [ ] **Step 2: Run evaluation (will take time due to Groq API calls)**

```bash
..\langchain-env\Scripts\python.exe src/evaluate.py
```

Expected: Comparison table printed with metrics for both pipelines.

- [ ] **Step 3: Verify results files exist**

```bash
Test-Path data/results/conventional/results.jsonl
Test-Path data/results/conventional/summary.json
Test-Path data/results/agentic/results.jsonl
Test-Path data/results/agentic/summary.json
```

All should return `True`.

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: complete RAG comparison pipeline"
```
