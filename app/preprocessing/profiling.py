"""Read-only descriptive profiling for loaded preprocessing DataFrames."""

from __future__ import annotations

import json
import math
import numbers
from datetime import date, datetime
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from .validation import _dataframe_provenance


class DataProfilingError(Exception):
    """Base exception for Data Profiling failures."""


class EmptyDataFrameError(DataProfilingError):
    """Raised when profiling receives no observations."""


class InvalidSchemaError(DataProfilingError):
    """Raised when schema metadata is invalid for profiling."""


class InvalidNumericColumnError(DataProfilingError):
    """Raised when numeric column configuration is invalid."""


def _json_number(value: Any) -> int | float | None:
    if value is None:
        return None
    if isinstance(value, (bool, np.bool_)):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(numeric):
        return None
    if isinstance(value, (int, np.integer)) and not isinstance(value, (bool, np.bool_)):
        return int(value)
    return numeric


def _validate_schema(schema: Mapping[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    if not isinstance(schema, Mapping):
        raise TypeError("schema must be a mapping.")
    schema_version = schema.get("schema_version")
    if not isinstance(schema_version, str) or not schema_version.strip():
        raise InvalidSchemaError("Schema version must be available.")
    required_columns = schema.get("required_original_columns")
    attributes = schema.get("attributes")
    if not isinstance(required_columns, list) or not required_columns:
        raise InvalidSchemaError(
            "Schema must define required_original_columns as a non-empty list."
        )
    if any(not isinstance(column, str) or not column for column in required_columns):
        raise InvalidSchemaError(
            "required_original_columns must contain non-empty text names."
        )
    if len(required_columns) != len(set(required_columns)):
        raise InvalidSchemaError(
            "Schema contains duplicate required original column names."
        )
    if not isinstance(attributes, list) or not attributes:
        raise InvalidSchemaError("Schema must define attributes.")
    attribute_list: list[dict[str, Any]] = []
    for attribute in attributes:
        if not isinstance(attribute, Mapping):
            raise InvalidSchemaError("Each schema attribute must be a mapping.")
        required_fields = {
            "original_name",
            "canonical_name",
            "description",
            "semantic_type",
            "expected_destination_dtype",
            "unit",
            "nullable_policy",
            "required_field",
            "allowed_values",
            "domain_rules",
            "verification_status",
            "pending_decisions",
        }
        if not required_fields.issubset(attribute):
            raise InvalidSchemaError(
                "A schema attribute is missing required profiling metadata."
            )
        original_name = attribute["original_name"]
        if not isinstance(original_name, str) or not original_name:
            raise InvalidSchemaError(
                "Schema attribute original_name must be non-empty text."
            )
        attribute_list.append(dict(attribute))
    original_names = [attribute["original_name"] for attribute in attribute_list]
    if len(original_names) != len(set(original_names)):
        raise InvalidSchemaError("Schema contains duplicate original attribute names.")
    if set(original_names) != set(required_columns):
        raise InvalidSchemaError(
            "Schema attribute definitions do not match required original columns."
        )
    return list(required_columns), attribute_list


def _validate_numeric_columns(
    numeric_columns: Sequence[str],
    attributes: list[dict[str, Any]],
) -> list[str]:
    if isinstance(numeric_columns, (str, bytes)):
        raise InvalidNumericColumnError(
            "numeric_columns must be a sequence of column names."
        )
    columns = list(numeric_columns)
    if any(not isinstance(column, str) or not column for column in columns):
        raise InvalidNumericColumnError(
            "numeric_columns must contain non-empty text names."
        )
    if len(columns) != len(set(columns)):
        raise InvalidNumericColumnError(
            "numeric_columns contains duplicate column names."
        )
    semantic_numeric = {
        attribute["original_name"]
        for attribute in attributes
        if attribute["semantic_type"]
        in {"discrete_numeric", "measurement_numeric"}
    }
    if set(columns) != semantic_numeric:
        raise InvalidNumericColumnError(
            "numeric_columns must exactly match schema numeric semantic attributes."
        )
    if len(columns) != 8:
        raise InvalidNumericColumnError(
            "Phase 3.3 requires exactly eight numeric attributes."
        )
    return columns


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, (bool, np.bool_)):
        return False
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _convert_numeric_value(value: Any) -> float | None:
    if _is_missing(value):
        return None
    if isinstance(value, (bool, np.bool_, datetime, date, np.datetime64)):
        return None
    if isinstance(value, (complex, np.complexfloating)):
        return None
    if not isinstance(value, (str, numbers.Real, np.integer, np.floating)):
        return None
    try:
        converted = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(converted):
        return None
    return converted


def _numeric_profile(
    series: pd.Series,
    ddof: int,
    quartile_interpolation: str,
) -> dict[str, Any]:
    non_missing_source_count = int(series.map(lambda value: not _is_missing(value)).sum())
    valid_values: list[float] = []
    conversion_error_count = 0
    for value in series.tolist():
        if _is_missing(value):
            continue
        converted = _convert_numeric_value(value)
        if converted is None:
            conversion_error_count += 1
        else:
            valid_values.append(converted)

    denominator = len(valid_values)
    if denominator == 0:
        return {
            "non_missing_source_count": non_missing_source_count,
            "valid_numeric_count": 0,
            "numeric_conversion_error_count": conversion_error_count,
            "status": "not computable",
            "denominator": 0,
            "minimum": None,
            "maximum": None,
            "mean": None,
            "median": None,
            "sample_standard_deviation": None,
            "q1": None,
            "q3": None,
        }

    valid_series = pd.Series(valid_values, dtype="float64")
    minimum = valid_series.min()
    maximum = valid_series.max()
    mean = valid_series.mean()
    median = valid_series.median()
    q1 = valid_series.quantile(0.25, interpolation=quartile_interpolation)
    q3 = valid_series.quantile(0.75, interpolation=quartile_interpolation)
    standard_deviation = (
        valid_series.std(ddof=ddof)
        if denominator >= 2
        else None
    )

    return {
        "non_missing_source_count": non_missing_source_count,
        "valid_numeric_count": denominator,
        "numeric_conversion_error_count": conversion_error_count,
        "status": "computed",
        "denominator": denominator,
        "minimum": _json_number(minimum),
        "maximum": _json_number(maximum),
        "mean": _json_number(mean),
        "median": _json_number(median),
        "sample_standard_deviation": _json_number(standard_deviation),
        "q1": _json_number(q1),
        "q3": _json_number(q3),
    }


def _category_profile(
    series: pd.Series,
    attribute: dict[str, Any],
    category_dictionary: Mapping[str, Any] | None,
) -> dict[str, Any]:
    known_categories: set[str] = set()
    allowed_values = attribute.get("allowed_values", [])
    if isinstance(allowed_values, list):
        known_categories.update(
            value for value in allowed_values if isinstance(value, str)
        )

    if isinstance(category_dictionary, Mapping):
        columns = category_dictionary.get("columns")
        if isinstance(columns, Mapping):
            category = columns.get(attribute["original_name"])
            if isinstance(category, Mapping):
                for field in (
                    "observed_categories",
                    "approved_categories",
                ):
                    values = category.get(field, [])
                    if isinstance(values, list):
                        known_categories.update(
                            value for value in values if isinstance(value, str)
                        )

    counts: dict[str, int] = {}
    unlisted_count = 0
    unlisted_distinct_values: set[str] = set()
    missing_count = 0
    for value in series.tolist():
        if _is_missing(value):
            missing_count += 1
            continue
        if isinstance(value, (bool, np.bool_)):
            label: str | None = "True" if bool(value) else "False"
        elif isinstance(value, str):
            label = value
        elif isinstance(value, (int, float, np.integer, np.floating)):
            label = str(value)
        else:
            label = None
        if label is None:
            unlisted_count += 1
        elif label in known_categories:
            counts[label] = counts.get(label, 0) + 1
        else:
            unlisted_count += 1
            unlisted_distinct_values.add(label)

    non_missing_denominator = int(series.map(lambda value: not _is_missing(value)).sum())
    frequency: dict[str, dict[str, Any]] = {}
    for category, count in sorted(counts.items()):
        percentage = (
            count / non_missing_denominator * 100
            if non_missing_denominator
            else 0.0
        )
        frequency[category] = {
            "count": count,
            "percentage": _json_number(percentage),
        }
    if unlisted_count:
        percentage = (
            unlisted_count / non_missing_denominator * 100
            if non_missing_denominator
            else 0.0
        )
        frequency["__UNLISTED_CATEGORY__"] = {
            "count": unlisted_count,
            "percentage": _json_number(percentage),
        }

    dictionary_status = "dictionary_unavailable"
    if isinstance(category_dictionary, Mapping):
        columns = category_dictionary.get("columns")
        if isinstance(columns, Mapping):
            category_entry = columns.get(attribute["original_name"])
            if isinstance(category_entry, Mapping):
                observed = category_entry.get("observed_categories", [])
                approved = category_entry.get("approved_categories", [])
                if (
                    isinstance(observed, list)
                    and isinstance(approved, list)
                    and (observed or approved)
                ):
                    dictionary_status = "catalogued"
                else:
                    dictionary_status = "not_catalogued"
            else:
                dictionary_status = "not_catalogued"
    actual_distinct = int(series.dropna().nunique(dropna=True))
    return {
        "actual_distinct_non_missing_category_count": actual_distinct,
        "reported_category_bucket_count": len(frequency),
        "unlisted_value_count": unlisted_count,
        "unlisted_distinct_value_count": len(unlisted_distinct_values),
        "dictionary_coverage_status": dictionary_status,
        "category_count": actual_distinct,
        "non_missing_denominator": non_missing_denominator,
        "missing_count": missing_count,
        "frequencies": frequency,
    }


def profile_dataset(
    dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    numeric_columns: Sequence[str],
    ddof: int = 1,
    quartile_interpolation: str = "linear",
    category_dictionary: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Produce aggregate descriptive statistics without mutating source data.

    The return value contains no row values or individual ID values and is safe
    for JSON serialization. Category values are included only where they match
    schema/dictionary categories; unlisted values are aggregated.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(schema, Mapping):
        raise TypeError("schema must be a mapping.")
    if isinstance(ddof, bool) or not isinstance(ddof, int) or ddof != 1:
        raise DataProfilingError("ddof must be the integer 1 for sample SD.")
    if quartile_interpolation != "linear":
        raise DataProfilingError(
            "quartile_interpolation must be 'linear'."
        )
    if dataframe.empty or len(dataframe.columns) == 0:
        raise EmptyDataFrameError(
            "Profiling requires at least one observation and one column."
        )

    required_columns, attributes = _validate_schema(schema)
    numeric_names = _validate_numeric_columns(numeric_columns, attributes)

    source_columns = list(dataframe.columns)
    if any(not isinstance(column, str) for column in source_columns):
        raise InvalidSchemaError("DataFrame column names must be text.")
    if len(source_columns) != len(set(source_columns)):
        raise InvalidSchemaError(
            "DataFrame contains duplicate column names."
        )
    missing_columns = [
        column for column in required_columns if column not in source_columns
    ]
    unexpected_columns = [
        column for column in source_columns if column not in required_columns
    ]
    if missing_columns:
        raise InvalidSchemaError(
            f"DataFrame is missing schema columns: {missing_columns!r}."
        )
    if unexpected_columns:
        raise InvalidSchemaError(
            f"DataFrame contains unexpected columns: {unexpected_columns!r}."
        )

    row_count = len(dataframe)
    column_count = len(dataframe.columns)
    total_cells = row_count * column_count
    missing_matrix = dataframe.isna()
    missing_counts_by_column = {
        column: int(missing_matrix[column].sum())
        for column in required_columns
    }
    total_missing = sum(missing_counts_by_column.values())
    filled_cells = total_cells - total_missing
    overall_missing_rate = (
        total_missing / total_cells * 100
        if total_cells
        else 0.0
    )
    completeness_rate = (
        filled_cells / total_cells * 100
        if total_cells
        else 0.0
    )
    missing_rows_mask = missing_matrix.any(axis=1)
    rows_with_missing = int(missing_rows_mask.sum())
    complete_rows = row_count - rows_with_missing

    duplicate_rows = int(dataframe.duplicated(keep="first").sum())
    identifier_column = schema.get("identifier_column")
    if not isinstance(identifier_column, str) or identifier_column not in required_columns:
        raise InvalidSchemaError(
            "Schema must define a valid identifier_column."
        )
    identifier_series = dataframe[identifier_column]
    non_missing_ids = identifier_series.dropna()
    missing_ids = int(identifier_series.isna().sum())
    duplicate_ids = int(non_missing_ids.duplicated(keep="first").sum())
    unique_ids = int(non_missing_ids.nunique(dropna=True))

    per_column_profile: dict[str, dict[str, Any]] = {}
    missing_summary: dict[str, dict[str, Any]] = {}
    for attribute in attributes:
        column = attribute["original_name"]
        series = dataframe[column]
        missing_count = missing_counts_by_column[column]
        non_missing_count = row_count - missing_count
        missing_rate = (
            missing_count / row_count * 100
            if row_count
            else 0.0
        )
        completeness = (
            non_missing_count / row_count * 100
            if row_count
            else 0.0
        )
        column_missing = {
            "missing_count": missing_count,
            "non_missing_count": non_missing_count,
            "missing_rate": _json_number(missing_rate),
            "completeness_rate": _json_number(completeness),
        }
        missing_summary[column] = column_missing
        per_column_profile[column] = {
            **column_missing,
            "unique_non_missing_count": int(series.nunique(dropna=True)),
            "source_dtype": str(series.dtype),
            "semantic_type": attribute["semantic_type"],
        }

    numeric_statistics: dict[str, dict[str, Any]] = {}
    numeric_conversion_issues: dict[str, dict[str, Any]] = {}
    for column in numeric_names:
        profile = _numeric_profile(
            dataframe[column],
            ddof=ddof,
            quartile_interpolation=quartile_interpolation,
        )
        numeric_statistics[column] = profile
        numeric_conversion_issues[column] = {
            "non_missing_source_count": profile["non_missing_source_count"],
            "valid_numeric_count": profile["valid_numeric_count"],
            "numeric_conversion_error_count": profile["numeric_conversion_error_count"],
        }

    if category_dictionary is None:
        embedded_category_dictionary = schema.get("category_dictionary")
        category_dictionary = (
            embedded_category_dictionary
            if isinstance(embedded_category_dictionary, Mapping)
            else None
        )
    category_frequencies: dict[str, dict[str, Any]] = {}
    for attribute in attributes:
        if attribute["semantic_type"] not in {"categorical", "target"}:
            continue
        category_frequencies[attribute["original_name"]] = _category_profile(
            dataframe[attribute["original_name"]],
            attribute,
            category_dictionary,
        )

    report = {
        "source_provenance": _dataframe_provenance(dataframe),
        "dataset_overview": {
            "row_count": row_count,
            "column_count": column_count,
            "total_cells": total_cells,
            "filled_cells": filled_cells,
            "total_missing_cells": total_missing,
            "overall_missing_rate": _json_number(overall_missing_rate),
            "completeness_rate": _json_number(completeness_rate),
            "complete_row_count": complete_rows,
            "row_count_with_missing_values": rows_with_missing,
        },
        "missing_summary": missing_summary,
        "per_column_profile": per_column_profile,
        "duplicate_summary": {
            "duplicate_row_count": duplicate_rows,
            "duplicate_row_rate": _json_number(
                duplicate_rows / row_count * 100 if row_count else 0.0
            ),
        },
        "identifier_summary": {
            "identifier_column": identifier_column,
            "duplicate_non_missing_id_count": duplicate_ids,
            "duplicate_non_missing_id_rate": _json_number(
                duplicate_ids / row_count * 100 if row_count else 0.0
            ),
            "unique_non_missing_id_count": unique_ids,
            "missing_id_count": missing_ids,
        },
        "numeric_statistics": numeric_statistics,
        "category_frequencies": category_frequencies,
        "numeric_conversion_issues": numeric_conversion_issues,
        "quality_metrics": {
            "missing_count": total_missing,
            "missing_rate": _json_number(overall_missing_rate),
            "completeness_rate": _json_number(completeness_rate),
            "duplicate_row_count": duplicate_rows,
            "duplicate_id_count": duplicate_ids,
        },
    }

    json.dumps(report, allow_nan=False)
    return report
