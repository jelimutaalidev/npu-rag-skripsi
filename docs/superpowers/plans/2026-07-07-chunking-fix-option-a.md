# Chunking Fix — Option A Implementation Plan

> **For agentic workers:** Execute in worktree `.worktrees/fix-grade-sub-questions`. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Fix orphan intro chunks and improve retrieval context by removing `###` (Header 3) from `MarkdownHeaderTextSplitter` in `ingest.py`.

**Architecture:** Single config change in `CHUNKING_CONFIG` — remove `("###", "Header 3")` from `headers_to_split_on`. Then rebuild ChromaDB with same `chunk_size=1000, overlap=200`. No code structure changes.

**Tech Stack:** Python, LangChain, ChromaDB, BAAI/bge-m3 embeddings via HuggingFace

**Referensi investigasi:** `docs/idx2-investigation-report.md`, `docs/chunking-simulation-report.md`

---

### Task 1: Modify chunking config in ingest.py

**Files:**
- Modify: `src/ingest.py:12-20` (DI worktree `.worktrees/fix-grade-sub-questions/`)

- [ ] **Step 1: Hapus `("###", "Header 3")` dari `headers_to_split_on`**

Edit `src/ingest.py`, ubah `CHUNKING_CONFIG`:
```python
CHUNKING_CONFIG = {
    "headers_to_split_on": [
        ("#", "Header 1"),
        ("##", "Header 2"),
    ],
    "chunk_size": 1000,
    "chunk_overlap": 200,
}
```

- [ ] **Step 2: Verifikasi hasil edit**

Baca file untuk konfirmasi tidak ada perubahan lain yang tidak sengaja.

---

### Task 2: Rebuild ChromaDB dengan config baru

**Files:**
- Modify: `data/chroma_db/` (akan di-replace)

**PENTING:** Rebuild ini akan menghapus collection production `npu_handbook` dan membuat ulang. Pastikan:
- HF_TOKEN valid di `.env`
- Koneksi internet stabil (embedding via HuggingFace Inference API)
- Nama collection tetap `npu_handbook` (biar tidak perlu ubah kode lain)

- [ ] **Step 1: Backup collection lama**

Bisa copi folder `data/chroma_db/` jadi `data/chroma_db_bak/`.

- [ ] **Step 2: Ingest ulang**

Jalankan script ingest untuk rebuild:
```bash
python -c "
from src.ingest import ingest_markdown, load_chroma
from src.parse import parse_pdf_to_markdown

markdown = parse_pdf_to_markdown('data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf')
vs = ingest_markdown(markdown)
print('Done')
"
```

Verifikasi: jumlah chunks ≈ 517 (turun dari 518), mean size ≈ 732 chars.

---

### Task 3: Verifikasi hasil

- [ ] **Step 1: Cek total chunks dan distribusi**

```python
import chromadb
client = chromadb.PersistentClient(path='data/chroma_db')
col = client.get_collection('npu_handbook')
print(f'Total: {col.count()}')
```

- [ ] **Step 2: Verifikasi section 2.2.1 TYPICAL TYPES**

Lakukan keyword search untuk mastiin reguler, blended, internasional masih ada.

```python
docs = col.get(include=['documents', 'metadatas'])
for doc, meta in zip(docs['documents'], docs['metadatas']):
    if doc and 'TYPICAL TYPES' in (meta.get('Header 2', '') or ''):
        has_reg = 'reguler' in doc.lower()
        has_blend = 'blended' in doc.lower()
        has_intl = 'internasional' in doc.lower()
        print(f'Intro+reguler+blended menyatu: {has_reg or has_blend}')
        print(f'Chars: {len(doc)}')
```

- [ ] **Step 3: Test query manual**

Jalankan query untuk pertanyaan idx 2 dan pastikan intro tidak lagi sendiri:
```python
from src.ingest import load_chroma
vs = load_chroma()
results = vs.similarity_search('tiga tipikal kelas perkuliahan sarjana', k=3)
for r in results:
    dl = r.page_content.lower()
    print(f"Path: {r.metadata} | Reguler: {'reguler' in dl} Blended: {'blended' in dl} Internasional: {'internasional' in dl}")
```

---

### Task 4: Commit

- [ ] **Step 1: Stage dan commit**

```bash
cd .worktrees/fix-grade-sub-questions
git add src/ingest.py
git commit -m "fix: remove ### from header split to fix orphan intro chunks

- Remove ('###', 'Header 3') from MarkdownHeaderTextSplitter
- Impact: ~517 chunks (vs 518), ~33 orphans (vs 42)
- Fixes sections 2.2.1, 2.2.6, 6.2 where intro was isolated
- See docs/chunking-simulation-report.md for trade-off analysis"
```
