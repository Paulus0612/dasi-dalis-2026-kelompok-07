import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd

import app.preprocessing.run_pipeline as pipeline


class PreprocessingPipelineTests(unittest.TestCase):
    def test_exports_synthetic_data_to_csv_xlsx_and_json(self):
        dataframe = pd.DataFrame(
            {
                "ID BALITA": pd.Series(["ANK0001", "ANK0002"], dtype="string"),
                "TD": [pd.NA, "120/80"],
            }
        )
        load_metadata = {
            "missing_normalization_counts": {"total_cells_normalized": 1}
        }
        cleaning_audit = {
            "imputation_performed": False,
            "actual_changed_cell_count": 0,
        }
        standardization_audit = {
            "actual_changed_cell_count": 0,
            "pending_mapping_observation_count": 0,
        }

        with TemporaryDirectory() as temporary_directory:
            output_dir = Path(temporary_directory)
            csv_path = output_dir / "result.csv"
            xlsx_path = output_dir / "result.xlsx"
            summary_path = output_dir / "summary.json"
            with (
                patch.object(pipeline, "CSV_OUTPUT_PATH", csv_path),
                patch.object(pipeline, "XLSX_OUTPUT_PATH", xlsx_path),
                patch.object(pipeline, "SUMMARY_OUTPUT_PATH", summary_path),
                patch.object(
                    pipeline,
                    "load_workbook",
                    return_value=(dataframe, load_metadata, "synthetic-hash"),
                ) as load_workbook,
                patch.object(pipeline, "classify_columns", return_value=({}, {})),
                patch.object(pipeline, "profile_dataset", return_value={}),
                patch.object(
                    pipeline,
                    "verify_integrity",
                    return_value={"technical_integrity_status": "PASS"},
                ),
                patch.object(
                    pipeline,
                    "clean_representations",
                    return_value=(dataframe.copy(), cleaning_audit),
                ),
                patch.object(
                    pipeline,
                    "standardize_categories",
                    return_value=(dataframe.copy(), standardization_audit),
                ),
            ):
                result = pipeline.main()

            self.assertTrue(csv_path.is_file())
            self.assertTrue(xlsx_path.is_file())
            self.assertTrue(summary_path.is_file())
            exported_csv = pd.read_csv(
                csv_path,
                encoding="utf-8-sig",
                dtype={"ID BALITA": "string"},
            )
            self.assertEqual(exported_csv.shape, (2, 2))
            self.assertEqual(exported_csv["ID BALITA"].tolist(), ["ANK0001", "ANK0002"])
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertEqual(summary["jumlah_baris"], 2)
            self.assertEqual(summary["jumlah_kolom"], 2)
            self.assertEqual(summary["missing_per_kolom"]["TD"], 1)
            self.assertEqual(summary["schema_version"], "1.2.0")
            self.assertEqual(result["source_sha256"], "synthetic-hash")
            load_workbook.assert_called_once()


if __name__ == "__main__":
    unittest.main()
