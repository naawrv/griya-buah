"""Penghubung (Full-Stack) antara website dan kode tim AI.

Kode tim AI dipakai apa adanya, tanpa diubah:
- rekomendasi_buah.py  : rekomendasi (aturan %AKG), alternatif (cosine similarity), model Decision Tree
- penjelasan_gemini.py : penjelasan rekomendasi dengan Gemini (otomatis template bila gagal)
- chat.py              : chatbot
- model/               : model_buah.pkl, profil_buah.csv, meta.json

File ini hanya menyiapkan data untuk fungsi-fungsi itu: harga toko Griya Buah dan filter preferensi.
"""
import warnings
from functools import lru_cache
from pathlib import Path

import chat as CB
import data
import penjelasan_gemini as PG
import rekomendasi_buah as RB

MODEL_DIR = Path(__file__).parent / "model"


@lru_cache(maxsize=1)
def artefak() -> dict:
    """Model + profil buah dari tim AI (dimuat sekali). Checksum file diperiksa oleh muat_artefak().

    Peringatan beda versi library (training memakai scikit-learn 1.6.1) disenyapkan: hasil prediksi
    60 buah dengan versi yang lebih baru sudah dicek sama persis dengan versi training.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # InconsistentVersionWarning turunan UserWarning
        return RB.muat_artefak(str(MODEL_DIR))


@lru_cache(maxsize=1)
def artefak_toko() -> dict:
    """Sama dengan artefak(), tetapi harga memakai harga toko bila buahnya ada di data/harga_toko.xlsx."""
    art = artefak()
    profil = art["profil"].copy()
    harga = data.table()["harga_per_kg_idr"]
    profil["harga_per_kg"] = profil["fruit_id"].map(harga).fillna(profil["harga_per_kg"])
    return {**art, "profil": profil}  # urutan baris tetap, jadi matriks kemiripan (SIM) tetap cocok


def rekomendasi(t, vitamin: str, harga_maks: float, jumlah: int) -> dict:
    """RB.rekomendasi pada daftar buah t (sudah disaring preferensi, harga toko)."""
    return RB.rekomendasi({"profil": t}, vitamin, float(harga_maks), int(jumlah))


def jelaskan(hasil: dict) -> dict:
    """Penjelasan Gemini (batas waktu & jeda dari chat.py), template bila gagal -> {sumber, teks}."""
    return PG.jelaskan(hasil, pemanggil=CB.panggil_gemini)


def alternatif(nama_buah: str, jumlah: int) -> dict:
    return RB.alternatif(artefak_toko(), nama_buah, int(jumlah))


def vitamin_dominan_aturan(profil: dict) -> dict:
    return RB.vitamin_dominan_dari_gizi(profil)


def prediksi_vitamin(fruit_id: str) -> dict:
    """Prediksi vitamin dominan oleh model Decision Tree dari profil gizi lengkap buah itu."""
    profil = artefak()["profil"]
    baris = profil[profil["fruit_id"] == fruit_id]
    if baris.empty:
        return {"status": "error", "pesan": "Buah tidak ditemukan."}
    return RB.prediksi_vitamin(artefak(), baris.iloc[0].to_dict())


def prediksi_baris(baris: dict) -> dict:
    """Prediksi Decision Tree dari satu baris profil buah (hasil data.table) -> {vitamin, keyakinan %} atau None."""
    h = RB.prediksi_vitamin(artefak(), baris)
    if h["status"] != "ok":
        return None
    v = h["vitamin_prediksi"]
    return {"vitamin": v, "keyakinan": round(h["probabilitas"][v] * 100), "probabilitas": h["probabilitas"]}


def chat(pesan: str) -> dict:
    return CB.jawab(artefak_toko(), pesan)


def info() -> dict:
    meta = artefak()["meta"]
    return {"model": meta.get("model_nama"), "f1_macro": meta.get("f1_macro_model"), "akurasi": meta.get("akurasi_utama"),
            "versi_modul": RB.__version__}
