"""Capture presentation frames (before closure, closure, reroute, final) into docs/images/."""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scooter_rebalance import demo  # noqa: E402


def _load_font(candidates: list[str], size: int) -> Any:
    from PIL import ImageFont

    for path_str in candidates:
        p = Path(path_str)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    for name in candidates:
        if "/" not in name and "\\" not in name:
            try:
                return ImageFont.truetype(name, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _load_fonts() -> dict[str, Any]:
    sans_candidates = [
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "DejaVuSans.ttf",
        "Arial.ttf",
    ]
    sans_bold_candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "Arial Bold.ttf",
    ]
    mono_candidates = [
        "C:/Windows/Fonts/consola.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "DejaVuSansMono.ttf",
        "Consolas",
    ]
    mono_bold_candidates = [
        "C:/Windows/Fonts/consolab.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "DejaVuSansMono-Bold.ttf",
        "Consolas Bold",
    ]
    return {
        "title": _load_font(sans_bold_candidates, 17),
        "bold": _load_font(sans_bold_candidates, 13),
        "reg": _load_font(sans_candidates, 12),
        "mono": _load_font(mono_candidates, 12),
        "mono_bold": _load_font(mono_bold_candidates, 12),
    }


def _text_size(draw: Any, text: str, font: Any) -> tuple[float, float]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return float(bbox[2] - bbox[0]), float(bbox[3] - bbox[1])


def _wrap_line(draw: Any, line: str, font: Any, max_width: float) -> list[str]:
    if not line:
        return [""]
    words = line.split(" ")
    wrapped: list[str] = []
    cur = ""
    for word in words:
        trial = word if not cur else f"{cur} {word}"
        w, _ = _text_size(draw, trial, font)
        if w <= max_width or not cur:
            cur = trial
        else:
            wrapped.append(cur)
            for chunk in textwrap.wrap(word, width=28) or [word]:
                cw, _ = _text_size(draw, chunk, font)
                if cw <= max_width:
                    cur = chunk
                else:
                    wrapped.append(chunk)
                    cur = ""
    if cur:
        wrapped.append(cur)
    return wrapped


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

    f0, h0, r0 = records[0]
    selected.append(("01_initial_min0.png", f0, h0, r0))

    for frame, hist, res in records:
        if getattr(frame, "applied_closures", ()):
            selected.append((f"02_closure_min{frame.minute:g}.png", frame, hist, res))
            break

    for frame, hist, res in records:
        if getattr(frame, "reroutes", ()):
            selected.append((f"03_reroute_min{frame.minute:g}.png", frame, hist, res))
            break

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
    """Render 16:9 PNG matching demo.py layout with English labels and clean spacing."""
    from PIL import Image, ImageDraw

    width, height = 1440, 810
    map_w = 820
    img = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(img)
    fonts = _load_fonts()

    # Top header bar
    draw.rectangle([0, 0, width, 48], fill="#0f172a")
    header = (
        f"Case: {case.id} ({case.period})  |  Minute: {frame.minute:g}  |  "
        f"Status: {'COMPLETED' if result is not None else 'IN PROGRESS'}"
    )
    if result is not None:
        header += f"  |  Total: {result.distance_km:.1f} km, {result.makespan_minutes:g} min"
    draw.text((20, 14), header, fill="#f8fafc", font=fonts["title"])

    # Left map panel
    map_top, map_bottom = 62, height - 16
    draw.rectangle([16, map_top, map_w, map_bottom], fill="#f8fafc", outline="#cbd5e1", width=2)
    pos_raw = demo.compute_node_layout(
        case.nodes,
        width=float(map_w - 16),
        height=float(map_bottom - map_top - 42),
        margin=95.0,
    )
    pos = {nid: (x + 16.0, y + map_top) for nid, (x, y) in pos_raw.items()}

    remaining_set: set[str] = set()
    for tf in frame.trucks.values():
        remaining_set.update(tf.remaining_edge_ids)

    # Edges and separated labels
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

        dx, dy = x2 - x1, y2 - y1
        length = max(1e-6, (dx * dx + dy * dy) ** 0.5)
        ux, uy = dx / length, dy / length
        nx_perp, ny_perp = -uy, ux

        # Separate opposite edges on the same pair of nodes
        line_offset = 6.5
        sx1, sy1 = x1 + nx_perp * line_offset, y1 + ny_perp * line_offset
        sx2, sy2 = x2 + nx_perp * line_offset, y2 + ny_perp * line_offset

        draw.line([(sx1, sy1), (sx2, sy2)], fill=color, width=line_w)

        ax, ay = sx2 - ux * 28.0, sy2 - uy * 28.0
        px, py = -uy * 6.0, ux * 6.0
        draw.polygon(
            [(sx2 - ux * 18.0, sy2 - uy * 18.0), (ax + px, ay + py), (ax - px, ay - py)],
            fill=color,
        )

        # Place label slightly off-center along perpendicular normal to avoid collisions
        t_pos = 0.42 if eid < f"{edge.to_node}_{edge.from_node}" else 0.58
        label_shift = 18.0
        mx = sx1 + (sx2 - sx1) * t_pos + nx_perp * label_shift
        my = sy1 + (sy2 - sy1) * t_pos + ny_perp * label_shift

        l_font = fonts["mono_bold"] if (is_closed or is_rem) else fonts["mono"]
        tw, th = _text_size(draw, eid, l_font)
        pad_x, pad_y = 5.0, 3.0
        draw.rectangle(
            [mx - tw / 2.0 - pad_x, my - th / 2.0 - pad_y, mx + tw / 2.0 + pad_x, my + th / 2.0 + pad_y],
            fill=label_bg,
            outline=color,
            width=1,
        )
        draw.text((mx - tw / 2.0, my - th / 2.0 - 1.0), eid, fill=color, font=l_font)

    # Stations and nodes
    stations_by_node: dict[str, list[Any]] = {}
    for sid in sorted(case.stations.keys()):
        st = case.stations[sid]
        stations_by_node.setdefault(st.node_id, []).append(st)

    for nid in sorted(pos.keys()):
        nx, ny = pos[nid]
        st_list = stations_by_node.get(nid, [])
        if st_list:
            draw.ellipse([nx - 24, ny - 24, nx + 24, ny + 24], fill="#dbeafe", outline="#1d4ed8", width=3)
            nw, nh = _text_size(draw, nid, fonts["bold"])
            draw.text((nx - nw / 2.0, ny - nh / 2.0 - 1.0), nid, fill="#0f172a", font=fonts["bold"])
            st_summary = ", ".join(
                f"{s.id}:{frame.station_stock.get(s.id, s.available)}/{s.target}" for s in st_list
            )
            sw, sh = _text_size(draw, st_summary, fonts["mono_bold"])
            draw.rectangle(
                [nx - sw / 2.0 - 6, ny + 28, nx + sw / 2.0 + 6, ny + 28 + sh + 6],
                fill="#eff6ff",
                outline="#93c5fd",
            )
            draw.text((nx - sw / 2.0, ny + 30), st_summary, fill="#1e3a8a", font=fonts["mono_bold"])
        else:
            draw.ellipse([nx - 18, ny - 18, nx + 18, ny + 18], fill="#e2e8f0", outline="#475569", width=2)
            nw, nh = _text_size(draw, nid, fonts["bold"])
            draw.text((nx - nw / 2.0, ny - nh / 2.0 - 1.0), nid, fill="#0f172a", font=fonts["bold"])

    # Trucks offset cleanly so they do not cover edge labels
    truck_colors = ["#2563eb", "#0d9488", "#9333ea", "#d97706", "#db2777"]
    for idx, tid in enumerate(sorted(frame.trucks.keys())):
        tf = frame.trucks[tid]
        tcolor = truck_colors[idx % len(truck_colors)]
        badge = f"{tid}:{tf.load}"
        bw, bh = _text_size(draw, badge, fonts["mono_bold"])
        box_w = bw + 12.0
        box_h = bh + 8.0

        if tf.node_id is not None and tf.node_id in pos:
            nx, ny = pos[tf.node_id]
            tx = nx + (idx - 0.5) * (box_w + 8.0)
            ty = ny - 42.0
        elif tf.active_edge is not None and tf.active_edge.edge_id in case.edges:
            edge = case.edges[tf.active_edge.edge_id]
            x1, y1 = pos[edge.from_node]
            x2, y2 = pos[edge.to_node]
            dx, dy = x2 - x1, y2 - y1
            length = max(1e-6, (dx * dx + dy * dy) ** 0.5)
            ux, uy = dx / length, dy / length
            nx_perp, ny_perp = -uy, ux
            span = max(1e-9, tf.active_edge.arrive_minute - tf.active_edge.depart_minute)
            frac = min(1.0, max(0.0, (frame.minute - tf.active_edge.depart_minute) / span))
            base_x = x1 + dx * frac
            base_y = y1 + dy * frac
            # Shift opposite to edge labels so truck badge and edge label stay apart
            tx = base_x - nx_perp * 22.0 + ux * ((idx - 0.5) * 10.0)
            ty = base_y - ny_perp * 22.0
        else:
            continue

        draw.rectangle([tx - box_w / 2.0, ty - box_h / 2.0, tx + box_w / 2.0, ty + box_h / 2.0], fill=tcolor, outline="#ffffff", width=2)
        draw.text((tx - bw / 2.0, ty - bh / 2.0 - 1.0), badge, fill="#ffffff", font=fonts["mono_bold"])

    # Legend bar in English
    legend_y = map_bottom - 34
    draw.rectangle([28, legend_y - 6, map_w - 14, map_bottom - 10], fill="#ffffff", outline="#cbd5e1")
    draw.line([(40, legend_y + 7), (70, legend_y + 7)], fill="#64748b", width=2)
    draw.text((76, legend_y), "Open", fill="#334155", font=fonts["reg"])

    draw.line([(135, legend_y + 7), (165, legend_y + 7)], fill="#dc2626", width=4)
    draw.text((171, legend_y), "Closed", fill="#dc2626", font=fonts["bold"])

    draw.line([(245, legend_y + 7), (275, legend_y + 7)], fill="#d97706", width=5)
    draw.text((281, legend_y), "Remaining path", fill="#b45309", font=fonts["bold"])

    draw.rectangle([415, legend_y - 1, 453, legend_y + 15], fill="#2563eb")
    draw.text((460, legend_y), "Truck:load", fill="#1e293b", font=fonts["reg"])

    # Right panel: route sheet and reroute log with proper word wrapping
    panel_x = map_w + 16
    draw.rectangle([panel_x, map_top, width - 16, map_bottom], fill="#f8fafc", outline="#cbd5e1", width=2)
    max_text_w = (width - 16 - panel_x) - 28.0
    text_block = demo.format_frame_text(case, frame, reroute_history, result)

    y_cursor = map_top + 14
    for raw_line in text_block.splitlines():
        is_highlight = (
            raw_line.startswith("Closed edges:")
            or raw_line.startswith("Applied closures")
            or raw_line.startswith("RESULT:")
            or raw_line.strip().startswith("t=")
        )
        fill_c = "#dc2626" if ("Closed" in raw_line or "Applied" in raw_line) else (
            "#047857" if raw_line.startswith("RESULT:") else "#0f172a"
        )
        font_use = fonts["mono_bold"] if is_highlight else fonts["mono"]
        for chunk in _wrap_line(draw, raw_line, font_use, max_text_w):
            if y_cursor > map_bottom - 20:
                break
            draw.text((panel_x + 14, y_cursor), chunk, fill=fill_c, font=font_use)
            y_cursor += 19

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
