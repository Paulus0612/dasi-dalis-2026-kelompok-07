"""Read-only loading and structural validation for preprocessing workbooks."""

from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
from typing import Any, Mapping, Sequence
from zipfile import BadZipFile

import pandas as pd
from openpyxl import load_workbook as openpyxl_load_workbook
from openpyxl.utils.exceptions import InvalidFileException

IDENTIFIER_COLUMN = "ID BALITA"
SCHEMA_VERSION = "1.2.0"
SUPPORTED_EXTENSION = ".xlsx"

_REQUIRED_MISSING_POLICY = {
    "blank_cells": "missing",
    "whitespace_only_strings": "missing",
    "literal_strings": "preserve",
    "unconfigured_placeholders": "preserve",
}


class WorkbookLoadingError(Exception):
    """Base exception for workbook loading failures."""


class InputFileNotFoundError(WorkbookLoadingError):
    """Raised when the requested workbook does not exist."""


class InputPathIsDirectoryError(WorkbookLoadingError):
    """Raised when the requested input path is a directory."""


class UnsupportedWorkbookFormatError(WorkbookLoadingError):
    """Raised when the input file is not an XLSX workbook."""


class WorkbookReadError(WorkbookLoadingError):
    """Raised when the XLSX file cannot be read."""


class WorkbookSchemaError(WorkbookLoadingError):
    """Raised when workbook sheets or headers do not match the schema."""


class IdentifierRepresentationError(WorkbookLoadingError):
    """Raised when identifier cells are not stored unambiguously as text."""


class FormulaCellError(WorkbookLoadingError):
    """Raised when a source worksheet contains formulas."""


class ExcelErrorCellError(WorkbookLoadingError):
    """Raised when a source worksheet contains Excel error cells."""


class EmptyDatasetError(WorkbookLoadingError):
    """Raised when the required worksheet has no observations."""


class SourceChangedDuringLoadError(WorkbookLoadingError):
    """Raised when the source file changes while it is being loaded."""


def _validate_missing_policy(missing_policy: Mapping[str, str]) -> None:
    if not isinstance(missing_policy, Mapping):
        raise TypeError("missing_policy must be a mapping.")

    if dict(missing_policy) != _REQUIRED_MISSING_POLICY:
        raise ValueError(
            "missing_policy must explicitly define blank_cells='missing', "
            "whitespace_only_strings='missing', literal_strings='preserve', "
            "and unconfigured_placeholders='preserve'."
        )


def _validate_expected_columns(expected_columns: Sequence[str]) -> list[str]:
    if isinstance(expected_columns, (str, bytes)):
        raise TypeError("expected_columns must be a sequence of column names.")

    columns = list(expected_columns)
    if not columns or any(not isinstance(column, str) or not column.strip() for column in columns):
        raise ValueError("expected_columns must contain non-empty string names.")
    if len(set(columns)) != len(columns):
        raise ValueError("expected_columns contains duplicate names.")
    if IDENTIFIER_COLUMN not in columns:
        raise ValueError(f"expected_columns must include {IDENTIFIER_COLUMN!r}.")
    return columns


def _validate_dtype_overrides(
    dtype_overrides: Mapping[str, Any] | None,
    expected_columns: Sequence[str],
) -> dict[str, Any]:
    if dtype_overrides is None:
        return {}
    if not isinstance(dtype_overrides, Mapping):
        raise TypeError("dtype_overrides must be a mapping or None.")

    unknown_columns = set(dtype_overrides).difference(expected_columns)
    if unknown_columns:
        raise ValueError(
            f"dtype_overrides contains unknown columns: {sorted(unknown_columns)!r}."
        )

    for column, dtype in dtype_overrides.items():
        if column == IDENTIFIER_COLUMN:
            if dtype not in (str, "str", "string"):
                raise ValueError(
                    f"{IDENTIFIER_COLUMN!r} may only be overridden as text."
                )
        elif dtype is not object:
            raise ValueError(
                "Phase 3.1 does not cast non-identifier columns; "
                f"dtype override for {column!r} must be object."
            )
    return dict(dtype_overrides)


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_blank_cell(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value == ""
    return bool(pd.isna(value))


def _is_whitespace_only(value: Any) -> bool:
    return isinstance(value, str) and value != "" and not value.strip()


def _format_column_counts(
    columns: Sequence[str],
    counts: Mapping[str, int],
) -> str:
    return ", ".join(
        f"{column!r}: {counts[column]}"
        for column in columns
        if counts.get(column, 0)
    )


def _inspect_workbook(
    path: Path,
    sheet_name: str,
    expected_columns: Sequence[str],
) -> tuple[int, list[str]]:
    try:
        workbook = openpyxl_load_workbook(
            path,
            read_only=True,
            data_only=False,
        )
    except (BadZipFile, InvalidFileException, OSError, EOFError, ValueError) as exc:
        raise WorkbookReadError(f"Unable to read XLSX workbook: {exc}") from exc

    try:
        sheet_names = list(workbook.sheetnames)
        if sheet_names != [sheet_name]:
            raise WorkbookSchemaError(
                f"Expected exactly one sheet named {sheet_name!r}; "
                f"found {sheet_names!r}."
            )

        worksheet = workbook[sheet_name]
        header_cells = next(
            worksheet.iter_rows(min_row=1, max_row=1),
            (),
        )
        headers = [cell.value for cell in header_cells]
        if not headers:
            raise WorkbookSchemaError("The required worksheet has no header row.")

        blank_positions = [
            index + 1
            for index, value in enumerate(headers)
            if value is None or (isinstance(value, str) and not value.strip())
        ]
        if blank_positions:
            raise WorkbookSchemaError(
                f"Blank header cells found at column positions {blank_positions!r}."
            )

        non_string_headers = [
            index + 1
            for index, value in enumerate(headers)
            if not isinstance(value, str)
        ]
        if non_string_headers:
            raise WorkbookSchemaError(
                "Header cells must be text; invalid header positions: "
                f"{non_string_headers!r}."
            )

        duplicate_headers = sorted(
            header
            for header, count in Counter(headers).items()
            if count > 1
        )
        if duplicate_headers:
            raise WorkbookSchemaError(
                f"Duplicate original headers found: {duplicate_headers!r}."
            )

        missing_columns = [
            column for column in expected_columns if column not in headers
        ]
        extra_columns = [column for column in headers if column not in expected_columns]
        if missing_columns or extra_columns:
            raise WorkbookSchemaError(
                f"Header schema mismatch; missing={missing_columns!r}, "
                f"extra={extra_columns!r}."
            )
        if headers != list(expected_columns):
            raise WorkbookSchemaError(
                "Header order does not match the required original column order."
            )

        formula_counts: Counter[str] = Counter()
        excel_error_counts: Counter[str] = Counter()
        non_text_identifier_count = 0
        for row in worksheet.iter_rows(
            min_row=2,
            min_col=1,
            max_col=len(headers),
        ):
            for column_index, cell in enumerate(row):
                column_name = headers[column_index]
                if column_name == IDENTIFIER_COLUMN:
                    if cell.data_type in {"f", "e"}:
                        non_text_identifier_count += 1
                    elif not (
                        _is_blank_cell(cell.value)
                        or _is_whitespace_only(cell.value)
                        or (
                            isinstance(cell.value, str)
                            and cell.data_type in {"s", "inlineStr", "str"}
                        )
                    ):
                        non_text_identifier_count += 1
                elif cell.data_type == "f":
                    formula_counts[column_name] += 1
                elif cell.data_type == "e":
                    excel_error_counts[column_name] += 1

        if non_text_identifier_count:
            raise IdentifierRepresentationError(
                f"Ambiguous identifier representation in column "
                f"{IDENTIFIER_COLUMN!r}: {non_text_identifier_count} cell(s)."
            )

        formula_summary = _format_column_counts(headers, formula_counts)
        if formula_summary:
            raise FormulaCellError(
                f"Formula cells: {formula_summary}."
            )

        error_summary = _format_column_counts(headers, excel_error_counts)
        if error_summary:
            raise ExcelErrorCellError(
                f"Excel error cells: {error_summary}."
            )

        return len(sheet_names), headers
    except WorkbookLoadingError:
        raise
    except (BadZipFile, InvalidFileException, OSError, EOFError, KeyError, ValueError) as exc:
        raise WorkbookReadError(f"Unable to inspect XLSX workbook: {exc}") from exc
    finally:
        workbook.close()


def load_workbook(
    path: str | Path,
    sheet_name: str,
    expected_columns: Sequence[str],
    missing_policy: Mapping[str, str],
    dtype_overrides: Mapping[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any], str]:
    """Validate and read one XLSX sheet without modifying its source.

    Args:
        path: Source workbook path.
        sheet_name: The only supported worksheet name for the workbook.
        expected_columns: Exact original header names and order.
        missing_policy: Explicit Phase 3.1 blank/literal/placeholder policy.
        dtype_overrides: Optional raw dtype hints. Only the identifier may use
            a string override; other columns remain uncast objects.

    Returns:
        A tuple of the loaded DataFrame, workbook metadata, and source SHA-256.

    Raises:
        InputFileNotFoundError: The path does not exist.
        InputPathIsDirectoryError: The path refers to a directory.
        UnsupportedWorkbookFormatError: The suffix is not ``.xlsx``.
        WorkbookReadError: The workbook is corrupt or unreadable.
        WorkbookSchemaError: Sheet names or original headers are invalid.
        IdentifierRepresentationError: An identifier is stored non-textually.
        FormulaCellError: A source cell contains a formula.
        ExcelErrorCellError: A source cell contains an Excel error.
        EmptyDatasetError: The sheet contains no observations.
        SourceChangedDuringLoadError: The source hash changed during reading.
        TypeError or ValueError: A loader policy or argument is invalid.
    """
    source_path = Path(path).expanduser()
    if not source_path.exists():
        raise InputFileNotFoundError(f"Workbook does not exist: {source_path}.")
    if source_path.is_dir():
        raise InputPathIsDirectoryError(f"Workbook path is a directory: {source_path}.")
    if not source_path.is_file():
        raise InputFileNotFoundError(f"Workbook path is not a regular file: {source_path}.")
    if source_path.suffix.lower() != SUPPORTED_EXTENSION:
        raise UnsupportedWorkbookFormatError(
            f"Unsupported workbook extension {source_path.suffix!r}; "
            f"expected {SUPPORTED_EXTENSION!r}."
        )

    columns = _validate_expected_columns(expected_columns)
    _validate_missing_policy(missing_policy)
    overrides = _validate_dtype_overrides(dtype_overrides, columns)

    try:
        source_hash_before = _sha256_file(source_path)
    except OSError as exc:
        raise WorkbookReadError(f"Unable to read source workbook bytes: {exc}") from exc

    sheet_count, original_headers = _inspect_workbook(
        source_path,
        sheet_name,
        columns,
    )

    dtype_map: dict[str, Any] = {column: object for column in columns}
    dtype_map.update(overrides)
    dtype_map[IDENTIFIER_COLUMN] = str
    try:
        dataframe = pd.read_excel(
            source_path,
            sheet_name=sheet_name,
            engine="openpyxl",
            dtype=dtype_map,
            keep_default_na=False,
        )
    except (BadZipFile, InvalidFileException, OSError, ImportError, ValueError) as exc:
        raise WorkbookReadError(f"Unable to load worksheet with pandas: {exc}") from exc

    if list(dataframe.columns) != columns:
        raise WorkbookSchemaError(
            "Pandas-loaded columns differ from the inspected original headers."
        )
    if dataframe.empty:
        raise EmptyDatasetError(
            f"Worksheet {sheet_name!r} contains no observations."
        )

    blank_cells_to_missing = 0
    whitespace_only_to_missing = 0
    for column in columns:
        series = dataframe[column]
        blank_mask = series.map(_is_blank_cell)
        whitespace_mask = series.map(_is_whitespace_only)
        blank_cells_to_missing += int(blank_mask.sum())
        whitespace_only_to_missing += int(whitespace_mask.sum())
        missing_mask = blank_mask | whitespace_mask
        if bool(missing_mask.any()):
            dataframe.loc[missing_mask, column] = pd.NA

    try:
        source_hash_after = _sha256_file(source_path)
    except OSError as exc:
        raise WorkbookReadError(f"Unable to recheck source workbook bytes: {exc}") from exc
    if source_hash_before != source_hash_after:
        raise SourceChangedDuringLoadError(
            "Source workbook changed while it was being loaded."
        )

    normalization_total = blank_cells_to_missing + whitespace_only_to_missing
    metadata: dict[str, Any] = {
        "source_filename": source_path.name,
        "sheet_name": sheet_name,
        "number_of_sheets": sheet_count,
        "row_count": int(len(dataframe)),
        "column_count": int(len(dataframe.columns)),
        "original_column_names": original_headers,
        "source_sha256": source_hash_after,
        "schema_version": SCHEMA_VERSION,
        "loading_status": "success",
        "missing_normalization_counts": {
            "blank_cells_to_missing": blank_cells_to_missing,
            "whitespace_only_strings_to_missing": whitespace_only_to_missing,
            "total_cells_normalized": normalization_total,
        },
    }
    return dataframe, metadata, source_hash_after
