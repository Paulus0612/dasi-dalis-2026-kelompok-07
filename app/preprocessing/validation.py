"""Read-only rule-based validation and quality gate."""

from __future__ import annotations

import copy
import hashlib
import hmac
import json
import math
import numbers
import secrets
from datetime import date, datetime
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd


VALIDATION_RULE_VERSION = "1.0.0"
_VALIDATION_BINDING_KEY = secrets.token_bytes(32)
_SUPPORTED_DATE_FORMAT = "%d/%m/%Y"
DERIVED_COLUMNS = [
    "tanggal_lengkap",
    "tahun",
    "bulan",
    "presisi_waktu",
    "status_diare",
]


class ValidationError(Exception):
    """Base exception for validation."""


class InvalidValidationSchemaError(ValidationError):
    """Raised for invalid schema metadata."""


class InvalidRequiredRulesError(ValidationError):
    """Raised for invalid required rules."""


class InvalidBaselineProfileError(ValidationError):
    """Raised for missing or inconsistent baseline metadata."""


class InvalidIssueInputError(ValidationError):
    """Raised for invalid upstream issue structure."""


def default_required_rules() -> dict[str, Any]:
    """Return the approved technical V1 validation rules."""
    return {
        "rule_version": VALIDATION_RULE_VERSION,
        "integer_nonnegative": [
            "Umur (bulan)",
            "Frekuensi makan dalam 24 jam terakhir",
            "Frekuensi BAB 24 jam",
        ],
        "positive": ["BB (kg)", "TB (cm)", "RR"],
        "temperature_finite": ["Suhu"],
        "spo2_inclusive": {"SpO2": [0.0, 100.0]},
        "td_components": {"TD": "/"},
        "pending_warnings": [
            "age_60",
            "fractional_rr_dtype",
            "clinical_rules",
            "geographic_reference",
            "immunization_mapping",
        ],
    }


def _missing(value: Any) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return True
    if isinstance(value, (bool, np.bool_, datetime, date)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _number(value: Any) -> float | None:
    if _missing(value):
        return None
    if isinstance(value, (bool, np.bool_, complex, np.complexfloating)):
        return None
    if isinstance(value, (datetime, date)):
        return None
    if not isinstance(value, (str, numbers.Real, np.integer, np.floating)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _parse_exact_source_date(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.strptime(value, _SUPPORTED_DATE_FORMAT)
        pd.Timestamp(parsed).as_unit("ns")
    except (ValueError, OverflowError):
        return None
    return parsed if parsed.strftime(_SUPPORTED_DATE_FORMAT) == value else None


def _validate_schema(schema: Mapping[str, Any]) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    if not isinstance(schema, Mapping):
        raise InvalidValidationSchemaError("schema must be a mapping.")
    if not isinstance(schema.get("schema_version"), str):
        raise InvalidValidationSchemaError("schema.schema_version must be text.")
    attributes = schema.get("attributes")
    if not isinstance(attributes, list) or len(attributes) != 21:
        raise InvalidValidationSchemaError("schema must define exactly 21 primary attributes.")
    primary_types = {
        "identifier": "string",
        "discrete_numeric": "Int64",
        "measurement_numeric": "Float64",
        "categorical": "string",
        "composite_clinical": "string",
        "temporal": "string",
        "target": "string",
    }
    originals: list[str] = []
    canonicals: list[str] = []
    normalized: list[dict[str, Any]] = []
    for attribute in attributes:
        if not isinstance(attribute, Mapping):
            raise InvalidValidationSchemaError("Each attribute must be a mapping.")
        original = attribute.get("original_name")
        canonical = attribute.get("canonical_name")
        semantic = attribute.get("semantic_type")
        destination = attribute.get("expected_destination_dtype")
        if not all(
            isinstance(value, str) and value
            for value in (original, canonical, semantic, destination)
        ):
            raise InvalidValidationSchemaError("Primary attribute metadata is incomplete.")
        if semantic not in primary_types:
            raise InvalidValidationSchemaError(
                f"Unsupported semantic type for {canonical!r}."
            )
        if semantic == "measurement_numeric" and canonical == "rr":
            expected_dtype = "Float64"
        else:
            expected_dtype = primary_types[semantic]
        if destination != expected_dtype:
            raise InvalidValidationSchemaError(
                f"Semantic/destination dtype mismatch for {canonical!r}."
            )
        if not isinstance(attribute.get("nullable_policy"), str):
            raise InvalidValidationSchemaError(
                f"Nullable policy missing for {canonical!r}."
            )
        if not isinstance(attribute.get("required_field"), bool):
            raise InvalidValidationSchemaError(
                f"Required field metadata missing for {canonical!r}."
            )
        originals.append(original)
        canonicals.append(canonical)
        normalized.append(dict(attribute))
    if len(set(originals)) != 21 or len(set(canonicals)) != 21:
        raise InvalidValidationSchemaError("Primary names must be unique.")
    if originals != schema.get("required_original_columns"):
        raise InvalidValidationSchemaError(
            "Primary attribute order differs from required_original_columns."
        )
    if schema.get("reserved_derived_columns") != DERIVED_COLUMNS:
        raise InvalidValidationSchemaError(
            "Reserved derived columns differ from the approved five columns."
        )
    if set(canonicals).intersection(DERIVED_COLUMNS):
        raise InvalidValidationSchemaError("Canonical names collide with derived names.")
    return normalized, canonicals, DERIVED_COLUMNS


def _validate_rules(required_rules: Mapping[str, Any]) -> dict[str, Any]:
    approved = default_required_rules()
    if not isinstance(required_rules, Mapping):
        raise InvalidRequiredRulesError("required_rules must be a mapping.")
    if dict(required_rules) != approved:
        raise InvalidRequiredRulesError(
            "required_rules must exactly match the approved V1 rule set."
        )
    return copy.deepcopy(approved)


def _validate_baseline(baseline_profile: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(baseline_profile, Mapping):
        raise InvalidBaselineProfileError("baseline_profile must be a mapping.")
    overview = baseline_profile.get("dataset_overview")
    if isinstance(overview, Mapping):
        filled_options = [
            overview[key]
            for key in ("filled_cell_count", "filled_cells")
            if key in overview
        ]
        if not {
            "row_count",
            "column_count",
            "total_missing_cells",
            "complete_row_count",
        }.issubset(overview) or not filled_options:
            raise InvalidBaselineProfileError("baseline dataset_overview is incomplete.")
        rows = _baseline_count(overview["row_count"], "row_count", positive=True)
        columns = _baseline_count(overview["column_count"], "column_count")
        missing = _baseline_count(overview["total_missing_cells"], "total_missing_cells")
        complete = _baseline_count(overview["complete_row_count"], "complete_row_count")
        filled = _baseline_count(filled_options[0], "filled_cells")
        if any(_baseline_count(value, "filled_cells") != filled for value in filled_options[1:]):
            raise InvalidBaselineProfileError("Baseline filled-cell counts conflict.")
        if columns != 21:
            raise InvalidBaselineProfileError("Baseline primary column count must be 21.")
        total_cells = rows * columns
        if "total_cells" in overview and _baseline_count(
            overview["total_cells"], "total_cells"
        ) != total_cells:
            raise InvalidBaselineProfileError("Baseline total_cells is inconsistent.")
        _validate_baseline_counts(rows, missing, filled, complete)
        if "row_count_with_missing_values" in overview:
            missing_rows = _baseline_count(
                overview["row_count_with_missing_values"],
                "row_count_with_missing_values",
            )
            if missing_rows != rows - complete:
                raise InvalidBaselineProfileError(
                    "Baseline complete/missing row counts are inconsistent."
                )
        normalized = {
            "row_count": rows,
            "primary_column_count": columns,
            "primary_missing": missing,
            "primary_filled": filled,
            "primary_complete_rows": complete,
        }
        flat_keys = {
            "row_count",
            "primary_column_count",
            "primary_missing",
            "primary_filled",
            "primary_complete_rows",
        }
        if flat_keys.intersection(baseline_profile):
            flat = _validate_baseline_flat(baseline_profile)
            if flat != normalized:
                raise InvalidBaselineProfileError(
                    "Baseline profile contains conflicting overview and flat metadata."
                )
        return normalized
    return _validate_baseline_flat(baseline_profile)


def _baseline_count(value: Any, name: str, positive: bool = False) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, numbers.Integral)
        or int(value) < (1 if positive else 0)
    ):
        requirement = "a positive integer" if positive else "a nonnegative integer"
        raise InvalidBaselineProfileError(
            f"Baseline {name} must be {requirement}."
        )
    return int(value)


def _validate_baseline_counts(
    rows: int,
    missing: int,
    filled: int,
    complete: int,
) -> None:
    if missing + filled != rows * 21:
        raise InvalidBaselineProfileError(
            "Baseline missing and filled cells do not reconcile to rows x 21."
        )
    if complete > rows or rows - complete > missing:
        raise InvalidBaselineProfileError(
            "Baseline complete rows are inconsistent with missing cells."
        )
    if missing > (rows - complete) * 21:
        raise InvalidBaselineProfileError(
            "Baseline missing cells exceed the incomplete-row capacity."
        )
    if (missing == 0) != (complete == rows):
        raise InvalidBaselineProfileError(
            "Baseline zero-missing and complete-row counts are inconsistent."
        )


def _validate_baseline_flat(profile: Mapping[str, Any]) -> dict[str, Any]:
    required = {
        "row_count",
        "primary_column_count",
        "primary_missing",
        "primary_filled",
        "primary_complete_rows",
    }
    if not required.issubset(profile):
        raise InvalidBaselineProfileError(
            "baseline_profile must contain raw 21-column metadata."
        )
    rows = _baseline_count(profile["row_count"], "row_count", positive=True)
    columns = _baseline_count(profile["primary_column_count"], "primary_column_count")
    missing = _baseline_count(profile["primary_missing"], "primary_missing")
    filled = _baseline_count(profile["primary_filled"], "primary_filled")
    complete = _baseline_count(profile["primary_complete_rows"], "primary_complete_rows")
    if columns != 21:
        raise InvalidBaselineProfileError("Baseline primary column count must be 21.")
    _validate_baseline_counts(rows, missing, filled, complete)
    return {
        "row_count": rows,
        "primary_column_count": columns,
        "primary_missing": missing,
        "primary_filled": filled,
        "primary_complete_rows": complete,
    }


def dataframe_fingerprint(dataframe: pd.DataFrame) -> str:
    """Return a deterministic binding hash for a canonical DataFrame."""
    digest = hashlib.sha256()
    metadata = {
        "columns": list(dataframe.columns),
        "dtypes": [str(dtype) for dtype in dataframe.dtypes],
        "shape": list(dataframe.shape),
    }
    digest.update(json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    digest.update(pd.util.hash_pandas_object(dataframe, index=True).values.tobytes())
    return digest.hexdigest()


def _dataframe_provenance(dataframe: pd.DataFrame) -> str:
    payload = f"provenance:{dataframe_fingerprint(dataframe)}".encode("ascii")
    return hmac.new(_VALIDATION_BINDING_KEY, payload, hashlib.sha256).hexdigest()


def _validation_signature(report: Mapping[str, Any]) -> str:
    payload = json.dumps(
        {key: value for key, value in report.items() if key != "validation_binding_signature"},
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hmac.new(_VALIDATION_BINDING_KEY, payload, hashlib.sha256).hexdigest()


def _upstream_proof(stage: str, report: Mapping[str, Any], issues: Any = None) -> str:
    if isinstance(issues, pd.DataFrame):
        issues = issues.astype(object).where(issues.notna(), None).to_dict(orient="records")
    return _validation_signature({
        "stage": stage,
        "report": {key: value for key, value in report.items() if key != "validation_proof"},
        "issues": issues,
    })


def verify_validation_binding(
    dataframe: pd.DataFrame,
    validation_result: Mapping[str, Any],
) -> bool:
    """Verify that a validation result is authentic and belongs to this DataFrame."""
    fingerprint = validation_result.get("dataframe_fingerprint")
    signature = validation_result.get("validation_binding_signature")
    if any(
        not isinstance(value, str) or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        for value in (fingerprint, signature)
    ):
        return False
    try:
        expected = _validation_signature(validation_result)
        actual_fingerprint = dataframe_fingerprint(dataframe)
    except (TypeError, ValueError, OverflowError):
        return False
    return hmac.compare_digest(signature, expected) and hmac.compare_digest(
        fingerprint, actual_fingerprint,
    )


def _baseline_provenance(
    profile: Mapping[str, Any],
    reports: Mapping[str, Any],
    dataframe: pd.DataFrame,
) -> str:
    raw = profile.get("source_provenance")
    if raw is None and set(profile).isdisjoint({"missing_summary", "per_column_profile"}):
        return "not verified"
    stages = ("integrity", "cleaning", "standardization", "outlier", "transformation")
    for stage in stages:
        report = reports.get(f"{stage}_report")
        if not isinstance(report, Mapping):
            return "mismatch"
        proof = report.get("validation_proof")
        if not isinstance(proof, str) or len(proof) != 64 or not proof.isascii():
            return "mismatch"
        try:
            expected = _upstream_proof(stage, report, reports.get(f"{stage}_issues"))
        except (TypeError, ValueError, RecursionError):
            return "mismatch"
        if not hmac.compare_digest(proof, expected):
            return "mismatch"
    cleaning = reports["cleaning_report"]
    standardization = reports["standardization_report"]
    transformation = reports["transformation_report"]
    links = (
        (raw, cleaning.get("input_provenance")),
        (raw, reports["integrity_report"].get("input_provenance")),
        (cleaning.get("output_provenance"), standardization.get("input_provenance")),
        (standardization.get("output_provenance"), transformation.get("input_provenance")),
        (standardization.get("output_provenance"), reports["outlier_report"].get("input_provenance")),
        (transformation.get("output_provenance"), _dataframe_provenance(dataframe)),
    )
    if all(isinstance(source, str) and len(source) == 64 and source == destination
           for source, destination in links):
        return "verified"
    return "mismatch"


_UPSTREAM_REPORT_KEYS = {
    "integrity_report",
    "cleaning_report",
    "standardization_report",
    "outlier_issues",
    "outlier_report",
    "transformation_issues",
    "transformation_report",
}
_INTEGRITY_SEVERITIES = {
    "missing_identifier": "FAIL",
    "duplicate_identifier": "FAIL",
    "duplicate_identifier_conflict": "FAIL",
    "duplicate_row": "WARNING",
    "potential_identifier_collision_after_trim": "WARNING",
    "location_missing": "WARNING",
    "geographic_reference_not_verified": "WARNING",
    "location_pair_not_in_reference": "WARNING",
}
_OUTLIER_ISSUE_TYPES = {
    "required_value_missing",
    "numeric_conversion_error",
    "domain_violation",
    "population_boundary_pending",
    "conditional_dtype_pending",
    "iqr_computation_unavailable",
    "special_iqr_distribution",
    "statistical_outlier",
    "invalid_composite_format",
    "clinical_rule_pending",
}
_TRANSFORMATION_ISSUE_TYPES = {
    "integer_conversion_error",
    "numeric_conversion_error",
    "text_conversion_error",
    "rr_conversion_error",
    "rr_integer_overflow",
    "rr_integer_precision_loss",
    "rr_fractional_precision_loss",
    "unsupported_datetime_precision",
    "datetime_out_of_bounds",
    "date_conversion_error",
    "unknown_target_label",
    "missing_target_label",
    "missing_identifier",
    "blank_identifier",
    "fractional_rr_dtype_decision_pending",
    "all_missing_rr_nullable_int64_candidate",
}
_OUTLIER_WARNING_TYPES = {
    "population_boundary_pending", "conditional_dtype_pending", "special_iqr_distribution",
    "statistical_outlier", "clinical_rule_pending",
}
_TRANSFORMATION_WARNING_TYPES = {
    "fractional_rr_dtype_decision_pending", "all_missing_rr_nullable_int64_candidate",
}


def _is_nonnegative_integer(value: Any) -> bool:
    return (
        isinstance(value, numbers.Integral)
        and not isinstance(value, (bool, np.bool_))
        and int(value) >= 0
    )


def _matches_count(actual: Any, expected: int) -> bool:
    return _is_nonnegative_integer(actual) and actual == expected


def _matches_counts(actual: Any, expected: Mapping[str, int]) -> bool:
    return (
        isinstance(actual, Mapping)
        and set(actual) == set(expected)
        and all(_matches_count(actual[key], value) for key, value in expected.items())
    )


def _check_stage_rows(
    report: Mapping[str, Any],
    stage: str,
    row_count: int,
    column_count: int = 21,
    column_metrics: bool = True,
) -> list[str]:
    errors: list[str] = []
    keys = ["rows_before", "rows_after", "rows_removed"]
    if column_metrics:
        keys.extend(["columns_before", "columns_after", "columns_removed"])
    for key in keys:
        value = report.get(key)
        if not _is_nonnegative_integer(value):
            errors.append(f"{stage}.{key}_invalid")
    if not errors:
        if (
            int(report["rows_before"]) != row_count
            or int(report["rows_after"]) != row_count
            or (
                column_metrics
                and (
                    int(report["columns_before"]) != column_count
                    or int(report["columns_after"]) != column_count
                )
            )
            or (
                not column_metrics
                and (
                    not _is_nonnegative_integer(report.get("column_count"))
                    or int(report["column_count"]) != column_count
                )
            )
        ):
            errors.append(f"{stage}.structure_mismatch")
    if report.get("rows_removed") != 0 or (
        column_metrics and report.get("columns_removed") != 0
    ):
        errors.append(f"{stage}.retention_mismatch")
    retention = report.get("data_retention_percentage")
    if (
        isinstance(retention, (bool, np.bool_))
        or not isinstance(retention, numbers.Real)
        or not math.isfinite(float(retention))
        or float(retention) != 100.0
    ):
        errors.append(f"{stage}.retention_invalid")
    return errors


def _normalize_row_issues(
    source: Any,
    stage: str,
    allowed_types: set[str],
    warning_types: set[str],
    row_count: int,
    errors: list[str],
) -> list[dict[str, Any]]:
    if not isinstance(source, (list, tuple)):
        errors.append(f"{stage}.issues_invalid")
        return []
    normalized: list[dict[str, Any]] = []
    for issue in source:
        if not isinstance(issue, Mapping):
            errors.append(f"{stage}.issue_entry_invalid")
            continue
        issue_type = issue.get("issue_type")
        severity = issue.get("severity")
        review_status = issue.get("review_status")
        row_position = issue.get("row_position")
        column_name = issue.get("column_name")
        rule_identifier = issue.get("rule_identifier")
        if not isinstance(issue_type, str) or issue_type not in allowed_types:
            errors.append(f"{stage}.issue_type_unknown")
            continue
        if severity != ("WARNING" if issue_type in warning_types else "FAIL"):
            errors.append(f"{stage}.issue_severity_invalid")
            continue
        if not isinstance(rule_identifier, str) or not rule_identifier:
            errors.append(f"{stage}.rule_identifier_invalid")
            continue
        if not isinstance(column_name, str) or not column_name:
            errors.append(f"{stage}.column_name_invalid")
            continue
        if _missing(row_position):
            row_position = None
        elif isinstance(row_position, numbers.Integral) and not isinstance(
            row_position, (bool, np.bool_)
        ):
            row_position = int(row_position)
        elif isinstance(row_position, numbers.Real) and not isinstance(
            row_position, (bool, np.bool_)
        ):
            numeric_position = float(row_position)
            if not math.isfinite(numeric_position) or not numeric_position.is_integer():
                errors.append(f"{stage}.row_position_invalid")
                continue
            row_position = int(numeric_position)
        else:
            errors.append(f"{stage}.row_position_invalid")
            continue
        if row_position is not None and not 0 <= row_position < row_count:
            errors.append(f"{stage}.row_position_invalid")
            continue
        allowed_statuses = (
            {"unresolved"}
            if severity == "FAIL"
            else {"pending_review", "pending_decision"}
        )
        if not isinstance(review_status, str) or review_status not in allowed_statuses:
            errors.append(f"{stage}.resolution_evidence_missing")
            continue
        normalized.append({
            "issue_type": issue_type,
            "severity": severity,
            "review_status": review_status,
            "source": stage,
            "count": 1,
        })
    return normalized


def _normalize_upstream_reports(
    reports: Any,
    dataframe: pd.DataFrame,
) -> tuple[list[dict[str, Any]], list[str], str | None]:
    errors: list[str] = []
    if not isinstance(reports, Mapping):
        raise InvalidIssueInputError(
            "issues must be a mapping of the seven named upstream reports."
        )
    unknown_keys = set(reports).difference(_UPSTREAM_REPORT_KEYS)
    missing_keys = _UPSTREAM_REPORT_KEYS.difference(reports)
    if unknown_keys:
        errors.append("upstream_report_keys_unknown")
    if missing_keys:
        errors.append("upstream_reports_missing")

    row_count = len(dataframe)
    normalized: list[dict[str, Any]] = []

    def report_mapping(key: str) -> Mapping[str, Any] | None:
        report = reports.get(key)
        if not isinstance(report, Mapping):
            errors.append(f"{key}_invalid")
            return None
        return report

    integrity = report_mapping("integrity_report")
    geographic_status: str | None = None
    integrity_issue_counts: dict[str, int] = {}
    if integrity is not None:
        structure = integrity.get("structure_summary")
        identifier = integrity.get("identifier_uniqueness")
        duplicates = integrity.get("duplicate_identifier_summary")
        conflicts = integrity.get("duplicate_identifier_conflict_summary")
        collisions = integrity.get("potential_identifier_collision_after_trimming")
        geographic = integrity.get("geographic_verification")
        aggregate = integrity.get("aggregate_issue_summary")
        if (
            not isinstance(structure, Mapping)
            or not _is_nonnegative_integer(structure.get("observation_count"))
            or not _is_nonnegative_integer(structure.get("column_count"))
            or int(structure["observation_count"]) != row_count
            or int(structure["column_count"]) != 21
        ):
            errors.append("integrity_report.structure_invalid")
        if not isinstance(identifier, Mapping):
            errors.append("integrity_report.identifier_metrics_missing")
        if not isinstance(duplicates, Mapping) or not isinstance(conflicts, Mapping):
            errors.append("integrity_report.duplicate_metrics_missing")
        if not isinstance(collisions, Mapping):
            errors.append("integrity_report.collision_metrics_missing")
        if not isinstance(geographic, Mapping):
            errors.append("integrity_report.geographic_metrics_missing")
        else:
            geographic_status = geographic.get("status")
            if geographic_status not in {"verified", "not verified"}:
                errors.append("integrity_report.geographic_status_invalid")
        if not isinstance(aggregate, Mapping):
            errors.append("integrity_report.aggregate_issues_missing")
        else:
            items = aggregate.get("issues")
            issue_count = aggregate.get("issue_count")
            if not isinstance(items, list) or not _is_nonnegative_integer(issue_count):
                errors.append("integrity_report.aggregate_issues_invalid")
                items = []
            if isinstance(items, list) and issue_count != len(items):
                errors.append("integrity_report.aggregate_issue_count_mismatch")
            seen_issue_keys: set[tuple[str, str]] = set()
            integrity_statuses: list[str] = []
            for item in items if isinstance(items, list) else []:
                if not isinstance(item, Mapping):
                    errors.append("integrity_report.issue_entry_invalid")
                    continue
                code = item.get("code")
                severity = item.get("severity")
                count = item.get("count")
                if not isinstance(code, str) or code not in _INTEGRITY_SEVERITIES:
                    errors.append("integrity_report.issue_type_unknown")
                    continue
                if (
                    severity != _INTEGRITY_SEVERITIES[code]
                    or not _is_nonnegative_integer(count)
                    or (count == 0 and code != "geographic_reference_not_verified")
                ):
                    errors.append("integrity_report.issue_count_or_severity_invalid")
                    continue
                key = (str(code), str(severity))
                if key in seen_issue_keys:
                    errors.append("integrity_report.issue_duplicate")
                    continue
                seen_issue_keys.add(key)
                integrity_issue_counts[str(code)] = int(count)
                integrity_statuses.append(str(severity))
                if code in {
                    "missing_identifier",
                    "duplicate_identifier",
                    "potential_identifier_collision_after_trim",
                } or count == 0:
                    continue
                normalized.append({
                    "issue_type": code,
                    "severity": severity,
                    "review_status": "unresolved" if severity == "FAIL" else "pending_review",
                    "source": "integrity_report",
                    "count": int(count),
                })
            expected_status = (
                "FAIL" if "FAIL" in integrity_statuses
                else "WARNING" if integrity_statuses
                else "PASS"
            )
            status = integrity.get("technical_integrity_status")
            if status != expected_status:
                errors.append("integrity_report.status_mismatch")
            if integrity.get("severity_precedence") != {
                "PASS": 0,
                "WARNING": 1,
                "FAIL": 2,
            }:
                errors.append("integrity_report.severity_precedence_invalid")
            if isinstance(geographic, Mapping):
                has_not_verified = any(
                    isinstance(item, Mapping)
                    and item.get("code") == "geographic_reference_not_verified"
                    for item in items if isinstance(items, list)
                )
                if (geographic_status == "not verified") != has_not_verified:
                    errors.append("integrity_report.geographic_evidence_mismatch")

    cleaning = report_mapping("cleaning_report")
    if cleaning is not None:
        if cleaning.get("cleaning_status") != "success":
            errors.append("cleaning_report.execution_status_invalid")
        errors.extend(_check_stage_rows(cleaning, "cleaning_report", row_count))
        unresolved = cleaning.get("unresolved_issues")
        if not isinstance(unresolved, list):
            errors.append("cleaning_report.issues_invalid")
            unresolved = []
        cleaning_types = {
            "missing_required_column": ("FAIL", "unresolved"),
            "missing_required_value": ("FAIL", "unresolved"),
            "duplicate_rows": ("WARNING", "retained"),
            "duplicate_ids": ("FAIL", "retained"),
            "duplicate_id_conflicts": ("FAIL", "retained"),
            "identifier_whitespace": ("WARNING", "reported_not_modified"),
        }
        for item in unresolved:
            if not isinstance(item, Mapping):
                errors.append("cleaning_report.issue_entry_invalid")
                continue
            issue_type = item.get("type")
            count = item.get("count")
            status = item.get("status")
            if not isinstance(issue_type, str) or issue_type not in cleaning_types:
                errors.append("cleaning_report.issue_type_unknown")
                continue
            severity, expected_review_status = cleaning_types[issue_type]
            if (
                not _is_nonnegative_integer(count)
                or count == 0
                or status != expected_review_status
            ):
                errors.append("cleaning_report.issue_count_or_status_invalid")
                continue
            if issue_type in {"missing_required_value", "duplicate_ids"}:
                continue
            normalized.append({
                "issue_type": issue_type,
                "severity": severity,
                "review_status": "unresolved" if severity == "FAIL" else "pending_review",
                "source": "cleaning_report",
                "count": int(count),
            })

    standardization = report_mapping("standardization_report")
    if standardization is not None:
        dictionary_version = standardization.get("dictionary_version")
        if not isinstance(dictionary_version, str) or not dictionary_version.strip():
            errors.append("standardization_report.dictionary_version_invalid")
        if standardization.get("standardization_execution_status") != "success":
            errors.append("standardization_report.execution_status_invalid")
        errors.extend(
            _check_stage_rows(standardization, "standardization_report", row_count)
        )
        if standardization.get("target_status_diare_unchanged") is not True:
            errors.append("standardization_report.target_changed")
        unresolved = standardization.get("unresolved_issues")
        if not isinstance(unresolved, list):
            errors.append("standardization_report.issues_invalid")
            unresolved = []
        standardization_types = {
            "pending_mapping_observations": "WARNING",
            "unknown_categories": "WARNING",
        }
        seen_counts: dict[str, int] = {}
        for item in unresolved:
            if not isinstance(item, Mapping):
                errors.append("standardization_report.issue_entry_invalid")
                continue
            issue_type = item.get("type")
            count = item.get("count")
            if (
                not isinstance(issue_type, str)
                or issue_type not in standardization_types
                or not _is_nonnegative_integer(count)
                or count == 0
                or item.get("status") != "retained"
            ):
                errors.append("standardization_report.issue_count_or_status_invalid")
                continue
            seen_counts[issue_type] = seen_counts.get(issue_type, 0) + int(count)
            normalized.append({
                "issue_type": issue_type,
                "severity": standardization_types[issue_type],
                "review_status": "pending_review",
                "source": "standardization_report",
                "count": int(count),
            })
        if not _is_nonnegative_integer(standardization.get("pending_mapping_observation_count")):
            errors.append("standardization_report.pending_mapping_count_invalid")
        elif standardization.get("pending_mapping_observation_count") != seen_counts.get(
            "pending_mapping_observations", 0
        ):
            errors.append("standardization_report.pending_mapping_count_mismatch")
        if "imunisasi_rotavirus" in dataframe.columns:
            observed_pending = int(sum(
                not _missing(value) and value in {"Ya", "Tidak"}
                for value in dataframe["imunisasi_rotavirus"].tolist()
            ))
            if standardization.get("pending_mapping_observation_count") != observed_pending:
                errors.append("standardization_report.pending_mapping_data_mismatch")
        unknown_counts = standardization.get("unknown_category_counts")
        if not isinstance(unknown_counts, Mapping) or any(
            not isinstance(value, numbers.Integral)
            or isinstance(value, (bool, np.bool_))
            or int(value) < 0
            for value in unknown_counts.values()
        ):
            errors.append("standardization_report.unknown_counts_invalid")
        elif sum(int(value) for value in unknown_counts.values()) != seen_counts.get(
            "unknown_categories", 0
        ):
            errors.append("standardization_report.unknown_count_mismatch")

    outlier_issues = reports.get("outlier_issues")
    outlier_report = report_mapping("outlier_report")
    outlier_issue_rows: list[dict[str, Any]] = []
    if not isinstance(outlier_issues, pd.DataFrame):
        errors.append("outlier_issues.invalid")
    elif list(outlier_issues.columns) != [
        "row_position",
        "column_name",
        "rule_identifier",
        "issue_type",
        "severity",
        "review_status",
    ]:
        errors.append("outlier_issues.schema_invalid")
    else:
        outlier_issue_rows = outlier_issues.to_dict(orient="records")
        normalized.extend(_normalize_row_issues(
            outlier_issue_rows,
            "outlier_issues",
            _OUTLIER_ISSUE_TYPES,
            _OUTLIER_WARNING_TYPES,
            row_count,
            errors,
        ))
    if outlier_report is not None:
        if outlier_report.get("execution_status") != "success":
            errors.append("outlier_report.execution_status_invalid")
        errors.extend(
            _check_stage_rows(
                outlier_report,
                "outlier_report",
                row_count,
                column_metrics=False,
            )
        )
        expected_type_counts: dict[str, int] = {}
        blocking_count = warning_count = 0
        for row in outlier_issue_rows:
            issue_type = row.get("issue_type")
            if not isinstance(issue_type, str):
                continue
            expected_type_counts[issue_type] = expected_type_counts.get(issue_type, 0) + 1
            if row.get("severity") == "FAIL":
                blocking_count += 1
            elif row.get("severity") == "WARNING":
                warning_count += 1
        if not _matches_count(outlier_report.get("total_issue_events"), len(outlier_issue_rows)):
            errors.append("outlier_report.event_count_mismatch")
        if not _matches_counts(outlier_report.get("issue_counts_by_type"), expected_type_counts):
            errors.append("outlier_report.issue_counts_mismatch")
        if not _matches_count(outlier_report.get("blocking_issue_count"), blocking_count):
            errors.append("outlier_report.blocking_count_mismatch")
        if not _matches_count(outlier_report.get("warning_issue_count"), warning_count):
            errors.append("outlier_report.warning_count_mismatch")
        expected_status = (
            "FAIL" if blocking_count else "WARNING" if warning_count else "PASS"
        )
        if outlier_report.get("quality_status") != expected_status:
            errors.append("outlier_report.quality_status_mismatch")

    transformation_issues = reports.get("transformation_issues")
    transformation_report = report_mapping("transformation_report")
    if not isinstance(transformation_issues, (list, tuple)):
        errors.append("transformation_issues.invalid")
        transformation_issues = []
    normalized.extend(_normalize_row_issues(
        transformation_issues,
        "transformation_issues",
        _TRANSFORMATION_ISSUE_TYPES,
        _TRANSFORMATION_WARNING_TYPES,
        row_count,
        errors,
    ))
    if transformation_report is not None:
        if transformation_report.get("execution_status") != "success":
            errors.append("transformation_report.execution_status_invalid")
        if not all(_matches_count(transformation_report.get(key), count) for key, count in {
            "input_row_count": row_count,
            "output_row_count": row_count,
            "input_column_count": 21,
            "output_column_count": 26,
            "rows_removed": 0,
        }.items()):
            errors.append("transformation_report.structure_invalid")
        expected_type_counts: dict[str, int] = {}
        expected_column_counts: dict[str, int] = {}
        blocking_count = warning_count = 0
        for issue in transformation_issues:
            if not isinstance(issue, Mapping):
                continue
            issue_type = issue.get("issue_type")
            column_name = issue.get("column_name")
            if not isinstance(issue_type, str) or not isinstance(column_name, str):
                continue
            expected_type_counts[issue_type] = expected_type_counts.get(issue_type, 0) + 1
            expected_column_counts[column_name] = expected_column_counts.get(column_name, 0) + 1
            if issue.get("severity") == "FAIL":
                blocking_count += 1
            elif issue.get("severity") == "WARNING":
                warning_count += 1
        if not _matches_counts(transformation_report.get("issue_counts_by_type"), expected_type_counts):
            errors.append("transformation_report.issue_counts_mismatch")
        if not _matches_counts(transformation_report.get("issue_counts_by_column"), expected_column_counts):
            errors.append("transformation_report.column_counts_mismatch")
        if not _matches_count(transformation_report.get("blocking_issue_count"), blocking_count):
            errors.append("transformation_report.blocking_count_mismatch")
        if not _matches_count(transformation_report.get("warning_issue_count"), warning_count):
            errors.append("transformation_report.warning_count_mismatch")
        if not _matches_count(transformation_report.get("conversion_error_count"), blocking_count):
            errors.append("transformation_report.conversion_count_mismatch")
        if not _matches_count(transformation_report.get("pending_decision_issue_count"), warning_count):
            errors.append("transformation_report.pending_count_mismatch")
        expected_status = (
            "FAIL" if blocking_count else "WARNING" if warning_count else "PASS"
        )
        if transformation_report.get("quality_status") != expected_status:
            errors.append("transformation_report.quality_status_mismatch")

    return normalized, errors, geographic_status


def _structure_failure_report(
    dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    baseline: Mapping[str, Any],
) -> dict[str, Any]:
    detail = "DataFrame columns are duplicated or do not exactly match the canonical schema."
    return {
        "rule_identifier": "canonical_data_quality_gate",
        "rule_version": VALIDATION_RULE_VERSION,
        "schema_version": schema.get("schema_version"),
        "execution_status": "success",
        "quality_gate": "FAIL",
        "validation_checks": [{
            "name": "canonical_schema",
            "status": "FAIL",
            "numerator": None,
            "denominator": None,
            "detail": detail,
        }],
        "before_after_primary_metrics": {
            "before": {
                "row_count": baseline["row_count"],
                "primary_column_count": 21,
                "primary_missing": baseline["primary_missing"],
                "primary_filled": baseline["primary_filled"],
                "primary_completeness_percentage": None,
                "primary_complete_rows": baseline["primary_complete_rows"],
            },
            "after": {
                "row_count": len(dataframe),
                "primary_column_count": None,
                "primary_missing": None,
                "primary_filled": None,
                "primary_completeness_percentage": None,
                "primary_complete_rows": None,
                "status": "not computable",
            },
        },
        "retention": {
            "numerator": len(dataframe),
            "denominator": baseline["row_count"],
            "percentage": len(dataframe) / baseline["row_count"] * 100,
            "status": "computed",
        },
        "completeness_26_columns": {
            "overall_missing": None,
            "overall_filled": None,
            "overall_total": None,
            "overall_completeness_percentage": None,
            "derived_missing": {column: None for column in DERIVED_COLUMNS},
            "status": "not computable",
        },
        "blocking_issues": [{
            "rule_identifier": "schema_mismatch",
            "issue_type": "schema_mismatch",
            "severity": "FAIL",
            "review_status": "unresolved",
            "detail": detail,
        }],
        "blocking_issue_summary": {
            "count": 1,
            "issue_types": ["schema_mismatch"],
        },
        "warning_issues": [],
        "warning_issue_summary": {"count": 0, "issue_types": []},
        "upstream_issue_summary": {
            "fail_count": 0,
            "warning_count": 0,
            "issue_counts_by_type": {},
        },
        "target_summary": {
            "missing_count": None,
            "unknown_label_count": None,
            "inconsistent_label_count": None,
        },
        "export_eligibility": {
            "export_eligible": False,
            "candidate_export_eligible": False,
            "final_export_eligible": False,
        },
        "dataframe_fingerprint": None,
        "validation_binding_signature": None,
        "input_dataframe_mutated": False,
    }


def _check(
    checks: list[dict[str, Any]],
    name: str,
    status: str,
    numerator: int | None = None,
    denominator: int | None = None,
    detail: str = "",
) -> None:
    checks.append({
        "name": name,
        "status": status,
        "numerator": numerator,
        "denominator": denominator,
        "detail": detail,
    })


def validate_output(
    dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    required_rules: Mapping[str, Any],
    issues: Any,
    baseline_profile: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate canonical 26-column data and return an aggregate JSON-safe gate."""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if dataframe.empty:
        raise InvalidValidationSchemaError("Validation requires at least one observation.")
    attributes, primary_columns, derived_columns = _validate_schema(schema)
    rules = _validate_rules(required_rules)
    baseline = _validate_baseline(baseline_profile)
    if baseline["row_count"] != len(dataframe):
        baseline_mismatch = True
    else:
        baseline_mismatch = False
    expected_columns = primary_columns + derived_columns
    if (
        dataframe.columns.has_duplicates
        or list(dataframe.columns) != expected_columns
    ):
        return _structure_failure_report(dataframe, schema, baseline)
    upstream, upstream_input_errors, geographic_status = _normalize_upstream_reports(
        issues,
        dataframe,
    )
    baseline_provenance = _baseline_provenance(baseline_profile, issues, dataframe)
    before = dataframe.copy(deep=True)

    checks: list[dict[str, Any]] = []
    blocking: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    def block(code: str, detail: str) -> None:
        blocking.append({
            "rule_identifier": code,
            "issue_type": code,
            "severity": "FAIL",
            "review_status": "unresolved",
            "detail": detail,
        })
        _check(checks, code, "FAIL", detail=detail)

    def warn(code: str, detail: str) -> None:
        warnings.append({
            "rule_identifier": code,
            "issue_type": code,
            "severity": "WARNING",
            "review_status": "pending_review",
            "detail": detail,
        })
        _check(checks, code, "WARNING", detail=detail)

    for upstream_error in upstream_input_errors:
        block(
            "upstream_report_invalid",
            "An upstream report is incomplete, inconsistent, or has an unsupported structure.",
        )
    if baseline_provenance == "mismatch":
        block(
            "baseline_provenance_mismatch",
            "The profiled source and canonical output could not be reconciled across stages.",
        )
    elif baseline_provenance == "verified":
        cleaning_report = issues["cleaning_report"]
        baseline_metrics = (
            (cleaning_report.get("missing_before"), baseline["primary_missing"]),
            (cleaning_report.get("complete_rows_before"), baseline["primary_complete_rows"]),
        )
        if any(not _is_nonnegative_integer(actual) or actual != expected
               for actual, expected in baseline_metrics):
            block("baseline_missing_mismatch", "Profiled missing cells or complete rows differ from cleaning input.")
    if baseline_mismatch:
        block(
            "retention_mismatch",
            "Output row count differs from the baseline input row count.",
        )

    _check(checks, "canonical_schema", "PASS", 26, 26)

    dtype_failures = 0
    dtype_checked = 0
    rr_pending = False
    derived_expected = {
        "tanggal_lengkap": "datetime64[ns]",
        "tahun": "Int64",
        "bulan": "Int64",
        "presisi_waktu": "string",
        "status_diare": "Int64",
    }
    primary_types = {
        "identifier": "string",
        "discrete_numeric": "Int64",
        "measurement_numeric": "Float64",
        "categorical": "string",
        "composite_clinical": "string",
        "temporal": "string",
        "target": "string",
    }
    for attribute in attributes:
        canonical = attribute["canonical_name"]
        if canonical not in dataframe.columns:
            dtype_failures += 1
            dtype_checked += 1
            continue
        if list(dataframe.columns).count(canonical) != 1:
            dtype_failures += 1
            dtype_checked += 1
            continue
        dtype_checked += 1
        actual = str(dataframe[canonical].dtype)
        semantic = attribute["semantic_type"]
        if canonical == "rr":
            if actual not in {"Int64", "Float64"}:
                dtype_failures += 1
            else:
                rr_pending = actual == "Float64" or any(
                    row.get("issue_type") in {
                        "fractional_rr_dtype_decision_pending",
                        "all_missing_rr_nullable_int64_candidate",
                    }
                    and row.get("column_name") == "rr"
                    for row in upstream
                )
        else:
            expected = (
                "Float64"
                if semantic == "measurement_numeric"
                else primary_types[semantic]
            )
            if actual != expected:
                dtype_failures += 1
    for column, expected in derived_expected.items():
        dtype_checked += 1
        if column not in dataframe.columns or str(dataframe[column].dtype) != expected:
            dtype_failures += 1
    if dtype_failures:
        block("dtype_mismatch", "Canonical or derived dtypes do not match contract.")
    else:
        _check(checks, "dtype_contract", "PASS", dtype_checked, dtype_checked)
    if rr_pending:
        warn("pending_rr_dtype", "RR remains a pending conditional dtype decision.")

    missing_id = blank_id = duplicate_groups = nontext_id = 0
    id_denominator = id_valid = duplicate_occurrences = duplicate_group_rows = 0
    trim_collision_groups = trim_collision_rows = 0
    if "id_balita" not in dataframe.columns:
        block("missing_identifier_column", "Identifier column is unavailable.")
    else:
        ids = dataframe["id_balita"]
        if str(ids.dtype) != "string":
            block("identifier_dtype", "Identifier is not nullable string dtype.")
        missing_id = int(ids.isna().sum())
        id_values = ids.tolist()
        blank_id = sum(
            isinstance(value, str) and not value.strip()
            for value in id_values
            if not _missing(value)
        )
        nontext_id = sum(
            not _missing(value) and not isinstance(value, str)
            for value in id_values
        )
        if nontext_id:
            block("identifier_representation", "Identifier contains non-text values.")
        valid_mask = ids.map(
            lambda value: isinstance(value, str) and bool(value.strip())
        )
        valid_ids = ids.loc[valid_mask]
        id_denominator = int(len(valid_ids))
        id_valid = int(valid_ids.nunique(dropna=True))
        duplicate_occurrences = id_denominator - id_valid
        duplicate_rows_mask = valid_ids.duplicated(keep=False)
        duplicate_group_rows = int(duplicate_rows_mask.sum())
        duplicate_groups = int(valid_ids.loc[duplicate_rows_mask].nunique())
        trimmed_groups: dict[str, set[str]] = {}
        for value in valid_ids.tolist():
            trimmed_groups.setdefault(value.strip(), set()).add(value)
        collision_keys = {
            key for key, raw_values in trimmed_groups.items()
            if len(raw_values) > 1
        }
        trim_collision_groups = len(collision_keys)
        trim_collision_rows = sum(
            value.strip() in collision_keys for value in valid_ids.tolist()
        )
        if missing_id:
            block("missing_identifier", "Identifier contains missing values.")
        if blank_id:
            block("blank_identifier", "Identifier contains blank or whitespace-only values.")
        if duplicate_group_rows:
            block("duplicate_identifier", "Identifier has unresolved duplicates.")
        if trim_collision_groups:
            warn(
                "potential_identifier_trim_collision",
                "Distinct identifiers collide after whitespace trimming; values were not changed.",
            )
        if not (missing_id or blank_id or nontext_id or duplicate_group_rows):
            _check(
                checks,
                "identifier_validation",
                "PASS",
                id_valid,
                id_denominator,
            )

    integrity_report = issues.get("integrity_report") if isinstance(issues, Mapping) else None
    if isinstance(integrity_report, Mapping) and "id_balita" in dataframe.columns:
        (
            integrity_ids, completeness, duplicate_summary, conflict_summary, collision_summary,
        ) = (
            item if isinstance(item, Mapping) else {}
            for item in (
                integrity_report.get("identifier_uniqueness"),
                integrity_report.get("identifier_completeness"),
                integrity_report.get("duplicate_identifier_summary"),
                integrity_report.get("duplicate_identifier_conflict_summary"),
                integrity_report.get("potential_identifier_collision_after_trimming"),
            )
        )
        source_nonmissing = dataframe["id_balita"].dropna()
        source_duplicate_mask = source_nonmissing.duplicated(keep=False)
        source_duplicate_occurrences = int(
            source_nonmissing.duplicated(keep="first").sum()
        )
        source_duplicate_group_rows = int(source_duplicate_mask.sum())
        source_duplicate_groups = int(
            source_nonmissing.loc[source_duplicate_mask].nunique()
        )
        source_trim_collisions: dict[str, set[str]] = {}
        for value in source_nonmissing.tolist():
            if isinstance(value, str) and value.strip():
                source_trim_collisions.setdefault(value.strip(), set()).add(value)
        source_trim_collision_groups = sum(
            len(values) > 1 for values in source_trim_collisions.values()
        )
        integrity_metric_values = (
            (integrity_ids.get("unique_non_missing_ids"), int(source_nonmissing.nunique())),
            (
                integrity_ids.get("duplicate_ids_after_first"),
                source_duplicate_occurrences,
            ),
            (
                integrity_ids.get("duplicate_id_group_count"),
                source_duplicate_groups,
            ),
            (
                integrity_ids.get("rows_in_duplicate_id_groups"),
                source_duplicate_group_rows,
            ),
            (
                duplicate_summary.get("duplicate_id_count"),
                source_duplicate_group_rows,
            ),
            (
                completeness.get("total_observations"),
                len(dataframe),
            ),
            (
                completeness.get("non_missing_ids"),
                len(source_nonmissing),
            ),
            (
                completeness.get("missing_ids"),
                missing_id,
            ),
            (
                collision_summary.get("duplicate_id_count"),
                source_trim_collision_groups,
            ),
        )
        if any(
            not _is_nonnegative_integer(actual) or int(actual) != expected
            for actual, expected in integrity_metric_values
        ):
            block(
                "upstream_report_invalid",
                "Integrity identifier metrics do not match the canonical data.",
            )
        conflict_groups = conflict_summary.get("conflict_group_count")
        conflict_rows = conflict_summary.get("affected_row_count")
        if (
            not _is_nonnegative_integer(conflict_groups)
            or not _is_nonnegative_integer(conflict_rows)
        ):
            block(
                "upstream_report_invalid",
                "Integrity conflict metrics are invalid.",
            )
        elif conflict_groups:
            block(
                "duplicate_identifier_conflict",
                "One or more duplicate identifier groups contain conflicting records.",
            )
        integrity_aggregate = integrity_report.get("aggregate_issue_summary", {})
        aggregate_items = (
            integrity_aggregate.get("issues", [])
            if isinstance(integrity_aggregate, Mapping)
            else []
        )
        if not isinstance(aggregate_items, list):
            aggregate_items = []
        integrity_issue_counts = {
            item.get("code"): item.get("count")
            for item in aggregate_items
            if isinstance(item, Mapping) and isinstance(item.get("code"), str)
        }
        expected_integrity_counts = {
            "missing_identifier": missing_id,
            "duplicate_identifier": source_duplicate_group_rows,
            "duplicate_identifier_conflict": conflict_groups,
            "potential_identifier_collision_after_trim": source_trim_collision_groups,
        }
        if any(
            integrity_issue_counts.get(code, 0) != count
            for code, count in expected_integrity_counts.items()
        ):
            block(
                "upstream_report_invalid",
                "Integrity issue counts do not match identifier metrics.",
            )

    required_missing = 0
    allowed_missing = 0
    required_checked = 0
    for attribute in attributes:
        canonical = attribute["canonical_name"]
        if canonical not in dataframe.columns:
            if attribute["required_field"]:
                block("missing_required_column", "A required primary column is unavailable.")
            continue
        if list(dataframe.columns).count(canonical) != 1:
            continue
        missing_count = int(dataframe[canonical].isna().sum())
        if attribute["required_field"] or attribute["nullable_policy"] == "not_nullable":
            required_checked += 1
            required_missing += missing_count
        else:
            allowed_missing += missing_count
    if required_missing:
        block("missing_required_value", "A required primary value is missing.")
    else:
        _check(checks, "required_values", "PASS", required_checked, required_checked)

    target_fail = False
    missing_target = unknown_target = inconsistent_target = 0
    if "status_diare_label" not in dataframe.columns or "status_diare" not in dataframe.columns:
        block("missing_target_column", "Target label or numeric target is unavailable.")
        target_fail = True
    else:
        labels = dataframe["status_diare_label"]
        numeric = dataframe["status_diare"]
        missing_target = int(labels.isna().sum() + numeric.isna().sum())
        unknown_target = int(sum(
            not _missing(label) and label not in {"Diare", "Tidak Diare"}
            for label in labels.tolist()
        ))
        invalid_numeric = int(sum(
            not _missing(value) and value not in {0, 1}
            for value in numeric.tolist()
        ))
        inconsistent_target = int(sum(
            not _missing(label)
            and not _missing(value)
            and (
                (label == "Diare" and value != 1)
                or (label == "Tidak Diare" and value != 0)
            )
            for label, value in zip(labels.tolist(), numeric.tolist())
        ))
        if missing_target:
            block("missing_target", "Target contains missing values.")
            target_fail = True
        if unknown_target:
            block("unknown_target_label", "Target contains an unknown label.")
            target_fail = True
        if invalid_numeric:
            block("invalid_binary_target", "Numeric target contains values other than 0 or 1.")
            target_fail = True
        if inconsistent_target:
            block("target_label_mapping_conflict", "Label and numeric target conflict.")
            target_fail = True
        if not target_fail:
            _check(checks, "target_consistency", "PASS", len(dataframe), len(dataframe))

    domain_valid = domain_denominator = 0
    integer_columns = [
        "umur_bulan",
        "frekuensi_makan_24_jam_terakhir",
        "frekuensi_bab_24_jam",
    ]
    positive_columns = ["bb_kg", "tb_cm", "rr"]
    temperature_columns = ["suhu"]
    for column in integer_columns:
        if column not in dataframe.columns:
            continue
        if list(dataframe.columns).count(column) != 1:
            continue
        for value in dataframe[column].tolist():
            if _missing(value):
                continue
            domain_denominator += 1
            number = _number(value)
            if number is not None and number.is_integer() and number >= 0:
                domain_valid += 1
    for column in positive_columns:
        if column not in dataframe.columns:
            continue
        if list(dataframe.columns).count(column) != 1:
            continue
        for value in dataframe[column].tolist():
            if _missing(value):
                continue
            domain_denominator += 1
            number = _number(value)
            if number is not None and number > 0:
                domain_valid += 1
    for column in temperature_columns:
        if column not in dataframe.columns:
            continue
        if list(dataframe.columns).count(column) != 1:
            continue
        for value in dataframe[column].tolist():
            if _missing(value):
                continue
            domain_denominator += 1
            if _number(value) is not None:
                domain_valid += 1
    for column, bounds in {"spo2": [0.0, 100.0]}.items():
        if column not in dataframe.columns:
            continue
        if list(dataframe.columns).count(column) != 1:
            continue
        for value in dataframe[column].tolist():
            if _missing(value):
                continue
            domain_denominator += 1
            number = _number(value)
            if number is not None and bounds[0] <= number <= bounds[1]:
                domain_valid += 1
    td_valid = td_denominator = 0
    separator = rules["td_components"]["TD"]
    if "td" in dataframe.columns and list(dataframe.columns).count("td") == 1:
        for value in dataframe["td"].tolist():
            if _missing(value):
                continue
            td_denominator += 1
            valid = False
            if isinstance(value, str) and separator in value:
                parts = value.split(separator)
                if len(parts) == 2:
                    first = _number(parts[0].strip())
                    second = _number(parts[1].strip())
                    valid = first is not None and second is not None
            if valid:
                td_valid += 1
    domain_denominator += td_denominator
    domain_valid += td_valid
    domain_invalid = domain_denominator - domain_valid
    if domain_invalid:
        block("technical_domain_violation", "Canonical values violate technical domains.")
    else:
        _check(
            checks,
            "technical_domains",
            "PASS",
            domain_valid,
            domain_denominator,
        )

    # Category and water alias checks.
    unlisted_category_count = 0
    for attribute in attributes:
        canonical = attribute["canonical_name"]
        allowed = attribute.get("allowed_values")
        if (
            attribute["semantic_type"] == "categorical"
            and isinstance(allowed, list)
            and allowed
            and canonical in dataframe.columns
        ):
            unlisted_category_count += int(sum(
                not _missing(value) and value not in allowed
                for value in dataframe[canonical].tolist()
            ))
    if unlisted_category_count:
        warn(
            "unknown_observational_category",
            "Unknown or uncatalogued categorical values remain for review.",
        )
    if "sumber_air" in dataframe.columns:
        alias_count = int(sum(
            not _missing(value) and value in {"Sumur", "PDAM"}
            for value in dataframe["sumber_air"].tolist()
        ))
        if alias_count:
            block(
                "unstandardized_water_alias",
                "Approved Sumber Air aliases remain in the canonical dataset.",
            )

    # Temporal source/derived consistency.
    temporal_fail = 0
    temporal_checked = 0
    temporal_columns = [
        "tgl_diagnosa",
        "tanggal_lengkap",
        "tahun",
        "bulan",
        "presisi_waktu",
    ]
    if all(column in dataframe.columns for column in temporal_columns):
        month_lookup = {
            "januari": 1,
            "februari": 2,
            "maret": 3,
            "april": 4,
            "mei": 5,
            "juni": 6,
            "juli": 7,
            "agustus": 8,
            "september": 9,
            "oktober": 10,
            "november": 11,
            "desember": 12,
        }
        for source, full_date, year, month, precision in zip(
            dataframe["tgl_diagnosa"].tolist(),
            dataframe["tanggal_lengkap"].tolist(),
            dataframe["tahun"].tolist(),
            dataframe["bulan"].tolist(),
            dataframe["presisi_waktu"].tolist(),
        ):
            temporal_checked += 1
            valid = True
            if _missing(precision):
                valid = False
            elif precision == "Tanggal lengkap":
                parsed_source = _parse_exact_source_date(source)
                if (
                    parsed_source is None
                    or _missing(full_date)
                    or _missing(year)
                    or _missing(month)
                    or not isinstance(full_date, (pd.Timestamp, datetime))
                ):
                    valid = False
                else:
                    try:
                        full_timestamp = pd.Timestamp(full_date)
                        valid = (
                            full_timestamp.date() == parsed_source.date()
                            and full_timestamp.time() == datetime.min.time()
                            and full_timestamp.nanosecond == 0
                            and int(year) == parsed_source.year
                            and int(month) == parsed_source.month
                        )
                    except (TypeError, ValueError, OverflowError):
                        valid = False
            elif precision == "Bulan saja":
                if not _missing(full_date) or not _missing(year):
                    valid = False
                if (
                    _missing(month)
                    or isinstance(month, (bool, np.bool_))
                    or not isinstance(month, (int, np.integer))
                    or not 1 <= int(month) <= 12
                ):
                    valid = False
                if (
                    not isinstance(source, str)
                    or _missing(month)
                    or isinstance(month, (bool, np.bool_))
                    or not isinstance(month, (int, np.integer))
                    or month_lookup.get(source.casefold()) != int(month)
                ):
                    valid = False
            elif precision == "Tidak diketahui":
                if not (
                    _missing(source)
                    and _missing(full_date)
                    and _missing(year)
                    and _missing(month)
                ):
                    valid = False
            else:
                valid = False
            if not valid:
                temporal_fail += 1
    if temporal_fail:
        block(
            "temporal_consistency",
            "Temporal source and derived precision relationships are inconsistent.",
        )
    else:
        _check(
            checks,
            "temporal_consistency",
            "PASS",
            temporal_checked - temporal_fail,
            temporal_checked,
        )

    # Upstream issue integration.
    upstream_fail = upstream_warning = 0
    upstream_counts: dict[str, int] = {}
    upstream_source_counts: dict[str, dict[str, int]] = {}
    for row in upstream:
        issue_type = row["issue_type"]
        source = row["source"]
        count = row["count"]
        upstream_counts[issue_type] = upstream_counts.get(issue_type, 0) + count
        source_counts = upstream_source_counts.setdefault(source, {})
        source_counts[issue_type] = source_counts.get(issue_type, 0) + count
        if (
            row.get("severity") == "FAIL"
            and row.get("review_status", "unresolved") not in {"resolved", "verified"}
        ):
            upstream_fail += count
        elif row.get("severity") == "WARNING":
            upstream_warning += count
    if upstream_fail:
        block(
            "upstream_blocking_issue",
            "One or more upstream unresolved FAIL issues remain.",
        )
    if upstream_warning:
        warn(
            "upstream_warnings",
            "Unresolved upstream warnings remain for review.",
        )

    # Dynamic pending decisions.
    if geographic_status != "verified":
        warn(
            "geographic_reference_unavailable",
            "Official geographic reference verification remains unavailable.",
        )

    # Before-after and structure metrics.
    if isinstance(baseline.get("dataset_overview"), Mapping):
        overview = baseline["dataset_overview"]
        baseline_rows = int(overview["row_count"])
        baseline_missing = int(overview["total_missing_cells"])
        baseline_filled = int(
            overview.get("filled_cell_count", baseline_rows * 21 - baseline_missing)
        )
        baseline_complete = int(overview["complete_row_count"])
    else:
        baseline_rows = int(baseline["row_count"])
        baseline_missing = int(baseline["primary_missing"])
        baseline_filled = int(baseline["primary_filled"])
        baseline_complete = int(baseline["primary_complete_rows"])

    primary_present = [
        column
        for column in primary_columns
        if column in dataframe.columns
        and list(dataframe.columns).count(column) == 1
    ]
    primary_missing = int(sum(
        dataframe[column].isna().sum()
        for column in primary_present
    ))
    primary_total = int(len(dataframe) * len(primary_present))
    primary_filled = int(primary_total - primary_missing)
    primary_complete = int(sum(
        row.dropna().shape[0] == len(primary_present)
        for _, row in dataframe[primary_present].iterrows()
    ))
    primary_completeness = (
        primary_filled / primary_total * 100
        if primary_total
        else None
    )
    baseline_completeness = (
        baseline_filled / (baseline_rows * 21) * 100
        if baseline_rows
        else None
    )
    retention = (
        len(dataframe) / baseline_rows * 100
        if baseline_rows
        else None
    )
    identifier_uniqueness = (
        id_valid / id_denominator * 100
        if id_denominator
        else None
    )

    derived_missing = {
        column: int(dataframe[column].isna().sum())
        if column in dataframe.columns
        else None
        for column in derived_columns
    }
    overall_missing = primary_missing + sum(
        count for count in derived_missing.values()
        if count is not None
    )
    overall_total = len(dataframe) * 26
    overall_completeness = (
        (overall_total - overall_missing) / overall_total * 100
        if overall_total
        else None
    )
    validity = {
        "technical_domains": {
            "numerator": domain_valid,
            "denominator": domain_denominator,
            "status": "computed" if domain_denominator else "not computable",
        },
        "td_format": {
            "numerator": td_valid,
            "denominator": td_denominator,
            "status": "computed" if td_denominator else "not computable",
        },
        "identifier": {
            "numerator": id_valid,
            "denominator": id_denominator,
            "status": "computed" if id_denominator else "not computable",
        },
    }

    if blocking:
        quality_gate = "FAIL"
    elif warnings:
        quality_gate = "WARNING"
    else:
        quality_gate = "PASS"
    if baseline_provenance != "verified":
        candidate_export = final_export = export_eligible = False
    elif quality_gate == "PASS":
        candidate_export = final_export = export_eligible = True
    elif quality_gate == "WARNING":
        export_eligible = False
        candidate_export = True
        final_export = False
    else:
        export_eligible = candidate_export = final_export = False

    report = {
        "rule_identifier": "canonical_data_quality_gate",
        "rule_version": VALIDATION_RULE_VERSION,
        "schema_version": schema.get("schema_version"),
        "category_dictionary_version": (
            issues["standardization_report"].get("dictionary_version")
            if isinstance(issues.get("standardization_report"), Mapping) else None
        ),
        "baseline_provenance": baseline_provenance,
        "execution_status": "success",
        "quality_gate": quality_gate,
        "validation_checks": checks,
        "before_after_primary_metrics": {
            "before": {
                "row_count": baseline_rows,
                "primary_column_count": 21,
                "primary_missing": baseline_missing,
                "primary_filled": baseline_filled,
                "primary_completeness_percentage": baseline_completeness,
                "primary_complete_rows": baseline_complete,
            },
            "after": {
                "row_count": len(dataframe),
                "primary_column_count": len(primary_present),
                "primary_missing": primary_missing,
                "primary_filled": primary_filled,
                "primary_completeness_percentage": primary_completeness,
                "primary_complete_rows": primary_complete,
            },
        },
        "retention": {
            "numerator": len(dataframe),
            "denominator": baseline_rows,
            "percentage": retention,
            "status": "computed" if baseline_rows else "not computable",
        },
        "identifier_uniqueness": {
            "numerator": id_valid,
            "denominator": id_denominator,
            "percentage": identifier_uniqueness,
            "status": "computed" if id_denominator else "not computable",
            "unique_valid_ids": id_valid,
            "valid_id_count": id_denominator,
            "duplicate_occurrences_after_first": duplicate_occurrences,
            "duplicate_group_count": duplicate_groups,
            "rows_belonging_to_duplicate_groups": duplicate_group_rows,
            "duplicate_count": duplicate_occurrences,
            "missing_count": missing_id,
            "blank_count": blank_id,
            "nontext_count": nontext_id,
            "potential_trim_collision_group_count": trim_collision_groups,
            "potential_trim_collision_row_count": trim_collision_rows,
        },
        "validity": validity,
        "completeness_26_columns": {
            "overall_missing": overall_missing,
            "overall_filled": overall_total - overall_missing,
            "overall_total": overall_total,
            "overall_completeness_percentage": overall_completeness,
            "derived_missing": derived_missing,
        },
        "missing_required_count": required_missing,
        "missing_allowed_count": allowed_missing,
        "target_summary": {
            "missing_count": missing_target,
            "unknown_label_count": unknown_target,
            "inconsistent_label_count": inconsistent_target,
        },
        "domain_summary": {
            "valid_numerator": domain_valid,
            "evaluated_denominator": domain_denominator,
            "invalid_count": domain_invalid,
            "status": "computed" if domain_denominator else "not computable",
        },
        "blocking_issues": blocking,
        "blocking_issue_summary": {
            "count": len(blocking),
            "issue_types": sorted({item["issue_type"] for item in blocking}),
        },
        "warning_issues": warnings,
        "warning_issue_summary": {
            "count": len(warnings),
            "issue_types": sorted({item["issue_type"] for item in warnings}),
        },
        "upstream_issue_summary": {
            "fail_count": upstream_fail,
            "warning_count": upstream_warning,
            "issue_counts_by_type": dict(sorted(upstream_counts.items())),
            "issue_counts_by_source": {
                source: dict(sorted(counts.items()))
                for source, counts in sorted(upstream_source_counts.items())
            },
        },
        "upstream_aggregate_issues": upstream,
        "pending_decisions": [
            "Umur tepat 60 bulan",
            "Fractional RR dtype",
            "Clinical thresholds",
            "Geographic reference",
            "Immunization mapping",
            "Target clinical definition",
        ],
        "export_eligibility": {
            "export_eligible": export_eligible,
            "candidate_export_eligible": candidate_export,
            "final_export_eligible": final_export,
        },
        "limitations": [
            "Technical checks do not establish clinical validity.",
            "No row or patient values are included.",
            "No data conversion or export is performed.",
        ],
        "input_dataframe_mutated": False,
    }
    fingerprint = dataframe_fingerprint(dataframe)
    report["dataframe_fingerprint"] = fingerprint
    report["validation_binding_signature"] = _validation_signature(report)
    json.dumps(report, allow_nan=False)
    pd.testing.assert_frame_equal(dataframe, before)
    return report
