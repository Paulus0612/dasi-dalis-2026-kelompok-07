"""Synthetic unit tests for Phase 3.2 Data Understanding."""

from __future__ import annotations

import copy
import unittest
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from app.preprocessing.understanding import (
    CategoryDictionaryError,
    DuplicateColumnError,
    InvalidSemanticTypeError,
    MissingColumnError,
    SchemaDefinitionError,
    UnexpectedColumnError,
    classify_columns,
)

PACKAGE_PATH = Path(__file__).resolve().parents[1]


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as yaml_file:
        value = yaml.safe_load(yaml_file)
    if not isinstance(value, dict):
        raise AssertionError(f"{path.name} must contain a mapping.")
    return value


SCHEMA = _read_yaml(PACKAGE_PATH / "schema.yaml")
CATEGORY_DICTIONARY = _read_yaml(PACKAGE_PATH / "category_dictionary.yaml")
EXPECTED_COLUMNS: list[str] = SCHEMA["required_original_columns"]


def _synthetic_dataframe() -> pd.DataFrame:
    dataframe = pd.DataFrame(
        {
            column: pd.Series([None, None], dtype=object)
            for column in EXPECTED_COLUMNS
        }
    )
    dataframe["ID BALITA"] = pd.Series(["TEST-ID-001", "TEST-ID-002"], dtype=object)
    dataframe["Umur (bulan)"] = pd.Series([12, 36], dtype=object)
    dataframe["Sumber Air"] = pd.Series(["Sumur", "Air sumur terlindungi"], dtype=object)
    dataframe["Imunisasi Rotavirus"] = pd.Series(["Ya", "Sudah"], dtype=object)
    return dataframe


class ClassifyColumnsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = _synthetic_dataframe()
        self.schema = copy.deepcopy(SCHEMA)
        self.category_dictionary = copy.deepcopy(CATEGORY_DICTIONARY)

    def _classify(self) -> tuple[dict[str, Any], dict[str, str]]:
        return classify_columns(
            self.dataframe,
            self.schema,
            self.category_dictionary,
        )

    def test_complete_schema_defines_all_21_original_columns(self) -> None:
        report, mapping = self._classify()

        self.assertEqual(report["total_attributes"], 21)
        self.assertEqual(len(mapping), 21)
        self.assertEqual(len(set(mapping)), 21)
        self.assertEqual(len(set(mapping.values())), 21)

    def test_attribute_groups_match_the_schema_contract(self) -> None:
        report, _ = self._classify()

        self.assertEqual(
            report["attribute_group_counts"],
            {
                "identifier": 1,
                "discrete_numeric": 3,
                "measurement_numeric": 5,
                "categorical": 9,
                "composite_clinical": 1,
                "temporal": 1,
                "target": 1,
            },
        )

    def test_group_counts_sum_to_total_attributes(self) -> None:
        report, _ = self._classify()

        self.assertEqual(
            sum(report["attribute_group_counts"].values()),
            report["total_attributes"],
        )

    def test_group_percentages_are_calculated_from_current_schema(self) -> None:
        report, _ = self._classify()

        for group, count in report["attribute_group_counts"].items():
            self.assertAlmostEqual(
                report["attribute_group_percentages"][group],
                round(count / report["total_attributes"] * 100, 2),
            )
        self.assertAlmostEqual(
            sum(report["attribute_group_percentages"].values()),
            100.0,
        )

    def test_missing_schema_definition_is_rejected(self) -> None:
        self.schema["attributes"].pop()

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_unexpected_dataframe_column_is_rejected(self) -> None:
        self.dataframe["unexpected_column"] = "synthetic"

        with self.assertRaises(UnexpectedColumnError):
            self._classify()

    def test_missing_dataframe_column_is_rejected(self) -> None:
        self.dataframe = self.dataframe.drop(columns=["Suhu"])

        with self.assertRaises(MissingColumnError):
            self._classify()

    def test_duplicate_dataframe_original_column_is_rejected(self) -> None:
        self.dataframe = pd.concat(
            [self.dataframe, self.dataframe[["Kabupaten"]]],
            axis=1,
        )

        with self.assertRaises(DuplicateColumnError):
            self._classify()

    def test_duplicate_schema_original_column_is_rejected(self) -> None:
        self.schema["attributes"][1]["original_name"] = "ID BALITA"

        with self.assertRaises(DuplicateColumnError):
            self._classify()

    def test_duplicate_canonical_name_is_rejected(self) -> None:
        self.schema["attributes"][1]["canonical_name"] = "id_balita"

        with self.assertRaises(DuplicateColumnError):
            self._classify()

    def test_invalid_semantic_type_is_rejected(self) -> None:
        self.schema["attributes"][0]["semantic_type"] = "unknown_type"

        with self.assertRaises(InvalidSemanticTypeError):
            self._classify()

    def test_actual_storage_dtype_is_separate_from_semantic_type(self) -> None:
        report, _ = self._classify()
        age_attribute = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Umur (bulan)"
        )

        self.assertEqual(age_attribute["source_dtype"], "object")
        self.assertEqual(age_attribute["semantic_type"], "discrete_numeric")
        self.assertEqual(age_attribute["expected_destination_dtype"], "Int64")
        self.assertEqual(self.dataframe["Umur (bulan)"].dtype, object)

    def test_pending_clinical_rules_remain_pending(self) -> None:
        report, _ = self._classify()
        age_attribute = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Umur (bulan)"
        )
        target_attribute = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Status Diare"
        )

        self.assertTrue(any("60 bulan" in rule for rule in age_attribute["pending_rules"]))
        self.assertTrue(
            any("diare akut" in rule for rule in target_attribute["pending_rules"])
        )

    def test_pending_immunization_mapping_is_reported_but_not_applied(self) -> None:
        original = self.dataframe.copy(deep=True)
        report, _ = self._classify()
        immunization = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Imunisasi Rotavirus"
        )

        self.assertEqual(immunization["approved_mappings"], {})
        self.assertEqual(
            immunization["pending_mappings"],
            {"Ya": "Sudah", "Tidak": "Belum"},
        )
        self.assertEqual(self.dataframe.loc[0, "Imunisasi Rotavirus"], "Ya")
        pd.testing.assert_frame_equal(self.dataframe, original)

    def test_canonical_mapping_matches_data_dictionary_names(self) -> None:
        _, mapping = self._classify()

        self.assertEqual(
            mapping,
            {
                "ID BALITA": "id_balita",
                "Umur (bulan)": "umur_bulan",
                "Jenis Kelamin": "jenis_kelamin",
                "Kabupaten": "kabupaten",
                "Kecamatan": "kecamatan",
                "BB (kg)": "bb_kg",
                "TB (cm)": "tb_cm",
                "Jenis makanan dalam 24 jam terakhir": "jenis_makanan_24_jam_terakhir",
                "Frekuensi makan dalam 24 jam terakhir": "frekuensi_makan_24_jam_terakhir",
                "Sumber Air": "sumber_air",
                "Pengelolaan Air (Dimasak)": "pengelolaan_air_dimasak",
                "Cuci tangan": "cuci_tangan",
                "Imunisasi Rotavirus": "imunisasi_rotavirus",
                "Frekuensi BAB 24 jam": "frekuensi_bab_24_jam",
                "Bentuk feses": "bentuk_feses",
                "Tgl Diagnosa": "tgl_diagnosa",
                "TD": "td",
                "RR": "rr",
                "Suhu": "suhu",
                "SpO2": "spo2",
                "Status Diare": "status_diare_label",
            },
        )

    def test_no_canonical_name_collides_with_a_derived_column(self) -> None:
        self.schema["attributes"][0]["canonical_name"] = "tahun"

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_approved_water_mappings_merge_well_category_variants(self) -> None:
        report, _ = self._classify()
        water = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Sumber Air"
        )

        self.assertEqual(
            water["approved_mappings"],
            {
                "Sumur": "Air Sumur",
                "Air sumur": "Air Sumur",
                "Air sumur terlindungi": "Air Sumur",
                "Air Sumur terlindungi": "Air Sumur",
                "PDAM": "Air PDAM",
            },
        )
        self.assertIn("Air sumur terlindungi", water["observed_categories"])

    def test_dataframe_is_unchanged_after_classification(self) -> None:
        original = self.dataframe.copy(deep=True)

        self._classify()

        pd.testing.assert_frame_equal(self.dataframe, original)

    def test_schema_report_does_not_contain_individual_values(self) -> None:
        marker = "SYNTHETIC-ROW-MARKER"
        self.dataframe.loc[0, "ID BALITA"] = marker
        report, mapping = self._classify()

        self.assertNotIn(marker, repr(report))
        self.assertNotIn(marker, repr(mapping))

    def test_conflicting_approved_and_pending_mappings_are_rejected(self) -> None:
        source_air = self.category_dictionary["columns"]["Sumber Air"]
        source_air["pending_mappings"]["Sumur"] = "Other"

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_blank_observed_category_is_rejected(self) -> None:
        self.category_dictionary["columns"]["Sumber Air"]["observed_categories"][0] = " "
        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_blank_approved_category_is_rejected(self) -> None:
        self.category_dictionary["columns"]["Sumber Air"]["approved_categories"][0] = ""
        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_schema_and_dictionary_versions_are_required(self) -> None:
        self.schema.pop("schema_version")
        with self.assertRaises(SchemaDefinitionError):
            self._classify()

        self.schema = copy.deepcopy(SCHEMA)
        self.category_dictionary.pop("dictionary_version")
        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_supported_destination_dtype_is_validated(self) -> None:
        self.schema["attributes"][0]["expected_destination_dtype"] = "object"

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_rr_uses_machine_readable_conditional_dtype_rule(self) -> None:
        report, _ = self._classify()
        rr = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "RR"
        )

        self.assertEqual(rr["expected_destination_dtype"], "Float64")
        self.assertEqual(rr["destination_dtype_rule"]["kind"], "conditional")
        self.assertEqual(
            rr["destination_dtype_rule"]["integer_condition"],
            "all_valid_values_are_integral",
        )
        self.assertFalse(rr["destination_dtype_rule"]["rounding"])

    def test_rr_rejects_invalid_fractional_fallback(self) -> None:
        rr = next(
            attribute
            for attribute in self.schema["attributes"]
            if attribute["original_name"] == "RR"
        )
        rr["destination_dtype_rule"]["fractional_fallback"] = "round_to_integer"

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_rr_rejects_automatic_rounding_enabled(self) -> None:
        rr = next(
            attribute
            for attribute in self.schema["attributes"]
            if attribute["original_name"] == "RR"
        )
        rr["destination_dtype_rule"]["rounding"] = True

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_exact_reserved_derived_columns_are_required(self) -> None:
        self.schema["reserved_derived_columns"].pop()

        with self.assertRaises(SchemaDefinitionError):
            self._classify()

    def test_allowed_values_match_observed_categories(self) -> None:
        gender = next(
            attribute
            for attribute in self.schema["attributes"]
            if attribute["original_name"] == "Jenis Kelamin"
        )
        gender["allowed_values"] = ["Unknown"]

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_approved_mapping_must_target_approved_category(self) -> None:
        source_air = self.category_dictionary["columns"]["Sumber Air"]
        source_air["approved_mappings"]["Sumur"] = "Unknown canonical category"

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_status_target_mapping_is_only_step08_mapping(self) -> None:
        status = self.category_dictionary["columns"]["Status Diare"]

        self.assertEqual(status["approved_mappings"], {})
        self.assertEqual(
            status["step08_target_mapping"],
            {"Diare": 1, "Tidak Diare": 0},
        )
        report, _ = self._classify()
        status_attribute = next(
            attribute
            for attribute in report["attributes"]
            if attribute["original_name"] == "Status Diare"
        )
        self.assertEqual(status_attribute["approved_mappings"], {})

    def test_target_mapping_must_be_exact_and_integer(self) -> None:
        status = self.category_dictionary["columns"]["Status Diare"]
        status["step08_target_mapping"]["Diare"] = True

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_target_mapping_rejects_float_values(self) -> None:
        status = self.category_dictionary["columns"]["Status Diare"]
        status["step08_target_mapping"] = {"Diare": 1.0, "Tidak Diare": 0.0}

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_target_mapping_rejects_reverse_mapping(self) -> None:
        status = self.category_dictionary["columns"]["Status Diare"]
        status["step08_target_mapping"] = {"Diare": 0, "Tidak Diare": 1}

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_target_mapping_rejects_missing_label(self) -> None:
        status = self.category_dictionary["columns"]["Status Diare"]
        status["step08_target_mapping"] = {"Diare": 1}

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_target_mapping_is_rejected_on_non_target_attribute(self) -> None:
        gender = self.category_dictionary["columns"]["Jenis Kelamin"]
        gender["step08_target_mapping"] = {"Laki-laki": 1, "Perempuan": 0}

        with self.assertRaises(CategoryDictionaryError):
            self._classify()

    def test_description_is_included_in_schema_report(self) -> None:
        report, _ = self._classify()

        self.assertTrue(
            all(
                isinstance(attribute["description"], str)
                and attribute["description"]
                for attribute in report["attributes"]
            )
        )


if __name__ == "__main__":
    unittest.main()
