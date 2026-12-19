# Griya Buah — Sistem Rekomendasi Buah berdasarkan Vitamin dan Harga

> **Status data:** dataset adalah **data dummy (sintetis) sepenuhnya, bukan data operasional UMKM** (konfirmasi tim Data Science). Harga di dataset adalah harga referensi dummy; website memakai daftar harga toko (data/harga_toko.xlsx) dengan sedikit modifikasi untuk buah yang dijual Griya Buah. Hasil di bawah hanya mengukur kemampuan pada dataset ini, **bukan kualitas rekomendasi di dunia nyata**.

## 1. Masalah, pengguna, dan penanganan sebelum ada solusi
- **Masalah:** pelanggan sering menanyakan buah yang tinggi vitamin tertentu pada harga yang sesuai; penjual (satu orang) harus menjawab satu per satu lewat WhatsApp.
- **Pengguna sasaran:** pelanggan Griya Buah dan pemilik/admin toko.
- **Sebelum ada solusi:** pelanggan bertanya via chat, penjual membalas manual; pelayanan melambat saat banyak pesan masuk.

## 2. Cara kerja sistem
- **Rekomendasi = aturan transparan:** buah diurutkan menurut **%AKG vitamin pilihan** (per 100 g), hanya yang ≥ 10% AKG ditampilkan (Ambang minimal 10% AKG per 100 g adalah ASUMSI tim, bukan standar klaim label gizi resmi.), lalu harga referensi termurah; bila kosong, disarankan vitamin lain yang punya hasil.
- **Model ML (Gen AI):** pengklasifikasi vitamin dominan dari profil gizi, dilayani lewat REST API (endpoint /api/v1/prediksi-vitamin dan /api/v1/vitamin-dominan). Karena targetnya turunan kolom vitamin, model tidak melampaui aturan; perannya dijelaskan di bagian 5-6.
- **Alternatif lebih murah:** cosine similarity pada profil gizi; hemat ≥ 5% dan kemiripan ≥ 0,3. Cosine dipilih karena skalanya 0-1 (ambang mudah dijelaskan); perbandingan dengan Euclidean memakai metrik kesamaan rasa yang lemah, jadi tidak dipakai untuk menentukan metode.
- **Penjelasan:** Gemini (opsional, di server) memparafrase hasil dan keluarannya divalidasi (nama buah, angka, klaim kesehatan); jika gagal dipakai template.

## 3. Data dan sumber
- `dataset_buah_rekomendasi.csv` (tim Data Science): 6.000 baris = 60 buah × 100 variasi; **data dummy sepenuhnya**.
- **Cara pembuatan data:** Satu baris dasar per buah (60 buah, nilai gizi per 100 g) diperbanyak menjadi 100 variasi per buah lewat simulasi nilai gizi dan label kematangan (`mentah`/`matang`/`lewat_matang`). Baris dasar dibuang setelah penggabungan, sehingga tersisa 6.000 baris.
- **Harga:** `harga_per_kg_idr` dibangkitkan acak per baris menurut kelompok buah (rentang Rp15.000–90.000/kg), bukan harga pasar. Data harga eksternal (`ProductPriceIndex`, USD) sempat dimuat tetapi tidak terpakai karena nama buah tidak cocok saat penggabungan.
- **Dampak:** Karena seluruh nilai akhir bersifat simulasi dan sebagian sumber awal tidak terdokumentasi lengkap, hasil model hanya valid sebagai **demo**. Detail keterbatasan ada di bagian 7.
- **Fitur:** Kandungan gizi, 6 vitamin, mineral, indeks glikemik, rasa, dan kematangan. Target: `vitamin_dominan`. Harga hanya dipakai untuk filter, bukan sebagai fitur model.
- `vitamin_dominan` adalah turunan kolom vitamin (sama dengan vitamin ber-%AKG tertinggi pada 99,2% baris).
- Kamus data singkat:

| Kolom | Peran | Status data |
|---|---|---|
| kolom gizi umum, 6 vitamin, mineral, `glycemic_index` | fitur model & profil | dummy |
| `taste_profile` → `rasa`, `kematangan` | fitur model | dummy |
| `vitamin_dominan` | target (turunan kolom vitamin) | dummy (turunan) |
| `harga_per_kg_idr` → harga referensi | filter harga dan alternatif (bukan fitur model) | dummy |

## 4. Preprocessing dan feature engineering
- Cek missing/duplikat/rentang; outlier IQR dibiarkan; `taste_profile` → `rasa`; `rasa` + `kematangan` di-one-hot; tanpa normalisasi (model tree); harga tidak dipakai sebagai fitur.
- Profil per buah = median buah matang. Evaluasi seluruhnya per buah (GroupKFold) supaya tidak bocor.
- Feature engineering diuji (Cell 7); set fitur terpilih: **akg+share**.

## 5. Perbandingan model (metrik sama, split per buah; metrik utama F1 macro)

**Tabel utama (F1 macro gabungan OOF; std antar-fold hanya ukuran variasi):**

| model | accuracy | balanced_accuracy | f1_macro |
|---|---|---|---|
| Baseline | 0.678 ± 0.128 | 0.167 ± 0.055 | 0.135 ± 0.045 |
| RF bawaan, fitur mentah | 0.767 ± 0.050 | 0.469 ± 0.146 | 0.457 ± 0.136 |
| DT bawaan (class_weight terpilih) | 0.921 ± 0.093 | 0.884 ± 0.099 | 0.871 ± 0.223 |
| Decision Tree (disetel) | 0.906 ± 0.099 | 0.870 ± 0.188 | 0.851 ± 0.233 |
| RF bawaan (class_weight terpilih) | 0.933 ± 0.052 | 0.835 ± 0.113 | 0.864 ± 0.232 |
| Random Forest (disetel) | 0.871 ± 0.082 | 0.555 ± 0.109 | 0.558 ± 0.124 |
| Aturan %AKG (tanpa ML) | 0.992 ± 0.008 | 0.984 ± 0.086 | 0.988 ± 0.086 |

**Selisih dengan bootstrap atas buah:**

| selisih | F1 macro (CI 95%) | bisa dibedakan dari 0? | akurasi (CI 95%) |
|---|---|---|---|
| RF disetel - DT disetel | -0.293 [-0.392, -0.005] | ya | -3.5 poin [-10.8, +4.0] |
| RF disetel - baseline | +0.424 [+0.249, +0.537] | ya | +19.2 poin [+10.2, +29.1] |
| efek feature engineering (RF bawaan) | +0.389 [+0.071, +0.467] | ya | +13.5 poin [+5.9, +21.3] |
| efek tuning (RF) | -0.306 [-0.385, -0.024] | ya | -6.3 poin [-11.7, -1.5] |
| efek tuning (DT) | -0.020 [-0.063, +0.002] | tidak | -1.5 poin [-4.0, +0.0] |
| aturan %AKG - RF disetel | +0.430 [+0.285, +0.551] | ya | +12.1 poin [+5.7, +19.2] |
| aturan %AKG - DT disetel | +0.137 [+0.062, +0.390] | ya | +8.6 poin [+3.6, +14.7] |

**Pengaruh feature engineering** (konfigurasi bawaan, tanpa tuning):

| model / fitur | accuracy | balanced_accuracy | f1_macro |
|---|---|---|---|
| Decision Tree / mentah | 0.713 ± 0.097 | 0.468 ± 0.102 | 0.453 ± 0.137 |
| Random Forest / mentah | 0.767 ± 0.050 | 0.469 ± 0.146 | 0.457 ± 0.136 |
| Decision Tree / akg | 0.712 ± 0.098 | 0.470 ± 0.097 | 0.454 ± 0.136 |
| Random Forest / akg | 0.784 ± 0.065 | 0.588 ± 0.114 | 0.593 ± 0.131 |
| Decision Tree / akg+share | 0.921 ± 0.093 | 0.884 ± 0.099 | 0.871 ± 0.223 |
| Random Forest / akg+share | 0.902 ± 0.093 | 0.848 ± 0.207 | 0.846 ± 0.229 |

F1 macro RF: fitur mentah 0.457 → akg+share 0.846; efek FE pada RF bawaan = +0.389 (CI 95% [+0.071, +0.467]) (bisa dibedakan dari 0). Kenaikan seperti ini sebagian besar berarti **rumus aturan ikut dimasukkan ke fitur**, bukan model yang lebih pintar.

**Penanganan kelas tidak seimbang** (bobot kelas; tanpa oversampling karena variasi per buah sudah hasil simulasi dan duplikasi menambah kebocoran):

| model / class_weight | accuracy | balanced_accuracy | f1_macro | recall A | recall B6 | recall B9 | recall C | recall E | recall K |
|---|---|---|---|---|---|---|---|---|---|
| Decision Tree / None | 0.890 ± 0.050 | 0.701 ± 0.104 | 0.735 ± 0.103 | 0.47 | 0.69 | 0.46 | 0.98 | 0.77 | 0.85 |
| Decision Tree / balanced | 0.921 ± 0.093 | 0.884 ± 0.099 | 0.871 ± 0.223 | 0.98 | 0.69 | 0.97 | 0.96 | 0.77 | 0.94 |
| Random Forest / None | 0.933 ± 0.052 | 0.835 ± 0.113 | 0.864 ± 0.232 | 0.8 | 0.64 | 0.82 | 0.99 | 0.77 | 0.98 |
| Random Forest / balanced | 0.902 ± 0.093 | 0.848 ± 0.207 | 0.846 ± 0.229 | 0.98 | 0.53 | 0.97 | 0.97 | 0.77 | 0.87 |

class_weight yang dipakai: Decision Tree **balanced**, Random Forest **None** (dipakai hanya bila menaikkan F1 macro ≥ 0,005).

**Penyetelan hyperparameter (nested CV; inner 3-fold per buah):**

| model | accuracy | balanced_accuracy | f1_macro |
|---|---|---|---|
| Decision Tree / bawaan (class_weight balanced) | 0.921 ± 0.093 | 0.884 ± 0.099 | 0.871 ± 0.223 |
| Decision Tree / disetel (nested) | 0.906 ± 0.099 | 0.870 ± 0.188 | 0.851 ± 0.233 |
| Random Forest / bawaan (class_weight None) | 0.933 ± 0.052 | 0.835 ± 0.113 | 0.864 ± 0.232 |
| Random Forest / disetel (nested) | 0.871 ± 0.082 | 0.555 ± 0.109 | 0.558 ± 0.124 |

**Ablation dan kebocoran:** tanpa kolom vitamin, Decision Tree hanya akurasi 0.513 / F1 macro 0.198 (baseline 0.678). Split acak per baris menghasilkan akurasi 0.987 karena variasi buah yang sama ada di data latih dan uji; angka itu **tidak dipakai**.
- Tidak ada kelas yang hilang di data latih pada fold mana pun (Cell 6b). Kelas yang tidak muncul di data uji per fold: fold 1: B9 | fold 2: A, B9, E | fold 3: A, E | fold 4: B6 | fold 5: A, E.

## 6. Alasan pemilihan model
Evaluasi kestabilan StratifiedGroupKFold berulang (5 seed × 5 fold): RF rata-rata F1 OOF 0.823 (rentang 0.739-0.902); DT 0.830 (rentang 0.771-0.901); RF lebih tinggi pada 2/5 seed, jadi kestabilan RF tidak terbukti lebih baik dari DT di dataset ini. Evaluasi ini juga bukan bukti generalisasi ke data nyata. 
Konfigurasi *disetel* hanya dipakai bila peningkatan F1 macro > 0,01 dan CI 95% bawah > 0: DT **bawaan** (-0.020 (CI 95% [-0.063, +0.002])), RF **bawaan** (-0.306 (CI 95% [-0.385, -0.024])). Pada data kecil ini tuning tidak terbukti membantu; pada RF justru menurunkan skor. RF − DT (versi terpilih) = -0.007 (CI 95% [-0.086, +0.073]). Dataset ini final (tidak ada penambahan data), jadi model final dipilih otomatis dari hasil evaluasi: **Decision Tree** (RF dan DT setara secara statistik (CI melewati 0), dipilih F1 macro tertinggi; F1 macro DT 0.871, RF 0.864). RF unggul tipis di akurasi, tetapi metrik utama adalah F1 macro karena kelas tidak seimbang dan tiap vitamin sama penting bagi pelanggan. Konfigurasi {'min_samples_leaf': 3, 'class_weight': 'balanced'}, fitur akg+share. Namun aturan %AKG tanpa ML tetap yang tertinggi (akurasi 0.992; F1 macro 0.988); karena itu **rekomendasi memakai aturan**, sedangkan model ML dilayani sebagai komponen terpisah dan dibandingkan terhadap aturan. Untuk kelas langka hasil model tidak stabil (F1 per kelas gabungan fold: A 0.81, E 0.87, B9 0.90; jumlah buah A 2, E 1, B9 2).

## 7. Keterbatasan
1. Dataset gizi sepenuhnya sintetis (dummy) dan tidak mewakili kondisi nyata Griya Buah; cara pembuatannya dijelaskan di data/README.md. Data asli UMKM hanya daftar harga toko (data/harga_toko.xlsx) dengan sedikit modifikasi yang dipakai untuk harga di website.
2. Target adalah turunan kolom vitamin; model "menghitung ulang" aturan. Pada model final (Decision Tree), fitur `share_*` menyumbang 99.2% dari total feature importance. Karena `share_*` dibentuk dari normalisasi %AKG, model dapat dibaca sebagai **aturan %AKG yang disamarkan**, bukan pola independen yang ditemukan dari data.
3. Hanya 60 buah; kelas vitamin langka (A, B9, E) hanya 1-2 buah sehingga skor per kelas tidak stabil; CI lebar.
4. Harga referensi dummy hampir seragam; filter harga dan penghematan alternatif belum bermakna.
5. Ambang 10% AKG adalah asumsi tim; acuan AKG belum diverifikasi (Permenkes 28/2019 / TKPI, kelompok usia belum ditentukan).
6. Gemini sudah diuji dengan API key asli dan berhasil; bila gagal atau kuota habis, penjelasan otomatis memakai template. REST API untuk model tersedia di /api/v1/prediksi-vitamin (Decision Tree); /api/v1/vitamin-dominan memakai aturan %AKG.
7. Pemilihan set fitur (Cell 7) dan class_weight (Cell 8) memakai hasil CV eksploratif yang sama; keduanya belum nested. Evaluasi berulang menguji sensitivitas pembagian buah, tetapi tidak menghapus seluruh bias seleksi.
8. Belum ada validasi oleh pengguna/UMKM; hasil adalah prototype untuk demonstrasi.

## 8. Menjalankan training
```
pip install scikit-learn pandas numpy joblib matplotlib
# API dijalankan lewat ml-service/main.py (lihat PANDUAN.md)
```
API key Gemini: environment variable `GEMINI_API_KEY` di server (jangan ditulis di kode/README).
