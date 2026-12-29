"use client";

import React, { use, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import * as Tabs from "@radix-ui/react-tabs";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  FileSearch,
  Flag,
  Send,
  ShieldAlert,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { EvidenceDrawer } from "@/components/EvidenceDrawer";
import { ScopedGraphExplorer } from "@/components/ScopedGraphExplorer";
import { ConfidenceHeatmap } from "@/components/ConfidenceHeatmap";
import { buildAccountConfidenceStrip } from "@/lib/graph/confidence";
import { AccountTimeline } from "@/components/AccountTimeline";
import { BiTemporalControlBar } from "@/components/BiTemporalControlBar";
import { CollabAndIntrosPanel, DesignInAndCoachPanel } from "@/components/AccountExtensionsPanels";
import type { EvidenceInspectorBundle, GraphEdgeData, GraphNodeData, HeatmapCell } from "@/types/domain";

export default function AccountBriefPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();
  const { api, accounts, principal, isDemoMode, approvedDraftIds, approveDraft } = useAppStore();

  const tenantUserKey = principal ? `${principal.tenantId}:${principal.userId}` : isDemoMode ? "demo" : "anon";
  const activeTab = searchParams.get("tab") ?? "brief";

  const [asOf, setAsOf] = useState<string | null>(null);
  const [systemAsOf, setSystemAsOf] = useState<string | null>(null);

  const accountQuery = useQuery({
    queryKey: ["account", tenantUserKey, id, asOf, systemAsOf],
    queryFn: ({ signal }) => api.getAccount(id, { asOf, systemAsOf }, signal),
    initialData: () => (!asOf && !systemAsOf ? accounts.find((a) => a.id === id) : undefined),
  });
  const account = accountQuery.data ?? accounts.find((a) => a.id === id);

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedProvId, setSelectedProvId] = useState<string | null>(null);
  const [selectedClaimLabel, setSelectedClaimLabel] = useState<string | undefined>(undefined);
  const [bundle, setBundle] = useState<EvidenceInspectorBundle | null>(null);
  const [bundleLoading, setBundleLoading] = useState(false);
  const [fireAcknowledged, setFireAcknowledged] = useState(false);
  const [selectedCellKey, setSelectedCellKey] = useState<string | null>(null);
  const [highlightedNodeIds, setHighlightedNodeIds] = useState<Set<string> | null>(null);

  const enrichedGraphNodes: GraphNodeData[] = useMemo(() => {
    if (!account) return [];
    return account.graphNodes.map((n) => {
      const prov = account.provenance[n.provenanceId];
      return {
        ...n,
        accountId: account.id,
        commercialGroup: account.hierarchy.commercialGroup,
        confidence: n.confidence ?? prov?.confidence ?? null,
        epistemic: n.epistemic ?? prov?.epistemic ?? "OBSERVED_FACT",
        hasConflict: Boolean(n.hasConflict || n.contested || prov?.conflictWith),
        connector: n.connector ?? prov?.connector ?? null,
      };
    });
  }, [account]);

  const accountHeatmap = useMemo(
    () => (account ? buildAccountConfidenceStrip(account) : null),
    [account]
  );

  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const [tabPill, setTabPill] = useState<{ left: number; width: number; ready: boolean }>({
    left: 0,
    width: 0,
    ready: false,
  });

  const measureTab = useCallback(() => {
    const el = tabRefs.current[activeTab];
    if (!el) return;
    setTabPill({ left: el.offsetLeft, width: el.offsetWidth, ready: true });
  }, [activeTab]);

  useLayoutEffect(() => {
    measureTab();
  }, [measureTab]);

  useEffect(() => {
    window.addEventListener("resize", measureTab);
    return () => window.removeEventListener("resize", measureTab);
  }, [measureTab]);

  if (!account) {
    return (
      <div className="glass-card p-8 text-center space-y-3">
        <h1>Account not found</h1>
        <p className="text-sm text-[var(--color-text-secondary)]">
          We could not find this account.
        </p>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
        >
          <ArrowLeft className="w-4 h-4" strokeWidth={1.5} />
          <span>Back to accounts</span>
        </Link>
      </div>
    );
  }

  const fetchEvidence = async (opts: {
    provId?: string;
    nodeId?: string;
    edgeId?: string;
    label: string;
  }) => {
    setSelectedProvId(opts.provId ?? null);
    setSelectedClaimLabel(opts.label);
    setDrawerOpen(true);
    setBundleLoading(true);
    try {
      const next = await api.getEvidenceBundle(account.id, {
        nodeId: opts.nodeId,
        edgeId: opts.edgeId,
        provenanceId: opts.provId,
      });
      setBundle(next);
    } finally {
      setBundleLoading(false);
    }
  };

  const openEvidence = (provId: string, label: string, nodeId?: string) => {
    void fetchEvidence({ provId, nodeId, label });
  };

  const openEdgeEvidence = (edge: GraphEdgeData) => {
    void fetchEvidence({
      edgeId: edge.id,
      provId: edge.provenanceId ?? undefined,
      label: `Link: ${edge.label.replaceAll("_", " ")}`,
    });
  };

  const setTab = (tab: string) => {
    const next = new URLSearchParams(searchParams.toString());
    next.set("tab", tab);
    router.replace(`/accounts/${account.id}?${next.toString()}`, { scroll: false });
  };

  const focalNode = account.graphNodes.find((n) => n.hop === 0) ?? account.graphNodes[0];
  const isDraftApproved = approvedDraftIds.includes(account.id);
  const outreachBlocked = account.activeFire.hasFire && !fireAcknowledged;
  const activeProvenance =
    bundle?.sources[0] ?? (selectedProvId ? account.provenance[selectedProvId] ?? null : null);

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="text-xs text-[var(--color-text-secondary)] flex flex-wrap items-center gap-1.5">
        <Link href="/" className="hover:text-[var(--color-text-primary)] hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-3.5 h-3.5" strokeWidth={1.5} />
          <span>Accounts</span>
        </Link>
        <span>/</span>
        <span>{account.hierarchy.commercialGroup}</span>
        <span>/</span>
        <span className="text-[var(--color-text-primary)] font-medium">{account.name}</span>
      </nav>

      {/* Layer 1: 5-Second Scan Header */}
      <header className="glass-card p-6 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
          <div className="space-y-2 min-w-0">
            <h1>{account.name}</h1>
            <div className="text-xs text-[var(--color-text-secondary)] flex flex-wrap items-center gap-x-3 gap-y-1">
              <span>{account.industry}</span>
              <span>·</span>
              <span>{account.region}</span>
              <span>·</span>
              <span>Owner: {account.owner}</span>
              <span>·</span>
              <span className="font-mono tabular-nums font-medium text-[var(--color-text-primary)]">
                Yearly sales: INR {account.arrInrLakhs.toFixed(1)}L
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                PAN {account.hierarchy.pan}
              </span>
              <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                GSTIN {account.hierarchy.gstin}
              </span>
              {account.hierarchy.cin && (
                <span className="glass-pill text-xs font-mono px-2.5 py-0.5">
                  CIN {account.hierarchy.cin}
                </span>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() =>
                openEvidence(
                  focalNode?.provenanceId ?? account.claims[0]?.provenanceId ?? "",
                  `${account.name} (Focal Account)`,
                  focalNode?.id
                )
              }
              className="min-h-[44px] px-4 glass-pill inline-flex items-center gap-1.5 text-sm font-medium"
            >
              <Flag className="w-4 h-4" strokeWidth={1.5} />
              <span>Report issue</span>
            </button>
          </div>
        </div>

        {/* Circuit Breaker 1: Active Operational Fire */}
        {account.activeFire.hasFire && (
          <div
            role="alert"
            className="p-4 rounded-2xl border border-[var(--color-status-danger)] bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          >
            <div className="flex items-start gap-2.5">
              <AlertOctagon className="w-5 h-5 shrink-0 mt-0.5" strokeWidth={1.5} />
              <div className="text-sm">
                <div className="font-medium">
                  Urgent issue ({account.activeFire.ticketId} · {account.activeFire.severity})
                </div>
                <p className="text-xs mt-0.5">{account.activeFire.summary}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setFireAcknowledged((v) => !v)}
              className="min-h-[40px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0 hover:opacity-90"
            >
              {fireAcknowledged ? "Unblocked — noted" : "I saw this"}
            </button>
          </div>
        )}

        {/* Circuit Breaker 2: Contested Cluster */}
        {account.contestedCluster.isContested && (
          <div
            role="status"
            className="p-4 rounded-2xl border border-[var(--color-status-warning)] bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          >
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" strokeWidth={1.5} />
              <div className="text-sm">
                <div className="font-medium">
                  Needs review — totals may change (v{account.contestedCluster.resolutionVersion})
                </div>
                <p className="text-xs mt-0.5">{account.contestedCluster.reason}</p>
              </div>
            </div>
            <Link
              href="/stewardship"
              className="min-h-[40px] px-4 inline-flex items-center justify-center rounded-full glass-pill text-[var(--color-text-primary)] text-xs font-medium shrink-0"
            >
              Review in Fix data
            </Link>
          </div>
        )}
      </header>

      {/* Shared Dual Bi-Temporal Bar driving KPIs, claims, mini-graph, history, and activity together */}
      <BiTemporalControlBar
        asOf={asOf}
        systemAsOf={systemAsOf}
        onAsOfChange={setAsOf}
        onSystemAsOfChange={setSystemAsOf}
        milestones={account.milestones ?? []}
        diffSummary={account.diffSummary ?? null}
        compact
      />

      {/* Layer 2: Structured Tabs */}
      <Tabs.Root value={activeTab} onValueChange={setTab} className="space-y-4">
        <Tabs.List
          aria-label="Account sections"
          className="liquid-glass-track relative inline-flex items-center gap-1 p-1.5 rounded-full overflow-x-auto max-w-full"
        >
          {tabPill.ready && (
            <span
              aria-hidden="true"
              className="liquid-glass-thumb pointer-events-none absolute top-1.5 bottom-1.5 left-0 rounded-full"
              style={{
                width: `${tabPill.width}px`,
                transform: `translate3d(${tabPill.left}px, 0, 0)`,
              }}
            />
          )}
          {[
            { id: "brief", label: "Summary & people" },
            { id: "graph", label: "Company tree" },
            { id: "activity", label: "Commercial & activity" },
            { id: "timeline", label: "History" },
            { id: "design-in", label: "Parts & call prep" },
            { id: "collab", label: "Notes & intros" },
          ].map((tab) => (
            <Tabs.Trigger
              key={tab.id}
              ref={(el) => {
                tabRefs.current[tab.id] = el;
              }}
              value={tab.id}
              className="relative z-10 min-h-[38px] px-4 rounded-full text-sm font-medium data-[state=active]:text-[var(--color-text-on-action)] text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] whitespace-nowrap transition-colors duration-150"
            >
              {tab.label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        <Tabs.Content value="brief" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <section className="lg:col-span-2 space-y-3" aria-labelledby="claims-heading">
              <h2 id="claims-heading">Key facts</h2>
              <div className="grid grid-cols-1 gap-3">
                {account.claims.map((claim) => (
                  <div
                    key={claim.id}
                    className="glass-card p-5 flex flex-col sm:flex-row sm:items-start justify-between gap-3"
                  >
                    <div className="space-y-1.5 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-secondary)]">
                          {claim.label}
                        </span>
                        <EpistemicBadge kind={claim.epistemic} />
                        {claim.diffState && claim.diffState !== "unchanged" && (
                          <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-[var(--color-surface-elevated)] border border-[var(--color-border-subtle)]">
                            {claim.diffState}
                          </span>
                        )}
                        {claim.staleOver90d && (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                            <Clock className="w-3 h-3" strokeWidth={1.5} />
                            <span>Over 90 days old</span>
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-medium">{claim.value}</p>
                      <p className="text-xs font-mono text-[var(--color-text-secondary)]">
                        Last checked: {claim.lastVerifiedAt}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => openEvidence(claim.provenanceId, claim.label)}
                      className="min-h-[40px] px-4 glass-pill inline-flex items-center gap-1.5 text-xs font-medium shrink-0"
                    >
                      <FileSearch className="w-3.5 h-3.5" strokeWidth={1.5} />
                      <span>See proof</span>
                    </button>
                  </div>
                ))}
                {account.claims.length === 0 && (
                  <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
                    No facts recorded on or before the selected time-travel date.
                  </div>
                )}
              </div>
            </section>

            <div className="space-y-5">
              <section aria-labelledby="coverage-heading" className="glass-card p-5 space-y-3">
                <h2 id="coverage-heading" className="text-sm font-medium">
                  Sources checked
                </h2>
                <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
                  {account.coverageChecks.map((chk) => (
                    <li key={chk.source} className="py-2.5 flex items-center justify-between gap-2">
                      <span className="font-medium">{chk.source}</span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full font-mono text-[11px] ${
                          chk.state === "VERIFIED"
                            ? "bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]"
                            : chk.state === "CHECKED_NONE_FOUND"
                              ? "glass-pill text-[var(--color-text-secondary)]"
                              : "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]"
                        }`}
                      >
                        {chk.state === "VERIFIED"
                          ? "Checked"
                          : chk.state === "CHECKED_NONE_FOUND"
                            ? "Checked — nothing found"
                            : "Not checked"}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>

              <section aria-labelledby="draft-heading" className="glass-card p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h2 id="draft-heading" className="text-sm font-medium">
                    Draft email (needs your OK)
                  </h2>
                  <EpistemicBadge kind="AI_INFERENCE" />
                </div>
                <div className="p-3.5 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-xs space-y-1.5">
                  <div className="font-medium">{account.draftOutreach.subject}</div>
                  <p className="text-[var(--color-text-secondary)] leading-relaxed">
                    {account.draftOutreach.body}
                  </p>
                </div>

                {isDraftApproved ? (
                  <div className="p-3 rounded-2xl bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-xs font-medium flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                    <span>Approved by {account.owner}. Ready for you to send.</span>
                  </div>
                ) : (
                  <button
                    type="button"
                    disabled={outreachBlocked}
                    onClick={() => approveDraft(account.id)}
                    className={`min-h-[44px] w-full px-5 inline-flex items-center justify-center gap-2 rounded-full text-sm font-medium ${
                      outreachBlocked
                        ? "glass-pill text-[var(--color-text-secondary)] cursor-not-allowed"
                        : "bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] hover:opacity-90"
                    }`}
                  >
                    <Send className="w-4 h-4" strokeWidth={1.5} />
                    <span>
                      {outreachBlocked ? "Paused — urgent issue open" : "Approve draft"}
                    </span>
                  </button>
                )}
              </section>
            </div>
          </div>

          <section aria-labelledby="committee-heading" className="space-y-3">
            <h2 id="committee-heading">Key people & contact rules</h2>
            <div className="glass-card overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-xs">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-medium">Name</th>
                    <th scope="col" className="px-4 py-3 font-medium">Role</th>
                    <th scope="col" className="px-4 py-3 font-medium">Email</th>
                    <th scope="col" className="px-4 py-3 font-medium">Contact status</th>
                    <th scope="col" className="px-4 py-3 font-medium text-right">Proof</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {account.stakeholders.map((stk) => (
                    <tr key={stk.id} className="hover:bg-[var(--color-surface-recessed)]">
                      <td className="px-4 py-3 font-medium">{stk.name}</td>
                      <td className="px-4 py-3 text-xs text-[var(--color-text-secondary)]">
                        {stk.role} · {stk.department}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs">{stk.email}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {stk.suppressed ? (
                            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]">
                              <ShieldAlert className="w-3.5 h-3.5" strokeWidth={1.5} />
                              <span>Do not contact ({stk.suppressionReason})</span>
                            </span>
                          ) : (
                            <span className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]">
                              {stk.consentTag}
                            </span>
                          )}
                          {stk.staleOver90d && (
                            <span className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                              Over 90 days old
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => openEvidence(stk.provenanceId, stk.name, `person:${stk.id}`)}
                          className="min-h-[34px] px-3 glass-pill text-xs font-medium"
                        >
                          See proof
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </Tabs.Content>

        <Tabs.Content value="graph" className="space-y-4">
          {accountHeatmap && (
            <ConfidenceHeatmap
              model={accountHeatmap}
              selectedCellKey={selectedCellKey}
              onSelectCell={(cell: HeatmapCell) => {
                const same = selectedCellKey === cell.key;
                setSelectedCellKey(same ? null : cell.key);
                setHighlightedNodeIds(
                  same || cell.targetNodeIds.length === 0 ? null : new Set(cell.targetNodeIds)
                );
                if (!same && cell.primaryProvenanceId) {
                  openEvidence(cell.primaryProvenanceId, cell.label, cell.targetNodeIds[0]);
                }
              }}
              compact
              hideToolbar
            />
          )}
          <ScopedGraphExplorer
            nodesData={enrichedGraphNodes}
            edgesData={account.graphEdges}
            onInspectProvenance={openEvidence}
            onInspectEdge={openEdgeEvidence}
            highlightedNodeIds={highlightedNodeIds}
          />
        </Tabs.Content>

        <Tabs.Content value="activity" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Invoices */}
            <section className="glass-card p-5 space-y-3">
              <h2 className="text-sm font-medium">Invoices ({account.invoices?.length ?? 0})</h2>
              {(account.invoices ?? []).length === 0 ? (
                <p className="text-xs text-[var(--color-text-secondary)]">No invoices active at this date.</p>
              ) : (
                <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
                  {(account.invoices ?? []).map((inv) => (
                    <li key={inv.id} className="py-2.5 flex items-center justify-between gap-3">
                      <div>
                        <div className="font-medium font-mono">{inv.number} · INR {inv.amountInrLakhs.toFixed(1)}L</div>
                        <div className="text-[var(--color-text-secondary)]">{inv.status} · issued {inv.issuedAt}</div>
                      </div>
                      <button type="button" onClick={() => openEvidence(inv.provenanceId, `Invoice ${inv.number}`)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Contracts */}
            <section className="glass-card p-5 space-y-3">
              <h2 className="text-sm font-medium">Contracts ({account.contracts?.length ?? 0})</h2>
              {(account.contracts ?? []).length === 0 ? (
                <p className="text-xs text-[var(--color-text-secondary)]">No contracts active at this date.</p>
              ) : (
                <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
                  {(account.contracts ?? []).map((ctr) => (
                    <li key={ctr.id} className="py-2.5 flex items-center justify-between gap-3">
                      <div>
                        <div className="font-medium">{ctr.title}</div>
                        <div className="text-[var(--color-text-secondary)]">{ctr.status} · INR {ctr.valueInrLakhs.toFixed(1)}L · {ctr.paymentTerms}</div>
                      </div>
                      <button type="button" onClick={() => openEvidence(ctr.provenanceId, ctr.title)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Deals & Tenders */}
            <section className="glass-card p-5 space-y-3">
              <h2 className="text-sm font-medium">Deals ({account.deals?.length ?? 0}) & Tenders ({account.tenders?.length ?? 0})</h2>
              <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
                {(account.deals ?? []).map((dl) => (
                  <li key={dl.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium">{dl.title}</div>
                      <div className="text-[var(--color-text-secondary)]">{dl.stage} · INR {dl.amountInrLakhs.toFixed(1)}L</div>
                    </div>
                    <button type="button" onClick={() => openEvidence(dl.provenanceId, dl.title)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                  </li>
                ))}
                {(account.tenders ?? []).map((tn) => (
                  <li key={tn.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium font-mono">{tn.referenceId} ({tn.portal})</div>
                      <div className="text-[var(--color-text-secondary)]">{tn.title} · INR {tn.valueInrLakhs.toFixed(1)}L</div>
                    </div>
                    <button type="button" onClick={() => openEvidence(tn.provenanceId, tn.referenceId)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                  </li>
                ))}
              </ul>
            </section>

            {/* Tickets, BOM & Communications */}
            <section className="glass-card p-5 space-y-3">
              <h2 className="text-sm font-medium">Tickets, BOM & Messages</h2>
              <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
                {(account.tickets ?? []).map((tk) => (
                  <li key={tk.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium font-mono">{tk.ticketRef} · {tk.severity} ({tk.status})</div>
                      <div className="text-[var(--color-text-secondary)]">{tk.summary}</div>
                    </div>
                    <button type="button" onClick={() => openEvidence(tk.provenanceId, tk.ticketRef)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                  </li>
                ))}
                {(account.bomItems ?? []).map((bm) => (
                  <li key={bm.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium font-mono">{bm.partNumber} ({bm.lifecycleStatus}) × {bm.quantity}</div>
                      <div className="text-[var(--color-text-secondary)]">{bm.description}{bm.replacementPart ? ` → ${bm.replacementPart}` : ""}</div>
                    </div>
                    <button type="button" onClick={() => openEvidence(bm.provenanceId, bm.partNumber)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                  </li>
                ))}
                {(account.communications ?? []).map((cm) => (
                  <li key={cm.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-medium">{cm.channel.toUpperCase()} · {cm.subject}</div>
                      <div className="text-[var(--color-text-secondary)]">{cm.excerpt}</div>
                    </div>
                    <button type="button" onClick={() => openEvidence(cm.provenanceId, cm.subject)} className="min-h-[30px] px-3 glass-pill text-xs">See proof</button>
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </Tabs.Content>

        <Tabs.Content value="timeline">
          <AccountTimeline
            events={account.timeline}
            asOf={asOf}
            systemAsOf={systemAsOf}
            onAsOfChange={setAsOf}
            onSystemAsOfChange={setSystemAsOf}
            milestones={account.milestones ?? []}
            diffSummary={account.diffSummary ?? null}
            onInspectProvenance={openEvidence}
          />
        </Tabs.Content>

        <Tabs.Content value="design-in">
          <DesignInAndCoachPanel accountId={account.id} />
        </Tabs.Content>

        <Tabs.Content value="collab">
          <CollabAndIntrosPanel accountId={account.id} />
        </Tabs.Content>
      </Tabs.Root>

      <EvidenceDrawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        provenance={activeProvenance}
        bundle={bundle}
        bundleLoading={bundleLoading}
        claimLabel={selectedClaimLabel}
        accountId={account.id}
        accountName={account.name}
        onBundleRefresh={() => {
          if (bundle?.subjectKind === "node") {
            void api.getEvidenceBundle(account.id, { nodeId: bundle.subjectId }).then(setBundle);
          } else if (bundle?.subjectKind === "edge") {
            void api.getEvidenceBundle(account.id, { edgeId: bundle.subjectId }).then(setBundle);
          } else if (selectedProvId) {
            void api.getEvidenceBundle(account.id, { provenanceId: selectedProvId }).then(setBundle);
          }
        }}
      />
    </div>
  );
}
