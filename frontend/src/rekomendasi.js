// Fitur 1 — Rekomendasi buah berdasarkan vitamin & budget, disaring rasa, kebutuhan, kematangan
// (POST /api/v1/rekomendasi)
import { gagal, esc, angka, rupiah, status, tandaHarga } from './main.js';
import api from './api.js';

const form = document.getElementById('form');
const info = document.getElementById('status');
const hasil = document.getElementById('hasil');
const saran = document.getElementById('saran');
const penjelasan = document.getElementById('penjelasan');
const harga = document.getElementById('harga');

// Kolom harga: hanya angka, ditampilkan dengan titik ribuan (35000 -> 35.000)
const nilaiHarga = () => Number(harga.value.replace(/\D/g, '')) || 0;
const tulisHarga = (n) => { harga.value = n ? n.toLocaleString('id-ID') : ''; };
harga.addEventListener('input', () => tulisHarga(nilaiHarga()));
// Tombol − / + mengubah Rp5.000
document.querySelector('.harga-input').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-ubah]');
  if (!b) return;
  tulisHarga(Math.max(5000, nilaiHarga() + Number(b.dataset.ubah)));
});

// Chip pilihan: checkbox (boleh banyak) atau radio (satu)
const chip = (grup, o, tipe, cek = false) => `
  <input type="${tipe}" class="btn-check" name="${grup}" id="${grup}-${o.id}" value="${o.id}" ${cek ? 'checked' : ''}>
  <label class="btn btn-chip" for="${grup}-${o.id}">${esc(grup === 'vitamin' ? o.id : o.label)}</label>`;

// Isi pilihan form & rentang harga dari dataset
api.get('/options').then(({ data }) => {
  // Rasa "Lembut / gurih" (Creamy) tidak ditampilkan di form rekomendasi
  document.getElementById('rasa').innerHTML = data.rasa.filter((o) => o.id !== 'Creamy').map((o) => chip('rasa', o, 'checkbox')).join('');
  document.getElementById('kebutuhan').innerHTML = data.kebutuhan.map((o) => chip('kebutuhan', o, 'checkbox')).join('');
  document.getElementById('vitamin').innerHTML = data.vitamin.map((o, i) => chip('vitamin', o, 'radio', i === 0)).join('');
  data.kematangan.forEach((o) => form.kematangan.add(new Option(o.label, o.id, o.id === 'matang', o.id === 'matang')));
  document.getElementById('harga-info').textContent = `Harga buah di toko mulai dari ${rupiah(data.harga.min)}/kg`;
}).catch((e) => status(info, 'err', e.message));

function bersihkan() {
  hasil.innerHTML = '';
  saran.hidden = true;
  penjelasan.hidden = true;
}

async function cari() {
  const vitamin = form.querySelector('input[name="vitamin"]:checked')?.value;
  bersihkan();
  if (!vitamin) return status(info, 'err', 'Pilih vitamin dulu.');
  if (!nilaiHarga()) return status(info, 'err', 'Isi batas harga per kg dulu, misalnya 35.000.');
  status(info, 'loading', 'Sedang mencari rekomendasi…');
  try {
    const fd = new FormData(form);
    const res = await api.post('/rekomendasi', {
      vitamin, harga_maks: nilaiHarga(),
      rasa: fd.getAll('rasa'), kebutuhan: fd.getAll('kebutuhan'),
      kematangan: fd.get('kematangan') || null,
    });
    if (res.status === 'empty') {
      status(info, 'warn', res.pesan);
      if (res.saran?.length) { // saran vitamin lain (dari model)
        saran.hidden = false;
        saran.innerHTML = res.saran.map((s) => `<button class="btn btn-chip" type="button" data-v="${s.vitamin}">Vitamin ${esc(s.vitamin)} (${s.jumlah} buah)</button>`).join('');
      } else if (res.saran_filter?.length) { // saran pilihan yang dihapus (pilihan terlalu sempit)
        saran.hidden = false;
        saran.innerHTML = res.saran_filter.map((s) => `<button class="btn btn-chip" type="button" data-jenis="${s.jenis}" data-id="${esc(s.id)}">
          <i class="bi bi-x-lg me-1"></i>Tanpa ${esc(s.label)} (${s.jumlah} buah)</button>`).join('');
      }
      return;
    }
    status(info, 'ok', `Berhasil — ${res.pesan}`);
    const sumber = res.sumber_penjelasan === 'gemini' ? 'Penjelasan oleh AI (Gemini)' : 'Penjelasan otomatis';
    hasil.innerHTML = res.data.map((d, i) => `
      <article class="card res">
        <div class="d-flex justify-content-between align-items-baseline flex-wrap gap-2">
          <div><span class="rank">${i + 1}</span><span class="nm">${esc(d.nama)}</span></div>
          <span class="harga">${rupiah(d.harga_per_kg)}/kg${tandaHarga(d)}</span>
        </div>
        <div class="d-flex align-items-center gap-3 mt-3">
          <span class="akg-num">${Math.round(d.persen_akg)}%</span>
          <div class="flex-grow-1">
            <div class="progress"><div class="progress-bar" style="width:${Math.min(100, d.persen_akg)}%"></div></div>
            <span class="small text-muted-gb">AKG vitamin ${vitamin} per 100 g · ${angka(d.kadar)} ${d.satuan}</span>
          </div>
        </div>
        <div class="akg-semua mt-3">
          <span class="judul">%AKG semua vitamin per 100 g</span>
          <div class="akg-grid">${Object.entries(d.akg).map(([v, p]) => `
            <div class="${v === vitamin ? 'on' : ''}"><b>${Math.round(p)}%</b><span>${v}</span></div>`).join('')}
          </div>
        </div>
        <div class="d-flex flex-wrap gap-2 align-items-center mt-3">
          <span class="badge-o">${esc(d.rasa)}</span><span class="badge-o">${d.kalori} kkal</span>
          ${d.prediksi ? `<span class="badge-o prob" title="Probabilitas vitamin dominan dari model Decision Tree">Prediksi model: Vitamin ${esc(d.prediksi.vitamin)} · ${d.prediksi.keyakinan}%</span>` : ''}
        </div>
        <div class="d-flex flex-wrap gap-2 mt-3">
          <button class="btn btn-soft btn-sm" type="button" data-bs-toggle="collapse" data-bs-target="#jelas-${i}" aria-expanded="false" aria-controls="jelas-${i}">
            <i class="bi bi-chat-square-text me-1"></i>Lihat penjelasan</button>
          <a class="btn btn-soft btn-sm ms-auto" href="/alternatif.html?buah=${encodeURIComponent(d.id)}">Cari yang lebih murah</a>
        </div>
        <div class="collapse" id="jelas-${i}">
          <div class="jelas mt-3"><p class="mb-1">${esc(d.penjelasan)}</p><small>${sumber}</small></div>
        </div>
      </article>`).join('');
  } catch (err) {
    gagal(info, err);
  }
}

form.addEventListener('submit', (e) => { e.preventDefault(); cari(); });
form.addEventListener('reset', () => {
  bersihkan();
  status(info, 'info', 'Pilih preferensi dan batas harga, lalu tekan Cari Rekomendasi.');
});
// Klik saran (vitamin lain atau hapus pilihan) → langsung cari ulang
saran.addEventListener('click', (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.v) document.getElementById(`vitamin-${b.dataset.v}`).checked = true;
  else if (form[b.dataset.jenis] instanceof HTMLSelectElement) form[b.dataset.jenis].value = '';
  else document.getElementById(`${b.dataset.jenis}-${b.dataset.id}`).checked = false;
  cari();
});

// Kebutuhan: hanya boleh satu pilihan (klik lagi untuk membatalkan)
document.getElementById('kebutuhan').addEventListener('change', (e) => {
  if (!e.target.checked) return;
  document.querySelectorAll('#kebutuhan input').forEach((i) => { if (i !== e.target) i.checked = false; });
});
