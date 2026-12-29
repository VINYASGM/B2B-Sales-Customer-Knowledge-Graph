"use client";

import React, { useEffect, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Flag,
  Layers,
  ShieldCheck,
  X,
} from "lucide-react";
import type { EvidenceInspectorBundle, ProvenanceRecord } from "@/types/domain";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { useAppStore } from "@/components/AppStoreProvider";

interface EvidenceDrawerProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  provenance: ProvenanceRecord | null;
  bundle?: EvidenceInspectorBundle | null;
  bundleLoading?: boolean;
  claimLabel?: string;
  accountId: string;
  accountName: string;
  onBundleRefresh?: () => void;
}

export function EvidenceDrawer({
  open,
  onOpenChange,
  provenance,
  bundle = null,
  bundleLoading = false,
  claimLabel,
  accountId,
  accountName,
  onBundleRefresh,
}: EvidenceDrawerProps) {
  const { api, principal, addFlag } = useAppStore();
  const [flagNote, setFlagNote] = useState("");
  const [flaggedSuccess, setFlaggedSuccess] = useState(false);
  const [reviewBusy, setReviewBusy] = useState(false);
  const [reviewStatus, setReviewStatus] = useState<string | null>(null);
  const [reviewError, setReviewError] = useState<string | null>(null);

  const activeProv = provenance ?? bundle?.sources[0] ?? null;
  const actorName = principal?.userId ?? "current-user";
  const canResolveConflicts = Boolean(
    principal?.roles?.some((r) => ["steward", "admin"].includes(r.toLowerCase()))
  );

  // Reset confirmation/error banners whenever the inspected item changes
  useEffect(() => {
    setFlaggedSuccess(false);
    setFlagNote("");
    setReviewStatus(null);
    setReviewError(null);
  }, [bundle?.subjectId, activeProv?.id, open]);

  const handleFlagSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!flagNote.trim() || !activeProv) return;
    addFlag({
      accountId,
      accountName,
      claimLabel: claimLabel ?? bundle?.subjectLabel ?? activeProv.sourceLabel,
      note: flagNote.trim(),
      reportedBy: actorName,
    });
    setFlagNote("");
    setFlaggedSuccess(true);
  };

  const handleReviewAction = async (
    action: "verified" | "conflict_resolved",
    winningSource?: string
  ) => {
    if (!activeProv || !accountId) return;
    setReviewBusy(true);
    setReviewError(null);
    setReviewStatus(null);
    try {
      await api.reviewEvidence(accountId, activeProv.id, {
        action,
        winningSource,
        note:
          action === "verified"
            ? `Verified by ${actorName}`
            : `Winner selected: ${winningSource}`,
      });
      setReviewStatus(
        action === "verified"
          ? "Saved as verified fact."
          : `Conflict resolved in favor of ${winningSource}.`
      );
      onBundleRefresh?.();
    } catch (err) {
      setReviewError(
        err instanceof Error ? err.message : "Could not save evidence review."
      );
    } finally {
      setReviewBusy(false);
    }
  };

  const conflicts =
    bundle?.conflicts && bundle.conflicts.length > 0
      ? bundle.conflicts
      : activeProv?.conflictWith
        ? [activeProv]
        : [];

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (!next) {
          setFlaggedSuccess(false);
          setReviewStatus(null);
          setReviewError(null);
        }
        onOpenChange(next);
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-[var(--color-overlay-scrim)]" />
        <Dialog.Content className="fixed z-50 inset-y-3 right-3 w-[calc(100%-1.5rem)] sm:w-[468px] glass-card flex flex-col overflow-hidden" style={{ boxShadow: "var(--shadow-popover)" }}>
          <div className="p-5 border-b border-[var(--color-border-subtle)] flex items-start justify-between gap-3">
            <div className="min-w-0">
              <Dialog.Title className="text-[16px] font-semibold">
                Source & Proof
              </Dialog.Title>
              <p className="text-[13px] text-[var(--color-text-secondary)] mt-0.5 truncate">
                {claimLabel ?? bundle?.subjectLabel ?? accountName}
              </p>
              {bundle && (
                <span className="mt-1.5 inline-block text-[13.5px] font-mono px-2 py-0.5 rounded-md bg-[var(--color-surface-elevated)] text-[var(--color-text-muted)] border border-[var(--color-border-subtle)]">
                  {bundle.subjectKind} · {bundle.subjectId}
                </span>
              )}
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close source details"
                className="w-8 h-8 rounded-lg btn-secondary inline-flex items-center justify-center shrink-0"
              >
                <X className="w-4 h-4" strokeWidth={1.5} />
              </button>
            </Dialog.Close>
          </div>

          {bundleLoading ? (
            <div className="p-6 text-sm text-[var(--color-text-secondary)]">
              Loading direct proof and source history…
            </div>
          ) : activeProv ? (
            <div className="flex-1 overflow-y-auto p-5 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <EpistemicBadge kind={activeProv.epistemic} />
                <span className="text-[13.5px] font-mono tabular-nums text-[var(--color-text-secondary)]">
                  Match strength {(activeProv.confidence * 100).toFixed(0)}%
                </span>
              </div>

              {/* Verify Action */}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={reviewBusy}
                  onClick={() => void handleReviewAction("verified")}
                  className="min-h-[38px] px-4 rounded-full bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] border border-[var(--color-status-observed)] inline-flex items-center gap-1.5 text-[13.5px] font-medium hover:opacity-90 disabled:opacity-50"
                >
                  <ShieldCheck className="w-4 h-4" strokeWidth={1.5} />
                  <span>Verify fact</span>
                </button>
                <span className="text-[13px] text-[var(--color-text-secondary)]">
                  Actor: <span className="font-mono">{actorName}</span>
                </span>
              </div>

              {reviewStatus && (
                <div
                  role="status"
                  className="p-3 rounded-2xl bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-[13.5px] font-medium flex items-center gap-2"
                >
                  <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                  <span>{reviewStatus}</span>
                </div>
              )}

              {reviewError && (
                <div
                  role="alert"
                  className="p-3 rounded-2xl bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] text-[13.5px] font-medium"
                >
                  {reviewError}
                </div>
              )}

              {/* Direct Quote */}
              <section aria-labelledby="raw-excerpt-heading">
                <h3
                  id="raw-excerpt-heading"
                  className="text-[13.5px] font-medium text-[var(--color-text-secondary)]"
                >
                  Direct proof for this item
                </h3>
                <blockquote className="mt-2 p-3.5 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-sm leading-relaxed">
                  {activeProv.excerpt}
                </blockquote>
                {bundle?.directClaims && bundle.directClaims.length > 0 && (
                  <ul className="mt-2 space-y-1.5">
                    {bundle.directClaims.map((dc) => (
                      <li
                        key={dc.id}
                        className="p-2.5 rounded-xl bg-[var(--color-surface-subtle)] border border-[var(--color-border-subtle)] text-[13.5px]"
                      >
                        <span className="font-medium">{dc.label}:</span> {dc.value}
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              {/* Inherited Claims (strictly separated!) */}
              {bundle?.inheritedClaims && bundle.inheritedClaims.length > 0 && (
                <section
                  aria-labelledby="inherited-heading"
                  className="p-3.5 rounded-2xl bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] space-y-2"
                >
                  <div className="flex items-center gap-1.5 text-[13.5px] font-medium text-[var(--color-text-secondary)]">
                    <Layers className="w-3.5 h-3.5" strokeWidth={1.5} />
                    <span id="inherited-heading">
                      Inherited from parent {bundle.inheritedFromLabel ? `(${bundle.inheritedFromLabel})` : ""}
                    </span>
                  </div>
                  <ul className="space-y-1.5">
                    {bundle.inheritedClaims.map((ic) => (
                      <li
                        key={ic.id}
                        className="p-2.5 rounded-xl bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)] text-[13.5px]"
                      >
                        <span className="font-medium">{ic.label}:</span> {ic.value}
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {/* Source Conflicts */}
              {conflicts.length > 0 &&
                conflicts.map((cf) =>
                  cf.conflictWith ? (
                    <section
                      key={cf.id}
                      aria-labelledby="conflict-heading"
                      className="p-3.5 rounded-2xl border border-[var(--color-status-warning)] bg-[var(--color-status-warning-bg)] space-y-2.5"
                    >
                      <div className="flex items-center gap-2 text-[13.5px] font-medium text-[var(--color-status-warning)]">
                        <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                        <span id="conflict-heading">Sources do not match</span>
                      </div>
                      <div className="grid grid-cols-1 gap-2 text-[13.5px]">
                        <div className="p-2.5 rounded-xl bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)] space-y-1.5">
                          <div className="font-medium">{cf.sourceLabel}</div>
                          <div className="text-[var(--color-text-secondary)]">{cf.excerpt}</div>
                          {canResolveConflicts && (
                            <button
                              type="button"
                              disabled={reviewBusy}
                              onClick={() => void handleReviewAction("conflict_resolved", cf.sourceLabel)}
                              className="min-h-[30px] px-3 glass-pill text-[13px] font-medium"
                            >
                              Pick winner: {cf.sourceLabel}
                            </button>
                          )}
                        </div>
                        <div className="p-2.5 rounded-xl bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)] space-y-1.5">
                          <div className="font-medium">
                            {cf.conflictWith.sourceLabel}: {cf.conflictWith.value}
                          </div>
                          <div className="text-[var(--color-text-secondary)]">
                            {cf.conflictWith.excerpt}
                          </div>
                          {canResolveConflicts && (
                            <button
                              type="button"
                              disabled={reviewBusy}
                              onClick={() =>
                                void handleReviewAction(
                                  "conflict_resolved",
                                  cf.conflictWith?.sourceLabel
                                )
                              }
                              className="min-h-[30px] px-3 glass-pill text-[13px] font-medium"
                            >
                              Pick winner: {cf.conflictWith.sourceLabel}
                            </button>
                          )}
                        </div>
                      </div>
                      {!canResolveConflicts && (
                        <p className="text-[13px] text-[var(--color-text-secondary)]">
                          Only a steward or admin can pick the winning source.
                        </p>
                      )}
                    </section>
                  ) : null
                )}

              {/* Source Details & Dates */}
              <section aria-labelledby="prov-metadata-heading">
                <h3
                  id="prov-metadata-heading"
                  className="text-[13.5px] font-medium text-[var(--color-text-secondary)]"
                >
                  Source details & dates
                </h3>
                <dl className="mt-2 divide-y divide-[var(--color-border-subtle)] border border-[var(--color-border-subtle)] rounded-2xl bg-[var(--color-surface-subtle)] text-[13.5px] overflow-hidden">
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">From app</dt>
                    <dd className="font-medium text-right">{activeProv.connector}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Record</dt>
                    <dd className="font-mono text-right break-all">{activeProv.sourceLabel}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">SHA-256 check</dt>
                    <dd className="font-mono text-right">{activeProv.sha256Prefix}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">True dates</dt>
                    <dd className="font-mono text-right">
                      {activeProv.validFrom} → {activeProv.validUntil ?? "Now"}
                    </dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Saved on</dt>
                    <dd className="font-mono text-right">{activeProv.ingestedAt}</dd>
                  </div>
                </dl>
              </section>

              {/* Full Source Document Preview */}
              {bundle?.sourceDocument && (
                <details className="rounded-2xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-subtle)] overflow-hidden">
                  <summary className="px-3.5 py-2.5 cursor-pointer text-[13.5px] font-medium flex items-center gap-2">
                    <FileText className="w-3.5 h-3.5" strokeWidth={1.5} />
                    <span>Preview source document: {bundle.sourceDocument.title}</span>
                  </summary>
                  <div className="p-3.5 border-t border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)] space-y-2">
                    <div className="text-[13.5px] font-mono text-[var(--color-text-muted)] break-all">
                      hash={bundle.sourceDocument.payloadHash.slice(0, 16)}… · system={bundle.sourceDocument.sourceSystem}
                    </div>
                    <pre className="text-[13.5px] whitespace-pre-wrap font-mono leading-relaxed text-[var(--color-text-primary)]">
                      {bundle.sourceDocument.bodyText}
                    </pre>
                  </div>
                </details>
              )}

              {/* Review History Log */}
              {bundle?.reviews && bundle.reviews.length > 0 && (
                <section aria-labelledby="reviews-history-heading" className="space-y-2">
                  <h3
                    id="reviews-history-heading"
                    className="text-[13.5px] font-medium text-[var(--color-text-secondary)]"
                  >
                    Review history
                  </h3>
                  <ul className="space-y-1.5 text-[13.5px]">
                    {bundle.reviews.map((rv) => (
                      <li
                        key={rv.reviewId}
                        className="p-2.5 rounded-xl bg-[var(--color-surface-subtle)] border border-[var(--color-border-subtle)] flex flex-col gap-0.5"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium font-mono">{rv.action}</span>
                          <span className="text-[13.5px] font-mono text-[var(--color-text-muted)]">
                            {rv.createdAt.slice(0, 16)}
                          </span>
                        </div>
                        <span className="text-[var(--color-text-secondary)]">
                          By {rv.actorId}
                          {rv.winningSource ? ` · Winner: ${rv.winningSource}` : ""}
                          {rv.note ? ` · ${rv.note}` : ""}
                        </span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {/* Flag to RevOps */}
              <section
                aria-labelledby="flag-heading"
                className="pt-3 border-t border-[var(--color-border-subtle)]"
              >
                <h3 id="flag-heading" className="text-sm font-medium flex items-center gap-1.5">
                  <Flag className="w-4 h-4" strokeWidth={1.5} />
                  <span>Report a wrong detail</span>
                </h3>
                <p className="text-[13.5px] text-[var(--color-text-secondary)] mt-1">
                  See an old contact or wrong total? Send a note to the data team.
                </p>

                {flaggedSuccess ? (
                  <div
                    role="status"
                    className="mt-3 p-3 rounded-2xl bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-[13.5px] font-medium flex items-center gap-2"
                  >
                    <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                    <span>Sent to Fix data list for review.</span>
                  </div>
                ) : (
                  <form onSubmit={handleFlagSubmit} className="mt-3 space-y-2.5">
                    <div>
                      <label htmlFor="flag-note-input" className="block text-[13.5px] font-medium mb-1">
                        What looks wrong?
                      </label>
                      <textarea
                        id="flag-note-input"
                        rows={3}
                        required
                        value={flagNote}
                        onChange={(e) => setFlagNote(e.target.value)}
                        placeholder="Example: Tally says Net-60. Please update CRM."
                        className="w-full glass-input p-3 text-sm"
                      />
                    </div>
                    <button
                      type="submit"
                      className="min-h-[44px] w-full px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
                    >
                      Send note
                    </button>
                  </form>
                )}
              </section>
            </div>
          ) : (
            <div className="p-6 text-sm text-[var(--color-text-secondary)]">
              Click any fact, link, or event to see its source.
            </div>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
