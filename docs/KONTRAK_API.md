# Kontrak API — Griya Buah

Base URL: `/api/v1` (Express). Front-end hanya memanggil Express; Express memvalidasi request dengan Joi (`backend/schema.js`) lalu meneruskannya ke FastAPI (`ml-service/main.py`) dengan path yang sama.

## Format respons

| status | Arti | HTTP |
|---|---|---|
| `success` | Ada hasil | 200 |
| `empty` | Request valid, tetapi tidak ada hasil; `pesan` berisi saran | 200 |
| `error` | Input tidak valid / data tidak ditemukan / layanan gagal | 422 / 404 / 503 |

    { "status": "success | empty | error", "pesan": "teks untuk pengguna", "data": ... }

## Endpoint

### POST /rekomendasi — Fitur utama 1
Request:

| Field | Tipe | Wajib | Keterangan |
|---|---|---|---|
| `vitamin` | `C` `A` `K` `E` `B6` `B9` | ya | Vitamin yang dicari |
| `harga_maks` | angka > 0 | ya | Batas harga per kg (Rp) |
| `jumlah` | 1–10 | tidak | Jumlah hasil (default 5) |
| `rasa` | array | tidak | Contoh `["Sweet"]` |
| `kebutuhan` | array | tidak | Contoh `["rendah_kalori"]` (daftar di `/options`) |
| `kematangan` | `mentah` `matang` `lewat_matang` | tidak | |

Respons `success`: `data` = daftar buah (`nama`, `harga_per_kg`, `persen_akg`, `akg`, `prediksi`), `penjelasan`, `sumber_penjelasan` (`gemini` / `template`).
Respons `empty`: `pesan` dan `saran` (vitamin lain yang ada hasilnya).

### GET /alternatif?buah={id}&jumlah={1-10} — Fitur utama 2
`buah` = `fruit_id` (mis. `F009`). Respons: `asal` (buah yang dipilih) dan `data` (buah mirip yang lebih murah, kemiripan ≥ 0,3, hemat ≥ 5%).

### GET /prediksi-vitamin?buah={id}
Prediksi vitamin dominan oleh model Decision Tree. Respons: `vitamin`, `keyakinan` (%), `metode`.

### POST /vitamin-dominan
Request: `vit_c_mg`, `vit_a_mcg`, `vit_k_mcg`, `vit_e_mg`, `vit_b6_mg`, `folate_mcg` (angka ≥ 0). Respons: `vitamin`, `persen_akg`, `metode` (aturan %AKG).

### POST /chat
Request: `pesan` (1–500 karakter). Respons: `balasan`, `intent`, dan `data` bila pertanyaan diarahkan ke fitur utama.

### GET /fruits?q=&rasa=&urut=&halaman=&per_halaman=
Katalog buah. `urut`: `nama` `harga` `kalori` `vitamin_c` `serat`. Respons: `data` dan `meta` (`total`, `halaman`, `jumlah_halaman`).

### GET /options · /highlights · /insight · /health
- `/options`: daftar pilihan vitamin, kebutuhan, musim, rasa, kematangan untuk form.
- `/highlights`: buah juara per kategori untuk Beranda.
- `/insight`: temuan tim Data Science (`data/insight_ds.json`).
- `/health`: status Express, ml-service, model, Gemini, dan jumlah harga toko.

## Pesan error utama

| Kondisi | HTTP | Pesan |
|---|---|---|
| Vitamin kosong / salah | 422 | Pilih salah satu vitamin. |
| Harga kosong, 0, atau bukan angka | 422 | Isi batas harga per kg dengan angka lebih dari 0. |
| Buah tidak dipilih | 422 | Pilih buah yang ingin dicari alternatifnya. |
| ID buah tidak ada | 404 | Buah tidak ditemukan. |
| ml-service mati | 503 | Layanan model (ml-service) belum berjalan atau tidak dapat dihubungi. |
| Gemini gagal / kuota habis | 200 | Tetap `success`, `sumber_penjelasan: template` |
