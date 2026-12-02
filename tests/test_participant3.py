"""Verify independent planning and execution against the agreed module interfaces."""

import unittest
from dataclasses import replace

from participant3_support import load_components


model, greedy, simulation = load_components()


def control_case(*, event_minute=1, closed=("X_D", "D_X"), deadline=180):
    roads = {
        "A_X": ("A", "X", 1.0, 2),
        "X_D": ("X", "D", 1.0, 2),
        "X_C": ("X", "C", 1.2, 3),
        "C_D": ("C", "D", 1.2, 3),
        "B_D": ("B", "D", 1.5, 3),
        "D_X": ("D", "X", 1.0, 2),
    }
    nodes = {n: model.Node(n, None, None) for n in "ABCDX"}
    edges = {
        eid: model.Edge(eid, src, dst, distance, {"morning": minutes})
        for eid, (src, dst, distance, minutes) in roads.items()
    }
    stations = {
        "a": model.Station("a", "A", 6, 0),
        "b": model.Station("b", "B", 6, 0),
        "d": model.Station("d", "D", 138, 150),
    }
    trucks = {tid: model.Truck(tid, start, 10, 0) for tid, start in (("v0", "A"), ("v1", "B"))}
    return model.Case(
        "edge_closure_detour", "edge", "morning", deadline, nodes, edges, stations, trucks,
        (model.ClosureEvent(event_minute, closed),),
    )


def control_paths(case):
    options = {
        ("A", "D"): (("A_X", "X_D"), ("A_X", "X_C", "C_D")),
        ("X", "D"): (("X_D",), ("X_C", "C_D")),
        ("B", "D"): (("B_D",),),
    }

    def find_path(start, goal, closed):
        if start == goal:
            return model.PathResult((), 0., 0.)
        for option in options.get((start, goal), ()):
            if closed.isdisjoint(option):
                return model.PathResult(
                    option,
                    sum(case.edges[e].travel_minutes[case.period] for e in option),
                    sum(case.edges[e].distance_km for e in option),
                )
        return None

    return find_path


def fixed_plan():
    return {"v0": (model.Trip("a", "d", 6),), "v1": (model.Trip("b", "d", 6),)}


class GreedyTests(unittest.TestCase):
    def test_balanced_case_returns_no_trips(self):
        case = control_case()
        case = replace(case, stations={
            sid: replace(station, target=station.available) for sid, station in case.stations.items()
        })

        def no_path_needed(*_):
            self.fail("A balanced case does not need a path")

        self.assertEqual(greedy.plan_greedy(case, no_path_needed), {})

    def test_capacity_deadline_and_repositioning(self):
        case = control_case()
        case = replace(case, stations={
            "a": model.Station("a", "A", 20, 0), "d": model.Station("d", "D", 0, 20),
        }, trucks={"v0": case.trucks["v0"]}, deadline_minutes=8)

        def find_path(start, goal, closed):
            self.assertFalse(closed)
            minutes = {("A", "A"): 0, ("A", "D"): 3, ("D", "A"): 2}[start, goal]
            return model.PathResult((), minutes, minutes)

        trip = model.Trip("a", "d", 10)
        self.assertEqual(greedy.plan_greedy(case, find_path), {"v0": (trip, trip)})
        self.assertEqual(greedy.plan_greedy(replace(case, deadline_minutes=7), find_path), {"v0": (trip,)})
        self.assertEqual(case.stations["a"].available, 20)

    def test_strategies_use_distance_or_finish_time_including_approach(self):
        case = control_case()
        case = replace(case, stations={"a": case.stations["a"], "d": case.stations["d"]}, trucks={
            "near": model.Truck("near", "X", 10, 0), "fast": model.Truck("fast", "B", 10, 0),
        })

        def find_path(start, goal, closed):
            self.assertFalse(closed, "Greedy should not see future events")
            values = {("X", "A"): (4, 1), ("B", "A"): (1, 4), ("A", "D"): (2, 1)}
            return model.PathResult((), *values[start, goal])

        trip = model.Trip("a", "d", 6)
        self.assertEqual(greedy.plan_greedy(case, find_path, strategy="distance"), {"near": (trip,)})
        self.assertEqual(greedy.plan_greedy(case, find_path, strategy="earliest"), {"fast": (trip,)})

    def test_ties_are_deterministic_and_unreachable_pickups_are_skipped(self):
        case = control_case()
        case = replace(case, trucks={
            "v2": model.Truck("v2", "C", 10, 0),
            "v1": model.Truck("v1", "A", 10, 0),
            "v0": model.Truck("v0", "A", 10, 0),
        })
        expected = {"v0": (model.Trip("a", "d", 6),)}
        for trucks in (case.trucks, dict(reversed(list(case.trucks.items())))):
            with self.subTest(ids=list(trucks)):
                self.assertEqual(greedy.plan_greedy(replace(case, trucks=trucks), control_paths(case)), expected)


class SimulationTests(unittest.TestCase):
    def test_reference_plan_reroutes_without_losing_cargo_and_preserves_frames(self):
        case = control_case()
        paths = control_paths(case)
        sim = simulation.Simulator(case, fixed_plan(), paths)
        initial = sim.snapshot()
        started = sim.step()
        closed = sim.step()
        rerouted = sim.step()

        self.assertEqual((initial.minute, started.minute, closed.minute, rerouted.minute), (0, 0, 1, 2))
        self.assertEqual(initial.station_stock["a"], 6)
        self.assertEqual(initial.trucks["v0"].load, 0)
        self.assertEqual(started.trucks["v0"].remaining_edge_ids, ("X_D",))
        self.assertEqual(closed.trucks["v0"].active_edge.edge_id, "A_X")
        self.assertEqual(closed.trucks["v0"].load, 6)
        self.assertEqual(closed.applied_closures, case.events)
        self.assertEqual(closed.reroutes, ())
        tid, reroute = rerouted.reroutes[0]
        self.assertEqual((tid, reroute.node_id, reroute.new_edge_ids), ("v0", "X", ("X_C", "C_D")))

        frame = rerouted
        while frame is not None:
            stock = sum(frame.station_stock.values()) + sum(t.load for t in frame.trucks.values())
            self.assertEqual(stock, 150)
            frame = sim.step()

        result = sim.result()
        self.assertTrue(result.complete)
        self.assertEqual(result.final_stock, {"a": 0, "b": 0, "d": 150})
        self.assertEqual(result.traces["v0"].visits[0].edge_ids, ())
        self.assertEqual(result.traces["v0"].visits[1].edge_ids, ("A_X", "X_C", "C_D"))
        self.assertEqual(result.traces["v1"].finish_minute, 3)
        self.assertEqual(result.makespan_minutes, 8)
        self.assertAlmostEqual(result.distance_km, 4.9)
        self.assertEqual(result, simulation.simulate(case, fixed_plan(), paths))

    def test_closure_on_entry_minute_is_applied_first(self):
        case = control_case(event_minute=2)
        result = simulation.simulate(case, fixed_plan(), control_paths(case))
        self.assertTrue(result.complete)
        self.assertEqual(result.traces["v0"].visits[1].edge_ids, ("A_X", "X_C", "C_D"))
        self.assertEqual(result.traces["v0"].reroutes[0].at_minute, 2)

    def test_closing_an_edge_in_use_does_not_interrupt_the_truck(self):
        case = control_case(event_minute=3)
        result = simulation.simulate(case, fixed_plan(), control_paths(case))
        self.assertTrue(result.complete)
        self.assertEqual(result.traces["v0"].visits[1].edge_ids, ("A_X", "X_D"))
        self.assertEqual(result.traces["v0"].reroutes, ())
        self.assertEqual(result.makespan_minutes, 4)
        self.assertAlmostEqual(result.distance_km, 3.5)

    def test_after_failed_detour_other_truck_finishes_and_cargo_stays_in_truck(self):
        case = control_case(closed=("X_D", "X_C"))
        result = simulation.simulate(case, fixed_plan(), control_paths(case))
        self.assertFalse(result.complete)
        self.assertEqual(result.unmet_target, 6)
        self.assertEqual(result.traces["v0"].load, 6)
        self.assertEqual(result.traces["v0"].pending_stops, 1)
        self.assertIsNone(result.traces["v0"].reroutes[0].new_edge_ids)
        self.assertEqual(result.traces["v1"].pending_stops, 0)

    def test_shared_inventory_and_simultaneous_pickups_use_truck_id_order(self):
        case = control_case()
        case = replace(case, trucks={**case.trucks, "v1": replace(case.trucks["v1"], start_node_id="A")})
        trip = model.Trip("a", "d", 6)
        result = simulation.simulate(case, {"v1": (trip,), "v0": (trip,)}, control_paths(case))
        self.assertFalse(result.complete)
        self.assertEqual(result.final_stock["a"], 0)
        self.assertEqual(result.traces["v0"].visits[0].pickup, 6)
        self.assertEqual(result.traces["v1"].visits, ())
        self.assertIn("v1", result.errors[0])

    def test_deadline_forbids_entering_edge_that_finishes_too_late(self):
        case = control_case(deadline=7)
        result = simulation.simulate(case, fixed_plan(), control_paths(case))
        self.assertFalse(result.complete)
        self.assertEqual(result.traces["v0"].load, 6)
        self.assertEqual([edge.edge_id for edge in result.traces["v0"].traversals], ["A_X", "X_C"])
        self.assertIn("Deadline", result.errors[0])

    def test_both_greedy_strategies_execute_with_the_same_simulator(self):
        case = control_case()
        paths = control_paths(case)
        for strategy in ("distance", "earliest"):
            with self.subTest(strategy=strategy):
                plan = greedy.plan_greedy(case, paths, strategy=strategy)
                result = simulation.simulate(case, plan, paths)
                self.assertTrue(result.complete)
                self.assertEqual(result.makespan_minutes, 8)
                self.assertAlmostEqual(result.distance_km, 4.9)
