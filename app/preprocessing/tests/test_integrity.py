"""Synthetic unit tests for Phase 3.4 Data Integration Verification."""

from __future__ import annotations

import json
import unittest

import pandas as pd

from app.preprocessing.integrity import (
    EmptyDataFrameError,
    IntegrityStructureError,
    InvalidLocationReferenceError,
    verify_integrity,
)


def _frame(rows: list[dict[str, object]] | None = None) -> pd.DataFrame:
    if rows is None:
        rows = [
            {"ID BALITA": "SYN-001", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
            {"ID BALITA": "SYN-002", "Kabupaten": "Toba", "Kecamatan": "B", "BB (kg)": 9.0},
        ]
    return pd.DataFrame(rows)


class VerifyIntegrityTests(unittest.TestCase):
    def test_valid_structure(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(report["structure_summary"]["observation_count"], 2)
        self.assertTrue(report["structure_summary"]["required_location_columns_present"])

    def test_empty_dataset(self) -> None:
        with self.assertRaises(EmptyDataFrameError):
            verify_integrity(
                pd.DataFrame(columns=["ID BALITA", "Kabupaten", "Kecamatan"]),
                "ID BALITA",
            )

    def test_missing_identifier_column(self) -> None:
        dataframe = pd.DataFrame({"Kabupaten": ["Toba"], "Kecamatan": ["A"]})
        with self.assertRaises(IntegrityStructureError):
            verify_integrity(dataframe, "ID BALITA")

    def test_duplicate_column_names(self) -> None:
        dataframe = pd.DataFrame([[ "A", "Toba", "A", "A"]], columns=[
            "ID BALITA", "Kabupaten", "Kecamatan", "Kecamatan",
        ])
        with self.assertRaises(IntegrityStructureError):
            verify_integrity(dataframe, "ID BALITA")

    def test_all_ids_unique(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(report["identifier_uniqueness"]["duplicate_ids_after_first"], 0)

    def test_missing_id(self) -> None:
        dataframe = _frame()
        dataframe.loc[0, "ID BALITA"] = None
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["identifier_completeness"]["missing_ids"], 1)
        self.assertEqual(report["technical_integrity_status"], "FAIL")

    def test_all_ids_missing(self) -> None:
        dataframe = _frame()
        dataframe["ID BALITA"] = None
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["identifier_completeness"]["missing_ids"], 2)
        self.assertEqual(report["identifier_uniqueness"]["status"], "not computable")

    def test_duplicate_identical_rows(self) -> None:
        dataframe = pd.concat([_frame(), _frame()], ignore_index=True)
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["duplicate_row_summary"]["duplicate_row_count"], 2)

    def test_duplicate_id_conflict(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "SYN-001", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
            {"ID BALITA": "SYN-001", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 9.0},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["duplicate_identifier_conflict_summary"]["conflict_group_count"],
            1,
        )

    def test_duplicate_group_count_versus_repeated_occurrences(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
            {"ID BALITA": "B", "Kabupaten": "Toba", "Kecamatan": "B", "BB (kg)": 9.0},
            {"ID BALITA": "B", "Kabupaten": "Toba", "Kecamatan": "B", "BB (kg)": 9.0},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        duplicate = report["duplicate_identifier_summary"]
        self.assertEqual(duplicate["duplicate_id_count"], 3)
        self.assertEqual(duplicate["duplicate_id_group_count"], 2)
        self.assertEqual(duplicate["rows_in_duplicate_id_groups"], 5)

    def test_missing_ids_excluded_from_duplicate_check(self) -> None:
        dataframe = _frame([
            {"ID BALITA": None, "Kabupaten": "Toba", "Kecamatan": "A"},
            {"ID BALITA": None, "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["identifier_uniqueness"]["duplicate_ids_after_first"], 0)
        self.assertEqual(report["identifier_uniqueness"]["duplicate_id_group_count"], 0)

    def test_potential_collision_after_trimming(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
            {"ID BALITA": " A ", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["potential_identifier_collision_after_trimming"]["duplicate_id_count"],
            1,
        )

    def test_id_completeness_formula(self) -> None:
        dataframe = _frame()
        dataframe.loc[1, "ID BALITA"] = None
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["identifier_completeness"]["completeness_percentage"],
            50,
        )

    def test_id_uniqueness_formula(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(
            report["identifier_uniqueness"]["uniqueness_percentage"],
            100,
        )

    def test_location_both_present(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(report["location_completeness"]["both_present"], 2)

    def test_kabupaten_missing(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": None, "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["location_completeness"]["kabupaten_missing_kecamatan_present"],
            1,
        )

    def test_kecamatan_missing(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": None},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["location_completeness"]["kabupaten_present_kecamatan_missing"],
            1,
        )

    def test_both_locations_missing(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": None, "Kecamatan": None},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["location_completeness"]["both_missing"], 1)

    def test_location_count_reconciliation(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        location = report["location_completeness"]
        self.assertEqual(
            location["condition_total"],
            location["both_present"]
            + location["kabupaten_missing_kecamatan_present"]
            + location["kabupaten_present_kecamatan_missing"]
            + location["both_missing"],
        )

    def test_unique_location_pair_count(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(
            report["location_completeness"]["distinct_complete_location_pair_count"],
            2,
        )

    def test_no_location_reference(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        self.assertEqual(report["geographic_verification"]["status"], "not verified")

    def test_valid_synthetic_location_reference(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        report = verify_integrity(
            dataframe,
            "ID BALITA",
            pd.DataFrame({"Kabupaten": ["Toba"], "Kecamatan": ["A"]}),
        )
        self.assertEqual(report["geographic_verification"]["status"], "verified")
        self.assertEqual(report["geographic_verification"]["matched_pairs"], 1)

    def test_unmatched_location_pair(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "Unknown"},
        ])
        report = verify_integrity(
            dataframe,
            "ID BALITA",
            [("Toba", "A")],
        )
        self.assertEqual(report["geographic_verification"]["unmatched_pairs"], 1)

    def test_invalid_location_reference(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        with self.assertRaises(InvalidLocationReferenceError):
            verify_integrity(
                dataframe,
                "ID BALITA",
                pd.DataFrame({"Kabupaten": ["Toba"]}),
            )

    def test_severity_precedence(self) -> None:
        dataframe = _frame([
            {"ID BALITA": None, "Kabupaten": None, "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["technical_integrity_status"], "FAIL")

    def test_dataset_size_different_from_baseline(self) -> None:
        dataframe = _frame().iloc[[0]]
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(report["structure_summary"]["observation_count"], 1)

    def test_dataframe_immutability(self) -> None:
        dataframe = _frame()
        original = dataframe.copy(deep=True)
        verify_integrity(dataframe, "ID BALITA")
        pd.testing.assert_frame_equal(dataframe, original)

    def test_json_serialization(self) -> None:
        report = verify_integrity(_frame(), "ID BALITA")
        serialized = json.dumps(report, allow_nan=False)
        self.assertNotIn("NaN", serialized)
        self.assertNotIn("Infinity", serialized)

    def test_no_individual_id_or_patient_value_in_report(self) -> None:
        dataframe = _frame()
        marker = "SYN-ID-PRIVATE"
        dataframe.loc[0, "ID BALITA"] = marker
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertNotIn(marker, repr(report))

    def test_numeric_8_and_8_0_are_not_a_conflict(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8},
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8.0},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["duplicate_identifier_conflict_summary"]["conflict_group_count"],
            0,
        )

    def test_string_8_is_distinct_from_numeric_8(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": "8"},
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A", "BB (kg)": 8},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["duplicate_identifier_conflict_summary"]["conflict_group_count"],
            1,
        )

    def test_location_reference_rejects_numeric_value(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        with self.assertRaises(InvalidLocationReferenceError):
            verify_integrity(
                dataframe,
                "ID BALITA",
                [("Toba", 123)],
            )

    def test_location_reference_rejects_whitespace_only_value(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        with self.assertRaises(InvalidLocationReferenceError):
            verify_integrity(
                dataframe,
                "ID BALITA",
                [("Toba", "   ")],
            )

    def test_original_duplicate_is_not_additional_trim_collision(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["potential_identifier_collision_after_trimming"]["duplicate_id_count"],
            0,
        )

    def test_trimmed_strings_create_additional_collision_only(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
            {"ID BALITA": " A ", "Kabupaten": "Toba", "Kecamatan": "A"},
        ])
        report = verify_integrity(dataframe, "ID BALITA")
        self.assertEqual(
            report["potential_identifier_collision_after_trimming"]["duplicate_id_count"],
            1,
        )

    def test_geographic_row_groups_reconcile_with_observations(self) -> None:
        dataframe = _frame([
            {"ID BALITA": "A", "Kabupaten": "Toba", "Kecamatan": "A"},
            {"ID BALITA": "B", "Kabupaten": "Toba", "Kecamatan": "Unknown"},
            {"ID BALITA": "C", "Kabupaten": None, "Kecamatan": "A"},
        ])
        report = verify_integrity(
            dataframe,
            "ID BALITA",
            [("Toba", "A")],
        )
        geographic = report["geographic_verification"]
        self.assertEqual(
            geographic["matched_row_count"]
            + geographic["unmatched_row_count"]
            + geographic["missing_location_row_count"],
            3,
        )


if __name__ == "__main__":
    unittest.main()
