// Beranda: contoh rekomendasi (vitamin C, budget Rp35.000) & juara per kategori
import { esc, rupiah, tandaHarga } from './main.js';
import api from './api.js';

api.post('/rekomendasi', { vitamin: 'C', harga_maks: 35000, jumlah: 3, kematangan: 'matang' })
  .then((res) => {
    document.getElementById('contoh').innerHTML = res.data.map((d) => `
      <div class="col-md-4"><div class="item">
        <div class="d-flex justify-content-between"><span class="nm">${esc(d.nama)}</span><span class="pct">${Math.round(d.persen_akg)}% AKG</span></div>
        <div class="ket">${rupiah(d.harga_per_kg)}/kg${tandaHarga(d)} · ${esc(d.rasa)}</div>
        <div class="bar-gb"><i style="width:${Math.min(100, d.persen_akg)}%"></i></div>
      </div></div>`).join('');
  })
  .catch((e) => { document.getElementById('contoh').innerHTML = `<p class="ket">${esc(e.message)}</p>`; });

api.get('/highlights')
  .then((res) => {
    document.getElementById('juara').innerHTML = res.data.map((j) => `
      <div class="col-sm-6 col-lg-3"><div class="card champ lift">
        <span class="kat">${esc(j.kategori)}</span><span class="nm">${esc(j.nama)}</span>
        <span class="val">${esc(j.nilai)}</span><span class="sus">Disusul ${j.susul.map(esc).join(' dan ')}</span>
      </div></div>`).join('');
  })
  .catch((e) => { document.getElementById('juara').innerHTML = `<p class="text-danger">${esc(e.message)}</p>`; });

// Temuan tim Data Science (GET /api/v1/insight). Bagian ini tampil setelah notebook mengekspor data/insight_ds.json
api.get('/insight')
  .then((res) => {
    if (!res.data.length) return;
    document.getElementById('insight-list').innerHTML = res.data.map((t) => `
      <div class="col-md-6 col-lg-4"><div class="card temuan h-100">
        <h3>${esc(t.judul)}</h3><p class="mb-0">${esc(t.isi)}</p>
      </div></div>`).join('');
    document.getElementById('insight').hidden = false;
  })
  .catch(() => {});
