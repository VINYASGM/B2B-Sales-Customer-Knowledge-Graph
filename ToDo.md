# ToDo / Roadmap: Customer Knowledge Graph for B2B Sales

## Phase 0: Workspace Setup & Guardrails [COMPLETED]
- [x] Scaffold workspace from `VINYASGM/antigravity-setup` (`main`)
- [x] Configure project metadata in `package.json`, `.antigravity/settings.json`, and `.agents/settings.json`
- [x] Reset project governance documents (`PRD.md`, `TRD.md`, `Architecture.md`, `ToDo.md`, `State.md`, `context.md`)
- [x] Initialize fresh Git repository on `main`
- [x] Refresh Graphify AST topology (`.antigravity/graph.json` and `docs/architecture/`)
- [x] Verify hook test suite (`npm test`)

## Phase 1: Domain Discovery & Requirements [NEXT]
- [ ] Define B2B sales customer knowledge graph entities, relationships, and data sources in `PRD.md`
- [ ] Select technical stack, graph database/storage, and ingestion architecture in `TRD.md` & `Architecture.md`
- [ ] Record domain ADRs in `docs/adr/`

## Phase 2: Implementation & Verification [PENDING]
- [ ] Build schema/interfaces (`design-an-interface`), tests (`tdd`), and core graph pipeline on a feature branch
