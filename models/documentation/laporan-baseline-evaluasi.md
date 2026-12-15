# Laporan baseline dan evaluasi model

## Data dan rancangan evaluasi

Evaluasi memakai `data/processed/dataset_diare_balita_final_clean.csv` dengan
1.030 baris, 873 label Diare dan 157 label Tidak Diare. Hash SHA-256:
`e96ed5b9607bffd643df66753b32575a4073c137430b5d2da4fde82c7f954df0`.
Fitur dan pemetaan target mengikuti `models/kode/umum.py`. Kolom yang menjadi
dasar penentuan status diare tidak digunakan sebagai fitur.

Eksperimen dan baseline memakai RepeatedStratifiedKFold 5 lipatan × 10 ulangan,
seed 42. Nested CV memakai StratifiedKFold 5 lipatan di bagian luar dan
GridSearchCV 5 lipatan di bagian dalam. Pipeline praproses di-fit di dalam
lipatan pelatihan. Nested CV melaporkan hasil lima lipatan luar, setelah
pencarian parameter di lipatan dalam.

## Baseline

Dua DummyClassifier dibandingkan dengan model berparameter terbaik. Baseline
memakai scoring dan pembagian data yang sama seperti eksperimen utama. Kolom
`is_baseline=True` menandai kedua DummyClassifier; keduanya tidak boleh menjadi
model terbaik.

| Model | F1 macro (mean ± SD) | Recall Diare (mean ± SD) | Recall Tidak Diare (mean ± SD) |
|---|---:|---:|---:|
| DummyClassifier_most_frequent | 0.4587 ± 0.0007 | 1.0000 ± 0.0000 | 0.0000 ± 0.0000 |
| DummyClassifier_stratified | 0.5217 ± 0.0250 | 0.8513 ± 0.0077 | 0.1924 ± 0.0426 |

Baseline most-frequent hanya memprediksi kelas mayoritas sehingga tidak
mengenali kelas Tidak Diare. Baseline stratified mengikuti prevalensi kelas,
tetapi recall Tidak Diare tetap rendah. Pada pencarian model biasa,
RandomForestClassifier memperoleh F1 macro 0.8293 ± 0.0253; skor tersebut
berasal dari validasi yang juga digunakan untuk memilih parameter dan dapat
optimistis.

## Nested cross-validation

Scoring inner search sama dengan `models/kode/latih_model.py`, termasuk
`refit="f1_macro"`. Setiap nilai mean ± SD berikut merangkum hasil per outer
fold. ROC-AUC dilaporkan untuk kedua kelas; PR-AUC dilaporkan untuk kelas
minoritas Tidak Diare menggunakan `average_precision_score`.

| Model | Kelas | Recall (mean ± SD) | Precision (mean ± SD) | F1 (mean ± SD) | ROC-AUC (mean ± SD) | PR-AUC Tidak Diare (mean ± SD) |
|---|---|---:|---:|---:|---:|---:|
| LogisticRegression | Diare | 0.8751 ± 0.0119 | 0.9872 ± 0.0090 | 0.9277 ± 0.0063 | 0.9514 ± 0.0091 | - |
| LogisticRegression | Tidak Diare | 0.9363 ± 0.0445 | 0.5749 ± 0.0193 | 0.7119 ± 0.0200 | 0.9514 ± 0.0091 | 0.7279 ± 0.0361 |
| RandomForestClassifier | Diare | 0.9290 ± 0.0105 | 0.9611 ± 0.0128 | 0.9447 ± 0.0080 | 0.9514 ± 0.0080 | - |
| RandomForestClassifier | Tidak Diare | 0.7903 ± 0.0698 | 0.6673 ± 0.0353 | 0.7224 ± 0.0426 | 0.9514 ± 0.0080 | 0.7467 ± 0.0377 |
| HistGradientBoostingClassifier | Diare | 0.9496 ± 0.0171 | 0.9336 ± 0.0093 | 0.9415 ± 0.0109 | 0.9337 ± 0.0112 | - |
| HistGradientBoostingClassifier | Tidak Diare | 0.6240 ± 0.0565 | 0.6960 ± 0.0951 | 0.6560 ± 0.0630 | 0.9337 ± 0.0112 | 0.6545 ± 0.0442 |

| Model | F1 macro nested CV (mean ± SD) |
|---|---:|
| LogisticRegression | 0.8198 ± 0.0127 |
| RandomForestClassifier | 0.8335 ± 0.0251 |
| HistGradientBoostingClassifier | 0.7987 ± 0.0368 |

Parameter yang terpilih pada setiap outer fold:

- LogisticRegression: `alpha` 0.1, 0.1, 1.0, 0.1, 10.0.
- RandomForestClassifier: `max_depth` 10, None, 10, 10, None; `min_samples_leaf`
  3, 3, 3, 1, 1; `n_estimators` 200 pada seluruh fold.
- HistGradientBoostingClassifier: `max_iter` 200, 100, 200, 100, 200;
  `max_leaf_nodes` 31, 31, 15, 31, 31.

Nested CV memilih RandomForestClassifier dengan rerata F1 macro tertinggi di
antara model yang diuji. Recall kelas Tidak Diare sebesar 0.7903 ± 0.0698 dan
PR-AUC sebesar 0.7467 ± 0.0377. Perbedaan recall antar model menunjukkan
pertukaran antara sensitivitas kelas mayoritas dan minoritas; tidak ada satu
metrik yang cukup untuk menetapkan kesesuaian klinis.

## Metrik OOF dan salah tebak

Probabilitas OOF dari 10 ulangan dirata-ratakan sebelum ambang 0.50 diterapkan.
Nilai berasal dari `models/metrics/metrik_oof.json`.

| Kelas | Recall | Precision | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Diare | 0.9233 | 0.9595 | 0.9410 | 0.9539 | 0.9918 |
| Tidak Diare | 0.7834 | 0.6474 | 0.7089 | 0.9539 | 0.7337 |

Confusion matrix OOF dengan baris aktual dan kolom prediksi:

| | Prediksi Diare | Prediksi Tidak Diare |
|---|---:|---:|
| Aktual Diare | 806 | 67 |
| Aktual Tidak Diare | 34 | 123 |

Terdapat 101 salah tebak dalam evaluasi OOF: 67 catatan Diare diprediksi sebagai
Tidak Diare dan 34 catatan Tidak Diare diprediksi sebagai Diare. File
`models/evaluation/salah_tebak.csv` berisi fitur tanpa ID balita. Recall kelas
Tidak Diare 0.7834 berarti 34 dari 157 catatan kelas tersebut tidak
teridentifikasi sebagai Tidak Diare pada ambang ini. Nilai ini perlu dibaca
bersama precision 0.6474, PR-AUC 0.7337, dan tujuan penggunaan.

## Permutation importance

Permutation importance dihitung pada test fold StratifiedKFold 5 bagian
menggunakan 20 pengacakan per fitur dan scoring F1 macro. Tabel berikut memuat
lima mean terbesar dari `models/evaluation/permutation_importance.csv`.

| Fitur | Importance mean | SD |
|---|---:|---:|
| Imunisasi Rotavirus | 0.1292 | 0.0430 |
| TB (cm) | 0.0493 | 0.0284 |
| Kecamatan | 0.0276 | 0.0274 |
| SpO2 | 0.0178 | 0.0212 |
| RR | 0.0144 | 0.0205 |

Importance mengukur perubahan skor ketika nilai fitur diacak pada test fold.
Ia tidak menunjukkan hubungan sebab-akibat atau kepentingan klinis. Parameter
model terbaik berasal dari eksperimen pada seluruh dataset, sehingga hasil
importance bersifat eksploratif.

## Keterbatasan dan interpretasi

- Hanya ada 157 catatan Tidak Diare, sehingga metrik kelas minoritas memiliki
  ketidakpastian dan dapat berubah pada sampel lain.
- Nested CV mengurangi optimisme akibat pemilihan parameter di lipatan yang
  sama, tetapi evaluasi tetap menggunakan satu dataset dan lima outer fold.
- Belum ada validasi eksternal pada fasilitas, periode, atau populasi lain.
- Nilai metrik bergantung pada kualitas label, fitur yang tersedia, preprocessing,
  seed, rancangan split, dan ambang keputusan.
- Salah tebak dapat mencerminkan masalah label atau data yang tidak direpresentasikan
  oleh fitur, bukan semata-mata perilaku model.
- Permutation importance bukan penjelasan individual atau bukti kausal.

Model ini adalah **alat bantu skrining, bukan diagnosis**. Hasilnya tidak boleh
menjadi satu-satunya dasar keputusan klinis.
