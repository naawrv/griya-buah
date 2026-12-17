import { defineConfig } from 'vite';

export default defineConfig({
  server: { proxy: { '/api': 'http://localhost:3000' } }, // saat development, /api diteruskan ke Express
  build: {
    rollupOptions: {
      input: ['index.html', 'rekomendasi.html', 'alternatif.html', 'katalog.html', 'cara-pakai.html', 'tentang.html'],
    },
  },
});
