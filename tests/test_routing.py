"""Check path costs, closures, and the simulator's route-segment contract."""

import sys
import unittest
from dataclasses import replace
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

from participant3_support import _models


def _load_routing():
    package = "scooter_rebalance"
    if find_spec(f"{package}.models") is not None:
        return import_module(f"{package}.models"), import_module(f"{package}.routing")

    # Use the shared contract stand-ins until participant 1's models are merged.
    package = "_routing_test_package"
    context = ModuleType(package)
    context.__path__ = [str(Path(__file__).resolve().parents[1] / "scooter_rebalance")]
    models = _models(f"{package}.models")
    with patch.dict(sys.modules, {package: context, models.__name__: models}):
        return models, import_module(f"{package}.routing")


models, routing = _load_routing()
OPEN = frozenset()


def _case(nodes, edges, *, events=()):
    return models.Case(
        "routing_test", "edge", "morning", 180.0,
        {node.id: node for node in nodes}, {edge.id: edge for edge in edges}, {}, {}, events,
    )


def _road(start, goal, distance, morning, *, evening=None):
    if evening is None:
        evening = morning
    return models.Edge(f"{start}_{goal}", start, goal, distance, {
        "morning": morning, "daytime": morning, "evening": evening, "night": morning,
    })


def _control_case():
    return _case(
        [models.Node(node, None, None) for node in ("A", "B", "C", "D", "X", "isolated")],
        [
            _road("A", "X", 1.0, 2.0),
            _road("X", "D", 1.0, 2.0, evening=10.0),
            _road("D", "X", 1.0, 2.0),
            _road("X", "C", 1.2, 3.0),
            _road("C", "D", 1.2, 3.0),
            _road("B", "D", 1.5, 3.0),
        ],
        events=(models.ClosureEvent(1.0, ("X_D", "D_X")),),
    )


class AStarRouterTests(unittest.TestCase):
    def test_morning_ignores_future_events_and_uses_direct_route(self):
        router = routing.AStarRouter(_control_case())
        self.assertEqual(router.find_path("A", "D", OPEN),
                         models.PathResult(("A_X", "X_D"), 4.0, 2.0))

    def test_detour_and_open_paths_have_separate_cache_entries(self):
        router = routing.AStarRouter(_control_case())
        closed = frozenset(("X_D", "D_X"))
        self.assertEqual(router.find_path("X", "D", OPEN),
                         models.PathResult(("X_D",), 2.0, 1.0))
        self.assertEqual(router.find_path("X", "D", closed),
                         models.PathResult(("X_C", "C_D"), 6.0, 2.4))
        self.assertIsNone(router.find_path("D", "X", closed))
        self.assertEqual(router.find_path("D", "X", OPEN),
                         models.PathResult(("D_X",), 2.0, 1.0))

    def test_evening_chooses_faster_route_even_when_it_is_longer(self):
        router = routing.AStarRouter(replace(_control_case(), period="evening"))
        path = router.find_path("A", "D", OPEN)
        self.assertEqual(path.edge_ids, ("A_X", "X_C", "C_D"))
        self.assertEqual(path.minutes, 8.0)
        self.assertAlmostEqual(path.distance_km, 3.4)

    def test_unreachable_and_directed_paths(self):
        router = routing.AStarRouter(_control_case())
        self.assertIsNone(router.find_path("A", "isolated", OPEN))
        self.assertIsNone(router.find_path("X", "A", OPEN))

    def test_zero_length_path_and_unknown_ids(self):
        router = routing.AStarRouter(_control_case())
        self.assertEqual(router.find_path("isolated", "isolated", frozenset(("X_D",))),
                         models.PathResult((), 0.0, 0.0))
        for start, goal in (("bad", "A"), ("A", "bad"), ("bad", "bad")):
            with self.subTest(start=start, goal=goal):
                with self.assertRaisesRegex(ValueError, "bad"):
                    router.find_path(start, goal, OPEN)

    def test_equal_times_choose_shorter_road_distance(self):
        edges = [
            _road("A", "L", 1.0, 1.0),
            _road("L", "D", 9.0, 3.0),
            _road("A", "M", 3.0, 3.0),
            _road("M", "D", 1.0, 1.0),
        ]
        for positions in ((0.0, 1.0, 3.0, 4.0), (0.0, 0.0, 0.0, 0.0)):
            with self.subTest(positions=positions):
                nodes = [models.Node(node, x, 0.0) for node, x in zip("ALMD", positions)]
                router = routing.AStarRouter(_case(nodes, edges))
                self.assertEqual(router.find_path("A", "D", OPEN),
                                 models.PathResult(("A_M", "M_D"), 4.0, 4.0))


class ResolveLegTests(unittest.TestCase):
    def test_unrelated_closure_keeps_existing_tail_even_when_empty(self):
        find_path = Mock()
        closed = frozenset(("B_D",))
        for tail in (("X_D",), ()):
            with self.subTest(tail=tail):
                self.assertEqual(routing.resolve_leg(find_path, "X", "D", tail, closed),
                                 (tail, False))
        find_path.assert_not_called()

    def test_blocked_tail_searches_from_current_node(self):
        closed = frozenset(("X_D",))
        for path, tail in ((models.PathResult(("X_C", "C_D"), 6.0, 2.4), ("X_C", "C_D")),
                           (None, None)):
            with self.subTest(path=path):
                find_path = Mock(return_value=path)
                self.assertEqual(routing.resolve_leg(find_path, "X", "D", ("X_D",), closed),
                                 (tail, True))
                find_path.assert_called_once_with("X", "D", closed)

    def test_first_search_does_not_count_as_rerouting(self):
        for path, tail in ((models.PathResult(("A_X", "X_D"), 4.0, 2.0), ("A_X", "X_D")),
                           (None, None)):
            with self.subTest(path=path):
                find_path = Mock(return_value=path)
                self.assertEqual(routing.resolve_leg(find_path, "A", "D", None, OPEN),
                                 (tail, False))
                find_path.assert_called_once_with("A", "D", OPEN)
