# ERD Data Warehouse

```mermaid
erDiagram
    Dim_Balita ||--o{ Fact_ObservasiBalita : "balita_key"
    Dim_Wilayah ||--o{ Fact_ObservasiBalita : "wilayah_key"
    Dim_Waktu ||--o{ Fact_ObservasiBalita : "waktu_key"
    Dim_FaktorKesehatan ||--o{ Fact_ObservasiBalita : "faktor_key"

    Dim_Balita {
        INTEGER balita_key PK
        TEXT id_balita UK
        TEXT jenis_kelamin
    }
    Dim_Wilayah {
        INTEGER wilayah_key PK
        TEXT kabupaten
        TEXT kecamatan
    }
    Dim_Waktu {
        INTEGER waktu_key PK
        TEXT tanggal
        INTEGER bulan
        INTEGER tahun
    }
    Dim_FaktorKesehatan {
        INTEGER faktor_key PK
        TEXT sumber_air
        TEXT pengelolaan_air
        TEXT cuci_tangan
        TEXT imunisasi_rotavirus
        TEXT jenis_makanan
    }
    Fact_ObservasiBalita {
        INTEGER observasi_key PK
        INTEGER balita_key FK
        INTEGER wilayah_key FK
        INTEGER waktu_key FK
        INTEGER faktor_key FK
        INTEGER umur_bulan
        REAL bb_kg
        REAL tb_cm
        INTEGER frekuensi_makan
        INTEGER frekuensi_bab
        TEXT bentuk_feses
        TEXT td
        REAL rr
        REAL suhu
        REAL spo2
        INTEGER status_diare
    }
```
