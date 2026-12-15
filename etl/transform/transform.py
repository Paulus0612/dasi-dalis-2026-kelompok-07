"""Read and verify the CSV produced by the preprocessing package."""

from __future__ import annotations

import pandas as pd

from etl.extract.extract import PROJECT_ROOT, load_config


def load_processed_data() -> pd.DataFrame:
    config = load_config()
    processed_path = config.get("output", {}).get("processed")
    if not processed_path:
        raise ValueError("Processed dataset path is not configured.")
    required_columns = config.get("validation", {}).get("required_columns", [])
    if not required_columns:
        raise ValueError("Processed dataset schema is not configured.")

    path = PROJECT_ROOT / processed_path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Processed dataset not found: {path}")

    dataframe = pd.read_csv(
        path,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype={required_columns[0]: "string"},
    )
    for column in dataframe.columns:
        blank_mask = dataframe[column].map(
            lambda value: isinstance(value, str) and not value.strip()
        )
        if bool(blank_mask.any()):
            dataframe.loc[blank_mask, column] = pd.NA
    return dataframe


def transform_data(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Verify the preprocessing output schema without repeating transformations."""
    config = load_config()
    expected_columns = config.get("validation", {}).get("required_columns", [])
    if list(dataframe.columns) != expected_columns:
        raise ValueError(
            "Processed dataset columns do not match the configured schema."
        )
    return dataframe.copy()


def run_transform() -> pd.DataFrame:
    dataframe = load_processed_data()
    transformed = transform_data(dataframe)
    print("Dataset preprocessing siap digunakan.")
    print(f"Jumlah baris : {len(transformed)}")
    print(f"Jumlah kolom : {len(transformed.columns)}")
    return transformed


if __name__ == "__main__":
    run_transform()
