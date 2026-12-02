"""Assign scooter trips using travel estimates on the initially open graph."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from typing import Callable

from .models import EPS, Case, PathFinder, PathResult, Plan, Trip


@dataclass(frozen=True)
class _Assignment:
    truck_id: str
    trip: Trip
    finish: float


def plan_greedy(
    case: Case, find_path: PathFinder, *, strategy: str = "distance"
) -> Plan:
    """Return planned trips by truck, leaving unreachable demand unassigned."""
    if strategy not in ("distance", "earliest"):
        raise ValueError(f"Unknown greedy strategy: {strategy!r}")

    balance = {sid: station.available - station.target for sid, station in case.stations.items()}
    positions = {tid: truck.start_node_id for tid, truck in case.trucks.items()}
    free_at = dict.fromkeys(case.trucks, 0.0)
    trips: dict[str, list[Trip]] = {tid: [] for tid in sorted(case.trucks)}

    @lru_cache(maxsize=None)
    def estimate(source: str, target: str) -> PathResult | None:
        return find_path(source, target, frozenset())

    while True:
        assignment = _choose_trip(case, balance, positions, free_at, estimate, strategy)
        if assignment is None:
            return {tid: tuple(route) for tid, route in trips.items() if route}

        tid, trip = assignment.truck_id, assignment.trip
        trips[tid].append(trip)
        balance[trip.pickup_station_id] -= trip.count
        balance[trip.drop_station_id] += trip.count
        positions[tid] = case.stations[trip.drop_station_id].node_id
        free_at[tid] = assignment.finish


def _choose_trip(
    case: Case,
    balance: dict[str, int],
    positions: dict[str, str],
    free_at: dict[str, float],
    estimate: Callable[[str, str], PathResult | None],
    strategy: str,
) -> _Assignment | None:
    sources = [case.stations[sid] for sid, count in balance.items() if count > 0]
    destinations = [case.stations[sid] for sid, count in balance.items() if count < 0]
    best: _Assignment | None = None
    best_key: tuple[float, float, str, str, str] | None = None
    for source, destination in product(sources, destinations):
        loaded = estimate(source.node_id, destination.node_id)
        if loaded is None:
            continue
        for tid, truck in case.trucks.items():
            approach = estimate(positions[tid], source.node_id)
            if approach is None:
                continue
            finish = free_at[tid] + approach.minutes + loaded.minutes
            if finish > case.deadline_minutes + EPS:
                continue
            quantity = min(balance[source.id], -balance[destination.id], truck.capacity)
            per_scooter = (approach.distance_km + loaded.distance_km) / quantity
            costs = (per_scooter, finish) if strategy == "distance" else (finish, per_scooter)
            key = (*costs, tid, source.id, destination.id)
            if best_key is None or key < best_key:
                best_key = key
                best = _Assignment(tid, Trip(source.id, destination.id, quantity), finish)
    return best
