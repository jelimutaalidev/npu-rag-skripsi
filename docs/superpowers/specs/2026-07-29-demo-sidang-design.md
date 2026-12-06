# Demo Sidang Skripsi — Self-Correcting RAG

## Tujuan Utama

Demo interaktif untuk **sidang skripsi** yang memperlihatkan sistem Self-Correcting RAG bekerja secara live di depan dosen penguji. Audiens utama adalah **penguji teknis** yang ingin memahami arsitektur agent, mekanisme self-correction, dan bagaimana data mengalir dalam graph.

## Prinsip Desain

- **Transparan** — penguji bisa melihat setiap langkah yang diambil agent secara real-time
- **Teknis namun terbaca** — istilah teknis digunakan, tapi ditampilkan dengan rapi
- **Live-first** — semua visualisasi bergerak saat agent bekerja, bukan statis setelah selesai
- **Data-driven** — UI hanyalah representasi visual dari state yang dikirim backend

---

## Pengalaman Pengguna (User Journey)

### Sebelum menjalankan (idle)
- Halaman menampilkan pilihan pertanyaan dari dataset eval (9 pertanyaan) + kolom untuk mengetik pertanyaan sendiri
- Pengguna bisa memilih dari daftar atau mengetik custom question
- Tombol "Jalankan" berwarna mencolok
- Seluruh antarmuka dalam posisi siap, bersih, tidak berantakan

### Saat agent bekerja (running)
Setelah tombol diklik, halaman menunjukkan progress secara real-time:
- Setiap kali agent memasuki node baru, visual menunjukkan node mana yang aktif
- Node yang sudah selesai berubah status, yang sedang berjalan terlihat jelas
- Teks jawaban muncul kata demi kata saat node `synthesize_answer` bekerja
- Ada timeline yang menunjukkan urutan eksekusi node secara kronologis
- Jika agent melakukan self-correction (rewrite query dan loop), terlihat jelas ada siklus iterasi

### Setelah selesai (complete)
- Jawaban akhir ditampilkan dengan jelas
- Detail pendukung bisa diakses melalui section yang bisa dibuka/tutup:
  - Hasil grading per sub-question dengan alasan grader
  - Chunk dokumen yang diretrieve, lengkap dengan header sumbernya
  - Riwayat self-correction: query apa yang dicoba, apakah ditemukan atau tidak
  - Log keputusan routing: kapan agent memutuskan untuk rewrite atau synthesize
- Side panel merangkum:
  - Sumber dokumen yang digunakan (deduplikasi)
  - Metrik: jumlah iterasi, jumlah sub-pertanyaan, jumlah sumber, durasi
  - Konfigurasi sistem (model, retriever settings, dll)

### Jika terjadi error
- Pesan error muncul jelas, bukan stack trace mentah
- Tombol "Coba Lagi" tersedia untuk menjalankan ulang

---

## Komponen Fungsional (Apa yang Harus Ada)

### 1. Graph Visualizer
Menampilkan 7 node LangGraph sebagai visual statis yang berubah warna saat agent bekerja:
- 🔵 Node yang belum dikunjungi
- 🟡 Node yang sedang aktif (dengan animasi)
- 🟢 Node yang sudah selesai
- 🔴 Node yang gagal

Node bisa diklik untuk melihat data yang dihasilkan node tersebut di panel lain.

### 2. Question Input
Dropdown berisi 9 pertanyaan eval + kolom text untuk pertanyaan kustom. Tombol Jalankan.

### 3. Execution Timeline
Daftar node yang sudah dieksekusi secara kronologis. Setiap node menampilkan:
- Status (sukses/gagal)
- Nama node
- Durasi eksekusi
- Bisa di-expand untuk melihat output detail node

Node yang sedang aktif menunjukkan indikasi loading.

### 4. Jawaban Streaming
Area teks yang menampilkan jawaban secara real-time saat agent menghasilkan token. Tampilan bersih, nyaman dibaca. Kursor berkedip saat streaming, hilang setelah selesai.

### 5. Grader Reasoning
Untuk setiap sub-pertanyaan, tampilkan:
- Apakah ditemukan (YA/TIDAK)
- Alasan grader (response LLM yang menjelaskan kenapa YA atau TIDAK)

### 6. Raw Chunks Viewer
Daftar chunk dokumen yang diretrieve oleh agent, dengan:
- Breadcrumb header (header_1 > header_2)
- Konten chunk (bisa di-expand untuk melihat penuh)

### 7. Iteration History
Jika agent melakukan self-correction (beberapa iterasi), tampilkan tiap iterasi sebagai section terpisah yang berisi:
- Iterasi ke berapa
- Query yang digunakan
- Apakah ditemukan atau tidak
- Chunk yang diretrieve di iterasi itu

Jika data langsung ditemukan (1 iterasi), cukup tampilkan 1 card dengan status sukses.

### 8. Routing Decision Log
Log kronologis setiap keputusan routing agent:
- Node asal → node tujuan
- Alasan kenapa routing ke node tersebut
- Iterasi ke berapa

### 9. Comparison Panel (Conventional vs Agentic)
Dua kolom berdampingan menampilkan jawaban Conventional RAG (baseline) dan Agentic RAG (self-correcting) untuk perbandingan.

Panel ini bisa disembunyikan jika pengguna hanya ingin melihat agentic.

### 10. Side Panel

**Sumber (Sources):**
Daftar sumber dokumen yang digunakan, ditampilkan sebagai breadcrumb (header_1 > header_2). Unik per kombinasi header. Warna atau ikon pembeda per section.

**Metrik:**
Angka-angka ringkas:
- Iterasi pencarian
- Jumlah sub-pertanyaan
- Jumlah sumber unik
- Total durasi (detik)

**Konfigurasi (collapsible):**
Informasi teknis sistem:
- Model LLM yang digunakan
- Embeddings model
- Konfigurasi retriever (k, chunk_size)
- Total chunk di database
- Max iterations

---

## Data yang Tersedia dari Backend

Backend menyediakan data melalui fungsi `stream_run()` yang mengeluarkan event secara real-time. Ada 2 tipe event:

### A. Node updates
Setiap kali node selesai dieksekusi, dikirim state update dari node tersebut:

| Node | Data yang tersedia |
|------|-------------------|
| `decompose_question` | `main_intent` (string), `sub_questions` (list string) |
| `generate_query` | `messages` (berisi tool_call ke search_handbook) |
| `retrieve` | `messages` (berisi hasil pencarian dari tool) |
| `collect_contexts` | `contexts`, `sources`, `previous_queries`, `raw_chunks` |
| `grade_sub_questions` | `sub_answers` (masing-masing: `sub_q`, `found`, `reasoning`), `routing_log` |
| `rewrite_query` | `messages` (query baru), `iteration`, `routing_log` |
| `synthesize_answer` | `messages` (AIMessage dengan final answer) |

### B. Token streaming
Saat model menghasilkan teks, token dikirim satu per satu diikuti informasi node asalnya. Hanya token dari node `synthesize_answer` yang perlu ditampilkan sebagai jawaban.

### C. Final state (setelah stream selesai)
State akhir berisi:
- `answer` — teks jawaban final
- `contexts` — semua konteks yang diretrieve (list string)
- `sources` — metadata sumber (list of `{header_1, header_2, header_3}`)
- `iterations` — jumlah iterasi self-correction
- `previous_queries` — semua query yang digunakan
- `main_intent` — inti pertanyaan
- `sub_questions` — sub-pertanyaan hasil dekomposisi
- `sub_answers` — hasil grading per sub-pertanyaan dengan reasoning
- `raw_chunks` — chunk individual dengan `{content, header_1, header_2, header_3}`
- `routing_log` — log keputusan routing `{from, to, reason, iteration}`

---

## Pola Interaksi Streaming

Backend mengirim event berurutan. Frontend harus mengakumulasi state secara progresif:

1. **Terima event** → update state internal
2. **Node start** → ubah warna graph, mulai timer
3. **Node complete** → update graph, append timeline, update side panel
4. **Token** → append ke buffer jawaban, render
5. **Complete** → semua panel dalam status final

Tidak perlu menunggu semua selesai — rendering terjadi di setiap event untuk memberikan ilusi real-time.

---

## Catatan Teknis

- Tidak ada pembatasan framework. Pilih pendekatan yang paling natural.
- Styling bebas, tidak perlu mengikuti template tertentu. Buat yang profesional dan enak dilihat.
- Fokus pada readability: penguji harus bisa mengikuti alur tanpa perlu bertanya "ini maksudnya apa".
- Ukuran font, kontras warna, spacing — semua harus nyaman untuk presentasi di layar proyektor/LCD.
- Karena demo live menggunakan API eksternal (Groq, HF Inference), loading time perlu diantisipasi dengan indikator progress yang jelas.
