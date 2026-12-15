# Deskripsi Dataset Diare Balita

## Gambaran Umum

Dataset ini merupakan dataset final proyek, tersimpan pada `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`, sheet `Data Gabungan`. Dataset memuat 1.030 baris observasi dan 21 kolom yang menggambarkan karakteristik balita, kondisi kesehatan, faktor lingkungan, serta status diare. Kolom target adalah `Status Diare`, dengan kategori `Diare` dan `Tidak Diare`.

Cakupan wilayah meliputi Kabupaten Toba dan Kabupaten Tapanuli Utara, dengan 37 kecamatan. Workbook ini adalah satu-satunya dataset proyek.

## Sumber dan Izin Data

- **Sumber data:** `<DIISI KELOMPOK>`
- **Izin penggunaan data:** `<DIISI KELOMPOK>`

## Anonimisasi

- Pengenal pada kolom `ID BALITA` menggunakan ID anonim berformat `ANK0001` (disimpan sebagai teks agar format dan nol di depan terjaga).
- ID digunakan sebagai pengenal record; ID bukan bukti bahwa record mewakili individu biologis unik.
- Informasi sumber dan izin penggunaan belum tersedia di repository dan perlu dilengkapi oleh kelompok.

## Kamus Data dan Nilai Kosong

Jumlah nilai kosong dihitung dengan pandas dari workbook final pada sheet `Data Gabungan`. Penghitungan menggunakan `isna()`; nilai placeholder teks seperti `.` tidak dihitung sebagai nilai kosong oleh pembacaan workbook ini.

| No. | Nama kolom | Tipe data | Satuan | Keterangan | Nilai kosong |
|---:|---|---|---|---|---:|
| 1 | `ID BALITA` | String | - | ID anonim record/balita; bukan bukti identitas biologis unik. | 0 |
| 2 | `Umur (bulan)` | Nullable integer (`Int64`) | Bulan | Usia dalam bulan; integer nonnegatif. | 0 |
| 3 | `Jenis Kelamin` | String/kategori | - | Jenis kelamin; kategori teramati `Laki-laki` dan `Perempuan`. | 0 |
| 4 | `Kabupaten` | String/kategori | - | Kabupaten; kategori teramati Tapanuli Utara dan Toba. | 26 |
| 5 | `Kecamatan` | String/kategori | - | Kecamatan; standardisasi nama memerlukan referensi wilayah resmi. | 13 |
| 6 | `BB (kg)` | Nullable float (`Float64`) | kg | Berat badan; nilai positif, batas klinis belum ditetapkan. | 0 |
| 7 | `TB (cm)` | Nullable float (`Float64`) | cm | Tinggi badan; nilai positif, batas klinis belum ditetapkan. | 0 |
| 8 | `Jenis makanan dalam 24 jam terakhir` | String/kategori | - | Jenis makanan yang dikonsumsi dalam 24 jam terakhir. | 0 |
| 9 | `Frekuensi makan dalam 24 jam terakhir` | Nullable integer (`Int64`) | Kali/24 jam | Frekuensi makan; integer nonnegatif. | 0 |
| 10 | `Sumber Air` | String/kategori | - | Sumber air yang digunakan; kategori air terlindungi dibedakan dari air sumur. | 0 |
| 11 | `Pengelolaan Air (Dimasak)` | String/kategori | - | Status apakah air dimasak; kategori teramati `Ya` dan `Tidak`. | 0 |
| 12 | `Cuci tangan` | String/kategori | - | Kategori praktik cuci tangan; nilai teramati `Ya` dan `Tidak`. | 0 |
| 13 | `Imunisasi Rotavirus` | String/kategori | - | Status imunisasi; kategori `Sudah`, `Belum`, `Ya`, dan `Tidak`; pemetaan `Ya/Tidak` masih pending konfirmasi. | 0 |
| 14 | `Frekuensi BAB 24 jam` | Nullable integer (`Int64`) | Kali/24 jam | Frekuensi buang air besar dalam 24 jam; integer nonnegatif. | 0 |
| 15 | `Bentuk feses` | String/kategori | - | Bentuk feses; kategori teramati `Cair`, `Lembek`, dan `Padat`. | 0 |
| 16 | `Tgl Diagnosa` | String sumber | - | Representasi tanggal diagnosis dari sumber: tanggal `dd/mm/yyyy`, nama bulan, atau kosong. | 121 |
| 17 | `TD` | String | mmHg (perlu konfirmasi sumber) | Tekanan darah majemuk, berupa dua komponen angka dipisahkan `/`; unit perlu konfirmasi. | 121 |
| 18 | `RR` | Nullable float (`Float64`; integer bila seluruh nilai valid integral) | Napas/menit (perlu konfirmasi) | Respiratory rate; batas kewajaran klinis dan unit perlu konfirmasi. | 121 |
| 19 | `Suhu` | Nullable float (`Float64`) | Celsius (perlu konfirmasi sumber) | Suhu tubuh; unit dan rentang klinis perlu konfirmasi. | 121 |
| 20 | `SpO2` | Nullable float (`Float64`) | Persen | Saturasi oksigen; domain teknis awal 0–100. | 121 |
| 21 | `Status Diare` | String/kategori | - | Target label asli; kategori `Diare` atau `Tidak Diare`. | 0 |

**Total nilai kosong:** 644 dari 21.630 sel. Nilai kosong klinis dipertahankan dan tidak diimputasi. Tipe, satuan, deskripsi, domain, serta aturan atribut mengikuti [data dictionary preprocessing](../../docs/data-dictionary/PREPROCESSING_DATA_DICTIONARY.md) dan [schema preprocessing](../../app/preprocessing/schema.yaml).
