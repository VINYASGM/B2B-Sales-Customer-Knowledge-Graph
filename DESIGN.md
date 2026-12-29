# DESIGN.md — ThinkGraph (Customer Knowledge Graph for B2B Sales)

> **Design System:** Light-First Enterprise Navy / Slate / Teal + Matching Calm Dark Navy Theme  
> **Compliance Floor:** WCAG 2.2 Level AA (`>= 4.5:1` text, `>= 3:1` UI/graphics) + APCA Readability + `ADR-0008` / `ADR-0015`

---

## 1. Dual Theme Token Architecture

Both themes share identical semantic CSS variables (`apps/web/src/app/globals.css`). SSR defaults to `<html class="light">` for crisp enterprise readability; the theme toggle switches cleanly between `.light` and `.dark`.

### Light Theme (Default — `:root` / `.light`)
| Token | Value | Purpose & Verified Contrast |
| :--- | :--- | :--- |
| `--color-canvas-bg` | `#f7f8fa` | Primary neutral workspace background |
| `--color-surface-sidebar` | `#172338` | Enterprise Navy left navigation rail (`#f8fafc` text: `15.7:1`) |
| `--color-sidebar-surface-active` | `#24354d` | Secondary Navy active/hover rail fill (`#f8fafc`: `12.4:1`) |
| `--color-surface-raised` | `#ffffff` | Flat crisp cards & panels (`1px solid #e4e7ec`) |
| `--color-surface-elevated` | `#f1f4f7` | Subtle table header, chip, and segmented track surface |
| `--color-text-primary` | `#202938` | Primary ink (`14.6:1` on `#fff`, `13.8:1` on `#f7f8fa`) |
| `--color-text-secondary` | `#667085` | Subtitles, metadata labels (`4.97:1` on `#fff`) |
| `--color-text-muted` | `#5b6472` | Small readable metadata (`5.98:1` on `#fff`, nudged from `#8993a4` for AA) |
| `--color-text-disabled` | `#8993a4` | Disabled/decorative muted accents |
| `--color-action-primary` | `#172338` | Primary Navy CTA (`#fff`: `15.7:1`, hover `#24354d`) |
| `--color-accent-teal` | `#147d78` | Brand spot, active indicator, observed links (`4.96:1` on `#fff`) |
| `--color-border-frosted` | `#e4e7ec` | Default 1 px card/table hairline |
| `--color-border-input` | `#d0d5dd` | Visible form input border |
| `--color-status-observed` | `#0f6f6a` | Observed fact teal |
| `--color-status-inference` | `#1e4e79` | AI guess / inference slate-blue |
| `--color-status-warning` | `#8a5200` | Disputed / stale amber |
| `--color-status-danger` | `#a4262c` | Active fire / urgent crimson |

### Dark Theme (`.dark`)
| Token | Value | Purpose |
| :--- | :--- | :--- |
| `--color-canvas-bg` | `#0d1420` | Deep navy workspace canvas |
| `--color-surface-sidebar` | `#0a101a` | Deeper navy rail |
| `--color-surface-raised` | `#121c2c` | Primary cards & panels (`1px solid #25334a`) |
| `--color-surface-elevated` | `#1a263a` | Table headers & tracks |
| `--color-text-primary` | `#eef2f6` | Primary ink (`15.5:1` on `#121c2c`) |
| `--color-text-secondary` | `#b4bece` | Secondary text (`9.3:1` on `#121c2c`) |
| `--color-text-muted` | `#9aa7bc` | Muted readable metadata |
| `--color-action-primary` | `#3cb4ac` | Teal primary CTA (`--color-text-on-action: #0c1320`, `7.4:1`) |

---

## 2. Surfaces, Borders, Radius & Typography

- **Flat Enterprise Surfaces:** Zero heavy blur/glassmorphism, zero radial background blobs, zero glowing borders.
- **Border Radius:** Cards `12px`, panels/graphs `10px`, inputs/controls `8px`, pills/badges `9999px` or `6px`.
- **Elevation:** Single hairline border (`1px solid var(--color-border-frosted)`) + `0 1px 2px rgba(16, 24, 40, 0.04)` subtle shadow. Stronger shadow strictly reserved for dialogs/drawers.
- **Typography Scale:** System geometric sans-serif (`ui-sans-serif, system-ui, ...`), `h1` `28–32px` (`600`), `h2` `18–21px` (`600`), `h3` `15–17px` (`600`), body `14–15px`, tables `13–14px`, metadata `12–13px` (`11px` hard minimum for dense graph chips). KPI numerals use `font-weight: 600` + `tabular-nums`. Sentence case across labels (avoid tracked ALL-CAPS eyebrows).

---

## 3. Graph Encodings & Confidence Heatmap Scale

- **Full-Canvas Explorer (`/graph`):** Dedicated route with seeded clustered `d3-force`, `Company Tree`, and `Focus` layouts, `Confidence | Role` coloring, `Graph | Heatmap | Split` views, and keyboard-navigable TanStack Table parity (`ADR-0015`).
- **Account Brief Mini-Graph (`ScopedGraphExplorer`):** Capped at `<= 25` nodes per account (`ADR-0008`/`ADR-0015`).
- **Restrained Enterprise Heatmap Ramp (Light / Dark, WCAG AA + Non-Color Cues):**
  - `< 60%` Very Low: Rose tint (`#fbecef` / `#7a1e2c` light, `#3a1a24` / `#ffd6de` dark) + `!!`
  - `60–74%` Low: Warm amber tint (`#fdf3db` / `#5c3b00` light, `#332713` / `#ffe7b8` dark) + `!`
  - `75–84%` Moderate: Slate-blue tint (`#e5eff8` / `#173f5f` light, `#162e47` / `#cbe4fa` dark) + `~`
  - `85–94%` High: Soft teal tint (`#d3efea` / `#0d5552` light, `#124446` / `#c2f0eb` dark) + `•`
  - `95–100%` Verified: Solid Teal (`#147d78` / `#fff` light, `#3cb4ac` / `#0c1320` dark) + `✓`
  - Conflict: Dashed amber hatched cell (`▲`) | Active P1 Fire: Double crimson border (`!`) | Not Checked: Dotted neutral hatch (`—`) | Checked — None Found: Solid slate neutral (`0`).
- **Accessibility & Motion:** `2px` teal focus ring (`offset 2px`), calm `120–180ms` color/border transitions (no button bounce), and `@media (prefers-reduced-motion: reduce)` parity.

---

## 4. Phase 13 Additions: Single-Screen Mobile Prep & Explicit `Unknown` State (`ADR-0017`)

- **Mobile 1-Screen Call Prep (`MobileOneScreenBrief.tsx`):** `100dvh`-fitted vertical layout (`min-h-[calc(100dvh-10rem)] max-h-[100dvh] overflow-y-auto` + `env(safe-area-inset-bottom)` padding) with `max-w-[440px]`, zero decorative clutter, `min-h-[44px]`/`min-w-[44px]` touch targets (call/email primary contact, 1-tap `See proof`, `Full brief` toggle), and DPDP suppression/minor exclusion.
- **Explicit `Unknown` Uncertainty Badge:** Neutral slate surface (`--color-surface-subtle` fill, `--color-text-secondary` ink, `--color-border-strong` border) paired with `Unknown` text and `HelpCircle` icon (never raw color alone), distinguishing thin-evidence accounts (`0` orders/sessions/signals/claims or single weak source `< 45%`) from `degraded_stale` and `disputed`.
- **Plain-English Rationale Callout (`Why:`):** Inferred items (corroboration summaries, next-need items, stage/industry rubrics, AI-inferred claims) render concise `Why:` explanations directly inside recessed `--color-surface-recessed` blocks with hairline borders.
