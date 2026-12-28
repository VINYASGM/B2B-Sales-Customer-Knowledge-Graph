# DESIGN.md — Customer Knowledge Graph for B2B Sales

> **Design System:** Dark-Default Violet/Cyan/Mint + Matching High-Contrast Light Theme  
> **Compliance Floor:** WCAG 2.2 Level AA (`>= 4.5:1` text, `>= 3:1` UI/graphics) + APCA Dark Readability + `ADR-0008` / `ADR-0015`

---

## 1. Dual Theme Token Architecture

Both themes share identical semantic CSS variables (`apps/web/src/app/globals.css`). SSR defaults to `<html class="dark">` with zero flash; toggling switches cleanly between `.dark` and `:root` / `.light`.

### Dark Theme (Default — `.dark`)
| Token | Value | Purpose |
| :--- | :--- | :--- |
| `--color-canvas-bg` | `#0b0a16` | Primary deep-indigo canvas |
| `--color-surface-sidebar` | `#100f1d` | Sidebar & recessed wells |
| `--color-surface-raised` | `#141326` | Primary cards & panels |
| `--color-surface-elevated` | `#211d38` | Pills, popovers, controls |
| `--color-surface-interactive` | `#282343` | Hover/active interactive fill |
| `--color-text-primary` | `#f2f0ff` | Primary ink (APCA Lc ~98 / high WCAG) |
| `--color-text-secondary` | `#aaa5c1` | Subtitles, metadata labels |
| `--color-text-muted` | `#8f8aa8` | Captions, subtle IDs (boosted for AA contrast) |
| `--color-action-primary` | `#8b70ff` | Primary CTA violet (`--color-text-on-action: #0b0a16`) |
| `--color-status-observed` | `#29d9c0` | Observed fact mint-teal |
| `--color-status-inference` | `#64ddf2` | AI guess / inference cyan |
| `--color-status-warning` | `#f2cf8d` | Disputed / stale amber |
| `--color-status-danger` | `#ff839b` | Active fire / urgent crimson-rose |
| `--color-edge-label-bg` | `#141326` | Graph edge pill backdrop |

### Light Theme (`:root` / `.light`)
| Token | Value | Purpose |
| :--- | :--- | :--- |
| `--color-canvas-bg` | `#f4f6fa` | Crisp icy slate-white canvas |
| `--color-surface-sidebar` | `#ebeff5` | Sidebar & recessed wells |
| `--color-surface-raised` | `#ffffff` | Primary cards & panels |
| `--color-surface-elevated` | `#f1f4f9` | Pills, popovers, controls |
| `--color-surface-interactive` | `#e4e9f2` | Hover/active interactive fill |
| `--color-text-primary` | `#131626` | Deep ink (`>= 16:1` on `#ffffff`) |
| `--color-text-secondary` | `#4a5068` | Secondary text (`>= 7.5:1` on `#ffffff`) |
| `--color-text-muted` | `#5a6178` | Muted metadata (`>= 5.8:1` on `#ffffff`) |
| `--color-action-primary` | `#5b3fe8` | Primary CTA violet (`--color-text-on-action: #ffffff`, `>= 6.1:1`) |
| `--color-status-observed` | `#0b7a6c` | Observed fact teal (`>= 5.1:1`) |
| `--color-status-inference` | `#036b82` | AI guess / inference cyan (`>= 5.9:1`) |
| `--color-status-warning` | `#9a5e00` | Disputed / stale amber (`>= 4.8:1`) |
| `--color-status-danger` | `#b42318` | Active fire / urgent crimson (`>= 6.2:1`) |
| `--color-edge-label-bg` | `#ffffff` | Graph edge pill backdrop |

---

## 2. Surfaces, Borders, Radius & Elevation

- **Hairline Borders:** `1px` crisp dividers (`--color-border-frosted`, `--color-border-subtle`) over nested box-shadows.
- **Border Radius:** Cards `20px`, inputs/inner tiles `14px`, buttons/pills `9999px`.
- **Ambient Elevation:** Soft token-driven `--shadow-ambient` calibrated per theme (deeper ink shadow in dark mode, light diffused shadow in light mode).

---

## 3. Graph Encodings & Dual-Surface Split (`ADR-0015`)

- **Full-Canvas Explorer (`/graph`):** Opens immediately in seeded `d3-force` layout across all ~120–150 nodes (4-tier company tree + People/Buying Committee) with switcher (`Force` | `Company Tree` | `Focus N-hop`), filter pills, edge click provenance, and synchronized keyboard-navigable TanStack Table.
- **Account Brief Mini-Graph (`ScopedGraphExplorer`):** Strictly capped at `<= 25` nodes per account, sharing the same layout helper and visual encodings.
- **Semantic Node & Edge Language:**
  - Shapes/Icons distinguish `Commercial Group`, `Legal Entity`, `Tax Unit`, `Site / Lab`, and `Person` (never color-only).
  - Edges: Solid stroke = `Observed Fact`, dashed stroke = `AI Inference`, amber highlight = `Disputed / Conflict`, crimson glow = `Active P1 Fire`.
  - Bi-temporal diff rings: `added` (observed teal), `modified` (inference cyan), `superseded` (muted dashed), `disputed` (warning amber).

---

## 4. Typography & Plain-English Copy Discipline

- **Typeface:** Geometric/neo-grotesque sans-serif + `tabular-nums` for ARR, dates, hashes, and counts.
- **Weight Hierarchy:** Light-to-regular (`300–400`) KPI numerals; medium (`500`) headings and active tabs.
- **Plain-English UI + Subtle Metadata:** User-facing headings, tabs, buttons, and drawer sections use plain English (`Accounts`, `Knowledge Graph`, `Source & Proof`, `Verify fact`, `Report a wrong detail`, `True date`, `Saved date`), keeping technical identifiers (`GSTIN`, `PAN`, `SHA-256`, `PROV-O`, `as_of`, `system_as_of`) in subtle metadata rows.
- **Accessibility & Motion:** Keyboard focus rings (`2px` `--color-action-primary`, `offset 2px`), `24×24 px` minimum interactive floor (`44×48 px` touch target goal), compositor-only transitions, and `@media (prefers-reduced-motion: reduce)` parity.

---

## 5. Confidence Heatmap & Graph Overlay Scale

Sequential, colorblind-safe, monotonic-luminance ramp aligned with the dark violet/cyan/mint system (every pair verified WCAG 2.2 AA `>= 6.15:1` text, `>= 3.18:1` SC 1.4.11 border, and APCA `>= Lc 75.0`):

| Tier / State | Token Prefix | Dark (Ink / Bg / Border) | Light (Ink / Bg / Border) | Non-Color Cue (`SC 1.4.1`) |
| :--- | :--- | :--- | :--- | :--- |
| `< 60%` Very Low | `--color-heat-0-*` | `#f5f3ff` / `#3a1d32` / `#c26188` | `#6b1332` / `#fae6ed` / `#a62c58` | `!!` prefix + `%` + 1/5 bar |
| `60–74%` Low | `--color-heat-1-*` | `#f5f3ff` / `#34265a` / `#8b70ff` | `#351e6e` / `#ece5fc` / `#5b3fe8` | `!` prefix + `%` + 2/5 bar |
| `75–84%` Moderate | `--color-heat-2-*` | `#f5f3ff` / `#1b4770` / `#5aaee6` | `#093857` / `#d2eafa` / `#0e6ca3` | `~` / `AI` + `%` + 3/5 bar |
| `85–94%` High | `--color-heat-3-*` | `#f5f3ff` / `#13606e` / `#3ac7bf` | `#033832` / `#9ee3d7` / `#0b7a6c` | `%` + 4/5 bar |
| `95–100%` Verified | `--color-heat-4-*` | `#0b0a16` / `#3ee6cd` / `#78f5e2` | `#ffffff` / `#096e61` / `#065047` | Check icon + `%` + 5/5 bar |
| Disputed / Conflict | `--color-heat-conflict-*` | `#f7dfa8` / `#2d2517` / `#d9ad5b` | `#693e00` / `#fdf0d5` / `#9a5e00` | Dashed border + hatch + triangle |
| Active Fire (P1) | `--color-heat-fire-*` | `#ffc4d0` / `#381623` / `#ff708c` | `#85160f` / `#fde3e1` / `#b42318` | Double border + flame + `P1` |
| Not Checked | `--color-heat-not-checked-*` | `#d2cee8` / `#141326` / `#676285` | `#434963` / `#eef2f7` / `#717a96` | Dotted border + hatch + `—` |
| Checked — None Found | `--color-heat-none-found-*` | `#d8d4ec` / `#1d1b33` / `#7a749b` | `#3a4059` / `#e3e8f2` / `#646d8a` | Muted solid border + `0` |

- **Progressive Edge Disclosure:** Edge labels render on hover, selection, `ego` mode, when `<= 28` edges are visible, or when toggled via `Labels`. AI-inference edge animation runs only on active/hovered connections (never continuously across 150 nodes).
- **1-Hop Spotlight:** Hovering or selecting a node dims non-adjacent nodes (`0.22`) and edges (`0.14`) via compositor-only opacity transitions.
