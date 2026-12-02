"""Export PPTX to PDF, render PDF to PNG and assemble review thumbnails."""
from __future__ import annotations

import argparse
from math import ceil
import os
from pathlib import Path
import re
from shutil import which
from subprocess import CalledProcessError, TimeoutExpired, run
import sys
from tempfile import TemporaryDirectory


PAGE = re.compile(r"slide-(\d+)\.png", re.IGNORECASE)


def input_file(path: Path, suffix: str) -> Path:
    if path.suffix.lower() != suffix or not path.is_file():
        raise ValueError(f"Expected a readable {suffix} file: {path}")
    return path.resolve()


def need_binary(value: str) -> str:
    if resolved := which(value):
        return resolved
    if Path(value).is_file():
        return str(Path(value).resolve())
    raise ValueError(f"Executable unavailable: {value}")


def libreoffice() -> str | None:
    if override := os.environ.get("SOFFICE_PATH"):
        return need_binary(override)
    for command in ("soffice.com", "soffice", "libreoffice"):
        if candidate := which(command):
            return candidate
    if os.name == "nt":
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            if prefix := os.environ.get(variable):
                candidate = Path(prefix) / "LibreOffice/program/soffice.com"
                if candidate.is_file():
                    return str(candidate)
    return None


def export_pdf(args: argparse.Namespace) -> None:
    source = input_file(args.pptx, ".pptx")
    target = args.output.resolve()
    if target.suffix.lower() != ".pdf":
        raise ValueError("PDF output must have a .pdf suffix")
    office = libreoffice() if args.engine != "powerpoint" else None
    engine = args.engine
    if engine == "auto":
        engine = "libreoffice" if office else "powerpoint" if os.name == "nt" else "libreoffice"
    if engine == "libreoffice" and not office:
        raise ValueError("Install LibreOffice or set SOFFICE_PATH to its executable.")
    if engine == "powerpoint" and os.name != "nt":
        raise ValueError("PowerPoint automation uses Windows. Choose --engine libreoffice.")

    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".export-", dir=target.parent) as directory:
        staging = Path(directory)
        if engine == "libreoffice":
            run([office, "-env:UserInstallation=" + (staging / "profile").as_uri(),
                 "--headless", "--convert-to", "pdf:impress_pdf_Export",
                 "--outdir", str(staging), str(source)], check=True, timeout=120)
            generated = staging / source.with_suffix(".pdf").name
        else:
            generated = staging / "export.pdf"
            powershell = need_binary("powershell.exe")
            helper = Path(__file__).resolve().with_name("export_powerpoint.ps1")
            run([powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "RemoteSigned",
                 "-File", str(helper), "-InputPath", str(source), "-OutputPath", str(generated)],
                check=True, timeout=120)
        if not generated.is_file():
            raise ValueError(f"{engine} did not produce a PDF")
        with generated.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise ValueError(f"{engine} returned an invalid PDF")
        generated.replace(target)
    print(f"Exported with {engine}: {target}")


def render_pdf(args: argparse.Namespace) -> None:
    source = input_file(args.pdf, ".pdf")
    target = args.output.resolve()
    if target.exists():
        raise ValueError(f"Use a fresh rendered-pages directory: {target}")
    poppler = need_binary(os.environ.get("PDFTOPPM_PATH", "pdftoppm"))
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".render-", dir=target.parent) as scratch:
        staging = Path(scratch) / "pages"
        staging.mkdir()
        run([poppler, "-png", "-scale-to", str(args.scale), str(source), str(staging / "slide")],
            check=True, timeout=240)
        pages = list(staging.glob("slide-*.png"))
        if not pages:
            raise ValueError("Poppler produced no pages")
        staging.rename(target)
    print(f"Rendered {len(pages)} page(s): {target}")


def contact_sheet(args: argparse.Namespace) -> None:
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError as error:
        raise ValueError("Install Pillow: python -m pip install -r requirements.txt") from error
    if not args.pages.is_dir():
        raise ValueError(f"Page directory is missing: {args.pages}")
    pages = sorted((int(match.group(1)), file) for file in args.pages.iterdir()
                   if file.is_file() and (match := PAGE.fullmatch(file.name)))
    if not pages:
        raise ValueError("No slide-*.png frames found")
    if args.output.suffix.lower() != ".png":
        raise ValueError("Contact sheet must use a .png suffix")
    columns = min(args.columns, len(pages))
    rows = ceil(len(pages) / columns)
    thumb_width, thumb_height = args.width, round(args.width * 9 / 16)
    gutter, label_height = 16, 24
    canvas = Image.new("RGB", (columns * (thumb_width + gutter) + gutter,
                               rows * (thumb_height + label_height + gutter) + gutter), "#131c2b")
    draw = ImageDraw.Draw(canvas)
    for index, (number, frame) in enumerate(pages):
        with Image.open(frame) as image:
            thumb = ImageOps.contain(image.convert("RGB"), (thumb_width, thumb_height), Image.Resampling.LANCZOS)
        x = gutter + (index % columns) * (thumb_width + gutter)
        y = gutter + (index // columns) * (thumb_height + label_height + gutter)
        canvas.paste(thumb, (x + (thumb_width - thumb.width) // 2, y + (thumb_height - thumb.height) // 2))
        draw.text((x, y + thumb_height + 4), f"Slide {number}", fill="#f3f3ef")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(args.output, "PNG")
    print(f"Contact sheet for {len(pages)} page(s): {args.output.resolve()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    export = commands.add_parser("export", help="export PPTX as PDF")
    export.add_argument("pptx", type=Path)
    export.add_argument("--output", required=True, type=Path)
    export.add_argument("--engine", choices=("auto", "libreoffice", "powerpoint"), default="auto")
    export.set_defaults(action=export_pdf)

    render = commands.add_parser("render", help="render PDF pages")
    render.add_argument("pdf", type=Path)
    render.add_argument("--output", required=True, type=Path)
    render.add_argument("--scale", type=int, choices=range(320, 4097), default=1600, metavar="PIXELS")
    render.set_defaults(action=render_pdf)

    contact = commands.add_parser("contact", help="assemble a PNG contact sheet")
    contact.add_argument("pages", type=Path)
    contact.add_argument("--output", required=True, type=Path)
    contact.add_argument("--columns", type=int, choices=range(1, 13), default=4)
    contact.add_argument("--width", type=int, choices=range(128, 801), default=300, metavar="PIXELS")
    contact.set_defaults(action=contact_sheet)
    args = parser.parse_args()
    try:
        args.action(args)
    except (CalledProcessError, TimeoutExpired, OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
