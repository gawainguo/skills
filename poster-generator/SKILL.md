---
name: poster-generator
description: Generate Xiaohongshu-style minimal vertical PNG poster sets from long Chinese article text. Use when Codex needs to turn an article, essay, note, transcript, or long-form Chinese copy into one title poster plus ordered content posters, with 3:4 mobile layouts, 100-200 Chinese characters per content page, PNG output files under output/yyyy-mm-dd-title/, and a manifest for review.
---

# Poster Generator

## Workflow

1. Read the complete article before designing or rendering.
2. Identify a concise title. If the user did not provide one, derive it from the article topic without adding unsupported claims.
3. Normalize whitespace and paragraphs while preserving the original meaning and order.
4. Split body text into content pages. Prefer original paragraphs; split long paragraphs at sentence or semantic boundaries; merge short adjacent paragraphs when they are related.
5. Generate exactly one title page and at least one content page.
6. Keep every page in the same 3:4 vertical ratio. Use 1080 x 1440 px when rendering bitmaps.
7. Save PNG outputs under `output/yyyy-mm-dd-title/`, with ordered file names such as `01-title.png`, `02-content.png`, and `manifest.json`.
8. Verify page count, text order, text fit, readability, and visual consistency before responding.

## Generation Script

Use `scripts/generate_posters.py` for the default implementation. It produces PNG poster images plus a JSON manifest by default. The script creates SVG internally, then renders PNG with the first available local renderer among `rsvg-convert`, macOS `sips`, ImageMagick, or Chrome/Chromium.

```bash
python3 /path/to/poster-generator/scripts/generate_posters.py article.txt \
  --output-root output \
  --title "文章标题" \
  --author "作者" \
  --date "2026-07-01" \
  --tag "写作" \
  --tag "成长"
```

Use `--format svg` only when the user explicitly wants SVG files. Use `--format both` or `--keep-svg` when SVG source files should be retained next to PNG outputs.

If the user provides article text directly instead of a file, create a temporary text file in the workspace and pass it to the script.

Use script output as the source of truth for:

- output directory
- ordered poster file list
- page type: `title` or `content`
- page number and total pages
- text assigned to each page
- PNG renderer used, when PNG output is requested

## Text Rules

- Keep each content page around 100-200 Chinese characters when possible.
- Do not split inside a sentence unless the sentence itself is too long to fit.
- Preserve original order and meaning.
- Do not invent extra article content.
- Use optional section headings only when they improve scanning and are grounded in the article.
- Avoid extra explanatory text on content pages.

## Visual Rules

- Use Xiaohongshu-style minimalism: clean layout, strong readability, warm white or light neutral background, soft black text, one low-saturation accent color, generous margins, and consistent alignment.
- Avoid loud gradients, dense decoration, heavy shadows, complex backgrounds, sticker-like elements, unrelated icons, and marketing slogans.
- Make title, body, metadata, and page markers visually distinct but restrained.
- Check that no text is clipped, overflowing, or overlapping on any page.

## Quality Gate

Before finishing, confirm:

- There is exactly one title poster.
- There is at least one content poster.
- Content page text usually stays within 100-200 Chinese characters.
- Every poster uses a 3:4 vertical layout.
- Files are saved under `output/yyyy-mm-dd-title/`.
- Poster image files use `.png` unless the user explicitly requested another format.
- File names sort in reading order.
- The manifest matches the rendered files.
- The original article meaning and order are preserved.
