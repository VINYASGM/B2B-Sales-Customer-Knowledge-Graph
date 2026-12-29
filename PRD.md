# Product Requirements Document (PRD)

## Project: Evidence-Backed, Bi-Temporal Customer Knowledge Graph & Revenue Intelligence Layer

### 1. Core Mandate & Product Definition
> *"Resolve fragmented customer records into one trusted graph for account briefs, territory queries, lead discovery and next-need signals," uniting internal customer records with verifiable public evidence so B2B sales teams can prepare, prioritize, and discover opportunities reliably.*

An **Evidence-Backed, Bi-Temporal Customer Knowledge Graph and Revenue Intelligence Layer** that resolves an organization's fragmented internal commercial and operational reality against verified public evidence—and delivers that connected truth directly into four daily B2B sales workflows.

---

### 2. Four Interlocking Product Pillars

1. **Reversible, Transparent Entity & Hierarchy Resolution**
   - Unifies organizations, multi-tier corporate/institutional hierarchies (`Ultimate Parent → Legal Entity / PAN / CIN → Tax Branch / GSTIN → Operational Site / Academic Lab`), buying-committee stakeholders, products/services, orders/quotes, support escalations, and public events into canonical profiles.
   - Preserves every immutable source shard, explains why records linked, and supports instant merge/split reversal.

2. **Bi-Temporal, Provenance-Enforced Memory**
   - Stores immutable raw evidence episodes tagged with both real-world **valid time** and system **ingestion time** (W3C PROV-O-aligned lineage).
   - Enables contradiction-free current answers, point-in-time historical reasoning, and click-to-evidence verification on every claim.

3. **Workflow-Native Execution Across the Four Core Loops**
   - Delivers connected graph truth directly into frontline workflows without forcing reps to learn query languages or untangle visual node-link hairballs:
     - **Account Briefs**: Synthesizes corporate genealogy, order/quote history, open operational red flags, buying-committee gaps, and cited public news in seconds.
     - **Territory Queries**: Translates natural-language and faceted multi-hop criteria across relational, transactional, and public-signal dimensions into deterministic, inspectable account lists with visible, editable filter chips.
     - **Lead Discovery**: Reveals unpenetrated sibling divisions, university labs, corporate-network peers, lookalike prospects, and missing decision-makers.
     - **Next-Need Signals**: Detects high-precision intersections of internal behavior and external triggers (prototype-to-production transitions, reorder breaks, catalog whitespace, funding/tenders, part obsolescence) routed to explicit owners with recommended first actions.

4. **Ambient Capture & Frontline Micro-Stewardship**
   - Breaks CRM/KG maintenance decay by ingesting existing operational channels (storefront, ERP/Tally, WhatsApp Business, helpdesk, email) and embedding one-click inline contestability (`"Contact left"`, `"Wrong parent"`, `"Split duplicate"`, `"Verified"`) inside daily briefs.

---

### 3. Product Scoping Boundary

#### Strictly Necessary (Core Problem Boundary)
- Non-destructive multi-source ingestion retaining raw episodes.
- Hybrid deterministic + probabilistic entity resolution with reversible merge/split and attribute-level field survivorship.
- Bi-temporal validity and claim-level source provenance.
- Explicit contradiction, staleness (`>90 days` unverified contact flag), and `"Insufficient Evidence"` disclosure.
- All four core sales workflows grounded strictly in the resolved graph.
- Pre-retrieval permission scoping (RBAC/ABAC/ReBAC) and tenant isolation.
- Lawful-basis metadata + unified opt-out suppression tracking (including hashed erasure tombstones).

#### Explicitly Non-Mandatory / Out of Scope for Core Problem
- Sprawling full-database 3D/force-directed node-link visual canvas (frequently counterproductive for non-technical reps).
- Native cold-email sequencing infrastructure or built-in VoIP dialers (commoditized; integrate with existing tools instead).
- Fully autonomous "hands-off" AI outbound emailing (severe brand, TAM, and DPDP compliance hazard).
- Full CRM system-of-record replacement (high migration friction before trust is proven).

---

### 4. Target Stakeholders & Named User Personas
- **Rohan — Technical Account Executive / Key Account Manager** *(Industrial / Hardware B2B Archetype)*: Manages 35–60 active OEM, robotics/drone startup, and institutional accounts across South and West India; conversant in Jetson Orin compute, sensors, and custom PCBs; switches across desktop, mobile on field visits, WhatsApp, and trade shows. *Primary anxiety*: entering high-stakes meetings unaware of sibling-branch spend, an open WhatsApp refund escalation, or fresh funding.
- **Ananya — Outbound SDR / Growth Researcher**: Builds targeted prospect lists across robotics, IoT, EV, and engineering universities. *Primary anxiety*: wasting daily bandwidth on 15%–35% bounced emails, departed contacts, parent-group territory collisions with AEs, or DPDP opt-out violations.
- **Vikram — VP of Sales / Regional Revenue Head**: Leads 12–25 sellers against quarterly revenue and expansion targets. *Primary anxiety*: making bets on duplicated/dressed-up CRM numbers or missing multi-crore bulk expansion hidden across disconnected branches.
- **Meera — RevOps Lead / Data Steward**: Technically fluent operator across CRM, ERP/Tally, marketing, and finance losing 6+ hrs/week to messy imports and territory conflicts. *Primary anxiety*: rogue AI corrupting live CRM fields, irreversible false merges breaking GST invoicing, and 2-quarter graph decay.
- **Karthik — Application / Pre-Sales Engineer**: Handles technical validation, PCB/3D-printing DFM reviews, and BOM cross-references. *Primary anxiety*: repeating identical discovery calls because sales notes, WhatsApp spec threads, and sample shipments are scattered.
- **Support, Finance/Credit & Legal/DPO** *(Secondary Stakeholders)*: Escalation/refund visibility, PAN/GSTIN accuracy, DPDP/GDPR/CCPA compliance & suppression governance.

---

### 5. Mandatory / Foundational Requirements (Must-Have)

| ID | Capability | What It Entails | Why It Matters | Affected Stakeholders | Alternatives (Rejected) | Trade-Offs / Dependencies |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-M1** | Multi-Source Customer Record Ingestion (Non-Destructive) | Ingest accounts, contacts, transactions, quotes, and interaction logs from CRM, ERP/invoicing, storefront orders, CSVs, helpdesk tickets, and messaging exports while preserving immutable raw source snapshots ("episodes"). | Raw evidence is never mutated or discarded during cleanup; every downstream claim stays verifiable and replayable. | RevOps, Data Stewards, AEs, Auditors | In-place destructive overwrite inside CRM | Increases storage footprint; requires source-level normalization and ingestion timestamps. |
| **FR-M2** | Hybrid Entity Resolution & Field Survivorship | Match and cluster organizations and people across spelling variants, domains, emails, phones, and tax/corporate IDs (PAN/GSTIN/CIN), applying configurable attribute-level survivorship precedence (e.g., ERP authoritative for legal name/GSTIN, CRM for owner, freshest verified source for job title). | Solves the root duplicate problem (benchmark: resolving duplicates lifted duplicate-account deal-threat detection from 60% to 100%). | All Sales, RevOps, Finance, Support | Exact-email / exact-domain SQL joins only | Exact joins miss messy cross-channel shards; aggressive fuzzy matching risks false merges. Depends on immutable cross-reference IDs (`xref`). |
| **FR-M3** | Reversible Merge, Split & "Possible Match" Handling | Hold ambiguous candidates in a `"possible match"` review queue instead of forcing silent merges; support non-destructive merge and unmerge/split with downstream brief invalidation. | False merges corrupt spend rollups and executive briefs; irreversible merges destroy organizational trust. | RevOps, Data Stewards, AEs | Auto-merge all pairs above one fixed score | Requires stewardship capacity for ambiguous queues and full `xref` preservation. |
| **FR-M4** | Public Evidence Connector & Entity Linking | Link verifiable external evidence (corporate registries, official websites, news/funding, job postings, public tenders) to resolved account nodes with source URL, capture timestamp, and extraction confidence. | Connects internal records with live commercial public evidence. | AEs, SDRs, Sales Leadership | Manual rep Googling or ungrounded LLM parametric memory | Live external enrichment introduces variable API cost and ToS/DPDP constraints. |
| **FR-M5** | Bi-Temporal Fact Tracking & Provenance Lineage | Track **valid time** (when true in reality) alongside **ingestion time** (when learned), tying every assertion to its originating episode or URL using W3C PROV-O-aligned lineage. | Prevents stale-vs-current contradictions (e.g., departed vs. active employer) and enables point-in-time auditing. | AEs, Leadership, RevOps, Legal/Compliance | Timeless overwrite graph or single last-modified timestamp | Higher modeling/invalidation complexity; write-time conflict resolution must run asynchronously to avoid UI lag. |
| **FR-M6** | Evidence-Backed Account Brief Workflow (Workflow 1) | Generate structured, scannable pre-call briefs covering entity/hierarchy context, spend & quote history, open deals, open operational/support risks, buying-committee map, recent public events, and cited next actions—with inline evidence links and explicit gaps/contradictions. | Targets the ~16% of rep capacity lost to preparation and prevents walking blind into unresolved complaints or duplicate splits. | AEs, KAMs, Application Engineers, Managers | Manual multi-tab prep or uncited LLM prose | Strictly dependent on ER + Provenance + Support/Order ingestion; uncited prose destroys trust. |
| **FR-M7** | Multi-Hop Territory Query Workflow (Workflow 2) | Support structured faceted filtering and natural-language queries across connected graph hops (geography, parent group, SKU spend, catalog whitespace, recency, public triggers), returning deterministic counts and displaying exact interpreted criteria as visible editable filter chips. | Flat tables and vector-only search fail on multi-document/multi-hop synthesis; visible filter chips prevent silent query misinterpretation. | Sales Leadership, AEs, SDRs, RevOps | CRM report builder or vector-only semantic search | Opaque text-to-query fails without governed metric definitions; requires explicit semantic-layer mapping. |
| **FR-M8** | Lead & Account Discovery Workflow (Workflow 3) | Surface net-new ICP organizations and uncontacted buying-committee roles via firmographic/technographic criteria, corporate/director network adjacency, unpenetrated sibling divisions, and lookalike matching against closed-won graphs. | Addresses top-of-funnel capacity gaps (48% lack cold-outreach bandwidth) and illuminates hidden buyers (71% untouched). | SDRs, AEs, Growth/Marketing | Static purchased contact lists | Requires integrated suppression and freshness verification to avoid 15%–35% bounce rates and DPDP breaches. |
| **FR-M9** | Next-Need Signals Workflow (Workflow 4) | Detect, score, explain, and route time-sensitive commercial triggers combining internal trends (reorder gaps, prototype-to-production progression, catalog whitespace, renewals) with external triggers (funding, hiring, tenders, champion moves), paired with evidence and recommended first action. | Replaces blind volume blasting with problem-aligned timing (linked to higher win rates). | AEs, SDRs, KAMs, Customer Success | Unprioritized raw activity feeds | Without owner routing and noise suppression, alerts collapse into fatigue (<20% actionable fails). |
| **FR-M10** | Contradiction, Staleness & "Insufficient Evidence" Transparency | Surface conflicting multi-source values side-by-side, tag unverified contacts older than 90 days as stale, and explicitly declare `"Insufficient Evidence"` instead of fabricating smooth filler. | Builds calibrated reliance; frontline staff catch defects when surfaced transparently. | All Users | Smooth over gaps inside confident AI narratives | Adds modest visual density; requires disciplined progressive disclosure. |
| **FR-M11** | Fine-Grained Access Control & Tenant Isolation | Enforce role-, attribute-, and relationship-based authorization (territory scope, confidential pricing/margins, tenant boundaries) **prior** to graph retrieval and AI generation. | Prevents briefs, territory queries, or MCP responses from leaking restricted deals, finance notes, or cross-tenant records. | Security/IT, Leadership, Finance, All Reps | Coarse workspace-wide read access | Adds query-time authorization overhead; must align with upstream CRM/ERP permissions. |
| **FR-M12** | Data Provenance, Lawful Basis & Suppression Controls | Store origin, collection method, verification date, lawful basis/exclusion tag, and opt-out status on every person record; enforce one unified suppression list across all workflows. | Essential for India DPDP Act (May 13, 2027 enforcement), GDPR, and CCPA compliance, and protects sender reputation. | Legal/DPO, RevOps, SDRs | Siloed manual opt-out spreadsheets | Temporarily trims raw addressable list size in exchange for legal defensibility and reply quality. |

---

### 6. High-Value Requirements (Should-Have)

| ID | Capability | Summary | Priority |
| :--- | :--- | :--- | :--- |
| **FR-H1** | Corporate & Institutional Parent-Child Hierarchy Resolution | Model 4 distinct layers: Commercial Ultimate Parent (group/conglomerate/university) → Legal Entities (PAN/CIN) → Tax/Operational Units (distinct GSTIN branches, plants, academic labs) with rolled-up commercial LTV and non-inherited billing IDs. | Should-have |
| **FR-H2** | Informal & Operational Channel Ingestion (WhatsApp, Support, RFQ Docs) | Extract structured facts and risk/intent cues from WhatsApp Business threads, helpdesk tickets, email threads, and quote uploads (BOM CSVs, PCB/3D-print forms) via WhatsApp Business API governance (never personal-phone scraping). | Should-have |
| **FR-H3** | Frontline "Flag-and-Log" Micro-Stewardship Loop | Embed 1-click inline controls on every brief/contact card (`"Left company"`, `"Wrong parent"`, `"Split duplicate"`, `"Verified"`) that lower confidence immediately, queue RevOps review, and notify the rep upon resolution. | Should-have |
| **FR-H4** | Embedded Workflow Surfaces & Controlled CRM Sync | Surface briefs, operational alerts, and quick updates inside CRM sidebar, Slack/Teams, daily WhatsApp/email digest, and calendar attachments with preview-gated write-back respecting field survivorship. | Should-have |
| **FR-H5** | Permission-Scoped MCP Server Exposure | Expose read-only (and strictly gated write) Customer Knowledge Graph tools via Model Context Protocol (MCP) with per-user OAuth delegation and tool-call audit trails. | Should-have |
| **FR-H6** | Whitespace & Cross-Sell Account Landscape Matrix | Interactive matrix plotting resolved accounts/parent groups against seller catalog (active spend, lapsed lines, competitor-filled cells, verified whitespace) anchored on reconciled ERP/order line items. | Should-have |
| **FR-H7** | Signal Ownership, Deduplication & Alert-Budget Governance | Enforce explicit owner assignment, cross-channel deduplication, severity tiers (`Critical push` vs. `Daily digest` vs. `Weekly review`), and 30%–50% actionable conversion telemetry with 30-day noise audits. | Should-have |
| **FR-H8** | Indian Statutory & Public Tender Evidence Connectors | Native integration with Indian corporate registries (MCA/CIN/DIN/charges via Probe42/Tofler, GSTIN status) and open procurement feeds (GeM tenders) using tiered refresh schedules and verified redistribution rights. | Should-have |

---

### 7. Optional & Advanced Requirements (Could-Have / Future / Experimental)

| ID | Capability | Summary | Priority |
| :--- | :--- | :--- | :--- |
| **FR-A1** | Hardware Design-In & Prototype-to-Production Signal Engine | Model technical buying sequences (datasheet/sample inquiries → dev-kits → custom PCB/3D-print prototypes → DFM approvals → volume BOM kitting) + NRND/EOL part obsolescence cross-reference alerts. | Could-have (Must-have for hardware/electronics vertical) |
| **FR-A2** | Champion Movement & Multi-Hop Warm-Intro Graph | Detect verified career moves of buyers/engineers/graduating lab leads into funded startups/OEMs and surface warm-intro paths (respecting LinkedIn ToS and DPDP consent boundaries). | Could-have |
| **FR-A3** | What-If Territory & Quota Capacity Scenario Simulator | Model territory realignments, vertical/geo cuts, and rep workload ceilings against resolved account potential and whitespace before publishing plans. | Could-have |
| **FR-A4** | Mobile / Offline Field & Trade-Show Capture Companion | Offline capture of expo badge scans, business cards, voice summaries, and plant visit notes that auto-resolve and freshness-check on reconnect. | Could-have |
| **FR-A5** | Outcome-Linked Decision Logs & Signal Attribution | Record which briefs, territory queries, and signals preceded meetings, pipeline, and closed-won expansion to empirically recalibrate signal weights. | Future possibility |
| **FR-A6** | Collaborative Cross-Functional Account Handoff Rooms | Shared live brief snapshots and action timelines connecting AE, Application Engineer, Support Lead, and Finance around RFQs, DFM reviews, or renewals. | Future possibility |
| **FR-A7** | Automated Pre-Call Objection & Readiness Coach | Distill past lost-deal objections, customer-specific technical constraints, and competitive displacements into a 2-minute pre-call rehearsal guide. | Experimental |

---

### 8. Non-Obvious & Edge-Case Requirements (Critical Engineering Constraints)

1. **EC-1 — "Active Operational Fire" Pre-Outreach Circuit Breaker**: Pin open critical support tickets, refund disputes (e.g., 10-day unresolved WhatsApp refund), part-substitution complaints, or credit holds to the top of every Account Brief and automatically suppress commercial upsell/reorder nudges until resolved.
2. **EC-2 — Separating Tax Identity (GSTIN) from Commercial Parent (PAN/CIN) and Buying Center**: Model Commercial Group, Legal Entity, Tax Registration (`GSTIN`, handling PAN in chars 3–12 as well as `TDS`/`TCS` `TAN` registrations and updated state codes `26` and `38`), and Operational Site/Lab as distinct linked layers.
3. **EC-3 — Sync-Wiped Field Protection ("Ghost Erasure" Defense)**: Retain bi-temporal history and enforce anomaly-guarded ingestion that flags unexpected bulk null-overwrites from CRM syncs or CSV imports instead of silently erasing verified stakeholders.
4. **EC-4 — Erasure-vs-Re-Ingestion Paradox (Hashed Suppression Tombstoning)**: Under DPDP/GDPR erasure requests, purge/pseudonymize active PII across graph nodes, search indexes, and logs while retaining a minimal cryptographically hashed suppression tombstone to permanently block re-ingestion from subsequent syncs.
5. **EC-5 — Unmerge Cascade & Derived-Artifact Invalidation**: Bind every cached brief, territory rollup, and next-need signal to the entity-resolution version that produced it so a human split automatically invalidates and regenerates affected downstream artifacts.
6. **EC-6 — Academic Lab Fragmentation & Student-to-Startup Continuity**: Model individual university labs/clubs/capstone teams as distinct buying centers beneath an institutional parent (preventing `@iitb.ac.in` domain collapse) and preserve alumni transitions into startups/OEMs.
7. **EC-7 — Indian Naming Variance, Generic Webmail & Catch-All Domains**: Do not rely on US SaaS `domain == company` heuristics; handle generic webmail (`@gmail.com`), trade-name vs. legal MCA name differences, legal suffix variants (`Pvt Ltd` / `Private Limited` / `P. Ltd.`), and catch-all email servers.
8. **EC-8 — Epistemic Separation of Observed Facts vs. Subjective Internal Assertions**: Segregate hard observed facts (paid invoices, delivered shipments, statutory filings, verbatim tickets) from subjective internal assertions (forecast stages, rep-entered loss reasons, propensity scores)—never blending them at equal factual weight.
9. **EC-9 — Graceful Degradation & Explicit Null Answers**: Account briefs must render resolved internal truth + timestamped cached public snapshots without blocking on live external API outages; unmodeled territory queries or absent data must return an explicit `"Insufficient Evidence"` state rather than hallucinated filler.

---

### 9. Market Diagnosis & Solution-Space Innovation Audit

| Diagnostic Dimension | Grounded Finding |
| :--- | :--- |
| **Commoditized Today** | Static firmographic lookup (headcount, HQ, LinkedIn URL), generic LLM cold-email writing, exact-email single-CRM deduplication, basic IP-to-company lookup. |
| **Done Poorly Today** | Cross-channel ER outside US SaaS; multi-tier tax-vs-commercial hierarchy modeling; claim-level provenance on AI briefs; low-overhead continuous graph maintenance; owner-routed signals without Slack fatigue. |
| **Manual Workarounds** | Stitching 6–8 tabs pre-call; checking WhatsApp/helpdesk manually before renewal pitches; summing multi-branch orders in Excel; cross-checking Probe42/Tofler & GeM tenders manually; tracking sample-to-production buyers by memory. |
| **Unsolved Gap** | Affordable, bi-temporal, provenance-enforced Customer Knowledge Graph fusing informal operational channels (WhatsApp, ERP/Tally, support, BOM quotes) with local statutory registries and DPDP-by-design governance. |
| **Accepted Pain Points** | Paying \$30K–\$62K/yr for US-centric intent suites; 15%–35% email bounce rates; walking blind into support disputes; losing history on CRM field overwrites; rationing contact credits mid-month. |
| **Flawed Assumptions** | Treating CRM as sole truth (ERP/support hold harder facts); forcing 1:1 tax-to-account rows; prompting LLMs over raw tables; assuming KGs must be shown as giant node-link webs. |
| **Fundamentally Better Solution** | Ambient institutional revenue memory resolving internal + public evidence into a bi-temporal graph, rendering cited briefs & deterministic territory lists in ~1s, gating outreach during active service fires, and self-healing via 1-click frontline feedback. |
| **2025–2026 Tech & Regulatory Shifts** | Ultra-low-cost structured extraction models; open bi-temporal graph memory patterns (Zep/Graphiti); pruned graph retrieval (HippoRAG 2, LazyGraphRAG, TERAG avoiding ~377× naive GraphRAG token costs); open MCP standardization; India's DPDP Act rewarding compliance-native provenance. |
| **Realistic vs. Speculative** | *Realistic today*: Bi-temporal provenance graphs, hybrid ER, operational-fire gates, PAN/GSTIN/CIN + GeM linking, pruned hybrid GraphRAG, MCP context exposure. *Speculative*: Autonomous closed-loop deal negotiation, zero-human self-evolving ontologies, real-time private-factory BOM demand sensing. |
| **Durable Competitive Moat** | Compounding tenant-specific bi-temporal customer memory, localized ER tuning (Indian corporate/institutional/hardware graphs), closed-loop frontline correction telemetry, and outcome-calibrated next-need scoring—not the replaceable LLM prompt layer. |

---

### 10. High-Impact Innovation Opportunity Matrix

| # | Opportunity & Tier | Proposed Direction & Beneficiaries | Feasibility & Limits | Key Risks |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **"No-Evidence, No-Claim" Bi-Temporal Account Briefs** *(Substantial)* | Bind every statement to an immutable episode + timestamp; show conflicts side-by-side; suppress unsupported claims. *(AEs, KAMs, Leadership)* | High (realistic today); exposes sparse Day-1 internal data starkly. | Visual clutter without progressive disclosure; users blaming tool for thin source records. |
| **2** | **Operational-Risk Circuit Breaker (Support/WhatsApp-to-Sales Gate)** *(Substantial)* | Ingest P1 tickets, unresolved refunds, substitution complaints, and credit holds as priority edges pinning alerts atop briefs and pausing upsell nudges. *(AEs, Support, KAMs, Customers)* | High via WhatsApp Business API, helpdesk & ERP webhooks; cannot legally capture personal mobile chats. | Finance/support access-control sensitivity; lagged ticket closure over-suppressing outreach. |
| **3** | **Hardware Prototype-to-Production Demand Graph** *(Disruptive — Vertical)* | Model SKU-to-lifecycle edges (dev kits/sensors → custom PCB/3D printing → manufacturing hires/GeM tenders → volume BOM kitting & EOL cross-refs). *(Technical AEs, Application Engineers, Category Heads)* | Medium-High; requires SKU lifecycle taxonomy & messy BOM/quote parsing. | Narrower horizontal reach unless packaged as modular industry pack. |
| **4** | **India Statutory-to-Commercial Identity Graph (PAN–GSTIN–CIN–GeM)** *(Substantial — Regional)* | Anchor accounts via GSTIN check-digit + PAN extraction + MCA CIN/DIN networks (Probe42/Tofler) and live GeM tenders. *(Indian Sales, Finance/Credit, Leadership)* | High via Indian APIs & open GeM feeds; unincorporated proprietorships/clubs lack CINs. | Redistribution contract restrictions; statutory filing lag vs. live ops. |
| **5** | **Frontline Micro-Stewardship & Self-Healing Graph Loop** *(Incremental-to-Substantial)* | Embed 1-click inline contestability (`"Departed"`, `"Wrong parent"`, `"Split duplicate"`) in daily briefs + confirm fixes back to reps. *(RevOps, Stewards, AEs, SDRs)* | High; still requires RevOps steward adjudication on high-impact parent splits. | Missing segregation of duties corrupting shared hierarchies; unanswered flags killing participation. |
| **6** | **Permission-Scoped Customer Context MCP Server** *(Substantial — Ecosystem)* | Expose resolved, bi-temporal, DPDP-filtered graph via enterprise MCP with per-user OAuth across Claude, ChatGPT, Gemini, Copilot. *(Tech-Savvy Reps, GTM Engineers, RevOps)* | High; evolving MCP spec (including July 2026 stateless changes). | Over-permissive write tools; becoming an invisible backend if core UX lags. |
| **7** | **DPDP-Native Compliance & Consent Provenance Layer** *(Substantial — Regulatory)* | Embed source provenance, DPDP Section 3(c)(ii) exclusion tags, consent receipts, 1-year retention logs, and hashed suppression tombstones directly in graph properties. *(Legal/DPO, Procurement, Leadership, SDRs)* | High; DPDP Board case law on public B2B data still maturing (May 13, 2027 enforcement; ₹250 Cr penalties). | Short-term raw outbound volume reduction requiring SDR leadership alignment. |
| **8** | **Cross-Account Alumni & Ecosystem Migration Radar** *(Speculative / Constrained)* | Track verified career transitions of past satisfied buyers & graduating engineering leads into funded startups/OEMs for warm intro paths. *(AEs, Founders, SDRs)* | Low-Medium; heavily constrained by LinkedIn ToS (hiQ) and DPDP personal-data consent limits. | Severe legal/platform risk if built on unauthorized scraping; viable only via licensed partners or opt-in communities. |

---

### 11. UI/UX & Experience Requirements

#### 11.1 User Environments & Four Core Anxieties to Dissolve
Sellers operate in high-interruption workflows (pings every ~2 minutes / 275 pings/day; 48% fragmented) across desktop, mobile commutes (e.g., industrial estates like Peenya or Mangolpuri), WhatsApp, and low-connectivity trade-show halls. Every UX decision must directly neutralize four adoption-blocking anxieties:
1. **Pre-Call Embarrassment Anxiety**: Quoting stale contacts or walking blind into an angry support/refund ticket.
2. **CRM Surveillance Anxiety**: Veteran reps fearing loss of relationship autonomy.
3. **Tool-Sprawl Exhaustion**: Managing ~8 tools per deal.
4. **AI Skepticism**: Fearing one hallucinated claim will destroy hard-won buyer credibility.

#### 11.2 Experience Philosophy: "Hiding the Graph Hairball"
- **No Raw Graph Hairballs or Query Syntax**: Never expose full-database force-directed webs or Cypher/SPARQL syntax to frontline reps.
- **Graph-Powered, Workflow-Shaped Surfaces**: Default views are scannable **Knowledge Cards** and **Chronological Timelines**. Visual node-link graphs appear strictly on demand for topology questions (parent-child trees, buying-committee paths, merge debugging), tightly scoped to **1–2 hops (`<= 15–25` focal nodes)** with ontology-guided grouping, user-triggered expansion, and a synchronized **WCAG 2.2 keyboard-navigable tree/table view**.

#### 11.3 Onboarding & Progressive Disclosure
- **Shadow-Mode Instant Proof (Time-to-Value in Minutes)**: Connect read-only sources (or upload 2–3 raw exports: CRM accounts, ERP/orders, support tickets) with zero Day-1 CRM write-back risk → receive an immediate **Graph Health & Resolution Preview** (duplicate clusters found, multi-branch rollups, open operational risks) → open directly onto one **flagship familiar account** with clickable source proofs (no forced tutorial modals).
- **Role-Aware Progressive Disclosure**:
  - *Beginners / Junior Reps*: 30-second Knowledge Cards, guided plain-English query prompts, pre-explained signal rationales, safe read-only exploration.
  - *Experienced Reps / Managers / RevOps*: Keyboard shortcuts, custom multi-hop filter chips, saved dynamic territory views, survivorship rule controls, bulk stewardship queues, and MCP client tokens.

#### 11.4 Three-Layer Information Hierarchy & Automation Control Spectrum
- **Layer 1 (5-Second Executive Scan)**: Canonical identity, parent-group link, conditional critical operational risk banner (shown only when an active refund/ticket/credit hold exists), 3–4 headline metrics (group spend, open pipeline, recency, freshness), and top recommended actions.
- **Layer 2 (30-Second Structured Evidence)**: Expandable Knowledge Cards (commercial/order history, buying committee, public evidence, catalog whitespace) with compact source label + relative date on every line.
- **Layer 3 (Forensic Inspection on Demand)**: Non-blocking slide-over Evidence Drawer on citation click showing raw episode excerpts, temporal validity windows, and competing assertions.
- **Automation Spectrum**:
  - *Silent background automation*: Ingestion, normalization, exact tax/registry key resolution, freshness scoring, scheduled public monitoring.
  - *Soft automation + 1-click undo/flag*: High-confidence probabilistic matches, brief generation, batched daily digests.
  - *Mandatory human approval*: Borderline entity merges/splits, conflicting CRM write-backs, territory boundary shifts, and **100% of external customer outreach** (AI drafts talking points only; never sends unreviewed messages).

#### 11.5 Five Trust Calibration Principles (CHI / CSCW / Aether Grounded)
1. **Raw Background Evidence Over Self-Rationalizing AI Prose**: Every claim links directly to its primary episode, invoice, ticket, or public URL (never verbose self-rationalizing filler).
2. **Neutral, Non-Anthropomorphic Framing**: No fictional AI teammate personas; explicitly label synthesized briefings and outreach angles as drafts/suggestions.
3. **First-Class Contradiction & Staleness Callouts**: Side-by-side Conflict Indicator when authoritative sources disagree; explicit `Freshness Decay` badge for unverified contacts `>90 days`.
4. **Distinguishing Hard Facts from Inferences**: Distinct visual containers and labels separating observed facts (paid invoices, MCA filings, verbatim tickets) from probabilistic AI inferences (next-need predictions, whitespace estimates).
5. **Explicit `"Not Checked"` vs. `"Checked — None Found"` States**: Never leave empty sections ambiguous; distinguish clean zero-alert checks from failed/missing-key checks.

#### 11.6 Navigation Model & Search / Query Mechanics
- **Role-Adaptive Dual-Surface Experience Model**:
  - *Frontline Daily Loop (Ambient + Action-Queue)*: Pre-meeting brief push, concise daily digest, CRM sidebar, WhatsApp/Slack alerts, and MCP access.
  - *Deep Investigation & Governance Surfaces*: Deep-links seamlessly into the unified Web **Account Hub**, **Territory Query Studio**, and **RevOps Stewardship Console**.
- **Global Search & Territory Query Compilation**: Sub-second fuzzy global search across trade names, legal MCA names, parent groups, GSTINs, PANs, stakeholders, emails, and SKU categories. Natural-language territory prompts always compile visibly into **editable structured filter pills and hop constraints** (`AND`/`OR`/`NOT`, temporal windows, parent-rollup toggles, custom sorting by whitespace, recency, LTV, or risk severity) alongside deterministic counts.

#### 11.7 Conceptual UI Components

| Component | Conceptual Behavior | Rejected Alternative | Key Trade-Off |
| :--- | :--- | :--- | :--- |
| **Account Brief Knowledge Card Stack** | 7 modular vertical cards: (1) Identity & Parent Hierarchy bar, (2) Conditional Operational Risk Banner, (3) 30-Second Cited Summary, (4) Commercial/Order/Quote Snapshot, (5) Buying Committee & Role Gaps, (6) Public Evidence Timeline, (7) Suggested Next Actions. | Continuous AI chat essay; multi-tab CRM views | Less freeform than chat, but far faster to scan and audit pre-call. |
| **Inline Provenance & Temporal Inspector Drawer** | Non-blocking side drawer on citation click (touch + keyboard accessible—no hover-only) showing raw excerpt, source/URL, `valid_from`/`valid_until`, ingestion timestamp, authority rank, and competing values. | Hover-only tooltips; detached bottom footnotes | Requires persisting and indexing raw snippets alongside resolved facts. |
| **Scoped Relationship & Hierarchy Explorer** | 1–2 hop visual explorer (`<= 15–25` focal nodes) for corporate tree OR buying-committee/product links, synchronized with a WCAG 2.2 keyboard-navigable tree/table view and on-demand hop expansion. | Full-graph force-directed canvas; indented text alone | Synchronized visual + tabular views add scope but guarantee usability & accessibility. |
| **NL-to-Structured Territory Query Bar** | Plain-language prompt bar compiling visibly into editable filter chips and graph-hop pills alongside deterministic counts and ranked tables. | Black-box chat reply; rigid 40-dropdown form | Slightly busier than bare prompt box, but prevents silent miscounting. |
| **Stewardship Merge / Split Diff Workbench** | Side-by-side duplicate candidate view highlighting match evidence (shared PAN, fuzzy name, phone), conflicts, survivorship preview, and Merge / Keep-Separate / Unmerge actions. | Silent auto-merge; offline CSV dedupe | Requires assigned RevOps steward cadence; mitigated via bulk-approval of high-confidence clusters. |
| **Signal Triage Feed with Burn-Budget Controls** | Actionable cards (`What Changed`, `Why Now`, `Assigned Owner`, `Cited Proof`, `First Action`) + 1-click triage (`Accept & Open Brief`, `Snooze`, `Not Relevant — Reason`) + scheduled digests. | Unfiltered real-time Slack firehose; unprioritized CRM tasks | Batching non-urgent triggers trades instant pings for durable `>30%` actionability. |
| **Bi-Temporal Account Timeline Scrubber** | Unified chronological rail interleaving internal milestones (orders, quotes, tickets, meetings) and external events (funding, leadership moves, tenders) plus `"As-Of Date"` historical state view. | Flat reverse-chronological CRM log | Requires event clustering & category filters so routine emails never bury escalations. |

---

### 12. Complete End-to-End User Journeys

1. **Journey 1 — First-Time Onboarding & Initial Graph Resolution (Meera & Vikram)**: Meera connects read-only CRM, ERP/e-commerce orders, and support exports (or sample CSVs) with ICP/territory rules → receives an instant Graph Health Preview → adjudicates top 10 highest-revenue ambiguous pairs in the Merge/Split Diff Workbench and sets survivorship (ERP for legal name/GSTIN; CRM for owner) → invites Vikram & Rohan in zero-risk shadow mode → Vikram inspects a consolidated parent brief revealing ₹62L scattered branch spend + an active GeM tender.
2. **Journey 2 — Returning User Daily Morning Triage (Rohan)**: At 8:45 AM, Rohan gets a concise Slack/email/WhatsApp digest with today's 3 meeting briefs and 2 owner-routed Next-Need Signals; his Action Queue separates an urgent operational delay ticket from a Seed-funded dev-kit expansion opportunity; he coordinates the delay with Support first, accepts the expansion signal, and snoozes a lower-priority signal.
3. **Journey 3 — Pre-Call Account Brief Prep & Verification (Rohan)**: 15 minutes pre-call, sub-second global search matches trade and legal MCA names; Account Brief loads in `<1s` (Parent + 2 GSTIN branches, ₹14.8L spend, zero PCB/3D orders, healthy ops badge, 3 cited public items); Rohan spots a Conflict Indicator on Head of Hardware Engineering (CRM lists Suresh K., 14m stale vs. 2-month-old press release quoting Deepa R.), inspects the Provenance Drawer, clicks 1-click micro-stewardship (`Confirm Deepa R. / Flag Suresh K. departed`), and scans 3 cited PCB Stack DFM talking points.
4. **Journey 4 — Complex Multi-Hop Territory Query & Whitespace Discovery (Vikram)**: Vikram enters natural language (*KA & MH accounts with >₹5L Compute/Sensors spend in 12m, zero PCB/3D orders, ≥1 public signal*) → sees visible editable chips (`Parent-Group Rollup: ON`, etc.) → gets 24 parent groups (41 child GSTINs) → inspects Whitespace Matrix, filters out 2 overdue credit-hold groups, and assigns 22 groups with pre-built briefs to AEs.
5. **Journey 5 — Lead Discovery & Next-Need Signal Execution (Ananya)**: Ananya filters *"Lookalike of Top 15 Closed-Won Robotics Customers"* + MCA CIN/director webs/hiring/GeM triggers → receives 35 net-new firms while auto-excluding 6 hidden subsidiaries of AE-owned parents → reviews freshness timestamps and DPDP compliance tags → personalizes grounded draft angles (never auto-sent) for 12 verified contacts and exports to her sequencer.
6. **Journey 6 — Error, Contradiction & False-Merge Recovery (Rohan & Meera)**: Rohan spots "Nova Tech Systems (Pune)" and "NovaTech Robotics (Noida)" wrongly merged via name similarity + shared distributor email → clicks `"Report Wrong Merge"` → brief immediately shows `"Under Resolution Review — Unverified Rollup"` banner → Meera unmerges in Stewardship Workbench, blacklists the shared distributor email as non-identifying, invalidates polluted brief cache, recalculates metrics, and notifies Rohan.
7. **Journey 7 — Exceptional Edge Case: Open Support Escalation Intercept (Rohan & Support)**: Next-need engine stages an overdue RF antenna reorder alert for *Auto abode*, but detects an unresolved 10-day WhatsApp refund dispute + 1-star review → **Operational-Risk Circuit Breaker** suppresses the upsell nudge and dispatches a critical Retention Escalation Alert to both AE and Support Lead with cumulative B2B account LTV.
8. **Journey 8 — Multi-User Collaboration & Abandonment Re-Engagement (Rohan, Karthik & Inactive Rep)**: Rohan shares a live Account Brief Snapshot with Karthik tagging a BOM question (in-context sensor + DFM inspection); meanwhile, an inactive veteran rep receives a zero-login Pre-Call Brief on a calendar invite (or queries via Claude MCP), uncovers an overlooked sister-company order + hiring trigger, and organically re-engages.

---

### 13. Complete Product Capability Landscape & AI Execution Boundary

#### 13.1 Strategic AI vs. Deterministic Execution Boundary
1. **100% Deterministic Logic & Rules**: Exact ID checks, GSTIN/PAN validation, LTV rollups, territory counts, RBAC/ABAC/ReBAC enforcement, opt-out suppression.
2. **Hybrid Deterministic + Statistical / Graph Algorithms**: Candidate blocking, Fellegi-Sunter probabilistic linkage scoring, bi-temporal window filtering, pruned graph walks (Personalized PageRank / scoped walks), signal threshold gating.
3. **Constrained, Grounded LLMs / AI**: Unstructured extraction (WhatsApp, emails, news, BOMs), semantic disambiguation, NL-to-structured-filter translation, cited brief narration, draft outreach angles (strictly schema- and citation-bound).
4. **Human-in-the-Loop**: Borderline merge adjudication, territory exceptions, commercial negotiation, final customer outreach approval, strategic account judgment.

#### 13.2 Fourteen Capability Domains

| # | Capability Domain | Key Capabilities | Primary Dependencies | Classification |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Core Entity & Graph Resolution** | Multi-source ingestion, hybrid ER, field survivorship, reversible merge/split, 4-tier parent-child hierarchies, bi-temporal versioning | Immutable `RawEpisode` store, persistent `xref` IDs | Foundational |
| **2** | **Account Briefs & Preparation** | Cited pre-call briefs, role-adapted formats (AE/Karthik/Exec), operational-risk banners, conflict/staleness callouts, shareable snapshots | Resolved entities, ops/order feeds, provenance store | Foundational |
| **3** | **Search, Territory Queries & Discovery** | Sub-second fuzzy typeahead (trade/legal/GSTIN/PAN/contact/SKU), NL-to-editable-chips multi-hop queries, dynamic segments, lookalikes, whitespace matrices | Governed semantic metrics, parent-child & geocoded addresses | Foundational |
| **4** | **Recommendations & Next-Need Signals** | Composite internal+external triggers (funding, hiring, GeM, reorder gaps, prototype-to-production, EOL cross-refs), next-best-action & talking points | Ownership maps, bi-temporal baselines, operational-risk gate | Foundational / High-Value |
| **5** | **Notifications & Alert Governance** | Severity-tiered delivery (Critical push / Daily digest / Weekly review), cross-channel dedupe, owner routing, quiet focus windows, burn-budget telemetry | Explicit ownership map, 30-day alert audit logs | High-Value |
| **6** | **Content & Information Management** | Immutable episode repo (invoices, emails, WhatsApp, BOM CSVs, PCB/3D RFQs, filings), normalized SKU taxonomy, freshness & retention schedules | Source connectors, PII classification & retention engine | Foundational / High-Value |
| **7** | **User Control & Personalization** | Role-based brief templates, custom ICP/whitespace weights, notification tier prefs, snooze/mute, manual AI overrides, editable NL query chips | Role profiles, preference persistence | High-Value |
| **8** | **Feedback Loops & Micro-Stewardship** | Inline 1-click contestability, `"Under Resolution Review"` safety banner, RevOps ambiguous queue, bulk-approve rules, closed-loop notifications, outcome recalibration | Stewardship roles, resolution-version cache invalidation | High-Value |
| **9** | **Integrations & Interoperability** | Salesforce, HubSpot, Zoho CRM, Shopify/WooCommerce, Tally/ERP, Zendesk/Freshdesk, Gmail/Outlook, Slack/Teams, WhatsApp Business API, webhooks, preview-gated write-back, MCP Server | Per-user OAuth delegation, survivorship guardrails | High-Value |
| **10** | **Collaboration & Communication** | Shared live brief snapshots, cross-functional `@mentions` (AE ↔ Karthik ↔ Support), clearly separated internal notes vs. observed facts, human-approved sequencer handoffs | Role-scoped visibility rules | Optional |
| **11** | **Analytics, Monitoring & Reporting** | Data-health dashboard (duplicates, completeness, freshness decay, steward queue depth, sync lag), signal-to-meeting conversion, whitespace penetration, NRR attribution | Outcome-linked telemetry, historical snapshots | High-Value / Optional |
| **12** | **History, Tracking & Auditability** | W3C PROV-O claim lineage, `"As-Of Date"` historical state, immutable merge/unmerge log, prompt/rule versioning, agent tool-call logs | Immutable episode store, versioned metadata logs | Foundational |
| **13** | **Administrative, Security & Compliance** | RBAC/ABAC/ReBAC policies, SSO/OIDC/SCIM, multi-tenant isolation, DPDP/GDPR consent & lawful-basis registry, hashed erasure tombstones, API/credit spend caps | Pre-retrieval policy evaluation across all surfaces & MCP | Foundational |
| **14** | **Customization & Extensibility** | Modular vertical ontology packs (Hardware/Robotics vs. SaaS), connector SDK, webhook agent skills, mobile/offline trade-show capture, BOM/Gerber ingestion, anonymized sector benchmarks | Stable external API/MCP contracts, strict anonymization | Optional / Future |

---

### 14. Operational Targets: Freshness, Latency, Scale & Compliance Baselines
- **Data Freshness & Bounce SLOs**: Account for ~2.1%/month B2B decay (`6.3%` at 90d, `12.6%` at 180d); run real-time pre-send verification keeping hard bounces **`<2%`**; maintain 5 continuous data-health gauges (duplicate rate, routing completeness, contact-employer accuracy, taxonomy consistency, freshness age distribution).
- **Human-Perception Latency Tiers**: `<= 0.1s–0.3s` local UI/typeahead; `<= 1.0s` pre-resolved Account Briefs & scoped hierarchies; `1.0s–8.0s` streaming NL territory queries (filter chips `<1.5s`, deterministic table even if LLM summary fails); `10s–Minutes` non-blocking background enrichment/batch ER with partial-result commits.
- **Compliance & Accessibility Floor**:
  - **India DPDP Act 2023 & Rules 2025** (May 13, 2027 enforcement): 22-language notice versioning, global suppression list, 90-day grievance & 48-hour pre-erasure workflows, 1-year security/access log retention, 72-hour breach reporting readiness, and strict partitioning of B2C minor/student data from B2B profiling.
  - **Global Privacy & EU AI Act**: CCPA B2B notice/opt-out, GDPR Art. 17 hashed tombstones + financial retention split, zero unauthorized scraping, Article 50 AI disclosure, and zero workplace emotion recognition or individual credit scoring.
  - **WCAG 2.2 Level AA**: Non-color redundant encoding, synchronized accessible HTML tables, roving-tabindex keyboard navigation, `>= 24×24 px` targets, `>= 4.5:1` / `>= 3:1` contrast, reduced-motion, and `200%–400%` zoom reflow.

---

### 15. Phase 13 Additions: Pre-Evals & 6 Bonus Capabilities (`ADR-0017`)
- **Indian Naming Edge Cases**: Transliteration folding (`Laxmi`/`Lakshmi`, `Shri`/`Shree`/`Sri`, `Vishnu`/`Bishnu`, `Bharat`/`Bharath`, `ph`/`f`, `v`/`w`, double-vowel collapse) and B2B abbreviation/city-code expansion (`Engg.`, `Mfg.`, `Tech.`, `Inds.`, `Auto.`, `Elec.`, `Sys.`, `Ent.`, `Sol.`, `BLR`/`BOM`/`PNQ`/`HYD`/`MAA`) with core-brand false-merge guards.
- **Resilient PIN-to-District Reasoning**: Deterministic `PIN[:3]` district / `PIN[:2]` postal-region lookup with Hamming-distance-1 typo repair (`repaired_from_typo`, `confidence_penalty`, warning) and fail-closed `district=None` / `unknown` on invalid leading digits (`0`, `9`) or `>= 2` conflicting digits.
- **Harder Adversarial ER Benchmark**: 128-pair labelled messy fixture across 8 adversarial categories (`Match Rate >= 92%`, `False-Merge Rate <= 2%`, `0%` supernode/PIN-only false merges) plus reproducible p50/p95 latency harness.
- **Plain-English Explanations & Explicit `"unknown"` State**: Every inferred object (`AI_INFERENCE` claims, `CorroborationSummary`, `NextNeedItem`, `AccountNeedInference`, `LookalikeLeadCandidate`, `ReadinessCoachResponse`) carries a non-empty plain-English `explanation`. Thin-evidence accounts explicitly output `"unknown"` instead of guessing `"Awareness"` at `0.65`.
- **One-Screen Mobile Call Prep**: `100dvh`-fitted single-screen mobile brief mode with `>= 44px` tap targets, DPDP-filtered primary contact, status pill (fire/contested/`unknown`), top pitch with explanation, 1-tap `See proof`, and `Phone 1-screen` / `Full brief` toggle.

---

### 16. Implemented Surface Summary & Documentation Links (`ADR-0015`–`ADR-0017`)
- **Full-Canvas Explorer & Bi-Temporal Time Travel (`ADR-0015`)**: Added dedicated `/graph` explorer (`d3-force`, `Company Tree`, `Focus`, `Graph | Heatmap | Split`), dual `as_of` + `system_as_of` time travel, per-account evidence reviews (`ckg_evidence_reviews`, `ckg_source_documents`), downloadable onboarding sample packs, and `scripts/seed-showcase.py`.
- **Commerce, Sessions, Prospects, Corroboration & DPDP DSR (`ADR-0016`)**: Added extensible custom entity registry (`ckg_entity_types`, `ckg_custom_entities`), public lookalike prospects (`ckg_public_prospects`, `order_count = 0`), `ckg_source_health`, `SharedIpRegistry` NAT/supernode guard, `Noisy-OR` independence-weighted corroboration, and DPDP DSR lookup/erasure covering `ip_address` and `device_id`.
- **Operator & User Docs**: Quickstart and repo-user guide live in [README.md](README.md), role workflows in [docs/user-guide.md](docs/user-guide.md), API/MCP reference in [docs/api-reference.md](docs/api-reference.md), and release history in [CHANGELOG.md](CHANGELOG.md).
