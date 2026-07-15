#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

WIDTH = 1080
HEIGHT = 1440
TARGET_MIN = 100
TARGET_MAX = 200

BG = "#F8F5EF"
INK = "#24211D"
MUTED = "#7A746B"
ACCENT = "#B9826A"
SOFT = "#E9E1D5"


def normalize_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_title_and_body(text, explicit_title=None):
    text = normalize_text(text)
    if explicit_title:
        return explicit_title.strip(), text

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "未命名文章", ""

    first = lines[0]
    if len(first) <= 32 and not first.endswith(("。", "！", "？", "；")):
        return first, "\n".join(lines[1:]).strip() or first

    sentence = re.split(r"[。！？!?；;]", first)[0].strip()
    title = sentence[:24].strip("，,、：: ")
    return title or "未命名文章", text


def sentence_split(text):
    pieces = re.findall(r".+?(?:[。！？!?；;]|$)", text, flags=re.S)
    return [re.sub(r"\s+", " ", p).strip() for p in pieces if p.strip()]


def split_long_sentence(sentence, max_chars=TARGET_MAX):
    chunks = []
    current = ""
    parts = re.split(r"([，,、：:])", sentence)
    merged = []
    for i in range(0, len(parts), 2):
        part = parts[i]
        punct = parts[i + 1] if i + 1 < len(parts) else ""
        if part or punct:
            merged.append(part + punct)
    for part in merged or [sentence]:
        if len(current) + len(part) <= max_chars:
            current += part
        else:
            if current:
                chunks.append(current.strip())
            while len(part) > max_chars:
                chunks.append(part[:max_chars].strip())
                part = part[max_chars:]
            current = part
    if current:
        chunks.append(current.strip())
    return chunks


def split_article(body):
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n|\n", body) if p.strip()]
    units = []
    for para in paragraphs:
        if len(para) <= TARGET_MAX:
            units.append(para)
            continue
        for sentence in sentence_split(para):
            if len(sentence) > TARGET_MAX:
                units.extend(split_long_sentence(sentence))
            else:
                units.append(sentence)

    pages = []
    current = ""
    for unit in units:
        if not current:
            current = unit
            continue
        if len(current) < TARGET_MIN and len(current) + len(unit) <= TARGET_MAX:
            current += "\n" + unit
        elif len(current) + len(unit) <= TARGET_MAX and len(unit) < TARGET_MIN:
            current += "\n" + unit
        else:
            pages.append(current.strip())
            current = unit
    if current:
        pages.append(current.strip())

    refined = []
    for page in pages:
        if len(page) > TARGET_MAX:
            refined.extend(split_long_sentence(page))
        else:
            refined.append(page)
    return [p for p in refined if p.strip()] or [body.strip()]


def safe_slug(title):
    cleaned = re.sub(r'[\\/:*?"<>|#%&{}$!@+=`~\s]+', "-", title.strip())
    cleaned = cleaned.strip("-")
    return cleaned[:40] or "untitled"


def char_units(ch):
    if ch == "\n":
        return 0
    east = unicodedata.east_asian_width(ch)
    if east in ("W", "F"):
        return 1.0
    if ch in "，。！？；：、,.!?;:()（）[]【】":
        return 0.55
    return 0.58


def wrap_text(text, font_size, max_width):
    max_units = max_width / font_size
    lines = []
    for raw in text.splitlines():
        current = ""
        units = 0.0
        for ch in raw.strip():
            u = char_units(ch)
            if current and units + u > max_units:
                lines.append(current)
                current = ch
                units = u
            else:
                current += ch
                units += u
        if current:
            lines.append(current)
    return lines


def text_block(lines, x, y, font_size, line_height, fill=INK, weight=400, anchor="start", cls=""):
    attrs = [
        f'x="{x}"',
        f'y="{y}"',
        f'font-size="{font_size}"',
        f'font-weight="{weight}"',
        f'fill="{fill}"',
        f'text-anchor="{anchor}"',
    ]
    if cls:
        attrs.append(f'class="{cls}"')
    out = [f"<text {' '.join(attrs)}>"]
    for i, line in enumerate(lines):
        dy = 0 if i == 0 else line_height
        out.append(f'<tspan x="{x}" dy="{dy}">{escape(line)}</tspan>')
    out.append("</text>")
    return "\n".join(out)


def svg_shell(content):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
<style>
text {{
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif;
  letter-spacing: 0;
}}
</style>
<rect width="100%" height="100%" fill="{BG}"/>
{content}
</svg>
'''


def render_title_page(title, subtitle, author, date_text, tags):
    title_size = 76 if len(title) <= 14 else 64 if len(title) <= 24 else 54
    title_lines = wrap_text(title, title_size, 800)
    subtitle_lines = wrap_text(subtitle, 34, 760)[:3] if subtitle else []
    y_title = 510 - max(0, len(title_lines) - 1) * 44

    meta = " · ".join([v for v in [author, date_text] if v])
    tag_text = " ".join([f"#{tag.strip('#')}" for tag in tags if tag.strip()])

    parts = [
        f'<rect x="86" y="86" width="908" height="1268" rx="0" fill="none" stroke="{SOFT}" stroke-width="2"/>',
        f'<line x1="166" y1="344" x2="286" y2="344" stroke="{ACCENT}" stroke-width="8" stroke-linecap="round"/>',
        text_block(title_lines, 166, y_title, title_size, math.floor(title_size * 1.25), INK, 650),
    ]
    if subtitle_lines:
        parts.append(text_block(subtitle_lines, 166, y_title + len(title_lines) * title_size * 1.32 + 54, 34, 52, MUTED, 400))
    if tag_text:
        parts.append(text_block(wrap_text(tag_text, 28, 760)[:2], 166, 1090, 28, 42, ACCENT, 500))
    if meta:
        parts.append(text_block([meta], 166, 1230, 26, 36, MUTED, 400))
    return svg_shell("\n".join(parts))


def render_content_page(text, page_index, total_pages):
    body_size = 42
    body_lines = wrap_text(text, body_size, 780)
    while len(body_lines) > 14 and body_size > 34:
        body_size -= 2
        body_lines = wrap_text(text, body_size, 780)
    line_height = math.floor(body_size * 1.58)
    block_height = (len(body_lines) - 1) * line_height + body_size
    y = max(300, int((HEIGHT - block_height) / 2))
    marker = f"{page_index:02d} / {total_pages:02d}"

    parts = [
        text_block([marker], 914, 154, 28, 36, MUTED, 500, anchor="end"),
        f'<line x1="166" y1="{y - 84}" x2="244" y2="{y - 84}" stroke="{ACCENT}" stroke-width="7" stroke-linecap="round"/>',
        text_block(body_lines, 166, y, body_size, line_height, INK, 430),
        f'<circle cx="166" cy="1248" r="5" fill="{ACCENT}"/>',
        text_block([f"第 {page_index - 1} 页"], 190, 1258, 25, 34, MUTED, 400),
    ]
    return svg_shell("\n".join(parts))


def build_subtitle(pages):
    first = re.sub(r"\s+", "", pages[0]) if pages else ""
    first = re.split(r"[。！？!?；;]", first)[0]
    return first[:42]


def run_command(cmd, timeout=60):
    return subprocess.run(
        cmd,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
    )


def find_chrome():
    candidates = [
        os.environ.get("POSTER_CHROME_PATH"),
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("microsoft-edge"),
        shutil.which("msedge"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def render_png_with_rsvg(svg_path, png_path):
    rsvg = shutil.which("rsvg-convert")
    if not rsvg:
        raise RuntimeError("rsvg-convert not found")
    run_command([rsvg, "-w", str(WIDTH), "-h", str(HEIGHT), "-f", "png", "-o", str(png_path), str(svg_path)])


def render_png_with_magick(svg_path, png_path):
    magick = shutil.which("magick") or shutil.which("convert")
    if not magick:
        raise RuntimeError("ImageMagick not found")
    if Path(magick).name == "magick":
        cmd = [magick, "-background", BG, "-size", f"{WIDTH}x{HEIGHT}", str(svg_path), str(png_path)]
    else:
        cmd = [magick, "-background", BG, "-size", f"{WIDTH}x{HEIGHT}", str(svg_path), str(png_path)]
    run_command(cmd)


def render_png_with_sips(svg_path, png_path):
    sips = shutil.which("sips")
    if not sips or sys.platform != "darwin":
        raise RuntimeError("sips not found")
    run_command([sips, "-s", "format", "png", str(svg_path), "--out", str(png_path)])


def render_png_with_chrome(svg_path, png_path):
    chrome = find_chrome()
    if not chrome:
        raise RuntimeError("Chrome/Chromium not found")

    last_error = None
    for headless_flag in ("--headless=new", "--headless"):
        with tempfile.TemporaryDirectory() as profile_dir:
            cmd = [
                chrome,
                headless_flag,
                "--disable-gpu",
                "--hide-scrollbars",
                "--run-all-compositor-stages-before-draw",
                "--force-device-scale-factor=1",
                f"--window-size={WIDTH},{HEIGHT}",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={png_path.resolve()}",
                svg_path.resolve().as_uri(),
            ]
            try:
                run_command(cmd, timeout=30)
                if png_path.exists():
                    return
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                last_error = exc
    raise RuntimeError(f"Chrome render failed: {last_error}")


def convert_svg_to_png(svg_paths):
    renderers = [
        ("rsvg-convert", render_png_with_rsvg),
        ("sips", render_png_with_sips),
        ("imagemagick", render_png_with_magick),
        ("chrome", render_png_with_chrome),
    ]
    errors = []
    for name, renderer in renderers:
        try:
            for svg_path in svg_paths:
                renderer(svg_path, svg_path.with_suffix(".png"))
            return name
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    raise RuntimeError(
        "Unable to render PNG files. Install rsvg-convert, ImageMagick, or Chrome/Chromium; "
        "or rerun with --format svg. Tried: " + "; ".join(errors)
    )


def write_posters(args):
    source = Path(args.article)
    article = source.read_text(encoding="utf-8")
    title, body = extract_title_and_body(article, args.title)
    pages = split_article(body)
    today = args.date or dt.date.today().isoformat()
    out_dir = Path(args.output_root) / f"{today}-{safe_slug(title)}"
    out_dir.mkdir(parents=True, exist_ok=True)

    total = len(pages) + 1
    output_format = args.format
    manifest = {
        "title": title,
        "date": today,
        "total_pages": total,
        "size": {"width": WIDTH, "height": HEIGHT, "ratio": "3:4"},
        "format": output_format,
        "pages": [],
    }

    svg_files = []

    title_file = out_dir / "01-title.svg"
    title_file.write_text(
        render_title_page(title, build_subtitle(pages), args.author, today, args.tag),
        encoding="utf-8",
    )
    svg_files.append(title_file)
    manifest["pages"].append({
        "type": "title",
        "page": 1,
        "total": total,
        "text": title,
        "file": title_file.name,
    })

    for idx, page_text in enumerate(pages, start=2):
        file_path = out_dir / f"{idx:02d}-content.svg"
        file_path.write_text(render_content_page(page_text, idx, total), encoding="utf-8")
        svg_files.append(file_path)
        manifest["pages"].append({
            "type": "content",
            "page": idx,
            "total": total,
            "text": page_text,
            "char_count": len(re.sub(r"\s+", "", page_text)),
            "file": file_path.name,
        })

    if output_format in ("png", "both"):
        renderer = convert_svg_to_png(svg_files)
        manifest["renderer"] = renderer
        for page in manifest["pages"]:
            page["file"] = str(Path(page["file"]).with_suffix(".png"))
            if output_format == "both":
                page["source_file"] = str(Path(page["file"]).with_suffix(".svg"))
        if output_format == "png" and not args.keep_svg:
            for svg_file in svg_files:
                svg_file.unlink()

    manifest_file = out_dir / "manifest.json"
    manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output_dir": str(out_dir), "manifest": str(manifest_file), "total_pages": total}, ensure_ascii=False, indent=2))


def parse_args():
    parser = argparse.ArgumentParser(description="Generate a minimal Xiaohongshu-style poster set from Chinese article text.")
    parser.add_argument("article", help="UTF-8 text file containing the article.")
    parser.add_argument("--output-root", default="output", help="Root directory for generated poster folders.")
    parser.add_argument("--title", help="Explicit article title.")
    parser.add_argument("--author", default="", help="Optional author/source metadata.")
    parser.add_argument("--date", help="Date used in output folder name, default: today.")
    parser.add_argument("--tag", action="append", default=[], help="Optional topic tag. Can be repeated.")
    parser.add_argument("--format", choices=("png", "svg", "both"), default="png", help="Output image format, default: png.")
    parser.add_argument("--keep-svg", action="store_true", help="Keep intermediate SVG files when outputting PNG.")
    return parser.parse_args()


if __name__ == "__main__":
    write_posters(parse_args())
