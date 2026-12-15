# Preprocessing Data Dictionary

**Status:** Spesifikasi canonical; aturan klinis tertentu masih pending.  
**Penanggung jawab:** Paulus

## 1. Konvensi

- Workbook resmi dibaca dari `data/raw/dataset_diare_balita_FINAL_ID_ANK.xlsx`.
- Nama asli dipetakan secara exact ke nama canonical snake_case.
- 21 kolom canonical utama dipertahankan; lima kolom turunan menghasilkan total 26 kolom.
- Blank/whitespace dinormalisasi ke missing dengan kebijakan eksplisit. Teks `"nan"` tidak boleh muncul akibat konversi NA.
- Missing klinis tidak diimputasi.
- `status_diare_label` mempertahankan label sumber; `status_diare` adalah target numerik turunan.
- Allowed values/domain klinis yang belum dikonfirmasi berstatus pending; jangan menebak.

## 2. Schema 21 Atribut Utama

| No. | Nama asli | Canonical | Deskripsi ringkas | Tipe target | Satuan | Kategori | Nullable | Aturan/domain |
|---:|---|---|---|---|---|---|---|---|
| 1 | `ID BALITA` | `id_balita` | ID anonim record/balita; bukan bukti identitas biologis unik | String | - | Identifier | Tidak | Non-empty; cek uniqueness; pertahankan leading zero/format |
| 2 | `Umur (bulan)` | `umur_bulan` | Usia dalam bulan | Nullable integer | Bulan | Numerik diskrit | Tidak* | Integer nonnegatif; 60 bulan WARNING pending konfirmasi |
| 3 | `Jenis Kelamin` | `jenis_kelamin` | Jenis kelamin | String/category | - | Kategorikal | Tidak* | Aktual: `Laki-laki`, `Perempuan` |
| 4 | `Kabupaten` | `kabupaten` | Kabupaten | String/category | - | Wilayah | Ya | Aktual: Tapanuli Utara, Toba; 26 missing |
| 5 | `Kecamatan` | `kecamatan` | Kecamatan | String/category | - | Wilayah | Ya | 13 missing; ejaan/domain memakai referensi sah |
| 6 | `BB (kg)` | `bb_kg` | Berat badan | Nullable float | kg | Numerik pengukuran | Tidak* | Positif; batas klinis belum disetujui |
| 7 | `TB (cm)` | `tb_cm` | Tinggi badan | Nullable float | cm | Numerik pengukuran | Tidak* | Positif; batas klinis belum disetujui |
| 8 | `Jenis makanan dalam 24 jam terakhir` | `jenis_makanan_24_jam_terakhir` | Jenis makanan dalam 24 jam terakhir | String/category | - | Kategorikal | Tidak* | Domain aktual dicatat dari workbook; arti kategori sesuai dictionary terverifikasi |
| 9 | `Frekuensi makan dalam 24 jam terakhir` | `frekuensi_makan_24_jam_terakhir` | Frekuensi makan | Nullable integer | Kali/24 jam | Numerik diskrit | Tidak* | Integer nonnegatif |
| 10 | `Sumber Air` | `sumber_air` | Sumber air | String/category | - | Kategorikal | Tidak* | Mapping tercantum di §4 |
| 11 | `Pengelolaan Air (Dimasak)` | `pengelolaan_air_dimasak` | Air dimasak atau tidak | String/category | - | Kategorikal | Tidak* | Aktual: `Ya`, `Tidak` |
| 12 | `Cuci tangan` | `cuci_tangan` | Kategori praktik cuci tangan | String/category | - | Kategorikal | Tidak* | Aktual: `Ya`, `Tidak` |
| 13 | `Imunisasi Rotavirus` | `imunisasi_rotavirus` | Status imunisasi rotavirus | String/category | - | Kategorikal | Tidak* | Aktual: `Sudah`, `Belum`, `Ya`, `Tidak`; mapping pending |
| 14 | `Frekuensi BAB 24 jam` | `frekuensi_bab_24_jam` | Frekuensi BAB | Nullable integer | Kali/24 jam | Numerik diskrit | Tidak* | Integer nonnegatif |
| 15 | `Bentuk feses` | `bentuk_feses` | Bentuk feses | String/category | - | Kategorikal | Tidak* | Aktual: `Cair`, `Lembek`, `Padat` |
| 16 | `Tgl Diagnosa` | `tgl_diagnosa` | Nilai tanggal/bulan diagnosis sumber | String sumber/canonical | - | Temporal | Ya | Tanggal `dd/mm/yyyy`, nama bulan, atau missing |
| 17 | `TD` | `td` | Tekanan darah majemuk | String | mmHg (pending sumber) | Klinis majemuk | Ya | Dua komponen numerik dengan `/`; `.` menjadi NULL |
| 18 | `RR` | `rr` | Respiratory rate | Nullable integer bila bulat; selain itu sesuai schema yang disetujui | Napas/menit (konfirmasi) | Numerik pengukuran | Ya | Positif; kewajaran klinis pending |
| 19 | `Suhu` | `suhu` | Suhu tubuh | Nullable float | Celsius hanya jika sumber mengonfirmasi | Numerik pengukuran | Ya | Unit dan rentang klinis pending |
| 20 | `SpO2` | `spo2` | Saturasi oksigen | Nullable numeric | Persen | Numerik pengukuran | Ya | Domain teknis 0–100 |
| 21 | `Status Diare` | `status_diare_label` | Label target asli | String/category | - | Target label | Tidak* | Aktual: `Diare`, `Tidak Diare`; definisi akut pending |

`*` Tidak nullable pada kontrak awal untuk input baru/quality gate. Nilai missing yang ditemukan harus dipertahankan dan ditangani gate, bukan diimputasi. Pada dataset baseline, kolom wajib ini tidak missing.

## 3. Lima Kolom Turunan

| Kolom | Tipe | Definisi |
|---|---|---|
| `tanggal_lengkap` | Date nullable | Hasil parse hanya jika tanggal lengkap dan valid |
| `tahun` | Nullable integer | Tahun dari tanggal lengkap; tidak diturunkan dari nama bulan saja |
| `bulan` | Nullable integer | 1–12; dari tanggal lengkap atau nama bulan Indonesia |
| `presisi_waktu` | Category/string | `Tanggal lengkap`, `Bulan saja`, `Tidak diketahui` |
| `status_diare` | Nullable integer | `Diare=1`, `Tidak Diare=0`; target kosong/tidak dikenal adalah FAIL |

Tanggal kosong menghasilkan `tanggal_lengkap`, `tahun`, dan `bulan` NULL serta `presisi_waktu="Tidak diketahui"`. Jangan mengarang hari atau tahun. Expected output tepat 26 kolom.

## 4. Dictionary Kategori

### Sumber Air

Kategori aktual: `Air kemasan`, `Air sumur`, `Air sumur terlindungi`, `Air PDAM`, `Sumur`, `PDAM`, `Sumber air lainnya`.

Mapping yang disetujui:

- `Sumur -> Air sumur`
- `PDAM -> Air PDAM`
- `Air sumur terlindungi` tetap berbeda dari `Air sumur`.

### Jenis Makanan

Kategori yang teramati pada workbook: `ASI + MPASI`, `Nasi lembek + ikan`, `Nasi + sayur bayam`, `Roti + susu formula`, `Nasi tim + sayur`, `Bubur ayam`, `Bubur susu`, `ASI eksklusif`, `Nasi + tempe`, `ASI + pisang`, `Nasi/bubur + lauk`, `Susu formula + MPASI`, dan `ASI`. Daftar ini adalah nilai yang ditemukan, bukan penilaian kecukupan gizi atau domain klinis yang disahkan.

### Imunisasi Rotavirus

Kategori aktual: `Sudah`, `Belum`, `Ya`, `Tidak`.

Usulan `Ya -> Sudah` dan `Tidak -> Belum` **pending** sampai makna pertanyaan sumber dikonfirmasi.

### Wilayah

Standardisasi hanya dengan referensi kabupaten/kecamatan yang sah dan disetujui. Tidak ada fuzzy matching dan tidak menebak asal rumah sakit dari kabupaten.

### Target

Mapping teknis yang disetujui: `Diare -> 1`; `Tidak Diare -> 0`. Definisi klinis “diare akut” dan kategori yang tak dikenal tetap memerlukan verifikasi; unknown label menghasilkan FAIL.

## 5. Domain dan Profil Aktual untuk Regression Reference

Domain teknis awal:

- Umur dan frekuensi: integer nonnegatif.
- BB/TB/RR: positif.
- SpO2: 0–100.
- TD: dua komponen angka dipisahkan `/`.
- Suhu dan batas klinis: pending konfirmasi.
- Usia 60 bulan: WARNING pending konfirmasi.

Baseline profiling pada workbook resmi (bukan runtime limit):

| Atribut | Q1 | Q3 | Lower | Upper | IQR flags |
|---|---:|---:|---:|---:|---:|
| Umur | 9 | 30 | -22,5 | 61,5 | 0 |
| BB | 7,2 | 11,9 | 0,15 | 18,95 | 4 |
| TB | 68 | 85 | 42,5 | 110,5 | 6 |
| Frekuensi makan | 3 | 5 | 0 | 8 | 0 |
| Frekuensi BAB | 4 | 9 | -3,5 | 16,5 | 0 |
| RR | 22 | 30 | 10 | 42 | 38 |
| Suhu | 36,8 | 37,2 | 36,2 | 37,8 | 167 |
| SpO2 | 98 | 99 | 96,5 | 100,5 | 37 |

IQR flags adalah penanda statistik, bukan penilaian medis atau alasan penghapusan.

## 6. Pending Confirmation

1. Makna klinis dan kelayakan usia 60 bulan.
2. Definisi target “Status Diare” sebagai diare akut.
3. Unit serta batas kewajaran klinis untuk suhu, RR, TD, BB/TB.
4. Konfirmasi mapping imunisasi.
5. Sumber resmi untuk standardisasi kabupaten-kecamatan.
6. Konfirmasi apakah label status diare lengkap hanya terdiri dari dua nilai yang sudah ditemukan.
