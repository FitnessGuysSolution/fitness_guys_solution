"""Execute a trip plan on a shared clock and record the roads actually driven."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from heapq import heappop, heappush

from .inventory import apply_stop
from .models import (
    EPS,
    Case,
    ClosureEvent,
    PathFinder,
    Plan,
    Reroute,
    SimulationFrame,
    SimulationResult,
    Traversal,
    TruckFrame,
    TruckTrace,
    Visit,
)
from .routing import resolve_leg


@dataclass(frozen=True)
class _Stop:
    station_id: str
    pickup: int = 0
    drop: int = 0


@dataclass
class _TruckState:
    node_id: str
    capacity: int
    load: int
    stops: deque[_Stop]
    status: str
    active_edge: Traversal | None = None
    remaining: tuple[str, ...] | None = None
    leg_edges: list[str] = field(default_factory=list)
    traversals: list[Traversal] = field(default_factory=list)
    visits: list[Visit] = field(default_factory=list)
    reroutes: list[Reroute] = field(default_factory=list)
    finish_minute: float = 0.0


class Simulator:
    """Step through closures and movements without disclosing future closures."""

    def __init__(self, case: Case, plan: Plan, find_path: PathFinder):
        self._case = case
        self._find_path = find_path
        stops = self._expand_plan(plan)
        self._stock = {sid: station.available for sid, station in case.stations.items()}
        self._trucks: dict[str, _TruckState] = {}
        self._ready: list[tuple[float, str]] = []
        for tid, truck in sorted(case.trucks.items()):
            truck_stops = stops.get(tid, deque())
            self._trucks[tid] = _TruckState(
                node_id=truck.start_node_id,
                capacity=truck.capacity,
                load=truck.initial_load,
                stops=truck_stops,
                status="waiting" if truck_stops else "finished",
            )
            if truck_stops:
                heappush(self._ready, (0.0, tid))

        self._minute = 0.0
        self._events = deque(sorted(case.events, key=lambda event: event.at_minute))
        self._closed: frozenset[str] = frozenset()
        self._applied_closures: list[ClosureEvent] = []
        self._step_reroutes: list[tuple[str, Reroute]] = []
        self._errors: list[str] = []

    def _expand_plan(self, plan: Plan) -> dict[str, deque[_Stop]]:
        stops: dict[str, deque[_Stop]] = {}
        for tid, route in plan.items():
            if tid not in self._case.trucks:
                raise ValueError(f"Unknown truck in plan: {tid!r}")
            stops[tid] = deque()
            for trip in route:
                if type(trip.count) is not int or trip.count <= 0:
                    raise ValueError(f"{tid}: trip count must be a positive integer")
                for sid in (trip.pickup_station_id, trip.drop_station_id):
                    if sid not in self._case.stations:
                        raise ValueError(f"{tid}: unknown station {sid!r}")
                stops[tid].extend((
                    _Stop(trip.pickup_station_id, pickup=trip.count),
                    _Stop(trip.drop_station_id, drop=trip.count),
                ))
        return stops

    @property
    def done(self) -> bool:
        return not self._ready

    def snapshot(self) -> SimulationFrame:
        """Copy user-visible state without advancing time."""
        return SimulationFrame(
            minute=self._minute,
            station_stock=self._stock.copy(),
            closed_edge_ids=self._closed,
            trucks={
                tid: TruckFrame(
                    node_id=truck.node_id if truck.active_edge is None else None,
                    active_edge=truck.active_edge,
                    load=truck.load,
                    remaining_edge_ids=truck.remaining or (),
                    visits=tuple(truck.visits),
                    status=truck.status,
                )
                for tid, truck in self._trucks.items()
            },
            applied_closures=tuple(self._applied_closures),
            reroutes=tuple(self._step_reroutes),
        )

    def step(self) -> SimulationFrame | None:
        """Process the next minute with scheduled work and return its state."""
        if self.done:
            return None
        self._advance()
        return self.snapshot()

    def _advance(self) -> None:
        self._minute = self._ready[0][0]
        if self._events:
            self._minute = min(self._minute, self._events[0].at_minute)
        self._applied_closures.clear()
        self._step_reroutes.clear()
        while self._events and self._events[0].at_minute <= self._minute + EPS:
            event = self._events.popleft()
            self._closed = self._closed.union(event.edge_ids)
            self._applied_closures.append(event)

        while self._ready and self._ready[0][0] == self._minute:
            _, tid = heappop(self._ready)
            self._advance_truck(tid, self._trucks[tid])

    def _advance_truck(self, tid: str, truck: _TruckState) -> None:
        if truck.active_edge is not None:
            truck.node_id = self._case.edges[truck.active_edge.edge_id].to_node
            truck.active_edge = None

        try:
            while truck.stops:
                stop = truck.stops[0]
                goal = self._case.stations[stop.station_id].node_id
                if truck.node_id != goal:
                    self._start_edge(tid, truck, stop, goal)
                    return
                self._visit(truck, stop)
        except ValueError as exc:
            truck.status = "stalled"
            self._errors.append(f"{tid} at minute {self._minute:g}: {exc}")
        else:
            truck.status = "finished"
        truck.finish_minute = self._minute

    def _visit(self, truck: _TruckState, stop: _Stop) -> None:
        stock, load = apply_stop(
            self._stock[stop.station_id], truck.load,
            pickup=stop.pickup, drop=stop.drop, capacity=truck.capacity,
        )
        self._stock[stop.station_id], truck.load = stock, load
        truck.visits.append(Visit(
            station_id=stop.station_id, at_minute=self._minute,
            pickup=stop.pickup, drop=stop.drop, load_after=load,
            edge_ids=tuple(truck.leg_edges),
        ))
        truck.stops.popleft()
        truck.leg_edges.clear()
        truck.remaining = None

    def _start_edge(self, tid: str, truck: _TruckState, stop: _Stop, goal: str) -> None:
        previous = truck.remaining
        remaining, replanned = resolve_leg(
            self._find_path, truck.node_id, goal, previous, self._closed,
        )
        if replanned:
            reroute = Reroute(
                at_minute=self._minute, node_id=truck.node_id, station_id=stop.station_id,
                old_edge_ids=previous or (), new_edge_ids=remaining,
            )
            truck.reroutes.append(reroute)
            self._step_reroutes.append((tid, reroute))
        truck.remaining = remaining
        if not remaining:
            raise ValueError(f"No route to station {stop.station_id!r} from {truck.node_id!r}")

        edge_id = remaining[0]
        edge = self._case.edges.get(edge_id)
        if edge is None or edge.from_node != truck.node_id or edge_id in self._closed:
            raise ValueError(f"Cannot enter edge {edge_id!r} from {truck.node_id!r}")
        arrival = self._minute + edge.travel_minutes[self._case.period]
        if arrival > self._case.deadline_minutes + EPS:
            raise ValueError(f"Deadline exceeded if entering edge {edge_id!r}")

        traversal = Traversal(edge_id=edge_id, depart_minute=self._minute, arrive_minute=arrival)
        truck.traversals.append(traversal)
        truck.leg_edges.append(edge_id)
        truck.active_edge = traversal
        truck.remaining = remaining[1:]
        truck.status = "moving"
        heappush(self._ready, (arrival, tid))

    def result(self) -> SimulationResult:
        """Return metrics and executed routes once no vehicle can advance."""
        if not self.done:
            raise RuntimeError("Simulation is still running")

        traces = {
            tid: TruckTrace(
                truck_id=tid, traversals=tuple(truck.traversals), visits=tuple(truck.visits),
                reroutes=tuple(truck.reroutes), finish_minute=truck.finish_minute,
                load=truck.load, pending_stops=len(truck.stops),
            )
            for tid, truck in self._trucks.items()
        }
        deficit = sum(
            max(0, station.target - self._stock[sid]) for sid, station in self._case.stations.items()
        )
        makespan = max((truck.finish_minute for truck in self._trucks.values()), default=0.0)
        distance = sum(
            (sum(self._case.edges[leg.edge_id].distance_km for leg in trace.traversals)
             for trace in traces.values()),
            0.0,
        )
        complete = (
            deficit == 0 and not self._errors and makespan <= self._case.deadline_minutes + EPS
            and all(trace.pending_stops == 0 and trace.load == 0 for trace in traces.values())
        )
        return SimulationResult(
            traces=traces, final_stock=self._stock.copy(), complete=complete,
            unmet_target=deficit, distance_km=distance, makespan_minutes=makespan,
            errors=tuple(self._errors),
        )


def simulate(case: Case, plan: Plan, find_path: PathFinder) -> SimulationResult:
    """Run the same event loop as the visualizer without creating display frames."""
    simulator = Simulator(case, plan, find_path)
    while not simulator.done:
        simulator._advance()
    return simulator.result()
