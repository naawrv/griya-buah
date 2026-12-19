# Griya Buah — Sistem Rekomendasi Buah

Capstone Asah 2026 · Tim **A26-CS101** · UMKM **Griya Buah** (toko buah segar & parcel, Griya Bintara Indah, Bekasi)

Website: https://griya-buah-web.onrender.com

Pelanggan Griya Buah sering bertanya, "Buah apa yang tinggi vitamin X dengan harga segini?", lalu penjual harus membalas satu per satu di WhatsApp. Website ini menjawab pertanyaan itu secara otomatis.

## Fitur

| | Fitur | Cara kerja | Endpoint |
|---|---|---|---|
| **Utama 1** | Rekomendasi berdasarkan vitamin & budget | Pilih vitamin (C, A, K, E, B6, B9) dan batas harga per kg, ditambah preferensi opsional: rasa, kebutuhan (rendah kalori, rendah gula, tinggi serat, dll.), dan kematangan. Sistem menampilkan buah dengan %AKG vitamin tertinggi (minimal 10%), diurutkan dari yang tertinggi. Jika kosong, sistem menyarankan vitamin lain yang ada hasilnya. | `POST /api/v1/rekomendasi` |
| **Utama 2** | Alternatif yang lebih murah | Pilih satu buah. Sistem mencari buah lain dengan gizi mirip (cosine similarity ≥ 0,3) yang harganya minimal 5% lebih murah. | `GET /api/v1/alternatif?buah=ID` |
| Pendukung | Penjelasan Gemini | Hasil dijelaskan dengan bahasa natural; jika Gemini tidak aktif, dipakai penjelasan template. | (bagian dari kedua fitur) |
| Pendukung | Prediksi vitamin dominan | Model Decision Tree memprediksi vitamin dominan dari profil gizi (tampil di detail katalog). | `GET /api/v1/prediksi-vitamin` |
| Pendukung | Chatbot | Pertanyaan bebas; di belakang layar tetap memanggil 2 fitur utama. | `POST /api/v1/chat` |
| Pendukung | Temuan data | Temuan tim Data Science dari notebook tampil di Beranda. | `GET /api/v1/insight` |

## Struktur folder

```
griya-buah/
├─ data/          dataset_buah_rekomendasi (1).csv · harga_toko.xlsx (daftar harga toko) · insight_ds.json (temuan DS untuk Beranda) · ringkasan_buah.csv (profil per buah) · README.md (penjelasan dataset)
├─ notebook/      analisis_data.ipynb (analisis DS) · dokumentasi_data.ipynb (pembuatan dataset)
├─ ml-service/    Python + FastAPI      (main.py · ai.py · data.py + kode tim AI: rekomendasi_buah.py · penjelasan_gemini.py · chat.py · model/ · hasil_evaluasi/ · README_model.md)
├─ backend/       Node.js + Express     (server.js — REST API /api/v1 · schema.js — validasi Joi)
├─ frontend/      Vite + Bootstrap 5 + Axios (6 halaman + chatbot pop-up)
├─ docs/          KONTRAK_API.md (format request & respons API)
├─ README.md
└─ PANDUAN.md     (cara menjalankan dan deploy)
```

Alur: **Browser → (Axios) → Express `/api/v1` → (Axios) → FastAPI `/api/v1` → dataset / model / Gemini**

- Front-end tidak pernah memanggil Gemini atau FastAPI secara langsung; semuanya lewat back-end Express, dan API key Gemini hanya ada di server.
- Express memvalidasi setiap request dengan **Joi** (`backend/schema.js`) sebelum diteruskan ke FastAPI.
- Kegagalan apa pun (input salah, model tidak dapat dimuat, ml-service mati, Gemini gagal) dijawab dengan format `{ "status": "error", "pesan": "..." }` dan ditampilkan sebagai pesan yang jelas di halaman.
- Format setiap endpoint tertulis di **docs/KONTRAK_API.md**.

## Halaman website

| Halaman | Isi |
|---|---|
| Beranda | Contoh rekomendasi, dua fitur utama, buah juara per kategori |
| Rekomendasi | Fitur 1: rasa, kebutuhan, vitamin dominan, kematangan, dan batas harga (diketik, dengan tombol −/+) |
| Alternatif Murah | Fitur 2: pilih buah, tampil buah mirip yang lebih murah |
| Katalog | Cari, filter rasa, urutkan (termasuk harga), detail buah, dan prediksi vitamin dominan |
| Cara Pakai | Panduan, arti istilah (%AKG, kemiripan gizi, hemat), dan arti tanda status |
| Tentang | Profil Griya Buah dan tim |

## Keputusan desain

Mockup desain (Figma, versi desktop dan ponsel) dibuat untuk mendokumentasikan tampilan dan alur website.

- **Warna dan huruf:** hijau tua `#173d26` dan emas `#e9c46a` mengikuti nuansa toko buah segar. Judul memakai DM Serif Display agar terasa elegan, isi memakai Plus Jakarta Sans agar mudah dibaca.
- **Satu halaman satu tugas:** Rekomendasi, Alternatif Murah, dan Katalog dibuat terpisah supaya pelanggan tidak bingung. Navbar menempel di atas, dan tombol "Cari Rekomendasi" selalu terlihat.
- **Status yang jelas:** setiap aksi memberi tanda diproses (spinner), berhasil (hijau), peringatan atau hasil kosong (kuning), dan gagal (merah), selalu dengan kalimat yang menjelaskan langkah berikutnya.
- **Tanpa ikon buah atau emoji:** foto asli dari toko dipakai di Beranda dan Tentang agar tampilan tetap bersih.
- **Responsif:** grid Bootstrap menyesuaikan dari ponsel (390 px) sampai desktop, tanpa geser ke samping. Animasi dibuat halus dan dimatikan bila pengguna memilih *reduce motion*.

## Harga

Harga buah diambil dari `data/harga_toko.xlsx`, yaitu daftar harga menu toko Griya Buah. Kolom **Buah di Dataset** menghubungkan produk toko dengan nama buah di dataset.
- Harga per kg = Harga ÷ Berat. Jika satu buah punya beberapa produk, yang dipakai adalah harga per kg **termurah**.
- Produk tanpa berat (dijual per pack) tidak dipakai untuk menghitung harga per kg.
- Buah yang tidak ada di daftar memakai harga dari dataset. Di website harga ditampilkan tanpa label sumber; sumbernya tetap tercatat di field `sumber_harga` pada respons API.
- Untuk mengubah harga, cukup edit Excel-nya lalu nyalakan ulang ml-service. Endpoint `/api/v1/health` menampilkan jumlah buah yang memakai harga toko.

## Bagian AI (`ml-service/`)

Kode tim AI dipakai **apa adanya** (tidak diubah), lalu dihubungkan ke website lewat `ai.py`:

| File tim AI | Isi | Dipakai untuk |
|---|---|---|
| `rekomendasi_buah.py` | Aturan %AKG (≥ 10% acuan harian), cosine similarity (kemiripan ≥ 0,3, hemat ≥ 5%), model Decision Tree | Rekomendasi, Alternatif Murah, prediksi vitamin dominan |
| `penjelasan_gemini.py` | Penjelasan Gemini yang divalidasi, otomatis template bila gagal | Penjelasan di halaman Rekomendasi |
| `chat.py` | Chatbot (aturan + Gemini, batas waktu 10 detik, tolak pertanyaan kesehatan) | Tombol **Tanya asisten** |
| `model/` | `model_buah.pkl`, `profil_buah.csv`, `meta.json` (checksum & versi library) | Dimuat sekali saat ml-service jalan |
| `README_model.md`, `hasil_evaluasi/` | Preprocessing, perbandingan model, alasan memilih Decision Tree, keterbatasan | Dokumentasi |
| `test_chat.py` | Tes chatbot tanpa internet | `python test_chat.py` |

Yang ditambahkan Full-Stack di sekitarnya:
- **`ai.py`**: memberi harga toko ke fungsi tim AI dan memanggil Gemini dengan batas waktu dari `chat.py`.
- **`data.py`**: katalog, filter preferensi (rasa, kebutuhan, kematangan), dan harga toko. Profil buah memakai median buah matang, sama dengan `profil_buah.csv`, sehingga angka di katalog sama dengan hasil rekomendasi.
- **`main.py`**: endpoint `/api/v1/...` dengan format respons website (lihat `docs/KONTRAK_API.md`).

Acuan harian (dari `rekomendasi_buah.py`): C 90 mg, A 650 mcg, K 65 mcg, E 15 mg, B6 1,3 mg, B9 400 mcg.

Bila tim AI memperbarui modelnya, cukup timpa file-file di atas (nama fungsi tetap sama), lalu nyalakan ulang ml-service.

## Data
Penjelasan dataset, sumber, dan cara pembuatannya ada di data/README.md. Analisis dan temuan tim Data Science ada di notebook/analisis_data.ipynb.


## Teknologi dan sumber

Gemini API (Google AI Studio) · scikit-learn · pandas · FastAPI · Express · Joi · Vite · Bootstrap 5 · Axios · dataset dari data/README.md

## Cara menjalankan & deploy

Lihat **PANDUAN.md** (menjalankan di laptop, Git/GitHub, dan deploy).

## Tim

Nazwa Amanda Syifa & Ingmareza Nistyo Athallah (Full-Stack) · Nasya Salsabila Khairunisa & Irfan Wahyu Nur Rochman (Data Science) · Zeanika Intan Risti Hanjani & Natasya Kamila Hidayat (AI)
