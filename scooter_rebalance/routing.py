"""Find the fastest paths and replace blocked route segments."""

from __future__ import annotations

from heapq import heappop, heappush
from math import dist, inf, isfinite, nextafter

from .models import Case, Edge, PathFinder, PathResult


class AStarRouter:
    def __init__(self, case: Case):
        self._period = case.period
        self._outgoing: dict[str, list[Edge]] = {node_id: [] for node_id in case.nodes}
        for edge in sorted(case.edges.values(), key=lambda edge: edge.id):
            self._outgoing[edge.from_node].append(edge)

        self._coordinates, self._alpha = self._build_heuristic(case)
        self._cache: dict[tuple[str, str, frozenset[str]], PathResult | None] = {}

    def find_path(
        self, start_node_id: str, goal_node_id: str, closed_edge_ids: frozenset[str],
    ) -> PathResult | None:
        """Return the fastest open path, breaking time ties by distance."""
        for node_id in (start_node_id, goal_node_id):
            if node_id not in self._outgoing:
                raise ValueError(f"Unknown node ID: {node_id!r}")

        if start_node_id == goal_node_id:
            return PathResult((), 0.0, 0.0)

        key = (start_node_id, goal_node_id, closed_edge_ids)
        if key not in self._cache:
            self._cache[key] = self._search(start_node_id, goal_node_id, closed_edge_ids)
        return self._cache[key]

    def _search(
        self, start: str, goal: str, closed: frozenset[str],
    ) -> PathResult | None:
        best = {start: (0.0, 0.0)}
        parent: dict[str, Edge] = {}
        # Put accumulated distance second so an equally fast, shorter route
        # can advance before an already queued goal.
        queue = [(self._estimate(start, goal), 0.0, 0.0, start)]
        while queue:
            _, kilometers, minutes, node = heappop(queue)
            if best[node] != (minutes, kilometers):
                continue
            if node == goal:
                edge_ids = []
                while node != start:
                    edge = parent[node]
                    edge_ids.append(edge.id)
                    node = edge.from_node
                return PathResult(tuple(reversed(edge_ids)), minutes, kilometers)

            for edge in self._outgoing[node]:
                if edge.id in closed:
                    continue
                target = edge.to_node
                travel = minutes + edge.travel_minutes[self._period]
                distance = kilometers + edge.distance_km
                candidate = (travel, distance)
                previous = best.get(target)
                if previous is None or candidate < previous:
                    best[target] = candidate
                    parent[target] = edge
                    heappush(queue, (travel + self._estimate(target, goal), distance, travel, target))
        return None

    @staticmethod
    def _build_heuristic(case: Case) -> tuple[dict[str, tuple[float, float]], float]:
        coordinates: dict[str, tuple[float, float]] = {}
        for node in case.nodes.values():
            x, y = node.x_km, node.y_km
            if x is None or y is None or not isfinite(x) or not isfinite(y):
                return {}, 0.0
            coordinates[node.id] = (x, y)

        alpha = inf
        for edge in case.edges.values():
            direct = dist(coordinates[edge.from_node], coordinates[edge.to_node])
            if not isfinite(direct):
                return {}, 0.0
            if direct > 0.0:
                alpha = min(alpha, edge.travel_minutes[case.period] / direct)
        if not isfinite(alpha):
            return {}, 0.0

        # Round the coefficient down to keep the floating-point estimate conservative.
        return coordinates, nextafter(alpha, 0.0)

    def _estimate(self, node: str, goal: str) -> float:
        if self._alpha == 0.0:
            return 0.0
        estimate = self._alpha * dist(self._coordinates[node], self._coordinates[goal])
        return nextafter(estimate, 0.0) if isfinite(estimate) else 0.0


def resolve_leg(
    find_path: PathFinder,
    start_node_id: str,
    goal_node_id: str,
    remaining_edge_ids: tuple[str, ...] | None,
    closed_edge_ids: frozenset[str],
) -> tuple[tuple[str, ...] | None, bool]:
    """Return the usable segment and report whether an existing segment was replaced."""
    if remaining_edge_ids is not None and closed_edge_ids.isdisjoint(remaining_edge_ids):
        return remaining_edge_ids, False
    updated = find_path(start_node_id, goal_node_id, closed_edge_ids)
    return (updated.edge_ids if updated is not None else None), remaining_edge_ids is not None
