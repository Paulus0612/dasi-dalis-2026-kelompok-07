"""Rule-based representation cleaning for Phase 3.5."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any, Mapping

import numpy as np
import pandas as pd

from .validation import _dataframe_provenance, _upstream_proof


IDENTIFIER_COLUMN = "ID BALITA"
TD_COLUMN = "TD"
RULE_VERSION = "1.0.0"
APPROVED_PLACEHOLDER_RULES = {
    TD_COLUMN: (".",),
}


class DataCleaningError(Exception):
    """Base exception for Data Cleaning failures."""


class EmptyDataFrameError(DataCleaningError):
    """Raised when the DataFrame has no observations."""


class CleaningStructureError(DataCleaningError):
    """Raised when required cleaning structure is invalid."""


class InvalidCleaningConfigurationError(DataCleaningError):
    """Raised when cleaning configuration is invalid or unsafe."""


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _values_equal(left: Any, right: Any) -> bool:
    if _is_missing(left) and _is_missing(right):
        return True
    if _is_missing(left) or _is_missing(right):
        return False
    if isinstance(left, (bool, np.bool_)) or isinstance(right, (bool, np.bool_)):
        return type(left) is type(right) and left == right
    if isinstance(left, str) or isinstance(right, str):
        return isinstance(left, str) and isinstance(right, str) and left == right
    try:
        return bool(left == right)
    except (TypeError, ValueError):
        return False


def _validate_placeholder_rules(
    placeholder_rules: Mapping[str, Any] | None,
    columns: list[str],
) -> dict[str, tuple[str, ...]]:
    if placeholder_rules is None:
        return {}
    if not isinstance(placeholder_rules, Mapping):
        raise InvalidCleaningConfigurationError(
            "placeholder_rules must be a mapping."
        )

    validated: dict[str, tuple[str, ...]] = {}
    for column, placeholders in placeholder_rules.items():
        if not isinstance(column, str) or column not in columns:
            raise InvalidCleaningConfigurationError(
                "Placeholder rules may only refer to available columns."
            )
        if column not in APPROVED_PLACEHOLDER_RULES:
            raise InvalidCleaningConfigurationError(
                f"Placeholder rules for {column!r} are not approved."
            )
        if isinstance(placeholders, str):
            placeholder_values = (placeholders,)
        elif isinstance(placeholders, (list, tuple)):
            placeholder_values = tuple(placeholders)
        else:
            raise InvalidCleaningConfigurationError(
                f"Placeholder rule for {column!r} must contain text placeholders."
            )
        if any(not isinstance(value, str) for value in placeholder_values):
            raise InvalidCleaningConfigurationError(
                f"Placeholder rule for {column!r} must contain only text."
            )
        if set(placeholder_values) != set(APPROVED_PLACEHOLDER_RULES[column]):
            raise InvalidCleaningConfigurationError(
                f"Only approved placeholders may be configured for {column!r}."
            )
        validated[column] = placeholder_values
    return validated


def _validate_schema(
    schema: Mapping[str, Any] | None,
) -> set[str]:
    required_columns = {IDENTIFIER_COLUMN, "Status Diare"}
    if schema is None:
        return required_columns
    if not isinstance(schema, Mapping):
        raise InvalidCleaningConfigurationError(
            "schema must be a mapping when provided."
        )
    attribute_definitions = schema.get("attributes")
    if not isinstance(attribute_definitions, list):
        raise InvalidCleaningConfigurationError(
            "schema attributes must be a list when provided."
        )
    seen_columns: set[str] = set()
    for attribute in attribute_definitions:
        if not isinstance(attribute, Mapping):
            raise InvalidCleaningConfigurationError(
                "Each schema attribute must be a mapping."
            )
        column = attribute.get("original_name")
        nullable = attribute.get("nullable_policy")
        required = attribute.get("required_field")
        if (
            not isinstance(column, str)
            or not column
            or nullable not in {"nullable", "not_nullable"}
            or not isinstance(required, bool)
        ):
            raise InvalidCleaningConfigurationError(
                "Schema attributes require a name, nullable policy, and required status."
            )
        if column in seen_columns:
            raise InvalidCleaningConfigurationError(
                "Schema contains duplicate original column names."
            )
        seen_columns.add(column)
        if required and nullable != "nullable":
            required_columns.add(column)
    return required_columns


def clean_representations(
    dataframe: pd.DataFrame,
    trim_strings: bool,
    empty_to_missing: bool,
    placeholder_rules: Mapping[str, Any] | None = None,
    schema: Mapping[str, Any] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Create a cleaned DataFrame copy and return aggregate audit metadata.

    The source DataFrame is never mutated. Only non-ID string representations
    and explicitly approved placeholders are changed.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(trim_strings, bool):
        raise InvalidCleaningConfigurationError(
            "trim_strings must be a boolean."
        )
    if not isinstance(empty_to_missing, bool):
        raise InvalidCleaningConfigurationError(
            "empty_to_missing must be a boolean."
        )
    if dataframe.empty or len(dataframe.columns) == 0:
        raise EmptyDataFrameError(
            "Cleaning requires at least one observation and one column."
        )
    if any(not isinstance(column, str) for column in dataframe.columns):
        raise CleaningStructureError(
            "DataFrame column names must be text."
        )
    duplicate_columns = [
        column
        for column, count in dataframe.columns.value_counts().items()
        if count > 1
    ]
    if duplicate_columns:
        raise CleaningStructureError(
            "DataFrame contains duplicate column names."
        )
    if IDENTIFIER_COLUMN not in dataframe.columns:
        raise CleaningStructureError(
            f"DataFrame missing identifier column {IDENTIFIER_COLUMN!r}."
        )
    if TD_COLUMN not in dataframe.columns:
        raise CleaningStructureError(
            f"DataFrame missing required cleaning column {TD_COLUMN!r}."
        )

    columns = list(dataframe.columns)
    validated_placeholders = _validate_placeholder_rules(
        placeholder_rules,
        columns,
    )
    required_columns = _validate_schema(schema)
    cleaned = dataframe.copy(deep=True)

    rows_before = int(len(dataframe))
    columns_before = int(len(dataframe.columns))
    missing_before = int(dataframe.isna().sum().sum())
    missing_before_by_column = {
        column: int(dataframe[column].isna().sum())
        for column in columns
    }

    trimmed_cell_count = 0
    empty_to_missing_count = 0
    placeholder_replacement_count = 0
    changes_per_column: dict[str, int] = defaultdict(int)
    id_whitespace_issue_count = 0

    for row_position in range(len(cleaned)):
        if IDENTIFIER_COLUMN in cleaned.columns:
            identifier_value = cleaned.iloc[row_position][IDENTIFIER_COLUMN]
            if isinstance(identifier_value, str):
                if identifier_value != identifier_value.strip():
                    id_whitespace_issue_count += 1

    for column in columns:
        if column == IDENTIFIER_COLUMN:
            continue
        for row_position in range(len(cleaned)):
            original_value = cleaned.iloc[row_position][column]
            if _is_missing(original_value):
                continue
            if not isinstance(original_value, str):
                continue

            updated_value = original_value
            if trim_strings:
                trimmed_value = original_value.strip()
                if trimmed_value != original_value:
                    trimmed_cell_count += 1
                    updated_value = trimmed_value

            if (
                empty_to_missing
                and isinstance(updated_value, str)
                and updated_value.strip() == ""
            ):
                empty_to_missing_count += 1
                updated_value = pd.NA

            if (
                column in validated_placeholders
                and isinstance(updated_value, str)
                and updated_value in validated_placeholders[column]
            ):
                placeholder_replacement_count += 1
                updated_value = pd.NA

            cleaned.iloc[row_position, cleaned.columns.get_loc(column)] = updated_value

    actual_changed_positions: set[tuple[int, str]] = set()
    for column in columns:
        for row_position in range(len(cleaned)):
            before_value = dataframe.iloc[row_position][column]
            after_value = cleaned.iloc[row_position][column]
            if not _values_equal(before_value, after_value):
                actual_changed_positions.add((row_position, column))
                changes_per_column[column] += 1

    actual_changed_cell_count = len(actual_changed_positions)
    missing_after = int(cleaned.isna().sum().sum())
    missing_after_by_column = {
        column: int(cleaned[column].isna().sum())
        for column in columns
    }

    unresolved_issues: list[dict[str, Any]] = []
    for column in sorted(required_columns):
        if column not in cleaned.columns:
            unresolved_issues.append({
                "type": "missing_required_column",
                "column": column,
                "count": 1,
                "status": "unresolved",
            })
            continue
        missing_count = int(cleaned[column].isna().sum())
        if missing_count:
            unresolved_issues.append({
                "type": "missing_required_value",
                "column": column,
                "count": missing_count,
                "status": "unresolved",
            })

    duplicate_rows_after = int(cleaned.duplicated(keep="first").sum())
    id_series = cleaned[IDENTIFIER_COLUMN]
    non_missing_ids = id_series.loc[
        id_series.map(lambda value: not _is_missing(value))
    ]
    duplicate_ids_after = int(non_missing_ids.duplicated(keep="first").sum())

    id_conflict_group_count = 0
    if duplicate_ids_after:
        groups: dict[Any, list[int]] = defaultdict(list)
        for position, identifier in enumerate(id_series.tolist()):
            if not _is_missing(identifier):
                groups[identifier].append(position)
        for positions in groups.values():
            if len(positions) < 2:
                continue
            signatures: set[tuple[Any, ...]] = set()
            for position in positions:
                row_signature: list[Any] = []
                for column in columns:
                    if column == IDENTIFIER_COLUMN:
                        continue
                    value = cleaned.iloc[position][column]
                    if _is_missing(value):
                        row_signature.append(("missing", column))
                    elif isinstance(value, (bool, np.bool_)):
                        row_signature.append(("bool", column, bool(value)))
                    elif isinstance(value, str):
                        row_signature.append(("text", column, value))
                    elif isinstance(value, (int, float, np.integer, np.floating)):
                        row_signature.append(("number", column, float(value)))
                    else:
                        row_signature.append(("other", column, repr(value)))
                signatures.add(tuple(row_signature))
            if len(signatures) > 1:
                id_conflict_group_count += 1

    rows_after = int(len(cleaned))
    columns_after = int(len(cleaned.columns))
    total_cells = rows_after * columns_after
    missing_change = missing_after - missing_before
    completeness_before = (
        ((rows_before * columns_before) - missing_before)
        / (rows_before * columns_before)
        * 100
        if rows_before * columns_before
        else 0.0
    )
    completeness_after = (
        (total_cells - missing_after) / total_cells * 100
        if total_cells
        else 0.0
    )
    data_retention = (
        rows_after / rows_before * 100
        if rows_before
        else 0.0
    )

    if duplicate_rows_after:
        unresolved_issues.append({
            "type": "duplicate_rows",
            "count": duplicate_rows_after,
            "status": "retained",
        })
    if duplicate_ids_after:
        unresolved_issues.append({
            "type": "duplicate_ids",
            "count": duplicate_ids_after,
            "status": "retained",
        })
    if id_conflict_group_count:
        unresolved_issues.append({
            "type": "duplicate_id_conflicts",
            "count": id_conflict_group_count,
            "status": "retained",
        })
    if id_whitespace_issue_count:
        unresolved_issues.append({
            "type": "identifier_whitespace",
            "count": id_whitespace_issue_count,
            "status": "reported_not_modified",
        })

    missing_by_column_change = {
        column: missing_after_by_column[column] - missing_before_by_column[column]
        for column in columns
    }
    audit = {
        "input_provenance": _dataframe_provenance(dataframe),
        "output_provenance": _dataframe_provenance(cleaned),
        "rule_identifier": "rule_based_data_cleaning",
        "rule_version": RULE_VERSION,
        "rows_before": rows_before,
        "rows_after": rows_after,
        "columns_before": columns_before,
        "columns_after": columns_after,
        "missing_before": missing_before,
        "complete_rows_before": int(dataframe.notna().all(axis=1).sum()),
        "missing_after": missing_after,
        "missing_change": missing_change,
        "missing_before_by_column": missing_before_by_column,
        "missing_after_by_column": missing_after_by_column,
        "missing_change_by_column": missing_by_column_change,
        "trimmed_cell_count": trimmed_cell_count,
        "empty_to_missing_count": empty_to_missing_count,
        "placeholder_replacement_count": placeholder_replacement_count,
        "actual_changed_cell_count": actual_changed_cell_count,
        "changes_per_column": {
            column: changes_per_column[column]
            for column in columns
            if changes_per_column[column]
        },
        "rows_removed": max(rows_before - rows_after, 0),
        "columns_removed": max(columns_before - columns_after, 0),
        "data_retention_percentage": data_retention,
        "completeness_before": completeness_before,
        "completeness_after": completeness_after,
        "imputation_performed": False,
        "identifier_whitespace_issue_count": id_whitespace_issue_count,
        "unresolved_issues": unresolved_issues,
        "cleaning_status": "success",
    }
    audit["validation_proof"] = _upstream_proof("cleaning", audit)
    json.dumps(audit, allow_nan=False)
    return cleaned, audit
