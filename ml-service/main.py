"""ML service (FastAPI) — REST API untuk website Griya Buah.

Logika rekomendasi, alternatif, model Decision Tree, Gemini, dan chatbot berasal dari kode tim AI
(rekomendasi_buah.py, penjelasan_gemini.py, chat.py, folder model/), dipanggil lewat ai.py.
File ini menambahkan data katalog, filter preferensi, harga toko, dan format respons yang dipakai website.

Jalankan:  uvicorn main:app --reload --port 8000      Dokumentasi: http://127.0.0.1:8000/docs
Back-end Express meneruskan /api/v1/... ke layanan ini.
"""
import json
import os

from dotenv import load_dotenv

load_dotenv()

import math  # noqa: E402

from fastapi import FastAPI, HTTPException, Query  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

import ai  # noqa: E402
import data  # noqa: E402
import rekomendasi_buah as RB  # noqa: E402

app = FastAPI(title="Griya Buah — ML Service")
rp = lambda n: f"Rp{int(round(n, -2)):,}".replace(",", ".")


@app.exception_handler(HTTPException)
async def http_error(_, e: HTTPException):
    return JSONResponse(status_code=e.status_code, content={"status": "error", "pesan": e.detail})


@app.exception_handler(FileNotFoundError)
async def no_data(_, e: FileNotFoundError):
    return JSONResponse(status_code=503, content={"status": "error", "pesan": str(e)})


@app.exception_handler(RB.ArtefakError)
async def model_rusak(_, e: RB.ArtefakError):
    return JSONResponse(status_code=503, content={"status": "error", "pesan": f"Model tim AI tidak dapat dimuat: {e}"})


class Rekomendasi(BaseModel):
    vitamin: str
    harga_maks: float = Field(gt=0)
    jumlah: int = Field(5, ge=1, le=10)
    # Preferensi tambahan (opsional) — menyaring buah sebelum dikirim ke model
    rasa: list[str] = []
    kebutuhan: list[str] = []
    musim: str | None = None
    kematangan: str | None = None


class ProfilGizi(BaseModel):
    vit_c_mg: float = 0
    vit_a_mcg: float = 0
    vit_k_mcg: float = 0
    vit_e_mg: float = 0
    vit_b6_mg: float = 0
    folate_mcg: float = 0


class Chat(BaseModel):
    pesan: str = Field(min_length=1, max_length=500)


# ------------------------------------------------------------------ data umum
@app.get("/api/v1/health")
def health():
    h = data.harga_toko()
    return {"status": "ok", "jumlah_buah": len(data.table()), "model": ai.info(),
            "gemini": "aktif" if os.getenv("GEMINI_API_KEY") else "nonaktif (penjelasan memakai template)",
            "harga_toko": {"produk": len(h), "buah_dengan_harga_toko": int(data.table()["harga_toko"].sum()),
                           "produk_tidak_ada_di_dataset": h[h["fruit_id"].isna()]["produk"].tolist()}}


@app.get("/api/v1/options")
def options():
    return {"status": "success", "data": data.options()}


@app.get("/api/v1/fruits")
def fruits(q: str = "", rasa: str = "", urut: str = "nama", halaman: int = 1, per_halaman: int = 12):
    t = data.table()
    if q:
        t = t[t["nama_buah"].str.contains(q, case=False, regex=False)]
    if rasa:
        t = t[t["taste_profile"] == rasa]
    kolom, naik = {"harga": ("harga_per_kg_idr", True), "kalori": ("calories", True),
                   "vitamin_c": ("vit_c_mg", False), "serat": ("fiber_g_per_100g", False)}.get(urut, ("nama_buah", True))
    t = t.sort_values(kolom, ascending=naik)
    awal = (max(halaman, 1) - 1) * per_halaman
    return {"status": "success" if len(t) else "empty",
            "data": [data.to_dict(i, r) for i, r in t.iloc[awal:awal + per_halaman].iterrows()],
            "meta": {"total": len(t), "halaman": halaman, "jumlah_halaman": max(1, math.ceil(len(t) / per_halaman))}}


@app.get("/api/v1/insight")
def insight():
    """Temuan tim Data Science dari notebook (data/insight_ds.json). Kosong bila belum diekspor."""
    berkas = data.DATA_PATH.parent / "insight_ds.json"
    if not berkas.exists():
        return {"status": "empty", "data": [], "pesan": "Temuan tim Data Science belum tersedia."}
    isi = json.loads(berkas.read_text(encoding="utf-8"))
    temuan = [t for t in isi.get("temuan", []) if t.get("judul") and t.get("isi")][:6]
    return {"status": "success" if temuan else "empty", "data": temuan, "diperbarui": isi.get("diperbarui")}


@app.get("/api/v1/highlights")
def highlights():
    t = data.table()
    out = []
    for judul, kolom, naik, fmt in [("Vitamin C tertinggi", "akg_C", False, lambda v: f"{v:.0f}% AKG"),
                                    ("Termurah per kg", "harga_per_kg_idr", True, rp),
                                    ("Kalori terendah", "calories", True, lambda v: f"{v:.0f} kkal"),
                                    ("Serat tertinggi", "fiber_g_per_100g", False, lambda v: f"{v:.1f} g".replace(".", ","))]:
        top = t.sort_values(kolom, ascending=naik).head(3)
        out.append({"kategori": judul, "nama": top["nama_buah"].iloc[0], "nilai": fmt(top[kolom].iloc[0]),
                    "susul": list(top["nama_buah"].iloc[1:])})
    return {"status": "success", "data": out}


# ------------------------------------------------------------------ fitur utama 1
def saran_filter(p: Rekomendasi) -> list[dict]:
    """Bila pilihan terlalu sempit: berapa buah yang cocok jika SATU pilihan dihapus."""
    calon = ([("rasa", r, data.RASA[r]) for r in p.rasa] + [("kebutuhan", k, data.KEBUTUHAN[k][0]) for k in p.kebutuhan]
             + ([("musim", p.musim, data.MUSIM[p.musim])] if p.musim else [])
             + ([("kematangan", p.kematangan, data.KEMATANGAN[p.kematangan])] if p.kematangan else []))
    out = []
    for jenis, nilai, label in calon:
        rasa = [r for r in p.rasa if not (jenis == "rasa" and r == nilai)]
        kebutuhan = [k for k in p.kebutuhan if not (jenis == "kebutuhan" and k == nilai)]
        musim = None if jenis == "musim" else p.musim
        kematangan = None if jenis == "kematangan" else p.kematangan
        jumlah = len(data.saring(data.table(kematangan), rasa, kebutuhan, musim))
        if jumlah:
            out.append({"jenis": jenis, "id": nilai, "label": label, "jumlah": jumlah})
    return sorted(out, key=lambda s: -s["jumlah"])


def pesan_kosong(p: Rekomendasi, pilihan: list[str], ada_saran: bool) -> str:
    pesan = f"Tidak ada buah yang memenuhi semua pilihan ({', '.join(pilihan)})."
    if p.rasa:  # rasa yang buahnya sedikit, sebutkan namanya supaya alasannya jelas
        buah_rasa = data.saring(data.table(p.kematangan), p.rasa)
        if 0 < len(buah_rasa) <= 3:
            rasa = " / ".join(data.RASA[r].lower() for r in p.rasa)
            pesan += f" Buah dengan rasa {rasa} hanya {', '.join(buah_rasa['nama_buah'])}."
    return pesan + (" Coba hapus salah satu pilihan di bawah ini." if ada_saran else " Coba kurangi pilihan rasa dan kebutuhan.")



@app.post("/api/v1/rekomendasi")
def rekomendasi(p: Rekomendasi):
    if p.vitamin not in data.VITAMIN:
        raise HTTPException(422, f"Vitamin harus salah satu dari: {', '.join(data.VITAMIN)}.")
    salah = ([f"rasa '{r}'" for r in p.rasa if r not in data.RASA] + [f"kebutuhan '{k}'" for k in p.kebutuhan if k not in data.KEBUTUHAN]
             + ([f"musim '{p.musim}'"] if p.musim and p.musim not in data.MUSIM else [])
             + ([f"kematangan '{p.kematangan}'"] if p.kematangan and p.kematangan not in data.KEMATANGAN else []))
    if salah:
        raise HTTPException(422, f"Pilihan tidak dikenal: {', '.join(salah)}.")
    t = data.saring(data.table(p.kematangan), p.rasa, p.kebutuhan, p.musim)
    kecil = lambda s: s[0].lower() + s[1:]  # "Tinggi vitamin C" -> "tinggi vitamin C"
    pilihan = [kecil(s) for s in [data.RASA[r] for r in p.rasa] + [data.KEBUTUHAN[k][0] for k in p.kebutuhan]
               + ([data.MUSIM[p.musim]] if p.musim else []) + ([data.KEMATANGAN[p.kematangan]] if p.kematangan else [])]
    if t.empty:
        saran = saran_filter(p)
        return {"status": "empty", "data": [], "saran": [], "saran_filter": saran, "pesan": pesan_kosong(p, pilihan, bool(saran))}
    h = ai.rekomendasi(t, p.vitamin, p.harga_maks, p.jumlah)
    if h["status"] == "error":
        raise HTTPException(422, h["pesan"])
    if h["status"] == "kosong":
        pesan = h["pesan"]
        if pilihan:
            pesan = f"Dengan pilihanmu ({', '.join(pilihan)}): " + pesan[0].lower() + pesan[1:]
        saran = [{"vitamin": v, "jumlah": n} for v, n in h.get("saran_vitamin", {}).items()]
        return {"status": "empty", "data": [], "saran": saran, "pesan": pesan}
    isi = [{**data.to_dict(x["fruit_id"], t.loc[x["fruit_id"]]), "persen_akg": x["vitamin_dipilih"]["persen_akg"],
            "kadar": x["vitamin_dipilih"]["nilai"], "satuan": RB.VIT_SATUAN[p.vitamin], "alasan": x["alasan"]}
           for x in h["rekomendasi"]]
    penjelasan = ai.jelaskan(h)
    # Penjelasan tim AI berformat satu baris per buah ("Nama: isi") -> dipecah ke tiap kartu buah
    per_buah = {}
    for baris in penjelasan["teks"].splitlines():
        if ":" in baris:
            nama, teks = baris.split(":", 1)
            per_buah[nama.strip().lower()] = teks.strip()
    for d, x in zip(isi, h["rekomendasi"]):
        teks = per_buah.get(d["nama"].lower()) or "; ".join(x["alasan"])
        teks = teks.replace("harga perkiraan sekitar", "harga sekitar").replace("harga perkiraan", "harga")  # tanpa label sumber harga
        d["penjelasan"] = teks[:1].upper() + teks[1:]
        # Probabilitas vitamin dominan dari model Decision Tree (profil sesuai kematangan yang dipilih)
        d["prediksi"] = ai.prediksi_baris({**t.loc[d["id"]].to_dict(), "kematangan": p.kematangan or "matang"})
    return {"status": "success", "pesan": f"{len(isi)} buah sesuai pilihanmu.", "data": isi,
            "penjelasan": penjelasan["teks"], "sumber_penjelasan": penjelasan["sumber"], "catatan": h.get("catatan", [])}


# ------------------------------------------------------------------ fitur utama 2
@app.get("/api/v1/alternatif")
def alternatif(buah: str = Query(..., description="fruit_id, mis. F009"), jumlah: int = Query(5, ge=1, le=10)):
    t = data.table()
    if buah not in t.index:
        raise HTTPException(404, "Buah tidak ditemukan.")
    asal = data.to_dict(buah, t.loc[buah])
    h = ai.alternatif(asal["nama"], jumlah)
    if h["status"] == "error":
        raise HTTPException(422, h["pesan"])
    if h["status"] == "kosong":
        return {"status": "empty", "asal": asal, "data": [],
                "pesan": f"Belum ada buah dengan gizi mirip yang lebih murah dari {asal['nama']}. {h['pesan']}"}
    ke_id = {r["nama_buah"]: i for i, r in t.iterrows()}
    isi = [{**data.to_dict(ke_id[x["nama_buah"]], t.loc[ke_id[x["nama_buah"]]]), "kemiripan": round(x["kemiripan"] * 100),
            "lebih_murah_persen": round(x["hemat_per_kg"] / asal["harga_per_kg"] * 100), "hemat_per_kg": x["hemat_per_kg"]}
           for x in h["alternatif"]]
    for d in isi:  # penjelasan per buah alternatif
        d["penjelasan"] = (f"{d['nama']} punya profil gizi {d['kemiripan']}% mirip {asal['nama']} dan {d['lebih_murah_persen']}% "
                           f"lebih murah ({rp(d['harga_per_kg'])}/kg vs {rp(asal['harga_per_kg'])}/kg, hemat {rp(d['hemat_per_kg'])} per kg).")
    penjelasan = isi[0]["penjelasan"]
    return {"status": "success", "asal": asal, "data": isi, "pesan": f"{len(isi)} alternatif lebih murah ditemukan.",
            "penjelasan": penjelasan, "sumber_penjelasan": "template", "catatan": h.get("catatan", [])}


# ------------------------------------------------------------------ fitur pendukung
@app.post("/api/v1/vitamin-dominan")
def vitamin_dominan(p: ProfilGizi):
    """Vitamin dominan dihitung dengan aturan %AKG (fungsi tim AI) dari kandungan vitamin yang dikirim."""
    h = ai.vitamin_dominan_aturan(p.model_dump())
    if h["status"] == "error":
        raise HTTPException(422, h["pesan"])
    return {"status": "success", "data": {"vitamin": h["vitamin_dominan"], "metode": "Aturan %AKG", "persen_akg": h["persen_akg"]}}


@app.get("/api/v1/prediksi-vitamin")
def prediksi_vitamin(buah: str = Query(..., description="fruit_id, mis. F009")):
    """Prediksi vitamin dominan oleh model Decision Tree tim AI, dibandingkan dengan aturan %AKG."""
    h = ai.prediksi_vitamin(buah)
    if h["status"] == "error":
        raise HTTPException(404 if "tidak ditemukan" in h["pesan"] else 422, h["pesan"])
    v = h["vitamin_prediksi"]
    return {"status": "success", "data": {"vitamin": v, "keyakinan": round(h["probabilitas"][v] * 100), "metode": "Decision Tree",
                                          "aturan": data.table().loc[buah, "vitamin_dominan"] if buah in data.table().index else None,
                                          "catatan": h.get("catatan", [])}}


@app.post("/api/v1/chat")
def chat(c: Chat):
    h = ai.chat(c.pesan)
    if h["status"] == "error":
        raise HTTPException(422, h["balasan"])
    return {"status": "success", "data": {"jawaban": h["balasan"], "intent": h.get("intent"),
                                          "sumber_penjelasan": h.get("sumber_penjelasan")}}
