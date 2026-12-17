"""Membaca dataset dan meringkasnya per buah untuk katalog, filter preferensi, dan harga toko.

Profil per buah = MEDIAN sampel buah matang, sama dengan cara tim AI membuat model/profil_buah.csv,
sehingga angka di katalog sama dengan angka di hasil rekomendasi. Acuan AKG diambil dari rekomendasi_buah.py (tim AI).

Harga: buah yang ada di data/harga_toko.xlsx memakai harga toko Griya Buah (per kg termurah);
buah lain memakai harga perkiraan dari dataset.
"""
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd

import rekomendasi_buah as RB  # modul tim AI: acuan AKG, kolom vitamin, satuan

DATA_PATH = Path(os.getenv("DATA_PATH") or Path(__file__).parent.parent / "data" / "dataset_buah_rekomendasi (1).csv")
HARGA_TOKO_PATH = Path(os.getenv("HARGA_TOKO_PATH") or DATA_PATH.parent / "harga_toko.xlsx")

# Vitamin -> (kolom dataset, satuan, acuan harian). Diambil dari modul tim AI agar selalu sama.
VITAMIN = {v: (RB.VIT_COL[v], RB.VIT_SATUAN[v], RB.AKG_REF[v]) for v in RB.VIT}
# Kolom profil gizi untuk kemiripan (cosine similarity)
GIZI = ["calories", "sugar_g", "fiber_g_per_100g", "water_percent", "vit_c_mg", "vit_a_mcg", "vit_k_mcg", "vit_e_mg",
        "vit_b6_mg", "folate_mcg", "potassium_mg", "magnesium_mg", "iron_mg", "calcium_mg"]
RASA = {"Sweet": "Manis", "Tart": "Asam manis", "Sour": "Asam", "Creamy": "Lembut / gurih", "Bitter": "Pahit", "Bland": "Hambar"}
RASA_AI = {"Sweet": "manis", "Tart": "asam manis", "Sour": "asam", "Creamy": "creamy", "Bitter": "pahit", "Bland": "tawar"}  # label rasa di model tim AI
MUSIM = {"All": "Sepanjang tahun", "Rainy": "Musim hujan", "Dry": "Musim kemarau", "Summer": "Musim panas",
         "Spring": "Musim semi", "Fall": "Musim gugur", "Winter": "Musim dingin"}
KEMATANGAN = {"mentah": "Mentah", "matang": "Matang", "lewat_matang": "Lewat matang"}
# Kebutuhan -> (label, kolom, arah). Batas "rendah/tinggi" = median 60 buah di dataset,
# kecuali indeks glikemik: rendah bila ≤ 55 (batas umum IG rendah).
KEBUTUHAN = {
    "rendah_kalori": ("Rendah kalori", "calories", "rendah"),
    "rendah_gula": ("Rendah gula", "sugar_g", "rendah"),
    "tinggi_serat": ("Tinggi serat", "fiber_g_per_100g", "tinggi"),
    "tinggi_vitamin_c": ("Tinggi vitamin C", "vit_c_mg", "tinggi"),
    "kadar_air_tinggi": ("Kadar air tinggi", "water_percent", "tinggi"),
    "ig_rendah": ("Indeks glikemik rendah", "glycemic_index", 55),
    "tahan_lama": ("Tahan lama", "shelf_life_days", "tinggi"),
    "kaya_kalium": ("Kaya kalium", "potassium_mg", "tinggi"),
}


@lru_cache(maxsize=1)
def load_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset belum ada. Letakkan file di {DATA_PATH}")
    return pd.read_csv(DATA_PATH).drop_duplicates()


@lru_cache(maxsize=1)
def harga_toko() -> pd.DataFrame:
    """Daftar harga toko (data/harga_toko.xlsx). Kolom: produk, buah, berat_kg, harga, fruit_id, per_kg."""
    kolom = ["produk", "buah", "berat_kg", "harga", "fruit_id", "per_kg"]
    if not HARGA_TOKO_PATH.exists():
        return pd.DataFrame(columns=kolom)
    h = pd.read_excel(HARGA_TOKO_PATH, sheet_name=0)
    h.columns = ["produk", "buah", "berat_kg", "harga"] + list(h.columns[4:])
    h = h.dropna(subset=["produk", "harga"])
    nama_ke_id = {n.lower(): i for i, n in load_data().groupby("fruit_id")["nama_buah"].first().items()}
    h["fruit_id"] = h["buah"].astype(str).str.strip().str.lower().map(nama_ke_id)  # kosong bila tidak ada di dataset
    h["berat_kg"] = pd.to_numeric(h["berat_kg"], errors="coerce")
    h["per_kg"] = h["harga"] / h["berat_kg"]  # kosong bila dijual per pack tanpa berat
    return h[kolom]


@lru_cache(maxsize=4)
def table(kematangan: str | None = "matang") -> pd.DataFrame:
    """Satu baris per buah (median sampel). Kolom akg_C, akg_A, ... = % AKG per 100 g.

    kematangan: "matang" (bawaan, sama dengan profil model tim AI) | "mentah" | "lewat_matang" | None = semua sampel.
    """
    modus = lambda s: s.mode().iloc[0]
    angka = GIZI + ["glycemic_index", "acidity_pH", "shelf_life_days", "avg_weight_g", "harga_per_kg_idr"]
    df = load_data()
    if kematangan:
        df = df[df["kematangan"] == kematangan]
    t = df.groupby("fruit_id").agg(
        **{c: (c, "median") for c in angka},
        **{c: (c, modus) for c in ["fruit_name", "nama_buah", "season", "taste_profile", "vitamin_dominan"]})
    t["harga_per_kg_idr"] = t["harga_per_kg_idr"].round(-2)
    for v, (kolom, _, akg) in VITAMIN.items():
        t[f"akg_{v}"] = t[kolom] / akg * 100
    # Ganti harga dataset dengan harga toko (per kg termurah) bila buahnya dijual di Griya Buah
    toko = harga_toko().dropna(subset=["fruit_id", "per_kg"]).groupby("fruit_id")["per_kg"].min()
    toko = toko[toko.index.isin(t.index)]
    t["harga_toko"] = t.index.isin(toko.index)
    t.loc[toko.index, "harga_per_kg_idr"] = toko
    # Kolom dengan nama yang dipakai modul tim AI (rekomendasi_buah.py)
    t["fruit_id"], t["harga_per_kg"], t["rasa"] = t.index, t["harga_per_kg_idr"], t["taste_profile"].map(RASA_AI)
    return t.sort_values("nama_buah")


def saring(t: pd.DataFrame, rasa=(), kebutuhan=(), musim=None) -> pd.DataFrame:
    """Saring buah berdasarkan preferensi pelanggan (bukan model, hanya filter data)."""
    acuan = table()  # batas median dihitung dari buah matang supaya tetap sama di tiap kematangan
    if rasa:
        t = t[t["taste_profile"].isin(rasa)]
    if musim:
        t = t[t["season"].isin([musim, "All"])]  # buah sepanjang tahun selalu ikut
    for k in kebutuhan:
        _, kolom, arah = KEBUTUHAN[k]
        if arah == "rendah":
            t = t[t[kolom] <= acuan[kolom].median()]
        elif arah == "tinggi":
            t = t[t[kolom] >= acuan[kolom].median()]
        else:
            t = t[t[kolom] <= arah]
    return t


def _satuan(berat) -> str:
    if pd.isna(berat):
        return "pack"
    return "kg" if berat == 1 else f"{berat:g} kg".replace(".", ",")


def produk_toko(fid: str) -> list[dict]:
    h = harga_toko()
    return [{"nama": r["produk"], "harga": int(r["harga"]), "satuan": _satuan(r["berat_kg"])}
            for _, r in h[h["fruit_id"] == fid].iterrows()]


def to_dict(fid: str, r: pd.Series) -> dict:
    """Data satu buah untuk front-end."""
    return {
        "id": fid, "nama": r["nama_buah"], "nama_inggris": r["fruit_name"],
        "rasa": RASA.get(r["taste_profile"], r["taste_profile"]), "musim": MUSIM.get(r["season"], r["season"]),
        "vitamin_dominan": r["vitamin_dominan"], "harga_per_kg": int(round(r["harga_per_kg_idr"], -2)),
        "sumber_harga": "toko" if r["harga_toko"] else "perkiraan", "produk_toko": produk_toko(fid),
        "kalori": round(r["calories"]), "gula": round(r["sugar_g"], 1), "serat": round(r["fiber_g_per_100g"], 1),
        "air": round(r["water_percent"], 1), "vitamin_c": round(r["vit_c_mg"], 1), "kalium": round(r["potassium_mg"]),
        "indeks_glikemik": round(r["glycemic_index"]), "umur_simpan": round(r["shelf_life_days"]),
        "akg": {v: round(r[f"akg_{v}"], 1) for v in VITAMIN},
        "profil": {kolom: round(r[kolom], 3) for kolom, _, _ in VITAMIN.values()},  # untuk prediksi vitamin dominan
    }


def options() -> dict:
    t = table()
    harga = t["harga_per_kg_idr"]
    return {
        "vitamin": [{"id": v, "label": f"Vitamin {v}", "satuan": s, "akg": a} for v, (_, s, a) in VITAMIN.items()],
        "kebutuhan": [{"id": k, "label": v[0]} for k, v in KEBUTUHAN.items()],
        "musim": [{"id": k, "label": v} for k, v in MUSIM.items() if k != "All" and k in set(t["season"])],
        "kematangan": [{"id": k, "label": v} for k, v in KEMATANGAN.items()],
        "harga": {"min": int(harga.min() // 1000 * 1000), "max": int(-(-harga.max() // 1000) * 1000)},
        "buah": [{"id": i, "nama": r["nama_buah"], "harga_per_kg": int(round(r["harga_per_kg_idr"], -2)),
                  "sumber_harga": "toko" if r["harga_toko"] else "perkiraan"} for i, r in t.iterrows()],
        "rasa": [{"id": k, "label": v} for k, v in RASA.items() if k in set(t["taste_profile"])],
        "jumlah_buah": len(t),
    }
