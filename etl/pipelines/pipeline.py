"""Run preprocessing, validate its CSV output, and replace the SQLite table."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.preprocessing.run_pipeline import (
    CSV_OUTPUT_PATH,
    SOURCE_PATH as PREPROCESSING_SOURCE_PATH,
    run_preprocessing,
)
from etl.extract.extract import PROJECT_ROOT, extract_data, load_config, resolve_raw_path
from etl.load.load import load_star_schema
from etl.transform.transform import run_transform
from etl.validate import main as validate_main


def run_pipeline() -> dict[str, Any]:
    config = load_config()
    source_path = resolve_raw_path(config["source"]["input"])
    processed_path = (PROJECT_ROOT / config["output"]["processed"]).resolve()
    processed_dir = (PROJECT_ROOT / "data" / "processed").resolve()
    if not processed_path.is_relative_to(processed_dir):
        raise ValueError("Processed output must be located in data/processed.")
    if source_path != PREPROCESSING_SOURCE_PATH.resolve():
        raise ValueError("ETL and preprocessing source paths are not aligned.")
    if processed_path != CSV_OUTPUT_PATH.resolve():
        raise ValueError("ETL and preprocessing CSV output paths are not aligned.")

    extracted = extract_data()
    preprocessing_result = run_preprocessing()
    processed_dataframe = preprocessing_result["dataframe"]
    if list(extracted.columns) != list(processed_dataframe.columns):
        raise ValueError("ETL extraction and preprocessing loader schemas differ.")
    if len(extracted) != len(processed_dataframe):
        raise ValueError("ETL extraction and preprocessing loader row counts differ.")

    transformed_dataframe = run_transform()
    if len(transformed_dataframe) != len(processed_dataframe):
        raise ValueError("Processed CSV row count does not match the source.")
    validation_exit_code = validate_main(
        ["--input", str(processed_path.relative_to(PROJECT_ROOT))]
    )
    if validation_exit_code != 0:
        raise ValueError("Processed CSV failed validation; warehouse not loaded.")

    warehouse = config.get("warehouse", {})
    database_path = (PROJECT_ROOT / warehouse["database"]).resolve()
    load_result = load_star_schema(
        source_path=processed_path,
        database_path=database_path,
    )
    result = {
        "source": str(source_path),
        "processed_csv": str(processed_path),
        "source_rows": len(processed_dataframe),
        "source_columns": len(processed_dataframe.columns),
        "schema_version": preprocessing_result["summary"]["schema_version"],
        "load_status": load_result,
        "integrity_status": preprocessing_result["integrity_status"],
        "cleaning_changed_cells": preprocessing_result["cleaning_changed_cells"],
        "standardization_changed_cells": (
            preprocessing_result["standardization_changed_cells"]
        ),
        "pending_mapping_observations": (
            preprocessing_result["pending_mapping_observations"]
        ),
        "normalized_missing_cells": preprocessing_result["normalized_missing_cells"],
    }
    print("=" * 60)
    print("PIPELINE PREPROCESSING + ETL SELESAI")
    print(f"Baris dipertahankan: {result['source_rows']}")
    print(f"Schema             : {result['schema_version']}")
    print(f"CSV                : {processed_path}")
    print(
        f"SQLite             : {database_path} "
        f"({load_result['table']}, {load_result['rows_loaded']} rows)"
    )
    print("=" * 60)
    return result


def main() -> None:
    run_pipeline()


if __name__ == "__main__":
    main()
