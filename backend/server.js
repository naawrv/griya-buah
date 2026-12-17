// Back-end Express: REST API /api/v1 untuk front-end, validasi dengan Joi, lalu meneruskan ke ML service (FastAPI) lewat Axios.
import express from 'express';
import cors from 'cors';
import axios from 'axios';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import * as schema from './schema.js';
import { validasi } from './schema.js';

const DIR = import.meta.dirname; // folder backend
if (existsSync(join(DIR, '.env'))) process.loadEnvFile(join(DIR, '.env'));
const PORT = process.env.PORT || 3000;
const ml = axios.create({ baseURL: `${process.env.ML_SERVICE_URL || 'http://127.0.0.1:8000'}/api/v1`, timeout: 60000 });

const app = express();
app.use(cors());
app.use(express.json({ limit: '20kb' }));

// Endpoint REST sesuai konvensi /api/v1/resource
const api = express.Router();
const teruskan = (ambil) => async (req, res) => res.json((await ambil(req)).data); // panggil ML service, kirim hasilnya apa adanya
api.get('/health', async (req, res) => res.json({ status: 'ok', backend: 'express', ml_service: (await ml.get('/health')).data }));
api.get('/options', async (req, res) => res.json((await ml.get('/options')).data));
api.get('/highlights', async (req, res) => res.json((await ml.get('/highlights')).data));
api.get('/insight', async (req, res) => res.json((await ml.get('/insight')).data)); // hasil tim Data Science
api.get('/fruits', async (req, res) => res.json((await ml.get('/fruits', { params: req.query })).data));
api.post('/rekomendasi', validasi(schema.rekomendasi), teruskan((req) => ml.post('/rekomendasi', req.body)));           // fitur utama 1
api.get('/alternatif', validasi(schema.alternatif, 'query'), teruskan((req) => ml.get('/alternatif', { params: req.query }))); // fitur utama 2
api.post('/vitamin-dominan', validasi(schema.vitaminDominan), async (req, res) => res.json((await ml.post('/vitamin-dominan', req.body)).data));
api.get('/prediksi-vitamin', validasi(schema.prediksi, 'query'), teruskan((req) => ml.get('/prediksi-vitamin', { params: req.query }))); // model Decision Tree
api.post('/chat', validasi(schema.chat), teruskan((req) => ml.post('/chat', req.body)));
app.use('/api/v1', api);
app.use('/api', (req, res) => res.status(404).json({ status: 'error', pesan: 'Endpoint tidak ditemukan.' }));

// Produksi: sajikan hasil build front-end (frontend/dist)
app.use(express.static(join(DIR, '..', 'frontend', 'dist'), { extensions: ['html'] }));

// Error seragam: { status: "error", pesan }
app.use((err, req, res, next) => { // eslint-disable-line no-unused-vars
  if (err.response) return res.status(err.response.status).json(err.response.data);
  if (err.type === 'entity.parse.failed') return res.status(400).json({ status: 'error', pesan: 'Format JSON tidak valid.' });
  res.status(503).json({ status: 'error', pesan: 'Layanan model (ml-service) belum berjalan atau tidak dapat dihubungi.' });
});

app.listen(PORT, () => console.log(`Back-end Express berjalan di http://localhost:${PORT}`));
