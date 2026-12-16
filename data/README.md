# Data

Folder ini menyimpan CSV hasil preprocessing dan dokumentasi dataset proyek.

- `raw/` berisi workbook sumber pada instalasi lokal.
- `processed/` berisi CSV hasil transformasi yang digunakan loader SQLite.
- `documentation/` berisi [deskripsi dataset](documentation/deskripsi_dataset_diare_balita.md).

Proses ekspor preprocessing membuat `metadata/` saat menyimpan manifest dan audit.

## Batas penyimpanan

Tidak ada file dataset yang boleh di-commit jika ukurannya lebih dari 50 MB. Untuk dataset yang lebih besar, simpan di luar repository dan catat tautan serta prosedur pengambilannya pada dokumentasi dataset.

## Dataset dashboard

Impor lokal dari **Muat ke Dashboard** disimpan di `processed/warehouse.csv` dan `warehouse.db`. Keduanya diabaikan Git. Loader lokal dan opsi `--import-csv` untuk warehouse Railway yang kosong mengutamakan CSV tersebut saat tersedia. Untuk layanan Railway yang sudah menggunakan Atlas, ganti data melalui dashboard. Perubahan lokal tidak otomatis dikirim ke Atlas.

## Data latih model

Untuk menjalankan pipeline yang memerlukan data mentah, tempatkan workbook sumber yang diberikan tim di `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`. Workbook berisi 1.030 baris × 21 kolom pada sheet `Data Gabungan`. SHA-256 `e874a22ab57c51b5d3d4c63ba00283278159c62c8d2a506db13dc69082e9ade9`.

File `processed/dataset_diare_balita_final_clean.csv` adalah sumber pelatihan model yang tersimpan. Pertahankan isinya untuk mereproduksi metrik model. Data dashboard dapat memiliki label dan distribusi yang berbeda.

### Data latih dan uji untuk eksperimen

Jalankan `python -m models.kode.buat_data_train` dari root proyek untuk membuat ulang kedua CSV dari lipatan luar pertama nested CV (`StratifiedKFold`, 5 lipatan, `shuffle=True`, `random_state=42`).

| File | Baris | Diare | Tidak Diare |
|---|---:|---:|---:|
| [train.csv](processed/train.csv) | 824 | 698 | 126 |
| [test.csv](processed/test.csv) | 206 | 175 | 31 |

Kedua file memuat 15 fitur dari `models/kode/umum.py` dan label teks `Status Diare`. Pisahkan label dari fitur sebelum pelatihan. Nilai kosong dipertahankan agar pipeline mempelajari imputasi hanya dari data latih.

Gunakan `test.csv` untuk menguji model baru yang dilatih hanya dengan `train.csv`. Model tersimpan di `best_model.joblib` sudah dilatih dengan seluruh 1.030 baris, termasuk bagian uji ini.
