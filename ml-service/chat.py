"""
chat.py -- chatbot Griya Buah. Logika tetap di rekomendasi_buah.py; Gemini hanya membantu memahami pesan dan merangkai kalimat.

Alur: pesan -> (1) parser aturan (tanpa Gemini) -> (2) bila tidak paham: Gemini mengekstrak maksud ke JSON
-> (3) RB.rekomendasi / RB.alternatif -> (4) penjelasan Gemini (divalidasi) -> fallback template.
Gemini lambat / kuota habis / error -> chatbot tetap menjawab dari aturan + template.
"""
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as _Timeout

import penjelasan_gemini as PG
import rekomendasi_buah as RB

MODEL = "gemini-3.5-flash-lite"
BATAS_DETIK = 10          # lebih lama dari ini -> anggap Gemini gagal
ISTIRAHAT_DETIK = 60      # setelah gagal, Gemini tidak dipanggil dulu selama ini (hemat kuota)
MAKS_PESAN = 500
_gagal_terakhir = 0.0
_pool = ThreadPoolExecutor(max_workers=4)
MAKS_CACHE = 500
_cache = {}               # hasil Gemini yang lolos validasi; data katalog final, jadi tidak perlu kedaluwarsa


def _simpan(kunci, nilai):
    if len(_cache) >= MAKS_CACHE:   # shortcut: dikosongkan total saat penuh; ganti ke LRU/Redis bila pengguna banyak
        _cache.clear()
    _cache[kunci] = nilai

KATA_KESEHATAN = PG.KATA_TERLARANG + ("sakit", "gejala", "dokter", "hamil", "gula darah", "tekanan darah", "flu", "demam", "imun")
KATA_ALTERNATIF = ("alternatif", "pengganti", "mirip", "lebih murah", "yang murah", "selain", "ganti")
KATA_SAPA = ("halo", "hai", "hi", "hello", "pagi", "siang", "sore", "malam", "assalamualaikum", "permisi")
KATA_BANTUAN = ("bisa apa", "bantuan", "help", "cara pakai", "caranya", "menu")

BANTUAN = ("Saya bisa bantu:\n"
           "1. Cari buah tinggi vitamin tertentu sesuai budget. Contoh: \"buah vitamin C di bawah 35rb\"\n"
           "2. Cari alternatif yang lebih murah. Contoh: \"alternatif kiwi yang lebih murah\"\n"
           f"Vitamin yang tersedia: {', '.join(RB.VIT)} (B9 = folat).")
TOLAK_KESEHATAN = ("Maaf, saya tidak bisa memberi saran kesehatan, penyakit, atau pengobatan. "
                   "Untuk itu silakan konsultasi ke dokter atau ahli gizi.\n" + BANTUAN)
TOLAK_LUAR = "Maaf, saya hanya bisa membantu seputar buah, vitamin, dan harga di Griya Buah.\n" + BANTUAN


# ---------------------------------------------------------------- Gemini dengan batas waktu + istirahat
def panggil_gemini(prompt, api_key=None, model=MODEL):
    """Teks dari Gemini, atau None bila tidak ada key / lambat / error / sedang istirahat. Tidak pernah melempar error."""
    global _gagal_terakhir
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key or time.time() - _gagal_terakhir < ISTIRAHAT_DETIK:
        return None
    try:
        # shortcut: thread yang lewat batas waktu tetap jalan di belakang; cukup untuk demo, ganti ke timeout SDK bila trafik tinggi
        teks = _pool.submit(PG._panggil_gemini, prompt, key, model).result(timeout=BATAS_DETIK)
    except _Timeout:
        teks = None
    if not teks:
        _gagal_terakhir = time.time()
    return teks


# ---------------------------------------------------------------- parser aturan (tanpa Gemini)
def _ada(teks, kata):
    return any(re.search(r"\b" + re.escape(k) + r"\b", teks) for k in kata)


def cari_vitamin(t):
    if "folat" in t:
        return "B9"
    m = re.search(r"\b(b6|b9)\b", t) or re.search(r"\bvit(?:amin)?\.?\s*(b6|b9|c|a|k|e)\b", t)
    return m.group(1).upper() if m else None


def cari_harga(t):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(rb|ribu|k)\b", t)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 1000)
    m = re.search(r"(?:rp\.?\s*)?(\d{1,3}(?:\.\d{3})+|\d{4,})", t)
    return int(m.group(1).replace(".", "")) if m else None


def cari_top(t):
    m = re.search(r"\b(\d{1,2})\s*(?:buah|rekomendasi|pilihan|aja|saja)\b", t)
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= 20 else None


def cari_buah(t, katalog):
    for nama in sorted(katalog, key=len, reverse=True):     # "jambu biji" dicek sebelum "jambu"
        if re.search(r"\b" + re.escape(nama.lower()) + r"\b", t):
            return nama
    return None


def pahami(pesan, katalog):
    """Maksud pesan dari aturan saja -> dict intent + parameter."""
    t = pesan.lower()
    if _ada(t, KATA_KESEHATAN):
        return {"intent": "kesehatan"}
    vit, harga, buah = cari_vitamin(t), cari_harga(t), cari_buah(t, katalog)
    if buah and (_ada(t, KATA_ALTERNATIF) or "murah" in t) and not vit:
        return {"intent": "alternatif", "nama_buah": buah}
    if vit:
        return {"intent": "rekomendasi", "vitamin": vit, "harga_max": harga, "top": cari_top(t)}
    if harga or "vitamin" in t:
        return {"intent": "tanya_vitamin", "harga_max": harga}
    if _ada(t, KATA_BANTUAN):
        return {"intent": "bantuan"}
    if _ada(t, KATA_SAPA):
        return {"intent": "sapa"}
    return {"intent": "tidak_paham"}


def pahami_gemini(pesan, katalog):
    """Dipakai hanya bila aturan tidak paham. Keluaran Gemini divalidasi ketat; gagal -> None."""
    kunci = ("paham", " ".join(pesan.lower().split()))
    if kunci in _cache:
        return _cache[kunci]
    prompt = "\n".join([
        "Kamu pengurai pesan pelanggan toko buah. Balas HANYA JSON satu baris tanpa penjelasan, format:",
        '{"intent": "rekomendasi|alternatif|luar_konteks", "vitamin": "C|A|K|E|B6|B9|null", "harga_max": angka rupiah atau null, "nama_buah": "nama dari daftar atau null"}',
        "intent luar_konteks untuk pesan yang bukan soal buah, vitamin, atau harga buah.",
        "Daftar buah: " + ", ".join(katalog),
        "Pesan pelanggan: " + json.dumps(pesan, ensure_ascii=False),
    ])
    teks = panggil_gemini(prompt)
    if not teks:
        return None
    try:
        d = json.loads(re.sub(r"^```(?:json)?|```$", "", teks.strip()).strip())
    except ValueError:
        return None
    intent, vit, buah, harga = d.get("intent"), d.get("vitamin"), d.get("nama_buah"), d.get("harga_max")
    harga = harga if isinstance(harga, (int, float)) and not isinstance(harga, bool) and harga > 0 else None
    if intent == "rekomendasi" and vit in RB.VIT:
        hasil = {"intent": "rekomendasi", "vitamin": vit, "harga_max": harga, "top": None}
    elif intent == "alternatif" and buah in katalog:
        hasil = {"intent": "alternatif", "nama_buah": buah}
    elif intent == "luar_konteks":
        hasil = {"intent": "luar_konteks"}
    else:
        return None
    _simpan(kunci, hasil)
    return hasil


# ---------------------------------------------------------------- jawaban
def _teks_rekomendasi(h):
    v = h["preferensi"]["vitamin"]
    baris = [f"Buah tinggi vitamin {v}" + (f" sampai {PG.rp(h['preferensi']['harga_max'])}/kg:" if h["preferensi"]["harga_max"] else ":")]
    baris += [f"{x['peringkat']}. {x['nama_buah']} — {x['vitamin_dipilih']['persen_akg']:g}% acuan harian per 100 g, "
              f"sekitar {PG.rp(x['harga_referensi_dataset'])}/kg" for x in h["rekomendasi"]]
    return "\n".join(baris)


def _teks_alternatif(nama, h):
    baris = [f"Alternatif {nama} yang lebih murah:"]
    baris += [f"• {x['nama_buah']} — kemiripan gizi {x['kemiripan']:.2f}, sekitar {PG.rp(x['harga_referensi_dataset'])}/kg "
              f"(hemat {PG.rp(x['hemat_per_kg'])})" for x in h["alternatif"]]
    return "\n".join(baris)


def jawab(art, pesan):
    """Respons chat: {status, intent, balasan, sumber_pemahaman, sumber_penjelasan, data}."""
    if not isinstance(pesan, str) or not pesan.strip():
        return {"status": "error", "intent": None, "balasan": "Pesan tidak boleh kosong.", "data": None}
    if len(pesan) > MAKS_PESAN:
        return {"status": "error", "intent": None, "balasan": f"Pesan terlalu panjang (maks {MAKS_PESAN} karakter).", "data": None}

    katalog = art["profil"]["nama_buah"].tolist()
    niat, sumber = pahami(pesan, katalog), "aturan"
    if niat["intent"] == "tidak_paham":
        dari_gemini = pahami_gemini(pesan, katalog)
        if dari_gemini:
            niat, sumber = dari_gemini, "gemini"
    out = {"status": "ok", "intent": niat["intent"], "sumber_pemahaman": sumber, "sumber_penjelasan": None, "data": None}

    if niat["intent"] == "kesehatan":
        return {**out, "balasan": TOLAK_KESEHATAN}
    if niat["intent"] == "luar_konteks":
        return {**out, "balasan": TOLAK_LUAR}
    if niat["intent"] in ("sapa", "bantuan"):
        return {**out, "balasan": ("Halo! Selamat datang di Griya Buah.\n" if niat["intent"] == "sapa" else "") + BANTUAN}
    if niat["intent"] == "tanya_vitamin":
        hint = f" dengan budget {PG.rp(niat['harga_max'])}/kg" if niat.get("harga_max") else ""
        return {**out, "balasan": f"Mau cari buah tinggi vitamin apa{hint}? Pilihan: {', '.join(RB.VIT)}."}
    if niat["intent"] == "tidak_paham":
        return {**out, "balasan": "Maaf, saya belum paham maksudnya.\n" + BANTUAN}

    if niat["intent"] == "alternatif":
        h = RB.alternatif(art, niat["nama_buah"], top=3)
        teks = _teks_alternatif(niat["nama_buah"], h) if h["status"] == "ok" else h["pesan"]
        return {**out, "status": h["status"], "balasan": teks, "data": h}

    h = RB.rekomendasi(art, niat["vitamin"], niat.get("harga_max"), niat.get("top") or 3)
    if h["status"] != "ok":
        return {**out, "status": h["status"], "balasan": h["pesan"], "data": h}
    teks = _teks_rekomendasi(h)
    kunci = ("jelas", PG.bangun_prompt(h))     # data sama -> prompt sama -> pakai jawaban tersimpan
    p, dari_cache = _cache.get(kunci), True
    if p is None:
        dari_cache, mentah = False, {}

        def _catat(prompt, key, model):
            mentah["teks"] = panggil_gemini(prompt, key, model)
            return mentah["teks"]
        p = PG.jelaskan(h, pemanggil=_catat)
        if p["sumber"] == "gemini":
            _simpan(kunci, p)
        else:   # catatan di terminal uvicorn untuk tahu penyebab fallback
            print("[gemini] " + (f"ditolak validasi: {mentah['teks'][:300]!r}" if mentah.get("teks")
                                 else "tidak tersedia (tidak ada key / timeout / kuota / masa istirahat)"))
    if p["sumber"] == "gemini":       # template tidak ditambahkan: isinya sama dengan daftar di atas
        teks += "\n\n" + p["teks"]
    return {**out, "balasan": teks, "sumber_penjelasan": p["sumber"], "dari_cache": dari_cache, "data": h}
