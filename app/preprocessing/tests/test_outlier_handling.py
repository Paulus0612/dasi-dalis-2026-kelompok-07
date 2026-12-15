"""Synthetic unit tests for Phase 3.7 Outlier and Invalid Value Handling."""

from __future__ import annotations

import copy
import json
import unittest

import numpy as np
import pandas as pd

from app.preprocessing.outlier_handling import (
    ISSUE_COLUMNS,
    EmptyDataFrameError,
    InvalidDomainRulesError,
    InvalidIQRConfigurationError,
    OutlierStructureError,
    _tolerance,
    default_domain_rules,
    flag_outliers_and_invalid_values,
)


SOURCE_COLUMNS = [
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


def _frame(row_count: int = 1) -> pd.DataFrame:
    rows = []
    for position in range(row_count):
        rows.append([
            "SYN-ID-%03d" % position,
            12,
            "Laki-laki",
            "Toba",
            "SYN-Kecamatan",
            9.0,
            76.0,
            "ASI",
            4,
            "Air PDAM",
            "Ya",
            "Ya",
            "Sudah",
            3,
            "Cair",
            "Juli",
            "90/60",
            24,
            37.0,
            98,
            "Diare",
        ])
    return pd.DataFrame(rows, columns=SOURCE_COLUMNS, dtype=object)


class FlagOutliersAndInvalidValuesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dataframe = _frame()
        self.rules = default_domain_rules()

    def _run(self, dataframe: pd.DataFrame | None = None):
        return flag_outliers_and_invalid_values(
            dataframe if dataframe is not None else self.dataframe,
            self.rules,
        )

    def test_valid_input_returns_separate_issues_and_aggregate_report(self) -> None:
        issues, report = self._run()
        self.assertEqual(list(issues.columns), ISSUE_COLUMNS)
        self.assertEqual(report["row_count"], 1)
        self.assertEqual(report["column_count"], 21)
        self.assertEqual(report["execution_status"], "success")

    def test_empty_dataframe_is_rejected(self) -> None:
        with self.assertRaises(EmptyDataFrameError):
            self._run(self.dataframe.iloc[0:0].copy())

    def test_missing_required_column_is_rejected(self) -> None:
        with self.assertRaises(OutlierStructureError):
            self._run(self.dataframe.drop(columns=["Suhu"]))

    def test_duplicate_column_names_are_rejected(self) -> None:
        duplicate = pd.concat(
            [self.dataframe, self.dataframe[["Suhu"]]],
            axis=1,
        )
        with self.assertRaises(OutlierStructureError):
            self._run(duplicate)

    def test_unexpected_column_is_rejected(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["unexpected"] = "synthetic"
        with self.assertRaises(OutlierStructureError):
            self._run(dataframe)

    def test_domain_rules_must_be_a_complete_approved_mapping(self) -> None:
        with self.assertRaises(InvalidDomainRulesError):
            flag_outliers_and_invalid_values(self.dataframe, {})

    def test_unapproved_clinical_boundary_is_rejected(self) -> None:
        rules = copy.deepcopy(self.rules)
        rules["numeric_columns"]["Suhu"]["minimum"] = 35
        with self.assertRaises(InvalidDomainRulesError):
            flag_outliers_and_invalid_values(self.dataframe, rules)

    def test_malformed_domain_rule_type_raises_specific_error(self) -> None:
        rules = copy.deepcopy(self.rules)
        rules["numeric_columns"] = np.array([1, 2])
        with self.assertRaises(InvalidDomainRulesError):
            flag_outliers_and_invalid_values(self.dataframe, rules)

    def test_wrong_iqr_multiplier_is_rejected(self) -> None:
        with self.assertRaises(InvalidIQRConfigurationError):
            flag_outliers_and_invalid_values(
                self.dataframe,
                self.rules,
                iqr_multiplier=2,
            )

    def test_wrong_quartile_interpolation_is_rejected(self) -> None:
        with self.assertRaises(InvalidIQRConfigurationError):
            flag_outliers_and_invalid_values(
                self.dataframe,
                self.rules,
                quartile_interpolation="nearest",
            )

    def test_numeric_strings_are_converted_for_analysis_only(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = pd.Series(["12"], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["valid_numeric_count"],
            1,
        )
        self.assertEqual(dataframe.loc[0, "Umur (bulan)"], "12")

    def test_literal_nan_is_a_conversion_error_not_missing(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = pd.Series(["nan"], dtype=object)
        issues, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["source_missing_count"], 0)
        self.assertEqual(age["numeric_conversion_error_count"], 1)
        self.assertIn("numeric_conversion_error", issues["issue_type"].tolist())

    def test_boolean_and_infinity_are_conversion_errors(self) -> None:
        dataframe = _frame(3)
        dataframe["Umur (bulan)"] = pd.Series(
            [True, np.inf, -np.inf],
            dtype=object,
        )
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["valid_numeric_count"], 0)
        self.assertEqual(age["numeric_conversion_error_count"], 3)

    def test_missing_values_are_excluded_from_iqr(self) -> None:
        dataframe = _frame(4)
        dataframe["Umur (bulan)"] = pd.Series([1, 2, None, 4], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["source_missing_count"], 1)
        self.assertEqual(age["valid_numeric_count"], 3)

    def test_linear_quartiles_and_iqr_formula(self) -> None:
        dataframe = _frame(4)
        dataframe["Umur (bulan)"] = pd.Series([1, 2, 3, 4], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["q1"], 1.75)
        self.assertEqual(age["q3"], 3.25)
        self.assertEqual(age["iqr"], 1.5)

    def test_lower_and_upper_bounds_follow_iqr_formula(self) -> None:
        dataframe = _frame(4)
        dataframe["Umur (bulan)"] = pd.Series([1, 2, 3, 4], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["lower_bound"], -0.5)
        self.assertEqual(age["upper_bound"], 5.5)

    def test_lower_outlier_is_flagged(self) -> None:
        dataframe = _frame(11)
        dataframe["Umur (bulan)"] = pd.Series(
            [-100, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            dtype=object,
        )
        issues, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["lower_outlier_count"],
            1,
        )
        self.assertTrue(
            (
                issues["issue_type"].eq("statistical_outlier")
                & issues["row_position"].eq(0)
            ).any()
        )

    def test_upper_outlier_is_flagged(self) -> None:
        dataframe = _frame(11)
        dataframe["Umur (bulan)"] = pd.Series(
            [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100],
            dtype=object,
        )
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["upper_outlier_count"],
            1,
        )

    def test_exact_fence_value_is_not_an_outlier(self) -> None:
        dataframe = _frame(21)
        dataframe["Umur (bulan)"] = pd.Series(
            list(range(1, 21)) + [31],
            dtype=object,
        )
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["q1"], 6)
        self.assertEqual(age["q3"], 16)
        self.assertEqual(age["upper_bound"], 31)
        self.assertEqual(age["outlier_count"], 0)

    def test_small_floating_point_boundary_error_is_tolerated(self) -> None:
        dataframe = _frame(21)
        dataframe["Umur (bulan)"] = pd.Series(
            list(range(1, 21)) + [31 + 1e-13],
            dtype=object,
        )
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["outlier_count"],
            0,
        )

    def test_material_boundary_deviation_is_still_flagged(self) -> None:
        dataframe = _frame(21)
        dataframe["Umur (bulan)"] = pd.Series(
            list(range(1, 21)) + [31.01],
            dtype=object,
        )
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["upper_outlier_count"],
            1,
        )

    def test_tolerance_scales_to_very_small_values(self) -> None:
        self.assertLess(_tolerance(1e-300, 1e-300), 1e-310)

    def test_tiny_value_fence_noise_is_tolerated(self) -> None:
        dataframe = _frame(21)
        dataframe["BB (kg)"] = pd.Series(
            [value * 1e-300 for value in range(1, 21)]
            + [31e-300 + 1e-313],
            dtype=object,
        )
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["BB (kg)"]["outlier_count"],
            0,
        )

    def test_tiny_material_fence_deviation_is_flagged(self) -> None:
        dataframe = _frame(21)
        dataframe["BB (kg)"] = pd.Series(
            [value * 1e-300 for value in range(1, 21)]
            + [31e-300 + 1e-310],
            dtype=object,
        )
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["BB (kg)"]["upper_outlier_count"],
            1,
        )

    def test_finite_values_with_overflowing_fences_are_unavailable(self) -> None:
        dataframe = _frame(2)
        dataframe["Suhu"] = pd.Series([-1e308, 1e308], dtype=object)
        original = dataframe.copy(deep=True)
        issues, report = self._run(dataframe)
        temperature = report["numeric_columns"]["Suhu"]
        self.assertEqual(temperature["valid_numeric_count"], 2)
        self.assertEqual(temperature["iqr_status"], "computation unavailable")
        self.assertIsNone(temperature["lower_bound"])
        self.assertIsNone(temperature["upper_bound"])
        self.assertIsNone(temperature["outlier_count"])
        self.assertIsNone(temperature["outlier_rate_percentage"])
        self.assertIn("iqr_computation_unavailable", issues["issue_type"].tolist())
        self.assertEqual(report["quality_status"], "FAIL")
        json.dumps(report, allow_nan=False)
        pd.testing.assert_frame_equal(dataframe, original)

    def test_all_missing_column_is_not_computable(self) -> None:
        dataframe = _frame(3)
        dataframe["Umur (bulan)"] = pd.Series([None, None, None], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["iqr_status"], "not computable")
        self.assertIsNone(age["q1"])
        self.assertIsNone(age["lower_bound"])
        self.assertEqual(age["outlier_count"], 0)

    def test_single_numeric_value_has_no_statistical_outlier(self) -> None:
        dataframe = _frame(3)
        dataframe["Umur (bulan)"] = pd.Series([12, None, None], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["iqr_status"], "insufficient sample")
        self.assertEqual(age["valid_numeric_count"], 1)
        self.assertEqual(age["outlier_count"], 0)

    def test_constant_values_with_zero_iqr_have_no_outliers(self) -> None:
        dataframe = _frame(4)
        dataframe["Umur (bulan)"] = pd.Series([12, 12, 12, 12], dtype=object)
        _, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["iqr"], 0)
        self.assertEqual(age["iqr_status"], "constant distribution")
        self.assertEqual(age["outlier_count"], 0)

    def test_varied_values_with_zero_iqr_are_only_a_warning(self) -> None:
        dataframe = _frame(5)
        dataframe["Umur (bulan)"] = pd.Series([0, 0, 0, 0, 1], dtype=object)
        issues, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["iqr"], 0)
        self.assertEqual(age["iqr_status"], "special distribution")
        self.assertEqual(age["outlier_count"], 0)
        self.assertIn("special_iqr_distribution", issues["issue_type"].tolist())

    def test_negative_age_is_a_domain_violation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = pd.Series([-1], dtype=object)
        issues, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["domain_violation_count"],
            1,
        )
        self.assertIn("domain_violation", issues["issue_type"].tolist())

    def test_fractional_age_is_a_domain_violation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = pd.Series([12.5], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Umur (bulan)"]["domain_violation_count"],
            1,
        )

    def test_age_60_is_a_warning_not_domain_violation(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Umur (bulan)"] = pd.Series([60], dtype=object)
        issues, report = self._run(dataframe)
        age = report["numeric_columns"]["Umur (bulan)"]
        self.assertEqual(age["population_boundary_warning_count"], 1)
        self.assertEqual(age["domain_violation_count"], 0)
        self.assertIn("population_boundary_pending", issues["issue_type"].tolist())

    def test_nonpositive_weight_and_height_are_domain_violations(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["BB (kg)"] = pd.Series([0], dtype=object)
        dataframe["TB (cm)"] = pd.Series([-1], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(report["numeric_columns"]["BB (kg)"]["domain_violation_count"], 1)
        self.assertEqual(report["numeric_columns"]["TB (cm)"]["domain_violation_count"], 1)

    def test_invalid_meal_and_stool_frequencies_are_domain_violations(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Frekuensi makan dalam 24 jam terakhir"] = pd.Series([1.5], dtype=object)
        dataframe["Frekuensi BAB 24 jam"] = pd.Series([-1], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(
            report["numeric_columns"]["Frekuensi makan dalam 24 jam terakhir"]["domain_violation_count"],
            1,
        )
        self.assertEqual(
            report["numeric_columns"]["Frekuensi BAB 24 jam"]["domain_violation_count"],
            1,
        )

    def test_rr_nonpositive_is_invalid_and_fractional_is_pending(self) -> None:
        dataframe = _frame(2)
        dataframe["RR"] = pd.Series([0, 22.5], dtype=object)
        issues, report = self._run(dataframe)
        rr = report["numeric_columns"]["RR"]
        self.assertEqual(rr["domain_violation_count"], 1)
        self.assertEqual(rr["conditional_dtype_pending_count"], 1)
        self.assertIn("conditional_dtype_pending", issues["issue_type"].tolist())

    def test_spo2_inclusive_boundaries_are_valid(self) -> None:
        dataframe = _frame(2)
        dataframe["SpO2"] = pd.Series([0, 100], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(report["numeric_columns"]["SpO2"]["domain_violation_count"], 0)

    def test_spo2_outside_technical_domain_is_invalid(self) -> None:
        dataframe = _frame(2)
        dataframe["SpO2"] = pd.Series([-0.01, 100.01], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(report["numeric_columns"]["SpO2"]["domain_violation_count"], 2)

    def test_valid_td_format_is_accepted(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["TD"] = pd.Series(["120/80"], dtype=object)
        issues, report = self._run(dataframe)
        self.assertEqual(report["invalid_composite_format_counts"]["TD"], 0)
        self.assertNotIn("invalid_composite_format", issues["issue_type"].tolist())

    def test_invalid_td_format_is_reported(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["TD"] = pd.Series(["120//80"], dtype=object)
        issues, report = self._run(dataframe)
        self.assertEqual(report["invalid_composite_format_counts"]["TD"], 1)
        self.assertIn("invalid_composite_format", issues["issue_type"].tolist())

    def test_missing_td_is_allowed(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["TD"] = pd.Series([None], dtype=object)
        issues, report = self._run(dataframe)
        self.assertEqual(report["invalid_composite_format_counts"]["TD"], 0)
        self.assertNotIn("required_value_missing", issues["issue_type"].tolist())

    def test_missing_required_id_and_target_are_reported(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "ID BALITA"] = None
        dataframe.loc[0, "Status Diare"] = None
        issues, report = self._run(dataframe)
        self.assertEqual(
            report["issue_counts_by_type"]["required_value_missing"],
            2,
        )
        self.assertEqual(report["quality_status"], "FAIL")
        self.assertEqual(
            set(
                issues.loc[
                    issues["issue_type"].eq("required_value_missing"),
                    "column_name",
                ]
            ),
            {"ID BALITA", "Status Diare"},
        )

    def test_statistical_outlier_is_not_a_domain_violation(self) -> None:
        dataframe = _frame(11)
        dataframe["BB (kg)"] = pd.Series(
            [9, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 9.9, 100],
            dtype=object,
        )
        _, report = self._run(dataframe)
        weight = report["numeric_columns"]["BB (kg)"]
        self.assertEqual(weight["outlier_count"], 1)
        self.assertEqual(weight["domain_violation_count"], 0)

    def test_multiple_issue_events_reconcile_unique_cells_and_rows(self) -> None:
        dataframe = _frame(11)
        dataframe["BB (kg)"] = pd.Series(
            [9, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 9.9, 100],
            dtype=object,
        )
        dataframe.loc[10, "SpO2"] = 101
        issues, report = self._run(dataframe)
        self.assertGreater(report["total_issue_events"], report["distinct_affected_cell_count"])
        self.assertGreaterEqual(report["distinct_affected_observation_count"], 1)
        self.assertEqual(
            report["total_issue_events"],
            len(issues),
        )

    def test_issue_table_uses_stable_row_positions_not_dataframe_index(self) -> None:
        dataframe = _frame(11)
        dataframe.index = list(range(100, 111))
        dataframe["SpO2"] = pd.Series(
            [98] * 10 + [101],
            index=dataframe.index,
            dtype=object,
        )
        issues, _ = self._run(dataframe)
        row_issue = issues.loc[issues["issue_type"].eq("domain_violation")]
        self.assertIn(10, row_issue["row_position"].tolist())
        self.assertNotIn(110, row_issue["row_position"].tolist())

    def test_input_dataframe_is_not_mutated_or_extended(self) -> None:
        original = self.dataframe.copy(deep=True)
        _, report = self._run()
        pd.testing.assert_frame_equal(self.dataframe, original)
        self.assertEqual(list(self.dataframe.columns), SOURCE_COLUMNS)
        self.assertEqual(report["changed_cell_count"], 0)
        self.assertEqual(report["rows_removed"], 0)
        self.assertEqual(report["data_retention_percentage"], 100)

    def test_report_is_json_serializable_without_nan_or_infinity(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Suhu"] = pd.Series([None], dtype=object)
        _, report = self._run(dataframe)
        serialized = json.dumps(report, allow_nan=False)
        self.assertNotIn("NaN", serialized)
        self.assertNotIn("Infinity", serialized)

    def test_public_report_contains_no_patient_values(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe.loc[0, "ID BALITA"] = "SYNTHETIC-PRIVATE-ID"
        dataframe.loc[0, "Kabupaten"] = "SYNTHETIC-PRIVATE-LOCATION"
        _, report = self._run(dataframe)
        self.assertNotIn("SYNTHETIC-PRIVATE-ID", repr(report))
        self.assertNotIn("SYNTHETIC-PRIVATE-LOCATION", repr(report))

    def test_dataset_size_can_differ_from_official_baseline(self) -> None:
        _, report = self._run(_frame(2))
        self.assertEqual(report["row_count"], 2)

    def test_report_separates_execution_and_quality_status(self) -> None:
        dataframe = self.dataframe.copy()
        dataframe["Status Diare"] = pd.Series([None], dtype=object)
        _, report = self._run(dataframe)
        self.assertEqual(report["execution_status"], "success")
        self.assertEqual(report["quality_status"], "FAIL")

    def test_pending_clinical_rules_are_reported_not_enforced(self) -> None:
        _, report = self._run()
        self.assertEqual(report["domain_violation_counts"]["Suhu"], 0)
        self.assertEqual(report["invalid_composite_format_counts"]["TD"], 0)
        self.assertGreaterEqual(
            report["issue_counts_by_type"]["clinical_rule_pending"],
            2,
        )
        self.assertTrue(report["pending_decisions"])


if __name__ == "__main__":
    unittest.main()
