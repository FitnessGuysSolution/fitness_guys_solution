import io
import unittest

from participant3_support import control_case, control_paths, fixed_plan, load_components
from scooter_rebalance import demo

models, _, simulation = load_components()


class DemoDisplayTests(unittest.TestCase):
    def test_edge_closure_detour_text_and_layout(self):
        case = control_case()
        sim = simulation.Simulator(case, fixed_plan(), control_paths(case))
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
