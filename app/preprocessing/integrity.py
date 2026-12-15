"""Read-only technical integrity verification for loaded DataFrames."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from .validation import _dataframe_provenance, _upstream_proof


class DataIntegrityError(Exception):
    """Base exception for data integrity verification."""


class EmptyDataFrameError(DataIntegrityError):
    """Raised when the input DataFrame has no observations."""


class IntegrityStructureError(DataIntegrityError):
    """Raised when required integrity columns or structure are invalid."""


class InvalidLocationReferenceError(DataIntegrityError):
    """Raised when an approved location reference is structurally invalid."""


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _json_number(value: float, digits: int = 12) -> int | float:
    if not np.isfinite(value):
        return 0
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return round(value, digits)


def _validate_location_reference(
    location_reference: Any,
) -> set[tuple[Any, Any]] | None:
    if location_reference is None:
        return None

    if isinstance(location_reference, pd.DataFrame):
        if not {"Kabupaten", "Kecamatan"}.issubset(location_reference.columns):
            raise InvalidLocationReferenceError(
                "Location reference DataFrame must contain Kabupaten and Kecamatan."
            )
        if len(location_reference.columns) != len(set(location_reference.columns)):
            raise InvalidLocationReferenceError(
                "Location reference contains duplicate columns."
            )
        rows = location_reference[["Kabupaten", "Kecamatan"]]
    elif isinstance(location_reference, Mapping):
        kabupaten_values = location_reference.get("Kabupaten")
        kecamatan_values = location_reference.get("Kecamatan")
        if not isinstance(kabupaten_values, Sequence) or isinstance(
            kabupaten_values, (str, bytes)
        ):
            raise InvalidLocationReferenceError(
                "Location reference mapping requires Kabupaten sequence."
            )
        if not isinstance(kecamatan_values, Sequence) or isinstance(
            kecamatan_values, (str, bytes)
        ):
            raise InvalidLocationReferenceError(
                "Location reference mapping requires Kecamatan sequence."
            )
        if len(kabupaten_values) != len(kecamatan_values):
            raise InvalidLocationReferenceError(
                "Location reference mapping lists must have equal lengths."
            )
        rows = pd.DataFrame(
            {
                "Kabupaten": list(kabupaten_values),
                "Kecamatan": list(kecamatan_values),
            }
        )
    elif isinstance(location_reference, Sequence) and not isinstance(
        location_reference, (str, bytes)
    ):
        pairs: list[tuple[Any, Any]] = []
        for pair in location_reference:
            if not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)):
                raise InvalidLocationReferenceError(
                    "Location reference pairs must be Kabupaten/Kecamatan sequences."
                )
            if len(pair) != 2:
                raise InvalidLocationReferenceError(
                    "Each location reference pair must contain exactly two values."
                )
            pairs.append((pair[0], pair[1]))
        rows = pd.DataFrame(pairs, columns=["Kabupaten", "Kecamatan"])
    else:
        raise InvalidLocationReferenceError(
            "Location reference must be a DataFrame, mapping, or pair sequence."
        )

    pairs_set: set[tuple[Any, Any]] = set()
    for kabupaten, kecamatan in rows.itertuples(index=False, name=None):
        if (
            _is_missing(kabupaten)
            or _is_missing(kecamatan)
            or not isinstance(kabupaten, str)
            or not isinstance(kecamatan, str)
            or not kabupaten.strip()
            or not kecamatan.strip()
        ):
            raise InvalidLocationReferenceError(
                "Location reference pairs must be non-empty text values."
            )
        pairs_set.add((kabupaten.strip(), kecamatan.strip()))
    if not pairs_set:
        raise InvalidLocationReferenceError(
            "Location reference must contain at least one valid pair."
        )
    return pairs_set


def _row_conflict_signature(
    row: pd.Series,
    id_column: str,
) -> tuple[Any, ...]:
    signature: list[Any] = []
    for column in sorted(column for column in row.index if column != id_column):
        value = row[column]
        if _is_missing(value):
            signature.append(("<missing>", str(column)))
        elif isinstance(value, (bool, np.bool_)):
            signature.append(("bool", str(column), bool(value)))
        elif isinstance(value, (int, float, np.integer, np.floating)) and not isinstance(
            value, (complex, np.complexfloating)
        ):
            try:
                numeric = float(value)
                if np.isfinite(numeric):
                    signature.append(("number", str(column), numeric))
                    continue
            except (TypeError, ValueError, OverflowError):
                pass
            signature.append(("text", str(column), repr(value)))
        elif isinstance(value, str):
            signature.append(("text", str(column), value))
        else:
            signature.append(("text", str(column), repr(value)))
    return tuple(signature)


def verify_integrity(
    dataframe: pd.DataFrame,
    id_column: str,
    location_reference: Any = None,
) -> dict[str, Any]:
    """Verify table integrity without changing or joining the source data.

    The report contains aggregates only and does not include individual IDs or
    location values.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(id_column, str) or not id_column.strip():
        raise IntegrityStructureError(
            "id_column must be a non-empty column name."
        )
    if dataframe.empty or len(dataframe.columns) == 0:
        raise EmptyDataFrameError(
            "Integrity verification requires at least one observation and one column."
        )
    if any(not isinstance(column, str) for column in dataframe.columns):
        raise IntegrityStructureError(
            "DataFrame column names must be text."
        )
    duplicate_columns = [
        column
        for column, count in dataframe.columns.value_counts().items()
        if count > 1
    ]
    if duplicate_columns:
        raise IntegrityStructureError(
            "DataFrame contains duplicate column names."
        )
    if id_column not in dataframe.columns:
        raise IntegrityStructureError(
            f"DataFrame missing identifier column {id_column!r}."
        )
    missing_location_columns = [
        column
        for column in ("Kabupaten", "Kecamatan")
        if column not in dataframe.columns
    ]
    if missing_location_columns:
        raise IntegrityStructureError(
            "DataFrame missing required location columns: "
            f"{missing_location_columns!r}."
        )

    approved_pairs = _validate_location_reference(location_reference)

    row_count = len(dataframe)
    id_series = dataframe[id_column]
    non_missing_mask = id_series.map(lambda value: not _is_missing(value))
    non_missing_ids = id_series.loc[non_missing_mask]
    non_missing_count = int(len(non_missing_ids))
    missing_id_count = int(row_count - non_missing_count)
    unique_id_count = int(non_missing_ids.nunique(dropna=True))
    duplicate_id_count = int(non_missing_ids.duplicated(keep="first").sum())
    duplicate_id_groups = int(
        non_missing_ids.value_counts(dropna=True).gt(1).sum()
    )
    duplicate_id_rows = int(
        non_missing_ids.value_counts(dropna=True).loc[
            lambda counts: counts.gt(1)
        ].sum()
    )

    id_completeness = (
        non_missing_count / row_count * 100
        if row_count
        else 0.0
    )
    id_uniqueness = (
        unique_id_count / non_missing_count * 100
        if non_missing_count
        else None
    )
    duplicate_id_rate = (
        duplicate_id_count / row_count * 100
        if row_count
        else 0.0
    )

    trimmed_forms: dict[str, set[str]] = defaultdict(set)
    for value in non_missing_ids.tolist():
        if isinstance(value, str) and value.strip():
            trimmed_forms[value.strip()].add(value)
    trimmed_collision_count = sum(
        len(original_values) > 1
        for original_values in trimmed_forms.values()
    )

    duplicate_row_count = int(dataframe.duplicated(keep="first").sum())

    groups: dict[Any, list[int]] = defaultdict(list)
    for position, value in enumerate(id_series.tolist()):
        if not _is_missing(value):
            groups[value].append(position)
    conflict_group_count = 0
    conflict_rows = 0
    for positions in groups.values():
        if len(positions) < 2:
            continue
        signatures = {
            _row_conflict_signature(dataframe.iloc[position], id_column)
            for position in positions
        }
        if len(signatures) > 1:
            conflict_group_count += 1
            conflict_rows += len(positions)

    kabupaten = dataframe["Kabupaten"]
    kecamatan = dataframe["Kecamatan"]
    kabupaten_present = kabupaten.map(lambda value: not _is_missing(value))
    kecamatan_present = kecamatan.map(lambda value: not _is_missing(value))

    both_present = int((kabupaten_present & kecamatan_present).sum())
    kabupaten_missing_kecamatan_present = int(
        (~kabupaten_present & kecamatan_present).sum()
    )
    kabupaten_present_kecamatan_missing = int(
        (kabupaten_present & ~kecamatan_present).sum()
    )
    both_missing = int((~kabupaten_present & ~kecamatan_present).sum())
    location_condition_total = (
        both_present
        + kabupaten_missing_kecamatan_present
        + kabupaten_present_kecamatan_missing
        + both_missing
    )
    if location_condition_total != row_count:
        raise IntegrityStructureError(
            "Location completeness conditions do not reconcile to observation count."
        )

    complete_pairs = {
        (kabupaten.iloc[position], kecamatan.iloc[position])
        for position in range(row_count)
        if kabupaten_present.iloc[position] and kecamatan_present.iloc[position]
    }
    distinct_complete_pairs = len(complete_pairs)

    if approved_pairs is None:
        geographic_status = "not verified"
        geographic = {
            "status": geographic_status,
            "matched_row_count": 0,
            "unmatched_row_count": 0,
            "missing_location_row_count": int(row_count - both_present),
            "complete_location_rows_not_verified": both_present,
            "matched_distinct_pair_count": 0,
            "unmatched_distinct_pair_count": 0,
            "reference_distinct_pair_count": 0,
            "limitation": "No approved location reference was provided.",
            "matched_pairs": 0,
            "unmatched_pairs": 0,
            "uncheckable_pairs": int(row_count - both_present),
            "reference_pair_count": 0,
        }
    else:
        matched_distinct_pairs = set()
        unmatched_distinct_pairs = set()
        matched_row_count = 0
        unmatched_row_count = 0
        for position in range(row_count):
            if not (kabupaten_present.iloc[position] and kecamatan_present.iloc[position]):
                continue
            pair = (
                kabupaten.iloc[position],
                kecamatan.iloc[position],
            )
            if pair in approved_pairs:
                matched_row_count += 1
                matched_distinct_pairs.add(pair)
            else:
                unmatched_row_count += 1
                unmatched_distinct_pairs.add(pair)
        geographic_status = "verified"
        geographic = {
            "status": geographic_status,
            "matched_row_count": matched_row_count,
            "unmatched_row_count": unmatched_row_count,
            "missing_location_row_count": int(row_count - both_present),
            "complete_location_rows_not_verified": 0,
            "matched_distinct_pair_count": len(matched_distinct_pairs),
            "unmatched_distinct_pair_count": len(unmatched_distinct_pairs),
            "reference_distinct_pair_count": len(approved_pairs),
            "limitation": None,
            "matched_pairs": matched_row_count,
            "unmatched_pairs": unmatched_row_count,
            "uncheckable_pairs": int(row_count - both_present),
            "reference_pair_count": len(approved_pairs),
        }

    issues: list[dict[str, Any]] = []
    if missing_id_count:
        issues.append({
            "severity": "FAIL",
            "code": "missing_identifier",
            "count": missing_id_count,
        })
    if duplicate_id_count:
        issues.append({
            "severity": "FAIL",
            "code": "duplicate_identifier",
            "count": duplicate_id_count,
        })
    if conflict_group_count:
        issues.append({
            "severity": "FAIL",
            "code": "duplicate_identifier_conflict",
            "count": conflict_group_count,
        })
    if duplicate_row_count:
        issues.append({
            "severity": "WARNING",
            "code": "duplicate_row",
            "count": duplicate_row_count,
        })
    if trimmed_collision_count:
        issues.append({
            "severity": "WARNING",
            "code": "potential_identifier_collision_after_trim",
            "count": trimmed_collision_count,
        })
    if (
        kabupaten_missing_kecamatan_present
        or kabupaten_present_kecamatan_missing
        or both_missing
    ):
        issues.append({
            "severity": "WARNING",
            "code": "location_missing",
            "count": (
                kabupaten_missing_kecamatan_present
                + kabupaten_present_kecamatan_missing
                + both_missing
            ),
        })
    if approved_pairs is None:
        issues.append({
            "severity": "WARNING",
            "code": "geographic_reference_not_verified",
            "count": both_present,
        })
    elif geographic["unmatched_row_count"]:
        issues.append({
            "severity": "WARNING",
            "code": "location_pair_not_in_reference",
            "count": geographic["unmatched_row_count"],
        })

    severity_rank = {"PASS": 0, "WARNING": 1, "FAIL": 2}
    if any(issue["severity"] == "FAIL" for issue in issues):
        technical_status = "FAIL"
    elif issues:
        technical_status = "WARNING"
    else:
        technical_status = "PASS"

    report = {
        "input_provenance": _dataframe_provenance(dataframe),
        "structure_summary": {
            "observation_count": row_count,
            "column_count": len(dataframe.columns),
            "required_location_columns_present": True,
        },
        "identifier_completeness": {
            "total_observations": row_count,
            "non_missing_ids": non_missing_count,
            "missing_ids": missing_id_count,
            "completeness_percentage": _json_number(id_completeness),
        },
        "identifier_uniqueness": {
            "unique_non_missing_ids": unique_id_count,
            "duplicate_ids_after_first": duplicate_id_count,
            "duplicate_id_group_count": duplicate_id_groups,
            "rows_in_duplicate_id_groups": duplicate_id_rows,
            "uniqueness_percentage": (
                _json_number(id_uniqueness)
                if id_uniqueness is not None
                else None
            ),
            "status": (
                "computed"
                if id_uniqueness is not None
                else "not computable"
            ),
        },
        "duplicate_row_summary": {
            "duplicate_row_count": duplicate_row_count,
            "duplicate_row_rate": _json_number(
                duplicate_row_count / row_count * 100
                if row_count
                else 0.0
            ),
        },
        "duplicate_identifier_summary": {
            "duplicate_id_count": duplicate_id_count,
            "duplicate_id_group_count": duplicate_id_groups,
            "rows_in_duplicate_id_groups": duplicate_id_rows,
            "duplicate_id_rate": _json_number(duplicate_id_rate),
        },
        "duplicate_identifier_conflict_summary": {
            "conflict_group_count": conflict_group_count,
            "affected_row_count": conflict_rows,
        },
        "potential_identifier_collision_after_trimming": {
            "duplicate_id_count": trimmed_collision_count,
            "status": (
                "detected"
                if trimmed_collision_count
                else "not detected"
            ),
        },
        "location_completeness": {
            "both_present": both_present,
            "kabupaten_missing_kecamatan_present": kabupaten_missing_kecamatan_present,
            "kabupaten_present_kecamatan_missing": kabupaten_present_kecamatan_missing,
            "both_missing": both_missing,
            "condition_total": location_condition_total,
            "distinct_complete_location_pair_count": distinct_complete_pairs,
        },
        "geographic_verification": geographic,
        "aggregate_issue_summary": {
            "issues": issues,
            "issue_count": len(issues),
        },
        "technical_integrity_status": technical_status,
        "severity_precedence": severity_rank,
        "limitations": [
            "Technical table integrity does not prove provenance of the original source.",
            "Location pairs are not validated unless an approved reference is provided.",
            "No join, merge, row deletion, ID repair, or location imputation was performed.",
        ],
    }
    report["validation_proof"] = _upstream_proof("integrity", report)
    return report
