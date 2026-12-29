# Changelog

All notable user-facing changes to **ThinkGraph — B2B Sales Customer Knowledge Graph** are documented in this file.

The format follows [Keep a Changelog 2.0.0](https://keepachangelog.com/en/1.1.0/) and aims for [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Documentation suite:** Root [README.md](README.md), role/workflow [docs/user-guide.md](docs/user-guide.md), code-verified [docs/api-reference.md](docs/api-reference.md), and this `CHANGELOG.md`.
- **Pre-eval benchmarks & latency harness (`ADR-0017`):** 128-pair adversarial ER benchmark (`evals/fixtures/hard_messy_er_benchmark.json`, `evals/run_er_benchmark.py`, `evals/test_hard_er_benchmark.py`) and zero-network p50/p95 latency harness (`scripts/benchmark_latency.py`).
- **Indian naming ER & resilient PIN repair (`ADR-0017`):** Transliteration/abbreviation rules, `phonetic:<key>` blocking, core-brand conflict guards, and Hamming-distance-1 PIN-to-district repair (fail-closed on `0`/`9` or `>= 2` diffs).
- **Plain-English explanations & explicit `"unknown"` state (`ADR-0017`):** Centralized rationale builders (`apps/api/app/graph/explanations.py`) surfaced as `Why:` callouts across account briefs, corroboration summaries, next-need items, lookalike leads, and readiness coaching; thin-evidence accounts explicitly report `"unknown"` instead of defaulting to `"Awareness"`.
- **Single-screen mobile prep (`ADR-0017`):** `MobileOneScreenBrief` (`100dvh` safe-area card, `>= 44px` touch targets, DPDP contact filter, 1-tap `See proof`, `Phone 1-screen` / `Full brief` toggle).
- **Commerce, session, prospect & extensible entity layer (`ADR-0016`):** Alembic `0009_commerce_er_prospects_dpdp` adding RLS-forced `ckg_entity_types`, `ckg_custom_entities`, `ckg_public_prospects` (`order_count = 0`), and `ckg_source_health`; `Noisy-OR` independence-weighted corroboration; `SharedIpRegistry` NAT/supernode guard; deterministic synthetic data generator (`scripts/generate_synthetic_b2b_data.py`); live objectives proof script (`scripts/verify-objectives-proof.py`); public lookalike discovery and next-need inference MCP tools (7 tools total).
- **Full-canvas `/graph`, bi-temporal time travel & evidence reviews (`ADR-0015`):** Full-canvas explorer (`d3-force`, `Company Tree`, `Focus`, `Graph | Heatmap | Split`), dual `as_of` + `system_as_of` controls, Alembic `0008_evidence_reviews_and_source_docs`, downloadable `onboarding/samples/{kind}` packs, and `scripts/seed-showcase.py`.

### Changed
- Role-email anchors no longer bypass `shared_email_blocked` checks during entity matching (`ADR-0017`).
- Updated `docs/ia-spec.md`, `Architecture.md`, `PRD.md`, `TRD.md`, `deploy/RUNBOOK.md`, `ToDo.md`, `State.md`, and `context.md` to match the live 12-route UI, Alembic `0009`, and current repo path.

### Fixed
- Hidden duplicate hero `<header>` in `Phone 1-screen` mobile mode on `/accounts/[id]`.
- Narrowed JSONB list fields in DPDP lookup (`3a48daa`) and removed ruff/pyrefly lint findings (`d99bc0f`, `42c9ff9`).

### Security
- Expanded DPDP `identifier_type` normalization, DSR lookup (`POST /api/compliance/dsr/lookup`), and erasure scrubbing to cover `ip_address` and `device_id` alongside strict 48-hour pre-erasure waiting periods in `staging` and `production` (`ADR-0016`).
- Enforced `ENABLE` + `FORCE ROW LEVEL SECURITY` on all tables added in migrations `0008` and `0009`.
