# Poster Design Guide

## Choose a direction

Translate the brief into five explicit decisions before drawing:

1. **Mood:** restrained, energetic, premium, playful, editorial, technological, nostalgic, or handmade.
2. **Composition:** centered monument, asymmetric editorial grid, modular information board, full-bleed image, or type-led field.
3. **Density:** sparse, balanced, or information-rich.
4. **Surface:** flat, grainy, glossy, paper-like, photographic, or geometric.
5. **Type personality:** neutral grotesk, humanist sans, serif editorial, condensed display, rounded, or monospaced.

When a reference exists, describe these traits from the image. Preserve the user's desired feeling while making an original composition.

## Pick a canvas

Honor explicit dimensions first. Otherwise choose for the intended channel and state the assumption:

| Use | Suggested pixels | Ratio |
| --- | ---: | ---: |
| General portrait social poster | 1080 × 1440 | 3:4 |
| Story / vertical screen | 1080 × 1920 | 9:16 |
| Square social post | 1080 × 1080 | 1:1 |
| Landscape announcement | 1920 × 1080 | 16:9 |
| A4 print at 300 dpi | 2480 × 3508 | 1:1.414 |

Keep critical content at least 5% of the short edge from the canvas boundary unless intentional bleed is required. For print, clarify bleed, color profile, and final physical size; SVG-to-raster export alone does not create a press-ready CMYK file.

## Build hierarchy

- Make the headline the first read and one supporting message the second.
- Group date, time, place, price, and contact details by meaning rather than scattering them.
- Use scale before adding decoration. Limit the system to a small number of type sizes and weights.
- Manually set SVG line breaks with `<tspan>`; never depend on browser text wrapping.
- Shorten supporting copy before shrinking it below a legible size.

## Select color

- Start with one background, one main text color, and one accent; add colors only when they carry a role.
- Test the lightest small text against its actual background, including gradients and imagery.
- Reuse palette values through CSS variables or named classes in the SVG.
- Avoid pure black/white by reflex; choose tinted neutrals when they better support the mood.

## Select fonts

- Choose the text production method by role, not by habit. Installed fonts provide predictable copy, fast editing, searchability, and reliable small-size rendering. Generated hand-lettering provides a unique illustrative voice but behaves as artwork rather than editable text.
- Use fixed fonts for paragraphs, factual details, legal copy, dates, prices, locations, URLs, and any content likely to change.
- Consider generated hand-lettering for one short focal headline or decorative phrase when the concept calls for an original handwritten, painted, cut-paper, dimensional, or otherwise illustrative treatment.
- When using generated lettering, keep the phrase short, supply the exact text verbatim, verify every character visually, remove the background, preserve a standalone transparent asset, and embed it in the SVG. Disclose that the generated text is not directly editable.
- Avoid mixing multiple generated lettering styles in one poster. Pair one expressive generated headline with a restrained fixed-font system for supporting information.
- Verify font availability locally before authoring the final SVG.
- For Simplified Chinese sans, consider installed families such as `Source Han Sans SC`, `Noto Sans CJK SC`, `PingFang SC`, or `Microsoft YaHei`.
- For Simplified Chinese serif, consider installed families such as `Source Han Serif SC`, `Noto Serif CJK SC`, `Songti SC`, or `SimSun`.
- Pair at most two type families unless the concept depends on expressive type mixing.
- Set a fallback stack that covers both CJK and Latin glyphs. Do not silently substitute a decorative Latin font for Chinese text.
- Do not copy, bundle, or embed a font unless its license permits it. When font portability is mandatory, obtain an approved font or convert a duplicate delivery version to paths while retaining an editable live-text SVG.

## Fit copy safely

- Approve the exact copy before fine-tuning line breaks.
- Check punctuation hanging at line starts, isolated final characters, ambiguous date formats, and broken number-unit pairs.
- Preserve URLs, phone numbers, prices, hashtags, and handles as indivisible runs when possible.
- If copy cannot fit, revise hierarchy or wording with the user; do not compress letterforms until readability suffers.
