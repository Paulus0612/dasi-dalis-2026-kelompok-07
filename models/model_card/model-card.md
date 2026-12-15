# Model card: klasifikasi status diare

## Tujuan

Model ini memperkirakan label Status Diare dari atribut dataset yang tidak
menentukan label secara langsung. Hasilnya merupakan alat bantu skrining, bukan diagnosis.

## Data

Sumber: `data/processed/dataset_diare_balita_final_clean.csv`.

Dataset berisi 1.030 baris: 873 berlabel Diare dan 157 berlabel Tidak Diare.
Validasi memakai RepeatedStratifiedKFold 5 lipatan x 10 ulangan dengan
`random_state=42`. Imputer, scaler, dan one-hot encoder berada dalam pipeline,
sehingga setiap lipatan hanya mempelajari praproses dari bagian latih.

## Fitur yang digunakan

Model memakai fitur yang didefinisikan dalam `models/kode/umum.py`:
Umur (bulan), Jenis Kelamin, Kecamatan, BB (kg), TB (cm),
Jenis makanan dalam 24 jam terakhir, Frekuensi makan dalam 24 jam terakhir,
Sumber Air, Pengelolaan Air (Dimasak), Cuci tangan, Imunisasi Rotavirus,
TD, RR, Suhu, dan SpO2.

## Kolom yang dikecualikan

| Kolom | Alasan |
|---|---|
| Frekuensi BAB 24 jam | Dasar penentuan status diare, sehingga menimbulkan kebocoran target. |
| Bentuk feses | Dasar penentuan status diare, sehingga menimbulkan kebocoran target. |
| ID BALITA | Identitas baris, bukan karakteristik untuk prediksi. |
| Kabupaten | Dikecualikan sesuai ketentuan pemodelan. |
| Tgl Diagnosa | Informasi waktu diagnosis, bukan fitur yang ditetapkan untuk model. |
| Status Diare | Label target, bukan fitur masukan. |

## Metrik validasi

Nilai berikut berasal dari output `latih_model.py`, diringkas dari 50 lipatan
validasi untuk parameter terbaik tiap model. F1 macro yang dipakai untuk memilih
model adalah 0.8173 untuk LogisticRegression, 0.8293 untuk
RandomForestClassifier, dan 0.7965 untuk HistGradientBoostingClassifier.
RandomForestClassifier terpilih.

| Model | Kelas | Recall (rata-rata ± SD) | Precision (rata-rata ± SD) | F1 (rata-rata ± SD) | ROC-AUC (rata-rata ± SD) |
|---|---|---:|---:|---:|---:|
| LogisticRegression | Diare | 0.8788 ± 0.0218 | 0.9827 ± 0.0093 | 0.9277 ± 0.0118 | 0.9516 ± 0.0115 |
| LogisticRegression | Tidak Diare | 0.9132 ± 0.0482 | 0.5787 ± 0.0440 | 0.7070 ± 0.0352 | 0.9516 ± 0.0115 |
| RandomForestClassifier | Diare | 0.9230 ± 0.0192 | 0.9625 ± 0.0138 | 0.9421 ± 0.0094 | 0.9532 ± 0.0110 |
| RandomForestClassifier | Tidak Diare | 0.7977 ± 0.0791 | 0.6557 ± 0.0535 | 0.7165 ± 0.0426 | 0.9532 ± 0.0110 |
| HistGradientBoostingClassifier | Diare | 0.9483 ± 0.0162 | 0.9342 ± 0.0169 | 0.9411 ± 0.0109 | 0.9365 ± 0.0154 |
| HistGradientBoostingClassifier | Tidak Diare | 0.6266 ± 0.1030 | 0.6895 ± 0.0738 | 0.6520 ± 0.0741 | 0.9365 ± 0.0154 |

Praproses dan hyperparameter dicatat bersama model di
`models/trained/best_model.joblib`. Ambang prediksi Diare disimpan sebagai 0.50.

## Perbandingan dengan baseline

Dua DummyClassifier dievaluasi pada folds yang sama dan dengan scoring yang sama
dengan eksperimen utama. Keduanya memiliki `is_baseline=True` dan tidak masuk
seleksi model terbaik. Nilai berikut berasal dari `models/experiments/eksperimen.csv`.

| Model | F1 macro (rata-rata ± SD) | Recall Diare (rata-rata ± SD) | Recall Tidak Diare (rata-rata ± SD) |
|---|---:|---:|---:|
| DummyClassifier_most_frequent | 0.4587 ± 0.0007 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| DummyClassifier_stratified | 0.5217 ± 0.0250 | 0.8513 ± 0.0077 | 0.1924 ± 0.0426 |

Baseline stratified menghasilkan recall kelas Tidak Diare yang rendah. Model
terpilih memiliki nilai lebih tinggi pada validasi tersebut, tetapi perbedaan
ini tidak membuktikan generalisasi di luar dataset.

## Nested cross-validation

Nested CV memakai StratifiedKFold 5 lipatan di bagian luar dan GridSearchCV
5 lipatan di bagian dalam. Grid dan scoring mengikuti skrip pelatihan, dengan
`refit="f1_macro"`. Nilai mean ± SD berikut berasal dari lima lipatan luar di
`models/metrics/nested_cv.json`.

| Model | F1 macro | Recall Tidak Diare | Precision Tidak Diare | F1 Tidak Diare | ROC-AUC Tidak Diare | PR-AUC Tidak Diare |
|---|---:|---:|---:|---:|---:|---:|
| LogisticRegression | 0.8198 ± 0.0127 | 0.9363 ± 0.0445 | 0.5749 ± 0.0193 | 0.7119 ± 0.0200 | 0.9514 ± 0.0091 | 0.7279 ± 0.0361 |
| RandomForestClassifier | 0.8335 ± 0.0251 | 0.7903 ± 0.0698 | 0.6673 ± 0.0353 | 0.7224 ± 0.0426 | 0.9514 ± 0.0080 | 0.7467 ± 0.0377 |
| HistGradientBoostingClassifier | 0.7987 ± 0.0368 | 0.6240 ± 0.0565 | 0.6960 ± 0.0951 | 0.6560 ± 0.0630 | 0.9337 ± 0.0112 | 0.6545 ± 0.0442 |

Nested CV memberi perkiraan setelah proses pemilihan parameter, tetapi hanya
memakai lima bagian dari satu dataset. Metrik kelas Diare dan seluruh nilai per
lipatan tersedia pada JSON, termasuk parameter terpilih di setiap lipatan luar.

## Reproduksibilitas

Hash SHA-256 dataset final:
`e96ed5b9607bffd643df66753b32575a4073c137430b5d2da4fde82c7f954df0`.
Lingkungan pelatihan: Python 3.12.10, scikit-learn 1.10.0, pandas 2.3.3.
Seed validasi 42, 5 lipatan, dan 10 ulangan. Metadata lengkap tersimpan di
`models/metrics/metadata_model.json`, sementara hasil OOF tersimpan di
`models/metrics/metrik_oof.json`.

Jalankan dari root repository:

```text
python -m models.kode.latih_model
python -m models.kode.evaluasi
python -m models.kode.nested_cv
python -m pytest tests -q
```

Metrik OOF berikut disalin dari `models/metrics/metrik_oof.json`. Prediksi
probabilitas dirata-ratakan dari 10 ulangan cross-validation sebelum ambang
0.50 diterapkan. PR-AUC dihitung dengan `average_precision_score`.

| Kelas | Recall | Precision | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Diare | 0.9233 | 0.9595 | 0.9410 | 0.9539 | 0.9918 |
| Tidak Diare | 0.7834 | 0.6474 | 0.7089 | 0.9539 | 0.7337 |

Confusion matrix OOF, baris adalah aktual dan kolom adalah prediksi, urutan
kelas Diare lalu Tidak Diare:

| | Prediksi Diare | Prediksi Tidak Diare |
|---|---:|---:|
| Aktual Diare | 806 | 67 |
| Aktual Tidak Diare | 34 | 123 |

## Keterbatasan

- Dataset memiliki kelas yang tidak seimbang. Kinerja untuk kelas Tidak Diare
  perlu diperhatikan terpisah dari metrik kelas Diare.
- Skor RepeatedStratifiedKFold pada tabel awal juga digunakan untuk memilih
  hyperparameter dan dapat optimistis. Nested CV mengurangi bias seleksi
  internal, tetapi bukan pengganti validasi eksternal.
- Permutation importance dihitung pada lipatan evaluasi dengan parameter model
  yang dipilih pada seluruh dataset. Nilai tersebut tetap bersifat eksploratif
  dan bukan ukuran pengaruh kausal.
- Hasil validasi berasal dari dataset yang tersedia dan tidak membuktikan
  kinerja pada fasilitas, periode, atau populasi lain.
- Kolom Kabupaten, ID BALITA, tanggal diagnosis, dan dua atribut penentu label
  tidak digunakan sebagai fitur.
- Prediksi tidak menggantikan pemeriksaan tenaga kesehatan dan tidak boleh
  dipakai sebagai satu-satunya dasar keputusan klinis.
