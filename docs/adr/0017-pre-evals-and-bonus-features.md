# ADR-0017: Pre-Evals, Indian ER Phonetics, Resilient PIN Repair, Plain-English Explanations & Mobile Brief

- **Status**: Accepted
- **Date**: 2026-12-29
- **Reversibility**: Type 2 (Two-Way Door — additive optional fields, deterministic pure functions, opt-in UI view mode)
- **Authors**: Engineering / Antigravity
- **Tags**: #er #phonetics #pin #evals #explainability #mobile #wcag #adr-amendment

## Context & Problem Statement
Note: `ADR-0016` is already occupied by [[0016-commerce-sessions-corroboration-and-dpdp-dsr|ADR-0016]]. This ADR records the subsequent pre-evaluation and 6-bonus-feature contract additions, amending [[0007-domain-architecture-invariants|ADR-0007]], [[0008-ux-dual-surface-and-trust-calibration|ADR-0008]], and [[0010-tech-stack-mvp-surfaces-and-connectors|ADR-0010]] without altering existing database schemas or RLS invariants:
1. Indian B2B records contain transliteration variants (`Laxmi`/`Lakshmi`, `Shri`/`Shree`/`Sri`, `Vishnu`/`Bishnu`, `Bharat`/`Bharath`, `ph`/`f`, `v`/`w`, doubled vowels) and abbreviations (`Engg.`, `Mfg.`, `Tech.`, `Inds.`, `BLR`/`BOM`/`PNQ`/`HYD`/`MAA`).
2. Stored Indian 6-digit PIN codes can contain 1-digit typos; silent lookup failure drops valid district accounts from territory queries.
3. A harder labelled adversarial ER benchmark (>= 120 pairs across 8 categories) and latency baseline harness are required before formal evaluations.
4. Every inferred fact needs a plain-English `explanation` describing *why* (inputs, rule, conflict/staleness effects), and thin-evidence accounts must explicitly report `"unknown"` instead of guessing `"Awareness"` at `0.65`.
5. Field reps on 375px phones need a `100dvh`-fitted single-screen call-prep brief with `>= 44px` tap targets and 1-tap `See proof`.

## Decision Drivers
- Zero false merges on supernodes, PIN-only neighbors, homonyms, and legal-ID conflicts (`False-Merge Rate <= 2%`, `0%` on supernode/PIN-only traps).
- Deterministic, zero-LLM transliteration, PIN repair, explanation formatting, and `"unknown"` gating.
- Backward compatibility with Phase 1–12 tests (`test_phase12_corroboration.py` keeps `uncertain_single_weak` for single weak `0.42` observations; truly empty observations yield `"unknown"`).
- Strict WCAG 2.2 AA contrast, `100dvh` safe-area mobile layout, `>= 44px` touch targets, and DPDP compliance (suppressed/minor contacts remain excluded).

## Considered Options
1. Rely on LLM prompts for name matching, PIN guesses, and rationale prose (rejected: non-deterministic, hallucination risk, fails air-gapped latency targets).
2. Add fuzzy phonetic auto-merge without core-brand token guards (rejected: false merges on common Indian prefixes like `Sri Ganesh Engineering` vs. `Sri Balaji Engineering`).
3. Declarative transliteration/abbreviation tables + phonetic blocking + brand-guarded matcher bonus + Hamming-distance-1 PIN prefix/known-PIN repair + centralized explanation formatter + explicit `"unknown"` state + `MobileOneScreenBrief` component (chosen).

## Decision Outcome
Chosen Option: **Option 3**.

### 1. Indian Naming Normalization & Phonetic Guard
- Expand `_ABBREVIATION_MAP` in `apps/api/app/er/normalizer.py` for B2B industry terms and airport/city codes (`blr`, `bom`, `pnq`, `hyd`, `maa`).
- Add `transliterate_indian_name` and `phonetic_company_key` collapsing Indian transliteration variants while preserving legal-form separation.
- Emit `phonetic:<key>` blocking keys in `apps/api/app/er/blocking.py`.
- Use phonetic similarity in `EntityMatcher.score_pair` strictly capped against false merges when non-generic core brand tokens differ.

### 2. Resilient PIN-to-District Reasoning
- Add `PIN_PREFIX3_DISTRICTS`, `PIN_PREFIX2_REGIONS`, and `resolve_indian_pin_location(raw_pin, *, city_hint=None, known_pins=())` returning `PinLocationResult` (`repaired_from_typo`, `confidence_penalty`, `warning`).
- Repair only when Hamming distance == 1 against `known_pins` or a unique `city_hint`-matching `PIN[:3]` prefix; `>= 2` diffs or invalid leading digits (`0`, `9`) fail closed to `district=None` / `"unknown"`.
- Integrate into `TerritoryQueryWorkflow` (district enrichment) and `EntityMatcher` (soft postal-district corroboration, never auto-merging alone).

### 3. Pre-Eval Benchmarks & Latency Harness
- `evals/fixtures/hard_messy_er_benchmark.json` (128 pairs across 8 adversarial categories), `evals/run_er_benchmark.py`, `evals/test_hard_er_benchmark.py` (Match Rate `>= 92%`, False-Merge Rate `<= 2%`, `0%` false merges on supernode/PIN-only traps).
- `scripts/benchmark_latency.py` outputs reproducible p50/p95 timings for lookup, account brief, territory query, and ER matching.

### 4. Plain-English Explanations & Explicit `"unknown"` State
- Add `"unknown"` to `UncertaintyLabel` (`contracts.py` & `apps/web/src/types/domain.ts`).
- Add optional `explanation: str | None = None` to `ClaimItem`, `CorroborationSummary`, `NextNeedItem`, `LookalikeLeadCandidate`, and `ObjectionPrompt`/`ReadinessCoachResponse`.
- Add `uncertainty_label`, `stage_explanation`, and `industry_explanation` to `AccountNeedInference`, mirrored into `AccountBriefPayload.what_to_pitch` (`status: "ready" | "suppressed_by_fire" | "unknown"`).
- Centralize rationale prose in `apps/api/app/workflows/explanations.py`.

### 5. Single-Screen Mobile Prep (`MobileOneScreenBrief.tsx`)
- `100dvh`-fitted call-prep card using existing `DESIGN.md` semantic tokens, `env(safe-area-inset-*)`, `>= 44px` touch targets, key 2–3 numbers, status pill (fire/contested/`unknown`), top pitch/signal with `explanation`, 1-tap `See proof` opening `EvidenceDrawer`, and `Phone 1-screen` / `Full brief` toggle in `apps/web/src/app/accounts/[id]/page.tsx`.

## Invariants & Compliance Rules
- Phonetic similarity and PIN/district corroboration MUST NEVER auto-merge records without a statutory or non-blocked corporate anchor.
- Thin-evidence accounts MUST emit `"unknown"` rather than defaulting to `"Awareness"` at `0.65` confidence.
- Suppressed/DPDP-erased/minor contacts remain excluded from `MobileOneScreenBrief` primary contact tap target.
- Zero runtime DDL and zero outbound network calls required.

## Validation Criteria
- Strict Red-Green-Refactor TDD tests across `test_phase13_indian_er_and_pin.py`, `evals/test_hard_er_benchmark.py`, `test_phase13_explanations_and_unknown.py`, and `apps/web/tests/phase13-mobile-prep.test.ts`.
- All unit tests, evals, benchmark runner, latency harness, web typecheck/lint/build, and `graphify` refresh exit 0.
