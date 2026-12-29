"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ChevronDown, ChevronRight, ExternalLink, RefreshCw, UserPlus } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";

export default function FindLeadsPage() {
  const { api } = useAppStore();
  const [industry, setIndustry] = useState("");
  const [pinPrefix, setPinPrefix] = useState("");
  const [minSimilarity, setMinSimilarity] = useState("0.15");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const leadsQuery = useQuery({
    queryKey: ["public-leads", industry, pinPrefix, minSimilarity],
    queryFn: ({ signal }) =>
      api.discoverPublicLeads(
        {
          topK: 20,
          industry: industry.trim() || undefined,
          pinPrefix: pinPrefix.trim() || undefined,
          minSimilarity: Number(minSimilarity) || 0.15,
        },
        signal
      ),
  });

  const leads = leadsQuery.data?.leads ?? [];

  return (
    <div className="space-y-5">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Find new leads</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            Public-record companies that have never ordered from you yet, ranked by similarity to your top customers using HSN imports, tenders, and hiring signals.
          </p>
        </div>
        {leadsQuery.data && (
          <div className="px-3.5 py-2 rounded-lg bg-[var(--color-surface-raised)] border border-[var(--color-border-frosted)] text-[13px] tabular-nums text-[var(--color-text-secondary)] shrink-0">
            Showing <strong className="text-[var(--color-text-primary)]">{leads.length}</strong> of{" "}
            {leadsQuery.data.totalProspectsEvaluated} checked ·{" "}
            {leadsQuery.data.excludedExistingOrOrdered} existing excluded
          </div>
        )}
      </header>

      <section aria-label="Filter leads" className="glass-card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
        <label className="space-y-1 text-[13.5px]">
          <span className="font-medium text-[var(--color-text-secondary)]">Industry</span>
          <input
            type="text"
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="e.g. Robotics, EV, Aerospace"
            className="w-full min-h-[40px] px-3 glass-input text-sm"
          />
        </label>
        <label className="space-y-1 text-[13.5px]">
          <span className="font-medium text-[var(--color-text-secondary)]">PIN prefix</span>
          <input
            type="text"
            value={pinPrefix}
            onChange={(e) => setPinPrefix(e.target.value)}
            placeholder="e.g. 560 or 411026"
            className="w-full min-h-[40px] px-3 glass-input text-sm font-mono"
          />
        </label>
        <label className="space-y-1 text-[13.5px]">
          <span className="font-medium text-[var(--color-text-secondary)]">Minimum match</span>
          <select
            value={minSimilarity}
            onChange={(e) => setMinSimilarity(e.target.value)}
            className="w-full min-h-[40px] px-3 glass-input text-sm"
          >
            <option value="0.15">15%+ similarity</option>
            <option value="0.35">35%+ similarity</option>
            <option value="0.55">55%+ similarity</option>
            <option value="0.75">75%+ similarity</option>
          </select>
        </label>
      </section>

      {leadsQuery.isLoading ? (
        <div className="glass-card p-8 text-center text-sm text-[var(--color-text-secondary)]">
          Matching public prospects against your top customers…
        </div>
      ) : leadsQuery.isError ? (
        <div role="alert" className="glass-card p-5 border border-[var(--color-status-danger)]/40 bg-[var(--color-status-danger-bg)] text-sm text-[var(--color-status-danger)] flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.6} />
            <span>Could not load new leads.</span>
          </span>
          <button
            type="button"
            onClick={() => void leadsQuery.refetch()}
            className="min-h-[36px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-xs"
          >
            <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.5} />
            <span>Retry</span>
          </button>
        </div>
      ) : leads.length === 0 ? (
        <div className="glass-card p-10 text-center space-y-2">
          <UserPlus className="w-6 h-6 mx-auto text-[var(--color-text-secondary)]" strokeWidth={1.5} />
          <p className="text-[15px] font-semibold">No never-ordered leads match these filters.</p>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Clear the industry or PIN filter to see all public lookalike prospects.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {leads.map((lead) => {
            const expanded = expandedId === lead.prospectId;
            return (
              <article key={lead.prospectId} className="glass-card overflow-hidden">
                <div className="p-5 flex flex-col lg:flex-row lg:items-start justify-between gap-4">
                  <div className="space-y-2 min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] border border-[var(--color-status-observed)]/25 text-xs font-mono font-medium">
                        Order count: {lead.orderCount}
                      </span>
                      <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs font-mono font-semibold tabular-nums">
                        {(lead.similarityScore * 100).toFixed(0)}% match
                      </span>
                      <EpistemicBadge kind={lead.epistemic} />
                    </div>
                    <div>
                      <h2 className="text-[17px] font-semibold text-[var(--color-text-primary)]">
                        {lead.companyName}
                      </h2>
                      <p className="text-[13.5px] text-[var(--color-text-secondary)] mt-0.5">
                        {lead.industry} · {lead.city}, {lead.district}, {lead.state} · PIN{" "}
                        <span className="font-mono">{lead.pinCode}</span>
                      </p>
                    </div>
                    {lead.matchedCustomerAnchors.length > 0 && (
                      <p className="text-[13px] text-[var(--color-text-secondary)]">
                        <span className="font-medium text-[var(--color-text-primary)]">Looks like:</span>{" "}
                        {lead.matchedCustomerAnchors.join(", ")}
                      </p>
                    )}
                    <div className="flex flex-wrap gap-1.5">
                      {lead.hsnCodes.map((h) => (
                        <span
                          key={h}
                          className="text-xs font-mono px-2 py-0.5 rounded bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]"
                        >
                          HSN {h}
                        </span>
                      ))}
                      {lead.productCategories.map((c) => (
                        <span
                          key={c}
                          className="text-xs px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]"
                        >
                          {c}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col sm:flex-row lg:flex-col items-stretch sm:items-center lg:items-end gap-2 shrink-0">
                    <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                      Last seen: {lead.lastSeenAt}
                    </div>
                    <button
                      type="button"
                      onClick={() => setExpandedId(expanded ? null : lead.prospectId)}
                      aria-expanded={expanded}
                      className="min-h-[38px] px-3.5 btn-secondary inline-flex items-center justify-center gap-1.5 text-[13px]"
                    >
                      {expanded ? (
                        <ChevronDown className="w-4 h-4" strokeWidth={1.6} />
                      ) : (
                        <ChevronRight className="w-4 h-4" strokeWidth={1.6} />
                      )}
                      <span>Evidence ({lead.evidenceReasons.length})</span>
                    </button>
                  </div>
                </div>

                {expanded && (
                  <div className="px-5 py-4 bg-[var(--color-surface-recessed)] border-t border-[var(--color-border-subtle)] space-y-2.5">
                    <div className="text-[12.5px] font-medium text-[var(--color-text-secondary)] flex flex-wrap items-center gap-2">
                      <span>Public company signals only — zero personal profiles scraped.</span>
                      {lead.gstin && <span className="font-mono">GSTIN {lead.gstin}</span>}
                    </div>
                    <ul className="divide-y divide-[var(--color-border-subtle)] rounded-lg border border-[var(--color-border-subtle)] bg-[var(--color-surface-raised)]">
                      {lead.evidenceReasons.map((ev) => (
                        <li key={ev.signalId} className="px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[13px]">
                          <div className="min-w-0">
                            <div className="font-medium text-[var(--color-text-primary)]">{ev.title}</div>
                            <div className="text-xs font-mono text-[var(--color-text-secondary)] mt-0.5">
                              {ev.signalKind} · Source: {ev.sourceLabel} · Seen: {ev.lastSeenAt}
                            </div>
                          </div>
                          <span className="shrink-0 inline-flex items-center gap-1 text-xs font-mono px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                            <ExternalLink className="w-3 h-3" strokeWidth={1.5} />
                            <span>{(ev.confidence * 100).toFixed(0)}% conf</span>
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
