# Kumpulan Prompt — Skripsi Self-Correcting RAG

Dokumen ini berisi seluruh prompt yang digunakan dalam pipelines RAG (konvensional dan agentic) serta dataset evaluasi untuk keperluan skripsi.

---

## 1. Conventional RAG

### 1.1 System Prompt (conventional_rag.py)

```
Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra. Jawab berdasarkan konteks yang diberikan.
Jika informasi tidak ada dalam konteks, katakan "Saya tidak menemukan informasi
tersebut dalam dokumen." Jawab dalam Bahasa Indonesia.
```

### 1.2 User Prompt Template (conventional_rag.py)

```
Context:
{context_text}

Question: {query}

Answer:
```

---

## 2. Agentic RAG (Self-Correcting Agent)

### 2.1 System Prompt (agentic_rag.py)

```
Anda adalah asisten yang membantu menjawab pertanyaan tentang Buku Pedoman Akademik
dan Kemahasiswaan Universitas Nusa Putra.

ATURAN PENTING:
1. Anda WAJIB mencari informasi terlebih dahulu menggunakan search_handbook tool SEBELUM menjawab.
2. Jangan menjawab dari pengetahuan Anda sendiri. HANYA gunakan informasi dari hasil pencarian.
3. Jawab dalam Bahasa Indonesia.
4. Jika informasi tidak ditemukan setelah 3 kali pencarian, katakan: 'Saya tidak menemukan informasi tersebut dalam dokumen.'
```

### 2.2 Decompose Prompt (DECOMPOSE_PROMPT)

```
Analisis pertanyaan berikut. Jika mengandung MULTIPLE sub-pertanyaan
yang membutuhkan informasi dari berbagai bagian dokumen, pisahkan menjadi sub-pertanyaan individual.
Jika hanya 1 intent, sub_questions harus kosong.

Pertanyaan: {question}
```

### 2.3 Grade Sub-Question Prompt (GRADE_SUB_PROMPT)

```
Anda adalah grader yang menilai apakah dokumen mengandung JAWABAN spesifik
untuk sub-pertanyaan berikut.

Sub-pertanyaan: {sub_question}

Dokumen:
{context}

Jawab hanya YA jika dokumen mengandung informasi konkret (angka spesifik, aturan jelas, definisi)
yang langsung menjawab sub-pertanyaan. Jawab TIDAK jika tidak.

Jawaban:
```

### 2.4 Rewrite Query Prompt (REWRITE_PROMPT)

```
You are analyzing retrieved information to find a specific answer to a user question.

Original question: {question}

The retrieved context does NOT contain the specific answer. You need to search again with a DIFFERENT approach.

Previous search queries that did NOT yield results:
{previous_queries}

IMPORTANT: Do NOT repeat any of the previous search queries. Generate a completely NEW search query that:
1. Uses DIFFERENT keywords, synonyms, or alternative phrasing
2. Includes specific terms, numbers, or technical details relevant to the question
3. Is more targeted and precise than previous attempts
4. Focuses on what is MISSING from the current context

Return ONLY the search query text, nothing else.

New search query:
```

### 2.5 Synthesize Answer Prompt (SYNTHESIZE_PROMPT)

```
Anda adalah asisten QA untuk Buku Pedoman Akademik Universitas Nusa Putra.

Gunakan konteks berikut untuk menjawab pertanyaan.

ATURAN:
1. HANYA gunakan fakta yang EKSPLISIT dalam konteks.
2. DILARANG KERAS menggunakan tabel markdown. Hanya gunakan paragraf atau numbered list (1. 2. 3.) jika ada beberapa poin.
   CONTOH YANG BENAR: "Terdapat tiga kelas: Reguler, Blended Learning, dan Internasional."
   CONTOH YANG SALAH: "| Kelas | Keterangan |\n|-------|------------|"
3. Jika informasi tidak ada di konteks, tulis: "Tidak ditemukan informasi mengenai [topik]."
4. Jawab per sub-pertanyaan secara terpisah.
5. Jawab dalam Bahasa Indonesia.
6. Berikan jawaban yang informatif — jelaskan dengan kalimat utuh, jangan cuma satu kata.

Pertanyaan: {question}
Konteks: {context}

Jawaban:
```

---

## 3. Dataset Evaluasi (eval_questions.jsonl)

### S1 — Single-hop (Faktual Sederhana)

| No | Pertanyaan | Ground Truth |
|----|------------|--------------|
| 0 | Apa nama divisi di Universitas Nusa Putra yang memiliki fungsi untuk mengembangkan kurikulum program studi setiap lima tahun sekali? | Curriculum Development Unit (CDU). |
| 1 | Berapa batas nilai Indeks Prestasi Kumulatif (IPK) minimal yang harus dipertahankan oleh mahasiswa asing pemegang beasiswa agar izin belajarnya dapat diperpanjang? | IPK minimal 2,85. |
| 2 | Apa saja tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa tingkat sarjana di Universitas Nusa Putra? | Kelas Reguler, Kelas Blended Learning, dan Kelas Internasional. |

### S2 — Multi-hop Intra-section

| No | Pertanyaan | Ground Truth |
|----|------------|--------------|
| 3 | Jika seorang mahasiswa program Sarjana mengambil jatah cuti akademik secara maksimal sesuai pedoman, berapa sisa waktu efektif maksimal (dalam hitungan semester) yang masih bisa ia gunakan untuk aktif berkuliah sebelum terkena status Drop Out? | Sisa waktu efektif untuk aktif berkuliah adalah 12 semester. Batas maksimal masa studi S1 adalah 14 semester. Mahasiswa berhak mengambil cuti akademik maksimal sebanyak 2 semester. |
| 4 | Apa saja grade nilai yang menentukan seorang mahasiswa dinyatakan lulus dalam suatu mata kuliah, dan evaluasi ujian apa saja yang secara spesifik diwajibkan untuk memenuhi target 4 Learning Outcomes (LO)? | Mahasiswa dinyatakan lulus jika mendapatkan grade A, B, atau C. Evaluasi ujian yang diwajibkan adalah Ujian Tengah Semester (UTS) untuk kelulusan LO1 dan LO2, serta Ujian Akhir Semester (UAS) untuk pemenuhan LO3 dan LO4. |
| 5 | Apa saja rincian spesifik dari 8 sertifikat kompetensi dan 6 partisipasi kegiatan ilmiah yang diwajibkan sebagai syarat mutlak agar mahasiswa dapat mengikuti Sidang Final Project? | Syarat sertifikat mencakup 4 sertifikat umum (Bahasa Inggris, Bahasa PBB, Public Speaking, dan Tes Potensi Akademik) serta 4 sertifikat kompetensi dari program studi. Syarat 6 kegiatan ilmiah meliputi kehadiran audiens/peserta di 2 seminar nasional (1 di dalam prodi, 1 di luar prodi), 2 konferensi internasional (1 linier dengan keilmuan, 1 di luar keilmuan), dan 2 workshop kemahasiswaan (1 di dalam prodi, 1 di luar prodi). |

### S3 — Multi-hop Cross-section

| No | Pertanyaan | Ground Truth |
|----|------------|--------------|
| 6 | Bagaimana perbedaan alur birokrasi dan persyaratan administratif pendaftaran program Kuliah Kerja Nyata (KKN) Berkelompok antara mahasiswa lokal reguler dengan mahasiswa asing? | Keduanya sama-sama mendaftar KKN melalui Research and Community Service Unit (RCSU). Mahasiswa asing memiliki birokrasi tambahan yaitu wajib berkonsultasi kepada International Relation Office (IRO) dan diwajibkan melapor ke pihak imigrasi. |
| 7 | Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS maksimal yang akan ia dapatkan dari SCP tersebut? | Mahasiswa alih jenjang diwajibkan untuk berkuliah minimal selama 2 tahun atau 4 semester. Total kredit konversi maksimal yang diakui dari program SCP adalah sebanyak 30 SKS yang dikonversi selama dua semester. |
| 8 | Berapa syarat beban pemenuhan SKS minimum bagi sarjana agar bisa dinyatakan lulus, dan jika mahasiswa kelas internasional tersebut memilih menyusun Skripsi Internasional, apa prasyarat jumlah SKS dan bahasa yang harus dipenuhi? | Syarat kelulusan beban pemenuhan SKS minimal untuk program Sarjana adalah 144 SKS. Untuk mengajukan Skripsi Internasional, prasyaratnya adalah mahasiswa harus sudah menyelesaikan setidaknya 138 SKS. Skripsi tersebut wajib ditulis menggunakan bahasa Inggris serta harus menyertakan abstrak ke dalam bahasa Indonesia. |

---

## 4. Arsitektur Prompt Pipeline

```
User Query
    │
    ▼
┌─────────────────────┐
│  DECOMPOSE_PROMPT    │  → Memecah pertanyaan kompleks menjadi sub-pertanyaan
└─────────────────────┘
    │
    ▼
┌─────────────────────┐
│  SYSTEM_PROMPT       │  → Instruksi dasar: harus search dulu, jangan jawab dari LLM
│  + User Query        │
└─────────────────────┘
    │
    ▼ (search_handbook tool)
┌─────────────────────┐
│  GRADE_SUB_PROMPT    │  → Evaluasi apakah konteks menjawab sub-pertanyaan (YA/TIDAK)
└─────────────────────┘
    │
    ├─ YA semua? ───► SYNTHESIZE_PROMPT → Jawaban akhir
    │
    └─ TIDAK? ────► REWRITE_PROMPT → Query baru → ulang pencarian (max 5 iterasi)
```

---

## 5. Konfigurasi Teknis

| Parameter | Nilai |
|-----------|-------|
| LLM Pipeline | Groq `openai/gpt-oss-120b` |
| RAGAS Evaluator | Gemini 3.1 Flash Lite via LiteLLM |
| Embeddings | `BAAI/bge-m3` (1024 dim) via HF Inference API |
| Chunk Size | 2000 karakter |
| Chunk Overlap | 200 karakter |
| Header Split | H1 + H2 (tanpa H3) |
| Retriever k | 3 |
| Max Iterations | 5 |
| ChromaDB Chunks | 269 |
