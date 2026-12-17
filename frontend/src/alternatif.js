// Fitur 2 — Alternatif buah yang lebih murah (GET /api/v1/alternatif?buah=ID)
import { gagal, esc, rupiah, status, tandaHarga } from './main.js';
import api from './api.js';

const form = document.getElementById('form');
const pilih = document.getElementById('buah');
const info = document.getElementById('status');
const asal = document.getElementById('asal');
const penjelasan = document.getElementById('penjelasan');
const hasil = document.getElementById('hasil');

async function cari() {
  hasil.innerHTML = '';
  asal.hidden = true;
  penjelasan.hidden = true;
  if (!pilih.value) return status(info, 'err', 'Pilih buah dulu.');
  status(info, 'loading', 'Sedang mencari alternatif…');
  try {
    const res = await api.get('/alternatif', { params: { buah: pilih.value } });
    asal.hidden = false;
    asal.innerHTML = `<small>Buah asal</small><div class="d-flex justify-content-between align-items-baseline flex-wrap gap-2">
      <span class="nm">${esc(res.asal.nama)}</span><b>${rupiah(res.asal.harga_per_kg)}/kg${tandaHarga(res.asal)}</b></div>`;
    if (res.status === 'empty') return status(info, 'warn', res.pesan);
    status(info, 'ok', `Berhasil — ${res.pesan}`);
    const sumber = res.sumber_penjelasan === 'gemini' ? 'Penjelasan oleh AI (Gemini)' : 'Penjelasan otomatis';
    hasil.innerHTML = res.data.map((d, i) => `
      <div class="col-md-6"><article class="card res h-100">
        <div class="d-flex justify-content-between align-items-baseline flex-wrap gap-2">
          <span class="nm">${esc(d.nama)}</span><span class="hemat">Hemat ${d.lebih_murah_persen}%</span>
        </div>
        <div class="harga mt-1">${rupiah(d.harga_per_kg)}/kg${tandaHarga(d)}</div>
        <div class="d-flex align-items-center gap-3 mt-3">
          <div class="progress flex-grow-1"><div class="progress-bar" style="width:${d.kemiripan}%"></div></div>
          <b class="small text-nowrap">Gizi ${d.kemiripan}% mirip</b>
        </div>
        <div class="d-flex flex-wrap gap-2 mt-3">
          <span class="badge-o">${esc(d.rasa)}</span><span class="badge-o">${d.kalori} kkal</span>
          <span class="badge-o">Vitamin dominan ${esc(d.vitamin_dominan)}</span>
        </div>
        <div class="mt-3">
          <button class="btn btn-soft btn-sm" type="button" data-bs-toggle="collapse" data-bs-target="#jelas-${i}" aria-expanded="false" aria-controls="jelas-${i}">
            <i class="bi bi-chat-square-text me-1"></i>Lihat penjelasan</button>
        </div>
        <div class="collapse" id="jelas-${i}">
          <div class="jelas mt-3"><p class="mb-1">${esc(d.penjelasan)}</p><small>${sumber}</small></div>
        </div>
      </article></div>`).join('');
  } catch (e) {
    gagal(info, e);
  }
}

// Isi daftar buah, lalu langsung cari jika datang dari tombol "Cari yang lebih murah" (?buah=ID)
api.get('/options').then(({ data }) => {
  data.buah.forEach((b) => pilih.add(new Option(b.nama, b.id)));
  const dariUrl = new URLSearchParams(location.search).get('buah');
  if (dariUrl) { pilih.value = dariUrl; cari(); }
}).catch((e) => status(info, 'err', e.message));

form.addEventListener('submit', (e) => { e.preventDefault(); cari(); });
