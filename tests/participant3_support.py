"""Provide test stand-ins until the other participants' modules are merged."""

import sys
from collections.abc import Callable
from dataclasses import make_dataclass
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType
from unittest.mock import patch


def _models(name):
    module = ModuleType(name)
    fields = {
        "Node": "id x_km y_km",
        "Edge": "id from_node to_node distance_km travel_minutes",
        "Station": "id node_id available target",
        "Truck": "id start_node_id capacity initial_load",
        "ClosureEvent": "at_minute edge_ids",
        "Case": "id difficulty period deadline_minutes nodes edges stations trucks events",
        "Trip": "pickup_station_id drop_station_id count",
        "PathResult": "edge_ids minutes distance_km",
        "Traversal": "edge_id depart_minute arrive_minute",
        "Visit": "station_id at_minute pickup drop load_after edge_ids",
        "Reroute": "at_minute node_id station_id old_edge_ids new_edge_ids",
        "TruckTrace": "truck_id traversals visits reroutes finish_minute load pending_stops",
        "SimulationResult": "traces final_stock complete unmet_target distance_km makespan_minutes errors",
        "TruckFrame": "node_id active_edge load remaining_edge_ids visits status",
        "SimulationFrame": "minute station_stock closed_edge_ids trucks applied_closures reroutes",
    }
    for record, attributes in fields.items():
        setattr(module, record, make_dataclass(record, attributes.split(), frozen=True))
    module.EPS = 1e-9
    module.PathFinder = Callable
    module.Plan = dict[str, tuple[module.Trip, ...]]
    return module


def _apply_stop(stock, load, *, pickup, drop, capacity):
    next_load = load - drop + pickup
    if drop > load or pickup > stock + drop or next_load > capacity:
        raise ValueError("Invalid pickup or drop")
    return stock + drop - pickup, next_load


def _resolve_leg(find_path, start_node_id, goal_node_id, remaining_edge_ids, closed_edge_ids):
    if remaining_edge_ids is not None and closed_edge_ids.isdisjoint(remaining_edge_ids):
        return remaining_edge_ids, False
    path = find_path(start_node_id, goal_node_id, closed_edge_ids)
    return (path.edge_ids if path is not None else None), remaining_edge_ids is not None


def load_components():
    package = "scooter_rebalance"
    if all(find_spec(f"{package}.{name}") for name in ("models", "inventory", "routing")):
        return tuple(import_module(f"{package}.{name}") for name in ("models", "greedy", "simulation"))

    # A separate package name keeps the stand-ins away from other participants' tests.
    package = "_participant3_test_package"
    context = ModuleType(package)
    context.__path__ = [str(Path(__file__).resolve().parents[1] / "scooter_rebalance")]
    models = _models(f"{package}.models")
    inventory = ModuleType(f"{package}.inventory")
    inventory.apply_stop = _apply_stop
    routing = ModuleType(f"{package}.routing")
    routing.resolve_leg = _resolve_leg
    with patch.dict(sys.modules, {mod.__name__: mod for mod in (context, models, inventory, routing)}):
        return models, import_module(f"{package}.greedy"), import_module(f"{package}.simulation")
