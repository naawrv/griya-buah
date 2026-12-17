// Chatbot pop-up "Asisten Griya Buah"
import api from './api.js';

const root = document.createElement('div');
root.className = 'gb-chat';
root.innerHTML = `
  <section class="card gb-panel" aria-label="Asisten Griya Buah" hidden>
    <div class="card-header">
      <div><b>Asisten Griya Buah</b><small>Menjelaskan alasan rekomendasi</small></div>
      <button type="button" class="btn-close btn-close-white" aria-label="Tutup"></button>
    </div>
    <div class="gb-body" aria-live="polite"><div class="bub bot">Halo! Tanyakan alasan rekomendasi atau bandingkan buah.</div></div>
    <form class="gb-form d-flex gap-2">
      <input class="form-control" maxlength="500" placeholder="Tanya soal rekomendasi…" aria-label="Pertanyaan" required>
      <button class="btn btn-gb" aria-label="Kirim"><i class="bi bi-send-fill"></i></button>
    </form>
    <p class="gb-note">Penjelasan dibuat AI dari data Griya Buah dan bisa saja keliru.</p>
  </section>
  <button class="btn btn-gb gb-fab" type="button"><i class="bi bi-chat-dots"></i><span class="label">Tanya asisten</span></button>`;
document.body.appendChild(root);

const panel = root.querySelector('.gb-panel');
const body = root.querySelector('.gb-body');
const input = root.querySelector('input');
const label = root.querySelector('.label');

function bubble(kelas, teks) {
  const d = document.createElement('div');
  d.className = `bub ${kelas}`;
  d.textContent = teks;
  body.appendChild(d);
  body.scrollTop = body.scrollHeight;
  return d;
}

export function openChat(pertanyaan) {
  panel.hidden = false;
  label.textContent = 'Tutup asisten';
  if (pertanyaan) send(pertanyaan); else input.focus();
}

function closeChat() {
  panel.hidden = true;
  label.textContent = 'Tanya asisten';
}

async function send(pesan) {
  if (!pesan.trim()) return;
  input.value = '';
  bubble('me', pesan);
  const loading = bubble('bot', '…');
  const konteks = JSON.parse(sessionStorage.getItem('gb_last') || '{}');
  try {
    const res = await api.post('/chat', { pesan, ...konteks });
    loading.textContent = res.data.jawaban;
  } catch (e) {
    loading.textContent = `Maaf, asisten belum bisa menjawab. ${e.message}`;
  }
}

root.querySelector('.gb-fab').addEventListener('click', () => (panel.hidden ? openChat() : closeChat()));
root.querySelector('.btn-close').addEventListener('click', closeChat);
root.querySelector('form').addEventListener('submit', (e) => { e.preventDefault(); send(input.value); });
