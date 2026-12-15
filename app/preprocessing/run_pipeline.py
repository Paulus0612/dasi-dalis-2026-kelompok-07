"""Run the existing preprocessing stages and export their results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

import pandas as pd
import yaml

from app.preprocessing import (
    classify_columns,
    clean_representations,
    load_workbook,
    profile_dataset,
    standardize_categories,
    verify_integrity,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = PROJECT_ROOT / "data" / "raw" / "dataset_diare_balita_FINAL_ID_ANK.xlsx"
SCHEMA_PATH = PROJECT_ROOT / "app" / "preprocessing" / "schema.yaml"
CATEGORY_DICTIONARY_PATH = (
    PROJECT_ROOT / "app" / "preprocessing" / "category_dictionary.yaml"
)
CSV_OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "processed" / "dataset_diare_balita_final_clean.csv"
)
XLSX_OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "processed" / "dataset_diare_balita_final_clean.xlsx"
)
SUMMARY_OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "processed" / "ringkasan_preprocessing.json"
)


def _load_yaml_mapping(path: Path) -> Mapping[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        contents = yaml.safe_load(file)
    if not isinstance(contents, Mapping):
        raise ValueError(f"Expected YAML mapping in {path}")
    return contents


def load_preprocessing_config() -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    return _load_yaml_mapping(SCHEMA_PATH), _load_yaml_mapping(CATEGORY_DICTIONARY_PATH)


def preprocess_dataframe(
    raw_dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    category_dictionary: Mapping[str, Any],
) -> dict[str, Any]:
    """Apply the project's preprocessing rules without writing output files."""
    classify_columns(raw_dataframe, schema, category_dictionary)
    numeric_columns = [
        attribute["original_name"]
        for attribute in schema["attributes"]
        if attribute["semantic_type"]
        in {"discrete_numeric", "measurement_numeric"}
    ]
    profile_dataset(
        raw_dataframe,
        schema,
        numeric_columns,
        category_dictionary=category_dictionary,
    )
    integrity_report = verify_integrity(
        raw_dataframe,
        schema["identifier_column"],
    )
    if integrity_report["technical_integrity_status"] == "FAIL":
        raise ValueError("Preprocessing integrity check failed; no output exported.")

    cleaned_dataframe, cleaning_audit = clean_representations(
        raw_dataframe,
        trim_strings=True,
        empty_to_missing=True,
        placeholder_rules={"TD": ["."]},
        schema=schema,
    )
    standardized_dataframe, standardization_audit = standardize_categories(
        cleaned_dataframe,
        category_dictionary,
    )
    if len(standardized_dataframe) != len(raw_dataframe):
        raise ValueError("Preprocessing changed the number of source rows.")
    if cleaning_audit["imputation_performed"]:
        raise ValueError("Preprocessing unexpectedly imputed missing values.")

    summary = {
        "jumlah_baris": int(len(standardized_dataframe)),
        "jumlah_kolom": int(len(standardized_dataframe.columns)),
        "missing_per_kolom": {
            str(column): int(count)
            for column, count in standardized_dataframe.isna().sum().items()
        },
        "schema_version": schema["schema_version"],
    }

    return {
        "dataframe": standardized_dataframe,
        "summary": summary,
        "integrity_status": integrity_report["technical_integrity_status"],
        "cleaning_changed_cells": cleaning_audit["actual_changed_cell_count"],
        "standardization_changed_cells": standardization_audit["actual_changed_cell_count"],
        "pending_mapping_observations": standardization_audit["pending_mapping_observation_count"],
    }


def run_preprocessing() -> dict[str, Any]:
    """Run preprocessing phases 3.1–3.6 and export CSV, XLSX, and JSON."""
    schema, category_dictionary = load_preprocessing_config()
    raw_dataframe, load_metadata, source_sha256 = load_workbook(
        SOURCE_PATH,
        sheet_name=schema["required_sheet"],
        expected_columns=schema["required_original_columns"],
        missing_policy=schema["missing_value_policy"],
        dtype_overrides=schema.get("dtype_overrides"),
    )
    result = preprocess_dataframe(raw_dataframe, schema, category_dictionary)
    standardized_dataframe = result["dataframe"]
    for output_path in (
        CSV_OUTPUT_PATH,
        XLSX_OUTPUT_PATH,
        SUMMARY_OUTPUT_PATH,
    ):
        output_path.parent.mkdir(parents=True, exist_ok=True)
    standardized_dataframe.to_csv(
        CSV_OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig",
    )
    standardized_dataframe.to_excel(
        XLSX_OUTPUT_PATH,
        index=False,
        engine="openpyxl",
    )
    with SUMMARY_OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(result["summary"], file, ensure_ascii=False, indent=2, allow_nan=False)

    return {
        **result,
        "source_sha256": source_sha256,
        "normalized_missing_cells": (
            load_metadata["missing_normalization_counts"]["total_cells_normalized"]
        ),
        "output_paths": {
            "csv": CSV_OUTPUT_PATH,
            "xlsx": XLSX_OUTPUT_PATH,
            "summary_json": SUMMARY_OUTPUT_PATH,
        },
    }


def main() -> dict[str, Any]:
    result = run_preprocessing()
    summary = result["summary"]
    print("=" * 60)
    print("PREPROCESSING SELESAI")
    print(f"Baris x kolom : {summary['jumlah_baris']} x {summary['jumlah_kolom']}")
    print(f"Schema        : {summary['schema_version']}")
    print(f"CSV           : {CSV_OUTPUT_PATH}")
    print(f"Excel         : {XLSX_OUTPUT_PATH}")
    print(f"Ringkasan JSON: {SUMMARY_OUTPUT_PATH}")
    print("=" * 60)
    return result


if __name__ == "__main__":
    main()
