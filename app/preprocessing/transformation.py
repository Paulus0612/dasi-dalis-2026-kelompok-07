"""Transform preprocessed source columns to the canonical nullable schema."""

from __future__ import annotations

import math
import numbers
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

import numpy as np
import pandas as pd

from .standardization import (
    APPROVED_FOOD_MAPPINGS,
    APPROVED_WATER_MAPPINGS,
    FOOD_COLUMN,
    SOURCE_WATER_COLUMN,
)
from .validation import _dataframe_provenance, _upstream_proof


DERIVED_COLUMNS = [
    "tanggal_lengkap",
    "tahun",
    "bulan",
    "presisi_waktu",
    "status_diare",
]
APPROVED_TARGET_MAPPING = {"Diare": 1, "Tidak Diare": 0}
APPROVED_CATEGORY_MAPPINGS = {
    FOOD_COLUMN: APPROVED_FOOD_MAPPINGS,
    SOURCE_WATER_COLUMN: APPROVED_WATER_MAPPINGS,
}
SUPPORTED_DATE_FORMAT = "%d/%m/%Y"
APPROVED_MONTH_DICTIONARY = {
    "Januari": 1,
    "Februari": 2,
    "Maret": 3,
    "April": 4,
    "Mei": 5,
    "Juni": 6,
    "Juli": 7,
    "Agustus": 8,
    "September": 9,
    "Oktober": 10,
    "November": 11,
    "Desember": 12,
}
TRANSFORMATION_RULE_VERSION = "1.2.0"


class TransformationError(Exception):
    """Base exception for canonical-schema transformation."""


class EmptyDataFrameError(TransformationError):
    """Raised when the source DataFrame contains no observations."""


class TransformationStructureError(TransformationError):
    """Raised when source columns do not match the preprocessing schema."""


class InvalidTransformationSchemaError(TransformationError):
    """Raised when transformation metadata is missing or inconsistent."""


class InvalidTransformationConfigurationError(TransformationError):
    """Raised when date or target mapping configuration is invalid."""


def default_month_dictionary() -> dict[str, int]:
    """Return the approved Indonesian month-name mapping."""
    return APPROVED_MONTH_DICTIONARY.copy()


def default_target_mapping() -> dict[str, int]:
    """Return the approved deterministic target-label mapping."""
    return APPROVED_TARGET_MAPPING.copy()


def _is_missing(value: Any) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _validate_configuration(
    schema: Mapping[str, Any],
    date_format: str,
    month_dictionary: Mapping[str, int],
    target_mapping: Mapping[str, int],
) -> list[dict[str, Any]]:
    if not isinstance(schema, Mapping):
        raise InvalidTransformationSchemaError("schema must be a mapping.")
    schema_version = schema.get("schema_version")
    if not isinstance(schema_version, str) or not schema_version.strip():
        raise InvalidTransformationSchemaError(
            "schema.schema_version is required."
        )
    attributes = schema.get("attributes")
    if not isinstance(attributes, list) or len(attributes) != 21:
        raise InvalidTransformationSchemaError(
            "schema.attributes must define exactly 21 source attributes."
        )
    supported_dtypes = schema.get("supported_destination_dtypes")
    if not isinstance(supported_dtypes, list) or any(
        not isinstance(dtype, str) for dtype in supported_dtypes
    ):
        raise InvalidTransformationSchemaError(
            "schema.supported_destination_dtypes must be a text list."
        )
    if date_format != SUPPORTED_DATE_FORMAT:
        raise InvalidTransformationConfigurationError(
            f"date_format must be {SUPPORTED_DATE_FORMAT!r}."
        )
    if not isinstance(month_dictionary, Mapping):
        raise InvalidTransformationConfigurationError(
            "month_dictionary must be a mapping."
        )
    if (
        dict(month_dictionary) != APPROVED_MONTH_DICTIONARY
        or any(
            not isinstance(month_number, int)
            or isinstance(month_number, (bool, np.bool_))
            for month_number in month_dictionary.values()
        )
    ):
        raise InvalidTransformationConfigurationError(
            "month_dictionary must exactly match the approved Indonesian 1-12 mapping."
        )
    if not isinstance(target_mapping, Mapping) or (
        dict(target_mapping) != APPROVED_TARGET_MAPPING
        or any(type(value) is not int for value in target_mapping.values())
    ):
        raise InvalidTransformationConfigurationError(
            "target_mapping must match the approved Diare/Tidak Diare mapping."
        )

    normalized_attributes: list[dict[str, Any]] = []
    originals: list[str] = []
    canonicals: list[str] = []
    approved_semantic_dtypes = {
        "identifier": "string",
        "discrete_numeric": "Int64",
        "measurement_numeric": "Float64",
        "categorical": "string",
        "composite_clinical": "string",
        "temporal": "string",
        "target": "string",
    }
    for attribute in attributes:
        if not isinstance(attribute, Mapping):
            raise InvalidTransformationSchemaError(
                "Each schema attribute must be a mapping."
            )
        original_name = attribute.get("original_name")
        canonical_name = attribute.get("canonical_name")
        semantic_type = attribute.get("semantic_type")
        destination_dtype = attribute.get("expected_destination_dtype")
        if not all(
            isinstance(value, str) and value
            for value in (
                original_name,
                canonical_name,
                semantic_type,
                destination_dtype,
            )
        ):
            raise InvalidTransformationSchemaError(
                "Each schema attribute needs original, canonical, semantic, and destination names."
            )
        if semantic_type not in {
            "identifier",
            "discrete_numeric",
            "measurement_numeric",
            "categorical",
            "composite_clinical",
            "temporal",
            "target",
        }:
            raise InvalidTransformationSchemaError(
                f"Unsupported semantic type for {original_name!r}."
            )
        if destination_dtype not in supported_dtypes:
            raise InvalidTransformationSchemaError(
                f"Unsupported destination dtype for {original_name!r}."
            )
        approved_destination = approved_semantic_dtypes[semantic_type]
        if semantic_type == "measurement_numeric" and original_name == "RR":
            approved_destination = "Float64"
        if destination_dtype != approved_destination:
            raise InvalidTransformationSchemaError(
                f"Semantic type/destination dtype mismatch for {original_name!r}: "
                f"{semantic_type!r} requires {approved_destination!r}."
            )
        originals.append(original_name)
        canonicals.append(canonical_name)
        normalized_attributes.append(dict(attribute))
    if len(originals) != len(set(originals)):
        raise InvalidTransformationSchemaError(
            "schema contains duplicate original column names."
        )
    if len(canonicals) != len(set(canonicals)):
        raise InvalidTransformationSchemaError(
            "schema contains duplicate canonical column names."
        )
    if schema.get("required_original_columns") != originals:
        raise InvalidTransformationSchemaError(
            "schema attribute order must match required_original_columns."
        )
    reserved = schema.get("reserved_derived_columns")
    if reserved != DERIVED_COLUMNS:
        raise InvalidTransformationSchemaError(
            "schema reserved_derived_columns must match the approved five columns."
        )
    if set(canonicals).intersection(DERIVED_COLUMNS):
        raise InvalidTransformationSchemaError(
            "Canonical names collide with derived column names."
        )
    semantic_types = [item["semantic_type"] for item in normalized_attributes]
    if semantic_types.count("temporal") != 1 or semantic_types.count("target") != 1:
        raise InvalidTransformationSchemaError(
            "Schema must define exactly one temporal attribute and one target attribute."
        )
    return normalized_attributes


def _record_issue(
    issues: list[dict[str, Any]],
    row_position: int | None,
    column_name: str,
    issue_type: str,
    severity: str = "FAIL",
) -> None:
    issues.append(
        {
            "row_position": row_position,
            "column_name": column_name,
            "rule_identifier": f"transformation.{column_name}.{issue_type}",
            "issue_type": issue_type,
            "severity": severity,
            "review_status": (
                "unresolved" if severity == "FAIL" else "pending_decision"
            ),
        }
    )


def _to_finite_number(value: Any) -> float | None:
    if isinstance(value, (bool, np.bool_, date, datetime)):
        return None
    if not isinstance(value, (str, numbers.Real, np.integer, np.floating)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _to_datetime64_date(value: date) -> pd.Timestamp | None:
    if value <= pd.Timestamp.min.date() or value > pd.Timestamp.max.date():
        return None
    try:
        timestamp = pd.Timestamp(value)
    except (pd.errors.OutOfBoundsDatetime, OverflowError, ValueError):
        return None
    return timestamp


def _cast_numeric_column(
    dataframe: pd.DataFrame,
    original_name: str,
    canonical_name: str,
    destination_dtype: str,
    issues: list[dict[str, Any]],
) -> pd.Series:
    values: list[Any] = []
    integer_destination = destination_dtype == "Int64"
    for row_position, value in enumerate(dataframe[original_name].tolist()):
        if _is_missing(value):
            values.append(pd.NA)
            continue
        if integer_destination and not isinstance(
            value,
            (bool, np.bool_, date, datetime),
        ):
            try:
                decimal_value = Decimal(str(value))
                if (
                    not decimal_value.is_finite()
                    or decimal_value != decimal_value.to_integral_value()
                ):
                    raise InvalidOperation
                integer_value = int(decimal_value)
                if integer_value < -(2**63) or integer_value > 2**63 - 1:
                    raise OverflowError
            except (InvalidOperation, TypeError, ValueError, OverflowError):
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "integer_conversion_error",
                )
                values.append(pd.NA)
                continue
            values.append(integer_value)
            continue
        number = _to_finite_number(value)
        if number is None:
            _record_issue(
                issues,
                row_position,
                canonical_name,
                "numeric_conversion_error",
            )
            values.append(pd.NA)
        else:
            values.append(number)
    return pd.Series(values, index=dataframe.index, dtype=destination_dtype)


def _cast_text_column(
    dataframe: pd.DataFrame,
    original_name: str,
    canonical_name: str,
    issues: list[dict[str, Any]],
) -> pd.Series:
    values: list[Any] = []
    for row_position, value in enumerate(dataframe[original_name].tolist()):
        if _is_missing(value):
            values.append(pd.NA)
        elif isinstance(value, str):
            values.append(value)
        else:
            _record_issue(
                issues,
                row_position,
                canonical_name,
                "text_conversion_error",
            )
            values.append(pd.NA)
    return pd.Series(values, index=dataframe.index, dtype="string")


def _cast_rr_source(
    dataframe: pd.DataFrame,
    original_name: str,
    canonical_name: str,
    issues: list[dict[str, Any]],
) -> pd.Series:
    """Convert RR exactly where possible and preserve fractional candidates."""
    values: list[Any] = []
    for row_position, value in enumerate(dataframe[original_name].tolist()):
        if _is_missing(value):
            values.append(pd.NA)
            continue
        if isinstance(value, (bool, np.bool_, date, datetime, complex, np.complexfloating)):
            _record_issue(issues, row_position, canonical_name, "rr_conversion_error")
            values.append(pd.NA)
            continue
        try:
            decimal_value = Decimal(str(value).strip())
        except (InvalidOperation, TypeError, ValueError):
            _record_issue(issues, row_position, canonical_name, "rr_conversion_error")
            values.append(pd.NA)
            continue
        if not decimal_value.is_finite():
            _record_issue(issues, row_position, canonical_name, "rr_conversion_error")
            values.append(pd.NA)
        elif decimal_value == decimal_value.to_integral_value():
            integer_value = int(decimal_value)
            if integer_value < -(2**63) or integer_value > 2**63 - 1:
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "rr_integer_overflow",
                )
                values.append(pd.NA)
            elif abs(integer_value) > 2**53 - 1:
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "rr_integer_precision_loss",
                )
                values.append(pd.NA)
            else:
                values.append(integer_value)
        else:
            try:
                float_value = float(decimal_value)
            except (TypeError, ValueError, OverflowError):
                float_value = None
            if float_value is None or not math.isfinite(float_value):
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "rr_conversion_error",
                )
                values.append(pd.NA)
            elif Decimal(str(float_value)) != decimal_value:
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "rr_fractional_precision_loss",
                )
                values.append(pd.NA)
            else:
                values.append(float_value)
    return pd.Series(values, index=dataframe.index, dtype="Float64")


def _cast_temporal_source(
    dataframe: pd.DataFrame,
    original_name: str,
    canonical_name: str,
    date_format: str,
    issues: list[dict[str, Any]],
) -> pd.Series:
    values: list[Any] = []
    for row_position, value in enumerate(dataframe[original_name].tolist()):
        if _is_missing(value):
            values.append(pd.NA)
        elif isinstance(value, str):
            values.append(value)
        elif isinstance(value, datetime):
            if (
                value.tzinfo is not None
                or value.utcoffset() is not None
                or value.time() != datetime.min.time()
            ):
                values.append(value.isoformat(sep=" "))
            else:
                values.append(value.strftime(date_format))
        elif isinstance(value, date):
            values.append(value.strftime(date_format))
        else:
            _record_issue(
                issues,
                row_position,
                canonical_name,
                "text_conversion_error",
            )
            values.append(pd.NA)
    return pd.Series(values, index=dataframe.index, dtype="string")


def _transform_dates(
    dataframe: pd.DataFrame,
    attribute: Mapping[str, Any],
    date_format: str,
    month_dictionary: Mapping[str, int],
    issues: list[dict[str, Any]],
) -> tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    original_name = attribute["original_name"]
    canonical_name = attribute["canonical_name"]
    date_values: list[Any] = []
    year_values: list[Any] = []
    month_values: list[Any] = []
    precision_values: list[str] = []
    month_lookup = {
        month_name.casefold(): month_number
        for month_name, month_number in month_dictionary.items()
    }
    for row_position, value in enumerate(dataframe[original_name].tolist()):
        parsed_date: date | None = None
        month_number: int | None = None
        precision = "Tidak diketahui"
        unsupported_date_issue = False
        if _is_missing(value):
            pass
        elif isinstance(value, datetime):
            if (
                value.tzinfo is not None
                or value.utcoffset() is not None
                or value.time() != datetime.min.time()
            ):
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "unsupported_datetime_precision",
                )
            else:
                timestamp = _to_datetime64_date(value.date())
                if timestamp is None:
                    _record_issue(
                        issues,
                        row_position,
                        canonical_name,
                        "datetime_out_of_bounds",
                    )
                    unsupported_date_issue = True
                else:
                    parsed_date = value.date()
        elif isinstance(value, date):
            if _to_datetime64_date(value) is not None:
                parsed_date = value
            else:
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "datetime_out_of_bounds",
                )
                unsupported_date_issue = True
        elif isinstance(value, str):
            try:
                parsed_datetime = datetime.strptime(value, date_format)
                if parsed_datetime.strftime(date_format) == value:
                    if _to_datetime64_date(parsed_datetime.date()) is not None:
                        parsed_date = parsed_datetime.date()
                    else:
                        _record_issue(
                            issues,
                            row_position,
                            canonical_name,
                            "datetime_out_of_bounds",
                        )
                        unsupported_date_issue = True
            except ValueError:
                pass
            if parsed_date is None:
                month_number = None
                if not unsupported_date_issue:
                    month_number = month_lookup.get(value.casefold())
                if month_number is not None:
                    precision = "Bulan saja"
                elif not unsupported_date_issue:
                    _record_issue(
                        issues,
                        row_position,
                        canonical_name,
                        "date_conversion_error",
                    )
        elif not _is_missing(value):
            _record_issue(
                issues,
                row_position,
                canonical_name,
                "date_conversion_error",
            )

        if parsed_date is not None:
            timestamp = _to_datetime64_date(parsed_date)
            if timestamp is None:
                _record_issue(
                    issues,
                    row_position,
                    canonical_name,
                    "datetime_out_of_bounds",
                )
                date_values.append(pd.NaT)
                year_values.append(pd.NA)
                month_values.append(pd.NA)
                precision_values.append("Tidak diketahui")
                continue
            date_values.append(timestamp)
            year_values.append(parsed_date.year)
            month_values.append(parsed_date.month)
            precision_values.append("Tanggal lengkap")
        else:
            date_values.append(pd.NaT)
            year_values.append(pd.NA)
            month_values.append(month_number if month_number is not None else pd.NA)
            precision_values.append(precision)
    return (
        pd.Series(date_values, index=dataframe.index, dtype="datetime64[ns]"),
        pd.Series(year_values, index=dataframe.index, dtype="Int64"),
        pd.Series(month_values, index=dataframe.index, dtype="Int64"),
        pd.Series(precision_values, index=dataframe.index, dtype="string"),
    )


def transform_to_canonical_schema(
    dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    date_format: str,
    month_dictionary: Mapping[str, int],
    target_mapping: Mapping[str, int],
    internal_issues: list[dict[str, Any]] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return canonical data and an aggregate report; row issues go to an optional sink."""
    if internal_issues is not None and not isinstance(internal_issues, list):
        raise TypeError("internal_issues must be a list when provided.")
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if dataframe.empty:
        raise EmptyDataFrameError(
            "Transformation requires at least one observation."
        )
    attributes = _validate_configuration(
        schema,
        date_format,
        month_dictionary,
        target_mapping,
    )
    expected_source_columns = [item["original_name"] for item in attributes]
    if (
        any(not isinstance(column, str) for column in dataframe.columns)
        or dataframe.columns.has_duplicates
        or list(dataframe.columns) != expected_source_columns
    ):
        raise TransformationStructureError(
            "DataFrame columns must exactly match the ordered original schema."
        )

    issues: list[dict[str, Any]] = []
    transformed = pd.DataFrame(index=dataframe.index.copy())
    date_attribute: Mapping[str, Any] | None = None
    target_attribute: Mapping[str, Any] | None = None
    for attribute in attributes:
        original_name = attribute["original_name"]
        canonical_name = attribute["canonical_name"]
        semantic_type = attribute["semantic_type"]
        destination_dtype = attribute["expected_destination_dtype"]
        if semantic_type == "temporal":
            date_attribute = attribute
            transformed[canonical_name] = _cast_temporal_source(
                dataframe,
                original_name,
                canonical_name,
                date_format,
                issues,
            )
        elif semantic_type == "target":
            target_attribute = attribute
            transformed[canonical_name] = _cast_text_column(
                dataframe,
                original_name,
                canonical_name,
                issues,
            )
        elif original_name == "RR":
            transformed[canonical_name] = _cast_rr_source(
                dataframe,
                original_name,
                canonical_name,
                issues,
            )
        elif destination_dtype in {"Int64", "Float64"}:
            transformed[canonical_name] = _cast_numeric_column(
                dataframe,
                original_name,
                canonical_name,
                destination_dtype,
                issues,
            )
        elif destination_dtype == "string":
            values = _cast_text_column(
                dataframe,
                original_name,
                canonical_name,
                issues,
            )
            mappings = APPROVED_CATEGORY_MAPPINGS.get(original_name)
            transformed[canonical_name] = values.replace(mappings) if mappings else values
        else:
            raise InvalidTransformationSchemaError(
                f"Unsupported transformation dtype for {original_name!r}."
            )

    if date_attribute is None or target_attribute is None:
        raise InvalidTransformationSchemaError(
            "Schema must define one temporal attribute and one target attribute."
        )
    date_values, year_values, month_values, precision_values = _transform_dates(
        dataframe,
        date_attribute,
        date_format,
        month_dictionary,
        issues,
    )
    transformed["tanggal_lengkap"] = date_values
    transformed["tahun"] = year_values
    transformed["bulan"] = month_values
    transformed["presisi_waktu"] = precision_values

    target_canonical = target_attribute["canonical_name"]
    target_labels = transformed[target_canonical]
    target_values: list[Any] = []
    for row_position, label in enumerate(target_labels.tolist()):
        if _is_missing(label):
            _record_issue(
                issues,
                row_position,
                target_canonical,
                "missing_target_label",
            )
            target_values.append(pd.NA)
        elif label in target_mapping:
            target_values.append(target_mapping[label])
        else:
            _record_issue(
                issues,
                row_position,
                target_canonical,
                "unknown_target_label",
            )
            target_values.append(pd.NA)
    transformed["status_diare"] = pd.Series(
        target_values,
        index=dataframe.index,
        dtype="Int64",
    )
    identifier_attribute = next(
        (item for item in attributes if item["semantic_type"] == "identifier"),
        None,
    )
    if identifier_attribute is not None:
        identifier_name = identifier_attribute["canonical_name"]
        for row_position, identifier in enumerate(transformed[identifier_name].tolist()):
            if _is_missing(identifier):
                _record_issue(
                    issues,
                    row_position,
                    identifier_name,
                    "missing_identifier",
                )
            elif isinstance(identifier, str) and not identifier.strip():
                _record_issue(
                    issues,
                    row_position,
                    identifier_name,
                    "blank_identifier",
                )

    rr_attribute = next(
        (item for item in attributes if item["original_name"] == "RR"),
        None,
    )
    if rr_attribute is not None:
        rr_name = rr_attribute["canonical_name"]
        rr_values = transformed[rr_name]
        if rr_values.isna().all():
            _record_issue(
                issues,
                None,
                rr_name,
                "all_missing_rr_nullable_int64_candidate",
                severity="WARNING",
            )
        fractional_positions = [
            position
            for position, value in enumerate(rr_values.tolist())
            if not _is_missing(value) and not float(value).is_integer()
        ]
        if fractional_positions:
            transformed[rr_name] = rr_values.astype("Float64")
            for row_position in fractional_positions:
                _record_issue(
                    issues,
                    row_position,
                    rr_name,
                    "fractional_rr_dtype_decision_pending",
                    severity="WARNING",
                )
        else:
            transformed[rr_name] = rr_values.astype("Int64")

    expected_output_columns = [
        item["canonical_name"] for item in attributes
    ] + DERIVED_COLUMNS
    if list(transformed.columns) != expected_output_columns or len(
        transformed.columns
    ) != 26:
        raise InvalidTransformationSchemaError(
            "Transformed DataFrame must contain the exact ordered 26-column schema."
        )

    issue_type_counts = Counter(issue["issue_type"] for issue in issues)
    issue_column_counts = Counter(issue["column_name"] for issue in issues)
    primary_canonical = [item["canonical_name"] for item in attributes]
    primary_source_missing = {
        item["original_name"]: int(dataframe[item["original_name"]].isna().sum())
        for item in attributes
    }
    primary_destination_missing = {
        column: int(transformed[column].isna().sum())
        for column in primary_canonical
    }
    source_dtypes = {
        item["original_name"]: str(dataframe[item["original_name"]].dtype)
        for item in attributes
    }
    destination_dtypes = {
        column: str(dtype) for column, dtype in transformed.dtypes.items()
    }
    date_precision_counts = {
        str(key): int(value)
        for key, value in transformed["presisi_waktu"].value_counts(
            dropna=False
        ).items()
    }
    target_counts = {
        str(key): int(value)
        for key, value in transformed["status_diare"].value_counts(
            dropna=False
        ).items()
    }
    known_target_counts = {
        label: int(target_labels.eq(label).sum())
        for label in target_mapping
    }
    target_label_counts = {
        **known_target_counts,
        "unknown": int(
            sum(issue["issue_type"] == "unknown_target_label" for issue in issues)
        ),
        "missing": int(target_labels.isna().sum()),
    }
    all_missing_rr = bool(transformed["rr"].isna().all())
    blocking_issue_count = sum(
        issue["severity"] == "FAIL" for issue in issues
    )
    warning_issue_count = sum(
        issue["severity"] == "WARNING" for issue in issues
    )
    quality_status = (
        "FAIL"
        if blocking_issue_count
        else "WARNING"
        if warning_issue_count
        else "PASS"
    )
    report = {
        "input_provenance": _dataframe_provenance(dataframe),
        "output_provenance": _dataframe_provenance(transformed),
        "rule_identifier": "canonical_schema_transformation",
        "rule_version": TRANSFORMATION_RULE_VERSION,
        "schema_version": schema.get("schema_version"),
        "input_row_count": len(dataframe),
        "output_row_count": len(transformed),
        "input_column_count": len(dataframe.columns),
        "output_column_count": len(transformed.columns),
        "output_columns": list(transformed.columns),
        "original_to_canonical_mapping": {
            item["original_name"]: item["canonical_name"]
            for item in attributes
        },
        "source_dtypes": source_dtypes,
        "destination_dtypes": destination_dtypes,
        "primary_missing_before": primary_source_missing,
        "primary_missing_after": primary_destination_missing,
        "derived_missing_counts": {
            column: int(transformed[column].isna().sum())
            for column in DERIVED_COLUMNS
        },
        "date_precision_distribution": date_precision_counts,
        "target_mapping_counts": target_counts,
        "target_label_counts": target_label_counts,
        "missing_target_count": int(transformed["status_diare"].isna().sum()),
        "unknown_target_count": sum(
            issue["issue_type"] == "unknown_target_label"
            for issue in issues
        ),
        "conditional_dtype_decisions": {
            "rr": (
                "Int64_nullable_candidate"
                if all_missing_rr
                else "Float64_pending"
                if any(
                    issue["issue_type"] == "fractional_rr_dtype_decision_pending"
                    and issue["column_name"] == "rr"
                    for issue in issues
                )
                else str(transformed["rr"].dtype)
            )
        },
        "rows_removed": 0,
        "rows_retained": len(transformed),
        "retention_percentage": (
            len(transformed) / len(dataframe) * 100
            if len(dataframe)
            else None
        ),
        "conversion_error_count": sum(
            issue["severity"] == "FAIL" for issue in issues
        ),
        "pending_decision_issue_count": sum(
            issue["severity"] == "WARNING" for issue in issues
        ),
        "blocking_issue_count": blocking_issue_count,
        "warning_issue_count": warning_issue_count,
        "issue_counts_by_type": dict(issue_type_counts),
        "issue_counts_by_column": dict(issue_column_counts),
        "issue_counts_by_severity": {
            "FAIL": blocking_issue_count,
            "WARNING": warning_issue_count,
        },
        "execution_status": "success",
        "quality_status": quality_status,
    }
    report["validation_proof"] = _upstream_proof("transformation", report, issues)
    if internal_issues is not None:
        internal_issues.extend(issues)
    return transformed, report
