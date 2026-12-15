"""Versioned, local-only export with round-trip validation."""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping

import numpy as np
import pandas as pd
import yaml
from openpyxl import Workbook, load_workbook

from .validation import VALIDATION_RULE_VERSION, verify_validation_binding


EXPORTER_VERSION = "1.0.0"
_APPROVED_ROOT = Path(__file__).resolve().parents[2]
_OUTPUT_DIRECTORIES = {
    "processed_directory": Path("data/processed"),
    "metadata_directory": Path("data/metadata"),
    "quality_report_directory": Path("docs/laporan-kualitas-data"),
}
_CSV_MISSING = "\\N"
_CSV_ESCAPE = "\\"
_SERIALIZABLE_DTYPES = {"string", "Int64", "Float64", "datetime64[ns]"}
_VERSION_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}\Z")
_FORMULA_PREFIX = re.compile(r"^[\s\ufeff]*[=+\-@\uff1d\uff0b\uff0d\uff20]")
_EXCEL_SHEET_NAME = "Data Gabungan"


class ExportError(Exception):
    """Base exception for versioned data export."""


class ExportSchemaError(ExportError):
    """Raised when the dataset or schema cannot be exported safely."""


class ExportGateError(ExportError):
    """Raised when validation does not permit the requested export."""


class ExportPathError(ExportError):
    """Raised when output destinations are invalid."""


class VersionConflictError(ExportError):
    """Raised when a versioned destination already exists."""


class RoundTripValidationError(ExportError):
    """Raised when a written dataset cannot be read back exactly."""


class ExportWriteError(ExportError):
    """Raised when staging or publishing an export artifact fails."""


class ExportSerializationError(ExportError):
    """Raised when a canonical value cannot be represented safely."""


class ExportCleanupError(ExportError):
    """Raised when rollback or cleanup cannot be completed."""


def _approved_schema() -> dict[str, Any]:
    with Path(__file__).with_name("schema.yaml").open(encoding="utf-8") as file:
        return yaml.safe_load(file)


def _validate_contract(
    dataframe: pd.DataFrame,
    validation_result: Mapping[str, Any],
    schema: Mapping[str, Any],
    source_hash: str,
    version: str,
    output_paths: Mapping[str, str | Path],
    config_version: str,
    code_version: str,
) -> tuple[str, str, dict[str, Path], str]:
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(validation_result, Mapping):
        raise TypeError("validation_result must be a mapping.")
    if not isinstance(schema, Mapping):
        raise TypeError("schema must be a mapping.")
    if not isinstance(output_paths, Mapping):
        raise TypeError("output_paths must be a mapping.")
    if not isinstance(source_hash, str) or not _SHA256_PATTERN.fullmatch(source_hash):
        raise ExportSchemaError("source_hash must be a lowercase SHA-256 hex digest.")
    if not isinstance(version, str) or not _VERSION_PATTERN.fullmatch(version):
        raise ExportPathError("version must be a safe, non-empty version identifier.")
    if not isinstance(config_version, str) or not config_version.strip():
        raise ExportSchemaError("config_version must be non-empty text.")
    if not isinstance(code_version, str) or not code_version.strip():
        raise ExportSchemaError("code_version must be non-empty text.")

    attributes = schema.get("attributes")
    derived = schema.get("reserved_derived_columns")
    if not isinstance(attributes, list) or not isinstance(derived, list):
        raise ExportSchemaError("schema must define attributes and derived columns.")
    if any(not isinstance(item, Mapping) for item in attributes):
        raise ExportSchemaError("schema attributes must be mappings.")
    primary_columns = [item.get("canonical_name") for item in attributes]
    if any(not isinstance(column, str) or not column for column in primary_columns):
        raise ExportSchemaError("schema contains an invalid canonical column name.")
    if any(not isinstance(column, str) or not column for column in derived):
        raise ExportSchemaError("schema contains an invalid derived column name.")
    expected_columns = primary_columns + derived
    if dataframe.empty:
        raise ExportSchemaError("Cannot export an empty DataFrame.")
    if dataframe.columns.has_duplicates or list(dataframe.columns) != expected_columns:
        raise ExportSchemaError("DataFrame columns do not match the canonical schema.")

    allowed_dtypes = {
        item["canonical_name"]: item.get("expected_destination_dtype")
        for item in attributes
    }
    allowed_dtypes.update({
        "tanggal_lengkap": "datetime64[ns]",
        "tahun": "Int64",
        "bulan": "Int64",
        "presisi_waktu": "string",
        "status_diare": "Int64",
    })
    for column in expected_columns:
        dtype = str(dataframe[column].dtype)
        accepted = {allowed_dtypes.get(column)}
        if column == "rr":
            accepted.add("Int64")
        if dtype not in accepted or dtype not in _SERIALIZABLE_DTYPES:
            raise ExportSchemaError(
                f"Column {column!r} has an unsupported destination dtype."
            )

    schema_version = schema.get("schema_version")
    if (
        not isinstance(schema_version, str)
        or validation_result.get("schema_version") != schema_version
        or validation_result.get("execution_status") != "success"
    ):
        raise ExportSchemaError("Validation result does not match the export schema.")
    eligibility = validation_result.get("export_eligibility")
    if not isinstance(eligibility, Mapping):
        raise ExportGateError("Validation result has no export eligibility.")
    gate = validation_result.get("quality_gate")
    if not isinstance(gate, str) or gate not in {"PASS", "WARNING", "FAIL"}:
        raise ExportGateError("Validation result has an unsupported quality gate.")
    if gate == "FAIL":
        raise ExportGateError("Quality gate FAIL blocks all dataset exports.")
    if not verify_validation_binding(dataframe, validation_result):
        raise ExportGateError("Validation result is stale, modified, or belongs to different data.")
    if validation_result.get("rule_version") != VALIDATION_RULE_VERSION:
        raise ExportGateError("Validation result uses an unsupported rule version.")
    if validation_result.get("baseline_provenance") != "verified":
        raise ExportGateError("Export requires a linked source profile and canonical validation.")
    expected_eligibility = {
        "PASS": (True, True),
        "WARNING": (True, False),
    }
    expected_candidate, expected_final = expected_eligibility[gate]
    if (
        eligibility.get("candidate_export_eligible") is not expected_candidate
        or eligibility.get("final_export_eligible") is not expected_final
        or eligibility.get("export_eligible") is not expected_final
    ):
        raise ExportGateError("Validation export eligibility is inconsistent with its gate.")
    directories = _validate_output_paths(output_paths)
    identifier_columns = [
        item["canonical_name"]
        for item in attributes
        if item.get("semantic_type") == "identifier"
    ]
    if len(identifier_columns) != 1:
        raise ExportSchemaError("Schema must define exactly one identifier column.")
    return str(gate), schema_version, directories, identifier_columns[0]


def _validate_output_paths(output_paths: Mapping[str, str | Path]) -> dict[str, Path]:
    if set(output_paths) != set(_OUTPUT_DIRECTORIES):
        raise ExportPathError("Output paths must define the three approved directory roles.")
    root = _APPROVED_ROOT.resolve(strict=True)
    directories = {}
    for key, subpath in _OUTPUT_DIRECTORIES.items():
        value = output_paths[key]
        if not isinstance(value, (str, Path)) or not str(value).strip():
            raise ExportPathError("Each output path must be a non-empty filesystem path.")
        directory = Path(value)
        expected = root / subpath
        if ".." in directory.parts or directory.absolute() != expected:
            raise ExportPathError("An output path is outside its approved directory.")
        for component in (expected.parent, expected):
            if component.is_symlink() or component.is_junction():
                raise ExportPathError("Output directories cannot use symlinks or junctions.")
            if component.exists() and not component.is_dir():
                raise ExportPathError("An approved output path is not a directory.")
        if expected.resolve() != expected:
            raise ExportPathError("An output directory resolves outside its approved location.")
        directories[key] = expected
    return directories


def _artifact_paths(
    version: str,
    gate: str,
    directories: Mapping[str, Path],
) -> dict[str, Path]:
    candidate_suffix = "_candidate" if gate == "WARNING" else ""
    file_version = f"{candidate_suffix}_v{version}"
    return {
        "csv": directories["processed_directory"]
        / f"dataset_diare_balita_clean{file_version}.csv",
        "xlsx": directories["processed_directory"]
        / f"dataset_diare_balita_clean{file_version}.xlsx",
        "audit": directories["metadata_directory"]
        / f"preprocessing_audit{file_version}.csv",
        "quality_report": directories["quality_report_directory"]
        / f"data_quality_report{file_version}.json",
        "manifest": directories["metadata_directory"]
        / f"preprocessing_manifest{file_version}.json",
    }


def _csv_value(value: Any, dtype: str) -> str | int | float:
    if pd.isna(value):
        return _CSV_MISSING
    if dtype == "string":
        if value.startswith(("\t", "\r", "\n")) or _FORMULA_PREFIX.match(value):
            raise ExportSerializationError("A text value is unsafe for spreadsheet CSV use.")
        if "\x00" in value:
            raise ExportSerializationError("A text value contains an unsupported NUL character.")
        return _CSV_ESCAPE + value if value.startswith(_CSV_ESCAPE) else value
    if dtype == "datetime64[ns]":
        return value.date().isoformat()
    if dtype == "Float64" and not math.isfinite(value):
        raise ExportSerializationError("Only finite measurement values can be exported.")
    return value


def _write_csv(dataframe: pd.DataFrame, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\r\n")
        writer.writerow(dataframe.columns)
        dtypes = dataframe.dtypes.astype(str).tolist()
        for row in dataframe.itertuples(index=False, name=None):
            writer.writerow(_csv_value(value, dtype) for value, dtype in zip(row, dtypes))


def _write_excel(dataframe: pd.DataFrame, path: Path) -> None:
    workbook = Workbook(iso_dates=True)
    try:
        sheet = workbook.active
        sheet.title = _EXCEL_SHEET_NAME
        sheet.append(list(dataframe.columns))
        for row_position, row in enumerate(dataframe.itertuples(index=False, name=None), 2):
            for column_position, value in enumerate(row, 1):
                if pd.isna(value):
                    continue
                cell = sheet.cell(row_position, column_position)
                if isinstance(value, str):
                    if len(value.encode("utf-16-le")) > 32767 * 2:
                        raise ExportSerializationError("A text value exceeds Excel cell capacity.")
                    cell.value = value
                    cell.data_type = "s"
                elif isinstance(value, pd.Timestamp):
                    cell.value = value.date()
                elif isinstance(value, np.generic):
                    cell.value = value.item()
                else:
                    cell.value = value
        workbook.save(path)
    finally:
        workbook.close()


def _decode_value(value: Any, dtype: str, from_csv: bool) -> Any:
    if value is None:
        return None
    if from_csv:
        if value == _CSV_MISSING:
            return None
        if dtype == "string":
            return value[1:] if value.startswith(_CSV_ESCAPE * 2) else value
        if dtype == "Int64":
            if not re.fullmatch(r"-?[0-9]+", value):
                raise ValueError("Expected integer text.")
            return int(value)
        if dtype == "Float64":
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("Expected finite float text.")
            return number
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Expected an ISO calendar date.")
        return value
    if dtype == "string" and not isinstance(value, str):
        raise TypeError("Expected a text cell.")
    if dtype == "Int64" and type(value) is not int:
        raise TypeError("Expected an integer cell.")
    if dtype == "Float64" and (type(value) not in (int, float) or not math.isfinite(value)):
        raise TypeError("Expected a finite numeric cell.")
    if dtype == "datetime64[ns]" and not isinstance(value, date):
        raise TypeError("Expected a date cell.")
    return value


def _restore_frame(
    header: tuple[Any, ...] | list[Any],
    rows: Any,
    dtypes: Mapping[str, str],
    from_csv: bool,
) -> pd.DataFrame:
    if list(header) != list(dtypes):
        raise RoundTripValidationError("An exported file has a different header or column order.")
    columns: dict[str, list[Any]] = {name: [] for name in dtypes}
    for row in rows:
        if len(row) != len(dtypes):
            raise RoundTripValidationError("An exported row has a different column count.")
        for (name, dtype), value in zip(dtypes.items(), row):
            columns[name].append(_decode_value(value, dtype, from_csv))
    return pd.DataFrame({name: pd.array(columns[name], dtype=dtype) for name, dtype in dtypes.items()})


def _read_csv(path: Path, dtypes: Mapping[str, str]) -> pd.DataFrame:
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.reader(file, strict=True)
        return _restore_frame(next(reader, ()), reader, dtypes, from_csv=True)


def _excel_value(cell: Any) -> Any:
    if cell.data_type in {"f", "e"}:
        raise RoundTripValidationError("An exported XLSX contains a formula or error cell.")
    if cell.data_type == "inlineStr" and cell.value is None:
        return ""
    return cell.value


def _read_excel(path: Path, dtypes: Mapping[str, str]) -> pd.DataFrame:
    workbook = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        if workbook.sheetnames != [_EXCEL_SHEET_NAME]:
            raise RoundTripValidationError("An exported XLSX has an unexpected worksheet structure.")
        rows = workbook[_EXCEL_SHEET_NAME].iter_rows()
        header = [_excel_value(cell) for cell in next(rows, ())]
        values = (tuple(_excel_value(cell) for cell in row) for row in rows)
        return _restore_frame(header, values, dtypes, from_csv=False)
    finally:
        workbook.close()


def _round_trip_check(
    original: pd.DataFrame,
    csv_path: Path,
    xlsx_path: Path,
    expected_dtypes: Mapping[str, str],
    identifier_column: str,
    validation_result: Mapping[str, Any],
) -> dict[str, bool]:
    original = original.reset_index(drop=True)
    passed_checks = {
        check["name"] for check in validation_result["validation_checks"]
        if check["status"] == "PASS"
    }
    checks = {}
    for label, reader, path in (("csv", _read_csv, csv_path), ("xlsx", _read_excel, xlsx_path)):
        try:
            candidate = reader(path, expected_dtypes)
        except RoundTripValidationError:
            raise
        except (OSError, ValueError, TypeError, OverflowError, csv.Error, KeyError):
            raise RoundTripValidationError(
                f"The {label.upper()} artifact could not be read using canonical types."
            ) from None
        if list(candidate.columns) != list(expected_dtypes):
            raise RoundTripValidationError(f"{label.upper()} round-trip failed for column order.")
        compared = {}
        for name in ("primary", "derived"):
            columns = list(expected_dtypes)[:21] if name == "primary" else list(expected_dtypes)[21:]
            try:
                pd.testing.assert_frame_equal(
                    candidate[columns], original[columns], check_dtype=True,
                    check_exact=True, check_freq=False,
                )
            except AssertionError:
                compared[name] = False
            else:
                compared[name] = True
        # Exact equality includes the encoded binary64 value, including the sign of zero.
        float_columns = [name for name, dtype in expected_dtypes.items() if dtype == "Float64"]
        float_exact = all(
            candidate[name].dropna().to_numpy(dtype="float64").tobytes()
            == original[name].dropna().to_numpy(dtype="float64").tobytes()
            for name in float_columns
        )
        equal_values = all(compared.values()) and float_exact
        identifiers_match = candidate[identifier_column].equals(original[identifier_column])
        format_checks = {
            "shape": candidate.shape == original.shape,
            "column_order": list(candidate.columns) == list(original.columns),
            "dtypes": candidate.dtypes.astype(str).to_dict() == dict(expected_dtypes),
            "missing_mask": candidate.isna().equals(original.isna()),
            "identifier_values": identifiers_match,
            "row_order": identifiers_match,
            "primary_values": compared["primary"] and float_exact,
            "derived_values": compared["derived"],
            # Exact values carry the signed target and temporal checks to read-back.
            "target_consistency": equal_values and "target_consistency" in passed_checks,
            "temporal_consistency": equal_values and "temporal_consistency" in passed_checks,
        }
        if not all(format_checks.values()):
            failed = ", ".join(name for name, ok in format_checks.items() if not ok)
            raise RoundTripValidationError(f"{label.upper()} round-trip failed for {failed}.")
        checks.update({f"{label}_{key}": value for key, value in format_checks.items()})
    return checks


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _quality_summary(
    validation_result: Mapping[str, Any],
    row_count: int,
    column_count: int,
    source_hash: str,
    gate: str,
) -> dict[str, Any]:
    return {
        "schema_version": validation_result.get("schema_version"),
        "quality_gate": gate,
        "source_sha256": source_hash,
        "row_count": row_count,
        "column_count": column_count,
        "candidate_export_eligible": validation_result["export_eligibility"][
            "candidate_export_eligible"
        ],
        "final_export_eligible": validation_result["export_eligibility"][
            "final_export_eligible"
        ],
        "retention": validation_result.get("retention"),
        "before_after_primary_metrics": validation_result.get(
            "before_after_primary_metrics"
        ),
        "completeness_26_columns": validation_result.get(
            "completeness_26_columns"
        ),
        "blocking_issue_summary": validation_result.get(
            "blocking_issue_summary"
        ),
        "warning_issue_summary": validation_result.get("warning_issue_summary"),
        "upstream_issue_summary": validation_result.get("upstream_issue_summary"),
    }


def _write_json(document: Mapping[str, Any], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(document, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")


def _write_audit(validation_result: Mapping[str, Any], path: Path) -> None:
    fields = (
        "stage", "rule_identifier", "check_name", "severity", "status",
        "numerator", "denominator", "aggregate_count", "review_status",
    )
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for check in validation_result["validation_checks"]:
            writer.writerow({
                "stage": "validation",
                "rule_identifier": validation_result["rule_identifier"],
                "check_name": check["name"],
                "severity": check["status"],
                "status": check["status"],
                "numerator": check["numerator"],
                "denominator": check["denominator"],
            })
        for issue in validation_result["upstream_aggregate_issues"]:
            writer.writerow({
                "stage": issue["source"],
                "check_name": issue["issue_type"],
                "severity": issue["severity"],
                "aggregate_count": issue["count"],
                "review_status": issue["review_status"],
            })


@contextmanager
def _reserve_version(directory: Path, version: str) -> Iterator[None]:
    reservation = directory / f".preprocessing-reservation-v{version}"
    try:
        descriptor = os.open(reservation, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise VersionConflictError("The export version is reserved by another run.") from None
    try:
        os.close(descriptor)
        yield
    finally:
        try:
            reservation.unlink()
        except OSError:
            raise ExportCleanupError("The export version reservation could not be removed.") from None


@contextmanager
def _staging_directory(directory: Path) -> Iterator[Path]:
    temporary = tempfile.TemporaryDirectory(prefix=".preprocessing-export-", dir=directory)
    try:
        yield Path(temporary.name)
    finally:
        try:
            temporary.cleanup()
        except OSError:
            raise ExportCleanupError("The export staging directory could not be removed.") from None


def _rollback(published: Mapping[Path, os.stat_result]) -> None:
    incomplete = False
    for destination, identity in reversed(list(published.items())):
        try:
            if os.path.samestat(destination.lstat(), identity):
                destination.unlink()
        except FileNotFoundError:
            continue
        except OSError:
            incomplete = True
    if incomplete:
        raise ExportCleanupError("Cleanup could not remove every artifact owned by this run.") from None


def _publish(
    staged: Mapping[str, Path],
    destinations: Mapping[str, Path],
    published: dict[Path, os.stat_result],
) -> None:
    # The caller supplies the completion manifest last.
    for key, destination in destinations.items():
        identity = staged[key].stat()
        try:
            os.link(staged[key], destination)
        except FileExistsError:
            raise VersionConflictError("A versioned artifact already exists.") from None
        published[destination] = identity


def export_versioned_dataset(
    dataframe: pd.DataFrame,
    validation_result: Mapping[str, Any],
    version: str,
    output_paths: Mapping[str, str | Path],
    source_hash: str,
    config_version: str,
    code_version: str,
    schema: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Publish five versioned artifacts after successful canonical round-trips.

    A WARNING gate produces a local candidate. A FAIL gate produces no files.
    The signed report must come from validation in this process and link the
    actual source profile to the canonical frame. Failures raise ExportError
    subclasses. The optional schema argument preserves the WIP call signature.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(validation_result, Mapping):
        raise TypeError("validation_result must be a mapping.")
    dataframe = dataframe.copy(deep=True)
    try:
        validation_result = copy.deepcopy(dict(validation_result))
    except (TypeError, ValueError, RecursionError):
        raise ExportGateError("Validation result could not be read as report metadata.") from None
    approved_schema = _approved_schema()
    if schema is not None and schema != approved_schema:
        raise ExportSchemaError("Export requires the approved canonical schema.")
    gate, schema_version, directories, identifier_column = _validate_contract(
        dataframe, validation_result, approved_schema, source_hash, version,
        output_paths, config_version, code_version,
    )
    paths = _artifact_paths(version, gate, directories)
    metadata_directory = directories["metadata_directory"]
    published: dict[Path, os.stat_result] = {}
    expected_dtypes = dataframe.dtypes.astype(str).to_dict()
    candidate_only = gate == "WARNING"
    classification = "candidate" if candidate_only else "final"
    eligibility = dict(validation_result["export_eligibility"])
    try:
        for directory in directories.values():
            directory.mkdir(parents=True, exist_ok=True)
        _validate_output_paths(output_paths)
        with _reserve_version(metadata_directory, version):
            for variant in ("PASS", "WARNING"):
                if any(os.path.lexists(path) for path in _artifact_paths(version, variant, directories).values()):
                    raise VersionConflictError("The requested dataset version already exists.")
            try:
                with _staging_directory(metadata_directory) as directory:
                    staged = {name: directory / path.name for name, path in paths.items()}
                    _write_csv(dataframe, staged["csv"])
                    _write_excel(dataframe, staged["xlsx"])
                    round_trip = _round_trip_check(
                        dataframe, staged["csv"], staged["xlsx"], expected_dtypes,
                        identifier_column, validation_result,
                    )
                    _write_audit(validation_result, staged["audit"])
                    generated_at = datetime.now(timezone.utc).isoformat()
                    quality_summary = _quality_summary(
                        validation_result, len(dataframe), len(dataframe.columns), source_hash, gate,
                    )
                    file_hashes = {name: _sha256_file(staged[name]) for name in ("csv", "xlsx", "audit")}
                    format_status = {
                        fmt: all(value for key, value in round_trip.items() if key.startswith(f"{fmt}_"))
                        for fmt in ("csv", "xlsx")
                    }
                    quality_report = {
                        "report_version": EXPORTER_VERSION,
                        "generated_at_utc": generated_at,
                        "export_classification": classification,
                        "candidate_only": candidate_only,
                        **quality_summary,
                        "round_trip": round_trip,
                        "round_trip_by_format": format_status,
                        "artifact_sha256": dict(file_hashes),
                    }
                    _write_json(quality_report, staged["quality_report"])
                    file_hashes["quality_report"] = _sha256_file(staged["quality_report"])
                    completeness = validation_result["completeness_26_columns"]
                    manifest = {
                        "manifest_version": EXPORTER_VERSION,
                        "dataset_version": version,
                        "export_classification": classification,
                        "publication_status": "complete",
                        "generated_at_utc": generated_at,
                        "source_sha256": source_hash,
                        "schema_version": schema_version,
                        "category_dictionary_version": validation_result["category_dictionary_version"],
                        "validation_rule_version": validation_result["rule_version"],
                        "config_version": config_version,
                        "code_version": code_version,
                        "canonical_columns": list(expected_dtypes),
                        "destination_dtypes": expected_dtypes,
                        "primary_missing": validation_result["before_after_primary_metrics"]["after"]["primary_missing"],
                        "derived_missing": completeness["derived_missing"],
                        "overall_missing": completeness["overall_missing"],
                        "candidate_only": candidate_only,
                        "export_eligibility": eligibility,
                        "pending_decisions": validation_result["pending_decisions"],
                        **quality_summary,
                        "round_trip": round_trip,
                        "round_trip_by_format": format_status,
                        "artifact_filenames": {name: path.name for name, path in paths.items()},
                        "artifact_sha256": file_hashes,
                    }
                    _write_json(manifest, staged["manifest"])
                    _publish(staged, paths, published)
            except BaseException:
                _rollback(published)
                published.clear()
                raise
    except BaseException as error:
        _rollback(published)
        if isinstance(error, ExportError):
            raise
        if not isinstance(error, Exception):
            raise
        raise ExportWriteError("Export staging or publication failed.") from None

    return {
        "execution_status": "success",
        "export_status": "success",
        "quality_gate": gate,
        "export_classification": classification,
        "candidate_only": candidate_only,
        "export_eligibility": eligibility,
        "candidate_export_eligible": eligibility["candidate_export_eligible"],
        "final_export_eligible": eligibility["final_export_eligible"],
        "round_trip": round_trip,
        "round_trip_by_format": format_status,
        "artifact_paths": {name: str(path) for name, path in paths.items()},
        "artifact_sha256": file_hashes,
        "export_errors": [],
        "manifest": manifest,
    }
