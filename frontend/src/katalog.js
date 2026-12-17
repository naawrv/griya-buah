// Katalog: cari, filter rasa, urutkan, halaman, dan detail buah (Modal Bootstrap)
import Modal from 'bootstrap/js/dist/modal';
import { esc, angka, rupiah, status, tandaHarga } from './main.js';
import api from './api.js';

const grid = document.getElementById('grid');
const info = document.getElementById('status');
const q = document.getElementById('q');
const urut = document.getElementById('urut');
const filterRasa = document.getElementById('filter-rasa');
const modal = new Modal('#detail');
let halaman = 1;
let daftar = [];

api.get('/options').then(({ data }) => {
  filterRasa.innerHTML = [{ id: '', label: 'Semua' }, ...data.rasa].map((r) => `
    <input type="radio" class="btn-check" name="rasa" id="r-${r.id || 'semua'}" value="${r.id}" ${r.id ? '' : 'checked'}>
    <label class="btn btn-chip" for="r-${r.id || 'semua'}">${esc(r.label)}</label>`).join('');
});

async function muat() {
  status(info, 'loading', 'Memuat katalog…');
  try {
    const rasa = filterRasa.querySelector('input:checked')?.value || '';
    const res = await api.get('/fruits', { params: { q: q.value.trim(), rasa, urut: urut.value, halaman } });
    daftar = res.data;
    status(info, res.data.length ? 'info' : 'warn', res.data.length ? `${res.meta.total} buah ditemukan` : 'Tidak ada buah yang sesuai.');
    grid.innerHTML = res.data.map((d, i) => `
      <div class="col-sm-6 col-lg-3"><button class="card fcard lift" type="button" data-i="${i}">
        <span class="ms">${esc(d.musim)}</span><span class="nm">${esc(d.nama)}</span>
        <span class="sub">${esc(d.rasa)} · ${d.kalori} kkal</span>
        <span class="meters w-100">
          <span>Vit. C</span><span class="t"><i style="width:${Math.min(100, d.akg.C)}%"></i></span><span class="v">${Math.round(d.akg.C)}%</span>
          <span>Air</span><span class="t air"><i style="width:${d.air}%"></i></span><span class="v">${Math.round(d.air)}%</span>
        </span>
        <span class="vit w-100">Vitamin dominan ${esc(d.vitamin_dominan)}</span>
        <span class="hrg">${rupiah(d.harga_per_kg)}/kg${tandaHarga(d)}</span>
      </button></div>`).join('');
    document.getElementById('halaman').innerHTML = Array.from({ length: res.meta.jumlah_halaman }, (_, i) => `
      <li class="page-item ${i + 1 === halaman ? 'active' : ''}"><button class="page-link" data-h="${i + 1}">${i + 1}</button></li>`).join('');
  } catch (e) {
    grid.innerHTML = '';
    status(info, 'err', e.message);
  }
}

let jeda;
q.addEventListener('input', () => { clearTimeout(jeda); jeda = setTimeout(() => { halaman = 1; muat(); }, 300); });
urut.addEventListener('change', () => { halaman = 1; muat(); });
filterRasa.addEventListener('change', () => { halaman = 1; muat(); });
document.getElementById('halaman').addEventListener('click', (e) => {
  if (e.target.dataset.h) { halaman = Number(e.target.dataset.h); muat(); }
});

grid.addEventListener('click', async (e) => {
  const kartu = e.target.closest('[data-i]');
  if (!kartu) return;
  const d = daftar[kartu.dataset.i];
  document.getElementById('d-nama').textContent = d.nama;
  document.getElementById('d-sub').textContent = `${d.nama_inggris} · ${d.rasa} · ${d.musim}`;
  document.getElementById('d-alt').href = `/alternatif.html?buah=${encodeURIComponent(d.id)}`;
  const akg = Object.entries(d.akg).map(([v, p]) => `${v} ${Math.round(p)}%`).join(' · ');
  const baris = [['Harga', `${rupiah(d.harga_per_kg)}/kg`],
    ...(d.produk_toko.length ? [['Produk di toko', d.produk_toko.map((p) => `${p.nama} — ${rupiah(p.harga)}/${p.satuan}`)]] : []), ['Kalori', `${d.kalori} kkal`], ['Gula', `${angka(d.gula)} g`],
    ['Serat', `${angka(d.serat)} g`], ['Kadar air', `${angka(d.air)}%`], ['%AKG vitamin', akg],
    ['Vitamin dominan', d.vitamin_dominan], ['Prediksi model', 'memuat…']];
  const list = document.getElementById('d-list');
  // Nilai berupa daftar (produk di toko) ditampilkan satu per baris
  list.innerHTML = baris.map(([k, v]) => `<dt>${k}</dt><dd>${Array.isArray(v) ? `<ul class="produk">${v.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : esc(v)}</dd>`).join('');
  modal.show();
  // Fitur pendukung: prediksi vitamin dominan oleh model Decision Tree tim AI (GET /api/v1/prediksi-vitamin)
  try {
    const res = await api.get('/prediksi-vitamin', { params: { buah: d.id } });
    list.lastElementChild.textContent = `Vitamin ${res.data.vitamin} (${res.data.metode}, keyakinan ${res.data.keyakinan}%)`;
  } catch {
    list.lastElementChild.textContent = 'tidak tersedia';
  }
});

muat();
