"""Dictionary-based exact category standardization for Phase 3.6."""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from .validation import _dataframe_provenance, _upstream_proof


RULE_VERSION = "1.0.0"
SOURCE_WATER_COLUMN = "Sumber Air"
FOOD_COLUMN = "Jenis makanan dalam 24 jam terakhir"
IMMUNIZATION_COLUMN = "Imunisasi Rotavirus"
TARGET_COLUMN = "Status Diare"
IDENTIFIER_COLUMN = "ID BALITA"
APPROVED_WATER_MAPPINGS = {
    "Sumur": "Air Sumur",
    "Air sumur": "Air Sumur",
    "Air sumur terlindungi": "Air Sumur",
    "Air Sumur terlindungi": "Air Sumur",
    "PDAM": "Air PDAM",
}
APPROVED_FOOD_MAPPINGS = {
    "ASI + pisang": "ASI + MPASI",
    "Nasi lembek + ikan": "Nasi/bubur + lauk",
    "Nasi + sayur bayam": "Nasi/bubur + lauk",
    "Nasi tim + sayur": "Nasi/bubur + lauk",
    "Bubur ayam": "Nasi/bubur + lauk",
    "Nasi + tempe": "Nasi/bubur + lauk",
    "Roti + susu formula": "Susu formula + MPASI",
    "Bubur susu": "Susu formula + MPASI",
    "ASI eksklusif": "ASI",
}
REQUIRED_COLUMNS = [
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
REQUIRED_CATEGORY_COLUMNS = {
    "Jenis Kelamin",
    "Kabupaten",
    "Kecamatan",
    "Jenis makanan dalam 24 jam terakhir",
    "Sumber Air",
    "Pengelolaan Air (Dimasak)",
    "Cuci tangan",
    "Imunisasi Rotavirus",
    "Bentuk feses",
    "Status Diare",
}


class DataStandardizationError(Exception):
    """Base exception for data standardization."""


class EmptyDataFrameError(DataStandardizationError):
    """Raised when the input DataFrame has no observations."""


class StandardizationStructureError(DataStandardizationError):
    """Raised when required structure is invalid."""


class InvalidCategoryDictionaryError(DataStandardizationError):
    """Raised when category dictionary configuration is invalid."""


class InvalidLocationReferenceError(DataStandardizationError):
    """Raised when an optional location reference is invalid."""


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


def _validate_location_reference(location_reference: Any) -> str:
    if location_reference is None:
        return "not verified"
    if isinstance(location_reference, pd.DataFrame):
        if not {"Kabupaten", "Kecamatan"}.issubset(location_reference.columns):
            raise InvalidLocationReferenceError(
                "Location reference must contain Kabupaten and Kecamatan."
            )
        rows = location_reference[["Kabupaten", "Kecamatan"]].itertuples(
            index=False,
            name=None,
        )
    elif isinstance(location_reference, Mapping):
        kabupaten = location_reference.get("Kabupaten")
        kecamatan = location_reference.get("Kecamatan")
        if (
            not isinstance(kabupaten, Sequence)
            or isinstance(kabupaten, (str, bytes))
            or not isinstance(kecamatan, Sequence)
            or isinstance(kecamatan, (str, bytes))
            or len(kabupaten) != len(kecamatan)
        ):
            raise InvalidLocationReferenceError(
                "Location reference mapping is invalid."
            )
        rows = zip(kabupaten, kecamatan)
    elif isinstance(location_reference, Sequence) and not isinstance(
        location_reference,
        (str, bytes),
    ):
        rows = location_reference
    else:
        raise InvalidLocationReferenceError(
            "Location reference must be a DataFrame, mapping, or pair sequence."
        )

    pair_count = 0
    for pair in rows:
        if not isinstance(pair, Sequence) or isinstance(pair, (str, bytes)):
            raise InvalidLocationReferenceError(
                "Each location reference pair must contain two text values."
            )
        if len(pair) != 2:
            raise InvalidLocationReferenceError(
                "Each location reference pair must contain exactly two values."
            )
        kabupaten, kecamatan = pair
        if (
            not isinstance(kabupaten, str)
            or not kabupaten.strip()
            or not isinstance(kecamatan, str)
            or not kecamatan.strip()
        ):
            raise InvalidLocationReferenceError(
                "Location reference values must be non-empty text."
            )
        pair_count += 1
    if pair_count == 0:
        raise InvalidLocationReferenceError(
            "Location reference must contain at least one pair."
        )
    return "reference_available_not_verified"


def _validate_dictionary(
    category_dictionary: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    if not isinstance(category_dictionary, Mapping):
        raise InvalidCategoryDictionaryError(
            "category_dictionary must be a mapping."
        )
    dictionary_version = category_dictionary.get("dictionary_version")
    if not isinstance(dictionary_version, str) or not dictionary_version.strip():
        raise InvalidCategoryDictionaryError(
            "Category dictionary version is required."
        )
    columns = category_dictionary.get("columns")
    if not isinstance(columns, Mapping):
        raise InvalidCategoryDictionaryError(
            "Category dictionary must contain a columns mapping."
        )
    if any(not isinstance(column, str) for column in columns):
        raise InvalidCategoryDictionaryError(
            "Category dictionary column names must be text."
        )
    configured_columns = set(columns)
    if configured_columns != REQUIRED_CATEGORY_COLUMNS:
        raise InvalidCategoryDictionaryError(
            "Category dictionary columns do not match the categorical schema; "
            f"missing={sorted(REQUIRED_CATEGORY_COLUMNS - configured_columns)!r}, "
            f"unexpected={sorted(configured_columns - REQUIRED_CATEGORY_COLUMNS)!r}."
        )

    validated: dict[str, dict[str, Any]] = {}
    for column, configuration in columns.items():
        if not isinstance(column, str) or not isinstance(configuration, Mapping):
            raise InvalidCategoryDictionaryError(
                "Category dictionary entries must be named mappings."
            )
        required_fields = {
            "observed_categories",
            "approved_categories",
            "approved_mappings",
            "pending_mappings",
            "verification_status",
            "pending_decisions",
        }
        if not required_fields.issubset(configuration):
            raise InvalidCategoryDictionaryError(
                f"Category dictionary entry {column!r} is incomplete."
            )
        for field in (
            "observed_categories",
            "approved_categories",
            "pending_decisions",
        ):
            values = configuration[field]
            if not isinstance(values, list) or any(
                not isinstance(value, str) or not value.strip()
                for value in values
            ):
                raise InvalidCategoryDictionaryError(
                    f"{column!r}.{field} must contain non-empty text values."
                )
        for field in ("approved_mappings", "pending_mappings"):
            mappings = configuration[field]
            if not isinstance(mappings, Mapping):
                raise InvalidCategoryDictionaryError(
                    f"{column!r}.{field} must be a mapping."
                )
            for source, destination in mappings.items():
                if not isinstance(source, str) or not source.strip():
                    raise InvalidCategoryDictionaryError(
                        f"{column!r}.{field} mapping source must be text."
                    )
                if not isinstance(destination, str) or not destination.strip():
                    raise InvalidCategoryDictionaryError(
                        f"{column!r}.{field} mapping destination must be text."
                    )
        overlap = (
            set(configuration["approved_mappings"]).intersection(
                configuration["pending_mappings"]
            )
        )
        if overlap:
            raise InvalidCategoryDictionaryError(
                f"{column!r} has source values in approved and pending mappings."
            )

        approved_mappings = configuration["approved_mappings"]
        approved_categories = set(configuration["approved_categories"])
        observed_categories = set(configuration["observed_categories"])
        for source, destination in approved_mappings.items():
            if source not in observed_categories:
                raise InvalidCategoryDictionaryError(
                    f"{column!r} approved mapping source is not observed."
                )
            if destination not in approved_categories:
                raise InvalidCategoryDictionaryError(
                    f"{column!r} approved mapping target is not approved."
                )
            if source == destination:
                raise InvalidCategoryDictionaryError(
                    f"{column!r} approved mapping cannot map a value to itself."
                )
            if destination in approved_mappings:
                raise InvalidCategoryDictionaryError(
                    f"{column!r} approved mapping contains a chain."
                )

        if column == SOURCE_WATER_COLUMN:
            if approved_mappings != APPROVED_WATER_MAPPINGS:
                raise InvalidCategoryDictionaryError(
                    "V1 only permits the approved Sumber Air mappings."
                )
            if configuration["pending_mappings"]:
                raise InvalidCategoryDictionaryError(
                    "Sumber Air has no approved pending mappings in V1."
                )
        elif column == FOOD_COLUMN:
            if approved_mappings != APPROVED_FOOD_MAPPINGS:
                raise InvalidCategoryDictionaryError(
                    "V1 only permits the approved food category mappings."
                )
            if configuration["pending_mappings"]:
                raise InvalidCategoryDictionaryError(
                    "Food categories have no pending mappings in V1."
                )
        elif column == IMMUNIZATION_COLUMN:
            if approved_mappings or configuration["pending_mappings"] != {
                "Ya": "Sudah",
                "Tidak": "Belum",
            }:
                raise InvalidCategoryDictionaryError(
                    "Immunization mappings must remain pending in V1."
                )
        elif column == TARGET_COLUMN:
            if approved_mappings or configuration["pending_mappings"]:
                raise InvalidCategoryDictionaryError(
                    "Target category mappings are not permitted in standardization."
                )
            step08_mapping = configuration.get("step08_target_mapping")
            if (
                not isinstance(step08_mapping, Mapping)
                or set(step08_mapping) != {"Diare", "Tidak Diare"}
                or type(step08_mapping.get("Diare")) is not int
                or step08_mapping.get("Diare") != 1
                or type(step08_mapping.get("Tidak Diare")) is not int
                or step08_mapping.get("Tidak Diare") != 0
            ):
                raise InvalidCategoryDictionaryError(
                    "Status Diare Step 08 target mapping is missing or invalid."
                )
        elif approved_mappings:
            raise InvalidCategoryDictionaryError(
                f"Approved mappings for {column!r} are not allowed in V1."
            )
        elif configuration["pending_mappings"]:
            raise InvalidCategoryDictionaryError(
                f"Pending mappings for {column!r} are not approved in V1."
            )
        if column != TARGET_COLUMN and "step08_target_mapping" in configuration:
            raise InvalidCategoryDictionaryError(
                f"Step 08 target mapping is not allowed for {column!r}."
            )

        validated[column] = dict(configuration)
    return validated


def _category_frequency(
    series: pd.Series,
    known_categories: set[str],
    catalogued: bool,
) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    unknown_count = 0
    uncatalogued_observation_count = 0
    missing_count = 0
    for value in series.tolist():
        if _is_missing(value):
            missing_count += 1
        elif not catalogued:
            uncatalogued_observation_count += 1
        elif isinstance(value, str) and value in known_categories:
            counts[value] += 1
        else:
            unknown_count += 1
    frequency = {
        category: int(count)
        for category, count in sorted(counts.items())
    }
    if unknown_count:
        frequency["__UNLISTED_CATEGORY__"] = unknown_count
    if uncatalogued_observation_count:
        frequency["__UNCATALOGUED__"] = uncatalogued_observation_count
    actual_distinct_count = int(series.nunique(dropna=True))
    return {
        "frequencies": frequency,
        "missing_count": missing_count,
        "unknown_category_count": unknown_count,
        "uncatalogued_observation_count": uncatalogued_observation_count,
        "actual_distinct_non_missing_category_count": actual_distinct_count,
        "reported_category_bucket_count": len(frequency),
        "distinct_category_count": actual_distinct_count,
    }


def standardize_categories(
    dataframe: pd.DataFrame,
    category_dictionary: Mapping[str, Any],
    location_reference: Any = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply only approved exact category mappings to a DataFrame copy."""
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if dataframe.empty or len(dataframe.columns) == 0:
        raise EmptyDataFrameError(
            "Standardization requires at least one observation and one column."
        )
    if any(not isinstance(column, str) for column in dataframe.columns):
        raise StandardizationStructureError(
            "DataFrame column names must be text."
        )
    duplicate_columns = [
        column
        for column, count in dataframe.columns.value_counts().items()
        if count > 1
    ]
    if duplicate_columns:
        raise StandardizationStructureError(
            "DataFrame contains duplicate column names."
        )
    missing_required = [
        column for column in REQUIRED_COLUMNS if column not in dataframe.columns
    ]
    if missing_required:
        raise StandardizationStructureError(
            f"DataFrame missing required columns: {missing_required!r}."
        )

    dictionary_config = _validate_dictionary(category_dictionary)
    location_status = _validate_location_reference(location_reference)

    standardized = dataframe.copy(deep=True)
    rows_before = int(len(dataframe))
    columns_before = int(len(dataframe.columns))
    missing_before = int(dataframe.isna().sum().sum())

    mapping_applications: dict[str, dict[str, int]] = {}
    mapping_rates: dict[str, dict[str, Any]] = {}
    actual_changed_positions: set[tuple[int, str]] = set()
    changes_per_column: dict[str, int] = {}

    for column, configuration in dictionary_config.items():
        approved_mappings = configuration["approved_mappings"]
        if not approved_mappings:
            continue
        if column not in standardized.columns:
            continue
        applications = {source: 0 for source in approved_mappings}
        for row_position in range(len(standardized)):
            value = standardized.iloc[row_position][column]
            if _is_missing(value) or not isinstance(value, str):
                continue
            if value in approved_mappings:
                applications[value] += 1
                standardized.iloc[
                    row_position,
                    standardized.columns.get_loc(column),
                ] = approved_mappings[value]
                actual_changed_positions.add((row_position, column))
        mapping_applications[column] = applications
        changes_per_column[column] = sum(applications.values())
        denominator = int(dataframe[column].map(lambda value: not _is_missing(value)).sum())
        application_count = int(sum(applications.values()))
        mapping_rates[column] = {
            "mapped_non_missing_count": application_count,
            "non_missing_denominator": denominator,
            "percentage": (
                application_count / denominator * 100
                if denominator
                else None
            ),
            "status": "computed" if denominator else "not computable",
        }

    for column in standardized.columns:
        for row_position in range(len(standardized)):
            before_value = dataframe.iloc[row_position][column]
            after_value = standardized.iloc[row_position][column]
            if isinstance(before_value, str) and isinstance(after_value, str):
                if before_value != after_value:
                    actual_changed_positions.add((row_position, column))
            elif not _values_equal(before_value, after_value):
                actual_changed_positions.add((row_position, column))

    actual_changed_cell_count = len(actual_changed_positions)

    pending_counts: dict[str, int] = {}
    pending_mapping_observation_count = 0
    unknown_category_counts: dict[str, int] = {}
    dictionary_coverage: dict[str, str] = {}
    before_frequencies: dict[str, dict[str, Any]] = {}
    after_frequencies: dict[str, dict[str, Any]] = {}
    for column, configuration in dictionary_config.items():
        if column not in standardized.columns:
            continue
        observed = set(configuration["observed_categories"])
        approved_categories = set(configuration["approved_categories"])
        catalogued = bool(observed or approved_categories)
        dictionary_coverage[column] = (
            "catalogued" if catalogued else "not_catalogued"
        )
        known = observed | approved_categories

        before_frequencies[column] = _category_frequency(
            dataframe[column],
            known,
            catalogued,
        )
        after_frequencies[column] = _category_frequency(
            standardized[column],
            known,
            catalogued,
        )
        unknown_category_counts[column] = int(
            after_frequencies[column]["unknown_category_count"]
        )
        pending_sources = configuration["pending_mappings"]
        pending_count = int(
            sum(
                1
                for value in dataframe[column].tolist()
                if not _is_missing(value) and value in pending_sources
            )
        )
        pending_counts[column] = pending_count
        pending_mapping_observation_count += pending_count

    missing_after = int(standardized.isna().sum().sum())
    rows_after = int(len(standardized))
    columns_after = int(len(standardized.columns))
    data_retention = rows_after / rows_before * 100 if rows_before else 0.0
    completeness_after = (
        (rows_after * columns_after - missing_after)
        / (rows_after * columns_after)
        * 100
        if rows_after * columns_after
        else 0.0
    )

    source_water_before = before_frequencies[SOURCE_WATER_COLUMN]
    source_water_after = after_frequencies[SOURCE_WATER_COLUMN]
    source_water_distinct_before = source_water_before["distinct_category_count"]
    source_water_distinct_after = source_water_after["distinct_category_count"]
    category_reduction_rate = (
        (source_water_distinct_before - source_water_distinct_after)
        / source_water_distinct_before
        * 100
        if source_water_distinct_before
        else 0.0
    )

    unchanged_target = True
    for before_value, after_value in zip(
        dataframe[TARGET_COLUMN].tolist(),
        standardized[TARGET_COLUMN].tolist(),
    ):
        if not _values_equal(before_value, after_value):
            unchanged_target = False
            break

    unresolved_issues: list[dict[str, Any]] = []
    if pending_mapping_observation_count:
        unresolved_issues.append({
            "type": "pending_mapping_observations",
            "count": pending_mapping_observation_count,
            "status": "retained",
        })
    if unknown_category_counts:
        total_unknown = sum(unknown_category_counts.values())
        if total_unknown:
            unresolved_issues.append({
                "type": "unknown_categories",
                "count": total_unknown,
                "status": "retained",
            })

    audit = {
        "input_provenance": _dataframe_provenance(dataframe),
        "output_provenance": _dataframe_provenance(standardized),
        "rule_identifier": "dictionary_based_category_standardization",
        "rule_version": RULE_VERSION,
        "dictionary_version": category_dictionary["dictionary_version"],
        "rows_before": rows_before,
        "rows_after": rows_after,
        "columns_before": columns_before,
        "columns_after": columns_after,
        "missing_before": missing_before,
        "missing_after": missing_after,
        "approved_mapping_count": sum(
            len(configuration["approved_mappings"])
            for configuration in dictionary_config.values()
        ),
        "mapping_application_count": sum(
            sum(applications.values())
            for applications in mapping_applications.values()
        ),
        "mapping_applications": mapping_applications,
        "mapping_rates": mapping_rates,
        "actual_changed_cell_count": actual_changed_cell_count,
        "changes_per_column": changes_per_column,
        "before_category_frequencies": before_frequencies,
        "after_category_frequencies": after_frequencies,
        "before_distinct_category_count": source_water_distinct_before,
        "after_distinct_category_count": source_water_distinct_after,
        "category_reduction_rate": category_reduction_rate,
        "pending_mapping_counts": pending_counts,
        "pending_mapping_observation_count": pending_mapping_observation_count,
        "unknown_category_counts": unknown_category_counts,
        "dictionary_coverage_status": dictionary_coverage,
        "location_reference_status": location_status,
        "target_status_diare_unchanged": unchanged_target,
        "rows_removed": max(rows_before - rows_after, 0),
        "columns_removed": max(columns_before - columns_after, 0),
        "data_retention_percentage": data_retention,
        "completeness_after": completeness_after,
        "unresolved_issues": unresolved_issues,
        "standardization_execution_status": "success",
    }
    audit["validation_proof"] = _upstream_proof("standardization", audit)
    json.dumps(audit, allow_nan=False)
    return standardized, audit
