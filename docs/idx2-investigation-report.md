# Investigasi Root Cause — Evaluasi idx 2 ("3 tipe kelas perkuliahan S1")

## Informasi Umum

- **Project**: NPU RAG Skripsi
- **Vector DB**: ChromaDB (`data/chroma_db/`, collection `npu_handbook`)
- **Embeddings**: BAAI/bge-m3 via HuggingFace Inference API
- **Chunking**: `MarkdownHeaderTextSplitter` (H1/H2/H3) → `RecursiveCharacterTextSplitter` (chunk_size=1000, overlap=200)
- **Total chunks**: 518
- **Production retriever**: `k=3`
- **Sumber dokumen**: `data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf`
- **Evaluasi soal idx 2**: *"Apa saja tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa tingkat sarjana di Universitas Nusa Putra?"*

---

## Metodologi Investigasi

1. **Bypass agent** — Query langsung ke ChromaDB tanpa melalui LangGraph agent
2. **10 variasi query** — semantic variations, semuanya dengan `top-k=10`
3. **Full keyword scan** — scan seluruh 518 chunk untuk mencari kata "reguler", "blended", "internasional"
4. **Rekonstruksi boundary** — Analisis chunk tetangga (sebelum/sesudah) untuk memahami pola pemotongan

---

## Bukti A — Full Keyword Scan (seluruh 518 chunk)

### Pencarian: "reguler" + "blended" + "internasional" dalam 1 chunk
- **Hasil**: NOL (0) chunk yang mengandung ketiga keyword secara simultan
- **Metode**: `collection.get()` + Python string matching (`doc.lower()`)

### Pencarian: kata "tipikal"
- **Hasil**: **1 chunk** ditemukan — Chunk #75 (intro section)

---

## Bukti B — Chunk Boundary Detail (Chunk #73 s.d. #85)

### Chunk #73 — PENYELENGGARAAN PERKULIAHAN (sebelum section kelas)
```
Penyelenggaran perkuliahan di Universitas Nusa Putra mengacu kepada Undang-Undang,
Peraturan Pemerintah serta Standar Nasional Pendidikan Tinggi yang tentunya sejalan
dengan Statuta dan OTK Universitas Nusa Putra serta beberapa peraturan dan kebijakan
pimpinan Universitas Nusa Putra dan Yayasan Perguruan Nusa Putra Sukabumi. Dalam
penyelenggaraan sistem perkuliahan di Universitas Nusa Putra, SIAKAD menjadi bagian
penting karena...
```
(873 chars — tidak ada hubungan dengan tipe kelas)

### Chunk #74 — PENYELENGGARAAN PERKULIAHAN (lanjutan SIAKAD)
```
merupakan sebuah sistem Informasi akademik berbasis web yang digunakan oleh dosen dan
mahasiswa selama masa studi, sehingga mahasiswa dan dosen harus dapat menguasai
penggunaan aplikasi SIAKAD...
```
(777 chars — tidak ada hubungan dengan tipe kelas)

### Chunk #75 — PENYELENGGARAAN PERKULIAHAN > 2.2.1 TYPICAL TYPES OF CLASSES (INTRO — hanya 216 chars!)
```
Universitas Nusa Putra Membuka beberapa tipikal kelas perkuliahan yang terdiri dari
tiga jenis kelas sebagai berikut:
Universitas Nusa Putra offers several types of classes, consisting of the following
three types:
```
**INILAH INTRO NYA — Sangat pendek (216 chars), hanya bilang "tiga jenis kelas sebagai berikut" TANPA menyebutkan nama ketiga kelas.**

### Chunk #76 — PENYELENGGARAAN PERKULIAHAN > 2.2.1 TYPICAL TYPES OF CLASSES > 2.2.1.1 REGULER CLASS
```
Merupakan kelas perkuliahan bagi mahasiswa dalam negeri dimana pembelajaran mayoritas
dilakukan secara tatap muka (Luring) melalui pendekatan Student Centered Learning (SCL)...
```
(740 chars — HANYA deskripsi kelas reguler)

### Chunk #77 — PENYELENGGARAAN PERKULIAHAN > 2.2.1 TYPICAL TYPES OF CLASSES > 2.2.1.2 BLENDED LEARNING CLASS (bagian 1)
```
Kelas Blended Learning di Universitas Nusa Putra menghadirkan pendekatan pembelajaran
yang menyatukan keuntungan dari interaksi langsung di kelas dengan fleksibilitas
pembelajaran daring/online...
```
(533 chars — HANYA deskripsi blended, terpotong)

### Chunk #78 — PENYELENGGARAAN PERKULIAHAN > 2.2.1 TYPICAL TYPES OF CLASSES > 2.2.1.2 BLENDED LEARNING CLASS (bagian 2)
```
The Blended Learning class at Universitas Nusa Putra integrates the benefits of
in-person classroom interaction with the flexibility of online learning...
```
(589 chars — English translation, lanjutan)

### Chunk #79 — PENYELENGGARAAN PERKULIAHAN > 2.2.1 TYPICAL TYPES OF CLASSES > 2.2.1.2 BLENDED LEARNING CLASS (bagian 3)
```
metode pembelajaran seperti live session dan e-learning. Live session memfasilitasi
diskusi real-time antara dosen dan mahasiswa...
```
(879 chars — lanjutan blended)

### Chunk #80 — PENYELENGGARAAN PERKULIAHAN > 2.2.1.3 INTERNATIONAL CLASS (Indonesian)
```
Kelas Internasional di Universitas Nusa Putra menawarkan lingkungan pembelajaran
multikultural yang unik, di mana mahasiswa asing dan mahasiswa Indonesia bergabung
dalam satu kelas...
```
(958 chars — HANYA deskripsi kelas internasional)

### Chunk #81 — PENYELENGGARAAN PERKULIAHAN > 2.2.1.3 INTERNATIONAL CLASS (English)
```
The International Class at Universitas Nusa Putra offers a unique multicultural
learning environment where international and Indonesian students unite in one class...
```
(802 chars — English translation)

### Chunk #82 — PENYELENGGARAAN PERKULIAHAN > 2.2.2 REGISTRATION AND STUDY PLAN CARD
(Sudah masuk section berikutnya, tidak relevan)

---

## Bukti C — Similarity Search Results (Semua 10 Queries, k=10)

### Query #1: "tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa tingkat sarjana"
```
#1  dist=0.7349 — Chunk #75 (intro, 216 chars, tanpa nama kelas)
#2  dist=0.8345 — Mata Kuliah Pilihan (tidak relevan)
#3  dist=0.8380 — CDU curriculum scheme (tidak relevan)
#4  dist=0.8399 — MBKM Mandiri (tidak relevan)
#5  dist=0.8446 — Masa Studi (tidak relevan)
#6  dist=0.8567 — Study Deadline (tidak relevan)
#7  dist=0.8591 — Beban Belajar (tidak relevan)
#8  dist=0.8599 — Case Study Learning (tidak relevan)
#9  dist=0.8636 — Latar Belakang (tidak relevan)
#10 dist=0.8639 — Learning Model (tidak relevan)
```
**Catatan**: Kelas Reguler (#76), Blended (#77-79), Internasional (#80-81) TIDAK muncul di top-10.

### Query #2: "tiga jenis kelas perkuliahan program sarjana"
```
#1  dist=0.8244 — CDU curriculum scheme (tidak relevan)
#2  dist=0.8366 — Chunk #75 (intro)
#3  dist=0.8538 — Learning Model (tidak relevan)
...
```
Kelas Reguler/Blended/Internasional TIDAK muncul di top-10.

### Query #3: "Kelas Reguler Blended Learning Internasional"
```
#1  dist=0.8193 — International Class > Learning in the International Class (70 chars)
#2  dist=0.8320 — Pembelajaran di kelas Internasional (80 chars)
#3  dist=0.8606 — Academic Achievement (English, internasional+reguler)
#4  dist=0.8982 — Assessment Criteria
#5  dist=0.9051 — Academic Achievement (Indonesian, internasional+reguler)
#6  dist=0.9085 — BIPA Learning Class
#7  dist=0.9208 — Blended Learning Class (bagian 3)
#8  dist=0.9228 — International Class (Indonesian)
#9  dist=0.9292 — PKL Mahasiswa Asing
#10 dist=0.9328 — Blended Learning Class (English translation)
```
**Catatan**: Kelas reguler (chunk #76) TIDAK muncul. Blended muncul di #7 dan #10 (distance buruk).

### Query #4: "kelas internasional program S1"
```
#1  dist=0.7978 — SCP Riset Internasional
#2  dist=0.8213 — SCP Internship Track
#3  dist=0.8490 — SCP Internship Track (lanjutan)
#4  dist=0.8575 — Academic Achievement (internasional+reguler)
#5  dist=0.8797 — SCP Student Exchange
#6  dist=0.8893 — International Class (Indonesian)
...
```
Kelas reguler & blended tidak muncul.

### Query #5: "jenis kelas perkuliahan universitas nusa putra"
```
#1  dist=0.5521 — Chunk #75 (intro, BEST DISTANCE dari semua query)
#2  dist=0.7067 — Mata Kuliah Pilihan
#3  dist=0.7084 — Sistem Paket Mata Kuliah
#4  dist=0.7301 — International Class (dari PERATURAN BAGI MAHASISWA ASING)
...
```
Kelas reguler & blended tidak muncul di top-10.

### Query #6: "tipikal kelas perkuliahan sarjana regular blended international"
```
#1  dist=0.8303 — Academic Achievement (internasional+reguler)
#2  dist=0.8642 — Pembelajaran di kelas Internasional
#3  dist=0.8669 — International Class (Indonesian)
#4  dist=0.8679 — Academic Achievement (English, internasional+reguler)
#5  dist=0.8715 — SCP Internship Track
#6  dist=0.8722 — International Class (English)
...
```
Kelas reguler & blended tidak muncul.

### Query #7: "Kelas Reguler Kelas Blended Learning Kelas Internasional"
```
#1  dist=0.6928 — Pembelajaran di kelas Internasional (80 chars)
#2  dist=0.7219 — Academic Achievement (English)
#3  dist=0.7396 — Learning in the International Class (70 chars)
#4  dist=0.7493 — International Class (Indonesian, 958 chars)
#5  dist=0.7662 — Kriteria Penilaian
#6  dist=0.7688 — Blended Learning Class (bagian 3)
#7  dist=0.7801 — Academic Achievement (Indonesian, internasional+reguler)
#8  dist=0.7810 — Assessment Criteria
#9  dist=0.7888 — International Class (English)
#10 dist=0.8102 — Blended Learning Class (bagian 1)
```
Keluar Reguler (chunk #76) TIDAK muncul.

### Query #8: "class types undergraduate regular blended international"
```
#1  dist=0.8322 — International Class (English)
#2  dist=0.8385 — Learning in the International Class (70 chars)
#3  dist=0.8417 — Academic Achievement (internasional+reguler)
#4  dist=0.8481 — Chunk #75 (intro, 216 chars)
#5  dist=0.8530 — International Class (Indonesian)
#6  dist=0.8648 — Pembelajaran di kelas Internasional (80 chars)
#7  dist=0.8655 — Assessment Criteria
#8  dist=0.8750 — International Class (dari PERATURAN MAHASISWA ASING)
#9  dist=0.8788 — Academic Achievement (English)
#10 dist=0.8999 — SCP Riset Internasional
```
Kelas reguler & blended tidak muncul.

### Query #9: "Apa saja tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa tingkat sarjana" (exact eval question)
```
#1  dist=0.7444 — Chunk #75 (intro, 216 chars)
#2  dist=0.8115 — Mata Kuliah Pilihan
#3  dist=0.8145 — CDU curriculum scheme
... (sisa tidak relevan)
```
Kelas reguler/blended/internasional tidak muncul.

### Query #10: "perbedaan kelas reguler blended dan internasional"
```
#1  dist=0.9803 — Assessment Criteria
#2  dist=0.9872 — Academic Achievement (internasional+reguler)
#3  dist=1.0101 — International Class (Indonesian)
#4  dist=1.0108 — International Class (English)
#5  dist=1.0224 — SCP Riset Internasional
#6  dist=1.0267 — Academic Achievement (English)
#7  dist=1.0334 — Kriteria Penilaian
#8  dist=1.0471 — Learning in the International Class (70 chars)
#9  dist=1.0593 — Blended Learning Class (bagian 3)
#10 dist=1.0677 — Pembelajaran di kelas Internasional (80 chars)
```
Semua distance > ~0.98 (sangat buruk). Kelas reguler tidak muncul.

---

## Bukti D — Struktur Chunking & Dampak MarkdownHeaderTextSplitter

Dokumen sumber memiliki struktur markdown:
```
## PENYELENGGARAAN PERKULIAHAN  (Header 2)
  [paragraf intro SIAKAD lenkap]
  ## 2.2.1 TYPICAL TYPES OF CLASSES  (Header 2)
    [intro: "tiga jenis kelas sebagai berikut" — 216 chars]
    ### 2.2.1.1 REGULER CLASS  (Header 3)
      [deskripsi reguler — 740 chars]
    ### 2.2.1.2 BLENDED LEARNING CLASS  (Header 3)
      [deskripsi blended — terpotong jadi 3 bagian: 533+589+879 chars]
    ### 2.2.1.3 INTERNATIONAL CLASS  (Header 3)
      [deskripsi internasional — terpotong jadi 2 bagian: 958+802 chars]
  ## 2.2.2 REGISTRATION AND STUDY PLAN CARD  (Header 2)
```

`MarkdownHeaderTextSplitter` memisahkan dokumen di setiap `###` (Header 3). Akibatnya:
- Konten antara `## 2.2.1` dan `### 2.2.1.1` menjadi Chunk #75 (hanya 216 chars)
- Konten `### 2.2.1.1` menjadi Chunk #76
- Konten `### 2.2.1.2` menjadi Chunks #77-79
- Konten `### 2.2.1.3` menjadi Chunks #80-81

`RecursiveCharacterTextSplitter` (chunk_size=1000, overlap=200) kemudian memotong chunk yang lebih besar dari 1000 chars:
- Blended Learning (aslinya > 2000 chars) terpotong jadi 3 chunk
- International Class (aslinya > 1760 chars) terpotong jadi 2 chunk

---

## Bukti E — Semua Chunk dengan Kata "kelas" di DB

Total: **25 chunk** dari 518 mengandung kata "kelas". Yang paling relevan dengan section 2.2.1 adalah chunk #75-81 (ditunjukkan di Bukti B). Sisanya tersebar di section seperti PERATURAN BAGI MAHASISWA ASING, MATA KULIAH PILIHAN, dll.

---

## Kesimpulan Akhir

### Verdict: KEDUA HIPOTESIS TIDAK SEPENUHNYA TEPAT

**Apa yang sebenarnya terjadi:**

1. **Konten TIGA TIPE KELAS ADA di DB** tapi **TERSEBAR** di 7 chunk terpisah (#75-81). Tidak ada satu chunk pun yang mengandung ketiga nama kelas secara kontigu.

2. **Chunk #75 (intro)** hanya 216 chars — mengatakan "terdiri dari tiga jenis kelas sebagai berikut" **TANPA MENYEBUTKAN NAMA KELAS**. Ini karena dokumen sumber menggunakan sub-heading (`###`), bukan list enumerasi.

3. **Dengan production k=3**, agen hanya mendapatkan ~1-2 chunk relevan. Intro chunk (#75) yang paling sering ter-retrieve (distance terbaik) TIDAK mengandung nama ketiga kelas.

### Kontribusi Root Cause:

| Faktor | Kontribusi | Detail |
|--------|-----------|--------|
| **Chunking (`###` split)** | **70% — PRIMARY** | `MarkdownHeaderTextSplitter` memisahkan intro dari deskripsi tiap kelas secara permanen |
| **Retrieval (k=3)** | **30% — SECONDARY** | Bahkan dengan k=10, kelas reguler & blended sulit ter-retrieve untuk varian query "3 tipe kelas" |
| **Struktur dokumen sumber** | **Contributor** | PDF asli menggunakan sub-heading, bukan list enumerasi di paragraf intro |

### Rekomendasi Perbaikan:

**Prioritas 1 — Ingest.py:**
Hapus `###` dari `headers_to_split_on` sehingga Header 3 tidak dijadikan boundary split. Biarkan RecursiveCharacterTextSplitter memotong secara natural (1000 chars). Atau naikkan chunk_size menjadi 2000-3000 agar satu section utuh bisa muat dalam 1-2 chunk.

**Prioritas 2 — Agentic_rag.py (evaluasi ulang setelah chunking diperbaiki):**
Jika chunking diperbaiki, uji kembali apakah reformulasi query masih perlu ditingkatkan.
