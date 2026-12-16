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
