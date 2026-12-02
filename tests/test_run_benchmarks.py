import csv
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from scooter_rebalance.run_benchmarks import main


_CASE = Path(__file__).parent / "fixtures" / "edge_closure_detour.json"


class BenchmarkRunnerTests(unittest.TestCase):
    def _run_in_temp(self, directory, *, include_broken_case=False):
        case_id = "edge_closure_detour"
        (directory / "control.json").write_bytes(_CASE.read_bytes())
        cases = [{"id": case_id, "file": "control.json"}]
        if include_broken_case:
            (directory / "broken.json").write_text("{", encoding="utf-8")
            cases.insert(0, {"id": "broken", "file": "broken.json"})
        (directory / "manifest.json").write_text(
            json.dumps({"version": 2, "total_cases": len(cases), "cases": cases}), encoding="utf-8",
        )
        (directory / "benchmark.py").write_text(
            "def evaluate(case, solution):\n"
            "    stops = solution['routes'][0]['stops']\n"
            "    assert stops[0]['edge_ids'] == []\n"
            "    assert stops[1]['edge_ids'] == ['A_X', 'X_C', 'C_D']\n"
            "    return {'complete': True, 'final_stock': {'a': 0, 'b': 0, 'd': 150},\n"
            "            'distance_km': 4.9, 'makespan_minutes': 8}\n",
            encoding="utf-8",
        )
        report_path = directory / "report.csv"
        with redirect_stdout(io.StringIO()):
            code = main([
                "--benchmark-dir", str(directory), "--output", str(report_path),
                "--solutions-dir", str(directory / "solutions"),
            ])
        with report_path.open(encoding="utf-8", newline="") as report:
            return code, list(csv.DictReader(report))

    def test_exports_the_verified_plan_and_records_the_selected_strategy(self):
        with TemporaryDirectory() as folder:
            directory = Path(folder)
            code, rows = self._run_in_temp(directory)
            self.assertEqual(code, 0)
            self.assertEqual([row["method"] for row in rows], ["distance", "earliest", "selected"])
            self.assertTrue(all(row["status"] == "ok" for row in rows))
            self.assertEqual(rows[-1]["selected_from"], "distance")
            selected = directory / "solutions" / "edge_closure_detour.selected.json"
            self.assertTrue(selected.is_file())

    def test_reports_a_broken_case_and_still_checks_the_remaining_cases(self):
        with TemporaryDirectory() as folder:
            code, rows = self._run_in_temp(Path(folder), include_broken_case=True)
            self.assertEqual(code, 1)
            self.assertEqual([row["status"] for row in rows[:3]], ["error", "error", "error"])
            self.assertEqual([row["status"] for row in rows[3:]], ["ok", "ok", "ok"])

    def test_reports_evaluator_error_and_selects_the_other_verified_strategy(self):
        verified = {
            "complete": True,
            "final_stock": {"a": 0, "b": 0, "d": 150},
            "distance_km": 4.9,
            "makespan_minutes": 8,
        }
        evaluate = Mock(side_effect=[AssertionError(), verified])
        with TemporaryDirectory() as folder, patch(
            "scooter_rebalance.run_benchmarks._load_evaluator", return_value=evaluate,
        ):
            directory = Path(folder)
            code, rows = self._run_in_temp(directory)
            solutions = directory / "solutions"
            self.assertTrue((solutions / "edge_closure_detour.selected.json").is_file())
            self.assertFalse((solutions / "edge_closure_detour.distance.json").exists())

        self.assertEqual(code, 1)
        self.assertEqual([row["status"] for row in rows], ["error", "ok", "ok"])
        self.assertEqual(rows[0]["error"], "AssertionError")
        self.assertEqual(rows[-1]["selected_from"], "earliest")
