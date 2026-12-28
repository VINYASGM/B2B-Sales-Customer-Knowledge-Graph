"use client";

import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { AlertTriangle, CheckCircle2, Flag, X } from "lucide-react";
import type { ProvenanceRecord } from "@/types/domain";
import { EpistemicBadge } from "@/components/EpistemicBadge";
import { useAppStore } from "@/components/AppStoreProvider";

interface EvidenceDrawerProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  provenance: ProvenanceRecord | null;
  claimLabel?: string;
  accountId: string;
  accountName: string;
}

export function EvidenceDrawer({
  open,
  onOpenChange,
  provenance,
  claimLabel,
  accountId,
  accountName,
}: EvidenceDrawerProps) {
  const { addFlag } = useAppStore();
  const [flagNote, setFlagNote] = useState("");
  const [flaggedSuccess, setFlaggedSuccess] = useState(false);

  const handleFlagSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!flagNote.trim() || !provenance) return;
    addFlag({
      accountId,
      accountName,
      claimLabel: claimLabel ?? provenance.sourceLabel,
      note: flagNote.trim(),
      reportedBy: "Rohan Deshmukh",
    });
    setFlagNote("");
    setFlaggedSuccess(true);
  };

  return (
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (!next) setFlaggedSuccess(false);
        onOpenChange(next);
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-[#0B0A16]/70 backdrop-blur-xs" />
        <Dialog.Content className="fixed z-50 inset-y-3 right-3 w-[calc(100%-1.5rem)] sm:w-[440px] glass-card flex flex-col overflow-hidden">
          <div className="p-5 border-b border-[var(--color-border-subtle)] flex items-start justify-between gap-3">
            <div className="min-w-0">
              <Dialog.Title className="text-base font-medium">
                Evidence & Provenance Inspector
              </Dialog.Title>
              {claimLabel && (
                <p className="text-xs text-[var(--color-text-secondary)] mt-0.5 truncate">
                  {claimLabel}
                </p>
              )}
            </div>
            <Dialog.Close asChild>
              <button
                type="button"
                aria-label="Close evidence inspector"
                className="w-9 h-9 rounded-full glass-pill inline-flex items-center justify-center hover:bg-[var(--color-surface-raised)] shrink-0"
              >
                <X className="w-4 h-4" strokeWidth={1.5} />
              </button>
            </Dialog.Close>
          </div>

          {provenance ? (
            <div className="flex-1 overflow-y-auto p-5 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <EpistemicBadge kind={provenance.epistemic} />
                <span className="text-xs font-mono tabular-nums text-[var(--color-text-secondary)]">
                  Confidence {(provenance.confidence * 100).toFixed(0)}%
                </span>
              </div>

              <section aria-labelledby="raw-excerpt-heading">
                <h3
                  id="raw-excerpt-heading"
                  className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-secondary)]"
                >
                  Primary Source Excerpt
                </h3>
                <blockquote className="mt-2 p-3.5 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-sm leading-relaxed">
                  {provenance.excerpt}
                </blockquote>
              </section>

              {provenance.conflictWith && (
                <section
                  aria-labelledby="conflict-heading"
                  className="p-3.5 rounded-2xl border border-[var(--color-status-warning)] bg-[var(--color-status-warning-bg)]"
                >
                  <div className="flex items-center gap-2 text-xs font-medium text-[var(--color-status-warning)]">
                    <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                    <span id="conflict-heading">Side-by-Side Source Conflict</span>
                  </div>
                  <div className="mt-2 grid grid-cols-1 gap-2 text-xs">
                    <div className="p-2.5 rounded-xl bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)]">
                      <div className="font-medium">{provenance.sourceLabel}</div>
                      <div className="text-[var(--color-text-secondary)] mt-0.5">
                        {provenance.excerpt}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-xl bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)]">
                      <div className="font-medium">
                        {provenance.conflictWith.sourceLabel}: {provenance.conflictWith.value}
                      </div>
                      <div className="text-[var(--color-text-secondary)] mt-0.5">
                        {provenance.conflictWith.excerpt}
                      </div>
                    </div>
                  </div>
                </section>
              )}

              <section aria-labelledby="prov-metadata-heading">
                <h3
                  id="prov-metadata-heading"
                  className="text-xs font-medium uppercase tracking-wide text-[var(--color-text-secondary)]"
                >
                  W3C PROV-O & Bi-Temporal Audit
                </h3>
                <dl className="mt-2 divide-y divide-[var(--color-border-subtle)] border border-[var(--color-border-subtle)] rounded-2xl bg-[var(--color-surface-subtle)] text-xs overflow-hidden">
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Connector</dt>
                    <dd className="font-medium text-right">{provenance.connector}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Source</dt>
                    <dd className="font-mono text-right break-all">{provenance.sourceLabel}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Content Hash</dt>
                    <dd className="font-mono text-right">{provenance.sha256Prefix}</dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Valid Time</dt>
                    <dd className="font-mono text-right">
                      {provenance.validFrom} → {provenance.validUntil ?? "Present"}
                    </dd>
                  </div>
                  <div className="px-3.5 py-2.5 flex justify-between gap-2">
                    <dt className="text-[var(--color-text-secondary)]">Ingested At</dt>
                    <dd className="font-mono text-right">{provenance.ingestedAt}</dd>
                  </div>
                </dl>
              </section>

              <section
                aria-labelledby="flag-heading"
                className="pt-3 border-t border-[var(--color-border-subtle)]"
              >
                <h3 id="flag-heading" className="text-sm font-medium flex items-center gap-1.5">
                  <Flag className="w-4 h-4" strokeWidth={1.5} />
                  <span>Flag-and-Log Micro-Stewardship</span>
                </h3>
                <p className="text-xs text-[var(--color-text-secondary)] mt-1">
                  Spot an outdated contact or wrong rollup? Log it directly to RevOps without leaving this brief.
                </p>

                {flaggedSuccess ? (
                  <div
                    role="status"
                    className="mt-3 p-3 rounded-2xl bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] text-xs font-medium flex items-center gap-2"
                  >
                    <CheckCircle2 className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                    <span>Logged to Stewardship Queue for Meera.</span>
                  </div>
                ) : (
                  <form onSubmit={handleFlagSubmit} className="mt-3 space-y-2.5">
                    <div>
                      <label htmlFor="flag-note-input" className="block text-xs font-medium mb-1">
                        What looks wrong or needs verification?
                      </label>
                      <textarea
                        id="flag-note-input"
                        rows={3}
                        required
                        value={flagNote}
                        onChange={(e) => setFlagNote(e.target.value)}
                        placeholder="e.g., Tally shows Net-60; please update CRM payment terms…"
                        className="w-full glass-input p-3 text-sm"
                      />
                    </div>
                    <button
                      type="submit"
                      className="min-h-[44px] w-full px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
                    >
                      Log Issue to RevOps
                    </button>
                  </form>
                )}
              </section>
            </div>
          ) : (
            <div className="p-6 text-sm text-[var(--color-text-secondary)]">
              Select any cited fact or timeline event to inspect its raw evidence.
            </div>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
