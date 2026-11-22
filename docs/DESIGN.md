# README visual system

The README artwork uses a restrained academic layout with a small futuristic
accent. All visuals are static SVG except the optional animated logo, and the
README switches between dark and light variants with `<picture>`.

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
grid lines provide the technical accent. `logo-animated.svg` and
`logo-animated-light.svg` rotate only the outer recycling ring over 20 seconds.
Their embedded media query replaces the rotating group with a static group when
the viewer prefers reduced motion. The animated logo is not used in the README.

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
| `avatar-placeholder*.svg` | 160 × 160 | Team placeholder where no GitHub handle is known |
| `monogram-*.svg` | 160 × 160 | Guidance badges |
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
