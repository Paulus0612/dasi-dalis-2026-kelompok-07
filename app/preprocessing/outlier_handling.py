"""Flag statistical outliers and technical domain issues without editing data."""

from __future__ import annotations

import copy
import json
import math
import numbers
from datetime import date, datetime
from typing import Any, Mapping

import numpy as np
import pandas as pd

from .validation import _dataframe_provenance, _upstream_proof


RULE_VERSION = "1.0.0"
FLOATING_POINT_TOLERANCE = 1e-12

SOURCE_COLUMNS = [
    "ID BALITA",
    "Umur (bulan)",
    "Jenis Kelamin",
    "Kabupaten",
    "Kecamatan",
    "BB (kg)",
    "TB (cm)",
    "Jenis makanan dalam 24 jam terakhir",
    "Frekuensi makan dalam 24 jam terakhir",
    "Sumber Air",
    "Pengelolaan Air (Dimasak)",
    "Cuci tangan",
    "Imunisasi Rotavirus",
    "Frekuensi BAB 24 jam",
    "Bentuk feses",
    "Tgl Diagnosa",
    "TD",
    "RR",
    "Suhu",
    "SpO2",
    "Status Diare",
]

NUMERIC_COLUMNS = [
    "Umur (bulan)",
    "BB (kg)",
    "TB (cm)",
    "Frekuensi makan dalam 24 jam terakhir",
    "Frekuensi BAB 24 jam",
    "RR",
    "Suhu",
    "SpO2",
]

_APPROVED_DOMAIN_RULES: dict[str, Any] = {
    "rule_version": RULE_VERSION,
    "required_columns": [
        "ID BALITA",
        "Umur (bulan)",
        "Jenis Kelamin",
        "BB (kg)",
        "TB (cm)",
        "Jenis makanan dalam 24 jam terakhir",
        "Frekuensi makan dalam 24 jam terakhir",
        "Sumber Air",
        "Pengelolaan Air (Dimasak)",
        "Cuci tangan",
        "Imunisasi Rotavirus",
        "Frekuensi BAB 24 jam",
        "Bentuk feses",
        "Status Diare",
    ],
    "numeric_columns": {
        "Umur (bulan)": {"kind": "integer_nonnegative", "warning_value": 60},
        "BB (kg)": {"kind": "positive"},
        "TB (cm)": {"kind": "positive"},
        "Frekuensi makan dalam 24 jam terakhir": {
            "kind": "integer_nonnegative",
        },
        "Frekuensi BAB 24 jam": {"kind": "integer_nonnegative"},
        "RR": {"kind": "positive", "fractional_dtype_pending": True},
        "Suhu": {"kind": "finite_numeric", "clinical_limits_pending": True},
        "SpO2": {"kind": "inclusive_range", "minimum": 0, "maximum": 100},
    },
    "composite_columns": {
        "TD": {
            "kind": "two_finite_numeric_components",
            "separator": "/",
            "clinical_limits_pending": True,
        },
    },
    "pending_decisions": [
        "Batas populasi untuk umur 60 bulan belum dikonfirmasi.",
        "Tipe tujuan RR jika terdapat nilai pecahan belum diputuskan.",
        "Unit dan batas klinis Suhu belum dikonfirmasi.",
        "Unit dan batas klinis TD belum dikonfirmasi.",
    ],
}

ISSUE_COLUMNS = [
    "row_position",
    "column_name",
    "rule_identifier",
    "issue_type",
    "severity",
    "review_status",
]


class OutlierHandlingError(Exception):
    """Base exception for outlier and invalid value handling."""


class EmptyDataFrameError(OutlierHandlingError):
    """Raised when the source DataFrame contains no observations."""


class OutlierStructureError(OutlierHandlingError):
    """Raised when the DataFrame structure does not match the source schema."""


class InvalidDomainRulesError(OutlierHandlingError):
    """Raised when domain rules are missing, malformed, or unapproved."""


class InvalidIQRConfigurationError(OutlierHandlingError):
    """Raised when IQR parameters differ from the approved V1 configuration."""


def default_domain_rules() -> dict[str, Any]:
    """Return a fresh copy of the approved technical rules for Phase 3.7."""
    return copy.deepcopy(_APPROVED_DOMAIN_RULES)


def _is_missing(value: Any) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return True
    if isinstance(value, (bool, np.bool_)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _to_finite_number(value: Any) -> float | None:
    if _is_missing(value):
        return None
    if isinstance(value, (bool, np.bool_, datetime, date, np.datetime64)):
        return None
    if isinstance(value, (complex, np.complexfloating)):
        return None
    if not isinstance(value, (str, numbers.Real, np.integer, np.floating)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _validate_domain_rules(domain_rules: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(domain_rules, Mapping):
        raise InvalidDomainRulesError("domain_rules must be a mapping.")

    def matches_approved(value: Any, approved: Any) -> bool:
        if isinstance(approved, Mapping):
            return (
                isinstance(value, Mapping)
                and set(value) == set(approved)
                and all(
                    matches_approved(value[key], approved[key])
                    for key in approved
                )
            )
        if isinstance(approved, list):
            return (
                isinstance(value, list)
                and len(value) == len(approved)
                and all(
                    matches_approved(actual, expected)
                    for actual, expected in zip(value, approved)
                )
            )
        return type(value) is type(approved) and value == approved

    if not matches_approved(domain_rules, _APPROVED_DOMAIN_RULES):
        raise InvalidDomainRulesError(
            "domain_rules must match the complete approved Phase 3.7 rules."
        )
    return copy.deepcopy(_APPROVED_DOMAIN_RULES)


def _validate_dataframe(dataframe: pd.DataFrame) -> None:
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if dataframe.empty:
        raise EmptyDataFrameError(
            "Outlier handling requires at least one observation."
        )
    columns = list(dataframe.columns)
    if any(not isinstance(column, str) for column in columns):
        raise OutlierStructureError("DataFrame column names must be text.")
    if len(columns) != len(set(columns)):
        raise OutlierStructureError("DataFrame contains duplicate column names.")
    missing_columns = [column for column in SOURCE_COLUMNS if column not in columns]
    unexpected_columns = [column for column in columns if column not in SOURCE_COLUMNS]
    if missing_columns or unexpected_columns or columns != SOURCE_COLUMNS:
        raise OutlierStructureError(
            "DataFrame columns must exactly match the ordered 21-column source schema; "
            f"missing={missing_columns!r}, unexpected={unexpected_columns!r}."
        )
    missing_numeric = [column for column in NUMERIC_COLUMNS if column not in columns]
    if missing_numeric:
        raise OutlierStructureError(
            f"DataFrame is missing numeric schema columns: {missing_numeric!r}."
        )


def _tolerance(value: float, boundary: float) -> float:
    """Scale a small floating-point allowance to the compared magnitudes."""
    relative_scale = max(abs(value), abs(boundary))
    ulp_scale = max(math.ulp(value), math.ulp(boundary))
    return FLOATING_POINT_TOLERANCE * relative_scale + 4 * ulp_scale


def _calculate_iqr(
    values: list[float],
    multiplier: float,
) -> tuple[float | None, float | None, float | None, float | None, float | None, str]:
    try:
        numeric_series = pd.Series(values, dtype="float64")
        with np.errstate(over="ignore", invalid="ignore"):
            q1 = float(numeric_series.quantile(0.25, interpolation="linear"))
            q3 = float(numeric_series.quantile(0.75, interpolation="linear"))
            if not math.isfinite(q1) or not math.isfinite(q3):
                return (
                    q1 if math.isfinite(q1) else None,
                    q3 if math.isfinite(q3) else None,
                    None,
                    None,
                    None,
                    "computation unavailable",
                )
            iqr = q3 - q1
            if not math.isfinite(iqr):
                return q1, q3, None, None, None, "computation unavailable"
            lower = q1 - multiplier * iqr
            upper = q3 + multiplier * iqr
        lower_bound = lower if math.isfinite(lower) else None
        upper_bound = upper if math.isfinite(upper) else None
        if lower_bound is None or upper_bound is None:
            return (
                q1,
                q3,
                iqr,
                lower_bound,
                upper_bound,
                "computation unavailable",
            )
        if len(values) == 1:
            status = "insufficient sample"
        elif iqr == 0 and all(value == values[0] for value in values):
            status = "constant distribution"
        elif iqr == 0:
            status = "special distribution"
        else:
            status = "computed"
        return q1, q3, iqr, lower_bound, upper_bound, status
    except (FloatingPointError, OverflowError, ValueError):
        return None, None, None, None, None, "computation unavailable"


def _composite_is_valid(value: Any, separator: str) -> bool:
    if not isinstance(value, str) or value.count(separator) != 1:
        return False
    components = value.split(separator)
    return all(_to_finite_number(component.strip()) is not None for component in components)


def flag_outliers_and_invalid_values(
    dataframe: pd.DataFrame,
    domain_rules: Mapping[str, Any],
    iqr_multiplier: float = 1.5,
    quartile_interpolation: str = "linear",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return a separate issue table and aggregate report without mutating input.

    Numeric IQR flags use finite values only. Technical domain validation is
    independent from statistical outlier detection; neither step edits or
    removes source values.
    """
    _validate_dataframe(dataframe)
    validated_rules = _validate_domain_rules(domain_rules)
    if (
        isinstance(iqr_multiplier, bool)
        or not isinstance(iqr_multiplier, numbers.Real)
        or float(iqr_multiplier) != 1.5
    ):
        raise InvalidIQRConfigurationError(
            "iqr_multiplier must be the approved V1 value 1.5."
        )
    multiplier = float(iqr_multiplier)
    if quartile_interpolation != "linear":
        raise InvalidIQRConfigurationError(
            "quartile_interpolation must be 'linear'."
        )

    issue_rows: list[dict[str, Any]] = []

    def add_issue(
        row_position: int | None,
        column: str,
        rule_identifier: str,
        issue_type: str,
        severity: str,
        review_status: str,
    ) -> None:
        issue_rows.append({
            "row_position": row_position,
            "column_name": column,
            "rule_identifier": rule_identifier,
            "issue_type": issue_type,
            "severity": severity,
            "review_status": review_status,
        })

    missing_by_column = {
        column: int(dataframe[column].map(_is_missing).sum())
        for column in SOURCE_COLUMNS
    }
    for column in validated_rules["required_columns"]:
        for row_position, value in enumerate(dataframe[column].tolist()):
            if _is_missing(value):
                add_issue(
                    row_position,
                    column,
                    "required_value_present",
                    "required_value_missing",
                    "FAIL",
                    "unresolved",
                )
    numeric_report: dict[str, dict[str, Any]] = {}
    domain_violation_counts: dict[str, int] = {}
    conversion_errors_by_column: dict[str, int] = {}
    for column, rule in validated_rules["numeric_columns"].items():
        valid_values: list[tuple[int, float]] = []
        conversion_error_count = 0
        source_missing_count = 0
        domain_violation_count = 0
        fractional_pending_count = 0
        age_boundary_count = 0
        for row_position, value in enumerate(dataframe[column].tolist()):
            if _is_missing(value):
                source_missing_count += 1
                continue
            number = _to_finite_number(value)
            if number is None:
                conversion_error_count += 1
                add_issue(
                    row_position,
                    column,
                    f"numeric_conversion.{column}",
                    "numeric_conversion_error",
                    "FAIL",
                    "unresolved",
                )
                continue
            valid_values.append((row_position, number))
            kind = rule["kind"]
            violation = (
                kind == "integer_nonnegative"
                and (not number.is_integer() or number < 0)
            ) or (
                kind == "positive"
                and number <= 0
            ) or (
                kind == "inclusive_range"
                and not (rule["minimum"] <= number <= rule["maximum"])
            )
            if violation:
                domain_violation_count += 1
                add_issue(
                    row_position,
                    column,
                    f"domain.{column}",
                    "domain_violation",
                    "FAIL",
                    "unresolved",
                )
            if column == "Umur (bulan)" and number == rule.get("warning_value"):
                age_boundary_count += 1
                add_issue(
                    row_position,
                    column,
                    "population_boundary.age_60",
                    "population_boundary_pending",
                    "WARNING",
                    "pending_review",
                )
            if (
                column == "RR"
                and rule.get("fractional_dtype_pending")
                and not number.is_integer()
            ):
                fractional_pending_count += 1
                add_issue(
                    row_position,
                    column,
                    "conditional_dtype.RR",
                    "conditional_dtype_pending",
                    "WARNING",
                    "pending_decision",
                )

        conversion_errors_by_column[column] = conversion_error_count
        domain_violation_counts[column] = domain_violation_count
        values = [number for _, number in valid_values]
        valid_count = len(values)
        lower_outlier_count = 0
        upper_outlier_count = 0
        q1: float | None = None
        q3: float | None = None
        iqr: float | None = None
        lower_bound: float | None = None
        upper_bound: float | None = None
        special_distribution_warning = False
        computation_unavailable = False

        if valid_count == 0:
            iqr_status = "not computable"
        else:
            q1, q3, iqr, lower_bound, upper_bound, iqr_status = _calculate_iqr(
                values,
                multiplier,
            )
            if iqr_status == "computation unavailable":
                computation_unavailable = True
                add_issue(
                    None,
                    column,
                    f"iqr_computation.{column}",
                    "iqr_computation_unavailable",
                    "FAIL",
                    "unresolved",
                )
            elif iqr_status == "special distribution":
                special_distribution_warning = True
                add_issue(
                    None,
                    column,
                    f"iqr_zero_varied.{column}",
                    "special_iqr_distribution",
                    "WARNING",
                    "pending_review",
                )
            elif iqr_status == "computed":
                assert lower_bound is not None and upper_bound is not None
                for row_position, number in valid_values:
                    if number < lower_bound - _tolerance(number, lower_bound):
                        lower_outlier_count += 1
                        add_issue(
                            row_position,
                            column,
                            f"iqr_lower_fence.{column}",
                            "statistical_outlier",
                            "WARNING",
                            "pending_review",
                        )
                    elif number > upper_bound + _tolerance(number, upper_bound):
                        upper_outlier_count += 1
                        add_issue(
                            row_position,
                            column,
                            f"iqr_upper_fence.{column}",
                            "statistical_outlier",
                            "WARNING",
                            "pending_review",
                        )

        if computation_unavailable:
            lower_outlier_count = None
            upper_outlier_count = None
            outlier_count = None
        else:
            outlier_count = lower_outlier_count + upper_outlier_count
        outlier_rate = (
            outlier_count / valid_count * 100
            if valid_count and outlier_count is not None
            else None
        )
        numeric_report[column] = {
            "source_missing_count": source_missing_count,
            "valid_numeric_count": valid_count,
            "numeric_conversion_error_count": conversion_error_count,
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "lower_outlier_count": lower_outlier_count,
            "upper_outlier_count": upper_outlier_count,
            "outlier_count": outlier_count,
            "outlier_rate_percentage": outlier_rate,
            "outlier_rate_status": (
                "computation unavailable"
                if computation_unavailable
                else "computed"
                if valid_count
                else "not computable"
            ),
            "iqr_status": iqr_status,
            "domain_violation_count": domain_violation_count,
            "population_boundary_warning_count": age_boundary_count,
            "conditional_dtype_pending_count": fractional_pending_count,
            "special_distribution_warning": special_distribution_warning,
        }

    composite_rules = validated_rules["composite_columns"]
    composite_format_counts: dict[str, int] = {}
    for column, rule in composite_rules.items():
        invalid_count = 0
        for row_position, value in enumerate(dataframe[column].tolist()):
            if _is_missing(value):
                continue
            if not _composite_is_valid(value, rule["separator"]):
                invalid_count += 1
                add_issue(
                    row_position,
                    column,
                    f"composite_format.{column}",
                    "invalid_composite_format",
                    "FAIL",
                    "unresolved",
                )
        composite_format_counts[column] = invalid_count

    for column, rule in composite_rules.items():
        if rule.get("clinical_limits_pending"):
            add_issue(
                None,
                column,
                f"clinical_rule_pending.{column}",
                "clinical_rule_pending",
                "WARNING",
                "pending_decision",
            )
    for column, rule in validated_rules["numeric_columns"].items():
        if rule.get("clinical_limits_pending"):
            add_issue(
                None,
                column,
                f"clinical_rule_pending.{column}",
                "clinical_rule_pending",
                "WARNING",
                "pending_decision",
            )

    issue_table = pd.DataFrame(issue_rows, columns=ISSUE_COLUMNS)
    issue_counts: dict[str, int] = {}
    for issue_type in issue_table["issue_type"].tolist():
        issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1
    affected_positions = {
        int(position)
        for position in issue_table["row_position"].tolist()
        if position is not None and not pd.isna(position)
    }
    affected_cells = {
        (int(row["row_position"]), str(row["column_name"]))
        for row in issue_table.to_dict(orient="records")
        if row["row_position"] is not None and not pd.isna(row["row_position"])
    }
    blocking_issue_count = int((issue_table["severity"] == "FAIL").sum())
    warning_issue_count = int((issue_table["severity"] == "WARNING").sum())
    quality_status = (
        "FAIL"
        if blocking_issue_count
        else "WARNING"
        if warning_issue_count
        else "PASS"
    )
    row_count = int(len(dataframe))
    column_count = int(len(dataframe.columns))
    aggregate_report = {
        "input_provenance": _dataframe_provenance(dataframe),
        "rule_identifier": "outlier_and_invalid_value_flagging",
        "rule_version": RULE_VERSION,
        "iqr_multiplier": multiplier,
        "quartile_interpolation": quartile_interpolation,
        "row_count": row_count,
        "column_count": column_count,
        "missing_count": int(sum(missing_by_column.values())),
        "missing_count_by_column": missing_by_column,
        "numeric_columns": numeric_report,
        "domain_violation_counts": domain_violation_counts,
        "numeric_conversion_error_counts": conversion_errors_by_column,
        "invalid_composite_format_counts": composite_format_counts,
        "total_issue_events": int(len(issue_table)),
        "issue_counts_by_type": issue_counts,
        "distinct_affected_cell_count": len(affected_cells),
        "distinct_affected_observation_count": len(affected_positions),
        "pending_decisions": list(validated_rules["pending_decisions"]),
        "floating_point_tolerance_relative": FLOATING_POINT_TOLERANCE,
        "execution_status": "success",
        "quality_status": quality_status,
        "blocking_issue_count": blocking_issue_count,
        "warning_issue_count": warning_issue_count,
        "rows_before": row_count,
        "rows_after": row_count,
        "rows_removed": 0,
        "changed_cell_count": 0,
        "data_retention_percentage": 100.0,
        "input_dataframe_mutated": False,
    }
    aggregate_report["validation_proof"] = _upstream_proof("outlier", aggregate_report, issue_table)
    json.dumps(aggregate_report, allow_nan=False)
    return issue_table, aggregate_report
