"""Read benchmark v2 cases and export explicit routes from completed simulations."""

import json
from math import isfinite
from pathlib import Path

from .models import Case, ClosureEvent, Edge, Node, SimulationResult, Station, Truck

_PERIOD_WINDOWS = {"morning": 180, "daytime": 420, "evening": 300, "night": 540}


def _object(value: object, field: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    return value


def _array(value: object, field: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be an array")
    return value


def _identifier(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value


def _number(value: object, field: str, *, positive: bool = False) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{field} must be a number")
    try:
        finite = isfinite(value)
    except OverflowError:
        finite = False
    if not finite or (positive and value <= 0):
        requirement = "positive and finite" if positive else "finite"
        raise ValueError(f"{field} must be {requirement}")
    return value


def _count(value: object, field: str) -> int:
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def _index(raw: dict, field: str) -> dict[str, dict]:
    indexed = {}
    for position, value in enumerate(_array(raw.get(field), field)):
        label = f"{field}[{position}]"
        item = _object(value, label)
        item_id = _identifier(item.get("id"), f"{label}.id")
        if item_id in indexed:
            raise ValueError(f"{field} contains duplicate ID {item_id!r}")
        indexed[item_id] = item
    return indexed


def _reference(value: object, field: str, choices: dict) -> str:
    key = _identifier(value, field)
    if key not in choices:
        raise ValueError(f"{field} references unknown ID {key!r}")
    return key


def load_case(path: str | Path) -> Case:
    """Load a case from UTF-8 JSON with an optional byte order mark."""
    try:
        with Path(path).open(encoding="utf-8-sig") as source:
            raw = json.load(source)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"{path}: invalid UTF-8 JSON ({error})") from error
    return parse_case(raw)


def parse_case(raw: dict) -> Case:
    """Validate benchmark v2 fields and references and build an independent Case."""
    raw = _object(raw, "case")
    if type(raw.get("version")) is not int or raw["version"] != 2:
        raise ValueError("version must be 2")
    if raw.get("distance_model") != "weighted_graph":
        raise ValueError("distance_model must be 'weighted_graph'")
    if raw.get("day_type") != "weekday":
        raise ValueError("day_type must be 'weekday'")
    case_id = _identifier(raw.get("id"), "id")
    difficulty = _identifier(raw.get("difficulty"), "difficulty")
    period = _identifier(raw.get("period"), "period")
    if period not in _PERIOD_WINDOWS:
        raise ValueError(f"Unknown period {period!r}")
    deadline = _number(raw.get("deadline_minutes"), "deadline_minutes", positive=True)
    if deadline > _PERIOD_WINDOWS[period]:
        raise ValueError(f"deadline_minutes exceeds the {period} period")

    nodes = {}
    for node_id, item in _index(raw, "nodes").items():
        coordinates = {
            field: _number(item[field], f"nodes[{node_id!r}].{field}")
            for field in ("x_km", "y_km")
            if item.get(field) is not None
        }
        nodes[node_id] = Node(node_id, **coordinates)

    edges = {}
    for edge_id, item in _index(raw, "edges").items():
        label = f"edges[{edge_id!r}]"
        start = _reference(item.get("from"), f"{label}.from", nodes)
        end = _reference(item.get("to"), f"{label}.to", nodes)
        if start == end:
            raise ValueError(f"{label}.to must differ from {label}.from")
        distance = _number(item.get("distance_km"), f"{label}.distance_km", positive=True)
        weights = _object(item.get("travel_minutes"), f"{label}.travel_minutes")
        if weights.keys() != _PERIOD_WINDOWS.keys():
            raise ValueError(f"{label}.travel_minutes must contain exactly morning, daytime, evening, and night")
        times = {
            name: _number(weights[name], f"{label}.travel_minutes.{name}", positive=True)
            for name in _PERIOD_WINDOWS
        }
        edges[edge_id] = Edge(edge_id, start, end, distance, times)

    stations = {}
    for station_id, item in _index(raw, "stations").items():
        label = f"stations[{station_id!r}]"
        node_id = _reference(item.get("node_id"), f"{label}.node_id", nodes)
        available = _count(item.get("available"), f"{label}.available")
        target = _count(item.get("target"), f"{label}.target")
        kind = item.get("kind")
        stations[station_id] = Station(station_id, node_id, available, target, kind if isinstance(kind, str) else None)
    stock = sum(station.available for station in stations.values())
    if not 150 <= stock <= 200:
        raise ValueError("stations.available must total 150–200 scooters")
    if stock != sum(station.target for station in stations.values()):
        raise ValueError("stations.target must total the same as stations.available")

    truck_items = _index(raw, "trucks")
    if not 2 <= len(truck_items) <= 5:
        raise ValueError("trucks must contain 2–5 vehicles")
    trucks = {}
    for truck_id, item in truck_items.items():
        label = f"trucks[{truck_id!r}]"
        start = _reference(item.get("start_node_id"), f"{label}.start_node_id", nodes)
        capacity = _count(item.get("capacity"), f"{label}.capacity")
        load = _count(item.get("initial_load"), f"{label}.initial_load")
        if capacity != 10:
            raise ValueError(f"{label}.capacity must be 10")
        if load != 0:
            raise ValueError(f"{label}.initial_load must be 0")
        trucks[truck_id] = Truck(truck_id, start, capacity, load)

    events = []
    for position, value in enumerate(_array(raw.get("events"), "events")):
        label = f"events[{position}]"
        item = _object(value, label)
        minute = _number(item.get("at_minute"), f"{label}.at_minute", positive=True)
        if minute >= deadline:
            raise ValueError(f"{label}.at_minute must be before deadline_minutes")
        field = f"{label}.edge_ids"
        edge_ids = tuple(
            _reference(edge_id, field, edges)
            for edge_id in _array(item.get("edge_ids"), field)
        )
        if not edge_ids or len(set(edge_ids)) != len(edge_ids):
            raise ValueError(f"{field} must contain at least one edge ID and no duplicates")
        events.append(ClosureEvent(minute, edge_ids))
    events.sort(key=lambda event: event.at_minute)

    return Case(case_id, difficulty, period, deadline, nodes, edges, stations, trucks, tuple(events))


def to_benchmark_solution(result: SimulationResult) -> dict:
    """Export a complete result as benchmark v2 routes, using the driven edges."""
    if not result.complete:
        raise ValueError("Cannot export an incomplete simulation result")

    routes = []
    for trace in sorted(result.traces.values(), key=lambda trace: trace.truck_id):
        if trace.visits:
            routes.append({
                "truck_id": trace.truck_id,
                "stops": [
                    {
                        "station_id": visit.station_id,
                        "pickup": visit.pickup,
                        "drop": visit.drop,
                        "edge_ids": list(visit.edge_ids),
                    }
                    for visit in trace.visits
                ],
            })
    return {"routes": routes}
