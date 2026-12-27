"use client";

import React, { use, useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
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
import { AccountTimeline } from "@/components/AccountTimeline";

export default function AccountBriefPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();
  const { accounts, approvedDraftIds, approveDraft } = useAppStore();

  const account = accounts.find((a) => a.id === id);
  const activeTab = searchParams.get("tab") ?? "brief";

  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedProvId, setSelectedProvId] = useState<string | null>(null);
  const [selectedClaimLabel, setSelectedClaimLabel] = useState<string | undefined>(undefined);
  const [fireAcknowledged, setFireAcknowledged] = useState(false);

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
        <h1>Account Not Found</h1>
        <p className="text-sm text-[var(--color-text-secondary)]">
          The requested account ID could not be located in the current workspace.
        </p>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
        >
          <ArrowLeft className="w-4 h-4" strokeWidth={1.5} />
          <span>Back to Accounts</span>
        </Link>
      </div>
    );
  }

  const openEvidence = (provId: string, label: string) => {
    setSelectedProvId(provId);
    setSelectedClaimLabel(label);
    setDrawerOpen(true);
  };

  const setTab = (tab: string) => {
    const next = new URLSearchParams(searchParams.toString());
    next.set("tab", tab);
    router.replace(`/accounts/${account.id}?${next.toString()}`, { scroll: false });
  };

  const isDraftApproved = approvedDraftIds.includes(account.id);
  const outreachBlocked = account.activeFire.hasFire && !fireAcknowledged;
  const activeProvenance = selectedProvId ? account.provenance[selectedProvId] ?? null : null;

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <nav aria-label="Breadcrumb" className="text-xs text-white/80 flex flex-wrap items-center gap-1.5">
        <Link href="/" className="hover:text-white hover:underline inline-flex items-center gap-1">
          <ArrowLeft className="w-3.5 h-3.5" strokeWidth={1.5} />
          <span>Accounts</span>
        </Link>
        <span>/</span>
        <span>{account.hierarchy.commercialGroup}</span>
        <span>/</span>
        <span className="text-white font-medium">{account.name}</span>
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
                FY26 ARR: INR {account.arrInrLakhs.toFixed(1)}L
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
              onClick={() => openEvidence(account.claims[0]?.provenanceId ?? "", "Account Flag")}
              className="min-h-[44px] px-4 glass-pill inline-flex items-center gap-1.5 text-sm font-medium hover:bg-[var(--color-surface-raised)]"
            >
              <Flag className="w-4 h-4" strokeWidth={1.5} />
              <span>Flag Issue</span>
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
                  Active Operational Fire ({account.activeFire.ticketId} · {account.activeFire.severity})
                </div>
                <p className="text-xs mt-0.5">{account.activeFire.summary}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setFireAcknowledged((v) => !v)}
              className="min-h-[40px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0 hover:opacity-90"
            >
              {fireAcknowledged ? "Outreach Unblocked (Ack)" : "Acknowledge Fire"}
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
                  Under Resolution Review — Unverified Rollup (v{account.contestedCluster.resolutionVersion})
                </div>
                <p className="text-xs mt-0.5">{account.contestedCluster.reason}</p>
              </div>
            </div>
            <Link
              href="/stewardship"
              className="min-h-[40px] px-4 inline-flex items-center justify-center rounded-full glass-pill text-[var(--color-text-primary)] text-xs font-medium shrink-0 hover:bg-[var(--color-surface-raised)]"
            >
              Review in Stewardship
            </Link>
          </div>
        )}
      </header>

      {/* Layer 2: Structured Tabs */}
      <Tabs.Root value={activeTab} onValueChange={setTab} className="space-y-4">
        <Tabs.List
          aria-label="Account brief views"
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
            { id: "brief", label: "Brief & Contacts" },
            { id: "graph", label: "Hierarchy & Table" },
            { id: "timeline", label: "Bi-Temporal Timeline" },
          ].map((tab) => (
            <Tabs.Trigger
              key={tab.id}
              ref={(el) => {
                tabRefs.current[tab.id] = el;
              }}
              value={tab.id}
              className="relative z-10 min-h-[38px] px-4 rounded-full text-sm font-medium data-[state=active]:text-[var(--color-text-on-action)] text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-white/25 dark:hover:bg-white/10 whitespace-nowrap transition-colors duration-150"
            >
              {tab.label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        <Tabs.Content value="brief" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <section className="lg:col-span-2 space-y-3" aria-labelledby="claims-heading">
              <h2 id="claims-heading">Verified Account Intelligence</h2>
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
                        {claim.staleOver90d && (
                          <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                            <Clock className="w-3 h-3" strokeWidth={1.5} />
                            <span>&gt;90d Stale</span>
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-medium">{claim.value}</p>
                      <p className="text-xs font-mono text-[var(--color-text-secondary)]">
                        Last verified: {claim.lastVerifiedAt}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => openEvidence(claim.provenanceId, claim.label)}
                      className="min-h-[40px] px-4 glass-pill inline-flex items-center gap-1.5 text-xs font-medium shrink-0 hover:bg-[var(--color-surface-raised)]"
                    >
                      <FileSearch className="w-3.5 h-3.5" strokeWidth={1.5} />
                      <span>Evidence</span>
                    </button>
                  </div>
                ))}
              </div>
            </section>

            <div className="space-y-5">
              <section
                aria-labelledby="coverage-heading"
                className="glass-card p-5 space-y-3"
              >
                <h2 id="coverage-heading" className="text-sm font-medium">
                  Source Check Coverage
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
                          ? "Verified"
                          : chk.state === "CHECKED_NONE_FOUND"
                          ? "Checked — None Found"
                          : "Not Checked"}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>

              <section
                aria-labelledby="draft-heading"
                className="glass-card p-5 space-y-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <h2 id="draft-heading" className="text-sm font-medium">
                    Draft Outreach (Requires Approval)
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
                    <span>Approved by {account.owner} for manual send.</span>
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
                      {outreachBlocked
                        ? "Blocked by Active Fire"
                        : "Approve Outreach Draft"}
                    </span>
                  </button>
                )}
              </section>
            </div>
          </div>

          <section aria-labelledby="committee-heading" className="space-y-3">
            <h2 id="committee-heading">Buying Committee & DPDP Contact Status</h2>
            <div className="glass-card overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-xs">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-medium">Contact</th>
                    <th scope="col" className="px-4 py-3 font-medium">Role</th>
                    <th scope="col" className="px-4 py-3 font-medium">Email</th>
                    <th scope="col" className="px-4 py-3 font-medium">Freshness & DPDP Gate</th>
                    <th scope="col" className="px-4 py-3 font-medium text-right">Evidence</th>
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
                              <span>Suppressed ({stk.suppressionReason})</span>
                            </span>
                          ) : (
                            <span className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]">
                              {stk.consentTag}
                            </span>
                          )}
                          {stk.staleOver90d && (
                            <span className="text-xs px-2.5 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                              &gt;90d Stale
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => openEvidence(stk.provenanceId, stk.name)}
                          className="min-h-[34px] px-3 glass-pill text-xs font-medium hover:bg-[var(--color-surface-raised)]"
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </Tabs.Content>

        <Tabs.Content value="graph">
          <ScopedGraphExplorer
            nodesData={account.graphNodes}
            edgesData={account.graphEdges}
            onInspectProvenance={openEvidence}
          />
        </Tabs.Content>

        <Tabs.Content value="timeline">
          <AccountTimeline
            events={account.timeline}
            onInspectProvenance={openEvidence}
          />
        </Tabs.Content>
      </Tabs.Root>

      <EvidenceDrawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        provenance={activeProvenance}
        claimLabel={selectedClaimLabel}
        accountId={account.id}
        accountName={account.name}
      />
    </div>
  );
}
