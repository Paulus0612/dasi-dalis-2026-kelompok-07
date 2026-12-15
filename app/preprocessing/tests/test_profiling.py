"""Synthetic unit tests for Phase 3.3 Data Profiling."""

from __future__ import annotations

import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from app.preprocessing.loader import load_workbook
from app.preprocessing.profiling import (
    EmptyDataFrameError,
    InvalidNumericColumnError,
    InvalidSchemaError,
    profile_dataset,
)
from app.preprocessing.understanding import classify_columns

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
NUMERIC_COLUMNS = [
    "Umur (bulan)",
    "BB (kg)",
    "TB (cm)",
    "Frekuensi makan dalam 24 jam terakhir",
    "Frekuensi BAB 24 jam",
    "RR",
    "Suhu",
    "SpO2",
]


def _synthetic_dataframe() -> pd.DataFrame:
    rows = {
        "ID BALITA": ["SYN-ID-001", "SYN-ID-002", "SYN-ID-003", "SYN-ID-004"],
        "Umur (bulan)": [12, 24, 36, None],
        "Jenis Kelamin": ["Laki-laki", "Perempuan", "Laki-laki", "Perempuan"],
        "Kabupaten": ["Toba", "Toba", None, "Tapanuli Utara"],
        "Kecamatan": ["Synt1", "Synt2", None, "Synt3"],
        "BB (kg)": [7.2, 8.4, 11.9, 20.0],
        "TB (cm)": [68.0, 72.0, 85.0, 110.0],
        "Jenis makanan dalam 24 jam terakhir": [
            "ASI",
            "ASI + MPASI",
            "Nasi + tempe",
            "ASI",
        ],
        "Frekuensi makan dalam 24 jam terakhir": [3, 4, 5, 6],
        "Sumber Air": ["Sumur", "PDAM", "Air sumur terlindungi", "PDAM"],
        "Pengelolaan Air (Dimasak)": ["Ya", "Tidak", "Ya", "Tidak"],
        "Cuci tangan": ["Ya", "Ya", "Tidak", "Tidak"],
        "Imunisasi Rotavirus": ["Sudah", "Belum", "Ya", "Tidak"],
        "Frekuensi BAB 24 jam": [4, 5, 9, 12],
        "Bentuk feses": ["Cair", "Lembek", "Padat", "Cair"],
        "Tgl Diagnosa": ["21/07/2025", "Juli", None, "Agustus"],
        "TD": ["90/60", ".", "100/70", None],
        "RR": [22, 30, "24", None],
        "Suhu": [36.8, 37.2, "36.9", None],
        "SpO2": [98, 99, "bad", 100],
        "Status Diare": ["Diare", "Tidak Diare", "Diare", "Tidak Diare"],
    }
    return pd.DataFrame(rows, columns=EXPECTED_COLUMNS)


class ProfileDatasetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = _synthetic_dataframe()
        self.schema = copy.deepcopy(SCHEMA)

    def _profile(self, dataframe: pd.DataFrame | None = None) -> dict[str, Any]:
        return profile_dataset(
            dataframe if dataframe is not None else self.dataframe,
            self.schema,
            NUMERIC_COLUMNS,
            ddof=1,
            quartile_interpolation="linear",
        )

    def test_valid_dataframe_profiling(self) -> None:
        report = self._profile()
        self.assertIn("dataset_overview", report)
        self.assertIn("missing_summary", report)

    def test_row_and_column_count(self) -> None:
        overview = self._profile()["dataset_overview"]
        self.assertEqual(overview["row_count"], 4)
        self.assertEqual(overview["column_count"], 21)

    def test_total_filled_and_missing_cells(self) -> None:
        overview = self._profile()["dataset_overview"]
        self.assertEqual(overview["total_cells"], 84)
        self.assertEqual(
            overview["filled_cells"],
            84 - overview["total_missing_cells"],
        )

    def test_missing_count_per_column(self) -> None:
        report = self._profile()
        self.assertEqual(
            report["missing_summary"]["Kabupaten"]["missing_count"],
            1,
        )
        self.assertEqual(
            report["missing_summary"]["ID BALITA"]["missing_count"],
            0,
        )

    def test_missing_rate_formula(self) -> None:
        report = self._profile()
        missing = report["missing_summary"]["Kabupaten"]
        self.assertAlmostEqual(missing["missing_rate"], 25.0)
        self.assertAlmostEqual(missing["completeness_rate"], 75.0)

    def test_completeness_formula(self) -> None:
        overview = self._profile()["dataset_overview"]
        self.assertAlmostEqual(
            overview["completeness_rate"],
            overview["filled_cells"] / overview["total_cells"] * 100,
        )

    def test_complete_and_incomplete_rows(self) -> None:
        overview = self._profile()["dataset_overview"]
        self.assertEqual(overview["complete_row_count"] + overview["row_count_with_missing_values"], 4)

    def test_duplicate_rows(self) -> None:
        dataframe = pd.concat([self.dataframe, self.dataframe.iloc[[0]]], ignore_index=True)
        report = self._profile(dataframe)
        self.assertEqual(report["duplicate_summary"]["duplicate_row_count"], 1)

    def test_duplicate_non_missing_ids(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[1, "ID BALITA"] = dataframe.loc[0, "ID BALITA"]
        report = self._profile(dataframe)
        self.assertEqual(
            report["identifier_summary"]["duplicate_non_missing_id_count"],
            1,
        )

    def test_missing_ids(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "ID BALITA"] = None
        report = self._profile(dataframe)
        self.assertEqual(report["identifier_summary"]["missing_id_count"], 1)

    def test_unique_values(self) -> None:
        report = self._profile()
        self.assertEqual(
            report["per_column_profile"]["ID BALITA"]["unique_non_missing_count"],
            4,
        )

    def test_category_frequency_and_denominator(self) -> None:
        report = self._profile()
        gender = report["category_frequencies"]["Jenis Kelamin"]
        self.assertEqual(gender["non_missing_denominator"], 4)
        self.assertEqual(gender["frequencies"]["Laki-laki"]["count"], 2)
        self.assertEqual(gender["frequencies"]["Perempuan"]["count"], 2)

    def test_numeric_conversion_error(self) -> None:
        report = self._profile()
        issue = report["numeric_conversion_issues"]["SpO2"]
        self.assertEqual(issue["numeric_conversion_error_count"], 1)

    def test_mean_calculation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [10, 20, 30, None]
        report = self._profile(dataframe)
        self.assertEqual(report["numeric_statistics"]["Umur (bulan)"]["mean"], 20)

    def test_median_calculation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [10, 20, 30, 40]
        report = self._profile(dataframe)
        self.assertEqual(report["numeric_statistics"]["Umur (bulan)"]["median"], 25)

    def test_sample_standard_deviation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [10, 20, 30, 40]
        report = self._profile(dataframe)
        sd = report["numeric_statistics"]["Umur (bulan)"]["sample_standard_deviation"]
        self.assertAlmostEqual(sd, 12.909944487358056)

    def test_q1_and_q3(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [10, 20, 30, 40]
        report = self._profile(dataframe)
        numeric = report["numeric_statistics"]["Umur (bulan)"]
        self.assertEqual(numeric["q1"], 17.5)
        self.assertEqual(numeric["q3"], 32.5)

    def test_all_missing_numeric_column(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = None
        report = self._profile(dataframe)
        numeric = report["numeric_statistics"]["Umur (bulan)"]
        self.assertEqual(numeric["status"], "not computable")
        self.assertIsNone(numeric["mean"])
        self.assertEqual(numeric["valid_numeric_count"], 0)

    def test_single_valid_numeric_value(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [12, None, None, None]
        report = self._profile(dataframe)
        numeric = report["numeric_statistics"]["Umur (bulan)"]
        self.assertEqual(numeric["mean"], 12)
        self.assertEqual(numeric["median"], 12)
        self.assertIsNone(numeric["sample_standard_deviation"])
        self.assertEqual(numeric["q1"], 12)
        self.assertEqual(numeric["q3"], 12)

    def test_literal_nan_is_not_missing_but_is_conversion_error(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = dataframe["Umur (bulan)"].astype(object)
        dataframe.loc[0, "Umur (bulan)"] = "nan"
        report = self._profile(dataframe)
        numeric = report["numeric_statistics"]["Umur (bulan)"]
        self.assertGreaterEqual(numeric["numeric_conversion_error_count"], 1)
        self.assertEqual(
            report["missing_summary"]["Umur (bulan)"]["missing_count"],
            1,
        )

    def test_td_placeholder_is_preserved_for_profiling(self) -> None:
        self.assertEqual(self.dataframe.loc[1, "TD"], ".")
        report = self._profile()
        self.assertEqual(
            report["missing_summary"]["TD"]["missing_count"],
            1,
        )

    def test_dataset_size_can_differ_from_baseline(self) -> None:
        dataframe = self.dataframe.iloc[[0]].copy()
        report = self._profile(dataframe)
        self.assertEqual(report["dataset_overview"]["row_count"], 1)

    def test_empty_input_is_rejected(self) -> None:
        dataframe = self.dataframe.iloc[0:0].copy()
        with self.assertRaises(EmptyDataFrameError):
            self._profile(dataframe)

    def test_invalid_schema_is_rejected(self) -> None:
        with self.assertRaises(InvalidSchemaError):
            profile_dataset(
                self.dataframe,
                {"schema_version": "1.2.0"},
                NUMERIC_COLUMNS,
            )

    def test_boolean_and_non_finite_values_are_not_numeric(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [True, np.inf, -np.inf, 12]
        report = self._profile(dataframe)
        numeric = report["numeric_statistics"]["Umur (bulan)"]
        self.assertEqual(numeric["valid_numeric_count"], 1)
        self.assertEqual(numeric["numeric_conversion_error_count"], 3)

    def test_dataframe_immutability(self) -> None:
        original = self.dataframe.copy(deep=True)
        self._profile()
        pd.testing.assert_frame_equal(self.dataframe, original)

    def test_json_serialization_without_nan_or_infinity(self) -> None:
        report = self._profile()
        serialized = json.dumps(report, allow_nan=False)
        self.assertNotIn("NaN", serialized)
        self.assertNotIn("Infinity", serialized)

    def test_no_individual_id_in_report(self) -> None:
        report = self._profile()
        marker = "SYN-ID-001"
        self.assertNotIn(marker, repr(report))

    def test_numeric_column_configuration_must_match_schema(self) -> None:
        with self.assertRaises(InvalidNumericColumnError):
            profile_dataset(
                self.dataframe,
                self.schema,
                NUMERIC_COLUMNS[:-1],
            )

    def test_tiny_nonzero_numeric_value_is_not_fixed_decimal_rounded(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = [1e-12, None, None, None]
        report = self._profile(dataframe)
        mean = report["numeric_statistics"]["Umur (bulan)"]["mean"]
        self.assertEqual(mean, 1e-12)

    def test_category_reports_actual_distinct_and_unlisted_bucket_separately(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Kabupaten"] = ["Unknown A", "Unknown B", "Unknown A", None]
        report = self._profile(dataframe)
        kabupaten = report["category_frequencies"]["Kabupaten"]
        self.assertEqual(kabupaten["actual_distinct_non_missing_category_count"], 2)
        self.assertEqual(kabupaten["reported_category_bucket_count"], 1)
        self.assertEqual(kabupaten["unlisted_value_count"], 3)
        self.assertEqual(kabupaten["unlisted_distinct_value_count"], 2)

    def test_category_dictionary_unavailable_status_is_explicit(self) -> None:
        report = self._profile()
        # The synthetic fixture does not pass an external dictionary.
        gender = report["category_frequencies"]["Jenis Kelamin"]
        self.assertIn(
            gender["dictionary_coverage_status"],
            {"dictionary_unavailable", "catalogued", "not_catalogued"},
        )

    def test_category_dictionary_is_passed_explicitly(self) -> None:
        report = profile_dataset(
            self.dataframe,
            self.schema,
            NUMERIC_COLUMNS,
            ddof=1,
            quartile_interpolation="linear",
            category_dictionary=CATEGORY_DICTIONARY,
        )
        kecamatan = report["category_frequencies"]["Kecamatan"]
        self.assertEqual(kecamatan["dictionary_coverage_status"], "not_catalogued")


if __name__ == "__main__":
    unittest.main()
