import io
import unittest
from contextlib import redirect_stderr
from dataclasses import replace
from unittest.mock import patch

from participant3_support import load_components
from scooter_rebalance import demo, demo_view

models, _, simulation = load_components()


def _control_case(*, event_minute=1, closed=("X_D", "D_X"), deadline=180):
    roads = {
        "A_X": ("A", "X", 1.0, 2),
        "X_D": ("X", "D", 1.0, 2),
        "X_C": ("X", "C", 1.2, 3),
        "C_D": ("C", "D", 1.2, 3),
        "B_D": ("B", "D", 1.5, 3),
        "D_X": ("D", "X", 1.0, 2),
    }
    nodes = {n: models.Node(n, None, None) for n in "ABCDX"}
    edges = {
        eid: models.Edge(eid, src, dst, distance, {"morning": minutes})
        for eid, (src, dst, distance, minutes) in roads.items()
    }
    stations = {
        "a": models.Station("a", "A", 6, 0),
        "b": models.Station("b", "B", 6, 0),
        "d": models.Station("d", "D", 138, 150),
    }
    trucks = {tid: models.Truck(tid, start, 10, 0) for tid, start in (("v0", "A"), ("v1", "B"))}
    return models.Case(
        "edge_closure_detour",
        "edge",
        "morning",
        deadline,
        nodes,
        edges,
        stations,
        trucks,
        (models.ClosureEvent(event_minute, closed),),
    )


def _control_paths(case):
    options = {
        ("A", "D"): (("A_X", "X_D"), ("A_X", "X_C", "C_D")),
        ("X", "D"): (("X_D",), ("X_C", "C_D")),
        ("B", "D"): (("B_D",),),
    }

    def find_path(start, goal, closed):
        if start == goal:
            return models.PathResult((), 0.0, 0.0)
        for option in options.get((start, goal), ()):
            if closed.isdisjoint(option):
                return models.PathResult(
                    option,
                    sum(case.edges[e].travel_minutes[case.period] for e in option),
                    sum(case.edges[e].distance_km for e in option),
                )
        return None

    return find_path


def _fixed_plan():
    return {
        "v0": (models.Trip("a", "d", 6),),
        "v1": (models.Trip("b", "d", 6),),
    }


class DemoDisplayTests(unittest.TestCase):
    def test_playback_rewinds_closures_activity_and_final_metrics(self):
        case = _control_case()

        def simulator():
            return simulation.Simulator(case, _fixed_plan(), _control_paths(case))

        playback = demo.Playback(case, simulator())
        self.assertFalse(playback.can_go_back)
        playback.previous_step()
        playback.step()
        before_closure = playback.frame, playback.activity
        closure_events = playback.step()
        after_closure = playback.frame, playback.activity
        self.assertIn("X_D", playback.frame.closed_edge_ids)

        playback.previous_step()
        self.assertEqual((playback.frame, playback.activity), before_closure)
        self.assertFalse(playback.frame.closed_edge_ids)
        self.assertEqual(playback.step(), closure_events)
        self.assertEqual((playback.frame, playback.activity), after_closure)

        while not playback.done:
            playback.step()
        result, activity = playback.result, playback.activity
        self.assertTrue(result.complete)
        playback.previous_step()
        self.assertFalse(playback.done)
        self.assertIsNone(playback.result)
        playback.step()
        self.assertEqual((playback.result, playback.activity), (result, activity))

        playback.reset(simulator())
        self.assertFalse(playback.can_go_back)
        self.assertEqual(len(playback.activity), 1)

    def test_map_highlights_the_active_edge_and_remaining_route(self):
        case = _control_case()
        sim = simulation.Simulator(case, _fixed_plan(), _control_paths(case))
        sim.step()
        sim.step()
        frame = sim.step()
        self.assertEqual(demo_view.van_route_edges(frame.trucks["v0"]), ("X_C", "C_D"))

    def test_startup_error_is_not_treated_as_missing_tk(self):
        with patch.object(demo, "launch_tk_demo", side_effect=ValueError("drawing failed")):
            with self.assertRaisesRegex(ValueError, "drawing failed"):
                demo.main(["--reference-plan"])

    def test_missing_case_is_reported_by_the_cli(self):
        with redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as result:
            demo.main(["--case", "nonexistent-case.json", "--text"])
        self.assertEqual(result.exception.code, 2)
        self.assertIn("nonexistent-case.json", stderr.getvalue())

    def test_edge_closure_detour_text_and_layout(self):
        case = _control_case()
        sim = simulation.Simulator(case, _fixed_plan(), _control_paths(case))
        buf = io.StringIO()
        res = demo.run_text_demo(case, sim, out_stream=buf)
        output = buf.getvalue()

        self.assertTrue(res.complete)
        self.assertAlmostEqual(res.distance_km, 4.9)
        self.assertEqual(res.makespan_minutes, 8)
        self.assertIn("1 min | Road closed", output)
        self.assertIn("2 min | Van 1 found a detour", output)
        self.assertIn("From Junction 02 to Station 03 via Junction 01.", output)
        self.assertIn("4.9 km", output)
        self.assertIn("8 min | All deliveries complete", output)
        self.assertNotRegex(output, r"\b(?:v0|v1|A_X|X_D|X_C|C_D)\b")

        layout = demo.compute_node_layout(case.nodes)
        self.assertEqual(set(layout.keys()), set(case.nodes.keys()))

    def test_circular_layout_when_coordinates_missing(self):
        case = _control_case()
        layout = demo.compute_node_layout(case.nodes, width=400.0, height=400.0, margin=50.0)
        self.assertEqual(len(layout), len(case.nodes))
        cx, cy = 200.0, 200.0
        radii = [((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for x, y in layout.values()]
        self.assertTrue(all(abs(r - radii[0]) < 1e-6 for r in radii))

    def test_dense_map_keeps_station_numbers_within_bounds(self):
        nodes = {f"n{i:03}": models.Node(f"n{i:03}", i % 8, i // 8) for i in range(64)}
        stations = {
            f"s{i:03}": models.Station(f"s{i:03}", nid, 3, 5)
            for i, nid in enumerate(nodes)
        }
        case = replace(_control_case(), id="hard_daytime_s11", nodes=nodes, edges={}, stations=stations,
                       trucks={}, events=())
        frame = models.SimulationFrame(0, {sid: s.available for sid, s in stations.items()}, frozenset(), {}, (), ())
        names = demo_view.PlaceNames(case)
        self.assertEqual(names.stations["s000"], "Station 01")
        self.assertEqual(names.stations["s001"], "Station 02")
        self.assertEqual(len(set(names.stations.values())), len(stations))
        for width, height in ((420, 345), (850, 580)):
            label_height = 42
            positions = demo.compute_node_layout(nodes, width, height, demo_view.map_margin(width, height, label_height))
            labels = demo_view.map_labels(case, frame, names, positions, width, height, label_height,
                                            lambda title, detail: len(title) * 7)
            self.assertTrue(labels)
            for index, label in enumerate(labels):
                self.assertEqual(label.title, names.station_numbers[label.station_id])
                bounds = label.bounds
                self.assertGreaterEqual(bounds.left, 0)
                self.assertGreaterEqual(bounds.top, 0)
                self.assertLessEqual(bounds.right, width)
                self.assertLessEqual(bounds.bottom, height)
                self.assertFalse(any(bounds.intersects(other.bounds) for other in labels[index + 1:]))


if __name__ == "__main__":
    unittest.main()
