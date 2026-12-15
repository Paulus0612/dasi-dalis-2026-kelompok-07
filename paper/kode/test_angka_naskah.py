import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("angka_naskah.py")
SPEC = importlib.util.spec_from_file_location("angka_naskah", MODULE_PATH)
angka_naskah = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(angka_naskah)


class AngkaNaskahTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pd, _, _, _, cls.stats = angka_naskah.load_dependencies()

    def test_missing_values_include_blank_and_whitespace(self):
        values = self.pd.Series(["", "  ", None, "valid"], dtype="string")
        self.assertEqual(
            angka_naskah.missing_mask(values).tolist(),
            [True, True, True, False],
        )

    def test_age_boundaries_and_invalid_values(self):
        values = self.pd.Series(
            ["0", "5", "6", "11", "12", "23", "24", "35", "36", "47",
             "48", "59", "60", "61", "-1", "1.5", ""],
            dtype="string",
        )
        labels, _, valid = angka_naskah.age_groups(self.pd, values)
        self.assertEqual(
            labels.iloc[:14].tolist(),
            [
                "0–5 bulan",
                "0–5 bulan",
                "6–11 bulan",
                "6–11 bulan",
                "12–23 bulan",
                "12–23 bulan",
                "24–35 bulan",
                "24–35 bulan",
                "36–47 bulan",
                "36–47 bulan",
                "48–59 bulan",
                "48–59 bulan",
                "60 bulan (NEEDS CONFIRMATION)",
                ">60 bulan (perlu verifikasi)",
            ],
        )
        self.assertEqual(labels.iloc[14], "Umur tidak valid")
        self.assertEqual(labels.iloc[15], "Umur tidak valid")
        self.assertEqual(labels.iloc[16], "Umur missing")
        self.assertEqual(valid.tolist(), [True] * 14 + [False] * 3)

    def test_factor_percentages_use_valid_category_denominator(self):
        pd = self.pd
        statuses = ["Diare"] * 10 + ["Tidak Diare"] * 10
        statuses += ["Diare"] * 10 + ["Tidak Diare"] * 10 + [pd.NA] * 5
        factor = ["A"] * 20 + ["B"] * 20 + ["A"] * 5
        frame = pd.DataFrame(
            {column: factor for column in angka_naskah.ANALYSIS_COLUMNS}
        )
        frame["Status Diare"] = statuses
        rows = angka_naskah.factor_rows(pd, self.stats, frame, "hash", "test")
        category = rows.loc[
            (rows["variabel"] == "Sumber Air")
            & (rows["jenis_baris"] == "kategori")
            & (rows["kategori"] == "A")
        ].iloc[0]
        self.assertEqual(category["penyebut_persentase"], 20)
        self.assertEqual(category["persentase_diare"], 50)
        self.assertEqual(category["persentase_tidak_diare"], 50)
        test = rows.loc[
            (rows["variabel"] == "Sumber Air")
            & (rows["jenis_baris"] == "uji_asosiasi")
        ].iloc[0]
        self.assertEqual(test["n_uji_valid"], 40)

    def test_small_age_group_withholds_distribution_and_statistics(self):
        pd = self.pd
        frame = pd.DataFrame(
            {
                column: ["common"] * 8
                for column in angka_naskah.ANALYSIS_COLUMNS
            }
        )
        frame["Umur (bulan)"] = ["2"] + ["12"] * 7
        age_labels, age_numeric, age_valid = angka_naskah.age_groups(
            pd, frame["Umur (bulan)"]
        )
        rows = angka_naskah.characteristic_rows(
            pd, frame, "hash", "test", age_labels, age_numeric, age_valid, 1
        )
        age_rows = rows.loc[rows["variabel"] == "Umur (bulan)"]
        distribution = age_rows.loc[
            age_rows["jenis_baris"] == "distribusi_kelompok_umur"
        ]
        statistics = age_rows.loc[age_rows["jenis_baris"] == "statistik_numerik"]
        self.assertEqual(len(distribution), 1)
        self.assertIn("disembunyikan", distribution.iloc[0]["kategori"])
        self.assertTrue(distribution["jumlah_observasi"].isna().all())
        self.assertEqual(len(statistics), 1)
        self.assertTrue(statistics["nilai_statistik"].isna().all())

    def test_small_missing_count_withholds_related_distribution(self):
        pd = self.pd
        frame = pd.DataFrame(
            {
                column: ["common"] * 8
                for column in angka_naskah.ANALYSIS_COLUMNS
            }
        )
        frame["Umur (bulan)"] = ["12"] * 8
        frame["Jenis Kelamin"] = ["A"] * 7 + [pd.NA]
        age_labels, age_numeric, age_valid = angka_naskah.age_groups(
            pd, frame["Umur (bulan)"]
        )
        rows = angka_naskah.characteristic_rows(
            pd, frame, "hash", "test", age_labels, age_numeric, age_valid, 1
        )
        gender_rows = rows.loc[rows["variabel"] == "Jenis Kelamin"]
        distribution = gender_rows.loc[
            gender_rows["jenis_baris"] == "distribusi_kategori"
        ]
        missing = gender_rows.loc[gender_rows["jenis_baris"] == "missing_values"]
        self.assertEqual(len(distribution), 1)
        self.assertIn("disembunyikan", distribution.iloc[0]["kategori"])
        self.assertTrue(distribution["jumlah_observasi"].isna().all())
        self.assertEqual(missing.iloc[0]["jumlah_missing_values"], "SUPPRESSED (privasi)")

    def test_small_cross_tab_cell_withholds_all_factor_numbers(self):
        pd = self.pd
        statuses = ["Diare"] * 10 + ["Tidak Diare"] + ["Diare"] * 10
        statuses += ["Tidak Diare"] * 10
        frame = pd.DataFrame(
            {
                column: ["common"] * len(statuses)
                for column in angka_naskah.ANALYSIS_COLUMNS
            }
        )
        frame["Status Diare"] = statuses
        frame["Sumber Air"] = ["A"] * 11 + ["B"] * 20
        rows = angka_naskah.factor_rows(pd, self.stats, frame, "hash", "test")
        withheld = rows.loc[rows["variabel"] == "Sumber Air"]
        numeric_columns = [
            "jumlah_observasi_valid",
            "jumlah_diare",
            "jumlah_tidak_diare",
            "jumlah_target_tidak_valid",
            "penyebut_persentase",
            "persentase_diare",
            "persentase_tidak_diare",
            "statistik_uji",
            "p_value",
            "n_uji_valid",
            "minimum_expected_frequency",
            "proporsi_expected_di_bawah_5",
        ]
        self.assertTrue(withheld[numeric_columns].isna().all().all())

    def test_small_factor_missing_withholds_all_factor_numbers(self):
        pd = self.pd
        statuses = ["Diare"] * 10 + ["Tidak Diare"] * 10
        frame = pd.DataFrame(
            {
                column: ["common"] * 20
                for column in angka_naskah.ANALYSIS_COLUMNS
            }
        )
        frame["Status Diare"] = statuses
        frame["Sumber Air"] = ["A"] * 19 + [pd.NA]
        rows = angka_naskah.factor_rows(pd, self.stats, frame, "hash", "test")
        withheld = rows.loc[rows["variabel"] == "Sumber Air"]
        numeric_columns = [
            "jumlah_observasi_valid",
            "jumlah_diare",
            "jumlah_tidak_diare",
            "jumlah_target_tidak_valid",
            "penyebut_persentase",
            "persentase_diare",
            "persentase_tidak_diare",
            "statistik_uji",
            "p_value",
            "n_uji_valid",
            "minimum_expected_frequency",
            "proporsi_expected_di_bawah_5",
        ]
        self.assertTrue(withheld[numeric_columns].isna().all().all())

    def test_zero_denominator_skips_inference(self):
        empty = self.pd.DataFrame(columns=["Diare", "Tidak Diare"])
        result = angka_naskah.run_association_test(self.stats, empty)
        self.assertEqual(result["metode_uji"], "Tidak dilakukan")
        self.assertIsNone(result["p_value"])

    def test_age_categories_are_ordered_chronologically(self):
        ordered = angka_naskah.ordered_age_categories(
            ["48–59 bulan", "6–11 bulan", "0–5 bulan", "24–35 bulan"]
        )
        self.assertEqual(
            ordered,
            ["0–5 bulan", "6–11 bulan", "24–35 bulan", "48–59 bulan"],
        )

    def test_association_method_selection_and_p_values(self):
        pd = self.pd
        pearson = angka_naskah.run_association_test(
            self.stats,
            pd.DataFrame([[40, 20], [20, 40]], columns=["Diare", "Tidak Diare"]),
        )
        self.assertEqual(pearson["metode_uji"], "Chi-square Pearson")
        self.assertGreaterEqual(pearson["p_value"], 0)
        self.assertLessEqual(pearson["p_value"], 1)

        fisher = angka_naskah.run_association_test(
            self.stats,
            pd.DataFrame([[1, 9], [8, 2]], columns=["Diare", "Tidak Diare"]),
        )
        self.assertEqual(fisher["metode_uji"], "Fisher Exact (2x2)")
        self.assertGreaterEqual(fisher["p_value"], 0)
        self.assertLessEqual(fisher["p_value"], 1)

        sparse = angka_naskah.run_association_test(
            self.stats,
            pd.DataFrame(
                [[1, 9], [8, 2], [4, 6]],
                columns=["Diare", "Tidak Diare"],
            ),
        )
        self.assertEqual(
            sparse["metode_uji"], "Chi-square dengan p-value Monte Carlo"
        )
        self.assertGreaterEqual(sparse["p_value"], 0)
        self.assertLessEqual(sparse["p_value"], 1)

    def test_suppression_hides_small_and_complementary_categories(self):
        counts = self.pd.Series({"rare": 2, "middle": 8, "largest": 10})
        hidden = angka_naskah.suppress_categories(counts, 5)
        self.assertEqual(hidden, {"rare", "largest"})

    def test_model_table_output_matches_oof_json(self):
        metrics, metadata = angka_naskah.load_model_results()
        output = angka_naskah.format_model_tables(metrics)

        self.assertEqual(metrics["dataset_sha256"], metadata["dataset_sha256"])
        self.assertIn(
            f"Tabel 3. Metrik OOF {metadata['best_model_name']}",
            output,
        )
        for class_name, class_metrics in metrics["metrics_per_class"].items():
            expected = " | ".join(
                angka_naskah.format_indonesian_number(class_metrics[key])
                for key in (
                    "recall",
                    "precision",
                    "f1",
                    "roc_auc",
                    "average_precision",
                )
            )
            self.assertIn(f"{class_name} | {expected}", output)

        matrix = metrics["confusion_matrix"]["matrix"]
        expected_matrix = (
            "Aktual Diare | "
            + " | ".join(
                angka_naskah.format_indonesian_number(value)
                for value in matrix[0]
            )
            + "\nAktual Tidak Diare | "
            + " | ".join(
                angka_naskah.format_indonesian_number(value)
                for value in matrix[1]
            )
        )
        self.assertIn("Tabel 4. Confusion matrix OOF", output)
        self.assertIn(expected_matrix, output)

    def test_model_results_reject_dataset_hash_mismatch(self):
        with patch.object(angka_naskah, "sha256_file", return_value="hash-berbeda"):
            with self.assertRaisesRegex(ValueError, "Hash dataset"):
                angka_naskah.load_model_results()

    def test_bh_matches_known_example_and_preserves_order(self):
        p = [0.04, 0.01, 0.03, 0.002]
        expected = [0.04, 0.02, 0.04, 0.008]
        for actual, reference in zip(angka_naskah.benjamini_hochberg(p), expected):
            self.assertAlmostEqual(actual, reference)
        reference = self.stats.false_discovery_control(p, method="bh")
        for actual, expected in zip(angka_naskah.benjamini_hochberg(p), reference):
            self.assertAlmostEqual(actual, expected)

    def test_bh_missing_and_private_slots_are_conservative(self):
        p = [0.01, None, 0.04, None, None]
        corrected = angka_naskah.benjamini_hochberg(p)
        self.assertAlmostEqual(corrected[0], 0.05)
        self.assertAlmostEqual(corrected[2], 0.10)
        self.assertIsNone(corrected[1])
        self.assertIsNone(corrected[3])
        self.assertIsNone(corrected[4])
        self.assertEqual(angka_naskah.benjamini_hochberg([None] * 5), [None] * 5)

    def test_bh_empty_ties_bounds_and_invalid(self):
        self.assertEqual(angka_naskah.benjamini_hochberg([]), [])
        self.assertEqual(angka_naskah.benjamini_hochberg([0.0, 1.0]), [0.0, 1.0])
        for q in angka_naskah.benjamini_hochberg([.01, .01, 1.0])[:2]:
            self.assertAlmostEqual(q, .015)
        for invalid in (float("nan"), float("inf"), -.1, 1.1):
            with self.assertRaises(ValueError):
                angka_naskah.benjamini_hochberg([invalid])

    def test_bh_applied_once_per_factor_and_private_fields_remain_blank(self):
        pd = self.pd
        frame = pd.DataFrame({c: ["A"] * 40 + ["B"] * 40
                              for c in angka_naskah.ANALYSIS_COLUMNS})
        frame["Status Diare"] = (["Diare"] * 30 + ["Tidak Diare"] * 10
                                 + ["Diare"] * 10 + ["Tidak Diare"] * 30)
        frame["Sumber Air"] = ["rare"] + ["common"] * 79
        rows = angka_naskah.factor_rows(pd, self.stats, frame, "hash", "test")
        tests = rows.loc[rows["jenis_baris"] == "uji_asosiasi"]
        self.assertEqual(tests["variabel"].tolist(), list(angka_naskah.FACTOR_COLUMNS))
        private = tests.loc[tests["variabel"] == "Sumber Air"]
        self.assertTrue(private[["p_value", "p_value_bh", "jumlah_uji_bh",
                                 "keputusan_bh", "cramers_v"]].isna().all().all())
        public = tests.loc[tests["p_value"].notna()]
        self.assertEqual(len(public), 4)
        self.assertTrue(public["jumlah_uji_bh"].eq(5).all())
        self.assertTrue((public["p_value_bh"] >= public["p_value"]).all())
        self.assertTrue(public["cramers_v"].between(0, 1).all())
        self.assertTrue(rows.loc[rows["jenis_baris"] != "uji_asosiasi", "p_value_bh"].isna().all())

    def test_zero_cells_and_small_complement_are_withheld(self):
        pd = self.pd
        frame = pd.DataFrame({c: ["A"] * 20 + ["B"] * 20
                              for c in angka_naskah.ANALYSIS_COLUMNS})
        frame["Status Diare"] = ["Diare"] * 10 + ["Tidak Diare"] * 10 + ["Diare"] * 10 + ["Tidak Diare"] * 10
        frame["Sumber Air"] = ["A"] * 10 + ["B"] * 30
        # Five missing values overall, but one is in the Diare class.
        frame.loc[[0, 10, 11, 12, 13], "Cuci tangan"] = pd.NA
        rows = angka_naskah.factor_rows(pd, self.stats, frame, "hash", "test")
        withheld = rows.loc[rows["variabel"].isin(["Sumber Air", "Cuci tangan"])]
        self.assertTrue(withheld[["jumlah_diare", "jumlah_tidak_diare", "p_value",
                                  "p_value_bh", "cramers_v"]].isna().all().all())

    def test_model_counts_and_oof_metrics_consistency(self):
        pd = self.pd
        metadata = {"n_rows": 40, "class_counts": {"Diare": 20, "Tidak Diare": 20}}
        metrics = {"confusion_matrix": {"labels": ["Diare", "Tidak Diare"],
                    "matrix": [[15, 5], [5, 15]]},
                   "metrics_per_class": {label: {"recall": .75, "precision": .75, "f1": .75}
                                         for label in angka_naskah.STATUS_LABELS}}
        frame = pd.DataFrame({"Status Diare": ["Diare"] * 20 + ["Tidak Diare"] * 20})
        angka_naskah.validate_model_counts(frame, metrics, metadata)
        bad = copy.deepcopy(metrics)
        bad["metrics_per_class"]["Diare"]["recall"] = 0.8
        with self.assertRaisesRegex(ValueError, "Metrik OOF"):
            angka_naskah.validate_model_counts(frame, bad, metadata)
        bad = copy.deepcopy(metrics)
        bad["confusion_matrix"]["matrix"][0][0] += 1
        with self.assertRaisesRegex(ValueError, "Total confusion matrix"):
            angka_naskah.validate_model_counts(frame, bad, metadata)
        frame.loc[0, "Status Diare"] = pd.NA
        with self.assertRaisesRegex(ValueError, "Label target"):
            angka_naskah.validate_model_counts(frame, metrics, metadata)

    def test_nested_hash_and_fold_summaries(self):
        meta = {"best_metrics_by_model": {"Example": {}}}
        model = {"f1_macro": {"mean": .5, "std": .25}, "Diare": {}, "Tidak Diare": {},
                 "outer_folds": [{"fold": 1, "metrics": {"f1_macro": .25}},
                                 {"fold": 2, "metrics": {"f1_macro": .75}}]}
        nested = {"dataset_sha256": "hash", "outer_cv": {"n_splits": 2},
                  "metrics_by_model": {"Example": model}}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "nested.json"
            path.write_text(json.dumps(nested), encoding="utf-8")
            with patch.object(angka_naskah, "NESTED_CV_PATH", path):
                self.assertEqual(angka_naskah.load_nested_results("hash", meta), nested)
                with self.assertRaisesRegex(ValueError, "Hash dataset"):
                    angka_naskah.load_nested_results("different", meta)
                model["f1_macro"]["mean"] = .6
                path.write_text(json.dumps(nested), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Ringkasan nested CV"):
                    angka_naskah.load_nested_results("hash", meta)

if __name__ == "__main__":
    unittest.main()
