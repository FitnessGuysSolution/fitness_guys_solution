"""Capture presentation frames (before closure, closure, reroute, final) into docs/images/."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

# Ensure repository root is importable when executed as `python scripts/capture_demo_frames.py`.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scooter_rebalance import demo  # noqa: E402


def _collect_all_steps(case: Any, sim: Any) -> list[tuple[Any, list[tuple[str, Any]], Any | None]]:
    """Advance simulator from initial snapshot() to done and record every frame."""
    records: list[tuple[Any, list[tuple[str, Any]], Any | None]] = []
    history: list[tuple[str, Any]] = []

    frame = sim.snapshot()
    history = demo.collect_reroute_history(frame, history)
    res = sim.result() if sim.done else None
    records.append((frame, list(history), res))

    while not sim.done:
        nxt = sim.step()
        if nxt is None:
            break
        frame = nxt
        history = demo.collect_reroute_history(frame, history)
        res = sim.result() if sim.done else None
        records.append((frame, list(history), res))

    return records


def _select_key_frames(
    records: list[tuple[Any, list[tuple[str, Any]], Any | None]],
) -> list[tuple[str, Any, list[tuple[str, Any]], Any | None]]:
    """Pick milestone frames for presentation slides."""
    selected: list[tuple[str, Any, list[tuple[str, Any]], Any | None]] = []

    # 1. Initial state before departure / closure (minute 0, first snapshot).
    f0, h0, r0 = records[0]
    selected.append(("01_initial_min0.png", f0, h0, r0))

    # 2. Closure frame (when applied_closures is non-empty, e.g. minute 1 in edge_closure_detour).
    for frame, hist, res in records:
        if getattr(frame, "applied_closures", ()):
            selected.append((f"02_closure_min{frame.minute:g}.png", frame, hist, res))
            break

    # 3. Reroute frame (when reroutes is non-empty, e.g. minute 2 from X in edge_closure_detour).
    for frame, hist, res in records:
        if getattr(frame, "reroutes", ()):
            selected.append((f"03_reroute_min{frame.minute:g}.png", frame, hist, res))
            break

    # 4. Final frame with SimulationResult (e.g. minute 8, 4.9 km).
    f_last, h_last, r_last = records[-1]
    selected.append((f"04_final_min{f_last.minute:g}.png", f_last, h_last, r_last))

    return selected


def _render_frame_pillow(
    case: Any,
    frame: Any,
    reroute_history: list[tuple[str, Any]],
    result: Any | None,
    output_path: Path,
) -> None:
    """Render high-DPI PNG matching demo.py layout without requiring an X11 display."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1360, 765  # 16:9 slide-ready resolution
    map_w = 780
    img = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("DejaVuSans-Bold.ttf", 18)
        font_bold = ImageFont.truetype("DejaVuSans-Bold.ttf", 14)
        font_reg = ImageFont.truetype("DejaVuSans.ttf", 13)
        font_mono = ImageFont.truetype("DejaVuSansMono.ttf", 13)
        font_mono_bold = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 13)
    except OSError:
        font_title = font_bold = font_reg = font_mono = font_mono_bold = ImageFont.load_default()

    # Top header bar
    draw.rectangle([0, 0, width, 48], fill="#0f172a")
    header = (
        f"Case: {case.id} ({case.period})  |  Minute: {frame.minute:g}  |  "
        f"Status: {'COMPLETED' if result is not None else 'IN PROGRESS'}"
    )
    if result is not None:
        header += f"  |  Total: {result.distance_km:.1f} km, {result.makespan_minutes:g} min"
    draw.text((20, 14), header, fill="#f8fafc", font=font_title)

    # Left map panel
    draw.rectangle([16, 62, map_w, height - 16], fill="#f8fafc", outline="#cbd5e1", width=2)
    pos_raw = demo.compute_node_layout(case.nodes, width=float(map_w - 16), height=float(height - 78), margin=90.0)
    pos = {nid: (x + 16.0, y + 62.0) for nid, (x, y) in pos_raw.items()}

    remaining_set: set[str] = set()
    for tf in frame.trucks.values():
        remaining_set.update(tf.remaining_edge_ids)

    # Edges
    for eid in sorted(case.edges.keys()):
        edge = case.edges[eid]
        if edge.from_node not in pos or edge.to_node not in pos:
            continue
        x1, y1 = pos[edge.from_node]
        x2, y2 = pos[edge.to_node]

        is_closed = eid in frame.closed_edge_ids
        is_rem = eid in remaining_set
        if is_closed:
            color = "#dc2626"
            line_w = 4
            label_bg = "#fee2e2"
        elif is_rem:
            color = "#d97706"
            line_w = 5
            label_bg = "#fef3c7"
        else:
            color = "#64748b"
            line_w = 2
            label_bg = "#f1f5f9"

        # Offset parallel opposite edges slightly so bidirectional labels don't overlap.
        dx, dy = x2 - x1, y2 - y1
        length = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        ox, oy = -dy / length * 7.0, dx / length * 7.0
        sx1, sy1, sx2, sy2 = x1 + ox, y1 + oy, x2 + ox, y2 + oy

        draw.line([(sx1, sy1), (sx2, sy2)], fill=color, width=line_w)

        # Arrowhead near target node
        ux, uy = dx / length, dy / length
        ax, ay = sx2 - ux * 28.0, sy2 - uy * 28.0
        px, py = -uy * 6.0, ux * 6.0
        draw.polygon(
            [(sx2 - ux * 18.0, sy2 - uy * 18.0), (ax + px, ay + py), (ax - px, ay - py)],
            fill=color,
        )

        mx, my = (sx1 + sx2) / 2.0, (sy1 + sy2) / 2.0
        draw.rectangle([mx - 24, my - 10, mx + 24, my + 10], fill=label_bg, outline=color, width=1)
        draw.text((mx - 18, my - 7), eid, fill=color, font=font_mono_bold if (is_closed or is_rem) else font_mono)

    # Map stations by node
    stations_by_node: dict[str, list[Any]] = {}
    for sid in sorted(case.stations.keys()):
        st = case.stations[sid]
        stations_by_node.setdefault(st.node_id, []).append(st)

    for nid in sorted(pos.keys()):
        nx, ny = pos[nid]
        st_list = stations_by_node.get(nid, [])
        if st_list:
            draw.ellipse([nx - 24, ny - 24, nx + 24, ny + 24], fill="#dbeafe", outline="#1d4ed8", width=3)
            draw.text((nx - 6, ny - 9), nid, fill="#0f172a", font=font_bold)
            st_summary = ", ".join(
                f"{s.id}:{frame.station_stock.get(s.id, s.available)}/{s.target}" for s in st_list
            )
            draw.rectangle([nx - 48, ny + 28, nx + 48, ny + 48], fill="#eff6ff", outline="#93c5fd")
            draw.text((nx - 42, ny + 31), st_summary, fill="#1e3a8a", font=font_mono_bold)
        else:
            draw.ellipse([nx - 18, ny - 18, nx + 18, ny + 18], fill="#e2e8f0", outline="#475569", width=2)
            draw.text((nx - 5, ny - 8), nid, fill="#0f172a", font=font_bold)

    # Trucks
    truck_colors = ["#2563eb", "#0d9488", "#9333ea", "#d97706", "#db2777"]
    for idx, tid in enumerate(sorted(frame.trucks.keys())):
        tf = frame.trucks[tid]
        tcolor = truck_colors[idx % len(truck_colors)]
        if tf.node_id is not None and tf.node_id in pos:
            tx, ty = pos[tf.node_id]
            tx += (idx - 0.5) * 18.0
            ty -= 34.0
        elif tf.active_edge is not None and tf.active_edge.edge_id in case.edges:
            edge = case.edges[tf.active_edge.edge_id]
            x1, y1 = pos[edge.from_node]
            x2, y2 = pos[edge.to_node]
            span = max(1e-9, tf.active_edge.arrive_minute - tf.active_edge.depart_minute)
            frac = min(1.0, max(0.0, (frame.minute - tf.active_edge.depart_minute) / span))
            tx = x1 + (x2 - x1) * frac
            ty = y1 + (y2 - y1) * frac - 18.0
        else:
            continue

        draw.rectangle([tx - 24, ty - 12, tx + 24, ty + 12], fill=tcolor, outline="#ffffff", width=2)
        draw.text((tx - 19, ty - 8), f"{tid}:{tf.load}", fill="#ffffff", font=font_mono_bold)

    # Legend at bottom-left of map
    legend_y = height - 48
    draw.rectangle([28, legend_y - 6, map_w - 14, height - 24], fill="#ffffff", outline="#cbd5e1")
    draw.line([(40, legend_y + 7), (70, legend_y + 7)], fill="#64748b", width=2)
    draw.text((76, legend_y), "Открыто", fill="#334155", font=font_reg)
    draw.line([(160, legend_y + 7), (190, legend_y + 7)], fill="#dc2626", width=4)
    draw.text((196, legend_y), "Закрыто", fill="#dc2626", font=font_bold)
    draw.line([(285, legend_y + 7), (315, legend_y + 7)], fill="#d97706", width=5)
    draw.text((321, legend_y), "Остаток пути", fill="#b45309", font=font_bold)
    draw.rectangle([450, legend_y - 1, 488, legend_y + 15], fill="#2563eb")
    draw.text((495, legend_y), "Фургон:груз", fill="#1e293b", font=font_reg)

    # Right panel: route sheet & reroute log
    panel_x = map_w + 16
    draw.rectangle([panel_x, 62, width - 16, height - 16], fill="#f8fafc", outline="#cbd5e1", width=2)
    text_block = demo.format_frame_text(case, frame, reroute_history, result)
    y_cursor = 76
    for raw_line in text_block.splitlines():
        is_highlight = (
            raw_line.startswith("Closed edges:")
            or raw_line.startswith("Applied closures")
            or raw_line.startswith("RESULT:")
            or raw_line.strip().startswith("t=")
        )
        fill_c = "#dc2626" if "Closed" in raw_line or "Applied" in raw_line else (
            "#047857" if raw_line.startswith("RESULT:") else "#0f172a"
        )
        # Wrap long lines to fit right panel width
        max_chars = 64
        chunks = [raw_line[i : i + max_chars] for i in range(0, max(1, len(raw_line)), max_chars)]
        for chunk in chunks:
            if y_cursor > height - 34:
                break
            draw.text((panel_x + 14, y_cursor), chunk, fill=fill_c, font=font_mono_bold if is_highlight else font_mono)
            y_cursor += 20

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Capture PNG screenshots of demo simulation frames")
    parser.add_argument("--case", default=None, help="Path to benchmark v2 case JSON")
    parser.add_argument("--strategy", default="distance", choices=("distance", "earliest"))
    parser.add_argument("--reference-plan", action="store_true", help="Use fixed reference trips")
    parser.add_argument("--out-dir", default="docs/images", help="Output directory for PNG screenshots")
    args = parser.parse_args(argv)

    m = demo._load_models_module()
    case = demo._load_case_arg(args.case, m)
    factory, _ = demo._create_simulator_for_case(
        case, m, strategy=args.strategy, reference_plan=args.reference_plan
    )
    sim = factory()

    records = _collect_all_steps(case, sim)
    milestones = _select_key_frames(records)
    out_dir = Path(args.out_dir)

    for filename, frame, hist, res in milestones:
        target = out_dir / filename
        _render_frame_pillow(case, frame, hist, res, target)
        print(f"Saved: {target}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
