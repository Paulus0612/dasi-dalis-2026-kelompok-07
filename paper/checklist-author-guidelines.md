# Checklist Pedoman Penulis JTIIK

Status diperbarui pada Phase 10.8. `[x]` berarti pekerjaan selesai berdasarkan artefak atau konfirmasi yang tersedia; `[ ]` berarti masih perlu bukti atau tindak lanjut; `[~]` berarti sebagian selesai tetapi masih memiliki batasan. Item yang tidak diberi tanda tetap belum diverifikasi.

## Status K4 — Verifikasi template dan format v03 (13 Desember 2026)

Checklist berikut adalah status terkini untuk draf v03; bagian M10 di bawah dipertahankan sebagai riwayat v02, bukan status final.

- [x] Penerbit, identitas dan ruang lingkup e-Healthcare/Data Mining dicocokkan dengan situs JTIIK.
- [x] Screenshot profil SINTA menunjukkan SINTA 2; nomor SK dan masa berlaku belum terverifikasi.
- [x] Anggota melaporkan pengunduhan template, pernyataan etika publikasi dan perjanjian hak cipta; ketiganya terlihat pada status Git. Isi template artikel telah diperiksa.
- [ ] Bukti screenshot Author Guidelines memperlihatkan isi ketentuan serta screenshot Focus and Scope memperlihatkan e-Healthcare dan Data Mining; tangkapan awal masih belum lengkap.
- [x] Format utama v03 disesuaikan: A4, margin 3-3-2-2 cm, dua kolom 7,5 cm dengan jarak 1 cm, judul 12 pt, isi/daftar pustaka TNR 10 pt, tabel dan caption 8 pt tanpa garis vertikal, abstrak Inggris dan kata kunci miring.
- [x] Abstrak Indonesia 167 kata, Inggris 170 kata; masing-masing lima kata kunci.
- [x] Pemeriksaan render 7 halaman, ukuran di bawah 2 MB; teks paragraf, isi enam tabel, dan dua diagram tetap dipertahankan.
- [x] Bibliografi kerja 26 sumber, 21 jurnal (80,77%); jumlah dan rasio memenuhi target. Review teks lengkap tetap diperlukan.
- [x] Aturan submission DOCX dan double-blind diperiksa; versi anonim wajib dibuat sebelum pengiriman.
- [ ] Review akhir rincian format (termasuk gaya sitasi, persamaan, istilah asing dan identitas penulis), serta kecocokan tampilan di Word lokal.
- [ ] Konfirmasi nama dosen, kontribusi, email korespondensi, izin penggunaan data, persetujuan etik, provenance, kategori imunisasi dan privasi lintas artefak.
- [ ] Formulir etika dan hak cipta diperiksa dan ditandatangani oleh pihak berwenang sebelum submission.
- [ ] Laporan similarity nyata; target internal <=15%, batas audit <=20%; angka batas resmi belum diketahui.
- [ ] Persetujuan dosen, verifikasi biaya/kebijakan AI, dan kesiapan submission.

Sumber resmi: https://jtiik.ub.ac.id/index.php/jtiik/en/about/submissions dan https://jtiik.ub.ac.id/index.php/jtiik/en/about. Bukti akreditasi berdasarkan screenshot yang diberikan anggota. Draf v03 tidak dinyatakan siap submit.

## Riwayat M10 — Phase 10.8 (naskah v02)

### Selesai

- [x] Draf kerja [naskah-v02.docx](draf/naskah-v02.docx) dibuat; `naskah-v01.docx` dipertahankan.
- [x] Pengguna melaporkan pemeriksaan visual naskah-v02 pada seluruh empat halaman dan menyatakannya layak sebagai draf proyek.
- [x] Naskah menggunakan 1.030 pencatatan: 873 berlabel Diare dan 157 Tidak Diare. Unit analisis ditulis sebagai pencatatan, bukan individu unik.
- [x] Tabel karakteristik dan tabel faktor-status dibuat dari artefak agregat. Nilai kelompok umur dan tabel makanan tidak ditampilkan karena suppression; grafik umur tidak digunakan sebagai hasil penelitian.
- [x] Sebelas pengujian sintetis Phase 10.5 dilaporkan lulus. Pengujian tidak dijalankan ulang pada Phase 10.8.
- [x] Versi dependency statistik dicatat dalam naskah untuk reproduksibilitas.
- [x] Bagian metode, hasil, pembahasan, kesimpulan, dan keterbatasan disusun dengan pembatasan interpretasi: bukan prevalensi populasi dan bukan hubungan sebab-akibat.

### Belum selesai / perlu konfirmasi

- [x] Hash dataset pada metrik OOF diverifikasi terhadap CSV final dan tercatat pada `models/metrics/metadata_model.json` serta `models/metrics/metrik_oof.json`.
- [ ] Dataset memiliki 21 kolom aktual, sedangkan schema kanonis menetapkan 26 kolom. Rekonsiliasi dan konfirmasi PIC masih diperlukan.
- [ ] Provenance, periode, kerangka sampling, keterwakilan, definisi operasional label, izin penggunaan data, dan persetujuan etik masih perlu dikonfirmasi.
- [ ] Umur dan kelompok umur tidak dilaporkan karena suppression. Batas umur tepat 60 bulan belum dikonfirmasi; grafik umur tidak menjadi hasil publikasi.
- [ ] Pemetaan label imunisasi Ya/Tidak perlu dikonfirmasi.
- [ ] P-value faktor bersifat nominal dan belum dikoreksi untuk pengujian berganda; independensi antarobservasi belum terverifikasi.
- [ ] Daftar pustaka yang tersedia berjumlah 14; masih kurang 6 dari minimum proyek 20. Rujukan tambahan harus diverifikasi sebelum dicantumkan.
- [ ] Template resmi, persyaratan jurnal terkini, persetujuan dosen, dan kelengkapan submission belum terkonfirmasi. Naskah belum siap untuk dikirim.

Penyelesaian teknis M10 tidak mengubah dataset, preprocessing, atau model dan tidak berarti seluruh blocker publikasi telah diselesaikan.

## 1. Kesesuaian jurnal target

- [ ] Nama dan penerbit jurnal telah dicocokkan dengan situs resmi JTIIK.
- [ ] Ruang lingkup resmi mendukung topik penelitian.
- [ ] Alasan kesesuaian topik ditulis secara akurat.
- [ ] Status akreditasi atau indeksasi terbaru telah diverifikasi.
- [ ] Bukti SINTA tersimpan di `paper/bukti-verifikasi/`.
- [ ] Jalur submission nasional telah dikonfirmasi.
- [ ] Situs pengiriman telah dicocokkan dengan dokumentasi proyek.
- [ ] Ketentuan resmi telah dibedakan dari ketentuan internal kelompok.

## 2. Format dan template

- [ ] Template resmi JTIIK tersedia di `paper/template/`.
- [ ] Surat pernyataan resmi telah diperoleh.
- [x] Naskah menggunakan format A4.
- [x] Naskah menggunakan dua kolom dengan lebar dan jarak yang ditetapkan.
- [ ] Font Times New Roman 10 pt digunakan.
- [ ] Spasi tunggal digunakan.
- [x] Panjang draf saat pemeriksaan visual adalah empat halaman, tidak melebihi 10 halaman.
- [ ] Format tabel dan gambar sesuai template resmi.
- [ ] Ketentuan anonymous atau double-blind review telah diperiksa.

## 3. Judul dan identitas penulis

- [ ] Judul proyek telah disetujui dan konsisten di seluruh dokumen.
- [ ] Definisi operasional diare akut telah dikonfirmasi.
- [ ] Cakupan prediksi risiko telah dikonfirmasi.
- [ ] Nama seluruh penulis ditulis lengkap tanpa gelar akademik.
- [ ] Penulis pertama adalah Febri Silaen.
- [ ] Penulis korespondensi dan alamat email telah diperiksa.
- [ ] Identitas dummy pada naskah awal telah diganti atau diverifikasi.

## 4. Abstrak dan Abstract

- [ ] Latar belakang ditulis ringkas dan didukung bukti.
- [ ] Tujuan penelitian dinyatakan tepat.
- [ ] Sumber dan karakteristik dataset dijelaskan.
- [ ] Metode preprocessing dijelaskan.
- [ ] Metode analisis deskriptif dijelaskan.
- [ ] Metode klasifikasi dan validasi dijelaskan.
- [ ] Hasil berasal dari output yang tervalidasi.
- [ ] Kesimpulan tidak melampaui hasil.
- [x] Abstrak Indonesia dan Inggris konsisten pada tujuan, jumlah pencatatan, temuan yang dapat dilaporkan, dan batasan.
- [x] Angka deskriptif abstrak telah dicocokkan dengan tabel; hash metrik model terverifikasi pada `models/metrics/metadata_model.json`.

## 5. Kata kunci

- [ ] Kata kunci relevan dengan topik.
- [ ] Istilah yang digunakan konsisten dalam naskah.
- [ ] Jumlah dan format kata kunci sesuai template.

## 6. Pendahuluan

- [ ] Klaim beban diare didukung rujukan.
- [ ] Faktor gizi dibahas berdasarkan variabel yang tersedia.
- [ ] Faktor kesehatan keluarga dibahas berdasarkan variabel yang tersedia.
- [ ] Permasalahan penelitian dirumuskan secara jelas.
- [ ] Penelitian terdahulu relevan dan akurat.
- [ ] Research gap dibuktikan oleh tinjauan pustaka.
- [ ] Tujuan penelitian konsisten dengan judul dan metode.
- [ ] Kontribusi penelitian telah dibatasi pada hasil aktual.

## 7. Metode penelitian

- [ ] Desain penelitian dijelaskan.
- [ ] Dataset resmi disebut dengan path yang benar.
- [ ] Sheet atau sumber data dijelaskan.
- [ ] Unit observasi dijelaskan sebagai pencatatan, bukan individu unik.
- [ ] Cakupan wilayah dijelaskan tanpa klaim representativitas yang belum terbukti.
- [ ] Variabel penelitian lengkap dan konsisten.
- [ ] Metode preprocessing dijelaskan.
- [ ] Missing values diperlakukan dan dilaporkan.
- [ ] Variabel turunan dibedakan dari variabel sumber.
- [ ] Ketidaksesuaian schema 21/26 dikonfirmasi oleh PIC preprocessing.
- [ ] EDA direncanakan tanpa data individual.
- [ ] Uji statistik direncanakan sesuai asumsi.
- [ ] Koreksi uji berganda ditentukan sebelum pelaporan.
- [ ] Etika, izin, dan privasi data dijelaskan.

## 8. Hasil dan pembahasan

- [x] Karakteristik dataset berasal dari artefak agregat dataset final.
- [x] Distribusi Status Diare disajikan sebagai komposisi pencatatan.
- [ ] Distribusi kelompok umur menggunakan batas yang dikonfirmasi; statistik umur dan grafik tidak disajikan karena suppression.
- [x] Distribusi jenis kelamin dan wilayah disajikan dengan penyebut yang tersedia.
- [ ] Faktor gizi telah dianalisis dengan penyebut yang jelas.
- [ ] Faktor kesehatan keluarga telah dianalisis dengan penyebut yang jelas.
- [x] Hasil uji asosiasi ditafsirkan sebagai asosiasi.
- [x] Pembahasan tidak mengandung klaim sebab-akibat.
- [x] Pembahasan tidak mengandung klaim prevalensi populasi.
- [ ] Implikasi tidak melampaui data dan desain penelitian.
- [ ] Keterbatasan mencakup representativitas, missing, ketidakseimbangan, dan definisi target.

## 9. Tabel dan gambar

- [x] `paper/figures/tab-01-karakteristik.csv` berasal dari dataset final.
- [x] `paper/figures/tab-02-faktor-vs-status.csv` berasal dari tabel silang agregat.
- [ ] `paper/figures/fig-02-diare-per-kelompok-umur.png` tidak digunakan sebagai hasil karena keluaran umur disupresi.
- [x] Gambar EDA lama tidak digunakan sebagai hasil dataset final.
- [x] Setiap tabel mempunyai judul dan sumber yang dapat ditelusuri.
- [ ] Setiap gambar mempunyai judul, keterangan, dan sumber.
- [ ] Penomoran tabel dan gambar konsisten.
- [ ] Penyebut persentase disebutkan secara eksplisit.
- [ ] Tidak ada data kesehatan individual dalam tabel atau gambar.
- [x] Nilai yang dilaporkan pada tabel, abstrak, dan teks konsisten; umur dan grafik terkait tidak dilaporkan.

## 10. Evaluasi Machine Learning

- [ ] Algoritma yang dibandingkan adalah Logistic Regression, Random Forest, dan HistGradientBoosting.
- [ ] Tidak ada XGBoost yang disebut kecuali tersedia bukti eksperimen aktual.
- [ ] Strategi validasi adalah RepeatedStratifiedKFold 5 lipatan × 10 ulangan.
- [ ] Pipeline preprocessing berada di dalam validasi.
- [ ] F1 macro digunakan untuk pemilihan model sesuai artefak.
- [ ] Recall, precision, F1, dan ROC-AUC diperiksa per kelas.
- [~] Matriks klasifikasi berasal dari artefak evaluasi; tautan artefak ke versi dataset final belum terverifikasi.
- [ ] Ambang prediksi telah dicocokkan dengan artefak model.
- [ ] Model terbaik dicocokkan dengan hasil eksperimen.
- [ ] Peringkat model tidak didasarkan pada naskah lama.
- [ ] Keterbatasan validasi dan optimisme pemilihan hyperparameter telah dicatat.

## 11. Kesimpulan

- [x] Kesimpulan menjawab tujuan penelitian dalam batas hasil agregat yang tersedia.
- [ ] Kesimpulan ditulis setelah hasil aktual tersedia.
- [ ] Kesimpulan membedakan asosiasi deskriptif dan kinerja prediktif.
- [ ] Kesimpulan tidak menyatakan hubungan sebab-akibat.
- [ ] Kesimpulan tidak menyatakan prevalensi populasi.
- [ ] Implikasi dibatasi oleh keterbatasan dataset.

## 12. Kutipan dan daftar pustaka

- [ ] Gaya sitasi Harvard diterapkan secara konsisten.
- [ ] Nama dan tahun kutipan memiliki entri bibliografi.
- [ ] Daftar pustaka hanya memuat sumber yang benar-benar dirujuk.
- [ ] Daftar pustaka alfabetis tanpa nomor.
- [ ] Nama penulis ditulis sesuai ketentuan proyek.
- [ ] Jumlah referensi memenuhi minimum 20 (saat ini tersedia 14; kurang 6).
- [ ] Target 25 dipertimbangkan.
- [ ] Kekurangan referensi ditangani melalui Issue #42.
- [ ] Tidak ada referensi duplikat.
- [ ] Informasi bibliografi rujukan yang belum lengkap telah diperiksa.
- [ ] DOI atau tautan resmi dapat dibuka atau bukti verifikasi tersedia.
- [ ] `paper/referensi/referensi.bib` tidak berubah pada Phase 10.3.

## 13. Etika penelitian dan privasi data

- [ ] Izin penggunaan data telah dikonfirmasi.
- [ ] Sumber data telah didokumentasikan.
- [ ] UU atau ketentuan privasi yang relevan dicantumkan bila benar-benar berlaku.
- [x] ID pasien tidak ditampilkan.
- [ ] Tanggal diagnosis individu tidak ditampilkan.
- [ ] Rekam kesehatan individu tidak ditampilkan.
- [ ] Ambang penyembunyian sel kecil telah ditetapkan sebelum publikasi visual.
- [ ] Pernyataan ketersediaan data disusun sesuai izin.
- [ ] Penggunaan alat bantu AI dicantumkan sesuai kebijakan jurnal.

## 14. Validasi konsistensi angka

- [x] Hasil deskriptif berasal dari artefak dataset final; hash metrik model cocok dengan dataset final dan tercatat pada `models/metrics/metadata_model.json`.
- [ ] Angka 468 kunjungan tidak digunakan tanpa bukti relevansi dengan dataset final.
- [ ] Angka 385 balita tidak digunakan; unit observasi tidak disamakan dengan individu.
- [ ] Angka 486, 195, atau angka rekam medis lama tidak digunakan sebagai hasil final tanpa sinkronisasi.
- [ ] Jumlah baris dan kolom dicocokkan dengan artefak aktual.
- [ ] Distribusi status diare dicocokkan dengan data final.
- [ ] Missing values dicocokkan dengan ringkasan preprocessing.
- [ ] Metrik model dicocokkan dengan artefak eksperimen.
- [ ] Confusion matrix dicocokkan dengan metrik evaluasi.
- [ ] Nama algoritma konsisten dengan implementasi M8.
- [ ] Jumlah referensi konsisten dengan daftar pustaka.

## 15. Pencegahan leakage dan interpretasi

- [ ] Frekuensi BAB 24 jam tidak digunakan sebagai fitur prediksi.
- [ ] Bentuk feses tidak digunakan sebagai fitur prediksi.
- [ ] Fitur lain telah diperiksa terhadap target leakage.
- [ ] Ketersediaan fitur sebelum prediksi telah diperiksa.
- [ ] ID dan variabel penentu label tidak diperlakukan sebagai fitur.
- [ ] Proporsi dataset tidak disebut prevalensi populasi.
- [ ] Uji asosiasi tidak disebut hubungan sebab-akibat.
- [ ] Model disebut alat bantu skrining, bukan diagnosis.

## 16. Kesiapan submission

- [ ] Semua NEEDS CONFIRMATION telah ditindaklanjuti atau disetujui.
- [ ] Status akreditasi telah diverifikasi.
- [ ] Template resmi telah digunakan.
- [ ] Surat pernyataan telah dilampirkan.
- [ ] Similariy resmi telah diperiksa.
- [ ] Biaya publikasi telah dikonfirmasi.
- [ ] Bukti submission telah disiapkan.
- [ ] Naskah final telah disetujui dosen.
