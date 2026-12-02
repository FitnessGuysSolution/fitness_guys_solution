"""Check basic OOXML integrity, referenced parts and approximate slide geometry."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from itertools import combinations
from math import cos, radians, sin
from pathlib import Path, PurePosixPath
from posixpath import join, normpath
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
EMU_PER_INCH = 914_400


@dataclass(frozen=True)
class Box:
    name: str
    left: float
    top: float
    right: float
    bottom: float
    check_overlap: bool

    @property
    def area(self) -> float:
        return (self.right - self.left) * (self.bottom - self.top)


def part_target(rels_path: str, target: str) -> str:
    path = unquote(urlsplit(target).path)
    base = PurePosixPath(rels_path).parent.parent.as_posix()
    if not path:
        item = PurePosixPath(rels_path).name
        return join(base, item.removesuffix(".rels"))
    return normpath(path.lstrip("/") if path.startswith("/") else join(base, path))


def collect_boxes(tree: ET.Element) -> list[Box]:
    shapes = tree.find(f"{{{P}}}cSld/{{{P}}}spTree")
    if shapes is None:
        raise ValueError("slide is missing its shape tree")
    transform_paths = {
        "sp": f"{{{P}}}spPr/{{{A}}}xfrm", "pic": f"{{{P}}}spPr/{{{A}}}xfrm",
        "cxnSp": f"{{{P}}}spPr/{{{A}}}xfrm",
        "graphicFrame": f"{{{P}}}xfrm", "grpSp": f"{{{P}}}grpSpPr/{{{A}}}xfrm",
    }
    boxes = []
    for index, shape in enumerate(shapes, 1):
        kind = shape.tag.rsplit("}", 1)[-1]
        transform_path = transform_paths.get(kind)
        if not transform_path:
            continue
        transform = shape.find(transform_path)
        if transform is None:
            continue
        off, ext = transform.find(f"{{{A}}}off"), transform.find(f"{{{A}}}ext")
        if off is None or ext is None:
            continue
        x, y = int(off.attrib["x"]), int(off.attrib["y"])
        w, h = int(ext.attrib["cx"]), int(ext.attrib["cy"])
        if min(w, h) < 0:
            raise ValueError(f"shape {index} has negative extent")
        spin = radians(int(transform.get("rot", "0")) / 60_000)
        bw = abs(w * cos(spin)) + abs(h * sin(spin))
        bh = abs(w * sin(spin)) + abs(h * cos(spin))
        mid_x, mid_y = x + w / 2, y + h / 2
        tag = shape.find(f"./*/{{{P}}}cNvPr")
        name = f"{kind} {index}" if tag is None else tag.get("name", "") or f"{kind} {index}"
        preset = shape.find(f"{{{P}}}spPr/{{{A}}}prstGeom")
        connector = kind == "cxnSp" or (preset is not None and preset.get("prst") in {"line", "lineInv"})
        decorative = name.lower().startswith(("decor:", "bg:"))
        boxes.append(Box(name, mid_x - bw / 2, mid_y - bh / 2, mid_x + bw / 2,
                         mid_y + bh / 2, not (connector or decorative)))
    return boxes


def geometry(boxes: list[Box], width: int, height: int, label: str, tolerance: float,
             threshold: float) -> tuple[list[str], list[str]]:
    outside = []
    overlapping = []
    for box in boxes:
        if (box.left < -tolerance or box.top < -tolerance
                or box.right > width + tolerance or box.bottom > height + tolerance):
            outside.append(f"{label}: {box.name!r} extends beyond the slide")
    for first, second in combinations(boxes, 2):
        if not (first.check_overlap and second.check_overlap):
            continue
        w = min(first.right, second.right) - max(first.left, second.left)
        h = min(first.bottom, second.bottom) - max(first.top, second.top)
        if min(w, h) <= tolerance:
            continue
        overlap = w * h / min(first.area, second.area)
        if overlap >= threshold:
            overlapping.append(f"{label}: {first.name!r} / {second.name!r} ({overlap:.0%} of smaller box)")
    return outside, overlapping


def inspect(path: Path, tolerance_inches: float, threshold: float) -> tuple[int, list[str], list[str]]:
    errors, warnings = [], []
    required = {"[Content_Types].xml", "_rels/.rels", "ppt/presentation.xml", "ppt/_rels/presentation.xml.rels"}
    with ZipFile(path) as archive:
        names = archive.namelist()
        files = set(names)
        if len(files) != len(names):
            raise ValueError("ZIP contains duplicate part names")
        if missing := required - files:
            raise ValueError("missing package parts: " + ", ".join(sorted(missing)))
        if corrupt := archive.testzip():
            raise ValueError("damaged ZIP member: " + corrupt)

        parts = {name: ET.fromstring(archive.read(name)) for name in names if name.endswith((".xml", ".rels"))}
        for name, rels in parts.items():
            if not name.endswith(".rels"):
                continue
            seen = set()
            for rel in rels.findall(f"{{{RELS}}}Relationship"):
                rel_id, target = rel.get("Id"), rel.get("Target")
                if not rel_id or rel_id in seen or not target:
                    errors.append(f"{name}: relation has a missing target or missing/duplicate ID")
                    continue
                seen.add(rel_id)
                if rel.get("TargetMode", "Internal") == "Internal" and part_target(name, target) not in files:
                    errors.append(f"{name}: missing referenced part {target!r}")

        presentation = parts["ppt/presentation.xml"]
        dimensions = presentation.find(f"{{{P}}}sldSz")
        if dimensions is None:
            raise ValueError("presentation has no slide dimensions")
        width, height = int(dimensions.attrib["cx"]), int(dimensions.attrib["cy"])
        if min(width, height) <= 0:
            raise ValueError("slide dimensions must be positive")
        slides = presentation.findall(f"{{{P}}}sldIdLst/{{{P}}}sldId")
        if not slides:
            raise ValueError("presentation has no slides")
        rel_file = "ppt/_rels/presentation.xml.rels"
        rels = {
            element.get("Id"): part_target(rel_file, element.attrib["Target"])
            for element in parts[rel_file].findall(f"{{{RELS}}}Relationship")
            if element.get("Target") and element.get("Type", "").endswith("/slide")
        }
        for i, slide in enumerate(slides, 1):
            title = f"slide {i}"
            name = rels.get(slide.get(f"{{{R}}}id"))
            if name not in parts or parts[name].tag != f"{{{P}}}sld":
                errors.append(title + ": missing or invalid slide relationship")
                continue
            boxes = collect_boxes(parts[name])
            outside, overlapping = geometry(boxes, width, height, title,
                                            tolerance_inches * EMU_PER_INCH, threshold)
            errors.extend(outside)
            warnings.extend(overlapping)
    return len(slides), errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--tolerance", type=float, default=0.02, metavar="INCHES")
    parser.add_argument("--overlap", type=float, default=0.10, metavar="FRACTION")
    parser.add_argument("--strict-overlap", action="store_true")
    args = parser.parse_args()
    if not (0 <= args.tolerance <= 1 and 0 < args.overlap <= 1):
        parser.error("tolerance and overlap threshold are out of range")
    try:
        count, errors, warnings = inspect(args.pptx, args.tolerance, args.overlap)
    except (BadZipFile, ET.ParseError, KeyError, OSError, RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    for warning in warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"{count} slide(s), {len(errors)} error(s), {len(warnings)} overlap warning(s)")
    return int(bool(errors or (warnings and args.strict_overlap)))


if __name__ == "__main__":
    raise SystemExit(main())
