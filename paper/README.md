# Paper

Naskah jurnal Proyek Terintegrasi Data Analitik dan Data Science Kelompok 07, Institut Teknologi Del.

## Jurnal Target

| Atribut | Isi |
|---|---|
| Jurnal | JTIIK: Jurnal Teknologi Informasi dan Ilmu Komputer |
| Penerbit | Fakultas Ilmu Komputer (FILKOM), Universitas Brawijaya, Malang |
| ISSN | p-ISSN 2355-7699, e-ISSN 2528-6579 |
| DOI prefiks | 10.25126/jtiik |
| Peringkat | SINTA 2 terlihat pada screenshot profil SINTA yang diberikan 13 Desember 2026; nomor SK dan periode akreditasi terbaru belum terverifikasi |
| Jalur | B. Nasional (SINTA 1–3); peringkat yang terlihat memenuhi rentang, persetujuan dosen tetap diperlukan |
| Bahasa | Bahasa Indonesia, judul dan abstrak dwibahasa (Indonesia dan Inggris) |
| Format | A4, dua kolom (lebar kolom 7,5 cm, jarak 1 cm), Times New Roman 10 pt, spasi tunggal, maksimal 10 halaman |
| Gaya sitasi | Harvard (Anglia Ruskin): nama dan tahun di teks; daftar pustaka alfabetis tanpa nomor, nama penulis huruf kapital |
| Referensi | Internal: minimal 20, target 25. JTIIK: lebih dari 10, minimal 80% artikel jurnal. Draf v03: 26 sumber, 21 artikel jurnal (80,77%) |
| Similarity | Batas kelompok maksimal 15%; batas resmi JTIIK `BELUM DIKONFIRMASI` |
| Biaya publikasi | Sampai Rp1.000.000 (menurut DOAJ); cek ulang di situs JTIIK sebelum submit |
| Pengiriman | Melalui situs https://jtiik.ub.ac.id |

Rincian lengkap ada di [`jurnal-target.md`](jurnal-target.md).

## Struktur Folder

```text
paper/
├── README.md
├── jurnal-target.md
├── checklist-author-guidelines.md
├── kerangka-naskah.md
├── template/
│   ├── JTIIK-Paper-Template.docx
│   ├── JTIIK-Pernyataan-Etika-Publikasi.doc
│   └── JTIIK-Perjanjian-Hak-Cipta.doc
├── draf/
│   └── naskah-vNN.docx
├── draf-lengkap.docx
├── naskah-final.docx
├── figures/
│   ├── fig-NN-deskripsi.png
│   └── tab-NN-deskripsi.csv
├── referensi/
│   ├── referensi.bib
│   └── daftar-rujukan.md
├── similarity/
│   └── laporan-similarity-vNN.pdf
├── bukti-verifikasi/
│   └── sinta-jtiik-YYYY-MM-DD.png
└── submission/
    └── bukti-submission-YYYY-MM-DD.png
```

| Lokasi | Isi | Minggu |
|---|---|---|
| `jurnal-target.md` | Lembar Jurnal Target | 3 |
| `checklist-author-guidelines.md` | Checklist kepatuhan pedoman penulisan JTIIK | 15 |
| `kerangka-naskah.md` | Kerangka bagian naskah, sumber data, dan gambar/tabel | 3 |
| `template/` | Template resmi JTIIK dan surat pernyataan penulis | 3 |
| `draf/` | Draf kerja per putaran revisi | 5–12 |
| `draf-lengkap.docx` | Draf lengkap untuk review dosen | 13 |
| `naskah-final.docx` | Naskah final siap submit | 15 |
| `figures/` | Gambar dan tabel yang diekspor dari notebook | 10 |
| `referensi/` | Ekspor BibTeX dari Zotero atau Mendeley dan daftar tautan rujukan | 3 |
| `similarity/` | Laporan cek similarity | 14 |
| `bukti-verifikasi/` | Tangkapan layar peringkat jurnal di SINTA | 3 |
| `submission/` | Bukti submission ke JTIIK | 15 |

## Aturan Penamaan

| Jenis | Pola | Contoh |
|---|---|---|
| Draf kerja | `draf/naskah-vNN.docx` | `draf/naskah-v03.docx` |
| Gambar | `figures/fig-NN-deskripsi.png` | `figures/fig-01-kunjungan-diare-umur-kuartal.png` |
| Tabel | `figures/tab-NN-deskripsi.csv` | `figures/tab-03-perbandingan-model.csv` |
| Similarity | `similarity/laporan-similarity-vNN.pdf` | `similarity/laporan-similarity-v05.pdf` |
| Bukti | `<jenis>-jtiik-YYYY-MM-DD.<ext>` | `bukti-verifikasi/sinta-jtiik-2026-12-09.png` |

## Alur Kerja

1. Unduh template resmi JTIIK dari https://jtiik.ub.ac.id ke `template/`.
2. Salin template menjadi `draf/naskah-v01.docx`.
3. Kerjakan satu bagian naskah per Issue dan per branch.
4. Ekspor gambar dan tabel dari notebook ke `figures/`, lalu sisipkan ke naskah.
5. Naikkan nomor versi draf setiap selesai satu putaran revisi.
6. Simpan draf lengkap Minggu 13 sebagai `draf-lengkap.docx`.
7. Simpan naskah final Minggu 15 sebagai `naskah-final.docx`.

## Progres

| Bagian | Minggu | Penanggung jawab | Selesai |
|---|---|---|---|
| Lembar jurnal target | 3 | | 0% |
| Referensi awal | 3 | Febri Silaen | v03: 26 sumber; review teks lengkap masih diperlukan |
| Tinjauan pustaka | 4 | | 0% |
| Pendahuluan | 5 | Febri Silaen | draf v01 |
| Metodologi: data | 6 | Febri Silaen | draf v01 |
| Metodologi: pipeline dan pemodelan | 7 | Febri Silaen | draf v01 |
| Pendahuluan dan Metodologi draf 1 | 8 | Febri Silaen | draf v01 |
| Desain eksperimen | 9 | | 0% |
| Tabel dan gambar hasil | 10 | | 0% |
| Hasil | 11 | | 0% |
| Pembahasan | 12 | | 0% |
| Draf lengkap | 13 | | 0% |
| Revisi dan similarity | 14 | | 0% |
| Naskah final dan submission | 15 | | 0% |

## Riwayat M10 — Phase 10.8 (naskah v02)

Draf [naskah-v02.docx](draf/naskah-v02.docx) telah disusun dari artefak dataset final dan pengguna melaporkan telah memeriksa tampilan seluruh empat halaman. `naskah-v01.docx` dipertahankan. Sebelas pengujian sintetis Phase 10.5 dilaporkan lulus; tidak ada pengujian ulang, pelatihan model, perubahan dataset, atau perubahan preprocessing pada Phase 10.8.

Hasil yang dicantumkan dalam draf:

- 1.030 pencatatan: 873 berlabel Diare dan 157 Tidak Diare. Satu baris diperlakukan sebagai pencatatan, bukan individu unik.
- Tabel agregat karakteristik dan faktor-status tersedia. Statistik umur dan tabel faktor makanan tidak dilaporkan karena suppression; grafik umur tidak digunakan sebagai hasil penelitian.
- Schema aktual berisi 21 kolom, sedangkan schema kanonis menetapkan 26 kolom.
- Lingkungan dependency statistik dicatat dalam naskah.

Keterbatasan dan tindak lanjut:

- **Evaluasi model:** artefak tidak mencatat hash SHA-256 input. Keterkaitan metrik dengan versi byte dataset final belum terverifikasi; hasil model bukan kesimpulan kinerja final.
- **Schema:** perbedaan 21/26 kolom belum direkonsiliasi dengan penanggung jawab preprocessing.
- **Data dan etika:** provenance, periode, kerangka sampling, keterwakilan, definisi label, izin penggunaan, dan persetujuan etik belum dikonfirmasi.
- **Privasi dan definisi:** umur/kelompok umur disupresi; batas umur tepat 60 bulan belum dikonfirmasi. Pemetaan label imunisasi Ya/Tidak juga perlu diklarifikasi.
- **Inferensi:** p-value yang tersedia nominal dan belum dikoreksi untuk pengujian berganda; independensi antarobservasi belum terverifikasi. Komposisi pencatatan bukan prevalensi populasi dan asosiasi bukan sebab-akibat.
- **Referensi:** tersedia 14 rujukan, kurang 6 dari minimum proyek 20. Jangan menambah rujukan tanpa verifikasi.
- **Kesiapan publikasi:** template dan ketentuan jurnal terkini, persetujuan dosen, serta kelengkapan submission masih perlu dituntaskan. Draf belum dinyatakan siap submit.

## Ketentuan

- Angka dalam naskah sama dengan hasil kode di repositori dan aplikasi.
- Setiap referensi diperiksa langsung dan DOI dapat dibuka.
- Daftar pustaka hanya memuat sumber yang benar-benar dirujuk di naskah.
- Penulis terdiri atas seluruh anggota kelompok dan dosen pengampu, tanpa gelar akademik. Penulis pertama dan korespondensi: Febri Silaen.
- Naskah memuat pernyataan ketersediaan data, izin penggunaan data, dan pengungkapan penggunaan alat bantu AI sesuai kebijakan jurnal.
- Naskah hanya disubmit setelah versi final disetujui dosen.
- Pergantian jurnal target dari MALCOM ke JTIIK perlu persetujuan dosen.
## Status revisi naskah v03 (13 Desember 2026)

Naskah `draf/naskah-v03.docx` menggantikan isi draf kerja untuk putaran review berikutnya; v02 tetap dipertahankan sebagai riwayat. Catatan editorial tentang kekurangan enam referensi pada v02 tidak lagi menjadi bagian daftar pustaka naskah. Bibliografi kerja sekarang memuat 26 rujukan, termasuk 21 artikel jurnal (80,77%); seluruh 26 sumber dirujuk dalam draf. Artikel primer Benjamini dan Hochberg (1995) ditambahkan sebagai dasar metode statistik, sedangkan tahun penerbitan laporan SKI 2023 dikoreksi menjadi 2024 berdasarkan katalog resmi BKPK.

### Keterlacakan hasil

- Dataset SHA-256: `e96ed5b9607bffd643df66753b32575a4073c137430b5d2da4fde82c7f954df0` (sesuai kedua CSV agregat dan tiga JSON metrik yang diperiksa).
- Tabel 1: `paper/figures/tab-01-karakteristik.csv`.
- Tabel 2–3: `paper/figures/tab-02-faktor-vs-status.csv`; lima uji Pearson, Cramér's V dan BH dihitung ulang dari tabel silang agregat dan cocok dengan hasil generator.
- Tabel 4: `models/metrics/metadata_model.json` dan `models/metrics/nested_cv.json`.
- Tabel 5–6: `models/metrics/metrik_oof.json`; recall, precision, F1 dan jumlah observasi cocok dengan matriks konfusi.
- Uji `test_angka_naskah.py` dilaporkan lulus 20/20 oleh anggota pada lingkungan lokal. Naskah v03 diperiksa secara visual pada tujuh halaman hasil render. Penyesuaian utama terhadap template resmi dilakukan pada commit ketiga K4; pemeriksaan format akhir submission masih diperlukan.
- Diagram alur dan arsitektur logis digambar ulang berdasarkan dokumentasi proyek dan audit, bukan salinan diagram asli dari `docs/diagrams/` atau bukti integrasi sistem.

### Tindak lanjut sebelum publikasi

- Konfirmasi nama/urutan penulis, kontribusi dosen pengampu, email korespondensi, dan judul dengan tim. Kata akut dihilangkan karena durasi gejala belum terverifikasi.
- Konfirmasi provenance, periode data, izin penggunaan dan persetujuan etik. Pertahankan batasan unit pencatatan, bukan individu unik; periksa definisi target, pemetaan imunisasi, urutan waktu fitur, dan risiko leakage. Sel kecil umur tidak ditampilkan. Audit privasi lintas artefak belum selesai.
- Rekonsiliasi skema 21 kolom dan skema kanonis 26 kolom serta perbedaan versi Python pada model card (3.12.10) dan metadata eksperimen (3.14.7). Naskah mengikuti metadata sambil mencatat ketidakpastian.
- Cocokkan diagram logis dengan `docs/diagrams/` dan hasil pengujian warehouse/API. Tidak ada klaim validasi integrasi maupun validasi eksternal baru.
- Periksa teks lengkap referensi dan metadata yang berbeda antarindeks (khususnya Tohir dkk.), erratum, dan pedoman sitasi final; 26 kutipan telah dipetakan ke bibliografi kerja, bukan bukti verifikasi teks penuh semua sumber.
- Gunakan template resmi JTIIK, simpan bukti akreditasi terbaru, konfirmasi kebijakan AI dan etika, dan lakukan similarity dengan layanan kampus. Target internal <=15%, batas audit <=20%; belum ada hasil similarity. Jangan menyatakan naskah siap submit sebelum persetujuan dosen.

Sumber tambahan yang diverifikasi:
- https://onlinelibrary.wiley.com/doi/full/10.1111/j.2517-6161.1995.tb02031.x
- https://www.badankebijakan.kemkes.go.id/repositori/id/eprint/5539/

## Verifikasi JTIIK dan penyesuaian format v03 (13 Desember 2026)

- Profil SINTA yang diberikan anggota menampilkan SINTA 2. Nomor SK dan periode akreditasi terkini belum terkonfirmasi.
- Pedoman resmi serta ruang lingkup e-Healthcare dan Data Mining diperiksa pada situs JTIIK; lihat [jurnal-target.md](jurnal-target.md).
- Tiga dokumen resmi telah diunduh anggota; template artikel diperiksa, formulir pendamping belum ditandatangani.
- Format utama draf v03 diselaraskan dengan template: judul 12 pt, isi/daftar pustaka 10 pt, abstrak Inggris miring, tabel dan caption 8 pt tanpa garis vertikal. Jumlah halaman hasil render 7, ukuran sekitar 158 KB. Seluruh teks paragraf, isi enam tabel, dan kedua diagram dipertahankan.
- Screenshot SINTA terbaca; tangkapan layar awal pedoman penulis dan ruang lingkup hanya memperlihatkan judul/bagian awal halaman, sehingga bukti visual isinya perlu dilengkapi.
- Header contoh penerbit (DOI, volume, tanggal dan SK lama) tidak disalin. Review akhir format rinci, identitas penulis/dosen, metadata rujukan, privasi/etik, versi anonim dan similarity masih terbuka. Tidak ada submission atau penerimaan jurnal.
