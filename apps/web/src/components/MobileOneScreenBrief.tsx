"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  AlertTriangle,
  FileSearch,
  HelpCircle,
  Mail,
  Maximize2,
  Phone,
  Sparkles,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { AccountRecord } from "@/types/domain";

function formatLastOrderDate(value?: string | null): string {
  if (!value) return "None";
  return value.slice(0, 10);
}

export function MobileOneScreenBrief({
  account,
  asOf,
  systemAsOf,
  onOpenEvidence,
  onOpenFullBrief,
}: {
  account: AccountRecord;
  asOf?: string | null;
  systemAsOf?: string | null;
  onOpenEvidence: (provId: string, label: string, nodeId?: string) => void;
  onOpenFullBrief: () => void;
}) {
  const { api } = useAppStore();

  const briefQuery = useQuery({
    queryKey: ["account-brief", account.id, asOf ?? "", systemAsOf ?? ""],
    queryFn: ({ signal }) => api.getAccountBrief(account.id, { asOf, systemAsOf }, signal),
  });

  const brief = briefQuery.data;
  const purchases = brief?.purchaseHistory;
  const pitch = brief?.whatToPitch;
  const primaryNeed = pitch?.likelyNextNeeds?.[0] ?? null;

  const primaryContact =
    account.stakeholders.find((s) => !s.suppressed && !s.isMinorOrB2cStudent) ?? null;

  const isUnknown =
    pitch?.status === "unknown" ||
    pitch?.uncertaintyLabel === "unknown" ||
    pitch?.buyingStage === "unknown" ||
    Boolean(brief?.insufficientEvidence);

  const focalProvId =
    primaryNeed?.evidenceIds?.[0] ??
    brief?.citedClaims?.[0]?.provenanceId ??
    account.claims[0]?.provenanceId ??
    account.graphNodes[0]?.provenanceId ??
    "";

  const statusPill = account.activeFire.hasFire
    ? {
        label: `Active fire (${account.activeFire.ticketId ?? "open"})`,
        cls: "bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] border-[var(--color-status-danger)]/35",
        icon: <AlertOctagon className="w-3.5 h-3.5 shrink-0" strokeWidth={1.7} aria-hidden="true" />,
      }
    : account.contestedCluster.isContested
      ? {
          label: `Contested v${account.contestedCluster.resolutionVersion}`,
          cls: "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] border-[var(--color-status-warning)]/35",
          icon: <AlertTriangle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.7} aria-hidden="true" />,
        }
      : isUnknown
        ? {
            label: "Unknown — thin evidence",
            cls: "bg-[var(--color-surface-subtle)] text-[var(--color-text-secondary)] border-[var(--color-border-strong)]",
            icon: <HelpCircle className="w-3.5 h-3.5 shrink-0" strokeWidth={1.7} aria-hidden="true" />,
          }
        : {
            label: pitch?.buyingStage ? `Stage: ${pitch.buyingStage}` : "Verified account",
            cls: "bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] border-[var(--color-status-observed)]/30",
            icon: null,
          };

  const orderCount = purchases?.totalOrders ?? account.orders?.length ?? 0;
  const lastOrderRaw =
    purchases?.lastOrderDate ??
    (account.orders && account.orders.length > 0
      ? [...account.orders].sort((a, b) => b.orderDate.localeCompare(a.orderDate))[0].orderDate
      : null);

  return (
    <section
      aria-label="Single-screen mobile account brief"
      className="glass-card mx-auto w-full max-w-[440px] min-h-[calc(100dvh-10rem)] max-h-[100dvh] overflow-y-auto p-4 pb-[max(1rem,env(safe-area-inset-bottom,0px))] flex flex-col justify-between gap-4"
    >
      <div className="space-y-3.5 min-w-0">
        {/* Identity + Status Pill */}
        <div className="space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-xs font-medium ${statusPill.cls}`}
            >
              {statusPill.icon}
              <span>{statusPill.label}</span>
            </span>
            <span className="text-xs font-mono text-[var(--color-text-secondary)]">
              {account.region}
            </span>
          </div>
          <h2 className="text-[19px] font-semibold leading-snug text-[var(--color-text-primary)] break-words">
            {account.name}
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)]">
            {isUnknown ? "Industry: Unknown" : account.industry} · Owner: {account.owner}
          </p>
        </div>

        {/* Key 3 Numbers */}
        <dl className="grid grid-cols-3 gap-2">
          <div className="p-2.5 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] min-w-0">
            <dt className="text-xs text-[var(--color-text-secondary)]">ARR</dt>
            <dd className="text-[14px] font-semibold font-mono tabular-nums text-[var(--color-text-primary)]">
              ₹{account.arrInrLakhs.toFixed(1)}L
            </dd>
          </div>
          <div className="p-2.5 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] min-w-0">
            <dt className="text-xs text-[var(--color-text-secondary)]">Orders</dt>
            <dd className="text-[14px] font-semibold font-mono tabular-nums text-[var(--color-text-primary)]">
              {orderCount}
            </dd>
          </div>
          <div className="p-2.5 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] min-w-0">
            <dt className="text-xs text-[var(--color-text-secondary)]">Last order</dt>
            <dd className="text-[12.5px] font-semibold font-mono tabular-nums text-[var(--color-text-primary)] break-words">
              {formatLastOrderDate(lastOrderRaw)}
            </dd>
          </div>
        </dl>

        {/* Primary Contact Tap Target (>=44px, DPDP-filtered) */}
        <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-2">
          <div className="text-xs text-[var(--color-text-secondary)]">Primary contact</div>
          {primaryContact ? (
            <div className="flex items-center justify-between gap-2">
              <div className="min-w-0">
                <div className="text-[14px] font-medium text-[var(--color-text-primary)] break-words">
                  {primaryContact.name}
                </div>
                <div className="text-xs text-[var(--color-text-secondary)] break-words">
                  {primaryContact.role}
                </div>
              </div>
              <div className="flex items-center gap-1.5 shrink-0">
                {primaryContact.phone && (
                  <a
                    href={`tel:${primaryContact.phone}`}
                    aria-label={`Call ${primaryContact.name}`}
                    className="min-h-[44px] min-w-[44px] px-2.5 btn-secondary inline-flex items-center justify-center"
                  >
                    <Phone className="w-4 h-4" strokeWidth={1.6} aria-hidden="true" />
                  </a>
                )}
                <a
                  href={`mailto:${primaryContact.email}`}
                  aria-label={`Email ${primaryContact.name}`}
                  className="min-h-[44px] min-w-[44px] px-2.5 btn-secondary inline-flex items-center justify-center"
                >
                  <Mail className="w-4 h-4" strokeWidth={1.6} aria-hidden="true" />
                </a>
              </div>
            </div>
          ) : (
            <p className="text-xs text-[var(--color-text-secondary)]">
              No eligible contact available (suppressed or not yet verified).
            </p>
          )}
        </div>

        {/* Top Signal / What to pitch */}
        <div className="p-3.5 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-1.5">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-[13.5px] font-semibold flex items-center gap-1.5 text-[var(--color-text-primary)]">
              <Sparkles className="w-3.5 h-3.5 text-[var(--color-accent-teal)]" strokeWidth={1.6} aria-hidden="true" />
              <span>What to pitch</span>
            </h3>
            <span className="text-xs font-mono text-[var(--color-text-secondary)]">
              {pitch?.suppressedByFire ? "Paused" : isUnknown ? "Unknown" : "Ready"}
            </span>
          </div>
          {briefQuery.isLoading ? (
            <p className="text-xs text-[var(--color-text-secondary)]">Loading call brief…</p>
          ) : pitch?.suppressedByFire || account.activeFire.hasFire ? (
            <p className="text-xs text-[var(--color-status-danger)] font-medium">
              Commercial pitch paused while active urgent ticket ({account.activeFire.ticketId ?? "open"}) is unresolved. Lead with support timeline.
            </p>
          ) : isUnknown ? (
            <div className="space-y-1 text-xs text-[var(--color-text-secondary)]">
              <p className="font-medium text-[var(--color-text-primary)]">
                Unknown — insufficient evidence to recommend a pitch.
              </p>
              <p>{pitch?.stageExplanation ?? pitch?.explanation ?? "No verified orders, browsing sessions, or external signals available yet."}</p>
            </div>
          ) : primaryNeed ? (
            <div className="space-y-1 text-xs">
              <div className="font-semibold text-[13.5px] text-[var(--color-text-primary)]">
                {primaryNeed.productCategory}{" "}
                <span className="font-mono text-xs text-[var(--color-text-secondary)]">
                  ({Math.round(primaryNeed.confidence * 100)}%)
                </span>
              </div>
              <p className="text-[var(--color-text-secondary)] leading-relaxed">
                {primaryNeed.explanation ?? primaryNeed.rationale}
              </p>
            </div>
          ) : (
            <p className="text-xs text-[var(--color-text-secondary)] leading-relaxed">
              {pitch?.stageExplanation ?? pitch?.projectActivity ?? "No strong cross-sell signal yet."}
            </p>
          )}
        </div>
      </div>

      {/* Bottom Primary Actions (>=44px touch targets) */}
      <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[var(--color-border-subtle)]">
        <button
          type="button"
          onClick={() => onOpenEvidence(focalProvId, `${account.name} — Proof`)}
          className="min-h-[44px] px-3 btn-primary inline-flex items-center justify-center gap-1.5 text-[13px]"
        >
          <FileSearch className="w-4 h-4 shrink-0" strokeWidth={1.6} aria-hidden="true" />
          <span>See proof</span>
        </button>
        <button
          type="button"
          onClick={onOpenFullBrief}
          className="min-h-[44px] px-3 btn-secondary inline-flex items-center justify-center gap-1.5 text-[13px]"
        >
          <Maximize2 className="w-4 h-4 shrink-0" strokeWidth={1.6} aria-hidden="true" />
          <span>Full brief</span>
        </button>
      </div>
    </section>
  );
}
