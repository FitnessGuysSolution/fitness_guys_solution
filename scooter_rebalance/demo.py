"""Live Tkinter dashboard and English text playback for the scooter simulation."""

from __future__ import annotations

import argparse
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .benchmark_io import load_case
from .demo_view import (
    Activity, BALANCED, BLUE, CLOSED, GRID, INK, MAP_BG, MUTED, ROAD, SURPLUS,
    PlaceNames, amount, compute_node_layout, finish_activity, frame_activity, map_labels, map_margin,
    number, scenario_title, station_state, truck_positions, van_location, van_route_edges, van_status,
)
from .greedy import plan_greedy
from .models import Case, Plan, SimulationFrame, SimulationResult, Trip
from .routing import AStarRouter
from .simulation import Simulator

PAGE = "#f3f6fc"
WHITE = "#ffffff"
BORDER = "#dce6f3"


class _TkUnavailable(RuntimeError):
    """Tkinter or its display is unavailable on this machine."""


def load_demo_case(path: str | None = None) -> Case:
    default = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "edge_closure_detour.json"
    return load_case(path if path is not None else default)


def simulator_factory(
    case: Case, strategy: str, reference_plan: bool,
) -> tuple[Callable[[], Simulator], Plan]:
    router = AStarRouter(case)
    if reference_plan:
        if case.id != "edge_closure_detour":
            raise ValueError("--reference-plan is only available for the road closure demonstration; use --strategy for other cases")
        plan = {"v0": (Trip("a", "d", 6),), "v1": (Trip("b", "d", 6),)}
    else:
        plan = plan_greedy(case, router.find_path, strategy=strategy)
    return lambda: Simulator(case, plan, router.find_path), plan


@dataclass(frozen=True)
class _PlaybackFrame:
    frame: SimulationFrame
    result: SimulationResult | None
    activity_end: int


class Playback:
    """Review recorded snapshots; run the simulator only past the latest snapshot."""

    def __init__(self, case: Case, simulator: Simulator):
        self.case = case
        self.names = PlaceNames(case)
        self.reset(simulator)

    def reset(self, simulator: Simulator) -> None:
        self._simulator = simulator
        result = simulator.result() if simulator.done else None
        self._activity = [finish_activity(result, self.names) if result is not None else
                          Activity(0, "Ready to dispatch", "Start playback or step through the deliveries.")]
        self._history = [_PlaybackFrame(simulator.snapshot(), result, len(self._activity))]
        self._position = 0

    @property
    def frame(self) -> SimulationFrame:
        return self._history[self._position].frame

    @property
    def result(self) -> SimulationResult | None:
        return self._history[self._position].result

    @property
    def activity(self) -> list[Activity]:
        return self._activity[:self._history[self._position].activity_end]

    @property
    def done(self) -> bool:
        return self.result is not None

    @property
    def can_go_back(self) -> bool:
        return self._position > 0

    def previous_step(self) -> None:
        if self.can_go_back:
            self._position -= 1

    def step(self) -> list[Activity]:
        if self.done:
            return []
        if self._position + 1 < len(self._history):
            start = self._history[self._position].activity_end
            self._position += 1
            return self._activity[start:self._history[self._position].activity_end]

        frame = self._simulator.step()
        if frame is None:
            return []
        result = self._simulator.result() if self._simulator.done else None
        events = frame_activity(self.case, self.names, self.frame, frame, result)
        self._activity.extend(events)
        self._history.append(_PlaybackFrame(frame, result, len(self._activity)))
        self._position += 1
        return events


def run_text_demo(case: Case, simulator: Simulator, *, out_stream=None):
    """Print a narrated replay of the same events shown in the Activity panel."""
    if out_stream is None:
        out_stream = sys.stdout
    playback = Playback(case, simulator)

    def print_events(events: list[Activity]) -> None:
        for event in events:
            detail = f" — {event.detail}" if event.detail else ""
            print(f"{number(event.minute)} min | {event.title}{detail}", file=out_stream)

    print(f"{scenario_title(case)} · Deadline {number(case.deadline_minutes)} min", file=out_stream)
    print_events(playback.activity)
    while not playback.done:
        print_events(playback.step())
    return playback.result


def _draw_network(canvas, playback: Playback, title_font, detail_font, selected, select_station):
    case, frame, names = playback.case, playback.frame, playback.names
    width, height = canvas.winfo_width(), canvas.winfo_height()
    if width <= 30 or height <= 30:
        return
    canvas.delete("all")
    for x in range(0, width, 32):
        canvas.create_line(x, 0, x, height, fill=GRID)
    for y in range(0, height, 32):
        canvas.create_line(0, y, width, y, fill=GRID)

    label_height = title_font.metrics("linespace") + detail_font.metrics("linespace") + 12
    positions = compute_node_layout(case.nodes, width, height, margin=map_margin(width, height, label_height))
    roads = defaultdict(list)
    for edge in case.edges.values():
        roads[tuple(sorted((edge.from_node, edge.to_node)))].append(edge)

    for (start, end), edges in roads.items():
        one_way = len({(edge.from_node, edge.to_node) for edge in edges}) == 1
        if one_way:
            start, end = edges[0].from_node, edges[0].to_node
        line = (*positions[start], *positions[end])
        canvas.create_line(*line, fill=WHITE, width=6)
        canvas.create_line(*line, fill=ROAD, width=2, arrow="last" if one_way else "none")

    for index, (tid, truck) in enumerate(sorted(frame.trucks.items())):
        for edge_id in van_route_edges(truck):
            edge = case.edges[edge_id]
            x1, y1 = positions[edge.from_node]
            x2, y2 = positions[edge.to_node]
            length = math.hypot(x2 - x1, y2 - y1) or 1
            offset = 2 if index == 0 else (3 + index) * (-1 if index % 2 else 1)
            sx, sy = -(y2 - y1) / length * offset, (x2 - x1) / length * offset
            canvas.create_line(x1 + sx, y1 + sy, x2 + sx, y2 + sy, fill=names.colors[tid], width=3)

    for (start, end), edges in roads.items():
        blocked = [edge for edge in edges if edge.id in frame.closed_edge_ids]
        if len(blocked) == len(edges):
            canvas.create_line(*positions[start], *positions[end], fill=CLOSED, width=3, dash=(6, 5))
            continue
        for edge in blocked:
            x1, y1 = positions[edge.from_node]
            x2, y2 = positions[edge.to_node]
            length = math.hypot(x2 - x1, y2 - y1) or 1
            sx, sy = -(y2 - y1) * 5 / length, (x2 - x1) * 5 / length
            canvas.create_line(x1 + sx, y1 + sy, x2 + sx, y2 + sy, fill=CLOSED, width=3, dash=(6, 5), arrow="last")

    stations_by_node = defaultdict(list)
    for station in case.stations.values():
        stations_by_node[station.node_id].append(station)
    for nid, (x, y) in positions.items():
        stations = stations_by_node[nid]
        if not stations:
            canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill=MUTED, outline=WHITE)
            continue
        station = next((item for item in stations if item.id == selected), stations[0])
        _, color = station_state(frame.station_stock[station.id], station.target)
        tag = f"place:{station.id}"
        if station.id == selected:
            canvas.create_oval(x - 14, y - 14, x + 14, y + 14, outline=color, width=1, tags=tag)
        canvas.create_oval(x - 10, y - 10, x + 10, y + 10, fill=WHITE, outline=color, width=3, tags=tag)
        canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="", tags=tag)
        canvas.tag_bind(tag, "<Button-1>", lambda _, sid=station.id: select_station(sid))

    for card in map_labels(
        case, frame, names, positions, width, height, label_height,
        lambda title, detail: max(title_font.measure(title), detail_font.measure(detail)),
        selected=selected,
    ):
        rect = card.bounds
        tag = f"place:{card.station_id}"
        _, color = station_state(frame.station_stock[card.station_id], case.stations[card.station_id].target)
        canvas.create_rectangle(rect.left, rect.top, rect.right, rect.bottom, fill=WHITE, outline=BORDER, tags=(tag, "map-card"))
        canvas.create_text((rect.left + rect.right) / 2, rect.top + 5, text=card.title,
                           font=title_font, fill=INK, anchor="n", tags=(tag, "map-caption"))
        canvas.create_text((rect.left + rect.right) / 2, rect.bottom - 5, text=card.detail,
                           font=detail_font, fill=color, anchor="s", tags=(tag, "map-caption"))
        canvas.tag_bind(tag, "<Button-1>", lambda _, sid=card.station_id: select_station(sid))

    for tid, (x, y) in truck_positions(case, frame, positions).items():
        color = names.colors[tid]
        canvas.create_rectangle(x - 13, y - 8, x + 3, y + 6, fill=color, outline=WHITE)
        canvas.create_polygon(x + 2, y - 7, x + 8, y - 7, x + 13, y - 1, x + 13, y + 6, x + 2, y + 6,
                              fill=color, outline=WHITE)
        for wheel in (x - 7, x + 8):
            canvas.create_oval(wheel - 3, y + 4, wheel + 3, y + 10, fill=INK, outline=WHITE)


def launch_tk_demo(
    case: Case, simulator: Simulator, *, restart_factory: Callable[[], Simulator], plan: Plan,
) -> None:
    try:
        import tkinter as tk
        from tkinter import font, ttk
    except ImportError as error:
        raise _TkUnavailable(str(error)) from error
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise _TkUnavailable(str(error)) from error

    playback = Playback(case, simulator)
    names = playback.names
    root.title("Scooter Rebalancer")
    root.geometry("1250x750")
    root.minsize(850, 560)
    root.configure(background=PAGE)
    family = font.nametofont("TkDefaultFont").actual("family")
    body = (family, 10)
    detail = (family, 9)
    bold = (family, 10, "bold")
    heading = (family, 12, "bold")
    caption_font = font.Font(root=root, family=family, size=9, weight="bold")
    count_font = font.Font(root=root, family=family, size=9)
    selected = None
    timer = None

    def label(parent, text="", *, color=INK, bg=WHITE, face=body, **kwargs):
        return tk.Label(parent, text=text, foreground=color, background=bg, font=face, **kwargs)

    def panel(parent):
        return tk.Frame(parent, background=WHITE, highlightbackground=BORDER, highlightthickness=1)

    def button(parent, text, command, *, primary=False):
        color = BLUE if primary else PAGE
        return tk.Button(parent, text=text, command=command, font=bold, relief="flat", borderwidth=0,
                         cursor="hand2", padx=13, pady=7, background=color,
                         foreground=WHITE if primary else INK, activebackground="#dce8fa",
                         activeforeground=INK, disabledforeground=MUTED)

    bar = panel(root)
    bar.pack(fill="x", padx=14, pady=(14, 10))
    controls = tk.Frame(bar, background=WHITE)
    controls.pack(side="right", padx=12, pady=10)
    context = tk.Frame(bar, background=WHITE)
    context.pack(side="left", padx=14, pady=8)
    label(context, "Scooter Rebalancer", face=(family, 17, "bold")).pack(anchor="w")
    label(context, scenario_title(case), color=MUTED, face=detail).pack(anchor="w")
    clock = label(bar, face=bold, justify="right")
    clock.pack(side="right", padx=12)

    body_area = tk.Frame(root, background=PAGE)
    body_area.pack(fill="both", expand=True, padx=14, pady=(0, 14))
    body_area.grid_columnconfigure(0, weight=1)
    body_area.grid_columnconfigure(1, minsize=346)
    body_area.grid_rowconfigure(0, weight=1)

    map_panel = panel(body_area)
    map_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
    label(map_panel, "Live map", face=heading).pack(anchor="w", padx=12, pady=(10, 4))
    fleet_legend = tk.Frame(map_panel, background=WHITE)
    fleet_legend.pack(fill="x", padx=12, pady=(0, 6))
    van_chips = {}
    for index, tid in enumerate(names.trucks):
        chip = label(fleet_legend, color=names.colors[tid], bg=PAGE, face=bold, padx=7, pady=3)
        chip.grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 5), pady=(0, 3))
        van_chips[tid] = chip
    marker_detail = label(map_panel, "Select a colored station marker for its details.", color=MUTED, face=detail,
                          anchor="w", justify="left")
    marker_detail.pack(fill="x", padx=12, pady=(0, 7))
    map_panel.bind("<Configure>", lambda event: marker_detail.configure(wraplength=max(70, event.width - 26)))
    legend = tk.Frame(map_panel, background=WHITE)
    legend.pack(side="bottom", fill="x", padx=9, pady=8)
    for index, (text, color) in enumerate((
        ("Needs scooters", CLOSED), ("Balanced", BALANCED), ("Extra scooters", SURPLUS),
        ("Closed road", CLOSED), ("Junction", MUTED), ("Current / target", MUTED),
    )):
        label(legend, text, color=color, face=detail).grid(row=index // 3, column=index % 3, sticky="w", padx=5)
    canvas = tk.Canvas(map_panel, background=MAP_BG, borderwidth=0, highlightthickness=0)
    canvas.pack(fill="both", expand=True, padx=9)

    side = tk.Frame(body_area, background=PAGE)
    side.grid(row=0, column=1, sticky="nsew")
    overview = panel(side)
    overview.pack(fill="x", pady=(0, 10))
    overview_title = tk.Frame(overview, background=WHITE)
    overview_title.pack(fill="x", padx=11, pady=(8, 4))
    label(overview_title, "Run overview", face=heading).pack(side="left")
    detours = label(overview_title, color=MUTED, face=detail)
    detours.pack(side="right")
    grid = tk.Frame(overview, background=WHITE)
    grid.pack(fill="x", padx=9, pady=(0, 8))
    grid.grid_columnconfigure((0, 1), weight=1, uniform="metrics")
    metrics = {}
    for index, (key, caption) in enumerate((("status", "Delivery status"), ("unmet", "Scooters still needed"),
                                           ("distance", "Total distance"), ("time", "Last van finish"))):
        tile = tk.Frame(grid, background=PAGE)
        tile.grid(row=index // 2, column=index % 2, sticky="nsew", padx=3, pady=3)
        label(tile, caption, color=MUTED, bg=PAGE, face=detail).pack(anchor="w", padx=8, pady=(4, 0))
        value = label(tile, bg=PAGE, face=(family, 12, "bold"))
        value.pack(anchor="w", padx=8, pady=(1, 5))
        metrics[key] = value

    notebook = ttk.Notebook(side)
    notebook.pack(fill="both", expand=True)

    def text_tab(title):
        host = tk.Frame(notebook, background=WHITE)
        notebook.add(host, text=title)
        scroll = ttk.Scrollbar(host)
        scroll.pack(side="right", fill="y")
        view = tk.Text(host, wrap="word", width=33, height=8, relief="flat", borderwidth=0,
                       background=WHITE, foreground=INK, font=body, padx=12, pady=9,
                       yscrollcommand=scroll.set, exportselection=False)
        view.pack(fill="both", expand=True)
        scroll.configure(command=view.yview)
        for style, tone, style_font, before, after in (
            ("time", MUTED, detail, 6, 1), ("title", INK, bold, 0, 0), ("body", MUTED, body, 1, 5),
            ("closure", CLOSED, bold, 0, 0), ("detour", BLUE, bold, 0, 0), ("success", BALANCED, bold, 0, 0),
        ):
            view.tag_configure(style, foreground=tone, font=style_font, spacing1=before, spacing3=after)
        return view

    activity_text = text_tab("Activity")
    fleet_text = text_tab("Vans")
    stations_text = text_tab("Stations")

    def rewrite(view, draw):
        view.configure(state="normal")
        view.delete("1.0", "end")
        draw(view)
        view.yview_moveto(0)
        view.configure(state="disabled")

    def show_events(view):
        for event in reversed(playback.activity):
            view.insert("end", f"{number(event.minute)} min\n", "time")
            view.insert("end", event.title + "\n", event.kind if event.kind != "normal" else "title")
            if event.detail:
                view.insert("end", event.detail + "\n", "body")
            else:
                view.insert("end", "\n", "body")

    def show_fleet(view):
        for tid, truck in playback.frame.trucks.items():
            view.tag_configure(tid, foreground=names.colors[tid], font=bold, spacing1=5)
            view.insert("end", f"{names.trucks[tid]} · {van_status(truck)}\n", tid)
            view.insert("end", f"{van_location(truck, names)}. Carrying {truck.load} of {case.trucks[tid].capacity}.\n", "body")
            for trip in plan.get(tid, ()):
                view.insert("end", f"{names.stations[trip.pickup_station_id]} → {names.stations[trip.drop_station_id]} · {amount(trip.count)}\n", "body")
            if not plan.get(tid):
                view.insert("end", "No deliveries assigned.\n", "body")

    def show_stations(view):
        for sid, station in sorted(case.stations.items(), key=lambda entry: (entry[0] != selected, entry[0])):
            current = playback.frame.station_stock[sid]
            status, color = station_state(current, station.target)
            view.tag_configure(sid, foreground=color, font=bold, spacing1=4)
            view.insert("end", f"{names.stations[sid]}\n", sid)
            view.insert("end", f"{current} available · {station.target} target · {status}\n", "body")

    def update_map():
        _draw_network(canvas, playback, caption_font, count_font, selected, select_station)

    def select_station(sid):
        nonlocal selected
        selected = sid
        refresh_station()
        rewrite(stations_text, show_stations)
        notebook.select(2)
        update_map()

    def refresh_station():
        if selected is not None:
            station = case.stations[selected]
            current = playback.frame.station_stock[selected]
            status, color = station_state(current, station.target)
            marker_detail.configure(text=f"{names.stations[selected]}  ·  {current} available / {station.target} target  ·  {status}",
                                    foreground=color)

    def refresh():
        frame, result = playback.frame, playback.result
        started = any(truck.status == "moving" for truck in frame.trucks.values()) or frame.minute > 0
        if result is not None:
            status, tone = ("Complete", BALANCED) if result.complete else ("Incomplete", CLOSED)
        else:
            status, tone = ("In progress", BLUE) if started else ("Ready", INK)
        metrics["status"].configure(text=status, foreground=tone)
        needed = sum(max(0, station.target - frame.station_stock[sid]) for sid, station in case.stations.items())
        metrics["unmet"].configure(text=str(needed), foreground=CLOSED if needed else BALANCED)
        metrics["distance"].configure(text=f"{number(result.distance_km)} km" if result is not None else "—")
        metrics["time"].configure(text=f"{number(result.makespan_minutes)} min" if result is not None else "—")
        detours.configure(text=f"Detours {sum(event.kind == 'detour' for event in playback.activity)}")
        for tid, truck in frame.trucks.items():
            van_chips[tid].configure(text=f"{names.trucks[tid]} · {truck.load}/{case.trucks[tid].capacity}")
        clock.configure(text=f"{number(frame.minute)} min elapsed\n{number(case.deadline_minutes)} min deadline")
        previous_button.configure(state="normal" if playback.can_go_back else "disabled")
        step_button.configure(state="disabled" if result is not None else "normal")
        play_button.configure(state="disabled" if result is not None else "normal",
                              text="Pause" if timer is not None else "Play")
        rewrite(activity_text, show_events)
        rewrite(fleet_text, show_fleet)
        rewrite(stations_text, show_stations)
        refresh_station()
        update_map()

    def stop_timer():
        nonlocal timer
        if timer is not None:
            root.after_cancel(timer)
            timer = None

    def advance():
        stop_timer()
        playback.step()
        refresh()

    def go_back():
        stop_timer()
        playback.previous_step()
        refresh()

    def play_step():
        nonlocal timer
        timer = None
        playback.step()
        if not playback.done:
            timer = root.after(600, play_step)
        refresh()

    def toggle_play():
        if timer is not None:
            stop_timer()
            refresh()
        elif not playback.done:
            play_step()

    def reset():
        nonlocal selected
        stop_timer()
        selected = None
        marker_detail.configure(text="Select a colored station marker for its details.", foreground=MUTED)
        playback.reset(restart_factory())
        refresh()

    play_button = button(controls, "Play", toggle_play, primary=True)
    previous_button = button(controls, "Previous step", go_back)
    step_button = button(controls, "Next step", advance)
    reset_button = button(controls, "Reset", reset)
    for control in (play_button, previous_button, step_button, reset_button):
        control.pack(side="left", padx=(0, 6))
    canvas.bind("<Configure>", lambda _: update_map())
    root.protocol("WM_DELETE_WINDOW", lambda: (stop_timer(), root.destroy()))
    refresh()
    root.mainloop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review scooter deliveries on a live road map")
    parser.add_argument("--case", help="Path to a benchmark v2 case JSON")
    parser.add_argument("--strategy", default="distance", choices=("distance", "earliest"))
    parser.add_argument("--reference-plan", action="store_true", help="Use fixed trips for the road closure demonstration")
    parser.add_argument("--text", action="store_true", help="Print the activity replay in the terminal")
    args = parser.parse_args(argv)
    try:
        case = load_demo_case(args.case)
        factory, plan = simulator_factory(case, args.strategy, args.reference_plan)
        simulator = factory()
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: error: {error}\n")
    if args.text:
        run_text_demo(case, simulator)
        return 0
    try:
        launch_tk_demo(case, simulator, restart_factory=factory, plan=plan)
    except _TkUnavailable as error:
        print(f"Tkinter unavailable: {error}. Showing the simulation in text mode.", file=sys.stderr)
        run_text_demo(case, simulator)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
