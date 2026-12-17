"""Tes chatbot tanpa model asli dan tanpa internet: katalog kecil buatan + Gemini palsu. Jalankan: python test_chat.py"""
import numpy as np
import pandas as pd

import chat as CB
import rekomendasi_buah as RB

p = pd.DataFrame({
    "fruit_id": ["F1", "F2", "F3", "F4"], "nama_buah": ["Jambu Biji", "Kiwi", "Pepaya", "Pisang"],
    "vit_c_mg": [228, 96, 61, 9], "vit_a_mcg": [30, 4, 47, 3], "vit_k_mcg": [3, 40, 3, 1],
    "vit_e_mg": [0.7, 1.5, 0.3, 0.1], "vit_b6_mg": [0.1, 0.06, 0.04, 0.37], "folate_mcg": [49, 25, 37, 20],
    "harga_per_kg": [33200, 32000, 21600, 22200], "vitamin_dominan": ["C", "C", "C", "B6"]})
for v, s in RB.persen_akg(p).items():
    p["akg_" + v] = s
ART = {"profil": p, "SIM": np.array([[1, .6, .5, .1], [.6, 1, .5, .1], [.5, .5, 1, .1], [.1, .1, .1, 1]])}
CB.PG._panggil_gemini = lambda prompt, key, model: None      # Gemini "mati": semua harus tetap jalan

kasus = [
    ("buah vitamin C di bawah 35rb", "rekomendasi", {"vitamin": "C", "harga_max": 35000}),
    ("vit b6 dong 2 buah", "rekomendasi", {"vitamin": "B6", "top": 2}),
    ("yang tinggi folat", "rekomendasi", {"vitamin": "B9"}),
    ("alternatif kiwi yang lebih murah", "alternatif", {"nama_buah": "Kiwi"}),
    ("jambu biji mahal, ada yang murah?", "alternatif", {"nama_buah": "Jambu Biji"}),
    ("buah buat obat diabetes apa?", "kesehatan", {}),
    ("budget 30rb vitamin apa ya", "tanya_vitamin", {"harga_max": 30000}),
    ("halo", "sapa", {}),
    ("bisa apa aja?", "bantuan", {}),
    ("siapa presiden indonesia", "tidak_paham", {}),
]
for pesan, intent, cek in kasus:
    n = CB.pahami(pesan, p["nama_buah"].tolist())
    assert n["intent"] == intent, (pesan, n)
    assert all(n.get(k) == v for k, v in cek.items()), (pesan, n)

r = CB.jawab(ART, "buah vitamin C di bawah 35rb")
assert r["status"] == "ok" and "Jambu Biji" in r["balasan"] and r["sumber_penjelasan"] == "template", r
assert CB.jawab(ART, "alternatif kiwi")["status"] == "ok"
assert CB.jawab(ART, "vitamin e di bawah 1000")["status"] == "kosong"
assert CB.jawab(ART, "")["status"] == "error" and CB.jawab(ART, "x" * 600)["status"] == "error"
assert "tidak bisa memberi saran kesehatan" in CB.jawab(ART, "buah untuk penyakit jantung")["balasan"]

# Gemini paham pesan yang aturan tidak paham, keluaran aneh ditolak
CB._gagal_terakhir = 0
CB.PG._panggil_gemini = lambda prompt, key, model: '```json\n{"intent": "rekomendasi", "vitamin": "K", "harga_max": null, "nama_buah": null}\n```'
CB.os.environ["GEMINI_API_KEY"] = "palsu"
assert CB.jawab(ART, "pengen yang bagus buat pembekuan")["intent"] == "rekomendasi"
CB._cache.clear()   # pesan yang sama sudah tersimpan dari langkah sebelumnya
CB.PG._panggil_gemini = lambda prompt, key, model: '{"intent": "rekomendasi", "vitamin": "Z"}'
assert CB.jawab(ART, "pengen yang bagus buat pembekuan")["intent"] == "tidak_paham"
CB.PG._panggil_gemini = lambda prompt, key, model: '{"intent": "luar_konteks"}'
assert CB.jawab(ART, "siapa presiden indonesia")["intent"] == "luar_konteks"

# Gemini gagal -> istirahat: tidak dipanggil lagi selama ISTIRAHAT_DETIK
dipanggil = []
CB.PG._panggil_gemini = lambda prompt, key, model: dipanggil.append(1)
CB._gagal_terakhir = 0
CB.jawab(ART, "pesan aneh satu"); CB.jawab(ART, "pesan aneh dua")
assert len(dipanggil) == 1, dipanggil
# Jawaban Gemini yang lolos validasi disimpan: pertanyaan sama tidak memanggil Gemini lagi
import json
panggilan = []
def gemini_valid(prompt, key, model):
    panggilan.append(1)
    return "\n".join(f"{d['nama_buah']}: pilihan yang pas." for d in json.loads(prompt.split("DATA: ", 1)[1]))
CB.PG._panggil_gemini, CB._gagal_terakhir = gemini_valid, 0
CB._cache.clear()
a = CB.jawab(ART, "buah vitamin C di bawah 35rb")
b = CB.jawab(ART, "Buah VITAMIN C di bawah 35rb")
assert a["sumber_penjelasan"] == b["sumber_penjelasan"] == "gemini" and len(panggilan) == 1, (panggilan, a, b)
assert a["dari_cache"] is False and b["dari_cache"] is True and a["balasan"] == b["balasan"]
print("SEMUA TES CHATBOT LULUS")