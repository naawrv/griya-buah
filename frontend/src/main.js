// Dimuat semua halaman: Bootstrap + tema, menu navbar ponsel, chatbot, dan fungsi bantu
import 'bootstrap/js/dist/collapse'; // navbar ponsel
import './chat.js';

// Escape teks dari server sebelum dimasukkan ke HTML
export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const angka = (v) => Number(v).toLocaleString('id-ID', { maximumFractionDigits: 1 });
export const rupiah = (v) => `Rp${Number(v).toLocaleString('id-ID', { maximumFractionDigits: 0 })}`;

// Harga: dari daftar harga toko Griya Buah (data/harga_toko.xlsx), atau dari dataset bila belum ada di daftar.
// Harga ditampilkan polos tanpa label sumber agar tidak membingungkan pengunjung.
export const tandaHarga = () => '';

// Tanda status (komponen Alert Bootstrap): loading | ok | err | warn | info
export function status(el, jenis, teks) {
  const kelas = { loading: 'light', ok: 'success', err: 'danger', warn: 'warning', info: 'light' }[jenis];
  const ikon = jenis === 'loading' ? '<span class="spinner-border spinner-border-sm"></span>'
    : `<i class="bi bi-${{ ok: 'check-circle-fill', err: 'x-circle-fill', warn: 'exclamation-circle-fill', info: 'info-circle' }[jenis]}"></i>`;
  el.hidden = !teks;
  el.classList.remove('alert-light', 'alert-success', 'alert-danger', 'alert-warning');
  el.classList.add('alert', 'status', `alert-${kelas}`); // kelas lain (mis. jarak mt-4) tetap dipertahankan
  el.innerHTML = `${ikon}<span>${esc(teks)}</span>`;
}

// Pesan saat request gagal: fitur AI yang belum dipasang (501) tampil kuning, error lain merah
export function gagal(el, e) {
  if (e.kode === 501) return status(el, 'warn', e.message);
  status(el, 'err', `Gagal: ${e.message}`);
}
