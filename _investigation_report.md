# Investigation Report — Kasus A & B

## Ringkasan Eksekutif

Investigasi ini membahas dua kasus kegagalan agentic RAG pipeline pada evaluasi
9 pertanyaan dari Buku Pedoman Akademik dan Kemahasiswaan Universitas Nusa Putra
(chunk_size=2000, overlap=200, retriever k=3).

| Metrik | Nilai |
|--------|-------|
| Total idx | 9 (0..8) |
| Agentic > Baseline | 1 (idx 2) |
| Both succeed | 6 (idx 1,3,4,5,6,8) |
| Both fail | 2 (idx 0,7) |

---

## Kasus A (idx 7) — Alih Jenjang SCP

### Pertanyaan

> Apabila seorang mahasiswa alih jenjang dari D3 ke S1 ingin mengikuti
> Study Completion Program (SCP) MBKM Mandiri jalur Internship, berapa tahun
> minimal ia wajib berkuliah di kampus ini dan berapa total konversi SKS
> maksimal yang akan ia dapatkan dari SCP tersebut?

### Ground Truth

> Mahasiswa alih jenjang diwajibkan untuk berkuliah minimal selama 2 tahun
> atau 4 semester. Total kredit konversi maksimal yang diakui dari program SCP
> adalah sebanyak 30 SKS yang dikonversi selama dua semester.

### Hasil Eval

| Sistem | Hasil | Durasi | SKS |
|--------|-------|--------|-----|
| **Baseline** | ❌ | Salah (1 tahun) | ✅ (30 SKS, dari 15×2) |
| **Agentic Run 1** | ❌ | Tidak ditemukan | Tidak ditemukan |

### Metodologi Investigasi

Scan seluruh chunk di ChromaDB dilakukan dengan akses langsung ke collection
via `col.get()` (tanpa limit) setelah `col.count()` untuk konfirmasi total.

```python
vs = load_chroma()
col = vs._collection
total = col.count()           # 282
all_data = col.get()          # tanpa limit
for i in range(len(all_data['ids'])):
    if '30 sks' in all_data['documents'][i].lower():
        # found
```

### Temuan — Data Availability

**Verifikasi 1 — Total chunk ChromaDB**

| Item | Temuan |
|------|--------|
| `col.count()` | **282** (bukan 517-524 seperti dugaan awal) |
| SCP-related chunks | **16 chunk** (indeks 37, 104-113, 119, 122-123, 148, 178) |
| Chunk dengan "30 sks" | **0 dari 282** |
| Chunk dengan "konversi" dalam konteks SCP | **0 dari 16** |

**Verifikasi 2 — Semua chunk SCP terkait**

| Chunk | h1 | h2 | Length | 30sks |
|-------|----|----|--------|-------|
| [104] | MATA KULIAH PILIHAN | 2.7.2 STUDY COMPLETION PROGRAM | 447c | ✗ |
| [105] | MATA KULIAH PILIHAN | 2.7.2.1 SCP-RESEARCH TRACK | 764c | ✗ |
| [106] | MATA KULIAH PILIHAN | SCP National Research | 1646c | ✗ |
| [107] | MATA KULIAH PILIHAN | SCP International Research | 1873c | ✗ |
| [108] | MATA KULIAH PILIHAN | SCP International Research | 226c | ✗ |
| [109] | 2.7.2.2 SCP-INTERNSHIP TRACK | — | 621c | ✗ |
| [110] | 2.7.2.2 SCP-INTERNSHIP TRACK | SCP Internship(Internship) National | 1463c | ✗ |
| [111] | 2.7.2.2 SCP-INTERNSHIP TRACK | SCP International Internship International | 1864c | ✗ |
| [112] | 2.7.2.2 SCP-INTERNSHIP TRACK | SCP International Internship International | 206c | ✗ |
| [113] | 2.7.2.3 SCP-STUDENT EXCHANGE TRACK | — | 1785c | ✗ |
| [148] | PERATURAN BAGI MAHASISWA ASING | 3.7.1 INDEPENDENT MBKM - SCP | 1333c | ✗ |
| [178] | 4.5.1 MBKM MANDIRI - STUDY COMPLETION PROGRAM | — | 1877c | ✗ |

Tidak ada satu pun dari 282 chunk yang mengandung string "30 sks".

**Verifikasi 3 — Data parsing raw**

```bash
# Cari "30 SKS" di data/raw/ (PDF hasil scraping — markdown)
grep -r "30 SKS" data/raw/        # Tidak ditemukan

# Cari "30 sks" di data/raw/
grep -r "30 sks" data/raw/        # Tidak ditemukan

# Satu-satunya file yang mengandung "30 SKS"
grep -r "30 SKS" data/eval/       # data/eval/eval_questions.jsonl (ground truth)
```

### Root Cause

**Data "30 SKS" tidak ada di ChromaDB karena tidak terekstrak dari PDF oleh
LlamaParse (atau hilang saat chunking).**

Berdasarkan konfirmasi user bahwa teks eksak:
> "jumlah kredit konversi yang diakui dalam program ini adalah sebanyak 30 SKS
> (selama dua semester)"

ADA di PDF halaman 24 section 2.7.2, namun **tidak muncul di chunk manapun**,
dapat disimpulkan:

1. LlamaParse (AI PDF parser) gagal mengekstrak teks ini — kemungkinan karena
   format tabel, sidebar, atau teks dalam gambar yang tidak terbaca
2. Atau teks berhasil diparse ke markdown tapi terpotong saat chunking karena
   posisinya di batas `chunk_size=2000` antara intro 2.7.2 (447c) dengan konten
   sub-section berikutnya
3. Chunk [104] (447c) intro 2.7.2 terpotong di tengah kalimat "...baik di
   Nasional" — bukti konkret chunking memotong konten yang seharusnya utuh

### Kesimpulan Kasus A

**Bukan bug pada agentic pipeline.** Agent dan baseline sama-sama gagal karena
informasi yang dibutuhkan tidak tersedia di knowledge base. Ini adalah masalah
**data pipeline (parsing/chunking level)**, bukan **retrieval** atau
**generation**.

---

## Kasus B (idx 2) — Tipe Kelas

### Pertanyaan

> Apa saja tiga tipikal kelas perkuliahan yang ditawarkan untuk mahasiswa
> tingkat sarjana di Universitas Nusa Putra?

### Ground Truth

> Kelas Reguler, Kelas Blended Learning, dan Kelas Internasional.

### Hasil Eval

| Run | Baseline | Agentic |
|-----|----------|---------|
| Run 1 | ❌ (missing: internasional) | ❌ (missing: internasional) |
| Run 2 | ❌ | ❌ (missing: blended, internasional) |
| Run 3 | ❌ | ✅ `complete: true` |

### Analisis

**Baseline gagal** karena hanya 2 dari 3 tipe kelas masuk dalam top-3 retrieval.
Section tentang "Kelas Internasional" tidak ter-retrieve dengan query default.

**Agentic Run 3 berhasil** karena setelah 2 iterasi, agent memperluas query
dan berhasil menemukan chunk tentang "International Class" yang lengkap dengan
3 tipe kelas.

**Run 1 & 2 gagal** karena:
- Context berisi "3 kategori utama" (mata kuliah pilihan) atau "3 program MBKM"
- Agent menginterpretasi ini sebagai jawaban untuk "3 tipe kelas"
- Grader dengan `sub_questions=[]` terlalu permisif — tidak ada sub-question
  yang memverifikasi kelas ketiga secara spesifik

### Root Cause

**Grader terlalu permisif dalam mode single-question (`sub_questions=[]`).**
Context tentang "3 kategori mata kuliah pilihan" dianggap cukup untuk menjawab
pertanyaan tentang "3 tipe kelas perkuliahan" — dua hal yang berbeda secara
semantik.

---

## Analisis Pipeline — Key Improvements

### Dedup Resume Bug (ditemukan dan diperbaiki)

**Bug**: Pada resume logic, filter `r['idx'] not in _completed` di baris 172
menghapus SEMUA idx yang sudah complete dari `results.json`, bukan hanya idx
yang incomplete. Akibatnya setiap resume kehilangan data idx yang sudah sukses.

**Fix**: Filter hanya idx partial (yang `_results[i]` adalah partial state),
bukan idx complete.

### Path Resolution

**Bug**: Script hanya bisa dijalankan dari root worktree karena hardcoded
relative path.

**Fix**: `_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))` +
`os.chdir(_SCRIPT_DIR)` + `sys.path.insert(0, _SCRIPT_DIR)`.

### Atomic Writes

**Fix**: Write ke `.tmp` dulu, baru `os.replace()` ke file final. Mencegah
file korup jika proses crash di tengah write.

### Partial State dengan Context

**Fix**: Partial state sekarang menyimpan data aktual (contexts termasuk)
sehingga resume tidak kehilangan data yang sudah di-retrieve.

### Robustness Lain

- `remaining_runs` di-clamp ke `max(0, ...)`
- Dedup `_results` di load (hapus duplikat idx)
- `check_complete` guard untuk unknown idx
- JSON decode error handling (fallback jika state.json korup)

> **Catatan**: Semua fix di atas diterapkan pada `_exec_tugas3.py` SETELAH
> full run 9 idx selesai. `results.json` yang dianalisis adalah hasil dari
> original run, BUKAN hasil re-run dengan script yang sudah diperbaiki.

---

## Data Pipeline Issue — ChromaDB

### Collection Count Mismatch

| Sumber | Klaim | Aktual |
|--------|-------|--------|
| User (asumsi awal) | 517-524 chunk | 282 chunk |
| Scan pertama (salah) | — | 100 (limit) |
| Scan final (benar) | — | **282** |

Ada kemungkinan ChromaDB di-rebuild dengan konfigurasi berbeda atau marksman
filter dihapus, sehingga jumlah chunk berkurang dari 500+ menjadi 282.

### SCP Chunk Analysis

Dari 16 chunk terkait SCP:

**Chunk [104] — intro 2.7.2 (447c)** — TERPOTONG:
```
MBKM NPU - Study Completion Program (SCP) merupakan program MBKM yang
diselenggarakan secara mandiri oleh Universitas Nusa Putra. Berdasarkan 9
bidang MBKM, Universitas Nusa Putra saat ini memiliki 3 Program MBKM baik di
Nasional
```
Kalimat berakhir mendadak di "Nasional" — lanjutan (maupun Internasional +
deskripsi konversi SKS) hilang dari chunk.

**Chunk [109] — 2.7.2.2 SCP-INTERNSHIP TRACK (621c)** — potongan awal saja
(header + deskripsi singkat tanpa detail konversi SKS).

**Chunk [148] — 3.7.1 SCP for foreign students (1333c)** — menyebut "2 semester"
tapi tidak menyebut "30 SKS" atau "konversi".

### Rekomendasi

1. **Verifikasi output LlamaParse**: Simpan markdown hasil parsing ke file
   untuk diperiksa. Jalankan `python -c "from src.parse import parse_pdf_to_markdown; m = parse_pdf_to_markdown('data/raw/Buku-Pedoman-Akademik-dan-Kemahasiswaan-2025_compressed.pdf'); open('data/raw/parsed.md', 'w', encoding='utf-8').write(m)"` lalu cari "30 SKS" di file tersebut.

2. **Jika ada di markdown**: Masalah di chunking — `chunk_size=2000` terlalu
   kecil untuk dokumen bilingual. Naikkan ke 4000 atau 6000.

3. **Jika tidak ada di markdown**: Masalah di LlamaParse parsing. Tambahkan
   instruksi parsing spesifik atau coba `tier="premium"`.

---

## Lampiran

### Script Scan Final (`_verify_all.py`)

```python
vs = load_chroma()
col = vs._collection
total = col.count()       # 282
all_data = col.get()      # tanpa limit

for i in range(len(all_data['ids'])):
    content = all_data['documents'][i]
    if '30 sks' in content.lower():
        print(f'FOUND in chunk[{i}]')
```

### Hasil Lengkap Eval (9 idx)

| idx | Baseline | Agentic | Keterangan |
|-----|----------|---------|------------|
| 0 | ❌ | ❌ | CDU — keyword "cdu" tidak disebut eksplisit |
| 1 | ✅ | ✅ | IPK 2,85 — found |
| 2 | ❌ | ✅ (run 3) | Tipe kelas — agentic berhasil dengan iterasi |
| 3 | ✅ | ✅ | Masa studi 14smt - 2smt cuti = 12smt |
| 4 | ✅ | ✅ | Grade A/B/C + UTS/UAS |
| 5 | ✅ | ✅ | 8 sertifikat + 6 kegiatan ilmiah |
| 6 | ✅ | ✅ | KKN — perbedaan lokal vs asing |
| 7 | ❌ | ❌ | Alih jenjang SCP — data "30 SKS" tidak ada di DB |
| 8 | ✅ | ✅ | 144 SKS lulus, 138 SKS prasyarat skripsi internasional |
