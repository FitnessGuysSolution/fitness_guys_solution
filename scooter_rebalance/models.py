"""Shared data contracts for routing, simulation, and benchmark integration."""

from dataclasses import dataclass
from typing import Callable

EPS = 1e-9


@dataclass(frozen=True)
class Node:
    id: str
    x_km: float | None = None
    y_km: float | None = None


@dataclass(frozen=True)
class Edge:
    id: str
    from_node: str
    to_node: str
    distance_km: float
    travel_minutes: dict[str, float]


@dataclass(frozen=True)
class Station:
    id: str
    node_id: str
    available: int
    target: int
    kind: str | None = None


@dataclass(frozen=True)
class Truck:
    id: str
    start_node_id: str
    capacity: int
    initial_load: int


@dataclass(frozen=True)
class ClosureEvent:
    at_minute: float
    edge_ids: tuple[str, ...]


@dataclass(frozen=True)
class Case:
    id: str
    difficulty: str
    period: str
    deadline_minutes: float
    nodes: dict[str, Node]
    edges: dict[str, Edge]
    stations: dict[str, Station]
    trucks: dict[str, Truck]
    events: tuple[ClosureEvent, ...]


@dataclass(frozen=True)
class Trip:
    pickup_station_id: str
    drop_station_id: str
    count: int


Plan = dict[str, tuple[Trip, ...]]


@dataclass(frozen=True)
class PathResult:
    edge_ids: tuple[str, ...]
    minutes: float
    distance_km: float


PathFinder = Callable[[str, str, frozenset[str]], PathResult | None]


@dataclass(frozen=True)
class Traversal:
    edge_id: str
    depart_minute: float
    arrive_minute: float


@dataclass(frozen=True)
class Visit:
    station_id: str
    at_minute: float
    pickup: int
    drop: int
    load_after: int
    edge_ids: tuple[str, ...]


@dataclass(frozen=True)
class Reroute:
    at_minute: float
    node_id: str
    station_id: str
    old_edge_ids: tuple[str, ...]
    new_edge_ids: tuple[str, ...] | None


@dataclass(frozen=True)
class TruckTrace:
    truck_id: str
    traversals: tuple[Traversal, ...]
    visits: tuple[Visit, ...]
    reroutes: tuple[Reroute, ...]
    finish_minute: float
    load: int
    pending_stops: int


@dataclass(frozen=True)
class SimulationResult:
    traces: dict[str, TruckTrace]
    final_stock: dict[str, int]
    complete: bool
    unmet_target: int
    distance_km: float
    makespan_minutes: float
    errors: tuple[str, ...]


@dataclass(frozen=True)
class TruckFrame:
    node_id: str | None
    active_edge: Traversal | None
    load: int
    remaining_edge_ids: tuple[str, ...]
    visits: tuple[Visit, ...]
    status: str


@dataclass(frozen=True)
class SimulationFrame:
    minute: float
    station_stock: dict[str, int]
    closed_edge_ids: frozenset[str]
    trucks: dict[str, TruckFrame]
    applied_closures: tuple[ClosureEvent, ...]
    reroutes: tuple[tuple[str, Reroute], ...]
