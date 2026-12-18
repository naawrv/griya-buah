"""
penjelasan_gemini.py (v3) -- fitur generatif tambahan: penjelasan rekomendasi memakai Gemini (fallback template).

Gemini HANYA memparafrase fakta dari hasil rekomendasi (bukan memilih buah). Keluaran Gemini DIVALIDASI terhadap data hasil:
tidak boleh memuat klaim kesehatan/penyakit, nama buah di luar hasil, atau angka yang tidak ada di data. Jika API gagal /
kuota habis / tidak ada API key / keluaran tidak lolos validasi, otomatis memakai penjelasan berbasis template.
API key dibaca dari environment variable GEMINI_API_KEY (JANGAN ditulis di kode atau dokumen).
"""
import json
import os
import re

KATA_TERLARANG = ("menyembuhkan", "mengobati", "obat", "terapi", "sembuh", "menjamin", "mencegah", "penyakit", "diabetes",
                  "kanker", "hipertensi", "darah tinggi", "jantung", "asam urat", "anemia", "kolesterol", "khasiat", "menyehatkan")
CONTOH = "Contoh format keluaran:\nJambu Biji: Vitamin C-nya tinggi (sekitar 253% acuan harian per 100 g)."


def rp(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def bangun_prompt(hasil):
    """Prompt terstruktur (peran + aturan + few-shot + data JSON)."""
    data = [{"nama_buah": it["nama_buah"], "vitamin": it["vitamin_dipilih"]["vitamin"], "nilai_vitamin": it["vitamin_dipilih"]["nilai"],
             "persen_akg": it["vitamin_dipilih"]["persen_akg"], "harga_perkiraan_per_kg": it["harga_referensi_dataset"]}
            for it in hasil["rekomendasi"]]
    return "\n".join([
        "Peran: kamu asisten toko buah yang ramah. Tulis penjelasan singkat (maksimal 2 kalimat per buah, Bahasa Indonesia santun) "
        "mengapa tiap buah di bawah ini direkomendasikan untuk pelanggan yang mencari vitamin tertentu.",
        "Aturan:",
        "- Hanya gunakan fakta pada DATA; jangan menambah fakta, angka, atau klaim baru.",
        "- Jangan menyebut penyakit, pengobatan, penyembuhan, atau manfaat kesehatan tertentu.",
        "- Jika menyebut harga, sebut sebagai harga perkiraan per kg; jangan mengarang harga.",
        "- Format: satu baris per buah dengan pola '<Nama buah>: <penjelasan>'. Tanpa tanda bintang atau markdown.",
        CONTOH,
        f"VITAMIN YANG DICARI PELANGGAN: {(hasil.get('preferensi') or {}).get('vitamin')}",
        "DATA: " + json.dumps(data, ensure_ascii=False),
    ])


def penjelasan_template(hasil):
    """Fallback tanpa LLM: gabungan 'alasan' dan harga referensi."""
    if not hasil.get("rekomendasi"):
        return hasil.get("pesan", "")
    return "\n".join(f"{it['nama_buah']}: {'; '.join(it['alasan'])}; harga perkiraan sekitar "
                     f"{rp(it['harga_referensi_dataset'])} per kg." for it in hasil["rekomendasi"])


def _angka_dalam(teks):
    out = []
    for m in re.findall(r"\d[\d.,]*", teks):
        s = m.rstrip(".,")
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", s) or re.fullmatch(r"\d{1,3}(,\d{3})+", s):
            s = s.replace(".", "").replace(",", "")
        s = s.replace(",", ".")
        try:
            out.append(float(s))
        except ValueError:
            pass
    return out


def _angka_diizinkan(hasil):
    ok = {100.0}                                                   # "per 100 g"
    for it in hasil["rekomendasi"]:
        v = it["vitamin_dipilih"]
        ok |= {float(v["persen_akg"]), float(round(v["persen_akg"])), float(v["nilai"]), float(round(v["nilai"], 1)),
               float(round(v["nilai"])), float(it["harga_referensi_dataset"]), it["harga_referensi_dataset"] / 1000}
        ok |= {float(d) for d in re.findall(r"\d", v["vitamin"])}  # B6 -> 6, B9 -> 9
    return ok


def aman(teks, hasil=None):
    """Validasi keluaran LLM. Tolak: kosong, klaim kesehatan, baris tanpa nama buah yang ada di hasil, angka yang tidak ada di data."""
    t = (teks or "").strip()
    if not t or any(k in t.lower() for k in KATA_TERLARANG):
        return False
    if hasil is None:
        return True
    nama = {it["nama_buah"].lower() for it in hasil["rekomendasi"]}
    for baris in filter(None, (b.strip() for b in t.splitlines())):
        m = re.match(r"^([^:]{1,60}):", baris)
        if not m or m.group(1).strip().lower() not in nama:
            return False
    izin = _angka_diizinkan(hasil)
    return all(any(abs(x - a) <= max(0.51, 0.001 * a) for a in izin) for x in _angka_dalam(t))


def _panggil_gemini(prompt, api_key, model="gemini-3.5-flash-lite"):
    """Panggil Gemini. Mengembalikan None jika gagal (jaringan, kuota, key salah, SDK tidak ada).
    CATATAN: butuh API key + internet dan HARUS diuji sendiri; nama model bisa berubah."""
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        return client.models.generate_content(model=model, contents=prompt).text
    except Exception as e:
        print("[GEMINI] panggilan gagal:", repr(e))
        return None


def jelaskan(hasil, api_key=None, model="gemini-3.5-flash-lite", pemanggil=_panggil_gemini):
    """Kembalikan {'sumber': 'gemini'|'template', 'teks': ...}. Tidak pernah melempar error ke pengguna."""
    if not hasil.get("rekomendasi"):
        return {"sumber": "template", "teks": hasil.get("pesan", "")}
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if key:
        try:
            teks = pemanggil(bangun_prompt(hasil), key, model)
        except Exception:
            teks = None
        if aman(teks, hasil):
            return {"sumber": "gemini", "teks": teks.strip()}
        print("[GEMINI] ditolak validasi:\n", teks)  
    return {"sumber": "template", "teks": penjelasan_template(hasil)}
