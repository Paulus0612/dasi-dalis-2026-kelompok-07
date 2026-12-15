CREATE TABLE Dim_Balita (
    balita_key INTEGER PRIMARY KEY,
    id_balita TEXT NOT NULL UNIQUE,
    jenis_kelamin TEXT
);

CREATE TABLE Dim_Wilayah (
    wilayah_key INTEGER PRIMARY KEY,
    kabupaten TEXT,
    kecamatan TEXT
);

CREATE TABLE Dim_Waktu (
    waktu_key INTEGER PRIMARY KEY,
    tanggal TEXT,
    bulan INTEGER CHECK (bulan IS NULL OR bulan BETWEEN 1 AND 12),
    tahun INTEGER
);

CREATE TABLE Dim_FaktorKesehatan (
    faktor_key INTEGER PRIMARY KEY,
    sumber_air TEXT,
    pengelolaan_air TEXT,
    cuci_tangan TEXT,
    imunisasi_rotavirus TEXT,
    jenis_makanan TEXT
);

CREATE TABLE Fact_ObservasiBalita (
    observasi_key INTEGER PRIMARY KEY,
    balita_key INTEGER NOT NULL,
    wilayah_key INTEGER NOT NULL,
    waktu_key INTEGER NOT NULL,
    faktor_key INTEGER NOT NULL,
    umur_bulan INTEGER,
    bb_kg REAL,
    tb_cm REAL,
    frekuensi_makan INTEGER,
    frekuensi_bab INTEGER,
    bentuk_feses TEXT,
    td TEXT,
    rr REAL,
    suhu REAL,
    spo2 REAL,
    status_diare INTEGER NOT NULL CHECK (status_diare IN (0, 1)),
    FOREIGN KEY (balita_key) REFERENCES Dim_Balita (balita_key),
    FOREIGN KEY (wilayah_key) REFERENCES Dim_Wilayah (wilayah_key),
    FOREIGN KEY (waktu_key) REFERENCES Dim_Waktu (waktu_key),
    FOREIGN KEY (faktor_key) REFERENCES Dim_FaktorKesehatan (faktor_key)
);
