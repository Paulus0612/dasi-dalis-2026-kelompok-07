# Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga

## Proposal Proyek

## Latar belakang

Kejadian diare akut pada balita dapat dipengaruhi oleh faktor gizi, kondisi kesehatan keluarga, serta karakteristik lingkungan dan pelayanan kesehatan. Data yang tersedia perlu diproses secara konsisten agar dapat dianalisis, ditampilkan melalui dashboard, dan digunakan untuk mendukung skrining risiko tanpa menggantikan diagnosis tenaga kesehatan.

Proyek ini mengembangkan alur analitik dari data hasil preprocessing hingga warehouse, dashboard, dan model klasifikasi. Penyusunan proposal ini menjadi dasar untuk menyelaraskan ruang lingkup, metode, KPI, target model, jadwal, dan pembagian tugas tim.

## Rumusan masalah

- Faktor gizi dan kesehatan keluarga apa yang berkaitan dengan kejadian diare akut pada balita?
- Bagaimana data diproses dan disimpan agar dapat dianalisis secara konsisten?
- Bagaimana menyajikan KPI dan pola data melalui dashboard internal?
- Bagaimana membangun model klasifikasi yang tetap memperhatikan kinerja kelas minoritas?

## Tujuan

- Mengidentifikasi pola dan hubungan antara faktor gizi, kesehatan keluarga, serta kejadian diare akut pada balita.
- Membangun pipeline preprocessing, ETL, dan warehouse yang dapat direproduksi.
- Menyediakan dashboard internal untuk analitik dan pemantauan KPI.
- Mengembangkan model klasifikasi dengan evaluasi yang mencegah kebocoran target.
- Mendokumentasikan hasil, keterbatasan, dan tata kelola privasi data.

## Ruang lingkup

### Dalam ruang lingkup

- Data hasil preprocessing dan validasi kualitas.
- ETL ke SQLite beserta skema fakta dan dimensi.
- API Go untuk dashboard dan integrasi model.
- Dashboard React untuk analitik dan unggah data.
- Pelatihan, evaluasi, dan penyajian model klasifikasi.
- Dokumentasi data, KPI, model, dan proposal.

### Di luar ruang lingkup

- Diagnosis klinis atau keputusan terapi untuk pasien.
- Penggunaan data di luar lingkungan internal yang berizin.
- Generalisasi hasil ke populasi atau fasilitas di luar dataset yang tersedia.

## Data

Data utama berasal dari `data/processed/dataset_diare_balita_final_clean.csv`. Dataset diproses melalui validasi dan standardisasi sebelum dimuat ke `data/warehouse.db`.

Data berisi informasi kesehatan anak dan harus diperlakukan sebagai data sensitif. Repository bersifat privat, akses dibatasi, dan endpoint data hanya digunakan pada lingkungan internal.

## Metodologi

1. Memuat dan memvalidasi data hasil preprocessing.
2. Menentukan definisi KPI dan aturan validitas data.
3. Melakukan ETL ke skema fakta dan dimensi pada SQLite.
4. Menyediakan API Go untuk membaca warehouse dan meneruskan permintaan prediksi.
5. Mengembangkan dashboard React untuk visualisasi dan filter.
6. Melatih model klasifikasi dengan pipeline preprocessing yang berada di dalam setiap fold validasi.
7. Mengevaluasi model menggunakan validasi berulang dan nested cross-validation.
8. Mendokumentasikan model, metrik, keterbatasan, dan hasil utama.

## KPI

Definisi KPI mengikuti [Definisi KPI Dashboard Overview](../data-dictionary/dashboard-kpi-definitions.md), termasuk:

- Total catatan valid.
- Proporsi status diare.
- Kelengkapan data.
- Cakupan wilayah.
- Balita unik.

Implementasi KPI harus mengikuti aturan validitas, filter, dan denominator yang terdokumentasi pada dokumen acuan tersebut.

## Target model

- Recall kelas minoritas (`Tidak Diare`): target minimum ditentukan tim sebelum finalisasi model.
- F1 macro: target minimum ditentukan tim sebelum finalisasi model.
- Model dipilih dengan mempertimbangkan recall kelas minoritas, F1 macro, stabilitas antar fold, dan keterbatasan data.

Nilai target final harus dicatat sebelum evaluasi akhir agar tidak dipilih setelah melihat hasil.

## Jadwal

| Tahap | Periode | Output |
|---|---|---|
| Pemahaman dan validasi data | Minggu 1–7 | Data dictionary dan laporan kualitas |
| ETL dan warehouse | Minggu 8–9 | `data/warehouse.db` dan skema |
| Dashboard | Minggu 10–11 | Dashboard React dan API Go |
| Pemodelan dan evaluasi | Minggu 12–13 | Model, model card, dan metrik |
| Dokumentasi dan finalisasi | Minggu 14–15 | Proposal, hasil, dan laporan akhir |

## Pembagian peran

| Nama | NIM | Peran | Tanggung jawab utama |
|---|---|---|---|
| Jesica Napitupulu | 41424007 | APP / Deployment Engineer | Aplikasi web/mobile, API model, deployment, pengujian |
| Binsar Siregar | 41424038 | ML Engineer | Feature engineering, modelling, tuning, evaluasi, pemilihan model terbaik |
| Febri Silaen | 41424040 | Project Manager | Timeline, logbook mingguan, komunikasi dengan dosen, pembagian tugas |
| Paulus Manurung | 41424047 | Data Engineer | Akuisisi data, ETL, data warehouse/skema bintang, kualitas data |
| Johanna Tampubolon | 41424049 | Data Analyst / Viz Designer | EDA, desain dashboard, visualisasi advance, storytelling |
