#!/usr/bin/env python3
"""Validate a poster SVG and optionally export an exact-size PNG or JPEG."""

from __future__ import annotations

import argparse
import ctypes.util
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
LENGTH_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(px|in|cm|mm|pt|pc)?\s*$", re.I)
EXPECTED_RE = re.compile(r"^\s*(\d+)\s*[xX×]\s*(\d+)\s*$")
UNIT_TO_PX = {"": 1.0, "px": 1.0, "in": 96.0, "cm": 96.0 / 2.54, "mm": 96.0 / 25.4, "pt": 96.0 / 72.0, "pc": 16.0}


class PosterError(RuntimeError):
    pass


def parse_length(value: str | None, label: str) -> float:
    if not value:
        raise PosterError(f"SVG root is missing {label}.")
    match = LENGTH_RE.match(value)
    if not match:
        raise PosterError(f"Unsupported {label} value {value!r}; use a numeric CSS length.")
    number = float(match.group(1))
    unit = (match.group(2) or "").lower()
    return number * UNIT_TO_PX[unit]


def parse_expected(value: str | None) -> tuple[int, int] | None:
    if not value:
        return None
    match = EXPECTED_RE.match(value)
    if not match:
        raise PosterError("--expect must look like WIDTHxHEIGHT, for example 1080x1440.")
    return int(match.group(1)), int(match.group(2))


def parse_view_box(value: str | None) -> tuple[float, float, float, float]:
    if not value:
        raise PosterError("SVG root is missing viewBox.")
    parts = re.split(r"[\s,]+", value.strip())
    if len(parts) != 4:
        raise PosterError(f"Invalid viewBox {value!r}; expected four numbers.")
    try:
        return tuple(float(part) for part in parts)  # type: ignore[return-value]
    except ValueError as exc:
        raise PosterError(f"Invalid numeric value in viewBox {value!r}.") from exc


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def visible_text(element: ET.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def inspect_svg(path: Path, expected: tuple[int, int] | None, allow_external: bool) -> tuple[int, int, list[str]]:
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError) as exc:
        raise PosterError(f"Cannot parse SVG: {exc}") from exc

    root = tree.getroot()
    if root.tag != f"{{{SVG_NS}}}svg":
        raise PosterError(f"The document root must be <svg> in the {SVG_NS} namespace.")

    width_float = parse_length(root.get("width"), "width")
    height_float = parse_length(root.get("height"), "height")
    x0, y0, view_width, view_height = parse_view_box(root.get("viewBox"))
    if width_float <= 0 or height_float <= 0 or view_width <= 0 or view_height <= 0:
        raise PosterError("Canvas dimensions must be greater than zero.")
    if abs(x0) > 0.001 or abs(y0) > 0.001:
        raise PosterError("Poster viewBox must start at 0 0.")
    if abs(width_float - view_width) > 0.01 or abs(height_float - view_height) > 0.01:
        raise PosterError(
            f"Canvas and viewBox differ: {width_float:g}x{height_float:g} vs {view_width:g}x{view_height:g}."
        )

    width = round(width_float)
    height = round(height_float)
    if abs(width_float - width) > 0.01 or abs(height_float - height) > 0.01:
        raise PosterError("Poster pixel dimensions must resolve to whole numbers.")
    if expected and (width, height) != expected:
        raise PosterError(f"Dimension mismatch: SVG is {width}x{height}, expected {expected[0]}x{expected[1]}.")

    copy_runs: list[str] = []
    external_refs: list[str] = []
    risky_elements: list[str] = []
    for element in root.iter():
        name = local_name(element.tag)
        if name == "text":
            text = visible_text(element)
            if text:
                copy_runs.append(text)
            else:
                risky_elements.append("empty <text>")
        if name in {"foreignObject", "script"}:
            risky_elements.append(f"<{name}>")
        if name in {"image", "use"}:
            href = element.get("href") or element.get(f"{{{XLINK_NS}}}href") or ""
            if href and not (href.startswith("data:") or href.startswith("#")):
                external_refs.append(href)

    if risky_elements:
        raise PosterError("Risky or empty SVG content: " + ", ".join(sorted(set(risky_elements))))
    if external_refs and not allow_external:
        raise PosterError("Unembedded external references: " + ", ".join(external_refs))
    if not copy_runs:
        print("WARNING: no live <text> content found; confirm that outlined-only copy is intentional.", file=sys.stderr)

    return width, height, copy_runs


def run(command: list[str]) -> None:
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise PosterError(f"Command failed ({' '.join(command)}): {detail}")


def load_cairosvg():
    try:
        import cairosvg  # type: ignore

        return cairosvg
    except ImportError:
        return None
    except OSError:
        pass

    candidates: list[Path] = []
    configured = os.environ.get("POSTER_CAIRO_LIBRARY")
    if configured:
        candidates.append(Path(configured).expanduser())
    candidates.extend([
        Path("/opt/homebrew/lib/libcairo.2.dylib"),
        Path("/usr/local/lib/libcairo.2.dylib"),
    ])
    candidates.extend(
        Path.home().glob(
            ".cache/codex-runtimes/*/dependencies/native/poppler/poppler/lib/libcairo.2.dylib"
        )
    )
    cairo_library = next((path for path in candidates if path.is_file()), None)
    if not cairo_library:
        return None

    for module_name in list(sys.modules):
        if module_name == "cairosvg" or module_name.startswith("cairosvg.") or module_name == "cairocffi" or module_name.startswith("cairocffi."):
            sys.modules.pop(module_name, None)
    original_find_library = ctypes.util.find_library
    ctypes.util.find_library = lambda name: (
        str(cairo_library) if name in {"cairo-2", "cairo", "libcairo-2"} else original_find_library(name)
    )
    try:
        import cairosvg  # type: ignore

        return cairosvg
    except (ImportError, OSError):
        return None
    finally:
        ctypes.util.find_library = original_find_library


def render_png(svg_path: Path, png_path: Path, width: int, height: int, scale: float) -> tuple[int, int]:
    target_width = round(width * scale)
    target_height = round(height * scale)
    if target_width <= 0 or target_height <= 0:
        raise PosterError("Rendered dimensions must be greater than zero.")

    cairosvg = load_cairosvg()
    if cairosvg:
        cairosvg.svg2png(
            url=str(svg_path),
            write_to=str(png_path),
            output_width=target_width,
            output_height=target_height,
        )
        return target_width, target_height

    if shutil.which("rsvg-convert"):
        run([
            "rsvg-convert",
            "--format", "png",
            "--width", str(target_width),
            "--height", str(target_height),
            "--output", str(png_path),
            str(svg_path),
        ])
        return target_width, target_height

    if shutil.which("inkscape"):
        run([
            "inkscape", str(svg_path),
            "--export-type=png",
            f"--export-filename={png_path}",
            f"--export-width={target_width}",
            f"--export-height={target_height}",
        ])
        return target_width, target_height

    raise PosterError("No reliable SVG renderer found. Install CairoSVG, librsvg, or Inkscape.")


def add_svg_background(svg_path: Path, output_path: Path, background: str) -> None:
    ET.register_namespace("", SVG_NS)
    tree = ET.parse(svg_path)
    root = tree.getroot()
    backdrop = ET.Element(
        f"{{{SVG_NS}}}rect",
        {"x": "0", "y": "0", "width": "100%", "height": "100%", "fill": background},
    )
    root.insert(0, backdrop)
    tree.write(output_path, encoding="utf-8", xml_declaration=True)


def render_jpeg(png_path: Path, jpeg_path: Path) -> None:
    if shutil.which("magick"):
        run(["magick", str(png_path), "-alpha", "off", str(jpeg_path)])
        return
    if shutil.which("ffmpeg"):
        run(["ffmpeg", "-y", "-i", str(png_path), "-vf", f"format=rgb24", str(jpeg_path)])
        return
    if shutil.which("sips"):
        run(["sips", "-s", "format", "jpeg", str(png_path), "--out", str(jpeg_path)])
        return
    try:
        from PIL import Image  # type: ignore

        with Image.open(png_path) as image:
            image.convert("RGB").save(jpeg_path, quality=95)
        return
    except ImportError as exc:
        raise PosterError("No PNG-to-JPEG converter found. Install Pillow, ImageMagick, or use macOS sips.") from exc


def read_raster_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as stream:
        signature = stream.read(24)
        if signature.startswith(b"\x89PNG\r\n\x1a\n") and len(signature) >= 24:
            return struct.unpack(">II", signature[16:24])
        if not signature.startswith(b"\xff\xd8"):
            raise PosterError(f"Unsupported or corrupt raster output: {path}")
        stream.seek(2)
        while True:
            byte = stream.read(1)
            if not byte:
                break
            if byte != b"\xff":
                continue
            while byte == b"\xff":
                byte = stream.read(1)
            marker = byte[0]
            if marker in {0xD8, 0xD9}:
                continue
            length_data = stream.read(2)
            if len(length_data) != 2:
                break
            segment_length = struct.unpack(">H", length_data)[0]
            if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                dimensions = stream.read(5)
                if len(dimensions) != 5:
                    break
                height, width = struct.unpack(">HH", dimensions[1:5])
                return width, height
            stream.seek(segment_length - 2, 1)
    raise PosterError(f"Cannot read raster dimensions: {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path, help="Input SVG poster")
    parser.add_argument("--expect", help="Required canvas size as WIDTHxHEIGHT")
    parser.add_argument("--output", type=Path, help="Optional .png, .jpg, or .jpeg output")
    parser.add_argument("--scale", type=float, default=1.0, help="Raster scale multiplier (default: 1)")
    parser.add_argument("--background", default="#FFFFFF", help="JPEG background color (default: #FFFFFF)")
    parser.add_argument("--allow-external", action="store_true", help="Allow non-embedded image/use references")
    args = parser.parse_args()

    try:
        expected = parse_expected(args.expect)
        svg_path = args.svg.expanduser().resolve()
        if not svg_path.is_file():
            raise PosterError(f"SVG file not found: {svg_path}")
        width, height, copy_runs = inspect_svg(svg_path, expected, args.allow_external)
        print(f"PASS SVG: {width}x{height}px; {len(copy_runs)} live text block(s)")
        for index, copy in enumerate(copy_runs, 1):
            print(f"TEXT {index}: {copy}")

        if args.output:
            output_path = args.output.expanduser().resolve()
            output_path.parent.mkdir(parents=True, exist_ok=True)
            suffix = output_path.suffix.lower()
            if suffix not in {".png", ".jpg", ".jpeg"}:
                raise PosterError("--output must end in .png, .jpg, or .jpeg.")
            if args.scale <= 0:
                raise PosterError("--scale must be greater than zero.")
            if suffix == ".png":
                raster_width, raster_height = render_png(svg_path, output_path, width, height, args.scale)
            else:
                with tempfile.TemporaryDirectory(prefix="poster-raster-") as temp_dir:
                    composite_svg = Path(temp_dir) / "poster-with-background.svg"
                    temp_png = Path(temp_dir) / "poster.png"
                    add_svg_background(svg_path, composite_svg, args.background)
                    raster_width, raster_height = render_png(composite_svg, temp_png, width, height, args.scale)
                    render_jpeg(temp_png, output_path)
            if not output_path.is_file() or output_path.stat().st_size == 0:
                raise PosterError(f"Renderer did not create a valid output file: {output_path}")
            actual_width, actual_height = read_raster_size(output_path)
            if (actual_width, actual_height) != (raster_width, raster_height):
                raise PosterError(
                    f"Raster dimension mismatch: output is {actual_width}x{actual_height}, "
                    f"expected {raster_width}x{raster_height}."
                )
            print(f"PASS EXPORT: {output_path} ({raster_width}x{raster_height}px)")
        return 0
    except PosterError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
