"""Capture collision-free presentation frames from the live simulation data."""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scooter_rebalance import demo, demo_view as view  # noqa: E402


def _font(size, bold=False):
    from PIL import ImageFont

    windows = "segoeuib.ttf" if bold else "segoeui.ttf"
    linux = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for candidate in (Path("C:/Windows/Fonts") / windows, Path("/usr/share/fonts/truetype/dejavu") / linux, linux):
        try:
            return ImageFont.truetype(str(candidate), size=size)
        except OSError:
            pass
    return ImageFont.load_default()


def _wrap(draw, text, font, width):
    line = ""
    for word in text.split():
        trial = f"{line} {word}" if line else word
        if line and draw.textlength(trial, font=font) > width:
            yield line
            line = word
        else:
            line = trial
    if line:
        yield line


def _render(case, names, frame, events, result, destination):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (1440, 810), demo.PAGE)
    draw = ImageDraw.Draw(image)
    heading, bold, body, small = _font(25, True), _font(16, True), _font(15), _font(13)
    draw.rounded_rectangle((16, 16, 1424, 84), radius=12, fill=demo.WHITE, outline=demo.BORDER)
    draw.text((34, 31), "Scooter Rebalancer", font=heading, fill=view.INK)
    draw.text((318, 39), view.scenario_title(case), font=body, fill=view.MUTED)
    draw.text((1145, 39), f"{view.number(frame.minute)} min elapsed", font=bold, fill=view.BLUE)

    left, top, width, height = 16, 104, 1000, 690
    draw.rectangle((left, top, left + width, top + height), fill=view.MAP_BG, outline=demo.BORDER)
    for x in range(left + 32, left + width, 32):
        draw.line((x, top, x, top + height), fill=view.GRID)
    for y in range(top + 32, top + height, 32):
        draw.line((left, y, left + width, y), fill=view.GRID)
    label_height = 42
    positions = view.compute_node_layout(case.nodes, width, height, view.map_margin(width, height, label_height))
    points = {nid: (x + left, y + top) for nid, (x, y) in positions.items()}
    roads = defaultdict(list)
    for edge in case.edges.values():
        roads[tuple(sorted((edge.from_node, edge.to_node)))].append(edge)
    for start, end in roads:
        draw.line((points[start], points[end]), fill=demo.WHITE, width=7)
        draw.line((points[start], points[end]), fill=view.ROAD, width=3)
    for tid, truck in frame.trucks.items():
        for eid in view.van_route_edges(truck):
            edge = case.edges[eid]
            draw.line((points[edge.from_node], points[edge.to_node]), fill=names.colors[tid], width=4)
    for (start, end), edges in roads.items():
        closed = [edge for edge in edges if edge.id in frame.closed_edge_ids]
        if closed:
            x1, y1 = points[start]
            x2, y2 = points[end]
            length = max(1, ((x2 - x1)**2 + (y2 - y1)**2)**0.5)
            for i in range(0, int(length), 12):
                a, b = i / length, min(i + 7, length) / length
                draw.line((x1 + (x2-x1)*a, y1 + (y2-y1)*a, x1 + (x2-x1)*b, y1 + (y2-y1)*b),
                          fill=view.CLOSED, width=4)

    stations = {station.node_id: station for station in case.stations.values()}
    for nid, (x, y) in points.items():
        station = stations.get(nid)
        if station is None:
            draw.ellipse((x-4, y-4, x+4, y+4), fill=view.MUTED)
            continue
        _, tone = view.station_state(frame.station_stock[station.id], station.target)
        draw.ellipse((x-11, y-11, x+11, y+11), fill=demo.WHITE, outline=tone, width=3)
        draw.ellipse((x-3, y-3, x+3, y+3), fill=tone)

    for label in view.map_labels(case, frame, names, positions, width, height, label_height,
                                 lambda title, detail: max(draw.textlength(title, font=small),
                                                           draw.textlength(detail, font=small))):
        rect = label.bounds
        draw.rounded_rectangle((rect.left+left, rect.top+top, rect.right+left, rect.bottom+top),
                               radius=7, fill=demo.WHITE, outline=demo.BORDER)
        cx = left + (rect.left + rect.right) / 2
        for line, y, color in ((label.title, rect.top+top+4, view.INK),
                               (label.detail, rect.top+top+22, view.MUTED)):
            draw.text((cx - draw.textlength(line, font=small) / 2, y), line, font=small, fill=color)

    for tid, (x, y) in view.truck_positions(case, frame, positions).items():
        x, y = x + left, y + top
        color = names.colors[tid]
        draw.rectangle((x-14, y-9, x+4, y+6), fill=color, outline=demo.WHITE)
        draw.polygon(((x+4, y-7), (x+9, y-7), (x+14, y-1), (x+14, y+6), (x+4, y+6)),
                     fill=color, outline=demo.WHITE)
        for wheel in (x-8, x+8):
            draw.ellipse((wheel-3, y+4, wheel+3, y+10), fill=view.INK)

    sidebar = (1032, top, 1424, top+height)
    draw.rounded_rectangle(sidebar, radius=12, fill=demo.WHITE, outline=demo.BORDER)
    draw.text((1050, 120), "Run overview", font=heading, fill=view.INK)
    needed = sum(max(0, station.target - frame.station_stock[sid]) for sid, station in case.stations.items())
    distance = f"{view.number(result.distance_km)} km" if result is not None else "Pending"
    finish = f"{view.number(result.makespan_minutes)} min" if result is not None else "Pending"
    if result is not None:
        status = "Complete" if result.complete else "Incomplete"
    else:
        status = "Ready" if all(truck.status == "waiting" for truck in frame.trucks.values()) else "In progress"
    for idx, (caption, text) in enumerate((("Delivery status", status), ("Scooters still needed", str(needed)),
                                         ("Total distance", distance), ("Last van finish", finish))):
        x, y = 1048 + (idx % 2)*181, 160 + (idx//2)*58
        draw.rounded_rectangle((x, y, x+172, y+51), radius=8, fill=demo.PAGE)
        draw.text((x+10, y+5), caption, font=small, fill=view.MUTED)
        draw.text((x+10, y+23), text, font=bold, fill=view.INK)
    draw.text((1050, 286), "Activity", font=heading, fill=view.INK)
    y = 328
    shades = {"closure": view.CLOSED, "detour": view.BLUE, "success": view.BALANCED}
    for event in reversed(events):
        titles = list(_wrap(draw, event.title, bold, 349))
        detail = list(_wrap(draw, event.detail, body, 349))
        block_height = 22 + 20*len(titles) + 19*len(detail)
        if y + block_height > 780:
            break
        draw.text((1050, y), f"{view.number(event.minute)} min", font=small, fill=view.MUTED)
        y += 16
        for line in titles:
            draw.text((1050, y), line, font=bold, fill=shades.get(event.kind, view.INK))
            y += 20
        for line in detail:
            draw.text((1050, y), line, font=body, fill=view.MUTED)
            y += 19
        y += 6

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", help="Path to a benchmark v2 case JSON")
    parser.add_argument("--strategy", default="distance", choices=("distance", "earliest"))
    parser.add_argument("--reference-plan", action="store_true")
    parser.add_argument("--out-dir", type=Path, default=Path("docs/images"))
    args = parser.parse_args(argv)
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        parser.exit(2, "PNG capture requires Pillow.\n")

    try:
        case = demo.load_demo_case(args.case)
        factory, _ = demo.simulator_factory(case, args.strategy, args.reference_plan)
        playback = demo.Playback(case, factory())
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")

    def capture(filename):
        output = args.out_dir / filename
        _render(case, playback.names, playback.frame, playback.activity, playback.result, output)
        print(f"Saved: {output}")

    capture("01_initial_min0.png")
    closure_saved = detour_saved = False
    while not playback.simulator.done:
        playback.step()
        frame = playback.frame
        if frame.applied_closures and not closure_saved:
            capture(f"02_closure_min{frame.minute:g}.png")
            closure_saved = True
        if frame.reroutes and not detour_saved:
            capture(f"03_reroute_min{frame.minute:g}.png")
            detour_saved = True
    capture(f"04_final_min{playback.frame.minute:g}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
