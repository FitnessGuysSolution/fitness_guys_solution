import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from participant3_support import load_components
from scooter_rebalance import demo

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
    def test_map_highlights_the_active_edge_and_remaining_route(self):
        case = _control_case()
        sim = simulation.Simulator(case, _fixed_plan(), _control_paths(case))
        sim.step()
        sim.step()
        frame = sim.step()
        self.assertEqual(demo.route_edge_ids(frame), {"X_C", "C_D", "B_D"})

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
        self.assertIn("Minute: 1", output)
        self.assertIn("X_D", output)
        self.assertIn("Minute: 2", output)
        self.assertIn("X_C -> C_D", output)
        self.assertIn("4.9 km", output)
        self.assertIn("8 min", output)

        layout = demo.compute_node_layout(case.nodes)
        self.assertEqual(set(layout.keys()), set(case.nodes.keys()))

    def test_circular_layout_when_coordinates_missing(self):
        case = _control_case()
        layout = demo.compute_node_layout(case.nodes, width=400.0, height=400.0, margin=50.0)
        self.assertEqual(len(layout), len(case.nodes))
        cx, cy = 200.0, 200.0
        radii = [((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for x, y in layout.values()]
        self.assertTrue(all(abs(r - radii[0]) < 1e-6 for r in radii))


if __name__ == "__main__":
    unittest.main()
