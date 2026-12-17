"""
rekomendasi_buah.py (v3) -- rekomendasi buah berdasarkan VITAMIN yang dipilih + batas HARGA per kg.

Satu sumber logika: dipakai oleh notebook DAN REST API (FastAPI/Flask).

    import rekomendasi_buah as RB
    art = RB.muat_artefak("model")                                   # sekali saat server start
    hasil = RB.rekomendasi(art, vitamin="C", harga_max=40000, top=5)

CARA KERJA (aturan transparan, bukan ML): buah diurutkan berdasarkan %AKG vitamin yang dipilih (per 100 g),
hanya buah yang mencapai AMBANG_SUMBER_PCT yang ditampilkan, lalu harga referensi termurah.
Model ML (pengklasifikasi vitamin dominan) dilatih dan dibandingkan terhadap aturan; dilayani terpisah dari rekomendasi.

CATATAN DATA: dataset = data dummy (sintetis). Harga adalah HARGA REFERENSI DATASET, BUKAN harga toko.
"""
import hashlib
import importlib.metadata as _md
import json
import os
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

__version__ = "3.0"

CATATAN_DATA = ("Kandungan gizi per 100 g dan harga per kg adalah perkiraan. "
                "Harga dapat berbeda di toko.")
SUMBER_HARGA = "dataset_dummy"
VIT = ["C", "A", "K", "E", "B6", "B9"]
VIT_COL = {"C": "vit_c_mg", "A": "vit_a_mcg", "K": "vit_k_mcg", "E": "vit_e_mg", "B6": "vit_b6_mg", "B9": "folate_mcg"}
VIT_SATUAN = {"C": "mg", "A": "mcg", "K": "mcg", "E": "mg", "B6": "mg", "B9": "mcg"}
# Acuan harian yang paling cocok dengan kolom `vitamin_dominan` di dataset (argmax %AKG cocok di 99,2% baris).
AKG_REF = {"C": 90.0, "A": 650.0, "K": 65.0, "E": 15.0, "B6": 1.3, "B9": 400.0}
AKG_SUMBER = ("Acuan dipilih agar cocok dengan kolom vitamin_dominan dataset; nilainya tampak mengikuti AKG orang dewasa "
              "tetapi BELUM diverifikasi ke Permenkes 28/2019 / TKPI dan kelompok usianya belum ditentukan tim.")
# Ambang minimal agar sebuah buah layak ditampilkan untuk vitamin yang dipilih (per 100 g).
AMBANG_SUMBER_PCT = 10.0
ASUMSI_AMBANG = "Buah ditampilkan bila vitamin pilihan minimal 10% acuan harian per 100 g."


class ArtefakError(RuntimeError):
    """Artefak model rusak / tidak konsisten."""


# ---------------------------------------------------------------- fitur & aturan (satu sumber)
FE_AKG = ["akg_" + v for v in VIT]
FE_SHARE = ["share_" + v for v in VIT]
FE_KOLOM = {"mentah": [], "akg": FE_AKG, "akg+share": FE_AKG + FE_SHARE}


def tambah_fe(df, fe="mentah"):
    """Feature engineering (satu sumber untuk training dan serving).
    'akg'       : + %AKG tiap vitamin (kolom vitamin / acuan harian x 100)
    'akg+share' : + porsi tiap vitamin terhadap total %AKG (menyandikan aturan dominan; hasilnya mendekati aturan)"""
    if fe not in FE_KOLOM:
        raise ValueError(f"fe harus salah satu dari {list(FE_KOLOM)}")
    d = df.copy()
    if fe == "mentah":
        return d
    akg = persen_akg(d)
    for v in VIT:
        d["akg_" + v] = akg[v].values
    if fe == "akg+share":
        tot = akg.sum(axis=1).replace(0, np.nan)
        for v in VIT:
            d["share_" + v] = (akg[v] / tot).fillna(0.0).values
    return d


def matriks_fitur(df, kolom, num, fe="mentah"):
    """DataFrame (kolom num [+ fitur hasil FE] + rasa + kematangan) -> matriks fitur dengan kolom yang sama seperti saat training."""
    d = tambah_fe(df, fe)
    if "kematangan" not in d.columns:
        d["kematangan"] = "matang"
    return (pd.get_dummies(d[list(num) + FE_KOLOM[fe] + ["rasa", "kematangan"]], columns=["rasa", "kematangan"])
            .reindex(columns=list(kolom), fill_value=0).astype(float))


def persen_akg(df):
    """%AKG tiap vitamin per 100 g -> DataFrame kolom C, A, K, E, B6, B9."""
    return pd.DataFrame({v: df[VIT_COL[v]] / AKG_REF[v] * 100 for v in VIT})


def vitamin_dominan_dari_gizi(fitur: dict):
    """Vitamin dominan DIHITUNG langsung (argmax %AKG) dari kandungan vitamin. Deterministik, tanpa ML."""
    try:
        akg = {v: float(fitur[VIT_COL[v]]) / AKG_REF[v] * 100 for v in VIT}
    except (KeyError, TypeError, ValueError):
        return {"status": "error", "pesan": f"Isi semua kolom vitamin dengan angka: {', '.join(VIT_COL.values())}."}
    v = max(akg, key=akg.get)
    return {"status": "ok", "vitamin_dominan": v, "persen_akg": {k: round(x, 1) for k, x in akg.items()},
            "catatan": [AKG_SUMBER]}


# ---------------------------------------------------------------- artefak
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def versi_library():
    return {p: _md.version(p) for p in ("scikit-learn", "pandas", "numpy", "joblib")}


def muat_artefak(folder="model", verifikasi=True):
    """Muat model + profil buah. Memeriksa sha256 dan versi library."""
    with open(os.path.join(folder, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    pkl, csv = os.path.join(folder, "model_buah.pkl"), os.path.join(folder, "profil_buah.csv")
    if verifikasi:
        for nama, path in (("model_buah.pkl", pkl), ("profil_buah.csv", csv)):
            if _sha256(path) != meta.get("sha256", {}).get(nama):
                raise ArtefakError(f"Checksum {nama} tidak cocok dengan meta.json (file berubah/rusak).")
    for pkg, ver in meta.get("versions", {}).items():
        sekarang = versi_library().get(pkg)
        if sekarang != ver:
            warnings.warn(f"Versi {pkg} saat serving ({sekarang}) != saat training ({ver}).")
    bundle = joblib.load(pkl)
    profil = pd.read_csv(csv)
    akg = persen_akg(profil)
    for v in VIT:
        profil["akg_" + v] = akg[v]
    Z = bundle["scaler"].transform(np.log1p(profil[bundle["fitur_sim"]]))
    return {"bundle": bundle, "profil": profil, "meta": meta, "SIM": cosine_similarity(Z)}


# ---------------------------------------------------------------- inferensi
def _bersih(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    return x.item() if hasattr(x, "item") else x


def _tolak(pesan, kunci="rekomendasi"):
    return {"status": "error", "pesan": pesan, kunci: []}


def _angka_valid(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)


def _saran(p, ambang, harga_max, kecuali):
    """Vitamin lain yang punya hasil pada ambang (dan batas harga) yang sama -> {vitamin: jumlah buah}."""
    out = {}
    for v in VIT:
        if v == kecuali:
            continue
        m = p[f"akg_{v}"] >= ambang
        if harga_max is not None:
            m &= p["harga_per_kg"] <= harga_max
        if int(m.sum()):
            out[v] = int(m.sum())
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def _rp(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


def _teks_saran(saran):
    return "" if not saran else " Vitamin lain yang punya hasil: " + ", ".join(f"{v} ({n} buah)" for v, n in list(saran.items())[:4]) + "."


def rekomendasi(art, vitamin, harga_max=None, top=5, ambang_pct=None):
    """Respons siap di-JSON-kan. status: 'ok' | 'kosong' | 'error' (pesan Bahasa Indonesia di 'pesan').
    Buah = yang %AKG vitamin pilihan >= ambang, diurut dari %AKG tertinggi lalu harga referensi termurah."""
    p = art["profil"]
    if vitamin not in VIT:
        return _tolak(f"Vitamin '{vitamin}' tidak dikenal. Pilihan: {', '.join(VIT)}.")
    if harga_max is not None and not (_angka_valid(harga_max) and harga_max > 0):
        return _tolak("Batas harga harus berupa angka lebih besar dari 0.")
    if not isinstance(top, int) or isinstance(top, bool) or not 1 <= top <= 20:
        return _tolak("Jumlah rekomendasi (top) harus bilangan bulat antara 1 sampai 20.")
    if ambang_pct is None:
        ambang_pct = AMBANG_SUMBER_PCT
    if not (_angka_valid(ambang_pct) and 0 <= ambang_pct <= 1000):
        return _tolak("Ambang %AKG harus berupa angka antara 0 sampai 1000.")

    out = {"preferensi": {"vitamin": vitamin, "harga_max": harga_max, "ambang_pct": ambang_pct},
           "catatan": [CATATAN_DATA, ASUMSI_AMBANG]}
    r = p[p[f"akg_{vitamin}"] >= ambang_pct]
    if r.empty:
        s = _saran(p, ambang_pct, harga_max, vitamin)
        return {**out, "status": "kosong", "rekomendasi": [], "saran_vitamin": s,
                "pesan": f"Tidak ada buah dengan vitamin {vitamin} minimal {ambang_pct:g}% AKG di katalog." + _teks_saran(s)}
    if harga_max is not None:
        r = r[r["harga_per_kg"] <= harga_max]
        if r.empty:
            s = _saran(p, ambang_pct, harga_max, vitamin)
            termurah = p[p[f"akg_{vitamin}"] >= ambang_pct].sort_values("harga_per_kg").iloc[0]
            return {**out, "status": "kosong", "rekomendasi": [], "saran_vitamin": s,
                    "pesan": f"Tidak ada buah vitamin {vitamin} (minimal {ambang_pct:g}% AKG) pada batas harga tersebut. "
                             f"Harga referensi termurah untuk vitamin ini: {_rp(termurah['harga_per_kg'])} ({termurah['nama_buah']}). "
                             f"Naikkan batas harga." + _teks_saran(s)}
    r = r.sort_values([f"akg_{vitamin}", "harga_per_kg"], ascending=[False, True]).head(top)
    items = []
    for i, (_, x) in enumerate(r.iterrows(), start=1):
        nilai, pct = float(x[VIT_COL[vitamin]]), float(x[f"akg_{vitamin}"])
        alasan = [f"vitamin {vitamin}-nya sekitar {nilai:.1f} {VIT_SATUAN[vitamin]} per 100 g ({pct:.0f}% acuan harian)"]
        if x["vitamin_dominan"] != vitamin:
            alasan.append(f"vitamin dominan buah ini sebenarnya {x['vitamin_dominan']}")
        items.append({"peringkat": i, "fruit_id": x["fruit_id"], "nama_buah": x["nama_buah"],
                      "vitamin_dipilih": {"vitamin": vitamin, "nilai": round(nilai, 2), "satuan": f"{VIT_SATUAN[vitamin]} per 100 g",
                                          "persen_akg": round(pct, 1)},
                      "vitamin_dominan": x["vitamin_dominan"],
                      "harga_referensi_dataset": int(_bersih(x["harga_per_kg"])), "sumber_harga": SUMBER_HARGA,
                      "alasan": alasan})
    return {**out, "status": "ok", "pesan": "Rekomendasi berhasil dibuat.", "rekomendasi": items}


def alternatif(art, nama_buah, top=5, min_hemat_pct=0.05, min_kemiripan=0.3):
    """Buah lain yang mirip secara gizi (cosine >= min_kemiripan) dan lebih murah minimal min_hemat_pct (harga referensi dataset)."""
    p = art["profil"]
    idx = p.index[p["nama_buah"].str.lower() == str(nama_buah).strip().lower()]
    if len(idx) == 0:
        return _tolak(f"Buah '{nama_buah}' tidak ada di katalog.", "alternatif")
    if not isinstance(top, int) or isinstance(top, bool) or not 1 <= top <= 20:
        return _tolak("Jumlah alternatif (top) harus bilangan bulat antara 1 sampai 20.", "alternatif")
    if not (_angka_valid(min_hemat_pct) and 0 <= min_hemat_pct < 1) or not (_angka_valid(min_kemiripan) and -1 <= min_kemiripan <= 1):
        return _tolak("Syarat hemat (0-1) atau kemiripan (-1 sampai 1) tidak valid.", "alternatif")
    i = idx[0]
    r = p.assign(kemiripan=art["SIM"][i]).drop(index=i)
    r = r[(r["harga_per_kg"] <= p.loc[i, "harga_per_kg"] * (1 - min_hemat_pct)) & (r["kemiripan"] >= min_kemiripan)]
    r = r.assign(hemat_per_kg=p.loc[i, "harga_per_kg"] - r["harga_per_kg"]).sort_values("kemiripan", ascending=False).head(top)
    catatan = [CATATAN_DATA, "Penghematan dihitung dari harga perkiraan per kg."]
    alt = [{"nama_buah": x["nama_buah"], "vitamin_dominan": x["vitamin_dominan"], "kemiripan": round(float(x["kemiripan"]), 3),
            "harga_referensi_dataset": int(_bersih(x["harga_per_kg"])), "hemat_per_kg": int(round(float(x["hemat_per_kg"]), 0))}
           for _, x in r.iterrows()]
    if not alt:
        return {"status": "kosong", "alternatif": [], "catatan": catatan,
                "pesan": f"Tidak ada alternatif yang cukup mirip (kemiripan >= {min_kemiripan:g}) dan lebih murah minimal {min_hemat_pct:.0%}."}
    return {"status": "ok", "pesan": "Alternatif ditemukan.", "alternatif": alt, "catatan": catatan}


def prediksi_vitamin(art, fitur: dict):
    """Perkiraan vitamin dominan oleh MODEL ML terlatih (fitur = profil gizi lengkap + %AKG hasil feature engineering).
    Pembanding deterministik: vitamin_dominan_dari_gizi() (aturan %AKG)."""
    b = art["bundle"]
    kurang = [c for c in list(b["num"]) + ["rasa"] if c not in fitur]
    if kurang:
        return {"status": "error", "pesan": f"Fitur belum lengkap: {', '.join(kurang)}."}
    try:
        df = pd.DataFrame([fitur])
        proba = b["model"].predict_proba(matriks_fitur(df, b["kolom"], b["num"], b.get("fe", "mentah")))[0]
    except Exception:
        return {"status": "error", "pesan": "Fitur tidak dapat diproses. Periksa tipe data (angka) dan nilai rasa."}
    k = list(b["model"].classes_)
    urut = np.argsort(-proba)
    m = art["meta"]
    return {"status": "ok", "vitamin_prediksi": k[int(urut[0])], "probabilitas": {k[i]: round(float(proba[i]), 3) for i in urut},
            "catatan": [f"Model {m.get('model_nama', 'ML')} (feature engineering: {b.get('fe', 'mentah')}). Pada uji per buah (nested CV) akurasi "
                        f"{m['akurasi_utama']:.0%} dan F1 macro {m.get('f1_macro_model', float('nan')):.2f}; baseline tebak vitamin C "
                        f"{m['akurasi_baseline']:.0%}; aturan %AKG {m['akurasi_aturan']:.0%}. Hasil model mendekati aturan karena fitur %AKG "
                        f"memuat rumus yang sama; untuk keputusan rekomendasi dipakai aturan %AKG. Bukan hasil uji laboratorium."]}
