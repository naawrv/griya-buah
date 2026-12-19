# Dataset Rekomendasi Buah — Griya Buah

`dataset_buah_rekomendasi.csv` berisi **6.000 baris × 30 kolom** (60 jenis buah × 100 variasi sampel) untuk fitur Rekomendasi dan Alternatif Murah.

> **Dataset ini dummy (sintetis).** Nilainya bukan hasil pengukuran atau data stok/harga nyata, dan tidak boleh dipakai sebagai acuan gizi atau keputusan bisnis tanpa verifikasi.

# Sumber Dataset:

- **Dataset Terverifikasi:**
- **fruits_dataset** — [https://www.kaggle.com/datasets/furkanbtk/fruitfusion-dataset] *(digunakan sebagai referensi nilai gizi dasar dan daftar 39 buah)*.
- **ProductPriceIndex** — [https://www.kaggle.com/datasets/everydaycodings/produce-prices-dataset] *(digunakan sebagai referensi harga eksternal; sempat dimuat tetapi tidak terpakai, lihat bagian Harga)*.
- **Data Lainnya (Sumber Tidak Terdokumentasi):** Nilai gizi rinci (vitamin, mineral, indeks glikemik) dan 21 buah tambahan di luar `fruits_dataset` tidak memiliki sumber yang terdokumentasi, sehingga detail metode simulasi variasi dan sebagian sumber nilai gizi dasar tidak dapat diverifikasi ulang secara penuh.

## Cara pembuatan

1. Gabungkan 39 buah dari `fruits_dataset` dengan 21 buah tambahan, lalu tempel `fruit_id`, nama Indonesia, mikronutrien, GI, dan harga dasar.
2. Perbaiki nilai tidak valid (mis. `acidity_pH` kurma = 282, padahal pH hanya 0–14).
3. Gandakan tiap buah 100 kali (`sample_id` F001-001 … F060-100).
4. Beri `kematangan` acak (sekitar 60% matang, 20% mentah, 20% lewat matang). Nilai gula, kalori, pH, serat, umur simpan, vitamin C, dan GI disesuaikan per tingkat kematangan, lalu ditambah variasi acak.
5. Hitung `vitamin_dominan` dan `vitamin_dominan_pct_alg` dari %AKG tertinggi (acuan: C 90 mg, A 600 mcg, K 60 mcg, E 15 mg, B6 1,3 mg, B9 400 mcg). Sistem rekomendasi memakai acuan A 650 mcg dan K 65 mcg, sehingga label ini cocok dengan perhitungan sistem pada 99,2% baris.

Proses lengkap ada di `notebook/dokumentasi_data`. Notebook ini mereplikasi struktur dan sebaran dataset, tetapi nilai tiap baris tidak identik karena bagian acaknya.

## Kolom

| Kelompok | Kolom |
|---|---|
| Identitas | `sample_id`, `fruit_id`, `fruit_name`, `nama_buah` |
| Karakteristik | `season`, `taste_profile`, `top_vitamin`, `top_mineral`, `avg_weight_g`, `shelf_life_days`, `kematangan` |
| Nutrisi per 100 g | `sugar_g`, `calories`, `water_percent`, `fiber_g_per_100g`, `acidity_pH`, `glycemic_index` |
| Vitamin | `vit_c_mg`, `vit_a_mcg`, `vit_k_mcg`, `vit_e_mg`, `vit_b6_mg`, `folate_mcg` |
| Mineral | `potassium_mg`, `magnesium_mg`, `iron_mg`, `calcium_mg` |
| Turunan | `vitamin_dominan`, `vitamin_dominan_pct_alg` |
| Harga | `harga_per_kg_idr` (Rp, simulasi) |

## Keterbatasan

- Data sintetis: pola yang terlihat berasal dari aturan pembuatan data, bukan dunia nyata.
- Nilai gizi tambahan dan harga adalah perkiraan. Verifikasi dengan TKPI Kemenkes atau USDA FoodData Central, dan harga dengan data pasar (mis. PIHPS) sebelum dipakai di luar prototipe.
- Fitur Rekomendasi menghitung %AKG sendiri dari kolom vitamin, bukan hanya membaca `vitamin_dominan`.
