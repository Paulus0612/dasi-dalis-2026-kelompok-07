from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "etl" / "config" / "config.yaml"
SCHEMA_PATH = PROJECT_ROOT / "app" / "preprocessing" / "schema.yaml"
CATEGORY_DICTIONARY_PATH = (
    PROJECT_ROOT / "app" / "preprocessing" / "category_dictionary.yaml"
)
IDENTIFIER_COLUMN = "ID BALITA"
TARGET_COLUMN = "Status Diare"
DIAGNOSIS_DATE_COLUMN = "Tgl Diagnosa"
MONTHS = {
    "januari", "februari", "maret", "april", "mei", "juni",
    "juli", "agustus", "september", "oktober", "november", "desember",
}


def resolve_path(value: str | Path) -> Path:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.is_file():
        raise FileNotFoundError(f"Konfigurasi tidak ditemukan: {CONFIG_PATH}")
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        contents = yaml.safe_load(file)
    if not isinstance(contents, dict):
        raise ValueError(f"Konfigurasi harus berupa mapping YAML: {CONFIG_PATH}")
    return contents


def load_yaml_mapping(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        contents = yaml.safe_load(file)
    if not isinstance(contents, Mapping):
        raise ValueError(f"Konfigurasi harus berupa mapping YAML: {path}")
    return contents


def load_dataset(
    config: Mapping[str, Any],
    input_override: str | Path | None = None,
) -> pd.DataFrame:
    source = config.get("source", {})
    input_value = input_override or source.get("input")
    if not input_value:
        raise ValueError("Path dataset belum dikonfigurasi.")

    input_path = resolve_path(input_value)
    raw_dir = (PROJECT_ROOT / "data" / "raw").resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {input_path}")

    if input_path.suffix.lower() == ".xlsx":
        if not input_path.is_relative_to(raw_dir):
            raise ValueError("Workbook sumber harus berada di folder data/raw.")
        dataframe = pd.read_excel(
            input_path,
            sheet_name=source.get("sheet_name"),
            engine="openpyxl",
        )
    elif input_path.suffix.lower() == ".csv":
        processed_dir = (PROJECT_ROOT / "data" / "processed").resolve()
        if not input_path.is_relative_to(processed_dir):
            raise ValueError("CSV hasil preprocessing harus berada di data/processed.")
        dataframe = pd.read_csv(
            input_path,
            encoding="utf-8-sig",
            keep_default_na=False,
            dtype={IDENTIFIER_COLUMN: "string"},
        )
        for column in dataframe.columns:
            blank_mask = dataframe[column].map(
                lambda value: isinstance(value, str) and not value.strip()
            )
            if bool(blank_mask.any()):
                dataframe.loc[blank_mask, column] = pd.NA
    else:
        raise ValueError("Input validation hanya menerima XLSX sumber atau CSV hasil.")

    if dataframe.empty:
        raise ValueError("Dataset sumber tidak memiliki baris data.")
    if dataframe.columns.empty:
        raise ValueError("Dataset tidak memiliki kolom.")
    if dataframe.columns.duplicated().any():
        raise ValueError("Dataset memiliki nama kolom duplikat.")
    return dataframe


def check_schema(
    dataframe: pd.DataFrame,
    required_columns: Sequence[str],
) -> dict[str, Any]:
    missing_columns = [
        column for column in required_columns if column not in dataframe.columns
    ]
    extra_columns = [
        column for column in dataframe.columns if column not in required_columns
    ]
    order_matches = list(dataframe.columns) == list(required_columns)
    return {
        "kolom_wajib": len(required_columns),
        "kolom_aktual": len(dataframe.columns),
        "kolom_hilang": missing_columns,
        "kolom_tambahan": extra_columns,
        "urutan_sesuai": order_matches,
        "sesuai": not missing_columns and not extra_columns and order_matches,
    }


def check_completeness(dataframe: pd.DataFrame) -> dict[str, Any]:
    result = {}
    for column in dataframe.columns:
        missing = int(dataframe[column].isna().sum())
        total = len(dataframe)
        result[column] = {
            "jumlah_kosong": missing,
            "jumlah_terisi": total - missing,
            "persentase_kosong": round(missing / total * 100, 2) if total else 0,
            "persentase_terisi": (
                round((total - missing) / total * 100, 2) if total else 0
            ),
        }
    return result


def check_uniqueness(
    dataframe: pd.DataFrame,
    identifier_column: str = IDENTIFIER_COLUMN,
) -> dict[str, int]:
    if identifier_column not in dataframe.columns:
        return {
            "duplikat_baris": int(dataframe.duplicated().sum()),
            "id_kosong": len(dataframe),
            "id_duplikat": 0,
            "id_unik": 0,
        }

    identifiers = dataframe[identifier_column]
    missing_mask = identifiers.isna() | (
        identifiers.astype("string").str.strip() == ""
    )
    non_missing = identifiers.loc[~missing_mask]
    return {
        "duplikat_baris": int(dataframe.duplicated().sum()),
        "id_kosong": int(missing_mask.sum()),
        "id_duplikat": int(non_missing.duplicated().sum()),
        "id_unik": int(non_missing.nunique()),
    }


def check_numeric_validity(
    dataframe: pd.DataFrame,
    numeric_columns: Sequence[str],
) -> dict[str, dict[str, Any]]:
    findings = {}
    for column in numeric_columns:
        if column not in dataframe.columns:
            findings[column] = {"kolom_tidak_ada": True}
            continue
        values = pd.to_numeric(dataframe[column], errors="coerce")
        non_numeric = dataframe[column].notna() & values.isna()
        findings[column] = {
            "nilai_non_numerik": int(non_numeric.sum()),
            "nilai_negatif": int((values.dropna() < 0).sum()),
            "minimum": float(values.min()) if values.notna().any() else None,
            "maksimum": float(values.max()) if values.notna().any() else None,
        }
    return findings


def check_categories(
    dataframe: pd.DataFrame,
    category_dictionary: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    findings = {}
    columns = category_dictionary.get("columns", {})
    if not isinstance(columns, Mapping):
        raise ValueError("Dictionary kategori harus berisi mapping columns.")

    for column, definition in columns.items():
        if column not in dataframe.columns:
            continue
        observed = definition.get("observed_categories", [])
        approved = definition.get("approved_categories", [])
        mappings = definition.get("approved_mappings", {})
        known_categories = set(observed) | set(approved)
        if isinstance(mappings, Mapping):
            known_categories.update(mappings)
            known_categories.update(mappings.values())
        if not known_categories:
            findings[column] = {
                "status": "not_catalogued",
                "nilai_tidak_terdaftar": None,
            }
            continue
        values = dataframe[column].dropna().astype(str).str.strip()
        findings[column] = {
            "status": "catalogued",
            "nilai_tidak_terdaftar": int((~values.isin(known_categories)).sum()),
            "jumlah_kategori_teramati": int(values.nunique()),
        }
    return findings


def _is_valid_diagnosis_date(value: Any) -> bool:
    if pd.isna(value) or isinstance(value, (date, datetime, pd.Timestamp)):
        return True
    text = str(value).strip()
    if not text:
        return True
    if re.fullmatch(r"[a-zA-Z]+(?:\s+\d{4})?", text):
        return text.split()[0].casefold() in MONTHS
    try:
        datetime.strptime(text, "%d/%m/%Y")
    except ValueError:
        return False
    return True


def check_diagnosis_date(dataframe: pd.DataFrame) -> dict[str, int]:
    if DIAGNOSIS_DATE_COLUMN not in dataframe.columns:
        return {"nilai_tidak_valid": len(dataframe)}
    invalid_count = sum(
        not _is_valid_diagnosis_date(value)
        for value in dataframe[DIAGNOSIS_DATE_COLUMN].tolist()
    )
    return {"nilai_tidak_valid": int(invalid_count)}


def check_target_distribution(dataframe: pd.DataFrame) -> dict[str, Any]:
    if TARGET_COLUMN not in dataframe.columns:
        return {
            "Diare": 0,
            "Tidak Diare": 0,
            "total": 0,
            "persentase_diare": 0,
            "persentase_tidak_diare": 0,
        }
    counts = dataframe[TARGET_COLUMN].value_counts(dropna=False)
    diare = int(counts.get("Diare", 0))
    tidak_diare = int(counts.get("Tidak Diare", 0))
    total = diare + tidak_diare
    return {
        "Diare": diare,
        "Tidak Diare": tidak_diare,
        "total": total,
        "persentase_diare": round(diare / total * 100, 2) if total else 0,
        "persentase_tidak_diare": (
            round(tidak_diare / total * 100, 2) if total else 0
        ),
    }


def build_report(
    dataframe: pd.DataFrame,
    dataset_name: str,
    required_columns: Sequence[str],
    identifier_column: str,
    numeric_columns: Sequence[str],
    category_dictionary: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "tanggal_run": datetime.now().astimezone().isoformat(timespec="seconds"),
        "nama_dataset": dataset_name,
        "jumlah_baris": int(len(dataframe)),
        "jumlah_kolom": int(len(dataframe.columns)),
        "schema": check_schema(dataframe, required_columns),
        "completeness": check_completeness(dataframe),
        "uniqueness": check_uniqueness(dataframe, identifier_column),
        "validitas_numerik": check_numeric_validity(
            dataframe,
            numeric_columns,
        ),
        "validitas_kategori": check_categories(
            dataframe,
            category_dictionary,
        ),
        "validitas_tanggal_diagnosa": check_diagnosis_date(dataframe),
        "distribusi_status_diare": check_target_distribution(dataframe),
    }


def evaluate_quality_gate(
    report: Mapping[str, Any],
    schema: Mapping[str, Any],
) -> dict[str, Any]:
    failures: list[str] = []
    warnings: list[str] = []

    if not report["schema"]["sesuai"]:
        failures.append("schema_mismatch")
    if report["uniqueness"]["id_kosong"]:
        failures.append("missing_identifier")
    if report["uniqueness"]["id_duplikat"]:
        failures.append("duplicate_identifier")
    if report["distribusi_status_diare"]["total"] != report["jumlah_baris"]:
        failures.append("missing_or_unknown_target")
    if report["validitas_tanggal_diagnosa"]["nilai_tidak_valid"]:
        failures.append("invalid_diagnosis_date")

    for column, metrics in report["validitas_numerik"].items():
        if metrics.get("nilai_non_numerik", 0):
            failures.append(f"non_numeric_value:{column}")

    for attribute in schema.get("attributes", []):
        column = attribute.get("original_name")
        if (
            attribute.get("required_field") is True
            and attribute.get("nullable_policy") != "nullable"
            and report["completeness"].get(column, {}).get("jumlah_kosong", 0)
        ):
            failures.append(f"missing_required_value:{column}")

    if report["uniqueness"]["duplikat_baris"]:
        warnings.append("duplicate_rows_retained")
    for column, metrics in report["validitas_kategori"].items():
        if metrics.get("nilai_tidak_terdaftar", 0):
            warnings.append(f"unlisted_category:{column}")
    for column in ("Kabupaten", "Kecamatan"):
        if report["completeness"].get(column, {}).get("jumlah_kosong", 0):
            warnings.append(f"missing_location:{column}")

    status = "FAIL" if failures else "WARNING" if warnings else "PASS"
    return {
        "status": status,
        "failure_count": len(failures),
        "warning_count": len(warnings),
        "failures": failures,
        "warnings": warnings,
    }


def build_summary_csv(report: Mapping[str, Any]) -> pd.DataFrame:
    rows = []
    for column, values in report["completeness"].items():
        for metric in ("jumlah_kosong", "persentase_kosong"):
            rows.append({
                "kategori": "completeness",
                "kolom": column,
                "metrik": metric,
                "nilai": values[metric],
            })
    for metric, value in report["uniqueness"].items():
        rows.append({
            "kategori": "uniqueness",
            "kolom": "-",
            "metrik": metric,
            "nilai": value,
        })
    for column, values in report["validitas_numerik"].items():
        for metric, value in values.items():
            rows.append({
                "kategori": "validitas_numerik",
                "kolom": column,
                "metrik": metric,
                "nilai": value,
            })
    for column, values in report["validitas_kategori"].items():
        rows.append({
            "kategori": "validitas_kategori",
            "kolom": column,
            "metrik": "nilai_tidak_terdaftar",
            "nilai": values["nilai_tidak_terdaftar"],
        })
    rows.append({
        "kategori": "validitas_tanggal_diagnosa",
        "kolom": DIAGNOSIS_DATE_COLUMN,
        "metrik": "nilai_tidak_valid",
        "nilai": report["validitas_tanggal_diagnosa"]["nilai_tidak_valid"],
    })
    for metric in ("Diare", "Tidak Diare", "total"):
        rows.append({
            "kategori": "distribusi_status_diare",
            "kolom": TARGET_COLUMN,
            "metrik": metric,
            "nilai": report["distribusi_status_diare"][metric],
        })
    return pd.DataFrame(rows)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validasi dataset preprocessing.")
    parser.add_argument(
        "--input",
        help=(
            "Workbook sumber di data/raw atau CSV hasil di data/processed "
            "(default: source.input dari konfigurasi)."
        ),
    )
    arguments = parser.parse_args(argv)

    config = load_config()
    schema = load_yaml_mapping(SCHEMA_PATH)
    category_dictionary = load_yaml_mapping(CATEGORY_DICTIONARY_PATH)
    input_value = arguments.input or config["source"]["input"]
    dataframe = load_dataset(config, arguments.input)
    required_columns = config["validation"]["required_columns"]
    numeric_columns = [
        attribute["original_name"]
        for attribute in schema["attributes"]
        if attribute["semantic_type"]
        in {"discrete_numeric", "measurement_numeric"}
    ]
    report = build_report(
        dataframe,
        Path(input_value).name,
        required_columns,
        schema["identifier_column"],
        numeric_columns,
        category_dictionary,
    )
    report["quality_gate"] = evaluate_quality_gate(report, schema)

    reports_config = config.get("reports", {})
    json_path = resolve_path(
        reports_config.get("json", "etl/reports/laporan_kualitas.json")
    )
    csv_path = resolve_path(
        reports_config.get("csv", "etl/reports/laporan_kualitas.csv")
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with json_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2, allow_nan=False)
    build_summary_csv(report).to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig",
    )

    print("=" * 60)
    print("VALIDASI KUALITAS DATA SELESAI")
    print("=" * 60)
    print(f"Dataset            : {report['nama_dataset']}")
    print(f"Jumlah baris       : {report['jumlah_baris']}")
    print(f"Jumlah kolom       : {report['jumlah_kolom']}")
    print(f"Kolom sesuai       : {report['schema']['sesuai']}")
    print(f"Baris duplikat     : {report['uniqueness']['duplikat_baris']}")
    print(f"ID kosong          : {report['uniqueness']['id_kosong']}")
    print(f"ID duplikat        : {report['uniqueness']['id_duplikat']}")
    print(f"Status Diare       : {report['distribusi_status_diare']['Diare']}")
    print(
        "Status Tidak Diare : "
        f"{report['distribusi_status_diare']['Tidak Diare']}"
    )
    print(
        "Tanggal tidak valid: "
        f"{report['validitas_tanggal_diagnosa']['nilai_tidak_valid']}"
    )
    print(f"Quality gate        : {report['quality_gate']['status']}")
    print(
        "Issue gate          : "
        f"{report['quality_gate']['failure_count']} FAIL, "
        f"{report['quality_gate']['warning_count']} WARNING"
    )
    print(f"Laporan JSON       : {json_path}")
    print(f"Laporan CSV        : {csv_path}")
    print("=" * 60)

    return 1 if report["quality_gate"]["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
