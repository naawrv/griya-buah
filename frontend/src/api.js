// Networking calls ke back-end Express dengan Axios
import axios from 'axios';

const api = axios.create({ baseURL: '/api/v1', timeout: 30000 });
api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const e = new Error(err.response?.data?.pesan || 'Tidak dapat terhubung ke server. Coba lagi.');
    e.kode = err.response?.status; // 501 = fitur AI belum dipasang
    return Promise.reject(e);
  },
);
export default api;
