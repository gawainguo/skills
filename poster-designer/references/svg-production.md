# SVG Production Guide

## Authoring rules

- Declare `xmlns="http://www.w3.org/2000/svg"`, numeric `width`, numeric `height`, and `viewBox="0 0 width height"` on the root element.
- Use a coordinate system equal to output pixels unless a print workflow requires physical units.
- Group layers with stable IDs such as `background`, `artwork`, `headline`, `details`, and `footer`.
- Keep non-generated copy as `<text>` and `<tspan>` nodes in the editable master. Set `x`, `y`, `font-family`, `font-size`, `font-weight`, and line positions explicitly.
- Put reusable gradients, masks, clips, patterns, symbols, and filters in `<defs>`.
- Prefer SVG-native shapes and paths. Avoid `<foreignObject>`, browser-only CSS, scripts, animation, and unsupported blend effects in delivery art.
- Escape XML characters in copy: `&` as `&amp;`, `<` as `&lt;`, and `>` as `&gt;` when needed.

## Asset portability

- Embed raster imagery as a `data:` URL when the SVG must be self-contained.
- For generated hand-lettering, keep the approved transparent PNG as a separate source asset and embed the same pixels as a `data:` URL in the delivery SVG. Add an accessible label or `<title>` containing the exact phrase.
- Do not leave `http:`, `https:`, or unresolved file paths in `<image>` or `<use>` references.
- Preserve an image's aspect ratio intentionally with `preserveAspectRatio`; inspect crops after rendering.
- Keep a user-supplied logo undistorted and follow its clear-space rules.

## Text reliability

- Verify the chosen font exists in the rendering environment.
- Prefer live text for facts, long copy, small text, and content that must remain editable or searchable.
- Limit generated lettering to short display copy. Inspect the rendered asset character by character, reject malformed or extra glyphs, and record its exact phrase in accessible SVG metadata.
- Use explicit `<tspan x="…" dy="…">` lines instead of automatic wrapping.
- Avoid depending on `dominant-baseline` for precise cross-renderer alignment; visually verify it if used.
- Use `text-anchor` intentionally and ensure the declared `x` coordinate matches the alignment model.
- Retain the editable master. If path conversion is required for portability, export a separately named outlined copy.

## Effects and performance

- Keep filter regions large enough to prevent shadow or blur clipping.
- Use subtle grain and repeated motifs efficiently; avoid thousands of unique nodes when a pattern or symbol works.
- Test transparency before JPEG export and provide an explicit background color.

## Preflight

1. Parse the SVG and match `width`, `height`, and `viewBox` to the brief.
2. Search for placeholders, hidden copy, missing glyphs, and external references.
3. Render at final pixel size.
4. Inspect the full composition and zoom into small text, logos, masks, and edge effects.
5. Verify the raster's actual dimensions, then deliver it beside the SVG master.
