# Design — Pipeline DOCX Skripsi → Markdown (Docling) untuk Agent OpenCode

Tanggal: 2026-08-20
Status: Disetujui (brainstorming)

## Latar Belakang

Dokumen skripsi `.docx` (topik Self-Correcting Agent RAG, LangGraph + GPT-OSS-120B +
ChromaDB, evaluasi RAGAS) perlu diproses menjadi format Markdown terstruktur per-BAB
sebelum dipakai sebagai context read-only oleh sub-agent OpenCode untuk analisis/QA
(cek konsistensi argumen antar-BAB, review terhadap deferred revision items
pasca-sidang, tanya-jawab isi skripsi).

Tool terpilih: **Docling** — layout/structure detection berbasis model, table
reconstruction (TableFormer), deteksi formula → LaTeX, ekspor Markdown + JSON
terstruktur, mendukung DOCX native.

Bukan tujuan: round-trip Markdown → DOCX, automated editing ke skripsi asli, OCR
(input DOCX native, bukan scan).

## Tujuan

- 1 file `skripsi-jeli-final.docx` → kumpulan file Markdown per-BAB (`skripsi-md/`),
  lengkap: tabel valid, gambar ter-ekstrak + caption, rumus LaTeX tetap terbaca.
- Output siap di-load sebagai context sub-agent OpenCode tanpa preprocessing tambahan.
- Pipeline reusable untuk dokumen akademik lain di masa depan (CLI, bukan script sekali pakai).

## Keputusan Kunci

| Keputusan | Pilihan | Alasan |
|---|---|---|
| Sumber | `skripsi-jeli-final.docx` (root repo utama) | Keputusan user = source of truth |
| Tool | Docling (instal baru ke `D:\Jeli\myenv`) | Keputusan user, powerful & future-proof |
| Lokasi kode | Paket `skripsi2md/` di root worktree | Reusable, bukan script `_*.py` sekali pakai |
| Lokasi output | `skripsi-md/` di root worktree | Dekat src/tests/docs, mudah di-load sub-agent |
| Heading | Style Docling + fallback pola teks | Riwayat body text salah ter-style Heading (BAB IV) |
| Metadata | Front-matter YAML + `manifest.json` + full Docling JSON | Traceability paling profesional & robust |
| Idempotensi | Output dir dibersihkan dulu tiap run | Tidak menumpuk/duplikasi |

## Arsitektur

```
skripsi2md/
├── __init__.py          # versi
├── __main__.py          # entry CLI: python -m skripsi2md --input <docx> --out <dir>
├── cli.py               # argparse: --input, --out (default skripsi-md/), --force
├── convert.py           # wrapper Docling DocumentConverter (docx → Document + markdown)
├── headings.py          # klasifikasi heading: style Docling + fallback pola teks
├── split.py             # chunking per BAB, slug filename, front-matter YAML
├── images.py            # ekstrak gambar, rewrite referensi, enrich caption
├── manifest.py          # manifest.json + json/<bab>.json (Docling export_to_dict)
├── report.py            # conversion_report.md (DoD check + warnings)
└── verify.py            # cross-check: jumlah w:tbl & word/media vs hasil
```

Komponen inti:

1. **convert.py** — satu-satunya titik sentuh Docling. Output: `Document` object +
   markdown string. Terisolasi supaya version drift Docling tidak merembet.
2. **headings.py** — jantung robustness. Input: baris markdown. Output: daftar heading
   terklasifikasi `(level, sumber_keputusan)`.
3. **split.py** — pecah konten per BAB, tulis file, tempel front-matter.
4. **verify.py** — baca DOCX zip langsung (`zipfile` + regex XML): hitung `w:tbl`,
   hitung file di `word/media/`; bandingkan dengan hasil Docling.
5. **report.py** — rangkum semua jadi `conversion_report.md` + exit code.

## Aturan Pemrosesan

### Heading (headings.py) — prioritas keputusan

1. **Style Docling** dulu: level = `SectionHeaderItem.level` pada `doc.texts`
   (docling 2.120.3; markdown export memakai level+1 marker, jadi render heading
   sebagai `#`*level agar BAB → `#`, sub-bab → `##`, sub-sub-bab → `###`).
2. **Fallback pola teks** — dua kasus:
   - *Demote*: baris ber-style heading tapi tidak cocok pola BAB/nomor-bagian →
     diturunkan ke `body` (menyembuhkan bug BAB IV: body text ke-styling Heading 1).
   - *Promote*: baris body yang cocok pola `^BAB [IVXLCDM]+` (→ H1) atau
     `^\d+\.\d+(\.\d+)?\s` (→ H2/H3) → dinaikkan jadi heading. Guard anti
     false-positive: panjang baris < 100 karakter, tidak diakhiri tanda baca
     (`.`, `,`, `;`, `:`), dan tidak diawali digit tunggal diikuti spasi
     (mis. "2024", "5 bab") — menekan baris body berawalan angka agar tidak
     salah promote.
3. Setiap keputusan fallback dicatat: `promote/demote + pola + line#` → daftar warning.

### Chunking (split.py)

- Batas BAB = tiap H1. File: `bab1_pendahuluan.md`, `bab2_tinjauan_pustaka.md`, ...
  slug dari judul BAB (contoh: `bab4_hasil_dan_pembahasan.md`).
- Front-matter YAML tiap file:

```yaml
---
bab: 4
judul: HASIL DAN PEMBAHASAN
order: 4
sumber: skripsi-jeli-final.docx
heading_levels: [1, 2, 3]
gambar: 7
tabel: 6
---
```

- Teks sebelum BAB I (abstrak, pengesahan, daftar isi) → `bab0_pendahuluan_dokumen.md`.

### Gambar (images.py)

- Ekstrak dari Docling output ke `skripsi-md/images/`, nama `gambar-<bab>-<n>.<ext>`.
- Alt-text diisi caption di sekitarnya (`Gambar 4.1 Arsitektur Sistem`), bukan nama
  file generik. Caption DOCX biasanya teks biasa di dekat gambar — ambil baris teks
  terdekat sebelum/sesudah referensi gambar.
- Referensi tetap di posisi aslinya dalam teks.

### Rumus

- Docling export `$...$` inline / `$$...$$` block (LaTeX) — dibiarkan apa adanya;
  report menghitung jumlahnya.

### Manifest (manifest.json)

```json
{
  "sumber": "skripsi-jeli-final.docx",
  "tanggal": "2026-08-20",
  "bab": [
    {"bab": 4, "file": "bab4_hasil_dan_pembahasan.md", "judul": "...", "order": 4,
     "headings": [{"level": 2, "teks": "4.1 Hasil Implementasi"}],
     "gambar": ["images/gambar-4-1.png"], "tabel": 6}
  ],
  "warnings": [{"jenis": "demote", "line": 142, "teks": "..."}]
}
```

- `json/docling_full.json` = satu file full Docling `export_to_dict()` (arsip
  metadata masa depan; per-BAB slicing refs seperti `#/texts/0` rapuh, jadi
  disimpan utuh satu file — traceability per-BAB sudah dicakup manifest.json).

### Ekstraksi Gambar (temuan API docling 2.120.3)

- Markdown export DOCX menaruh placeholder `<!-- image -->`; data gambar ada di
  `export_to_dict().pictures[i].image.uri` sebagai **base64 data URI**
  (`data:image/png;base64,...`).
- `images.py` decode base64 → `skripsi-md/images/gambar-<bab>-<n>.<ext>` lalu ganti
  placeholder dengan `![caption](images/gambar-<bab>-<n>.<ext>)`.

### Idempotensi

- Output dir dibersihkan dulu sebelum tulis ulang (bukan menumpuk).
- `--force` untuk overwrite tanpa konfirmasi.

## Alur Data

```
skripsi-jeli-final.docx
  → Docling Document + markdown
  → klasifikasi heading (style + fallback pola)
  → split per BAB → babN_<slug>.md (front-matter YAML)
  → ekstrak gambar → images/ + referensi + caption
  → manifest.json + json/<bab>.json
  → conversion_report.md
```

## Error Handling & Observability

- Kegagalan parsial tidak mematikan pipeline: gambar gagal ekstrak → warning +
  lanjut; tabel tidak terdeteksi Docling tapi ada di XML → warning.
- Semua warning terkumpul di `manifest.json` + `conversion_report.md` dengan format
  `jenis | line/posisi | detail`.
- Exit code: `0` sukses (dengan/tanpa warning), `1` kegagalan fatal (docx tidak
  terbaca, Docling error).
- `conversion_report.md` berisi checklist DoD:

```
[OK]  5/5 BAB terdeteksi
[OK]  42 tabel → 42 tabel di markdown
[WARN] 7/8 gambar diekstrak (1 gagal: word/media/image3.png)
[OK]  3 rumus LaTeX
```

## Testing

- Fixture: DOCX mini dibuat dengan `python-docx` — 2 BAB, 2 tabel, 1 gambar, 1
  paragraf body yang sengaja di-styling Heading 1 (untuk menguji demote).
- Unit: `headings.py` (promote/demote/level), `split.py` (slug, front-matter),
  `images.py` (rename, caption enrich), `verify.py` (count XML vs output).
- Integration (marker `integration`, butuh docling terinstall): konversi fixture
  penuh → file output valid, idempotent (2x run → hasil identik).
- DoD dari requirement (1-8) jadi test assertions.

## Risiko

| Risiko | Mitigasi |
|---|---|
| `pip install docling` berat (kemungkinan torch) | Verifikasi di awal implementasi; jika bermasalah, venv terpisah khusus pipeline |
| Docling version drift | `convert.py` diisolasi — satu titik perubahan |
| Caption gambar bukan elemen terpisah di DOCX | Enrich alt-text dari baris teks terdekat |

## Definition of Done (dari requirement)

1. Format akhir Markdown UTF-8, token-efficient.
2. Struktur heading BAB → `#`, sub-bab → `##`, sub-sub-bab → `###`, konsisten.
3. Tabel valid Markdown table syntax, tidak collapse jadi teks datar.
4. Rumus representasi LaTeX tetap bermakna.
5. Gambar diekstrak ke `images/` + caption/alt-text kontekstual.
6. Chunking per-BAB jadi file `.md` terpisah.
7. Traceability via front-matter + manifest (nomor BAB, judul, urutan).
8. Idempotent — run ulang tanpa duplikasi.

## Out of Scope

- Konversi balik Markdown → DOCX (round-trip).
- Automated editing/writing ke file skripsi asli.
- OCR untuk dokumen hasil scan.