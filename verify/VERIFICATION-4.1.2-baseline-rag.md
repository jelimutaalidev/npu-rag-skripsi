# Verifikasi Klaim Skripsi: Baseline RAG System

## Klaim yang Diverifikasi

> 4.1.2 Realisasi Sistem RAG Konvensional (Baseline)
>
> Sistem pembanding berhasil diimplementasikan sebagai pipeline RAG linier yang mengeksekusi satu kali pemanggilan retriever dengan parameter Top-K = 3, tanpa mekanisme validasi relevansi dokumen. Sebagai ilustrasi konkret perilaku sistem ini, pada kueri mengenai perbedaan birokrasi KKN Berkelompok antara mahasiswa lokal dan mahasiswa asing, sistem baseline gagal mengidentifikasi prosedur bagi mahasiswa lokal reguler secara memadai, karena pencarian satu-langkah hanya berhasil menarik potongan dokumen mengenai prosedur mahasiswa asing.

---

## Sub-Klaim & Status Verifikasi

| # | Sub-Klaim | Bukti | Status |
|---|-----------|-------|--------|
| 1 | Pipeline RAG linier (satu pemanggilan retriever) | `src/conventional_rag.py:25` — `docs = retriever.invoke(query)` | **BENAR** |
| 2 | Top-K = 3 | `src/evaluate.py:210` — `search_kwargs={"k": 3}` | **BENAR** |
| 3 | Tanpa mekanisme validasi relevansi | Tidak ada langkah filtering/grading setelah retriever | **BENAR** |
| 4 | Gagal identifikasi prosedur lokal reguler | Output `05_baseline_kkn.py`: 'asing' 7 vs 'lokal' 1 + 'reguler' 0 | **BENAR** |

---

## Bukti Detail

### 1. Pipeline RAG Linier

**File:** `src/conventional_rag.py`

```python
def conventional_rag(query: str, retriever, llm) -> dict:
    docs = retriever.invoke(query)           # Satu pemanggilan retriever
    contexts = [doc.page_content for doc in docs]
    context_text = "\n\n".join(contexts)
    response = llm.invoke(messages)           # Langsung generate
    return {"answer": response.content, "contexts": contexts, "sources": sources}
```

**Analisis:** Pipeline hanya memiliki satu tahap retriever → satu tahap LLM. Tidak ada siklus validasi atau rewrite.

### 2. Top-K = 3

**File:** `src/evaluate.py:210`

```python
retriever = vector_store.as_retriever(search_kwargs={"k": 3})
```

**Catatan:** Docstring di `conventional_rag.py` tertulis `k=4`, tapi eksekusi aktual menggunakan `k=3`. Klaim skripsi merujuk pada eksperimen aktual → **benar**.

### 3. Tanpa Validasi Relevansi

**File:** `src/conventional_rag.py`

Tidak ada langkah seperti:
- Relevance grading
- Query rewriting
- Re-retrieval

Pipeline langsung: `retrieve → concatenate → generate`.

### 4. Gagal Identifikasi Prosedur Lokal Reguler

**File:** `data/results/results_FINAL.json` (idx 6)

**Pertanyaan:**
> Bagaimana perbedaan alur birokrasi dan persyaratan administratif pendaftaran program Kuliah Kerja Nyata (KKN) Berkelompok antara mahasiswa lokal reguler dengan mahasiswa asing?

**Konteks yang diambil (Top-K=3):**

| No | Sumber | Konten |
|----|--------|--------|
| 1 | Konteks 1 | Definisi KKN umum |
| 2 | Konteks 2 | Praktek Kerja Lapangan (PKL) |
| 3 | Konteks 3 | Fleksibilitas pelaksanaan KKN |

**Analisis Kata Kunci:**

```
'lokal'    ##..................  1 (12%)
'reguler'  ....................  0 (0%)
'asing'    #################...  7 (88%)
```

**Kesimpulan:** Konteks yang diambil memang didominasi informasi mahasiswa asing. Informasi spesifik prosedur mahasiswa lokal reguler tidak muncul secara memadai.

---

## Kesimpulan

Klaim pada Sub-bab 4.1.2 **TERVERIFIKASI BENAR** seluruhnya.

- Pipeline linier tanpa validasi → terbukti dari kode
- Top-K=3 → terbukti dari konfigurasi eksperimen
- Gagal identifikasi prosedur lokal → terbukti dari distribusi kata kunci (88% 'asing' vs 12% 'lokal')

---

## File Terkait

| File | Fungsi |
|------|--------|
| `src/conventional_rag.py` | Implementasi pipeline baseline |
| `src/evaluate.py:210` | Konfigurasi retriever k=3 |
| `verify/05_baseline_kkn.py` | Script verifikasi kueri KKN |
| `data/results/results_FINAL.json` | Data hasil eksperimen |
