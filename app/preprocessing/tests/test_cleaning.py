"""Synthetic unit tests for Phase 3.5 Rule-Based Data Cleaning."""

from __future__ import annotations

import json
import unittest

import pandas as pd

from app.preprocessing.cleaning import (
    CleaningStructureError,
    EmptyDataFrameError,
    InvalidCleaningConfigurationError,
    clean_representations,
)


EXPECTED_COLUMNS = [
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


def _frame(rows: list[list[object]] | None = None) -> pd.DataFrame:
    if rows is None:
        rows = [[
            "000123", 12, "Laki-laki", "Toba", "A", 9.0, 76.0,
            "ASI + MPASI", 4, "Air PDAM", "Ya", "Ya", "Sudah", 3,
            "Cair", "Juli", ".", 24, 37.0, 98, "Diare",
        ]]
    return pd.DataFrame(rows, columns=EXPECTED_COLUMNS)


class CleanRepresentationsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = _frame()

    def test_valid_cleaning_input(self) -> None:
        cleaned, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertEqual(cleaned.shape, self.dataframe.shape)
        self.assertEqual(audit["cleaning_status"], "success")

    def test_empty_dataframe(self) -> None:
        with self.assertRaises(EmptyDataFrameError):
            clean_representations(
                pd.DataFrame(columns=EXPECTED_COLUMNS),
                True,
                True,
                {},
            )

    def test_invalid_cleaning_configuration(self) -> None:
        with self.assertRaises(InvalidCleaningConfigurationError):
            clean_representations(
                self.dataframe,
                "yes",
                True,
                {},
            )

    def test_missing_required_column(self) -> None:
        dataframe = self.dataframe.drop(columns=["TD"])
        with self.assertRaises(CleaningStructureError):
            clean_representations(dataframe, True, True, {"TD": "."})

    def test_duplicate_column_names(self) -> None:
        dataframe = pd.DataFrame(
            [["000123", "Toba", "A"]],
            columns=["ID BALITA", "Kabupaten", "Kabupaten"],
        )
        with self.assertRaises(CleaningStructureError):
            clean_representations(dataframe, True, True, {})

    def test_leading_and_trailing_whitespace_is_trimmed(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "  Toba  "
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], "Toba")
        self.assertEqual(audit["trimmed_cell_count"], 1)

    def test_internal_whitespace_is_preserved(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "Toba  Utara"
        cleaned, _ = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], "Toba  Utara")

    def test_empty_string_becomes_missing(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = ""
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "Kabupaten"]))
        self.assertEqual(audit["empty_to_missing_count"], 1)

    def test_whitespace_only_becomes_missing(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "   "
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "Kabupaten"]))
        self.assertEqual(audit["empty_to_missing_count"], 1)

    def test_whitespace_only_becomes_missing_when_trimming_disabled(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "   "
        cleaned, audit = clean_representations(
            dataframe,
            False,
            True,
            {},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "Kabupaten"]))
        self.assertEqual(audit["trimmed_cell_count"], 0)
        self.assertEqual(audit["empty_to_missing_count"], 1)

    def test_nonempty_whitespace_is_preserved_when_trimming_disabled(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "  Toba  "
        cleaned, audit = clean_representations(
            dataframe,
            False,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], "  Toba  ")
        self.assertEqual(audit["trimmed_cell_count"], 0)

    def test_existing_missing_stays_missing(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = None
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "Kabupaten"]))
        self.assertEqual(audit["actual_changed_cell_count"], 0)

    def test_literal_nan_is_preserved(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "nan"
        cleaned, _ = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], "nan")

    def test_literal_none_is_preserved(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "None"
        cleaned, _ = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], "None")

    def test_td_dot_becomes_missing(self) -> None:
        cleaned, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "TD"]))
        self.assertEqual(audit["placeholder_replacement_count"], 1)

    def test_td_dot_with_spaces_becomes_missing_after_trim(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "TD"] = " . "
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertTrue(pd.isna(cleaned.loc[0, "TD"]))
        self.assertEqual(audit["trimmed_cell_count"], 1)
        self.assertEqual(audit["placeholder_replacement_count"], 1)
        self.assertEqual(audit["actual_changed_cell_count"], 1)

    def test_dot_on_other_column_is_preserved(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Kabupaten"] = "."
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertEqual(cleaned.loc[0, "Kabupaten"], ".")
        self.assertEqual(audit["placeholder_replacement_count"], 1)

    def test_unapproved_placeholder_rule_is_rejected(self) -> None:
        with self.assertRaises(InvalidCleaningConfigurationError):
            clean_representations(
                self.dataframe,
                True,
                True,
                {"Kabupaten": "."},
            )

    def test_numeric_values_do_not_change(self) -> None:
        cleaned, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {},
        )
        pd.testing.assert_series_equal(cleaned["Umur (bulan)"], self.dataframe["Umur (bulan)"])
        pd.testing.assert_series_equal(cleaned["BB (kg)"], self.dataframe["BB (kg)"])
        self.assertEqual(audit["actual_changed_cell_count"], 0)

    def test_leading_zero_identifier_is_preserved(self) -> None:
        cleaned, _ = clean_representations(
            self.dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(cleaned.loc[0, "ID BALITA"], "000123")

    def test_duplicate_rows_are_not_removed(self) -> None:
        dataframe = pd.concat([self.dataframe, self.dataframe], ignore_index=True)
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(len(cleaned), len(dataframe))
        self.assertGreater(audit["unresolved_issues"][0]["count"], 0)

    def test_duplicate_id_conflict_is_retained(self) -> None:
        dataframe = _frame([
            ["000123", 12, "Laki-laki", "Toba", "A", 9.0, 76.0, "ASI", 4, "PDAM", "Ya", "Ya", "Sudah", 3, "Cair", "Juli", ".", 24, 37.0, 98, "Diare"],
            ["000123", 13, "Laki-laki", "Toba", "A", 10.0, 77.0, "ASI", 5, "PDAM", "Ya", "Ya", "Sudah", 4, "Cair", "Juli", ".", 25, 38.0, 97, "Tidak Diare"],
        ])
        cleaned, audit = clean_representations(
            dataframe,
            True,
            True,
            {"TD": "."},
        )
        unresolved_types = {
            issue["type"]
            for issue in audit["unresolved_issues"]
        }
        self.assertIn("duplicate_ids", unresolved_types)
        self.assertIn("duplicate_id_conflicts", unresolved_types)
        self.assertEqual(len(cleaned), 2)

    def test_no_imputation_performed(self) -> None:
        _, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {},
        )
        self.assertFalse(audit["imputation_performed"])

    def test_rows_columns_and_order_are_preserved(self) -> None:
        cleaned, audit = clean_representations(
            pd.concat([self.dataframe, self.dataframe], ignore_index=True),
            True,
            True,
            {},
        )
        self.assertEqual(list(cleaned.columns), EXPECTED_COLUMNS)
        self.assertEqual(list(cleaned.index), [0, 1])
        self.assertEqual(audit["rows_removed"], 0)
        self.assertEqual(audit["columns_removed"], 0)

    def test_audit_reconciliation(self) -> None:
        _, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertEqual(
            audit["actual_changed_cell_count"],
            sum(audit["changes_per_column"].values()),
        )

    def test_no_double_counting_across_trim_and_placeholder(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "TD"] = " . "
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {"TD": "."},
        )
        self.assertEqual(audit["actual_changed_cell_count"], 1)

    def test_data_retention_formula(self) -> None:
        _, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {},
        )
        self.assertEqual(audit["data_retention_percentage"], 100)

    def test_before_after_completeness_formula(self) -> None:
        _, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        expected_after = (
            (audit["rows_after"] * audit["columns_after"] - audit["missing_after"])
            / (audit["rows_after"] * audit["columns_after"])
            * 100
        )
        self.assertEqual(audit["completeness_after"], expected_after)

    def test_input_dataframe_is_not_mutated(self) -> None:
        original = self.dataframe.copy(deep=True)
        clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        pd.testing.assert_frame_equal(self.dataframe, original)

    def test_cleaning_is_idempotent(self) -> None:
        cleaned_once, _ = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        cleaned_twice, second_audit = clean_representations(
            cleaned_once,
            True,
            True,
            {"TD": "."},
        )
        pd.testing.assert_frame_equal(cleaned_once, cleaned_twice)
        self.assertEqual(second_audit["actual_changed_cell_count"], 0)

    def test_json_serialization_without_nan_or_infinity(self) -> None:
        _, audit = clean_representations(
            self.dataframe,
            True,
            True,
            {"TD": "."},
        )
        serialized = json.dumps(audit, allow_nan=False)
        self.assertNotIn("NaN", serialized)
        self.assertNotIn("Infinity", serialized)

    def test_no_patient_id_or_value_in_audit(self) -> None:
        dataframe = self.dataframe.copy()
        marker = "SYNTHETIC-ID-PRIVATE"
        dataframe.loc[0, "ID BALITA"] = marker
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertNotIn(marker, repr(audit))

    def test_schema_reports_missing_required_and_nullable_separately(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Status Diare"] = None
        dataframe.loc[0, "Suhu"] = None
        schema = {
            "attributes": [
                {
                    "original_name": "Status Diare",
                    "nullable_policy": "not_nullable",
                    "required_field": True,
                },
                {
                    "original_name": "Suhu",
                    "nullable_policy": "nullable",
                    "required_field": False,
                },
            ],
        }
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
            schema,
        )
        unresolved_types = {
            (issue["type"], issue["column"])
            for issue in audit["unresolved_issues"]
        }
        self.assertIn(("missing_required_value", "Status Diare"), unresolved_types)

    def test_missing_identifier_is_reported_without_optional_schema(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "ID BALITA"] = None
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertIn(
            {
                "type": "missing_required_value",
                "column": "ID BALITA",
                "count": 1,
                "status": "unresolved",
            },
            audit["unresolved_issues"],
        )

    def test_missing_target_is_reported_without_optional_schema(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "Status Diare"] = None
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertIn(
            {
                "type": "missing_required_value",
                "column": "Status Diare",
                "count": 1,
                "status": "unresolved",
            },
            audit["unresolved_issues"],
        )

    def test_missing_target_column_is_reported(self) -> None:
        dataframe = self.dataframe.drop(columns=["Status Diare"])
        _, audit = clean_representations(
            dataframe,
            True,
            True,
            {},
        )
        self.assertIn(
            {
                "type": "missing_required_column",
                "column": "Status Diare",
                "count": 1,
                "status": "unresolved",
            },
            audit["unresolved_issues"],
        )

    def test_invalid_schema_is_rejected_before_cleaning(self) -> None:
        with self.assertRaises(InvalidCleaningConfigurationError):
            clean_representations(
                self.dataframe,
                True,
                True,
                {},
                {"attributes": [{"original_name": "Status Diare"}]},
            )


if __name__ == "__main__":
    unittest.main()
