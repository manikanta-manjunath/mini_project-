# README visual system

The README artwork uses a restrained academic layout with a clean,
anime-opening-inspired motion layer. GitHub loads local animated SVG files, and
the README switches between dark and light variants with `<picture>`.

## Palette

| Color | Role |
|---|---|
| `#03071e` | Near-black navy for dark backgrounds and light-theme body text |
| `#6600a5` | Deep purple for secondary bands, borders, and monogram fields |
| `#3b0ed1` | Blue-violet for primary bands, links, and main badges |
| `#a10efd` | Violet for glow, accent bands, and gradient centers |
| `#ffaa00` | Amber for highlights, recycling arrows, and status emphasis |
| `#fafa0f` | Yellow for the single spark, monogram initials, and title underline |
| `#ffffff` | Main light surface and high-contrast dark-theme text |
| `#f4f1fb` | Secondary light panel and muted dark-theme text |

Amber and yellow are not used as text on a light background. Text inside light
assets uses `#03071e`; text inside dark assets uses `#ffffff` or `#f4f1fb`.

## Logo concept

The logo combines three ideas:

- three interlocking bands form an impossible hexagonal battery cell;
- three curved arrow segments represent the recycling loop; and
- Li, Co, Ni, and Mn nodes connect like a small neural network.

The serif wordmark keeps the project academic, while the monospaced labels and
grid lines provide the technical accent. `logo-animated-dark.svg` and
`logo-animated-light.svg` use a 20-second recycling orbit, a soft core pulse,
shifting Penrose bands, sequential neural lines, and slow sparks. The animated
logo appears above the main README header.

## Editing and regeneration

Each SVG is hand-written and can be edited in a text editor or a vector editor
such as Inkscape. Preserve the `viewBox`, `<title>`, `<desc>`, palette, and system
font stacks when changing a file.

| Asset family | Canvas | Purpose |
|---|---:|---|
| `logo*.svg` | 512 × 512 | Standalone project mark and optional motion variant |
| `header-*.svg` | 1280 × 300 | README header with title and tagline |
| `divider-*.svg` | 1280 × 8 | Section separator |
| `elements-*.svg` | 1280 × 140 | Li, Co, Ni, and Mn periodic tiles |
| `flow-*.svg` | 1280 × 200 | Feed-to-recovery pipeline |
| `section-title-*.svg` | 1280 × 70 | Decorative draw-in titles; real Markdown headings remain below them |
| `verification-scan-*.svg` | 1280 × 120 | Decorative verification scan; real statuses remain in Markdown |
| `avatar-*-*.svg` | 240 × 300 | Animated team frames with downloaded or placeholder portraits |
| `monogram-*.svg` | 240 × 300 | Animated guidance frames |
| `social-preview.svg` | 1280 × 640 | Editable source for the repository preview image |

Regenerate the PNG preview with:

```bash
inkscape assets/social-preview.svg \
  --export-type=png \
  --export-filename=assets/social-preview.png \
  --export-width=1280 \
  --export-height=640
```

## GitHub social preview

`assets/social-preview.png` must be uploaded manually under repository
**Settings → General → Social preview**. Keeping the PNG in the repository does
not automatically make GitHub use it as the social card.

## Motion vocabulary and timing

| Motion | Timing | Purpose |
|---|---:|---|
| Header title draw and light sweep | 10 s loop | Introduces the project without changing the searchable title text |
| Header orbit and neural sequence | 10 s loop | Connects recycling, target metals, and machine learning |
| Standalone logo orbit | 20 s loop | Provides the slowest ambient motion |
| Divider pulse | 5 s loop | Marks section boundaries with one travelling highlight |
| Section-title draw and spark | 8 s loop | Gives each section a consistent opening cue |
| Element glow wave | 6 s loop | Moves attention from Li through Co, Ni, and Mn |
| Pipeline data packet | 8 s loop | Explains the feed-to-recovery direction |
| Verification scan | 8 s loop | Adds atmosphere without replacing the factual scoreboard |
| Avatar and guide rings | 20 s rotation, 5 s pulse | Frames people without animating their names or roles |

The title glitch is shorter than 150 ms and occurs once per 10-second loop.
Movement uses transforms and opacity wherever practical. Stroke dash offset is
reserved for the title-drawing effect.

## Reduced motion

Every animated SVG includes a complete static frame. Motion classes are hidden
by default and enabled only inside
`@media (prefers-reduced-motion: no-preference)`. Static counterparts for the
original header, divider, element strip, flow strip, avatar placeholder, and
guide monograms use the `*-static.svg` suffix.

## Contributor frames

Generate the four contributor frames with:

```bash
python3 scripts/build_avatar_frames.py
```

All handles are currently TBD, so the default command uses the placeholder
silhouette and prints the affected names. Once a handle is confirmed, supply it
without the `@` symbol:

```bash
python3 scripts/build_avatar_frames.py \
  --handle manikanta-m=confirmed-handle
```

Downloads are cached under `assets/_cache/`, which is Git-ignored. Pillow is
optional; when installed, it normalizes downloaded avatars to a 220 × 220 PNG
before embedding them as base64. Without Pillow, the downloaded PNG is embedded
at its original dimensions and fitted by the SVG.

## Previewing animation assets

Open an SVG directly in a browser to inspect its full loop. Export a
representative static frame with Inkscape when reviewing layout or contrast:

```bash
inkscape assets/header-dark.svg \
  --export-type=png \
  --export-filename=/tmp/header-dark.png
```
