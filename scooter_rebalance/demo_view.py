"""Presentation names, map geometry and event narration shared by demo renderers."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Callable

from .models import Case, Node, SimulationFrame, SimulationResult, TruckFrame

INK = "#172b4d"
MUTED = "#526681"
BLUE = "#2858d8"
MAP_BG = "#edf5ff"
GRID = "#e0eafa"
ROAD = "#bacce0"
CLOSED = "#c93446"
BALANCED = "#14795a"
SURPLUS = "#245cc7"
VAN_COLORS = ("#c16023", "#b12d75", "#185eae", "#087d71", "#6549b8")

_PLACES = {
    "residential": (
        "Maple Homes", "Oak Gardens", "Willow Court", "Cedar Homes", "Birch Terrace", "Pine Court",
        "Elm Square", "Rosewood Homes", "Aspen Court", "Hazel Gardens", "Poplar Row", "Spruce Court", "Linden Homes",
    ),
    "transit": (
        "Central Station", "North Station", "Union Terminal", "East Station", "West Station", "South Station",
        "Lake Station", "College Station", "Valley Station", "Harbor Terminal", "River Station", "Airport Link", "Park Station",
    ),
    "business": (
        "Market Square", "Civic Center", "Commerce Plaza", "Office Park", "Trade Hall", "Harbor Offices",
        "Innovation Hub", "Exchange Plaza", "Mill Offices", "City Hall", "Library Plaza", "Tech Campus", "Foundry Square",
    ),
    "leisure": (
        "Riverside Park", "Botanic Garden", "Lakeside Park", "Museum Plaza", "Sports Center", "Garden Square",
        "Art Pavilion", "Greenway Park", "Theater Plaza", "River Walk", "Skate Park", "Meadow Gardens", "Hilltop Park",
    ),
}
_JUNCTIONS = (
    "Ash Junction", "Stone Junction", "Pond Junction", "Bridge Junction", "Mill Junction", "Hill Junction",
    "Brook Junction", "Canal Junction", "Clay Junction", "Birch Junction", "Orchard Junction", "Grove Junction",
)
_DETOUR_PLACES = {"a": "West Pickup", "b": "East Pickup", "d": "Town Square"}
_DETOUR_JUNCTIONS = {"C": "Park Junction", "X": "Main Junction"}


class PlaceNames:
    """Display aliases only. Benchmark identifiers still drive the simulation and JSON exports."""

    def __init__(self, case: Case):
        self.trucks = {tid: f"Van {number}" for number, tid in enumerate(sorted(case.trucks), 1)}
        self.colors = {tid: color for tid, color in zip(sorted(case.trucks), VAN_COLORS)}
        self.stations: dict[str, str] = {}
        by_node: dict[str, list[str]] = defaultdict(list)
        kind_index: Counter[str] = Counter()
        self.nodes: dict[str, str] = {}
        is_detour = case.id == "edge_closure_detour"
        for sid, station in sorted(case.stations.items()):
            kind = (station.kind or "").strip().lower()
            options = _PLACES.get(kind, ())
            index = kind_index[kind]
            kind_index[kind] += 1
            if not options:
                default = f"Scooter Point {len(self.stations) + 1}"
            else:
                default = options[index] if index < len(options) else f"{kind.title()} Point {index + 1}"
            name = _DETOUR_PLACES.get(sid, default) if is_detour else default
            self.stations[sid] = name
            by_node[station.node_id].append(name)
        junction_number = 0
        for node_id in sorted(case.nodes):
            if node_id in by_node:
                self.nodes[node_id] = by_node[node_id][0] if len(by_node[node_id]) == 1 else " / ".join(by_node[node_id])
            else:
                generic = (_JUNCTIONS[junction_number] if junction_number < len(_JUNCTIONS) else
                           f"Junction {junction_number + 1}")
                junction_number += 1
                self.nodes[node_id] = _DETOUR_JUNCTIONS.get(node_id, generic) if is_detour else generic
        self.edges = {
            eid: f"{self.nodes[edge.from_node]} to {self.nodes[edge.to_node]}"
            for eid, edge in case.edges.items()
        }

    def readable_error(self, message: str) -> str:
        lookup = {**self.nodes, **self.stations, **self.trucks, **self.edges}
        return re.sub(r"[\w-]+", lambda match: lookup.get(match[0], match[0]), message)


def scenario_title(case: Case) -> str:
    if case.id == "edge_closure_detour":
        return "Road closure demonstration"
    match = re.fullmatch(r"(?:easy|medium|hard)_\w+_s(\d+)", case.id)
    if match:
        return f"{case.difficulty.title()} / {case.period.title()} / Scenario {int(match[1])}"
    return f"{case.difficulty.title()} / {case.period.title()} scenario"


def amount(value: int) -> str:
    return f"{value} scooter{'s' if value != 1 else ''}"


def number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def station_state(stock: int, target: int) -> tuple[str, str]:
    if stock == target:
        return "Balanced", BALANCED
    if stock < target:
        return "Needs scooters", CLOSED
    return "Extra scooters", SURPLUS


def van_status(frame: TruckFrame) -> str:
    return {"waiting": "Ready", "moving": "On the road", "finished": "Finished", "stalled": "Stopped"}[frame.status]


def van_location(frame: TruckFrame, names: PlaceNames) -> str:
    if frame.active_edge is not None:
        return f"On the road from {names.edges[frame.active_edge.edge_id]}"
    return f"At {names.nodes[frame.node_id]}"


@dataclass(frozen=True)
class Activity:
    minute: float
    title: str
    detail: str = ""
    kind: str = "normal"


def frame_activity(
    case: Case, names: PlaceNames, before: SimulationFrame, frame: SimulationFrame,
    result: SimulationResult | None = None,
) -> list[Activity]:
    events = []
    edge_ids = {eid for event in frame.applied_closures for eid in event.edge_ids}
    by_road: dict[tuple[str, str], list[str]] = defaultdict(list)
    for eid in sorted(edge_ids):
        edge = case.edges[eid]
        by_road[tuple(sorted((edge.from_node, edge.to_node)))].append(eid)
    for (start, end), ids in by_road.items():
        directions = {(case.edges[eid].from_node, case.edges[eid].to_node) for eid in ids}
        crossing = [names.trucks[tid] for tid, truck in frame.trucks.items()
                    if truck.active_edge is not None and truck.active_edge.edge_id in ids]
        detail = (
            f"Between {names.nodes[start]} and {names.nodes[end]}, in both directions."
            if len(directions) > 1 else f"From {names.edges[ids[0]]}."
        )
        if crossing:
            label = " and ".join(crossing)
            detail += f" {label} will finish crossing the road."
        events.append(Activity(frame.minute, "Road closed", detail, "closure"))

    for tid, reroute in frame.reroutes:
        van = names.trucks[tid]
        destination = names.stations[reroute.station_id]
        if reroute.new_edge_ids is None:
            events.append(Activity(frame.minute, f"{van} could not reach {destination}", kind="closure"))
        else:
            via = [names.nodes[case.edges[eid].to_node] for eid in reroute.new_edge_ids[:-1]]
            detail = f"From {names.nodes[reroute.node_id]} to {destination}"
            if via:
                detail += f" via {', '.join(via)}"
            events.append(Activity(frame.minute, f"{van} found a detour", detail + ".", "detour"))

    for tid, truck in frame.trucks.items():
        previous = before.trucks[tid]
        van = names.trucks[tid]
        visits = truck.visits[len(previous.visits):]
        if previous.status == "waiting" and truck.status == "moving" and not visits:
            events.append(Activity(frame.minute, f"{van} set off", van_location(truck, names) + "."))
        for visit in visits:
            name = names.stations[visit.station_id]
            if visit.drop:
                events.append(Activity(visit.at_minute, f"{van} delivered {amount(visit.drop)}", f"At {name}."))
            if visit.pickup:
                events.append(Activity(visit.at_minute, f"{van} picked up {amount(visit.pickup)}", f"At {name}."))
        if previous.status != truck.status:
            if truck.status == "finished":
                events.append(Activity(frame.minute, f"{van} finished its route", kind="success"))
            elif truck.status == "stalled":
                events.append(Activity(frame.minute, f"{van} stopped", f"{van_location(truck, names)}. Still carrying {amount(truck.load)}.", "closure"))

    if result is not None:
        events.append(finish_activity(result, names))
    return events


def finish_activity(result: SimulationResult, names: PlaceNames) -> Activity:
    return Activity(
        result.makespan_minutes,
        "All deliveries complete" if result.complete else "Some deliveries remain unfinished",
        (f"{number(result.distance_km)} km total. {amount(result.unmet_target)} still needed."
         + (" " + " ".join(names.readable_error(message) for message in result.errors) if result.errors else "")),
        "success" if result.complete else "closure",
    )


def compute_node_layout(
    nodes: dict[str, Node], width: float = 680, height: float = 460, margin: float = 70,
) -> dict[str, tuple[float, float]]:
    if not nodes:
        return {}
    available_w, available_h = max(0, width - 2 * margin), max(0, height - 2 * margin)
    ordered = sorted(nodes)
    if all(node.x_km is not None and node.y_km is not None for node in nodes.values()):
        xs = [nodes[nid].x_km for nid in ordered]
        ys = [nodes[nid].y_km for nid in ordered]
        span_x, span_y = max(xs) - min(xs), max(ys) - min(ys)
        scale = min(available_w / span_x if span_x else math.inf,
                    available_h / span_y if span_y else math.inf)
        if math.isinf(scale):
            scale = 0
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        return {nid: (width / 2 + (x - cx) * scale, height / 2 - (y - cy) * scale)
                for nid, x, y in zip(ordered, xs, ys)}
    radius = min(available_w, available_h) / 2 if len(nodes) > 1 else 0
    positions = {}
    for index, nid in enumerate(ordered):
        angle = math.tau * index / len(ordered)
        positions[nid] = (width / 2 + radius * math.sin(angle), height / 2 - radius * math.cos(angle))
    return positions


def map_margin(width: float, height: float, label_height: float) -> float:
    return min(max(64, label_height + 27), width / 5, height / 4)


@dataclass(frozen=True)
class Rect:
    left: float
    top: float
    right: float
    bottom: float

    def intersects(self, other: Rect) -> bool:
        return (self.left < other.right and self.right > other.left
                and self.top < other.bottom and self.bottom > other.top)


@dataclass(frozen=True)
class MapLabel:
    station_id: str
    title: str
    detail: str
    bounds: Rect


def truck_positions(case: Case, frame: SimulationFrame, positions: dict[str, tuple[float, float]]) -> dict[str, tuple[float, float]]:
    locations = {}
    occupied: Counter[tuple[int, int]] = Counter()
    for tid, truck in sorted(frame.trucks.items()):
        if truck.active_edge is not None:
            trip = truck.active_edge
            edge = case.edges[trip.edge_id]
            x1, y1 = positions[edge.from_node]
            x2, y2 = positions[edge.to_node]
            duration = max(1e-9, trip.arrive_minute - trip.depart_minute)
            ratio = min(1.0, max(0.0, (frame.minute - trip.depart_minute) / duration))
            x, y = x1 + (x2 - x1) * ratio, y1 + (y2 - y1) * ratio
        elif truck.node_id is not None:
            x, y = positions[truck.node_id]
        else:
            continue
        cell = round(x), round(y)
        slot = occupied[cell]
        occupied[cell] += 1
        locations[tid] = x + (slot * 12 if slot % 2 else -slot * 12), y - 25
    return locations


def map_labels(
    case: Case, frame: SimulationFrame, names: PlaceNames, positions: dict[str, tuple[float, float]],
    width: float, height: float, label_height: float, measure: Callable[[str, str], float],
    *, selected: str | None = None,
) -> list[MapLabel]:
    """Pack measured, bounded cards around nodes. The Stations tab lists every place."""
    reserved = [Rect(x - 14, y - 14, x + 14, y + 14) for x, y in positions.values()]
    reserved.extend(Rect(x - 16, y - 11, x + 16, y + 13)
                    for x, y in truck_positions(case, frame, positions).values())
    packed = []
    for sid, station in sorted(case.stations.items(), key=lambda entry: (entry[0] != selected, entry[0])):
        x, y = positions[station.node_id]
        name = names.stations[sid]
        detail = f"{frame.station_stock[sid]} / {station.target}"
        card_w = measure(name, detail) + 20
        centered = max(8, min(x - card_w / 2, width - card_w - 8))
        for left, top in (
            (centered, y + 18), (centered, y - label_height - 18),
            (x + 19, y - label_height / 2), (x - card_w - 19, y - label_height / 2),
            (x + 15, y + 16), (x - card_w - 15, y + 16),
        ):
            bounds = Rect(left, top, left + card_w, top + label_height)
            pad = Rect(bounds.left - 4, bounds.top - 4, bounds.right + 4, bounds.bottom + 4)
            if (pad.left < 4 or pad.top < 4 or pad.right > width - 4 or pad.bottom > height - 4
                    or any(pad.intersects(other) for other in reserved)):
                continue
            packed.append(MapLabel(sid, name, detail, bounds))
            reserved.append(pad)
            break
    return packed


def van_route_edges(frame: TruckFrame) -> tuple[str, ...]:
    if frame.active_edge is None:
        return frame.remaining_edge_ids
    return (frame.active_edge.edge_id, *frame.remaining_edge_ids)
