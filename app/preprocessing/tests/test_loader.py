"""Synthetic unit tests for the Phase 3.1 workbook loader."""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from typing import Any, Sequence
from unittest.mock import patch

import pandas as pd
import yaml
from openpyxl import Workbook
from openpyxl import load_workbook as openpyxl_load_workbook

from app.preprocessing.loader import (
    ExcelErrorCellError,
    EmptyDatasetError,
    FormulaCellError,
    IdentifierRepresentationError,
    InputFileNotFoundError,
    InputPathIsDirectoryError,
    SourceChangedDuringLoadError,
    UnsupportedWorkbookFormatError,
    WorkbookReadError,
    WorkbookSchemaError,
    load_workbook,
)

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema.yaml"


def _read_schema() -> dict[str, Any]:
    with SCHEMA_PATH.open("r", encoding="utf-8") as schema_file:
        schema = yaml.safe_load(schema_file)
    if not isinstance(schema, dict):
        raise AssertionError("schema.yaml must contain a mapping.")
    return schema


SCHEMA = _read_schema()
EXPECTED_COLUMNS: list[str] = SCHEMA["required_original_columns"]
SHEET_NAME: str = SCHEMA["required_sheet"]
MISSING_POLICY: dict[str, str] = SCHEMA["missing_value_policy"]
DTYPE_OVERRIDES: dict[str, str] = SCHEMA["dtype_overrides"]


def _valid_row() -> list[Any]:
    return [
        "000123",
        12,
        "Laki-laki",
        "Toba",
        "Balige",
        9.0,
        76.0,
        "ASI + MPASI",
        4,
        "Air PDAM",
        "Ya",
        "Ya",
        "Sudah",
        3,
        "Cair",
        "21/07/2025",
        ".",
        24,
        37.0,
        98,
        "Diare",
    ]


def _write_workbook(
    path: Path,
    *,
    sheet_name: str = SHEET_NAME,
    headers: Sequence[Any] | None = None,
    rows: Sequence[Sequence[Any]] | None = None,
    additional_sheets: Sequence[str] = (),
) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    worksheet.append(list(EXPECTED_COLUMNS if headers is None else headers))
    for row in rows or ():
        worksheet.append(list(row))
    for extra_sheet in additional_sheets:
        workbook.create_sheet(extra_sheet)
    workbook.save(path)
    workbook.close()


class LoadWorkbookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temporary_directory.name)

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def _load(self, path: Path, **overrides: Any) -> tuple[pd.DataFrame, dict[str, Any], str]:
        arguments: dict[str, Any] = {
            "path": path,
            "sheet_name": SHEET_NAME,
            "expected_columns": EXPECTED_COLUMNS,
            "missing_policy": MISSING_POLICY,
            "dtype_overrides": DTYPE_OVERRIDES,
        }
        arguments.update(overrides)
        return load_workbook(**arguments)

    def test_valid_xlsx_workbook_returns_data_and_metadata(self) -> None:
        path = self.temp_path / "valid.xlsx"
        _write_workbook(path, rows=[_valid_row()])

        dataframe, metadata, source_hash = self._load(path)

        self.assertEqual(dataframe.shape, (1, 21))
        self.assertEqual(metadata["sheet_name"], SHEET_NAME)
        self.assertEqual(metadata["number_of_sheets"], 1)
        self.assertEqual(metadata["row_count"], 1)
        self.assertEqual(metadata["column_count"], 21)
        self.assertEqual(metadata["original_column_names"], EXPECTED_COLUMNS)
        self.assertEqual(metadata["loading_status"], "success")
        self.assertEqual(metadata["source_sha256"], source_hash)
        self.assertEqual(metadata["schema_version"], SCHEMA["schema_version"])

    def test_file_not_found(self) -> None:
        with self.assertRaises(InputFileNotFoundError):
            self._load(self.temp_path / "missing.xlsx")

    def test_path_is_directory(self) -> None:
        with self.assertRaises(InputPathIsDirectoryError):
            self._load(self.temp_path)

    def test_invalid_extension(self) -> None:
        path = self.temp_path / "not-a-workbook.csv"
        path.write_text("not an xlsx", encoding="utf-8")

        with self.assertRaises(UnsupportedWorkbookFormatError):
            self._load(path)

    def test_corrupted_workbook(self) -> None:
        path = self.temp_path / "corrupted.xlsx"
        path.write_bytes(b"not a zip workbook")

        with self.assertRaises(WorkbookReadError):
            self._load(path)

    def test_missing_required_sheet(self) -> None:
        path = self.temp_path / "wrong-sheet.xlsx"
        _write_workbook(path, sheet_name="Other", rows=[_valid_row()])

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_unexpected_additional_sheet(self) -> None:
        path = self.temp_path / "additional-sheet.xlsx"
        _write_workbook(
            path,
            rows=[_valid_row()],
            additional_sheets=["Peta ID"],
        )

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_blank_header(self) -> None:
        path = self.temp_path / "blank-header.xlsx"
        headers = list(EXPECTED_COLUMNS)
        headers[4] = "   "
        _write_workbook(path, headers=headers, rows=[_valid_row()])

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_duplicate_header(self) -> None:
        path = self.temp_path / "duplicate-header.xlsx"
        headers = list(EXPECTED_COLUMNS)
        headers[1] = headers[0]
        _write_workbook(path, headers=headers, rows=[_valid_row()])

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_header_order_mismatch_is_rejected(self) -> None:
        path = self.temp_path / "wrong-header-order.xlsx"
        headers = list(EXPECTED_COLUMNS)
        headers[1], headers[2] = headers[2], headers[1]
        _write_workbook(path, headers=headers, rows=[_valid_row()])

        with self.assertRaisesRegex(WorkbookSchemaError, "order"):
            self._load(path)

    def test_non_text_header_is_rejected(self) -> None:
        path = self.temp_path / "non-text-header.xlsx"
        headers = list(EXPECTED_COLUMNS)
        headers[1] = 123
        _write_workbook(path, headers=headers, rows=[_valid_row()])

        with self.assertRaisesRegex(WorkbookSchemaError, "must be text"):
            self._load(path)

    def test_missing_required_column(self) -> None:
        path = self.temp_path / "missing-column.xlsx"
        _write_workbook(
            path,
            headers=EXPECTED_COLUMNS[:-1],
            rows=[_valid_row()[:-1]],
        )

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_unexpected_extra_column(self) -> None:
        path = self.temp_path / "extra-column.xlsx"
        _write_workbook(
            path,
            headers=[*EXPECTED_COLUMNS, "Unexpected"],
            rows=[[*_valid_row(), "extra"]],
        )

        with self.assertRaises(WorkbookSchemaError):
            self._load(path)

    def test_empty_dataset(self) -> None:
        path = self.temp_path / "empty.xlsx"
        _write_workbook(path)

        with self.assertRaises(EmptyDatasetError):
            self._load(path)

    def test_identifier_is_preserved_as_string(self) -> None:
        path = self.temp_path / "string-id.xlsx"
        _write_workbook(path, rows=[_valid_row()])

        dataframe, _, _ = self._load(path)

        self.assertIsInstance(dataframe.loc[0, "ID BALITA"], str)

    def test_leading_zero_in_text_identifier_is_preserved(self) -> None:
        path = self.temp_path / "leading-zero.xlsx"
        _write_workbook(path, rows=[_valid_row()])

        dataframe, _, _ = self._load(path)

        self.assertEqual(dataframe.loc[0, "ID BALITA"], "000123")

    def test_numeric_identifier_is_rejected_as_ambiguous(self) -> None:
        path = self.temp_path / "numeric-id.xlsx"
        row = _valid_row()
        row[0] = 123
        _write_workbook(path, rows=[row])

        with self.assertRaises(IdentifierRepresentationError):
            self._load(path)

    def test_formula_in_identifier_is_rejected_without_exposing_formula(self) -> None:
        path = self.temp_path / "formula-id.xlsx"
        row = _valid_row()
        row[0] = "=1+2"
        _write_workbook(path, rows=[row])

        with self.assertRaises(IdentifierRepresentationError) as context:
            self._load(path)

        self.assertNotIn("=1+2", str(context.exception))
        self.assertIn("ID BALITA", str(context.exception))
        self.assertIn("1 cell(s)", str(context.exception))

    def test_formula_in_non_identifier_column_is_rejected(self) -> None:
        path = self.temp_path / "formula-cell.xlsx"
        row = _valid_row()
        row[5] = "=1+2"
        _write_workbook(path, rows=[row])

        with self.assertRaises(FormulaCellError) as context:
            self._load(path)

        message = str(context.exception)
        self.assertIn("BB (kg)", message)
        self.assertIn("1", message)
        self.assertNotIn("=1+2", message)

    def test_excel_error_in_non_identifier_column_is_rejected(self) -> None:
        path = self.temp_path / "excel-error-cell.xlsx"
        _write_workbook(path, rows=[_valid_row()])
        workbook = openpyxl_load_workbook(path)
        workbook[SHEET_NAME].cell(row=2, column=6).value = "#N/A"
        workbook[SHEET_NAME].cell(row=2, column=6).data_type = "e"
        workbook.save(path)
        workbook.close()

        with self.assertRaises(ExcelErrorCellError) as context:
            self._load(path)

        message = str(context.exception)
        self.assertIn("BB (kg)", message)
        self.assertIn("1", message)

    def test_literal_na_text_is_preserved(self) -> None:
        path = self.temp_path / "literal-na-text.xlsx"
        row = _valid_row()
        row[3] = "#N/A"
        _write_workbook(path, rows=[row])
        workbook = openpyxl_load_workbook(path)
        workbook[SHEET_NAME].cell(row=2, column=4).data_type = "s"
        workbook.save(path)
        workbook.close()

        dataframe, _, _ = self._load(path)

        self.assertEqual(dataframe.loc[0, "Kabupaten"], "#N/A")
        self.assertFalse(pd.isna(dataframe.loc[0, "Kabupaten"]))

    def test_blank_cell_is_preserved_as_missing(self) -> None:
        path = self.temp_path / "blank-cell.xlsx"
        row = _valid_row()
        row[4] = None
        _write_workbook(path, rows=[row])

        dataframe, metadata, _ = self._load(path)

        self.assertTrue(pd.isna(dataframe.loc[0, "Kecamatan"]))
        self.assertEqual(
            metadata["missing_normalization_counts"]["blank_cells_to_missing"],
            1,
        )

    def test_blank_identifier_remains_missing(self) -> None:
        path = self.temp_path / "blank-id.xlsx"
        row = _valid_row()
        row[0] = None
        _write_workbook(path, rows=[row])

        dataframe, _, _ = self._load(path)

        self.assertTrue(pd.isna(dataframe.loc[0, "ID BALITA"]))

    def test_literal_nan_text_is_preserved(self) -> None:
        path = self.temp_path / "literal-nan.xlsx"
        row = _valid_row()
        row[3] = "nan"
        _write_workbook(path, rows=[row])

        dataframe, _, _ = self._load(path)

        self.assertEqual(dataframe.loc[0, "Kabupaten"], "nan")
        self.assertFalse(pd.isna(dataframe.loc[0, "Kabupaten"]))

    def test_whitespace_only_cell_becomes_missing_and_is_counted(self) -> None:
        path = self.temp_path / "whitespace.xlsx"
        row = _valid_row()
        row[2] = "   "
        _write_workbook(path, rows=[row])

        dataframe, metadata, _ = self._load(path)

        self.assertTrue(pd.isna(dataframe.loc[0, "Jenis Kelamin"]))
        self.assertEqual(
            metadata["missing_normalization_counts"][
                "whitespace_only_strings_to_missing"
            ],
            1,
        )

    def test_td_placeholder_is_not_cleaned_by_loader(self) -> None:
        path = self.temp_path / "td-placeholder.xlsx"
        _write_workbook(path, rows=[_valid_row()])

        dataframe, _, _ = self._load(path)

        self.assertEqual(dataframe.loc[0, "TD"], ".")

    def test_row_count_is_not_hard_coded_to_baseline(self) -> None:
        path = self.temp_path / "different-row-count.xlsx"
        _write_workbook(path, rows=[_valid_row(), _valid_row()])

        dataframe, metadata, _ = self._load(path)

        self.assertEqual(len(dataframe), 2)
        self.assertEqual(metadata["row_count"], 2)

    def test_source_checksum_is_unchanged(self) -> None:
        path = self.temp_path / "checksum.xlsx"
        _write_workbook(path, rows=[_valid_row()])
        before = hashlib.sha256(path.read_bytes()).hexdigest()

        _, _, source_hash = self._load(path)

        after = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(source_hash, before)
        self.assertEqual(after, before)

    def test_source_changed_during_load_is_rejected(self) -> None:
        path = self.temp_path / "source-changed.xlsx"
        _write_workbook(path, rows=[_valid_row()])

        with patch(
            "app.preprocessing.loader._sha256_file",
            side_effect=["before", "after"],
        ):
            with self.assertRaises(SourceChangedDuringLoadError):
                self._load(path)


if __name__ == "__main__":
    unittest.main()
