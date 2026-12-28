"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Play, ShieldCheck } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { WriteBackTarget } from "@/types/domain";

export function WriteBackPlansPanel() {
  const { api, accounts } = useAppStore();
  const queryClient = useQueryClient();
  const [accountId, setAccountId] = useState(accounts[0]?.id ?? "");
  const [targetSystem, setTargetSystem] = useState<WriteBackTarget>("hubspot");
  const [field, setField] = useState("city");
  const [before, setBefore] = useState("Pune");
  const [after, setAfter] = useState("Pune");
  const [error, setError] = useState<string | null>(null);

  const plansQuery = useQuery({
    queryKey: ["writeback-plans"],
    queryFn: ({ signal }) => api.listWriteBackPlans(signal),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["writeback-plans"] });

  const previewMutation = useMutation({
    mutationFn: () =>
      api.previewWriteBack({
        accountId: accountId || accounts[0]?.id || "",
        targetSystem,
        diffs: [{ field, before, after }],
      }),
    onSuccess: () => {
      setError(null);
      void refresh();
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Could not check update."),
  });

  const approveMutation = useMutation({
    mutationFn: ({ planId, sha }: { planId: string; sha: string }) =>
      api.approveWriteBack(planId, sha),
    onSuccess: () => {
      setError(null);
      void refresh();
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Could not approve."),
  });

  const executeMutation = useMutation({
    mutationFn: (planId: string) => api.executeWriteBack(planId, "replay"),
    onSuccess: () => {
      setError(null);
      void refresh();
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Could not send update."),
  });

  return (
    <section aria-labelledby="writeback-heading" className="space-y-3">
      <h2 id="writeback-heading">Review updates before sending to CRM / ERP</h2>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          previewMutation.mutate();
        }}
        className="glass-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end text-xs"
      >
        <div className="space-y-1">
          <label htmlFor="wb-account" className="text-[var(--color-text-secondary)]">Account</label>
          <select
            id="wb-account"
            value={accountId || accounts[0]?.id || ""}
            onChange={(e) => setAccountId(e.target.value)}
            className="w-full min-h-[42px] px-3 glass-input"
          >
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>{a.name}</option>
            ))}
          </select>
        </div>
        <div className="space-y-1">
          <label htmlFor="wb-target" className="text-[var(--color-text-secondary)]">App</label>
          <select
            id="wb-target"
            value={targetSystem}
            onChange={(e) => setTargetSystem(e.target.value as WriteBackTarget)}
            className="w-full min-h-[42px] px-3 glass-input"
          >
            <option value="hubspot">HubSpot</option>
            <option value="zoho_crm">Zoho CRM</option>
            <option value="salesforce">Salesforce</option>
            <option value="tally_prime">Tally Prime</option>
            <option value="zendesk">Zendesk</option>
          </select>
        </div>
        <div className="space-y-1">
          <label htmlFor="wb-field" className="text-[var(--color-text-secondary)]">Field</label>
          <input id="wb-field" value={field} onChange={(e) => setField(e.target.value)} className="w-full min-h-[42px] px-3 glass-input" />
        </div>
        <div className="space-y-1">
          <label htmlFor="wb-before" className="text-[var(--color-text-secondary)]">Old value</label>
          <input id="wb-before" value={before} onChange={(e) => setBefore(e.target.value)} className="w-full min-h-[42px] px-3 glass-input" />
        </div>
        <div className="space-y-1">
          <label htmlFor="wb-after" className="text-[var(--color-text-secondary)]">New value</label>
          <input id="wb-after" value={after} onChange={(e) => setAfter(e.target.value)} className="w-full min-h-[42px] px-3 glass-input" />
        </div>
        <button
          type="submit"
          disabled={previewMutation.isPending || accounts.length === 0}
          className="min-h-[42px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] font-medium"
        >
          Check change
        </button>
      </form>

      {error && (
        <p role="alert" className="text-xs text-[var(--color-status-danger)]">{error}</p>
      )}

      <div className="glass-card divide-y divide-[var(--color-border-subtle)] text-xs">
        {(plansQuery.data ?? []).map((p) => (
          <div key={p.planId} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono font-medium">{p.planId}</span>
                <span className="glass-pill px-2.5 py-0.5">{p.targetSystem}</span>
                <span className="glass-pill px-2.5 py-0.5 font-mono">
                  {p.status === "previewed"
                    ? "Ready to approve"
                    : p.status === "approved"
                    ? "Approved"
                    : p.status === "executed"
                    ? "Sent"
                    : p.status === "blocked"
                    ? "Blocked"
                    : p.status}
                </span>
                <span className="font-mono text-[var(--color-text-secondary)]">
                  code {p.planSha256.slice(0, 10)}
                </span>
              </div>
              {p.blockedReasons.length > 0 && (
                <div className="inline-flex items-center gap-1.5 text-[var(--color-status-danger)]">
                  <AlertTriangle className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>{p.blockedReasons.join(" ")}</span>
                </div>
              )}
              {p.status === "executed" && (
                <div className="inline-flex items-center gap-1.5 text-[var(--color-status-observed)]">
                  <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Sent ({p.executionMode}) · {p.remoteId}</span>
                </div>
              )}
            </div>
            <div className="flex flex-wrap gap-2 shrink-0">
              {p.status === "previewed" && (
                <button
                  type="button"
                  onClick={() => approveMutation.mutate({ planId: p.planId, sha: p.planSha256 })}
                  className="min-h-[40px] px-4 glass-pill inline-flex items-center gap-1.5 font-medium"
                >
                  <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Approve</span>
                </button>
              )}
              {p.status === "approved" && (
                <button
                  type="button"
                  onClick={() => executeMutation.mutate(p.planId)}
                  className="min-h-[40px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] inline-flex items-center gap-1.5 font-medium"
                >
                  <Play className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Send update</span>
                </button>
              )}
            </div>
          </div>
        ))}
        {(plansQuery.data?.length ?? 0) === 0 && (
          <div className="p-4 text-[var(--color-text-secondary)]">
            No updates planned yet. Check a change first before sending it.
          </div>
        )}
      </div>
    </section>
  );
}
