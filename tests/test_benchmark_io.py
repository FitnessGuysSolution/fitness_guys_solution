"""Test benchmark v2 validation and export through the simulation."""

from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scooter_rebalance.benchmark_io import load_case, parse_case, to_benchmark_solution
from scooter_rebalance.models import Trip
from scooter_rebalance.routing import AStarRouter
from scooter_rebalance.simulation import simulate


FIXTURE = Path(__file__).with_name("fixtures") / "edge_closure_detour.json"


class BenchmarkIOTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_loads_control_case_with_and_without_bom(self):
        case = load_case(FIXTURE)
        self.assertEqual(case.id, "edge_closure_detour")
        self.assertEqual(case.stations["a"].node_id, "A")
        self.assertIsNone(case.nodes["A"].x_km)
        self.assertEqual(case.edges["X_D"].travel_minutes["evening"], 10)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            path.write_text(json.dumps(self.raw), encoding="utf-8-sig")
            self.assertEqual(load_case(str(path)), case)

    def test_preserves_precision_and_sorts_closures(self):
        self.raw["events"] = [
            {"at_minute": 4.123456789, "edge_ids": ["X_D"]},
            {"at_minute": 1.000000001, "edge_ids": ["D_X"]},
        ]
        self.raw["edges"][0]["travel_minutes"]["morning"] = 2.123456789
        case = parse_case(self.raw)
        self.assertEqual([event.at_minute for event in case.events], [1.000000001, 4.123456789])
        self.raw["edges"][0]["travel_minutes"]["morning"] = 3
        self.assertEqual(case.edges["A_X"].travel_minutes["morning"], 2.123456789)

    def test_rejects_invalid_fields_and_references(self):
        for collection, field, value, message in (
            (None, "version", 1, "version"),
            (None, "deadline_minutes", 181, "deadline_minutes"),
            ("nodes", "id", "B", "duplicate ID"),
            ("stations", "node_id", "missing", "node_id.*missing"),
            ("stations", "target", 1, "stations.target"),
            ("edges", "from", "missing", "from.*missing"),
            ("edges", "distance_km", float("inf"), "distance_km"),
            ("edges", "travel_minutes", {"morning": 2}, "travel_minutes"),
            ("trucks", "start_node_id", "missing", "start_node_id.*missing"),
            ("trucks", "capacity", 9, "capacity"),
            ("trucks", "initial_load", 1, "initial_load"),
            ("events", "edge_ids", ["missing"], "edge_ids.*missing"),
            ("events", "edge_ids", ["X_D", "X_D"], "edge_ids.*duplicates"),
            ("events", "at_minute", 180, "at_minute"),
        ):
            with self.subTest(collection=collection, field=field, value=value):
                raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
                item = raw if collection is None else raw[collection][0]
                item[field] = value
                with self.assertRaisesRegex(ValueError, message):
                    parse_case(raw)

    def test_exports_the_driven_detour_and_empty_pickup_legs(self):
        case = parse_case(self.raw)
        plan = {"v0": (Trip("a", "d", 6),), "v1": (Trip("b", "d", 6),)}
        result = simulate(case, plan, AStarRouter(case).find_path)
        self.assertTrue(result.complete)
        self.assertAlmostEqual(result.distance_km, 4.9)
        self.assertEqual(result.makespan_minutes, 8.0)
        self.assertEqual(result.traces["v0"].reroutes[0].node_id, "X")
        traces = dict(reversed(tuple(result.traces.items())))
        self.assertEqual(to_benchmark_solution(replace(result, traces=traces)), {
            "routes": [
                {"truck_id": "v0", "stops": [
                    {"station_id": "a", "pickup": 6, "drop": 0, "edge_ids": []},
                    {"station_id": "d", "pickup": 0, "drop": 6, "edge_ids": ["A_X", "X_C", "C_D"]},
                ]},
                {"truck_id": "v1", "stops": [
                    {"station_id": "b", "pickup": 6, "drop": 0, "edge_ids": []},
                    {"station_id": "d", "pickup": 0, "drop": 6, "edge_ids": ["B_D"]},
                ]},
            ]
        })

    def test_rejects_incomplete_result(self):
        case = parse_case(self.raw)
        result = simulate(case, {}, AStarRouter(case).find_path)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            to_benchmark_solution(result)
