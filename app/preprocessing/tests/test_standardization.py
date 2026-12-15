"""Synthetic unit tests for Phase 3.6 Data Standardization."""

from __future__ import annotations

import copy
import json
import unittest

import pandas as pd
import yaml
from pathlib import Path

from app.preprocessing.standardization import (
    EmptyDataFrameError,
    InvalidCategoryDictionaryError,
    StandardizationStructureError,
    standardize_categories,
)

PACKAGE_PATH = Path(__file__).resolve().parents[1]
with (PACKAGE_PATH / "category_dictionary.yaml").open("r", encoding="utf-8") as file:
    DICTIONARY = yaml.safe_load(file)

COLUMNS = [
    "ID BALITA", "Umur (bulan)", "Jenis Kelamin", "Kabupaten", "Kecamatan",
    "BB (kg)", "TB (cm)", "Jenis makanan dalam 24 jam terakhir",
    "Frekuensi makan dalam 24 jam terakhir", "Sumber Air",
    "Pengelolaan Air (Dimasak)", "Cuci tangan", "Imunisasi Rotavirus",
    "Frekuensi BAB 24 jam", "Bentuk feses", "Tgl Diagnosa", "TD", "RR",
    "Suhu", "SpO2", "Status Diare",
]


def _frame() -> pd.DataFrame:
    row = [
        "000123", 12, "Laki-laki", "Toba", "A", 9.0, 76.0, "ASI", 4,
        "Sumur", "Ya", "Ya", "Ya", 3, "Cair", "Juli", None, 24, 37.0,
        98, "Diare",
    ]
    return pd.DataFrame([row], columns=COLUMNS)


class StandardizeCategoriesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = _frame()
        self.dictionary = copy.deepcopy(DICTIONARY)

    def test_valid_standardization_input(self) -> None:
        standardized, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        self.assertEqual(len(standardized), 1)
        self.assertEqual(audit["standardization_execution_status"], "success")

    def test_empty_dataframe(self) -> None:
        with self.assertRaises(EmptyDataFrameError):
            standardize_categories(
                pd.DataFrame(columns=COLUMNS),
                self.dictionary,
            )

    def test_duplicate_column_names(self) -> None:
        dataframe = pd.DataFrame(
            [["000123", "Sumur", "Diare"]],
            columns=["ID BALITA", "Sumber Air", "Sumber Air"],
        )
        with self.assertRaises(StandardizationStructureError):
            standardize_categories(dataframe, self.dictionary)

    def test_missing_required_columns(self) -> None:
        with self.assertRaises(StandardizationStructureError):
            standardize_categories(
                self.dataframe.drop(columns=["Sumber Air"]),
                self.dictionary,
            )

    def test_invalid_dictionary_version(self) -> None:
        self.dictionary.pop("dictionary_version")
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_invalid_mapping_destination(self) -> None:
        water = self.dictionary["columns"]["Sumber Air"]
        water["approved_mappings"]["Sumur"] = 123
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_approved_and_pending_conflict(self) -> None:
        water = self.dictionary["columns"]["Sumber Air"]
        water["pending_mappings"]["Sumur"] = "Air sumur"
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_mapping_chain_rejected(self) -> None:
        water = self.dictionary["columns"]["Sumber Air"]
        water["approved_mappings"]["Sumur"] = "PDAM"
        water["approved_mappings"]["PDAM"] = "Air PDAM"
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_exact_sumur_mapping(self) -> None:
        standardized, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Sumber Air"], "Air Sumur")
        self.assertEqual(
            audit["mapping_applications"]["Sumber Air"]["Sumur"],
            1,
        )

    def test_air_sumur_alias_mapping(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = "Air sumur"
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Sumber Air"], "Air Sumur")
        self.assertEqual(
            audit["mapping_applications"]["Sumber Air"]["Air sumur"],
            1,
        )

    def test_air_sumur_terlindungi_mapping(self) -> None:
        for source in ("Air sumur terlindungi", "Air Sumur terlindungi"):
            dataframe = self.dataframe.copy()
            dataframe.loc[0, "Sumber Air"] = source
            standardized, audit = standardize_categories(
                dataframe,
                self.dictionary,
            )
            self.assertEqual(
                standardized.loc[0, "Sumber Air"],
                "Air Sumur",
            )
            self.assertEqual(
                audit["mapping_applications"]["Sumber Air"][source],
                1,
            )

    def test_food_category_mappings(self) -> None:
        mappings = {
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
        for source, expected in mappings.items():
            dataframe = self.dataframe.copy()
            dataframe.loc[0, "Jenis makanan dalam 24 jam terakhir"] = source
            standardized, _ = standardize_categories(dataframe, self.dictionary)
            self.assertEqual(
                standardized.loc[0, "Jenis makanan dalam 24 jam terakhir"],
                expected,
            )

    def test_exact_pdam_mapping(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = "PDAM"
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Sumber Air"], "Air PDAM")
        self.assertEqual(
            audit["mapping_applications"]["Sumber Air"]["PDAM"],
            1,
        )

    def test_existing_canonical_categories_unchanged(self) -> None:
        for category in (
            "Air kemasan",
            "Air Sumur",
            "Air PDAM",
            "Sumber air lainnya",
        ):
            dataframe = self.dataframe.copy()
            dataframe.loc[0, "Sumber Air"] = category
            standardized, _ = standardize_categories(
                dataframe,
                self.dictionary,
            )
            self.assertEqual(standardized.loc[0, "Sumber Air"], category)

    def test_substring_is_not_replaced(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = "Sumur bor"
        standardized, _ = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Sumber Air"], "Sumur bor")

    def test_unknown_category_retained(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = "Unknown source"
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(
            standardized.loc[0, "Sumber Air"],
            "Unknown source",
        )
        self.assertGreater(
            audit["unknown_category_counts"]["Sumber Air"],
            0,
        )

    def test_missing_value_retained(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = None
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertTrue(pd.isna(standardized.loc[0, "Sumber Air"]))
        self.assertEqual(audit["mapping_application_count"], 0)

    def test_literal_nan_retained(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Sumber Air"] = "nan"
        standardized, _ = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Sumber Air"], "nan")

    def test_pending_immunization_mapping_not_applied(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Imunisasi Rotavirus"] = "Ya"
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(
            standardized.loc[0, "Imunisasi Rotavirus"],
            "Ya",
        )
        self.assertEqual(
            audit["pending_mapping_counts"]["Imunisasi Rotavirus"],
            1,
        )

    def test_pending_immunization_count(self) -> None:
        dataframe = pd.concat(
            [self.dataframe, self.dataframe, self.dataframe],
            ignore_index=True,
        )
        dataframe.loc[0, "Imunisasi Rotavirus"] = "Ya"
        dataframe.loc[1, "Imunisasi Rotavirus"] = "Tidak"
        dataframe.loc[2, "Imunisasi Rotavirus"] = "Sudah"
        _, audit = standardize_categories(dataframe, self.dictionary)
        self.assertEqual(
            audit["pending_mapping_counts"]["Imunisasi Rotavirus"],
            2,
        )

    def test_unapproved_mapping_rejected(self) -> None:
        water = self.dictionary["columns"]["Sumber Air"]
        water["approved_mappings"]["Air kemasan"] = "Air sumur"
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_dictionary_requires_all_schema_category_columns(self) -> None:
        self.dictionary["columns"].pop("Imunisasi Rotavirus")
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_dictionary_rejects_columns_outside_schema(self) -> None:
        self.dictionary["columns"]["Unexpected"] = copy.deepcopy(
            self.dictionary["columns"]["Sumber Air"]
        )
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_dictionary_rejects_blank_observed_categories(self) -> None:
        self.dictionary["columns"]["Sumber Air"]["observed_categories"][0] = "   "
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_dictionary_rejects_blank_approved_categories(self) -> None:
        self.dictionary["columns"]["Sumber Air"]["approved_categories"][0] = ""
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_dictionary_rejects_pending_target_mapping(self) -> None:
        self.dictionary["columns"]["Status Diare"]["pending_mappings"] = {
            "Unknown": "Diare",
        }
        with self.assertRaises(InvalidCategoryDictionaryError):
            standardize_categories(self.dataframe, self.dictionary)

    def test_distinct_unknown_categories_are_counted_individually(self) -> None:
        dataframe = pd.concat(
            [self.dataframe, self.dataframe, self.dataframe],
            ignore_index=True,
        )
        dataframe["Sumber Air"] = ["Sumur", "Unknown-A", "Unknown-B"]
        _, audit = standardize_categories(dataframe, self.dictionary)
        before = audit["before_category_frequencies"]["Sumber Air"]
        self.assertEqual(before["actual_distinct_non_missing_category_count"], 3)
        self.assertEqual(before["reported_category_bucket_count"], 2)
        self.assertEqual(before["unknown_category_count"], 2)
        self.assertEqual(audit["category_reduction_rate"], 0)
        self.assertNotIn("Unknown-A", repr(audit))
        self.assertNotIn("Unknown-B", repr(audit))

    def test_uncatalogued_values_are_not_reported_as_unknown(self) -> None:
        dataframe = pd.concat(
            [self.dataframe, self.dataframe],
            ignore_index=True,
        )
        dataframe["Kecamatan"] = ["Subdistrict-A", "Subdistrict-B"]
        _, audit = standardize_categories(dataframe, self.dictionary)
        kecamatan = audit["before_category_frequencies"]["Kecamatan"]
        self.assertEqual(kecamatan["actual_distinct_non_missing_category_count"], 2)
        self.assertEqual(kecamatan["unknown_category_count"], 0)
        self.assertEqual(kecamatan["uncatalogued_observation_count"], 2)
        self.assertEqual(
            audit["dictionary_coverage_status"]["Kecamatan"],
            "not_catalogued",
        )
        self.assertNotIn("Subdistrict-A", repr(audit))

    def test_mapping_rate_uses_non_missing_source_denominator(self) -> None:
        dataframe = pd.concat(
            [self.dataframe, self.dataframe, self.dataframe],
            ignore_index=True,
        )
        dataframe["Sumber Air"] = ["Sumur", "PDAM", None]
        _, audit = standardize_categories(dataframe, self.dictionary)
        rate = audit["mapping_rates"]["Sumber Air"]
        self.assertEqual(rate["mapped_non_missing_count"], 2)
        self.assertEqual(rate["non_missing_denominator"], 2)
        self.assertEqual(rate["percentage"], 100)

    def test_location_reference_does_not_claim_membership_verification(self) -> None:
        _, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
            [("Toba", "A")],
        )
        self.assertEqual(
            audit["location_reference_status"],
            "reference_available_not_verified",
        )

    def test_invalid_non_string_target_is_retained_and_reported_unchanged(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Status Diare"] = pd.Series([42], dtype=object)
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "Status Diare"], 42)
        self.assertTrue(audit["target_status_diare_unchanged"])

    def test_location_without_reference_unchanged(self) -> None:
        standardized, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
            None,
        )
        pd.testing.assert_series_equal(
            standardized["Kabupaten"],
            self.dataframe["Kabupaten"],
        )
        pd.testing.assert_series_equal(
            standardized["Kecamatan"],
            self.dataframe["Kecamatan"],
        )
        self.assertEqual(
            audit["location_reference_status"],
            "not verified",
        )

    def test_empty_category_catalog_not_invalid(self) -> None:
        kecamatan = self.dictionary["columns"]["Kecamatan"]
        kecamatan["observed_categories"] = []
        kecamatan["approved_categories"] = []
        standardized, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        pd.testing.assert_series_equal(
            standardized["Kecamatan"],
            self.dataframe["Kecamatan"],
        )
        self.assertEqual(
            audit["dictionary_coverage_status"]["Kecamatan"],
            "not_catalogued",
        )

    def test_status_diare_remains_original_label(self) -> None:
        standardized, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        pd.testing.assert_series_equal(
            standardized["Status Diare"],
            self.dataframe["Status Diare"],
        )
        self.assertTrue(audit["target_status_diare_unchanged"])

    def test_numeric_and_clinical_values_unchanged(self) -> None:
        standardized, _ = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        for column in ("Umur (bulan)", "BB (kg)", "TB (cm)", "RR", "Suhu", "SpO2"):
            pd.testing.assert_series_equal(
                standardized[column],
                self.dataframe[column],
            )

    def test_identifier_and_leading_zero_unchanged(self) -> None:
        standardized, _ = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        self.assertEqual(standardized.loc[0, "ID BALITA"], "000123")

    def test_rows_columns_index_order_preserved(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.index = [101]
        standardized, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(list(standardized.columns), COLUMNS)
        self.assertEqual(list(standardized.index), [101])
        self.assertEqual(audit["rows_removed"], 0)
        self.assertEqual(audit["columns_removed"], 0)

    def test_before_after_frequency_reconciliation(self) -> None:
        _, audit = standardize_categories(
            pd.concat([self.dataframe, self.dataframe], ignore_index=True),
            self.dictionary,
        )
        before = audit["before_category_frequencies"]["Sumber Air"]["frequencies"]
        after = audit["after_category_frequencies"]["Sumber Air"]["frequencies"]
        self.assertEqual(sum(before.values()), 2)
        self.assertEqual(sum(after.values()), 2)

    def test_actual_changed_cells_reconciliation(self) -> None:
        dataframe = pd.concat([self.dataframe, self.dataframe], ignore_index=True)
        _, audit = standardize_categories(
            dataframe,
            self.dictionary,
        )
        self.assertEqual(audit["mapping_application_count"], 2)
        self.assertEqual(audit["actual_changed_cell_count"], 2)
        self.assertEqual(audit["changes_per_column"]["Sumber Air"], 2)

    def test_missing_and_retention_reconciliation(self) -> None:
        _, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        self.assertEqual(audit["missing_before"], audit["missing_after"])
        self.assertEqual(audit["data_retention_percentage"], 100)

    def test_input_dataframe_and_dictionary_immutability(self) -> None:
        dataframe_original = self.dataframe.copy(deep=True)
        dictionary_original = copy.deepcopy(self.dictionary)
        standardize_categories(self.dataframe, self.dictionary)
        pd.testing.assert_frame_equal(self.dataframe, dataframe_original)
        self.assertEqual(self.dictionary, dictionary_original)

    def test_standardization_idempotence(self) -> None:
        standardized_once, _ = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        standardized_twice, audit = standardize_categories(
            standardized_once,
            self.dictionary,
        )
        pd.testing.assert_frame_equal(standardized_once, standardized_twice)
        self.assertEqual(audit["actual_changed_cell_count"], 0)

    def test_json_serialization(self) -> None:
        _, audit = standardize_categories(
            self.dataframe,
            self.dictionary,
        )
        serialized = json.dumps(audit, allow_nan=False)
        self.assertNotIn("NaN", serialized)
        self.assertNotIn("Infinity", serialized)

    def test_no_individual_patient_values_in_audit(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "ID BALITA"] = "SYN-PATIENT-ID"
        _, audit = standardize_categories(dataframe, self.dictionary)
        audit_text = repr(audit)
        self.assertNotIn("SYN-PATIENT-ID", audit_text)


if __name__ == "__main__":
    unittest.main()
