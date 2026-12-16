# Naskah presentasi progres Kelompok 07

**Analisis Risiko Kejadian Diare Akut pada Balita Berdasarkan Faktor Gizi dan Kesehatan Keluarga**

Bimbingan dosen · 16 Desember 2026 · Durasi sekitar 12 menit termasuk demo, di luar sesi tanya jawab

[Buka aplikasi](https://dashboard-production-6568425a.up.railway.app/login) · [Laporan progres lengkap](LAPORAN_PEKERJAAN_DAN_RENCANA_2026-12-16.md) · [Panduan 25 visualisasi](../docs/architecture/DASHBOARD_GUIDE_PROGRESS_QA.md)

## Pembagian presentasi

| Urutan | Pembicara | Menu | Kontribusi yang dijelaskan | Waktu |
|---|---|---|---|---|
| 1 | **Jes** | Dashboard | Ringkasan data, indikator utama, filter dan akses aplikasi | 2 menit |
| 2 | **Johanna** | Data Visualization | Pemilihan grafik, pembacaan hasil dan perbaikan grafik imunisasi | 2 menit 30 detik |
| 3 | **Binsar** | Data Management | Pemeriksaan Excel, pembersihan, penggantian data dan warehouse | 2 menit |
| 4 | **Febri** | Prediction | Masukan model, simulasi prediksi, evaluasi dan keterbatasan | 3 menit |
| 5 | **Paulus** | Reports | Interpretasi laporan, PDF, CSV, rencana lanjutan dan penutup | 2 menit 30 detik |

**Cara menggunakan naskah** — Bacakan bagian kutipan. Teks bercetak miring adalah arahan untuk operator. Pembagian ini mengikuti menu yang dibawakan setiap anggota. Gunakan “saya” saat memandu demo dan “kami” saat menjelaskan pekerjaan bersama.

**Sebelum mulai** — Masuk ke aplikasi sebelum berbagi layar. Buka Dashboard dan pilih **Reset filter** bila ada filter aktif. Siapkan contoh sintetis di bagian Febri. Selama demo, hindari membuka data individu, membagikan kredensial, atau mengganti isi warehouse produksi.

---

## 1. Jes — Dashboard

*Buka Dashboard. Tunjukkan empat kartu indikator, lalu arahkan kursor ke komposisi status diare.*

> Selamat pagi, Bapak/Ibu. Kami dari Kelompok 07 akan memperlihatkan progres proyek analisis risiko diare akut pada balita berdasarkan faktor gizi dan kesehatan keluarga. Saya Jes. Saya akan membuka presentasi dengan menunjukkan bagaimana pengguna membaca kondisi data secara keseluruhan.
>
> Pada bagian Dashboard, kami merangkum informasi yang sebelumnya tersebar di banyak baris Excel. Ada empat indikator utama yang bisa langsung diperiksa, yaitu total catatan, kelengkapan tanggal diagnosis, rata-rata usia, dan rata-rata berat badan.
>
> Saat semua filter dibuka, ada **1.030 catatan dengan 1.030 ID unik**. Seluruh catatan memiliki tanggal diagnosis lengkap. Rata-rata usia yang tampil sekitar **20,8 bulan** dan rata-rata berat badan **9,6 kilogram**.
>
> Dari seluruh catatan tersebut, **567 berlabel Diare dan 463 berlabel Tidak Diare**. Jadi, sekitar 55 persen catatan dalam dataset ini berlabel Diare. Angka itu hanya menggambarkan data yang kami olah. Kami belum dapat menggeneralisasikannya ke seluruh populasi balita.

*Pilih filter **Jenis kelamin → Perempuan**. Tunjukkan perubahan Total Catatan menjadi **463**. Klik **Reset filter** dan pastikan jumlah kembali ke **1.030**.*

> Sebagai contoh, saat saya memilih Perempuan, jumlah catatan berubah menjadi 463. Pengguna juga bisa memilih wilayah, periode diagnosis, atau kelompok umur. Filter membantu kami menjawab pertanyaan yang lebih spesifik tanpa mengubah data yang tersimpan.
>
> Aplikasi ini sudah bisa diakses secara daring. React menampilkan antarmuka, sedangkan backend Go menghitung ringkasan dari data warehouse. Keduanya berjalan di Railway bersama layanan model Python.
>
> Setelah melihat gambaran umum, kita bisa menelusuri pola di balik angka tersebut. Saya persilakan Johanna menjelaskan bagian Data Visualization.

**Jika dosen bertanya mengapa angka 463 muncul dua kali**

> Jumlah catatan perempuan dan jumlah catatan Tidak Diare kebetulan sama. Keduanya menghitung variabel yang berbeda. Dalam kelompok perempuan, 243 catatan berlabel Diare dan 220 berlabel Tidak Diare.

---

## 2. Johanna — Data Visualization

*Buka **Data Visualization**. Perlihatkan lima submenu. Pilih **Antropometri & Pola Makan**, lalu tunjukkan grafik komposisi status diare menurut jenis makanan.*

> Terima kasih, Jes. Saya Johanna. Bagian yang saya jelaskan adalah bagaimana kami mengubah data menjadi grafik yang dapat digunakan untuk membandingkan kelompok.
>
> Proyek ini memiliki **25 visualisasi analitik**. Lima submenu yang bisa kita telusuri mencakup Profil dan Wilayah, Antropometri dan Pola Makan, Air, Higiene dan Imunisasi, Gejala dan Pemeriksaan, serta Kualitas Pencatatan.
>
> Contohnya, pada grafik jenis makanan, jumlah catatan setiap kelompok bisa berbeda. Karena itu, kami menampilkan batang bertumpuk yang masing-masing berjumlah 100 persen. Pengguna bisa membandingkan bagian yang berlabel Diare dalam setiap kelompok sambil tetap melihat berapa catatan yang menjadi dasar perhitungannya.

*Pilih **Air, Higiene & Imunisasi**. Gulir ke dua grafik imunisasi rotavirus. Tunjukkan label kategori, jumlah catatan dan keterangan di bawah grafik.*

> Salah satu perbaikan terbaru kami terlihat pada dua grafik ini. Sebelumnya, grafik hanya mengenali jawaban Ya dan Tidak, sedangkan Excel terbaru menggunakan Sudah dan Belum. Akibatnya, seluruh 1.030 catatan terlewat dan grafik tampak kosong.
>
> Kami memperbaiki cara aplikasi membaca kategori. Sekarang setiap label sumber dihitung terpisah. Jika dua format jawaban muncul bersama, aplikasi tetap mempertahankan keempat label agar maknanya tidak berubah.
>
> Pada grafik pertama, **376 dari 687** catatan dengan jawaban Sudah berlabel Diare, atau **54,7 persen**. Pada jawaban Belum, jumlahnya **191 dari 343**, atau **55,7 persen**. Selisihnya sekitar satu poin persentase. Dari perbandingan deskriptif ini saja, kami belum dapat menyimpulkan pengaruh imunisasi terhadap kejadian diare.
>
> Grafik kedua menjawab pertanyaan berbeda. Di sini penyebutnya adalah jumlah catatan pada setiap kelompok umur. Contohnya, pada umur 6 sampai 11 bulan, 144 dari 201 catatan menjawab Sudah, atau **71,6 persen**.
>
> Grafik umur menampilkan **1.027 catatan**. Kelompok usia 60 bulan berada di bawah ambang tampilan lima catatan, sehingga rinciannya disembunyikan. Semua observasi tetap tersimpan di warehouse.
>
> Selanjutnya, Binsar akan menjelaskan bagaimana data Excel diperiksa dan dimasukkan ke sistem sebelum digunakan oleh grafik.

**Jika dosen bertanya bagaimana tim memeriksa hasil grafik**

> Kami mencocokkan jumlah per kategori dengan hasil perhitungan dari data lokal. Kami juga menguji tampilan desktop dan ponsel dengan data simulasi yang mengikuti angka agregat tersebut. Pengujian frontend mencakup kedua format jawaban, kategori campuran, data kosong dan kelompok kecil.

[Cadangan tampilan dua grafik jika koneksi terputus](Grafik-Imunisasi-07.png)

---

## 3. Binsar — Data Management

*Buka **Data Management**. Tunjukkan **Ringkasan Dataset**, lalu buka **Data Import**. Cukup tunjukkan alurnya. Gunakan berkas sintetis jika ingin membuka pratinjau. Jangan klik **Muat ke Dashboard** pada produksi.*

> Terima kasih, Johanna. Saya Binsar. Pada bagian Data Management, saya akan menjelaskan perjalanan data dari Excel hingga siap digunakan oleh dashboard.
>
> File yang saat ini kami gunakan adalah **dataset_diare_balita_v.xlsx**. Isinya 1.030 observasi dan 21 kolom. Kolom tersebut mencakup ID, profil balita, wilayah, pola makan, kondisi lingkungan, pemeriksaan, dan status diare.
>
> Tahap pertama adalah membaca file dan mencocokkan nama kolom dengan struktur yang diperlukan. Tahap kedua adalah membersihkan isi data, misalnya menghapus spasi berlebih dan menyeragamkan penulisan kategori sumber air. Untuk file terbaru, kami juga memeriksa ID ganda, nilai kosong, tanggal diagnosis, dan label target. Pemeriksaan kualitas lokal berhasil tanpa kesalahan atau peringatan.
>
> Pada aplikasi, tombol **Jalankan preprocessing** menghasilkan pratinjau. Setelah hasilnya diperiksa, tombol **Muat ke Dashboard** digunakan untuk mengganti data aktif. Karena tombol itu memengaruhi seluruh pengguna, saat demo ini saya hanya menunjukkan langkahnya.

*Tunjukkan alur di bawah ini bila dosen ingin melihat hubungan penyimpanan data dengan dashboard.*

```text
Excel atau CSV → Pemeriksaan dan pembersihan → Pratinjau
                                               ↓
                                      Muat ke Dashboard
                                               ↓
                                MongoDB Atlas · 5 koleksi
                                               ↓
                             Salinan SQLite sementara → API Go → Dashboard
```

> Data produksi tersimpan di MongoDB Atlas, pada Cluster0 dengan nama database **dasi_dalis_07**. Kami menyusunnya dalam skema bintang. Satu koleksi fakta menyimpan observasi. Empat koleksi dimensi menjelaskan balita, wilayah, waktu dan faktor kesehatan.
>
> Kelima koleksi diganti dalam satu transaksi agar data lama dan baru tidak tercampur. Layanan Python memperbarui salinan sementara yang dibaca Go untuk menghitung indikator. MongoDB Compass digunakan untuk melihat database dari komputer yang memiliki akses.
>
> Penggantian data memperbarui dashboard. Model yang digunakan untuk prediksi tetap mengikuti hasil pelatihan sebelumnya. Untuk menjelaskan perbedaannya, saya persilakan Febri.

**Jika dosen bertanya mengapa file berisi 21 kolom sedangkan dashboard menerima 20**

> ID dipakai di backend untuk memeriksa keunikan dan menghubungkan tabel. API analitik mengirimkan 20 kolom ke antarmuka tanpa menyertakan ID balita.

---

## 4. Febri — Prediction

*Buka **Prediction → Modul Klasifikasi**. Siapkan isian di bawah sebelum presentasi agar tidak menghabiskan waktu. Seluruh nilai adalah contoh sintetis untuk menguji aplikasi.*

| Bagian formulir | Isian contoh |
|---|---|
| Profil balita | Umur 12 bulan, Perempuan, berat 9,5 kg, tinggi 75 cm, Kecamatan Tarutung |
| Pola makan | ASI + MPASI, frekuensi makan 4 kali dalam 24 jam |
| Sanitasi dan imunisasi | Sumber air Air PDAM, air dimasak Ya, cuci tangan Ya, imunisasi rotavirus Ya |
| Pengukuran klinis | TD 90/60, RR 28, suhu 37, SpO₂ 98 |

> Terima kasih, Binsar. Saya Febri. Di menu Prediction, saya akan memperlihatkan cara model menerima masukan, menghasilkan prediksi, dan bagaimana kami menilai kinerjanya.
>
> Model menggunakan **15 fitur**. Pengguna mengisi profil balita, pola makan, sanitasi, imunisasi, serta pengukuran yang tersedia. Formulir saat ini menerima usia 0 sampai 59 bulan. Untuk demonstrasi ini saya memakai contoh sintetis.
>
> Kami tidak memasukkan status diare sebagai fitur karena itulah label yang ingin diprediksi. Frekuensi BAB dan bentuk feses juga dikeluarkan untuk mengurangi kemungkinan model memperoleh jawaban dari variabel yang berkaitan langsung dengan penentuan label.

*Klik **Prediksi status**. Tunjukkan **Peluang diare** dan **Kelas**. Bacakan hasil di layar. Uji lokal dengan seluruh nilai contoh di atas menghasilkan sekitar **49,08%** dan kelas **Risiko rendah**.*

> Ketika saya menekan tombol prediksi, backend Go meneruskan masukan ke layanan Python melalui FastAPI. Model Random Forest menghitung skor dari kumpulan pohon keputusan. Aplikasi menggunakan ambang 50 persen untuk menentukan kelas yang tampil.
>
> Angka yang Bapak/Ibu lihat adalah skor untuk contoh yang saya masukkan. Angka itu berbeda dari ukuran kinerja model secara keseluruhan. Hasil ini hanya untuk demonstrasi skrining dan tidak dapat digunakan untuk menetapkan diagnosis.

*Buka **Prediction → Evaluasi Model**. Tunjukkan nama model, F1 macro dan metrik per kelas.*

> Tim membandingkan regresi logistik, Random Forest, dan HistGradientBoosting. Random Forest memperoleh F1 macro tertinggi dalam validasi silang berulang, yaitu **82,93 persen**. F1 mempertimbangkan ketepatan prediksi dan kemampuan menemukan anggota suatu kelas. Rata-rata makro memberi bobot yang sama kepada kelas Diare dan Tidak Diare.
>
> Ada satu batasan penting. Data pelatihan lama memiliki **873 label Diare dan 157 Tidak Diare**. Data dashboard terbaru berisi **567 dan 463**. Saat kami mencocokkan ID, kami menemukan 488 label berubah. Model lama tetap berjalan dan belum dilatih ulang. Karena itu, skor evaluasi yang tampil masih merujuk pada data pelatihan lama.
>
> Kami ingin meminta arahan mengenai verifikasi perubahan label dan rancangan evaluasi berikutnya. Sekarang saya persilakan Paulus menunjukkan bagaimana hasil analisis disajikan dalam laporan.

**Jika dosen bertanya mengapa dokumen juga memuat F1 macro 83,35%**

> Nilai 82,93 persen berasal dari validasi silang berulang untuk membandingkan model dan memilih parameter. Nilai 83,35 persen berasal dari validasi silang bersarang yang memisahkan pemilihan parameter dan pengujian pada lipatan luar. Keduanya merupakan evaluasi internal pada versi data lama. Keduanya juga berbeda dari metrik akurasi.

**Jika ditanya apakah Excel terbaru dapat langsung dipakai sebagai data uji independen**

> Semua ID pada Excel terbaru juga muncul pada data latih. Kami perlu memeriksa riwayat perubahan serta mencari observasi yang tidak digunakan saat pelatihan untuk menilai kemampuan model pada data independen.

---

## 5. Paulus — Reports dan penutup

*Buka **Reports**. Pastikan filter kembali ke semua data. Tunjukkan **Cakupan laporan**, **Gambaran umum dataset**, **Temuan pendukung**, dan **Catatan interpretasi**.*

> Terima kasih, Febri. Saya Paulus. Di bagian Reports, saya akan menunjukkan bagaimana hasil dari beberapa halaman analisis dirangkum menjadi satu laporan yang bisa ditinjau oleh dosen dan tim.
>
> Saya mulai dari cakupan laporan karena angka yang muncul bergantung pada filter. Di sini pengguna dapat memeriksa kabupaten, kecamatan, periode diagnosis, kelompok umur, dan jenis kelamin yang sedang dipilih.
>
> Saat semua data digunakan, laporan harus konsisten dengan halaman Dashboard yang ditunjukkan Jes. Totalnya 1.030 observasi, dengan 567 berlabel Diare dan 463 berlabel Tidak Diare. Kami juga menampilkan temuan pendukung beserta dasar perbandingannya agar pembaca dapat menelusuri asal kesimpulan.

*Pilih **Jenis kelamin → Perempuan**. Tunjukkan **463 observasi** pada pratinjau. Klik **Cetak / simpan PDF** bila ingin memperlihatkan pratinjau cetak, lalu batalkan. Tunjukkan tombol **Ekspor CSV** tanpa mengunduh data.*

> Perbedaan kedua pilihan ekspor ini penting. Jika saya menyimpan PDF sekarang, laporan mengikuti filter perempuan dan mencakup 463 observasi. Sementara itu, ekspor CSV dari menu Reports memuat seluruh 1.030 observasi tanpa ID balita. Penggunaannya dibatasi untuk kebutuhan internal yang berizin.

*Klik **Reset filter**. Tutup presentasi dengan rencana dan permintaan arahan.*

> Sampai tahap ini, kami sudah menghubungkan pengelolaan data, visualisasi, prediksi, dan laporan dalam satu aplikasi daring. Prioritas kami berikutnya adalah menelusuri perubahan 488 label, memeriksa konsistensi seluruh grafik, dan menyusun rencana evaluasi model bersama pembimbing.
>
> Kami ingin meminta arahan Bapak/Ibu mengenai tiga hal. Pertama, versi dataset mana yang sebaiknya dijadikan acuan naskah setelah audit label? Kedua, bagaimana sebaiknya kami memperlakukan observasi usia 60 bulan? Ketiga, data independen apa yang dapat kami gunakan untuk mengevaluasi model?
>
> Demikian progres dari Kelompok 07. Terima kasih atas waktu dan masukan Bapak/Ibu. Kami siap menunjukkan kembali bagian yang ingin dibahas lebih lanjut.

**Jika dosen bertanya bagaimana kesimpulan laporan dipilih**

> Laporan membandingkan proporsi Diare antar kategori dalam faktor yang sama. Untuk perbandingan utama, setiap kategori harus memiliki setidaknya 20 status valid dan lolos aturan tampilan. Selisih terbesar menjadi bahan penelusuran lanjutan. Analisis ini belum memperhitungkan semua faktor lain yang mungkin berpengaruh.

---

## Rencana tindak lanjut per pembicara

Berikut usulan untuk dua minggu setelah bimbingan. Tim dapat menyesuaikan jadwal setelah mendapat arahan dosen.

| Anggota | Minggu pertama | Minggu kedua | Bukti untuk bimbingan berikutnya |
|---|---|---|---|
| **Jes** | Cocokkan empat indikator Dashboard dengan API pada seluruh data dan satu filter. | Uji login, perubahan filter, pemuatan ulang, serta tampilan ponsel. | Tabel nilai harapan dan hasil aktual beserta bukti tampilan. |
| **Johanna** | Periksa penyebut, kategori dan kelompok kecil pada 25 visualisasi. | Cocokkan hasil grafik dengan hitung ulang dari warehouse dan revisi narasi yang kurang tepat. | Daftar pemeriksaan 25 grafik dan catatan perbaikan. |
| **Binsar** | Telusuri riwayat 488 perubahan label bersama pemilik data. | Catat versi yang disetujui dan uji pemulihan impor di lingkungan uji. | Catatan perubahan agregat, hasil validasi dan prosedur pemulihan. |
| **Febri** | Dokumentasikan versi data latih, batas usia dan metrik model aktif. | Susun rancangan uji dengan ID yang tidak bertumpang tindih. Pertahankan model aktif sampai ada keputusan tim. | Tabel perbandingan versi dan rancangan evaluasi untuk dosen. |
| **Paulus** | Cocokkan angka laporan dengan Dashboard untuk filter yang sama. | Periksa cakupan PDF, struktur ekspor CSV dan angka dalam draf artikel. | Contoh PDF agregat, daftar pemeriksaan ekspor dan revisi naskah. |

## Catatan cepat bila waktu presentasi dipersingkat

| Pembicara | Satu kalimat inti |
|---|---|
| Jes | “Dashboard kami sudah online dan merangkum 1.030 observasi yang dapat ditelusuri dengan filter.” |
| Johanna | “Setelah perbaikan kategori imunisasi, grafik status menghitung seluruh observasi dan grafik umur tetap melindungi kelompok kecil.” |
| Binsar | “Kami memeriksa 21 kolom sumber dan memuat data ke lima koleksi Atlas dalam satu transaksi.” |
| Febri | “Random Forest masih berjalan, sedangkan skor 82,93 persen berasal dari evaluasi data latih lama.” |
| Paulus | “PDF mengikuti filter, CSV memuat seluruh observasi tanpa ID, dan prioritas kami adalah memeriksa perubahan label bersama pembimbing.” |

### Bahan pendukung internal

- [Penjelasan backend dan model](../docs/architecture/BACKEND_AND_MODEL.md)
- [Kartu model dan hasil validasi](../models/model_card/model-card.md)
- [Struktur warehouse](../warehouse/ddl/schema.sql)
- [Contoh masukan pengujian API](../tests/test_api.py) — contoh demo di atas menggunakan pilihan imunisasi *Ya* agar dapat digunakan pada formulir lokal maupun online.
- [Aturan perbandingan pada laporan](../frontend/src/utils/reportEvidence.js)
