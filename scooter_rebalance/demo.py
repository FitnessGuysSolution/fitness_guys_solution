"""Visualization for precomputed or live simulation snapshots (Participant 4)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol


class _HasSnapshotAndStep(Protocol):
    @property
    def done(self) -> bool: ...
    def snapshot(self) -> Any: ...
    def step(self) -> Any | None: ...
    def result(self) -> Any: ...


class _TkUnavailable(RuntimeError):
    """Tkinter or its display is unavailable on this machine."""


# Fallback dataclass types used only if scooter_rebalance.models is not yet importable.
@dataclass(frozen=True)
class _FallbackNode:
    id: str
    x_km: float | None = None
    y_km: float | None = None


@dataclass(frozen=True)
class _FallbackEdge:
    id: str
    from_node: str
    to_node: str
    distance_km: float
    travel_minutes: dict[str, float]


@dataclass(frozen=True)
class _FallbackStation:
    id: str
    node_id: str
    available: int
    target: int


@dataclass(frozen=True)
class _FallbackTruck:
    id: str
    start_node_id: str
    capacity: int
    initial_load: int


@dataclass(frozen=True)
class _FallbackClosureEvent:
    at_minute: float
    edge_ids: tuple[str, ...]


@dataclass(frozen=True)
class _FallbackCase:
    id: str
    difficulty: str
    period: str
    deadline_minutes: float
    nodes: dict[str, Any]
    edges: dict[str, Any]
    stations: dict[str, Any]
    trucks: dict[str, Any]
    events: tuple[Any, ...]


@dataclass(frozen=True)
class _FallbackTrip:
    pickup_station_id: str
    drop_station_id: str
    count: int


@dataclass(frozen=True)
class _FallbackPathResult:
    edge_ids: tuple[str, ...]
    minutes: float
    distance_km: float


@dataclass(frozen=True)
class _FallbackTraversal:
    edge_id: str
    depart_minute: float
    arrive_minute: float


@dataclass(frozen=True)
class _FallbackVisit:
    station_id: str
    at_minute: float
    pickup: int
    drop: int
    load_after: int
    edge_ids: tuple[str, ...]


@dataclass(frozen=True)
class _FallbackReroute:
    at_minute: float
    node_id: str
    station_id: str
    old_edge_ids: tuple[str, ...]
    new_edge_ids: tuple[str, ...] | None


@dataclass(frozen=True)
class _FallbackTruckTrace:
    truck_id: str
    traversals: tuple[Any, ...]
    visits: tuple[Any, ...]
    reroutes: tuple[Any, ...]
    finish_minute: float
    load: int
    pending_stops: int


@dataclass(frozen=True)
class _FallbackSimulationResult:
    traces: dict[str, Any]
    final_stock: dict[str, int]
    complete: bool
    unmet_target: int
    distance_km: float
    makespan_minutes: float
    errors: tuple[str, ...]


@dataclass(frozen=True)
class _FallbackTruckFrame:
    node_id: str | None
    active_edge: Any
    load: int
    remaining_edge_ids: tuple[str, ...]
    visits: tuple[Any, ...]
    status: str


@dataclass(frozen=True)
class _FallbackSimulationFrame:
    minute: float
    station_stock: dict[str, int]
    closed_edge_ids: frozenset[str]
    trucks: dict[str, Any]
    applied_closures: tuple[Any, ...]
    reroutes: tuple[tuple[str, Any], ...]


def _load_models_module() -> Any:
    try:
        from . import models as m  # type: ignore[no-redef]
        return m
    except ImportError:
        pass

    mod = type("_FallbackModels", (), {})()
    mod.Node = _FallbackNode
    mod.Edge = _FallbackEdge
    mod.Station = _FallbackStation
    mod.Truck = _FallbackTruck
    mod.ClosureEvent = _FallbackClosureEvent
    mod.Case = _FallbackCase
    mod.Trip = _FallbackTrip
    mod.PathResult = _FallbackPathResult
    mod.Traversal = _FallbackTraversal
    mod.Visit = _FallbackVisit
    mod.Reroute = _FallbackReroute
    mod.TruckTrace = _FallbackTruckTrace
    mod.SimulationResult = _FallbackSimulationResult
    mod.TruckFrame = _FallbackTruckFrame
    mod.SimulationFrame = _FallbackSimulationFrame
    mod.EPS = 1e-9
    return mod


def compute_node_layout(
    nodes: dict[str, Any],
    width: float = 680.0,
    height: float = 460.0,
    margin: float = 70.0,
) -> dict[str, tuple[float, float]]:
    """Return screen (x, y) coordinates; place nodes deterministically on a circle if missing."""
    if not nodes:
        return {}

    node_ids = sorted(nodes.keys())
    has_all_coords = all(
        nodes[nid].x_km is not None
        and nodes[nid].y_km is not None
        and math.isfinite(float(nodes[nid].x_km))
        and math.isfinite(float(nodes[nid].y_km))
        for nid in node_ids
    )

    usable_w = max(120.0, width - 2 * margin)
    usable_h = max(120.0, height - 2 * margin)

    if not has_all_coords:
        cx = width / 2.0
        cy = height / 2.0
        radius = min(usable_w, usable_h) / 2.0
        n = len(node_ids)
        positions: dict[str, tuple[float, float]] = {}
        for idx, nid in enumerate(node_ids):
            angle = -math.pi / 2.0 + (2.0 * math.pi * idx / n)
            positions[nid] = (
                cx + radius * math.cos(angle),
                cy + radius * math.sin(angle),
            )
        return positions

    xs = [float(nodes[nid].x_km) for nid in node_ids]
    ys = [float(nodes[nid].y_km) for nid in node_ids]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max_x - min_x
    span_y = max_y - min_y

    positions = {}
    for nid in node_ids:
        px = float(nodes[nid].x_km)
        py = float(nodes[nid].y_km)
        nx = 0.5 if span_x == 0.0 else (px - min_x) / span_x
        # Invert y so larger y_km sits higher on screen.
        ny = 0.5 if span_y == 0.0 else 1.0 - (py - min_y) / span_y
        positions[nid] = (margin + nx * usable_w, margin + ny * usable_h)
    return positions


def collect_reroute_history(
    frame: Any,
    history: list[tuple[str, Any]] | None = None,
) -> list[tuple[str, Any]]:
    """Accumulate reroute entries across steps without mutating caller list by default."""
    out = list(history) if history is not None else []
    seen = {(tid, r.at_minute, r.node_id, r.station_id, r.old_edge_ids, r.new_edge_ids) for tid, r in out}
    for tid, reroute in getattr(frame, "reroutes", ()):
        key = (
            tid,
            reroute.at_minute,
            reroute.node_id,
            reroute.station_id,
            reroute.old_edge_ids,
            reroute.new_edge_ids,
        )
        if key not in seen:
            seen.add(key)
            out.append((tid, reroute))
    return out


def format_frame_text(
    case: Any,
    frame: Any,
    reroute_history: list[tuple[str, Any]] | None = None,
    result: Any | None = None,
) -> str:
    """Render a SimulationFrame (and optional SimulationResult) as readable text."""
    lines: list[str] = []
    lines.append(
        f"=== Case: {case.id} ({case.difficulty}, {case.period}) | Minute: {frame.minute:g} "
        f"| Deadline: {case.deadline_minutes:g} ==="
    )

    closed_sorted = sorted(frame.closed_edge_ids)
    lines.append(f"Closed edges: {', '.join(closed_sorted) if closed_sorted else 'none'}")

    if frame.applied_closures:
        closures_desc = "; ".join(
            f"t={ev.at_minute:g}: {list(ev.edge_ids)}" for ev in frame.applied_closures
        )
        lines.append(f"Applied closures this step: {closures_desc}")

    station_parts: list[str] = []
    for sid in sorted(case.stations.keys()):
        st = case.stations[sid]
        cur = frame.station_stock.get(sid, st.available)
        station_parts.append(f"{sid}@{st.node_id}: {cur}/{st.target}")
    lines.append("Stations (cur/target): " + (" | ".join(station_parts) if station_parts else "none"))

    lines.append("Trucks:")
    for tid in sorted(frame.trucks.keys()):
        tf = frame.trucks[tid]
        loc = tf.node_id if tf.node_id is not None else f"edge:{tf.active_edge.edge_id}"
        rem = " -> ".join(tf.remaining_edge_ids) if tf.remaining_edge_ids else "-"
        lines.append(f"  [{tid}] status={tf.status} loc={loc} load={tf.load} remaining=[{rem}]")
        if tf.visits:
            for idx, v in enumerate(tf.visits, start=1):
                edges_str = ",".join(v.edge_ids) if v.edge_ids else "[]"
                lines.append(
                    f"    stop {idx}: station={v.station_id} t={v.at_minute:g} "
                    f"pickup={v.pickup} drop={v.drop} load_after={v.load_after} edges=[{edges_str}]"
                )
        else:
            lines.append("    stops: (no visits yet)")

    all_reroutes = reroute_history if reroute_history is not None else list(frame.reroutes)
    lines.append("Reroute log:")
    if all_reroutes:
        for tid, r in all_reroutes:
            old_s = " -> ".join(r.old_edge_ids) if r.old_edge_ids else "none"
            new_s = " -> ".join(r.new_edge_ids) if r.new_edge_ids else "NO PATH"
            lines.append(
                f"  t={r.at_minute:g} truck={tid} node={r.node_id} station={r.station_id}: "
                f"[{old_s}] => [{new_s}]"
            )
    else:
        lines.append("  (none)")

    if result is not None:
        lines.append(
            f"RESULT: complete={result.complete} | distance_km={result.distance_km:.1f} km "
            f"| makespan_minutes={result.makespan_minutes:g} min | unmet_target={result.unmet_target}"
        )
        if result.errors:
            lines.append("ERRORS: " + "; ".join(result.errors))

    return "\n".join(lines)


def build_sample_frames_and_case(m: Any) -> tuple[Any, list[Any], Any]:
    """Build fallback edge_closure_detour case and sample SimulationFrames when Simulator is absent."""
    nodes = {nid: m.Node(nid, None, None) for nid in ("A", "B", "C", "D", "X")}
    raw_edges = [
        ("A_X", "A", "X", 1.0, 2.0),
        ("X_A", "X", "A", 1.0, 2.0),
        ("X_D", "X", "D", 1.0, 2.0),
        ("D_X", "D", "X", 1.0, 2.0),
        ("X_C", "X", "C", 1.2, 3.0),
        ("C_X", "C", "X", 1.2, 3.0),
        ("C_D", "C", "D", 1.2, 3.0),
        ("D_C", "D", "C", 1.2, 3.0),
        ("B_D", "B", "D", 1.5, 3.0),
        ("D_B", "D", "B", 1.5, 3.0),
    ]
    edges = {
        eid: m.Edge(eid, src, dst, dist_km, {"morning": mins, "daytime": mins, "evening": mins, "night": mins})
        for eid, src, dst, dist_km, mins in raw_edges
    }
    stations = {
        "a": m.Station("a", "A", 6, 0),
        "b": m.Station("b", "B", 6, 0),
        "d": m.Station("d", "D", 138, 150),
    }
    trucks = {
        "v0": m.Truck("v0", "A", 10, 0),
        "v1": m.Truck("v1", "B", 10, 0),
    }
    events = (m.ClosureEvent(1.0, ("X_D", "D_X")),)
    case = m.Case("edge_closure_detour", "edge", "morning", 180.0, nodes, edges, stations, trucks, events)

    f0 = m.SimulationFrame(
        minute=0.0,
        station_stock={"a": 6, "b": 6, "d": 138},
        closed_edge_ids=frozenset(),
        trucks={
            "v0": m.TruckFrame("A", None, 0, (), (), "waiting"),
            "v1": m.TruckFrame("B", None, 0, (), (), "waiting"),
        },
        applied_closures=(),
        reroutes=(),
    )
    f1 = m.SimulationFrame(
        minute=1.0,
        station_stock={"a": 0, "b": 0, "d": 138},
        closed_edge_ids=frozenset({"X_D", "D_X"}),
        trucks={
            "v0": m.TruckFrame(None, m.Traversal("A_X", 0.0, 2.0), 6, ("X_D",), (m.Visit("a", 0.0, 6, 0, 6, ()),), "moving"),
            "v1": m.TruckFrame(None, m.Traversal("B_D", 0.0, 3.0), 6, ("B_D",), (m.Visit("b", 0.0, 6, 0, 6, ()),), "moving"),
        },
        applied_closures=(m.ClosureEvent(1.0, ("X_D", "D_X")),),
        reroutes=(),
    )
    reroute_x = m.Reroute(2.0, "X", "d", ("X_D",), ("X_C", "C_D"))
    f2 = m.SimulationFrame(
        minute=2.0,
        station_stock={"a": 0, "b": 0, "d": 138},
        closed_edge_ids=frozenset({"X_D", "D_X"}),
        trucks={
            "v0": m.TruckFrame("X", None, 6, ("X_C", "C_D"), (m.Visit("a", 0.0, 6, 0, 6, ()),), "waiting"),
            "v1": m.TruckFrame(None, m.Traversal("B_D", 0.0, 3.0), 6, ("B_D",), (m.Visit("b", 0.0, 6, 0, 6, ()),), "moving"),
        },
        applied_closures=(),
        reroutes=(("v0", reroute_x),),
    )
    f_end = m.SimulationFrame(
        minute=8.0,
        station_stock={"a": 0, "b": 0, "d": 150},
        closed_edge_ids=frozenset({"X_D", "D_X"}),
        trucks={
            "v0": m.TruckFrame(
                "D",
                None,
                0,
                (),
                (
                    m.Visit("a", 0.0, 6, 0, 6, ()),
                    m.Visit("d", 8.0, 0, 6, 0, ("A_X", "X_C", "C_D")),
                ),
                "finished",
            ),
            "v1": m.TruckFrame(
                "D",
                None,
                0,
                (),
                (
                    m.Visit("b", 0.0, 6, 0, 6, ()),
                    m.Visit("d", 3.0, 0, 6, 0, ("B_D",)),
                ),
                "finished",
            ),
        },
        applied_closures=(),
        reroutes=(),
    )
    res = m.SimulationResult(
        traces={
            "v0": m.TruckTrace(
                "v0",
                (
                    m.Traversal("A_X", 0.0, 2.0),
                    m.Traversal("X_C", 2.0, 5.0),
                    m.Traversal("C_D", 5.0, 8.0),
                ),
                f_end.trucks["v0"].visits,
                (reroute_x,),
                8.0,
                0,
                0,
            ),
            "v1": m.TruckTrace(
                "v1",
                (m.Traversal("B_D", 0.0, 3.0),),
                f_end.trucks["v1"].visits,
                (),
                3.0,
                0,
                0,
            ),
        },
        final_stock={"a": 0, "b": 0, "d": 150},
        complete=True,
        unmet_target=0,
        distance_km=4.9,
        makespan_minutes=8.0,
        errors=(),
    )
    return case, [f0, f1, f2, f_end], res


class _SampleFrameRunner:
    """Fallback runner when Simulator from participant 3 is not yet available."""

    def __init__(self, frames: list[Any], result: Any):
        self._frames = frames
        self._result = result
        self._idx = 0

    @property
    def done(self) -> bool:
        return self._idx >= len(self._frames) - 1

    def snapshot(self) -> Any:
        return self._frames[self._idx]

    def step(self) -> Any | None:
        if self.done:
            return None
        self._idx += 1
        return self._frames[self._idx]

    def result(self) -> Any:
        return self._result


def run_text_demo(
    case: Any,
    simulator: _HasSnapshotAndStep,
    *,
    out_stream: Any = sys.stdout,
) -> Any:
    """Run step-by-step text output from initial snapshot() through done + result()."""
    reroute_history: list[tuple[str, Any]] = []
    current = simulator.snapshot()
    reroute_history = collect_reroute_history(current, reroute_history)
    res = simulator.result() if simulator.done else None
    print(format_frame_text(case, current, reroute_history, res), file=out_stream)

    while not simulator.done:
        nxt = simulator.step()
        if nxt is None:
            break
        current = nxt
        reroute_history = collect_reroute_history(current, reroute_history)
        res = simulator.result() if simulator.done else None
        print("-" * 60, file=out_stream)
        print(format_frame_text(case, current, reroute_history, res), file=out_stream)

    return simulator.result() if simulator.done else None


def route_edge_ids(frame: Any) -> set[str]:
    edges = set()
    for truck in frame.trucks.values():
        edges.update(truck.remaining_edge_ids)
        if truck.active_edge is not None:
            edges.add(truck.active_edge.edge_id)
    return edges


def launch_tk_demo(
    case: Any,
    simulator: _HasSnapshotAndStep,
    *,
    restart_factory: Callable[[], _HasSnapshotAndStep] | None = None,
) -> None:
    """Launch simple Tkinter visualization driven strictly by SimulationFrame snapshots."""
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError as error:
        raise _TkUnavailable(str(error)) from error
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise _TkUnavailable(str(error)) from error
    root.title(f"Scooter Rebalance Demo — {case.id}")
    root.geometry("1120x680")

    current_sim = simulator
    reroute_history: list[tuple[str, Any]] = []

    top_bar = ttk.Frame(root, padding=8)
    top_bar.pack(fill=tk.X)

    btn_restart = ttk.Button(top_bar, text="Начать заново")
    btn_step = ttk.Button(top_bar, text="Следующий шаг")
    btn_restart.pack(side=tk.LEFT, padx=(0, 8))
    btn_step.pack(side=tk.LEFT, padx=(0, 16))

    lbl_status = ttk.Label(top_bar, text="", font=("TkDefaultFont", 10, "bold"))
    lbl_status.pack(side=tk.LEFT)

    main_pane = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
    main_pane.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

    canvas = tk.Canvas(main_pane, width=680, height=580, bg="#f8fafc", highlightthickness=1, highlightbackground="#cbd5e1")
    main_pane.add(canvas, weight=3)

    side_frame = ttk.Frame(main_pane, padding=6)
    main_pane.add(side_frame, weight=2)

    ttk.Label(side_frame, text="Маршрутный лист фургонов и журнал объездов", font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W)
    info_text = tk.Text(side_frame, width=46, wrap=tk.WORD, font=("TkFixedFont", 9))
    info_text.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    truck_colors = ["#2563eb", "#0d9488", "#9333ea", "#d97706", "#db2777"]

    def draw_frame(frame: Any) -> None:
        nonlocal reroute_history
        reroute_history = collect_reroute_history(frame, reroute_history)

        canvas.delete("all")
        w = max(canvas.winfo_width(), 520)
        h = max(canvas.winfo_height(), 420)
        pos = compute_node_layout(case.nodes, width=w, height=h, margin=75.0)

        highlighted = route_edge_ids(frame)

        # Draw edges: closed in red, remaining path highlighted in amber/blue, open in slate.
        for eid in sorted(case.edges.keys()):
            edge = case.edges[eid]
            if edge.from_node not in pos or edge.to_node not in pos:
                continue
            x1, y1 = pos[edge.from_node]
            x2, y2 = pos[edge.to_node]

            is_closed = eid in frame.closed_edge_ids
            is_rem = eid in highlighted
            if is_closed:
                color = "#dc2626"
                width_px = 3
                dash = (6, 3)
            elif is_rem:
                color = "#d97706"
                width_px = 4
                dash = None
            else:
                color = "#64748b"
                width_px = 2
                dash = None

            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy) or 1.0
            ux, uy = dx / length, dy / length
            sx, sy = -uy * 6.5, ux * 6.5
            inset = min(24.0, length / 4.0)
            canvas.create_line(
                x1 + sx + ux * inset, y1 + sy + uy * inset,
                x2 + sx - ux * inset, y2 + sy - uy * inset,
                fill=color, width=width_px, dash=dash, arrow=tk.LAST, arrowshape=(10, 12, 4),
            )
            mx, my = (x1 + x2) / 2.0 - uy * 20.0, (y1 + y2) / 2.0 + ux * 20.0
            label_bg = "#fee2e2" if is_closed else ("#fef3c7" if is_rem else "#f8fafc")
            canvas.create_rectangle(mx - 22, my - 9, mx + 22, my + 9, fill=label_bg, outline="")
            canvas.create_text(mx, my, text=eid, fill=color, font=("TkFixedFont", 8, "bold" if (is_closed or is_rem) else "normal"))

        # Map stations by node_id for display.
        stations_by_node: dict[str, list[Any]] = {}
        for sid in sorted(case.stations.keys()):
            st = case.stations[sid]
            stations_by_node.setdefault(st.node_id, []).append(st)

        # Draw nodes and stations.
        for nid in sorted(pos.keys()):
            nx, ny = pos[nid]
            st_list = stations_by_node.get(nid, [])
            if st_list:
                canvas.create_oval(nx - 22, ny - 22, nx + 22, ny + 22, fill="#dbeafe", outline="#1d4ed8", width=2)
                canvas.create_text(nx, ny - 6, text=nid, fill="#0f172a", font=("TkDefaultFont", 10, "bold"))
                st_summary = ", ".join(
                    f"{s.id}:{frame.station_stock.get(s.id, s.available)}/{s.target}" for s in st_list
                )
                canvas.create_text(nx, ny + 32, text=st_summary, fill="#1e3a8a", font=("TkFixedFont", 8, "bold"))
            else:
                canvas.create_oval(nx - 15, ny - 15, nx + 15, ny + 15, fill="#e2e8f0", outline="#475569", width=2)
                canvas.create_text(nx, ny, text=nid, fill="#0f172a", font=("TkDefaultFont", 9, "bold"))

        # Draw trucks (either at a node or partway along active_edge).
        for idx, tid in enumerate(sorted(frame.trucks.keys())):
            tf = frame.trucks[tid]
            tcolor = truck_colors[idx % len(truck_colors)]
            if tf.node_id is not None and tf.node_id in pos:
                tx, ty = pos[tf.node_id]
                tx += (idx - 0.5) * 14.0
                ty -= 26.0
            elif tf.active_edge is not None and tf.active_edge.edge_id in case.edges:
                edge = case.edges[tf.active_edge.edge_id]
                x1, y1 = pos[edge.from_node]
                x2, y2 = pos[edge.to_node]
                span = max(1e-9, tf.active_edge.arrive_minute - tf.active_edge.depart_minute)
                frac = min(1.0, max(0.0, (frame.minute - tf.active_edge.depart_minute) / span))
                tx = x1 + (x2 - x1) * frac
                ty = y1 + (y2 - y1) * frac - 12.0
            else:
                continue

            canvas.create_rectangle(tx - 16, ty - 10, tx + 16, ty + 10, fill=tcolor, outline="#ffffff", width=1.5)
            canvas.create_text(tx, ty, text=f"{tid}:{tf.load}", fill="#ffffff", font=("TkFixedFont", 8, "bold"))

        res = current_sim.result() if current_sim.done else None
        status_parts = [f"Минута: {frame.minute:g}", f"Статус: {'завершено' if current_sim.done else 'в пути'}"]
        if res is not None:
            status_parts.append(f"Итого: {res.distance_km:.1f} км, {res.makespan_minutes:g} мин (complete={res.complete})")
        lbl_status.config(text=" | ".join(status_parts))

        btn_step.config(state=tk.DISABLED if current_sim.done else tk.NORMAL)

        info_text.delete("1.0", tk.END)
        info_text.insert(tk.END, format_frame_text(case, frame, reroute_history, res))

    def on_step() -> None:
        if current_sim.done:
            return
        nxt = current_sim.step()
        if nxt is not None:
            draw_frame(nxt)
        elif current_sim.done:
            draw_frame(current_sim.snapshot())

    def on_restart() -> None:
        nonlocal current_sim, reroute_history
        if restart_factory is not None:
            current_sim = restart_factory()
        reroute_history = []
        draw_frame(current_sim.snapshot())

    btn_step.config(command=on_step)
    btn_restart.config(command=on_restart)
    canvas.bind("<Configure>", lambda _e: draw_frame(current_sim.snapshot()))

    draw_frame(current_sim.snapshot())
    root.mainloop()


def _create_simulator_for_case(
    case: Any,
    m: Any,
    *,
    strategy: str,
    reference_plan: bool,
) -> tuple[Callable[[], _HasSnapshotAndStep], Any | None]:
    """Build a fresh Simulator factory using project modules if available, or sample fallback."""
    if reference_plan and case.id != "edge_closure_detour":
        raise ValueError("--reference-plan is only available for edge_closure_detour; use --strategy for other cases")
    try:
        from .routing import AStarRouter  # type: ignore[no-redef]
        from .simulation import Simulator  # type: ignore[no-redef]
    except ImportError:
        _, frames, sample_res = build_sample_frames_and_case(m)
        return (lambda: _SampleFrameRunner(frames, sample_res)), sample_res

    router = AStarRouter(case)
    if reference_plan:
        plan = {
            "v0": (m.Trip("a", "d", 6),),
            "v1": (m.Trip("b", "d", 6),),
        }
    else:
        from .greedy import plan_greedy  # type: ignore[no-redef]
        plan = plan_greedy(case, router.find_path, strategy=strategy)

    return (lambda: Simulator(case, plan, router.find_path)), None


def _load_case_arg(case_path: str | None, m: Any) -> Any:
    if case_path is None:
        case, _, _ = build_sample_frames_and_case(m)
        return case
    try:
        from .benchmark_io import load_case  # type: ignore[no-redef]
        return load_case(case_path)
    except ImportError:
        raw = json.loads(Path(case_path).read_text(encoding="utf-8-sig"))
        nodes = {
            n["id"]: m.Node(n["id"], n.get("x_km"), n.get("y_km"))
            for n in raw.get("nodes", [])
        }
        edges = {
            e["id"]: m.Edge(
                e["id"],
                e["from"],
                e["to"],
                float(e["distance_km"]),
                {k: float(v) for k, v in e["travel_minutes"].items()},
            )
            for e in raw.get("edges", [])
        }
        stations = {
            s["id"]: m.Station(s["id"], s["node_id"], int(s["available"]), int(s["target"]))
            for s in raw.get("stations", [])
        }
        trucks = {
            t["id"]: m.Truck(t["id"], t["start_node_id"], int(t["capacity"]), int(t.get("initial_load", 0)))
            for t in raw.get("trucks", [])
        }
        events = tuple(
            m.ClosureEvent(float(ev["at_minute"]), tuple(ev["edge_ids"]))
            for ev in raw.get("events", [])
        )
        return m.Case(
            raw.get("id", "case"),
            raw.get("difficulty", "edge"),
            raw.get("period", "morning"),
            float(raw.get("deadline_minutes", 180.0)),
            nodes,
            edges,
            stations,
            trucks,
            events,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scooter rebalance simulation visualizer")
    parser.add_argument("--case", default=None, help="Path to benchmark v2 case JSON")
    parser.add_argument(
        "--strategy",
        default="distance",
        choices=("distance", "earliest"),
        help="Greedy strategy when --reference-plan is not set",
    )
    parser.add_argument(
        "--reference-plan",
        action="store_true",
        help="Use fixed reference trips for edge_closure_detour",
    )
    parser.add_argument(
        "--text",
        action="store_true",
        help="Print snapshots, reroutes, and final metrics in text mode (or fallback if Tk is unavailable)",
    )
    args = parser.parse_args(argv)

    try:
        m = _load_models_module()
        case = _load_case_arg(args.case, m)
        factory, _ = _create_simulator_for_case(
            case,
            m,
            strategy=args.strategy,
            reference_plan=args.reference_plan,
        )
        sim = factory()
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")

    if args.text:
        run_text_demo(case, sim)
        return 0

    try:
        launch_tk_demo(case, sim, restart_factory=factory)
    except _TkUnavailable as error:
        print(f"Tkinter unavailable: {error}. Showing the simulation in text mode.", file=sys.stderr)
        run_text_demo(case, sim)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
