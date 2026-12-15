import hashlib
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT_DIR / "data" / "processed" / "dataset_diare_balita_final_clean.csv"
MODEL_DIR = ROOT_DIR / "models"
EXPERIMENTS_DIR = MODEL_DIR / "experiments"
TRAINED_DIR = MODEL_DIR / "trained"
EVALUATION_DIR = MODEL_DIR / "evaluation"
METRICS_DIR = MODEL_DIR / "metrics"
TARGET_COLUMN = "Status Diare"
FORBIDDEN_FEATURES = (
    "Frekuensi BAB 24 jam",
    "Bentuk feses",
    "ID BALITA",
    "Kabupaten",
    "Tgl Diagnosa",
)
FEATURE_COLUMNS = (
    "Umur (bulan)",
    "Jenis Kelamin",
    "Kecamatan",
    "BB (kg)",
    "TB (cm)",
    "Jenis makanan dalam 24 jam terakhir",
    "Frekuensi makan dalam 24 jam terakhir",
    "Sumber Air",
    "Pengelolaan Air (Dimasak)",
    "Cuci tangan",
    "Imunisasi Rotavirus",
    "TD",
    "RR",
    "Suhu",
    "SpO2",
)
NUMERIC_FEATURES = (
    "Umur (bulan)",
    "BB (kg)",
    "TB (cm)",
    "Frekuensi makan dalam 24 jam terakhir",
    "RR",
    "Suhu",
    "SpO2",
)
CATEGORICAL_FEATURES = tuple(
    column for column in FEATURE_COLUMNS if column not in NUMERIC_FEATURES
)
TARGET_MAPPING = {"Tidak Diare": 0, "Diare": 1}


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        while block := file.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def assert_valid_features(feature_columns: tuple[str, ...] = FEATURE_COLUMNS) -> None:
    assert not set(feature_columns).intersection(FORBIDDEN_FEATURES), (
        "Kolom terlarang ditemukan di daftar fitur."
    )
    assert TARGET_COLUMN not in feature_columns, "Target tidak boleh menjadi fitur."
    assert len(feature_columns) == len(set(feature_columns)), (
        "Daftar fitur tidak boleh berisi kolom duplikat."
    )
    assert set(feature_columns) == set(FEATURE_COLUMNS), (
        "Daftar fitur harus sesuai dengan definisi fitur yang disetujui."
    )
    assert set(NUMERIC_FEATURES).union(CATEGORICAL_FEATURES) == set(FEATURE_COLUMNS)
    assert not set(NUMERIC_FEATURES).intersection(CATEGORICAL_FEATURES)


def load_dataset() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    assert_valid_features()
    if not DATA_PATH.is_file():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {DATA_PATH}")

    data = pd.read_csv(DATA_PATH)
    required_columns = set(FEATURE_COLUMNS) | set(FORBIDDEN_FEATURES) | {TARGET_COLUMN}
    missing_columns = required_columns.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Kolom dataset tidak lengkap: {sorted(missing_columns)}")

    target = data[TARGET_COLUMN].map(TARGET_MAPPING)
    if target.isna().any():
        unexpected = sorted(data.loc[target.isna(), TARGET_COLUMN].astype(str).unique())
        raise ValueError(f"Label target tidak dikenal: {unexpected}")

    features = data.loc[:, FEATURE_COLUMNS].copy()
    return data, features, target.astype("int64")


def build_preprocessor() -> ColumnTransformer:
    assert_valid_features()
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, list(NUMERIC_FEATURES)),
            ("categorical", categorical_pipeline, list(CATEGORICAL_FEATURES)),
        ],
        remainder="drop",
    )
