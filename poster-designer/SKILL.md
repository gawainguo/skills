---
name: poster-designer
description: Create polished, copy-accurate posters as SVG-based originals with dynamically generated custom lettering for theme copy by default and editable font typography for supporting information, then export them to PNG or JPEG. Use when Codex needs to design a poster, campaign key visual, event notice, promotional graphic, social-media poster, Chinese long-form visual, or other typography-led artwork from a brief, rough idea, supplied copy, brand assets, or reference images; also use to revise, proofread, resize, validate, or rasterize an existing SVG poster.
---

# Poster Designer

Create the poster from brief to verified deliverables. Treat the SVG as the source of truth. Dynamically generate original, non-stock lettering for theme copy by default. Use live font-based text for supporting and accuracy-critical information. Use an existing font for theme copy only when the user explicitly requests that treatment.

Resolve every bundled script and reference path relative to the directory containing this `SKILL.md`.

## Workflow

Follow these steps in order. Do not deliver before every applicable quality gate passes.

### 1. Establish the brief and style

- Record purpose, audience, placement, required dimensions, language, mandatory copy, brand constraints, output formats, and deadline-sensitive facts.
- Classify text roles before designing. Treat the headline, campaign slogan, theme phrase, and other primary display copy as theme copy; dynamically generate original lettering for these roles unless the user explicitly requests an existing font. Keep factual and supporting copy editable by default.
- Do not infer an exception from silence, convenience, a tight deadline, or a generic request for editability. If the user requires the theme copy itself to remain live text or names an existing font for it, record that explicit exception before using font-based theme typography.
- Inspect every supplied reference image with the image-viewing tool. Extract reusable attributes such as composition, density, palette, texture, type personality, and mood. Do not merely label the style or reproduce a reference wholesale.
- If no reference is supplied, derive a direction from the user's words. Ask one concise question only when a missing choice would materially change the outcome; otherwise state a reasonable assumption and continue.
- Read [references/design-guide.md](references/design-guide.md) when choosing a direction, dimensions, palette, or type system.

### 2. Write and structure the copy

- Use the user's supplied copy as authoritative. Preserve names, dates, prices, locations, URLs, handles, disclaimers, and calls to action exactly unless explicitly asked to rewrite them.
- Turn a rough idea into a hierarchy: eyebrow or category, headline, supporting line, essential details, call to action, and legal/credit line as needed.
- Keep one primary message. Remove redundant claims and match length to the intended viewing distance and format.
- Mark unprovided factual details as pending instead of inventing them.
- Proofread the final copy before drawing. For Chinese, verify character choice, punctuation, dates, units, mixed Chinese/Latin spacing, and line breaks.

### 3. Design the editable SVG

- Use the exact requested canvas size. If none is given, select a channel-appropriate size from the design guide and disclose it.
- Build an intentional grid, safe area, focal point, reading order, contrast system, and spacing rhythm.
- Choose the typography source by role:
  - Use installed or user-provided fonts for body copy, dates, prices, locations, URLs, disclaimers, calls to action, and any text that must remain editable, searchable, or frequently updated. Verify font availability and licensing, and specify practical fallbacks.
  - Dynamically generate original, non-stock lettering for every headline, campaign slogan, theme phrase, or other primary display phrase by default. Use the `imagegen` skill for this lettering and follow its transparency workflow. Do not substitute an installed, bundled, user-provided, or commercially available font merely because it resembles the intended style.
  - Use an existing font for theme copy only when the user explicitly asks for font-based theme typography, names a font, or explicitly requires that theme copy remain live and editable. Apply the exception only to the text roles covered by the request; it does not disable generated lettering for unrelated theme copy.
  - Do not use generated lettering for dense copy or accuracy-critical details. Do not silently replace editable text with a bitmap; disclose the tradeoff whenever generated lettering is used.
- For generated lettering, provide the exact text verbatim in the image prompt, prohibit extra characters, and inspect every glyph or character after generation. Regenerate any asset containing a substitution, omission, duplication, malformed character, or unreadable stroke.
- Remove the background cleanly, retain the standalone transparent asset, and embed the approved raster as a `data:` URL in the SVG. Give it adequate pixel resolution, an accessible label or `<title>`, and intentional sizing. Never leave the delivery SVG dependent on an unresolved local asset path.
- Author the poster directly as SVG with semantic groups and editable text for all non-generated copy. Use vector shapes, gradients, masks, filters, and embedded raster assets as appropriate.
- Read [references/svg-production.md](references/svg-production.md) before authoring or modifying an SVG.

### 4. Check copy and visual coherence

- Compare every visible text run against the approved copy character by character. For generated lettering, perform this check from the rendered pixels rather than trusting the prompt or filename.
- Confirm that every theme-copy role uses dynamically generated original lettering unless an explicit user-requested exception was recorded.
- Verify that title weight, color, illustration, texture, and detail density express the same style direction.
- Verify hierarchy at thumbnail size and legibility at 100% scale.
- Check contrast, alignment, balance, edge clearance, awkward line breaks, overlaps, and unintended clipping.
- Render a PNG preview and inspect it with the image-viewing tool. Iterate after inspection; do not infer visual correctness from SVG source alone.

### 5. Validate the technical artifact

Run the bundled checker before delivery:

```bash
python3 scripts/poster_svg.py poster.svg --expect 1080x1440
```

- Match `--expect` to the user-requested width and height.
- Resolve every reported error. Treat warnings about external assets, missing dimensions, empty copy, or risky SVG features as delivery blockers unless the user explicitly accepts them.
- Confirm that the SVG root has numeric `width`, `height`, and a matching `viewBox`.

### 6. Export requested raster formats

Use the same checker to validate and export from the approved SVG:

```bash
python3 scripts/poster_svg.py poster.svg --expect 1080x1440 --output poster.png
python3 scripts/poster_svg.py poster.svg --expect 1080x1440 --output poster.jpg --background '#FFFFFF'
```

If no supported renderer is installed, install one complete backend: librsvg (`rsvg-convert`), Inkscape, or both native Cairo and the CairoSVG Python package. When native Cairo already exists but the Python package is missing, install only the package into a temporary directory and expose it for the export command:

```bash
poster_renderer_dir=$(mktemp -d)
python3 -m pip install --target "$poster_renderer_dir" CairoSVG
PYTHONPATH="$poster_renderer_dir" python3 scripts/poster_svg.py poster.svg --expect 1080x1440 --output poster.png
```

Do not assume the temporary-install example provides the native Cairo library.

- Export PNG by default when transparency or crisp UI/social graphics matter.
- Use JPEG only when requested or when a smaller opaque photographic file is preferable; provide a background because JPEG has no alpha channel.
- Re-open every exported raster with the image-viewing tool and confirm its pixel dimensions.
- If the bundled script reports no available renderer, install or use one of its supported local backends rather than substituting Quick Look, `sips`, or a screenshot; those paths can crop or misrender SVG features.

### 7. Deliver the final package

- Deliver the SVG source, every standalone generated-lettering asset used by it, and every requested `.png`, `.jpg`, or `.jpeg` derivative with clear filenames.
- State the final pixel dimensions, chosen font families, which text is generated rather than live, and any non-obvious assumptions.
- Mention unresolved placeholders or font portability concerns explicitly.
- Link directly to the local artifacts. Do not deliver temporary previews as final files.

## Quality gates

Require all of the following:

- **Content:** no invented facts, typos, missing mandatory copy, accidental copy changes, or malformed generated lettering.
- **Design:** clear focal point, coherent style, dynamically generated non-stock theme lettering unless explicitly overridden by the user, deliberate supporting typography, adequate contrast, and no collision or clipping.
- **SVG:** valid XML, exact canvas dimensions, matching `viewBox`, live readable copy for non-generated text, exact verified content and accessible labeling for generated lettering, and no unresolved external assets.
- **Exports:** derived from the final SVG, exact requested pixel size, visually inspected, and in every requested format.

## Bundled resources

- `references/design-guide.md`: style discovery, dimensions, layout, color, type selection, and copy fitting.
- `references/svg-production.md`: portable SVG construction and preflight rules.
- `scripts/poster_svg.py`: validate SVG structure and dimensions, report visible copy, and export PNG/JPEG using an available local renderer.
