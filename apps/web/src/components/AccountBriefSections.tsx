"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Building2, Globe, Package, ShoppingCart, Sparkles, Tag } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";

const UNCERTAINTY_BADGES: Record<string, string> = {
  high_confidence: "bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]",
  moderate_confidence: "bg-[var(--color-surface-subtle)] text-[var(--color-text-primary)]",
  uncertain_single_weak: "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]",
  disputed: "bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]",
  degraded_stale: "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]",
  unknown: "bg-[var(--color-surface-subtle)] text-[var(--color-text-secondary)] border border-[var(--color-border-strong)]",
};

function formatUncertaintyLabel(label: string): string {
  return label === "unknown" ? "Unknown" : label.replaceAll("_", " ");
}

export function AccountBriefSections({
  accountId,
  asOf,
  systemAsOf,
  onOpenEvidence,
}: {
  accountId: string;
  asOf?: string | null;
  systemAsOf?: string | null;
  onOpenEvidence: (provId: string, label: string) => void;
}) {
  const { api } = useAppStore();

  const briefQuery = useQuery({
    queryKey: ["account-brief", accountId, asOf ?? "", systemAsOf ?? ""],
    queryFn: ({ signal }) => api.getAccountBrief(accountId, { asOf, systemAsOf }, signal),
  });

  if (briefQuery.isLoading) {
    return (
      <div className="glass-card p-5 text-sm text-[var(--color-text-secondary)]">
        Loading unified account brief…
      </div>
    );
  }
  if (briefQuery.isError || !briefQuery.data) {
    return null;
  }

  const brief = briefQuery.data;
  const who = brief.whoAndWhere;
  const purchases = brief.purchaseHistory;
  const browse = brief.browsingActivity;
  const projects = brief.publicProjects ?? [];
  const pitch = brief.whatToPitch;
  const customRecords = brief.customRecords ?? [];
  const degraded = brief.degradedSources ?? [];

  return (
    <div className="space-y-4">
      {degraded.length > 0 && (
        <div
          role="status"
          className="p-3.5 rounded-lg bg-[var(--color-status-warning-bg)] border border-[var(--color-status-warning)]/35 text-[var(--color-status-warning)] text-[13px] flex items-start gap-2"
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" strokeWidth={1.6} />
          <span>
            Degraded sources ({degraded.join(", ")}) — confidence lowered automatically while cached facts stay readable.
          </span>
        </div>
      )}

      {/* 1. Who & Where */}
      {who && (
        <section aria-labelledby="brief-who-heading" className="glass-card p-5 space-y-3">
          <h2 id="brief-who-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
            <Building2 className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Who &amp; Where</span>
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-[13.5px]">
            <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-1">
              <div className="text-xs text-[var(--color-text-secondary)]">Hierarchy &amp; Tax IDs</div>
              <div className="font-medium text-[var(--color-text-primary)]">{who.commercialGroup}</div>
              <div className="font-mono text-xs text-[var(--color-text-secondary)]">
                PAN {who.pan} · GSTIN {who.gstin}
              </div>
              {who.emailDomains.length > 0 && (
                <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                  Domains: {who.emailDomains.join(", ")}
                </div>
              )}
              {who.phones.length > 0 && (
                <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                  Phones: {who.phones.join(", ")}
                </div>
              )}
            </div>
            <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-1.5">
              <div className="text-xs text-[var(--color-text-secondary)]">Addresses &amp; PINs</div>
              {who.addresses.length === 0 ? (
                <div className="text-xs text-[var(--color-text-secondary)]">{who.region}</div>
              ) : (
                who.addresses.map((addr, idx) => (
                  <div key={`${addr.pinCode}-${idx}`} className="text-xs leading-relaxed">
                    <span className="font-medium capitalize text-[var(--color-text-primary)]">{addr.addressKind}:</span>{" "}
                    {addr.street}, {addr.city}, {addr.district}, {addr.state}{" "}
                    <span className="font-mono">({addr.pinCode})</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>
      )}

      {/* 2. Purchase History */}
      {purchases && (
        <section aria-labelledby="brief-purchases-heading" className="glass-card p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="brief-purchases-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
              <Package className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
              <span>Purchase History</span>
            </h2>
            <span className="text-xs font-mono text-[var(--color-text-secondary)] tabular-nums">
              {purchases.totalOrders} orders · INR {(purchases.totalValueInr / 100000).toFixed(2)}L
              {purchases.lastOrderDate ? ` · Last: ${purchases.lastOrderDate}` : ""}
            </span>
          </div>
          {purchases.totalOrders === 0 ? (
            <p className="text-xs text-[var(--color-text-secondary)]">No itemized orders ingested yet.</p>
          ) : (
            <div className="space-y-2">
              <div className="flex flex-wrap gap-1.5">
                {purchases.topHsnCodes.map((h) => (
                  <span key={h} className="text-xs font-mono px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                    HSN {h}
                  </span>
                ))}
                {purchases.topCategories.map((c) => (
                  <span key={c} className="text-xs px-2 py-0.5 rounded bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
                    {c}
                  </span>
                ))}
              </div>
              <ul className="divide-y divide-[var(--color-border-subtle)] rounded-lg border border-[var(--color-border-subtle)]">
                {purchases.recentOrders.slice(0, 4).map((ord) => (
                  <li key={ord.id} className="px-3.5 py-2.5 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-1.5">
                    <div className="min-w-0">
                      <span className="font-mono font-semibold text-[var(--color-text-primary)]">{ord.orderId}</span>{" "}
                      <span className="text-[var(--color-text-secondary)]">({ord.orderDate}) · {ord.lineItems.length} item(s)</span>
                      <div className="text-[var(--color-text-secondary)] truncate">
                        {ord.lineItems.map((li) => `${li.quantity}× ${li.sku}`).join(", ")} · Ship PIN {ord.shippingAddress.pinCode}
                      </div>
                    </div>
                    <span className="font-mono tabular-nums font-medium shrink-0">
                      INR {(ord.totalValueInr / 100000).toFixed(2)}L
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}

      {/* 3. Current Browsing Activity */}
      {browse && (
        <section aria-labelledby="brief-browse-heading" className="glass-card p-5 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="brief-browse-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
              <ShoppingCart className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
              <span>Current Browsing Activity</span>
            </h2>
            <EpistemicBadge kind="OBSERVED_FACT" />
          </div>
          <div className="text-xs font-mono text-[var(--color-text-secondary)]">
            {browse.sessionCount} active session(s) · {Math.round(browse.totalTimeOnSiteSec / 60)} min total
            {browse.lastObservedAt ? ` · Last observed: ${browse.lastObservedAt.slice(0, 10)}` : ""}
            {browse.erasedSessionCount > 0 ? ` · ${browse.erasedSessionCount} erased (DPDP)` : ""}
          </div>
          {browse.recentSearches.length > 0 && (
            <div className="text-xs text-[var(--color-text-secondary)]">
              <span className="font-medium text-[var(--color-text-primary)]">Searches:</span>{" "}
              {browse.recentSearches.slice(0, 4).join(" · ")}
            </div>
          )}
          {browse.abandonedCarts.length > 0 && (
            <div className="p-2.5 rounded-lg bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] text-xs">
              Abandoned cart intent:{" "}
              {browse.abandonedCarts
                .slice(0, 3)
                .map((c) => `${c.quantity}× ${c.sku}`)
                .join(", ")}
            </div>
          )}
        </section>
      )}

      {/* 4. Publicly Evidenced Projects */}
      {projects.length > 0 && (
        <section aria-labelledby="brief-projects-heading" className="glass-card p-5 space-y-3">
          <h2 id="brief-projects-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
            <Globe className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Publicly Evidenced Projects</span>
          </h2>
          <ul className="divide-y divide-[var(--color-border-subtle)] rounded-lg border border-[var(--color-border-subtle)]">
            {projects.map((proj) => {
              const corr = proj.corroboration;
              const badgeCls =
                UNCERTAINTY_BADGES[corr?.uncertaintyLabel ?? "moderate_confidence"] ??
                UNCERTAINTY_BADGES.moderate_confidence;
              return (
                <li key={proj.id} className="px-4 py-3 text-xs space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-[13.5px] text-[var(--color-text-primary)]">{proj.title}</span>
                    {corr && (
                      <span className={`px-2 py-0.5 rounded font-mono ${badgeCls}`}>
                        {(corr.corroboratedConfidence * 100).toFixed(0)}% · {formatUncertaintyLabel(corr.uncertaintyLabel)}
                      </span>
                    )}
                  </div>
                  <p className="text-[var(--color-text-secondary)]">{proj.summary}</p>
                  {corr?.explanation && (
                    <p className="text-[var(--color-text-primary)]/85 bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] rounded px-2.5 py-1.5 leading-relaxed">
                      Why: {corr.explanation}
                    </p>
                  )}
                  <div className="font-mono text-[var(--color-text-secondary)] flex flex-wrap gap-x-2 gap-y-0.5">
                    <span>Source: {proj.sourceLabel}</span>
                    <span>·</span>
                    <span>Last seen: {proj.lastSeenAt}</span>
                    {corr && <span>· {corr.independentSourceCount} independent source(s)</span>}
                  </div>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      {/* 5. What to Pitch */}
      {pitch && (
        <section aria-labelledby="brief-pitch-heading" className="glass-card p-5 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="brief-pitch-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
              <span>What to Pitch</span>
            </h2>
            <div className="flex flex-wrap items-center gap-1.5">
              {(pitch.status === "unknown" || pitch.uncertaintyLabel === "unknown") && (
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${UNCERTAINTY_BADGES.unknown}`}>
                  Unknown
                </span>
              )}
              <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs font-medium">
                Stage: {pitch.buyingStage === "unknown" ? "Unknown" : pitch.buyingStage}
              </span>
            </div>
          </div>
          <p className="text-xs text-[var(--color-text-secondary)]">{pitch.projectActivity}</p>
          {pitch.stageExplanation && (
            <p className="text-xs text-[var(--color-text-primary)]/85 bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] rounded px-2.5 py-1.5 leading-relaxed">
              Why: {pitch.stageExplanation}
            </p>
          )}
          {pitch.suppressedByFire ? (
            <div className="p-3 rounded-lg bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] text-xs font-medium">
              Sales pitch paused while active urgent support ticket is open. Resolve the escalation first.
            </div>
          ) : pitch.likelyNextNeeds.length === 0 ? (
            <p className="text-xs text-[var(--color-text-secondary)]">
              {pitch.status === "unknown"
                ? "Insufficient evidence to recommend a pitch yet."
                : "No strong cross-sell recommendations yet."}
            </p>
          ) : (
            <ul className="space-y-2">
              {pitch.likelyNextNeeds.map((need) => (
                <li
                  key={need.productCategory}
                  className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                >
                  <div className="space-y-0.5">
                    <div className="font-semibold text-[13px] text-[var(--color-text-primary)]">{need.productCategory}</div>
                    <div className="text-[var(--color-text-secondary)]">{need.explanation ?? need.rationale}</div>
                    <div className="font-mono text-[var(--color-text-secondary)]">
                      {(need.confidence * 100).toFixed(0)}% conf · {need.evidencePillars.join(" + ")}
                    </div>
                  </div>
                  {need.evidenceIds[0] && (
                    <button
                      type="button"
                      onClick={() => onOpenEvidence(need.evidenceIds[0], need.productCategory)}
                      className="min-h-[32px] px-3 btn-secondary text-xs shrink-0"
                    >
                      Evidence
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {/* 6. Custom Records (Extensible Schema Types) */}
      {customRecords.length > 0 && (
        <section aria-labelledby="brief-custom-heading" className="glass-card p-5 space-y-2.5">
          <h2 id="brief-custom-heading" className="text-[15.5px] font-semibold flex items-center gap-2">
            <Tag className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Custom Records</span>
          </h2>
          <ul className="divide-y divide-[var(--color-border-subtle)] rounded-lg border border-[var(--color-border-subtle)]">
            {customRecords.map((ce) => (
              <li key={ce.entityId} className="px-4 py-2.5 text-xs space-y-0.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-[var(--color-text-primary)]">{ce.label}</span>
                  <span className="font-mono px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                    {ce.typeKey}
                  </span>
                </div>
                <div className="font-mono text-[var(--color-text-secondary)]">
                  {Object.entries(ce.attributes)
                    .map(([k, v]) => `${k}: ${String(v)}`)
                    .join(" · ")}
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
