"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertOctagon,
  Camera,
  Cpu,
  MessageSquarePlus,
  Sparkles,
  Users,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { EpistemicBadge } from "@/components/EpistemicBadge";

export function DesignInAndCoachPanel({ accountId }: { accountId: string }) {
  const { api } = useAppStore();
  const [bomText, setBomText] = useState("JETSON-AGX-XAVIER x 5");
  const [bomError, setBomError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const hwQuery = useQuery({
    queryKey: ["hardware-design-in", accountId],
    queryFn: ({ signal }) => api.getHardwareDesignIn(accountId, signal),
  });
  const coachQuery = useQuery({
    queryKey: ["readiness-coach", accountId],
    queryFn: ({ signal }) => api.getReadinessCoach(accountId, signal),
  });

  const bomMutation = useMutation({
    mutationFn: (parts: Array<{ partNumber: string; quantity: number }>) =>
      api.checkHardwareBom(accountId, parts),
    onSuccess: (data) => {
      queryClient.setQueryData(["hardware-design-in", accountId], data);
      setBomError(null);
    },
    onError: (err) => setBomError(err instanceof Error ? err.message : "Could not check parts."),
  });

  const runBomCheck = (e: React.FormEvent) => {
    e.preventDefault();
    const parts: Array<{ partNumber: string; quantity: number }> = [];
    for (const line of bomText.split(/[\n,]+/)) {
      const m = line.trim().match(/^([A-Za-z0-9-]+)(?:\s*[x×:]\s*(\d+))?$/);
      if (m) {
        parts.push({ partNumber: m[1].toUpperCase(), quantity: Number(m[2] ?? 1) || 1 });
      }
    }
    if (parts.length === 0) {
      setBomError("Type parts like JETSON-AGX-XAVIER x 5.");
      return;
    }
    bomMutation.mutate(parts);
  };

  const hw = hwQuery.data;
  const coach = coachQuery.data;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
      <section aria-labelledby="hw-pack-heading" className="glass-card p-5 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 id="hw-pack-heading" className="text-sm font-medium inline-flex items-center gap-2">
            <Cpu className="w-4 h-4" strokeWidth={1.5} />
            <span>Parts & project stage</span>
          </h2>
          {hw && <EpistemicBadge kind={hw.epistemic} />}
        </div>

        {hwQuery.isLoading ? (
          <p className="text-xs text-[var(--color-text-secondary)]" role="status">
            Loading project stage…
          </p>
        ) : hwQuery.isError ? (
          <p className="text-xs text-[var(--color-status-danger)]" role="alert">
            Could not load project stage.
          </p>
        ) : hw ? (
          <div className="space-y-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="glass-pill px-2.5 py-0.5 font-mono">
                Stage: {hw.currentStage}
              </span>
              {hw.nextStage && (
                <span className="glass-pill px-2.5 py-0.5 font-mono text-[var(--color-text-secondary)]">
                  Next: {hw.nextStage}
                </span>
              )}
              {hw.upsellPausedByFire && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] font-medium">
                  <AlertOctagon className="w-3 h-3" strokeWidth={1.5} />
                  <span>Paused — urgent issue open</span>
                </span>
              )}
            </div>
            <p className="text-[var(--color-text-secondary)]">{hw.recommendedAction}</p>

            <form onSubmit={runBomCheck} className="space-y-2 pt-2 border-t border-[var(--color-border-subtle)]">
              <label htmlFor="bom-check-input" className="block font-medium">
                Check parts for old or ending items
              </label>
              <div className="flex gap-2">
                <input
                  id="bom-check-input"
                  type="text"
                  value={bomText}
                  onChange={(e) => setBomText(e.target.value)}
                  className="flex-1 min-h-[42px] px-3 glass-input text-xs font-mono"
                  placeholder="JETSON-AGX-XAVIER x 5, STM32F407VG x 20"
                />
                <button
                  type="submit"
                  disabled={bomMutation.isPending}
                  className="min-h-[42px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0"
                >
                  {bomMutation.isPending ? "Checking…" : "Check parts"}
                </button>
              </div>
              {bomError && (
                <p role="alert" className="text-[var(--color-status-danger)]">
                  {bomError}
                </p>
              )}
            </form>

            {hw.obsolescenceAlerts.length > 0 && (
              <ul className="divide-y divide-[var(--color-border-subtle)] rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
                {hw.obsolescenceAlerts.map((al) => (
                  <li key={al.partNumber} className="p-3 space-y-1">
                    <div className="flex items-center justify-between gap-2 font-mono">
                      <span className="font-medium">{al.partNumber} × {al.quantity}</span>
                      <span className="px-2 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                        {al.lifecycleStatus}
                      </span>
                    </div>
                    <div className="text-[var(--color-text-secondary)]">
                      Use <span className="font-mono">{al.replacementPart}</span> instead · Last buy {al.lastTimeBuyDate}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
      </section>

      <section aria-labelledby="coach-heading" className="glass-card p-5 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 id="coach-heading" className="text-sm font-medium inline-flex items-center gap-2">
            <Sparkles className="w-4 h-4" strokeWidth={1.5} />
            <span>Call prep tips</span>
          </h2>
          <EpistemicBadge kind="AI_INFERENCE" />
        </div>

        {coachQuery.isLoading ? (
          <p className="text-xs text-[var(--color-text-secondary)]" role="status">
            Loading call tips…
          </p>
        ) : coachQuery.isError ? (
          <p className="text-xs text-[var(--color-status-danger)]" role="alert">
            Could not load call tips.
          </p>
        ) : coach ? (
          <div className="space-y-3 text-xs">
            <p className="text-[var(--color-text-secondary)]">{coach.disclosure}</p>
            {coach.status === "insufficient_evidence" ? (
              <div className="p-3 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] text-[var(--color-text-secondary)]">
                Not enough data yet. No urgent issues, conflicts, old contacts, or support tickets found.
              </div>
            ) : (
              <ul className="space-y-2.5">
                {coach.objections.map((obj, idx) => (
                  <li
                    key={`${obj.topic}-${idx}`}
                    className="p-3.5 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-[var(--color-text-primary)]">{obj.topic}</span>
                      <span className="font-mono uppercase text-[11px] text-[var(--color-text-secondary)]">
                        {obj.severity}
                      </span>
                    </div>
                    <div className="text-[var(--color-text-secondary)]">Why: {obj.evidenceBasis}</div>
                    <div>Try saying: {obj.suggestedResponse}</div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
      </section>
    </div>
  );
}

export function CollabAndIntrosPanel({ accountId }: { accountId: string }) {
  const { api } = useAppStore();
  const queryClient = useQueryClient();
  const [noteBody, setNoteBody] = useState("");
  const [snapSummary, setSnapSummary] = useState("");
  const [feedbackError, setFeedbackError] = useState<string | null>(null);

  const notesQuery = useQuery({
    queryKey: ["account-notes", accountId],
    queryFn: ({ signal }) => api.listAccountNotes(accountId, signal),
  });
  const snapsQuery = useQuery({
    queryKey: ["account-snapshots", accountId],
    queryFn: ({ signal }) => api.listBriefSnapshots(accountId, signal),
  });
  const introsQuery = useQuery({
    queryKey: ["warm-intros", accountId],
    queryFn: ({ signal }) => api.getWarmIntros(accountId, signal),
  });

  const noteMutation = useMutation({
    mutationFn: (body: string) => api.createAccountNote(accountId, body),
    onSuccess: () => {
      setNoteBody("");
      setFeedbackError(null);
      void queryClient.invalidateQueries({ queryKey: ["account-notes", accountId] });
    },
    onError: (err) => setFeedbackError(err instanceof Error ? err.message : "Could not save note."),
  });

  const snapMutation = useMutation({
    mutationFn: (summary: string) => api.createBriefSnapshot(accountId, { summary, ttlHours: 168 }),
    onSuccess: () => {
      setSnapSummary("");
      setFeedbackError(null);
      void queryClient.invalidateQueries({ queryKey: ["account-snapshots", accountId] });
    },
    onError: (err) => setFeedbackError(err instanceof Error ? err.message : "Could not save summary."),
  });

  return (
    <div className="space-y-5">
      {feedbackError && (
        <div role="alert" className="glass-card p-3 text-xs text-[var(--color-status-danger)]">
          {feedbackError}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <section aria-labelledby="collab-notes-heading" className="glass-card p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h2 id="collab-notes-heading" className="text-sm font-medium inline-flex items-center gap-2">
              <MessageSquarePlus className="w-4 h-4" strokeWidth={1.5} />
              <span>Team notes</span>
            </h2>
            <span className="glass-pill px-2.5 py-0.5 text-[11px] font-mono">
              Team only
            </span>
          </div>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Kept separate from customer facts. Type @name to tag a teammate.
          </p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!noteBody.trim()) return;
              noteMutation.mutate(noteBody.trim());
            }}
            className="flex flex-col sm:flex-row gap-2"
          >
            <label htmlFor="collab-note-input" className="sr-only">
              Add a team note
            </label>
            <input
              id="collab-note-input"
              type="text"
              value={noteBody}
              onChange={(e) => setNoteBody(e.target.value)}
              placeholder="@karthik check PCB size before quoting"
              className="flex-1 min-h-[42px] px-3 glass-input text-xs"
            />
            <button
              type="submit"
              disabled={noteMutation.isPending}
              className="min-h-[42px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-xs font-medium shrink-0"
            >
              Add note
            </button>
          </form>
          <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
            {(notesQuery.data ?? []).map((n) => (
              <li key={n.noteId} className="py-2.5 space-y-1">
                <div className="font-mono text-[var(--color-text-secondary)]">
                  {n.authorId} · {n.createdAt.slice(0, 16).replace("T", " ")}
                  {n.mentions.length ? ` · tagged: ${n.mentions.map((m) => `@${m}`).join(", ")}` : ""}
                </div>
                <p>{n.body}</p>
              </li>
            ))}
            {(notesQuery.data?.length ?? 0) === 0 && (
              <li className="py-3 text-[var(--color-text-secondary)]">No team notes yet.</li>
            )}
          </ul>
        </section>

        <section aria-labelledby="collab-snaps-heading" className="glass-card p-5 space-y-3">
          <h2 id="collab-snaps-heading" className="text-sm font-medium inline-flex items-center gap-2">
            <Camera className="w-4 h-4" strokeWidth={1.5} />
            <span>Saved summaries</span>
          </h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (!snapSummary.trim()) return;
              snapMutation.mutate(snapSummary.trim());
            }}
            className="flex flex-col sm:flex-row gap-2"
          >
            <label htmlFor="snap-summary-input" className="sr-only">
              Summary title
            </label>
            <input
              id="snap-summary-input"
              type="text"
              value={snapSummary}
              onChange={(e) => setSnapSummary(e.target.value)}
              placeholder="Q1 handoff summary"
              className="flex-1 min-h-[42px] px-3 glass-input text-xs"
            />
            <button
              type="submit"
              disabled={snapMutation.isPending}
              className="min-h-[42px] px-4 glass-pill text-xs font-medium shrink-0 hover:bg-[var(--color-surface-raised)]"
            >
              Save summary
            </button>
          </form>
          <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
            {(snapsQuery.data ?? []).map((s) => (
              <li key={s.snapshotId} className="py-2.5 space-y-0.5">
                <div className="font-medium">{s.summary}</div>
                <div className="font-mono text-[var(--color-text-secondary)]">
                  v{s.resolutionVersion} · {s.claimCount} fact(s) · code {s.snapshotSha256.slice(0, 8)}
                </div>
              </li>
            ))}
            {(snapsQuery.data?.length ?? 0) === 0 && (
              <li className="py-3 text-[var(--color-text-secondary)]">No saved summaries yet.</li>
            )}
          </ul>
        </section>
      </div>

      <section aria-labelledby="warm-intros-heading" className="glass-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 id="warm-intros-heading" className="text-sm font-medium inline-flex items-center gap-2">
            <Users className="w-4 h-4" strokeWidth={1.5} />
            <span>People who can introduce you</span>
          </h2>
          {introsQuery.data && (
            <span className="text-xs font-mono text-[var(--color-text-secondary)]">
              Left out: {introsQuery.data.excludedSuppressedCount} blocked · {introsQuery.data.excludedMinorCount} student/minor
            </span>
          )}
        </div>
        <p className="text-xs text-[var(--color-text-secondary)]">
          {introsQuery.data?.complianceNote ?? "Only uses your company’s own records."}
        </p>
        {introsQuery.isLoading ? (
          <p className="text-xs text-[var(--color-text-secondary)]" role="status">
            Looking for intro paths…
          </p>
        ) : (introsQuery.data?.paths.length ?? 0) === 0 ? (
          <p className="text-xs text-[var(--color-text-secondary)]">
            No intro paths found yet.
          </p>
        ) : (
          <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
            {introsQuery.data?.paths.map((p, idx) => (
              <li key={`${p.sourceAccountId}-${p.contactName}-${idx}`} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-medium">{p.contactName}</span> · {p.relationType} ({p.hopCount} step{p.hopCount === 1 ? "" : "s"}) via{" "}
                  <Link href={`/accounts/${p.sourceAccountId}`} className="underline">
                    {p.sourceAccountName}
                  </Link>
                </div>
                {p.staleOver90d && (
                  <span className="px-2 py-0.5 rounded-full bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]">
                    Over 90 days old
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
