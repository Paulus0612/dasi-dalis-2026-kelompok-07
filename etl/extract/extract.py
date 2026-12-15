
from pathlib import Path

import pandas as pd
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "etl" / "config" / "config.yaml"


class ExtractionError(Exception):
    """Kesalahan ketika mengambil dataset sumber."""


def load_config():
    if not CONFIG_PATH.exists():
        raise ExtractionError(
            f"File konfigurasi tidak ditemukan: {CONFIG_PATH}"
        )

    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def resolve_raw_path(input_path):
    raw_dir = (PROJECT_ROOT / "data" / "raw").resolve()

    path = Path(input_path).expanduser()

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    path = path.resolve()

    # Pastikan sumber data hanya berasal dari data/raw.
    if not path.is_relative_to(raw_dir):
        raise ExtractionError(
            "Sumber dataset harus berada di dalam folder data/raw."
        )

    if not path.exists():
        raise ExtractionError(
            f"Dataset tidak ditemukan: {path}"
        )

    if not path.is_file():
        raise ExtractionError(
            f"Path bukan file: {path}"
        )

    return path


def extract_data():
    config = load_config()
    source = config.get("source", {})

    input_path = source.get("input")
    file_format = source.get("format")
    sheet_name = source.get("sheet_name")

    if not input_path:
        raise ExtractionError(
            "Path dataset belum dikonfigurasi."
        )

    source_path = resolve_raw_path(input_path)

    if file_format == "excel":
        if source_path.suffix.lower() not in {".xlsx", ".xls"}:
            raise ExtractionError(
                "Format konfigurasi Excel tidak sesuai dengan file."
            )

        df = pd.read_excel(
            source_path,
            sheet_name=sheet_name,
            engine="openpyxl"
        )

    elif file_format == "csv":
        if source_path.suffix.lower() != ".csv":
            raise ExtractionError(
                "Format konfigurasi CSV tidak sesuai dengan file."
            )

        df = pd.read_csv(source_path)

    else:
        raise ExtractionError(
            f"Format sumber tidak didukung: {file_format}"
        )

    if df.empty:
        raise ExtractionError(
            "Dataset sumber tidak memiliki baris data."
        )

    if df.columns.empty:
        raise ExtractionError(
            "Dataset tidak memiliki kolom."
        )

    if df.columns.duplicated().any():
        raise ExtractionError(
            "Dataset memiliki nama kolom duplikat."
        )

    print("=" * 55)
    print("EXTRACTION BERHASIL")
    print("=" * 55)
    print(f"Sumber       : {source_path}")
    print(f"Sheet        : {sheet_name}")
    print(f"Jumlah baris : {len(df)}")
    print(f"Jumlah kolom : {len(df.columns)}")
    print(f"Ukuran data  : {df.shape}")
    print("=" * 55)

    return df


if __name__ == "__main__":
    extract_data()
