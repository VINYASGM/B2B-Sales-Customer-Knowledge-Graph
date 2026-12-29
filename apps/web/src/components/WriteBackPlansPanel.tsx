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
    <section aria-labelledby="writeback-heading" className="glass-card overflow-hidden">
      <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex items-center justify-between gap-2">
        <h2 id="writeback-heading" className="text-[16px] font-semibold">
          Review updates before sending to CRM / ERP
        </h2>
        <span className="text-xs text-[var(--color-text-secondary)] tabular-nums">
          {(plansQuery.data ?? []).length} plans
        </span>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          previewMutation.mutate();
        }}
        className="p-5 bg-[var(--color-surface-recessed)]/50 border-b border-[var(--color-border-subtle)] space-y-4 text-[14px]"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
          <div className="space-y-1">
            <label htmlFor="wb-account" className="block font-medium text-[var(--color-text-secondary)]">Account</label>
            <select
              id="wb-account"
              value={accountId || accounts[0]?.id || ""}
              onChange={(e) => setAccountId(e.target.value)}
              className="w-full min-h-[40px] px-3 glass-input text-sm"
            >
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="wb-target" className="block font-medium text-[var(--color-text-secondary)]">App</label>
            <select
              id="wb-target"
              value={targetSystem}
              onChange={(e) => setTargetSystem(e.target.value as WriteBackTarget)}
              className="w-full min-h-[40px] px-3 glass-input text-sm"
            >
              <option value="hubspot">HubSpot</option>
              <option value="zoho_crm">Zoho CRM</option>
              <option value="salesforce">Salesforce</option>
              <option value="tally_prime">Tally Prime</option>
              <option value="zendesk">Zendesk</option>
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="wb-field" className="block font-medium text-[var(--color-text-secondary)]">Field</label>
            <input id="wb-field" value={field} onChange={(e) => setField(e.target.value)} className="w-full min-h-[40px] px-3 glass-input text-sm" />
          </div>
          <div className="space-y-1">
            <label htmlFor="wb-before" className="block font-medium text-[var(--color-text-secondary)]">Old value</label>
            <input id="wb-before" value={before} onChange={(e) => setBefore(e.target.value)} className="w-full min-h-[40px] px-3 glass-input text-sm" />
          </div>
          <div className="space-y-1">
            <label htmlFor="wb-after" className="block font-medium text-[var(--color-text-secondary)]">New value</label>
            <input id="wb-after" value={after} onChange={(e) => setAfter(e.target.value)} className="w-full min-h-[40px] px-3 glass-input text-sm" />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={previewMutation.isPending || accounts.length === 0}
              className="w-full min-h-[40px] px-4 btn-primary text-sm"
            >
              Check change
            </button>
          </div>
        </div>
        {error && (
          <p role="alert" className="text-[13px] text-[var(--color-status-danger)]">{error}</p>
        )}
      </form>

      <div className="divide-y divide-[var(--color-border-subtle)] text-[14px]">
        {(plansQuery.data ?? []).map((p) => (
          <div key={p.planId} className="px-5 py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono font-medium">{p.planId}</span>
                <span className="px-2 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs">{p.targetSystem}</span>
                <span className="px-2 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs font-mono">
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
                <span className="font-mono text-xs text-[var(--color-text-secondary)]">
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
                  className="min-h-[36px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-[13px]"
                >
                  <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Approve</span>
                </button>
              )}
              {p.status === "approved" && (
                <button
                  type="button"
                  onClick={() => executeMutation.mutate(p.planId)}
                  className="min-h-[36px] px-3.5 btn-primary inline-flex items-center gap-1.5 text-[13px]"
                >
                  <Play className="w-3.5 h-3.5" strokeWidth={1.5} />
                  <span>Send update</span>
                </button>
              )}
            </div>
          </div>
        ))}
        {(plansQuery.data?.length ?? 0) === 0 && (
          <div className="px-5 py-5 text-sm text-[var(--color-text-secondary)]">
            No updates planned yet. Check a change first before sending it.
          </div>
        )}
      </div>
    </section>
  );
}
