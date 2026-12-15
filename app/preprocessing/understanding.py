"""Read-only schema understanding for source DataFrames."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Mapping

import pandas as pd


_CANONICAL_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")
_SEMANTIC_GROUPS = {
    "identifier",
    "discrete_numeric",
    "measurement_numeric",
    "categorical",
    "composite_clinical",
    "temporal",
    "target",
}
_SUPPORTED_DESTINATION_DTYPES = {
    "string",
    "Int64",
    "Float64",
    "boolean",
    "datetime64[ns]",
}
_EXPECTED_DERIVED_COLUMNS = {
    "tanggal_lengkap",
    "tahun",
    "bulan",
    "presisi_waktu",
    "status_diare",
}
_ATTRIBUTE_FIELDS = {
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
_CATEGORY_FIELDS = {
    "observed_categories",
    "approved_categories",
    "approved_mappings",
    "pending_mappings",
    "verification_status",
    "pending_decisions",
}


class DataUnderstandingError(Exception):
    """Base exception for Data Understanding failures."""


class SchemaDefinitionError(DataUnderstandingError):
    """Raised when the preprocessing schema is incomplete or inconsistent."""


class InvalidSemanticTypeError(SchemaDefinitionError):
    """Raised when an attribute uses an unsupported semantic type."""


class CategoryDictionaryError(SchemaDefinitionError):
    """Raised when category configuration is incomplete or inconsistent."""


class MissingColumnError(DataUnderstandingError):
    """Raised when the DataFrame lacks a required original column."""


class UnexpectedColumnError(DataUnderstandingError):
    """Raised when the DataFrame has a column outside the schema."""


class DuplicateColumnError(DataUnderstandingError):
    """Raised when original or canonical column names are duplicated."""


def _require_text(value: Any, field: str, original_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SchemaDefinitionError(
            f"Attribute {original_name!r} has invalid {field}."
        )
    return value


def _require_text_list(value: Any, field: str, original_name: str) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) for item in value
    ):
        raise SchemaDefinitionError(
            f"Attribute {original_name!r} must define {field} as a text list."
        )
    if len(value) != len(set(value)):
        raise SchemaDefinitionError(
            f"Attribute {original_name!r} has duplicate values in {field}."
        )
    return value


def _validate_schema(
    schema: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    schema_version = schema.get("schema_version")
    if not isinstance(schema_version, str) or not schema_version.strip():
        raise SchemaDefinitionError("Schema version must be available.")
    attributes_value = schema.get("attributes")
    required_columns_value = schema.get("required_original_columns")
    groups_value = schema.get("attribute_groups")
    derived_value = schema.get("reserved_derived_columns")

    if not isinstance(attributes_value, list) or not attributes_value:
        raise SchemaDefinitionError("Schema must define a non-empty attributes list.")
    if not isinstance(required_columns_value, list) or not required_columns_value:
        raise SchemaDefinitionError(
            "Schema must define required_original_columns as a non-empty list."
        )
    if any(not isinstance(name, str) or not name for name in required_columns_value):
        raise SchemaDefinitionError(
            "required_original_columns must contain non-empty text names."
        )
    if len(required_columns_value) != len(set(required_columns_value)):
        raise DuplicateColumnError(
            "Schema required_original_columns contains duplicate original names."
        )
    if not isinstance(groups_value, list) or not groups_value:
        raise SchemaDefinitionError(
            "Schema must define attribute_groups as a non-empty list."
        )
    if any(not isinstance(group, str) or not group for group in groups_value):
        raise SchemaDefinitionError(
            "attribute_groups must contain non-empty text names."
        )
    if len(groups_value) != len(set(groups_value)):
        raise SchemaDefinitionError("attribute_groups contains duplicate groups.")
    if set(groups_value) != _SEMANTIC_GROUPS:
        raise SchemaDefinitionError(
            "attribute_groups must define the supported semantic groups exactly."
        )
    if not isinstance(derived_value, list) or any(
        not isinstance(name, str) or not name for name in derived_value
    ):
        raise SchemaDefinitionError(
            "reserved_derived_columns must be a list of non-empty text names."
        )
    if len(derived_value) != len(set(derived_value)):
        raise DuplicateColumnError(
            "reserved_derived_columns contains duplicate names."
        )
    if set(derived_value) != _EXPECTED_DERIVED_COLUMNS:
        raise SchemaDefinitionError(
            "reserved_derived_columns must contain exactly all five derived columns."
        )

    supported_destination_dtypes = schema.get("supported_destination_dtypes")
    if not isinstance(supported_destination_dtypes, list):
        raise SchemaDefinitionError(
            "supported_destination_dtypes must be a non-empty text list."
        )
    if (
        not supported_destination_dtypes
        or any(not isinstance(dtype, str) for dtype in supported_destination_dtypes)
        or set(supported_destination_dtypes) != _SUPPORTED_DESTINATION_DTYPES
    ):
        raise SchemaDefinitionError(
            "supported_destination_dtypes contains invalid or unsupported dtypes."
        )

    attributes: list[dict[str, Any]] = []
    originals: list[str] = []
    canonicals: list[str] = []
    valid_groups = set(groups_value)
    for index, value in enumerate(attributes_value):
        if not isinstance(value, Mapping):
            raise SchemaDefinitionError(
                f"Schema attribute at position {index + 1} must be a mapping."
            )
        missing_fields = _ATTRIBUTE_FIELDS.difference(value)
        if missing_fields:
            original = value.get("original_name", f"position {index + 1}")
            raise SchemaDefinitionError(
                f"Attribute {original!r} is missing definitions: "
                f"{sorted(missing_fields)!r}."
            )

        original_name = _require_text(
            value["original_name"],
            "original_name",
            f"position {index + 1}",
        )
        canonical_name = _require_text(
            value["canonical_name"],
            "canonical_name",
            original_name,
        )
        if not _CANONICAL_NAME.fullmatch(canonical_name):
            raise SchemaDefinitionError(
                f"Attribute {original_name!r} has a non-snake-case canonical name."
            )
        if (
            not isinstance(value["semantic_type"], str)
            or value["semantic_type"] not in valid_groups
        ):
            raise InvalidSemanticTypeError(
                f"Attribute {original_name!r} uses unsupported semantic type "
                f"{value['semantic_type']!r}."
            )
        _require_text(value["description"], "description", original_name)
        _require_text(
            value["expected_destination_dtype"],
            "expected_destination_dtype",
            original_name,
        )
        if value["expected_destination_dtype"] not in supported_destination_dtypes:
            raise SchemaDefinitionError(
                f"Attribute {original_name!r} uses unsupported destination dtype "
                f"{value['expected_destination_dtype']!r}."
            )
        destination_rule = value.get("destination_dtype_rule")
        if destination_rule is not None:
            if not isinstance(destination_rule, Mapping):
                raise SchemaDefinitionError(
                    f"Attribute {original_name!r} has invalid destination_dtype_rule."
                )
            if (
                destination_rule.get("kind") != "conditional"
                or destination_rule.get("integer_condition") != "all_valid_values_are_integral"
                or destination_rule.get("fractional_fallback") != "pending_schema_decision"
                or destination_rule.get("rounding") is not False
            ):
                raise SchemaDefinitionError(
                    f"Attribute {original_name!r} has an invalid conditional dtype rule."
                )
        if original_name == "RR":
            if (
                value["expected_destination_dtype"] != "Float64"
                or destination_rule is None
            ):
                raise SchemaDefinitionError(
                    "RR must use Float64 with an explicit conditional dtype rule "
                    "and no automatic rounding."
                )
        if value["unit"] is not None and not isinstance(value["unit"], str):
            raise SchemaDefinitionError(
                f"Attribute {original_name!r} has invalid unit metadata."
            )
        if (
            not isinstance(value["nullable_policy"], str)
            or value["nullable_policy"] not in {"nullable", "not_nullable"}
        ):
            raise SchemaDefinitionError(
                f"Attribute {original_name!r} has invalid nullable_policy."
            )
        if not isinstance(value["required_field"], bool):
            raise SchemaDefinitionError(
                f"Attribute {original_name!r} has invalid required_field status."
            )
        _require_text_list(value["allowed_values"], "allowed_values", original_name)
        _require_text_list(value["domain_rules"], "domain_rules", original_name)
        _require_text(
            value["verification_status"],
            "verification_status",
            original_name,
        )
        _require_text_list(
            value["pending_decisions"],
            "pending_decisions",
            original_name,
        )

        attributes.append(dict(value))
        originals.append(original_name)
        canonicals.append(canonical_name)

    duplicate_originals = [
        name for name, count in Counter(originals).items() if count > 1
    ]
    if duplicate_originals:
        raise DuplicateColumnError(
            f"Schema contains duplicate original columns: {duplicate_originals!r}."
        )
    duplicate_canonicals = [
        name for name, count in Counter(canonicals).items() if count > 1
    ]
    if duplicate_canonicals:
        raise DuplicateColumnError(
            f"Schema contains duplicate canonical columns: {duplicate_canonicals!r}."
        )
    if originals != required_columns_value:
        missing_definitions = [
            name for name in required_columns_value if name not in originals
        ]
        extra_definitions = [name for name in originals if name not in required_columns_value]
        raise SchemaDefinitionError(
            "Attribute definitions do not match required_original_columns; "
            f"missing={missing_definitions!r}, extra={extra_definitions!r}."
        )

    derived_collisions = sorted(set(canonicals).intersection(derived_value))
    if derived_collisions:
        raise SchemaDefinitionError(
            f"Canonical names collide with reserved derived columns: "
            f"{derived_collisions!r}."
        )
    return attributes, list(groups_value), list(derived_value)


def _validate_category_dictionary(
    category_dictionary: Mapping[str, Any],
    attributes: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    dictionary_version = category_dictionary.get("dictionary_version")
    if not isinstance(dictionary_version, str) or not dictionary_version.strip():
        raise CategoryDictionaryError(
            "Category dictionary version must be available."
        )
    columns_value = category_dictionary.get("columns")
    if not isinstance(columns_value, Mapping):
        raise CategoryDictionaryError(
            "Category dictionary must define a columns mapping."
        )
    if any(not isinstance(name, str) for name in columns_value):
        raise CategoryDictionaryError(
            "Category dictionary column names must be text."
        )

    category_attributes = {
        attribute["original_name"]
        for attribute in attributes
        if attribute["semantic_type"] in {"categorical", "target"}
    }
    configured_names = set(columns_value)
    missing_names = sorted(category_attributes.difference(configured_names))
    extra_names = sorted(configured_names.difference(category_attributes))
    if missing_names or extra_names:
        raise CategoryDictionaryError(
            "Category dictionary columns do not match categorical/target schema; "
            f"missing={missing_names!r}, extra={extra_names!r}."
        )

    validated: dict[str, dict[str, Any]] = {}
    for original_name in sorted(category_attributes):
        value = columns_value[original_name]
        if not isinstance(value, Mapping):
            raise CategoryDictionaryError(
                f"Category configuration for {original_name!r} must be a mapping."
            )
        missing_fields = _CATEGORY_FIELDS.difference(value)
        if missing_fields:
            raise CategoryDictionaryError(
                f"Category configuration for {original_name!r} is missing "
                f"{sorted(missing_fields)!r}."
            )
        for field in ("observed_categories", "approved_categories", "pending_decisions"):
            items = value[field]
            if not isinstance(items, list) or any(
                not isinstance(item, str) or not item.strip()
                for item in items
            ):
                raise CategoryDictionaryError(
                    f"{original_name!r} must define {field} as non-empty text values."
                )
            if len(items) != len(set(items)):
                raise CategoryDictionaryError(
                    f"{original_name!r} has duplicate values in {field}."
                )
        for field in ("approved_mappings", "pending_mappings"):
            mappings = value[field]
            if not isinstance(mappings, Mapping) or any(
                not isinstance(source, str)
                or not isinstance(target, (str, int))
                or isinstance(target, bool)
                for source, target in mappings.items()
            ):
                raise CategoryDictionaryError(
                    f"{original_name!r} must define {field} as a mapping."
                )
        overlap = set(value["approved_mappings"]).intersection(
            value["pending_mappings"]
        )
        if overlap:
            raise CategoryDictionaryError(
                f"{original_name!r} has mappings both approved and pending: "
                f"{sorted(overlap)!r}."
            )
        _require_text(value["verification_status"], "verification_status", original_name)

        attribute = next(
            item for item in attributes if item["original_name"] == original_name
        )
        observed = set(value["observed_categories"])
        allowed = set(attribute["allowed_values"])
        if allowed and observed and allowed != observed:
            raise CategoryDictionaryError(
                f"{original_name!r} has allowed_values inconsistent with "
                "observed_categories."
            )
        approved_categories = set(value["approved_categories"])
        for source, target in value["approved_mappings"].items():
            if not isinstance(target, str) or not target.strip():
                raise CategoryDictionaryError(
                    f"{original_name!r} approved mapping targets must be canonical text labels."
                )
            if target not in approved_categories:
                raise CategoryDictionaryError(
                    f"{original_name!r} has approved mapping target outside "
                    "approved_categories."
                )
            if source not in observed and source not in approved_categories:
                raise CategoryDictionaryError(
                    f"{original_name!r} approved mapping source is not an observed category."
                )

        if bool(allowed) != bool(observed):
            raise CategoryDictionaryError(
                f"{original_name!r} allowed_values and observed_categories "
                "must be both catalogued or both empty."
            )
        if allowed and observed and allowed != observed:
            raise CategoryDictionaryError(
                f"{original_name!r} has allowed_values inconsistent with "
                "observed_categories."
            )

        if attribute["semantic_type"] == "target":
            step08_mapping = value.get("step08_target_mapping")
            if not isinstance(step08_mapping, Mapping):
                raise CategoryDictionaryError(
                    f"{original_name!r} target mapping must be defined explicitly "
                    "for Step 08."
                )
            if value["approved_mappings"]:
                raise CategoryDictionaryError(
                    f"{original_name!r} target category mapping must be reserved "
                    "for Step 08 Data Transformation, not approved category mapping."
                )
            if (
                set(step08_mapping) != {"Diare", "Tidak Diare"}
                or type(step08_mapping.get("Diare")) is not int
                or step08_mapping.get("Diare") != 1
                or type(step08_mapping.get("Tidak Diare")) is not int
                or step08_mapping.get("Tidak Diare") != 0
            ):
                raise CategoryDictionaryError(
                    f"{original_name!r} step08_target_mapping must map "
                    "Diare=1 and Tidak Diare=0 using integers."
                )
            if allowed != observed or allowed != {"Diare", "Tidak Diare"}:
                raise CategoryDictionaryError(
                    f"{original_name!r} target allowed_values and observed_categories "
                    "must both contain Diare and Tidak Diare."
                )
        elif "step08_target_mapping" in value:
            raise CategoryDictionaryError(
                f"{original_name!r} target mapping is only permitted for target attributes."
            )
        validated[original_name] = dict(value)
    return validated


def classify_columns(
    dataframe: pd.DataFrame,
    schema: Mapping[str, Any],
    category_dictionary: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Classify source columns without changing data or returning row values.

    Returns:
        A schema report containing aggregate group counts and attribute metadata,
        and an exact original-to-canonical column-name mapping.

    Raises:
        TypeError: An input is not a DataFrame or mapping.
        SchemaDefinitionError: The schema is incomplete or inconsistent.
        CategoryDictionaryError: Category configuration is incomplete.
        MissingColumnError: A schema-required source column is absent.
        UnexpectedColumnError: The DataFrame has a column outside the schema.
        DuplicateColumnError: Source or schema column names are duplicated.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame.")
    if not isinstance(schema, Mapping):
        raise TypeError("schema must be a mapping.")
    if not isinstance(category_dictionary, Mapping):
        raise TypeError("category_dictionary must be a mapping.")

    attributes, groups, derived_columns = _validate_schema(schema)
    category_config = _validate_category_dictionary(
        category_dictionary,
        attributes,
    )

    source_columns = list(dataframe.columns)
    if any(not isinstance(name, str) for name in source_columns):
        raise UnexpectedColumnError("DataFrame column names must be text.")
    duplicate_sources = [
        name for name, count in Counter(source_columns).items() if count > 1
    ]
    if duplicate_sources:
        raise DuplicateColumnError(
            f"DataFrame contains duplicate original columns: {duplicate_sources!r}."
        )

    required_columns = [attribute["original_name"] for attribute in attributes]
    missing_columns = [
        name for name in required_columns if name not in source_columns
    ]
    if missing_columns:
        raise MissingColumnError(
            f"DataFrame is missing required original columns: {missing_columns!r}."
        )
    unexpected_columns = [
        name for name in source_columns if name not in required_columns
    ]
    if unexpected_columns:
        raise UnexpectedColumnError(
            f"DataFrame contains unexpected columns: {unexpected_columns!r}."
        )

    group_counts = {
        group: sum(attribute["semantic_type"] == group for attribute in attributes)
        for group in groups
    }
    total_attributes = len(attributes)
    if sum(group_counts.values()) != total_attributes:
        raise SchemaDefinitionError(
            "Semantic group counts do not equal the total attribute count."
        )
    group_percentages = {
        group: round(count / total_attributes * 100, 2)
        for group, count in group_counts.items()
    }

    report_attributes: list[dict[str, Any]] = []
    column_mapping: dict[str, str] = {}
    for attribute in attributes:
        original_name = attribute["original_name"]
        column_mapping[original_name] = attribute["canonical_name"]
        category = category_config.get(original_name)
        report_attribute: dict[str, Any] = {
            "original_name": original_name,
            "canonical_name": attribute["canonical_name"],
            "description": attribute["description"],
            "source_dtype": str(dataframe[original_name].dtype),
            "semantic_type": attribute["semantic_type"],
            "expected_destination_dtype": attribute["expected_destination_dtype"],
            "unit": attribute["unit"],
            "nullable_policy": attribute["nullable_policy"],
            "required_field": attribute["required_field"],
            "allowed_values": list(attribute["allowed_values"]),
            "domain_rules": list(attribute["domain_rules"]),
            "verification_status": attribute["verification_status"],
            "pending_rules": list(attribute["pending_decisions"]),
        }
        if "destination_dtype_rule" in attribute:
            report_attribute["destination_dtype_rule"] = dict(
                attribute["destination_dtype_rule"]
            )
        if category is not None:
            report_attribute["observed_categories"] = list(
                category["observed_categories"]
            )
            report_attribute["approved_categories"] = list(
                category["approved_categories"]
            )
            report_attribute["approved_mappings"] = dict(
                category["approved_mappings"]
            )
            report_attribute["pending_mappings"] = dict(
                category["pending_mappings"]
            )
            report_attribute["pending_rules"].extend(
                category["pending_decisions"]
            )
        report_attributes.append(report_attribute)

    schema_report = {
        "schema_version": schema.get("schema_version"),
        "category_dictionary_version": category_dictionary.get(
            "dictionary_version"
        ),
        "total_attributes": total_attributes,
        "attribute_group_counts": group_counts,
        "attribute_group_percentages": group_percentages,
        "reserved_derived_columns": derived_columns,
        "attributes": report_attributes,
    }
    return schema_report, column_mapping
