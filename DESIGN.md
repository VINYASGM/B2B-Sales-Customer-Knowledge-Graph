# DESIGN.md — Customer Knowledge Graph for B2B Sales

> **Design System:** Atmospheric Frosted-Glass Monochrome Slate + Coral-Red Brand Mark  
> **Compliance Floor:** WCAG 2.2 Level AA + `ADR-0008`

---

## 1. Color Palette & Atmospheric Canvas

- **Canvas / Background:** Smooth vertical atmospheric gradient from muted steel/slate blue (`#627D8B` – `#7A93A1`) at the top, through misty cool grey-blue (`#B8C8D0`), down to crisp icy off-white (`#F2F5F7`) at the bottom.
- **Surface Fills:** Semi-transparent frosted whites (`rgba(255, 255, 255, 0.45)` to `rgba(255, 255, 255, 0.85)`) paired with `backdrop-filter: blur(12px–20px)`.
- **Primary Accent (Dark Slate / Navy):** `#13222E` – `#1B2B38` used sparingly for primary pill CTAs, active filter pills, circular icon buttons, active nav indicators, and counter badges.
- **Text Hierarchy:**
  - Primary: `#1A2630` (deep charcoal-slate)
  - Secondary / Muted: `#5C6D79` – `#687985` (cool slate grey for subtitles, timestamps, axis labels)
  - Inverted: `#FFFFFF` and `rgba(255, 255, 255, 0.72)` on dark pills and top-gradient surfaces
- **Spot Accent:** Minimalist monochromatic restraint with a single coral-red (`#D93829`) accent on the brand mark.

---

## 2. Surfaces, Borders, Radius & Elevation

- **Hairline Borders:** `1px` borders — `rgba(255, 255, 255, 0.45)` on frosted/upper areas and `rgba(20, 40, 55, 0.08)` on lighter surfaces.
- **Border Radius:**
  - Cards & Containers: `16px – 24px` (`1.25rem`)
  - Inputs & Inner Tiles: `12px – 16px` (`0.875rem`)
  - Buttons, Chips & Badges: Full pill (`9999px`)
- **Shadows:** Ultra-soft ambient shadows (`0 8px 24px rgba(15, 35, 50, 0.05)`).

---

## 3. Typography, Controls & Data Visualization

- **Typeface:** Clean geometric/neo-grotesque sans-serif (`Inter`, `Plus Jakarta Sans`, `SF Pro`, system sans) + `tabular-nums` for metrics.
- **Weight Contrast:** Large KPI numbers use light-to-regular weight (`300–400`); medium weight (`500`) for headings, labels, and active states.
- **Iconography:** Thin-stroke line icons (`1.5px` stroke) in muted slate or dark navy.
- **Charts:** Monochrome-slate line/area charts with circular markers and delicate diagonal hatching fill; thin vertical slate bars on translucent tracks; floating frosted-glass callouts with `×` dismiss.
