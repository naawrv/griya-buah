# Panduan Menjalankan di VS Code

## 1. Install (sekali saja)

- **Python 3.11–3.13** dari python.org (versi library model tim AI butuh minimal 3.11). Saat install di Windows, centang *Add Python to PATH*.
- **Node.js 22+** dari nodejs.org.
- **VS Code**, lalu pasang extension **Python** dan **Jupyter**.

## 2. Dataset

Letakkan dataset di folder `data/` dengan nama:
```
griya-buah/data/dataset_buah_rekomendasi (1).csv
```

Daftar harga toko sudah ada di `data/harga_toko.xlsx`. Untuk mengubah atau menambah harga, buka file itu di Excel:
- isi **Buah di Dataset** dengan memilih dari daftar;
- isi **Berat (kg)**, atau kosongkan bila produknya dijual per pack;
- simpan, lalu nyalakan ulang Terminal 1.

## 3. Jalankan (3 terminal di VS Code)

Buka **Terminal → New Terminal**, lalu klik **+** untuk menambah terminal berikutnya.

**Terminal 1 — ml-service (Python)**
```bash
cd ml-service
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Terminal 2 — backend (Express)**
```bash
cd backend
npm install
npm run dev
```

**Terminal 3 — frontend (Vite)**
```bash
cd frontend
npm install
npm run dev
```

Setelah ketiganya jalan, buka **http://localhost:5173**. Nyalakan berurutan 1 → 2 → 3, dan tekan `Ctrl + C` di tiap terminal untuk berhenti.

## 4. Tugas tiap tim

| Tim | File | Yang dikerjakan |
|---|---|---|
| Full-Stack | `frontend/`, `backend/`, `ml-service/main.py`, `ai.py`, `data.py` | Website, API, harga toko. Tinggal menguji dan men-deploy |
| AI | `ml-service/rekomendasi_buah.py`, `penjelasan_gemini.py`, `chat.py`, `model/` | Sudah dipasang. Bila model diperbarui, timpa file-file ini lalu nyalakan ulang Terminal 1 |
| AI | `ml-service/.env` | Isi `GEMINI_API_KEY` (salin dari `.env.example`). Tanpa key, penjelasan dan chatbot tetap jalan memakai template |
| Data Science | `notebook/analisis_data.ipynb` | Isi bagian 1–7, lalu **Run All** |

Setelah file di `ml-service` diubah, matikan dan nyalakan lagi Terminal 1.

**Pertama kali memakai versi ini:** jalankan lagi `pip install -r requirements.txt` di Terminal 1 (dengan `.venv` aktif), karena ada library baru dari tim AI: scikit-learn, joblib, dan google-genai.

## 5. Uji cepat

| Uji | Hasil yang benar |
|---|---|
| http://localhost:8000/api/v1/health | `jumlah_buah: 60`, nama model `DT bawaan …`, dan `buah_dengan_harga_toko: 11` |
| **Rekomendasi**: Vitamin C, harga Rp35.000 | Status hijau, buah urut dari %AKG tertinggi, ada penjelasan per buah |
| **Rekomendasi**: tambah rasa Manis + Rendah kalori | Hasil hanya buah manis dan rendah kalori |
| **Rekomendasi**: centang semua kebutuhan | Status kuning "Tidak ada buah yang memenuhi semua pilihan…" + tombol hapus pilihan |
| **Rekomendasi**: Vitamin E, harga Rp25.000 | Status kuning + tombol saran vitamin lain |
| Tekan **Cari yang lebih murah** pada hasil | Pindah ke Alternatif Murah dan langsung mencari |
| **Alternatif Murah**: Blueberry | Daftar buah dengan gizi mirip, label hemat dan kemiripan |
| **Katalog**: klik satu buah | Baris "Prediksi model" berisi hasil Decision Tree, misalnya "Vitamin K (Decision Tree, keyakinan 100%)" |
| **Tanya asisten**: "buah vitamin C di bawah 35rb" | Daftar buah dari chatbot tim AI |
| Matikan Terminal 1, lalu buka Katalog | Status merah "Layanan model belum berjalan" |
| Buka di HP | Tampilan rapi dan tidak bergeser ke samping |

## 6. Simpan ke GitHub

Lakukan sekali, dari folder `griya-buah`:

```bash
git init
git add .
git commit -m "Website Griya Buah"
git branch -M main
git remote add origin https://github.com/USERNAME/griya-buah.git
git push -u origin main
```

Buat dulu repo kosong bernama `griya-buah` di github.com, lalu ganti `USERNAME` dengan username GitHub kalian.

- **Ikut ter-upload:** dataset dan `harga_toko.xlsx`, karena keduanya dibutuhkan saat deploy.
- **Tidak ikut ter-upload** (sudah diatur di `.gitignore`): `.env` yang berisi API key, `node_modules`, dan `.venv`.

Untuk perubahan berikutnya cukup jalankan:

```bash
git add .
git commit -m "pesan perubahan"
git push
```

## 7. Deploy (hosting sendiri)

Program berjalan di server mana pun yang punya **Python 3.11–3.13** dan **Node.js 22**, dengan perintah yang sama seperti di laptop:

1. Salin project ke server (lewat `git clone` dari GitHub), lalu taruh `data/dataset_buah_rekomendasi (1).csv`, `data/harga_toko.xlsx`, dan `ml-service/.env` berisi `GEMINI_API_KEY`.
2. **ml-service:** `cd ml-service` → `python -m venv .venv` → aktifkan → `pip install -r requirements.txt` → `uvicorn main:app --port 8000` (tanpa `--reload`, tetap di `127.0.0.1`).
3. **Website + backend:** `cd frontend` → `npm ci` → `npm run build`, lalu `cd ../backend` → `npm ci` → `npm start` (port 3000). Express sekaligus menyajikan halaman website dari `frontend/dist`.
4. Arahkan domain ke port 3000 lewat reverse proxy (misalnya Nginx atau Caddy) dengan **HTTPS**. Port 3000 dan 8000 tidak perlu dibuka ke internet.
5. Jalankan ml-service dan backend dengan pengelola proses (misalnya `pm2` atau `systemd`) agar otomatis menyala lagi setelah server restart.

Cek dengan membuka `https://domain-kamu/api/v1/health`: `status` harus `ok` dan `harga_toko.produk` lebih dari 0.
