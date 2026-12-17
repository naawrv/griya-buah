// Schema validation dengan Joi: setiap request diperiksa sebelum diteruskan ke ML service.
import Joi from 'joi';

const kode = Joi.string().pattern(/^[\w-]{1,30}$/);

export const rekomendasi = Joi.object({
  vitamin: Joi.string().valid('C', 'A', 'K', 'E', 'B6', 'B9').required()
    .messages({ 'any.only': 'Pilih salah satu vitamin.', 'any.required': 'Pilih salah satu vitamin.' }),
  harga_maks: Joi.number().positive().max(10_000_000).required()
    .messages({ '*': 'Isi batas harga per kg dengan angka lebih dari 0.' }),
  jumlah: Joi.number().integer().min(1).max(10),
  rasa: Joi.array().items(kode).max(10).default([]).messages({ '*': 'Format pilihan rasa tidak valid.' }),
  kebutuhan: Joi.array().items(kode).max(10).default([]).messages({ '*': 'Format pilihan kebutuhan tidak valid.' }),
  musim: kode.allow(null).default(null).messages({ '*': 'Format musim tidak valid.' }),
  kematangan: kode.allow(null).default(null).messages({ '*': 'Format kematangan tidak valid.' }),
});

export const alternatif = Joi.object({
  buah: Joi.string().pattern(/^[\w-]{1,20}$/).required()
    .messages({ '*': 'Pilih buah yang ingin dicari alternatifnya.' }),
  jumlah: Joi.number().integer().min(1).max(10),
});

export const prediksi = Joi.object({
  buah: Joi.string().pattern(/^[\w-]{1,20}$/).required()
    .messages({ '*': 'Pilih buah yang ingin diprediksi vitamin dominannya.' }),
});

export const chat = Joi.object({
  pesan: Joi.string().trim().min(1).max(500).required()
    .messages({ '*': 'Pertanyaan wajib diisi (maksimal 500 karakter).' }),
});

const angka = Joi.number().min(0).max(100_000).default(0);
export const vitaminDominan = Joi.object({
  vit_c_mg: angka, vit_a_mcg: angka, vit_k_mcg: angka, vit_e_mg: angka, vit_b6_mg: angka, folate_mcg: angka,
}).messages({ '*': 'Profil gizi harus berupa angka 0 atau lebih.' });

// Middleware: validasi req.body atau req.query, ganti dengan nilai yang sudah dibersihkan
export const validasi = (schema, bagian = 'body') => (req, res, next) => {
  const { error, value } = schema.validate(req[bagian] ?? {}, { abortEarly: true, stripUnknown: true });
  if (error) return res.status(422).json({ status: 'error', pesan: error.details[0].message });
  if (bagian === 'query') Object.defineProperty(req, 'query', { value, writable: true }); // Express 5: req.query hanya getter
  else req[bagian] = value;
  next();
};
