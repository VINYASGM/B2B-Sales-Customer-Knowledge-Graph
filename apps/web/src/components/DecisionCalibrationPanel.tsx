"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { DecisionOutcome } from "@/types/domain";

export function DecisionCalibrationPanel() {
  const { api, accounts } = useAppStore();
  const queryClient = useQueryClient();
  const [accountId, setAccountId] = useState(accounts[0]?.id ?? "");
  const [outcome, setOutcome] = useState<DecisionOutcome>("meeting_booked");
  const [signalBucket, setSignalBucket] = useState("Expansion");
  const [error, setError] = useState<string | null>(null);

  const calQuery = useQuery({
    queryKey: ["signal-calibration"],
    queryFn: ({ signal }) => api.getSignalCalibration(signal),
  });

  const recMutation = useMutation({
    mutationFn: () =>
      api.recordDecisionLog({
        accountId: accountId || accounts[0]?.id || "",
        outcome,
        signalBucket,
      }),
    onSuccess: () => {
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["signal-calibration"] });
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Could not save result."),
  });

  return (
    <section aria-labelledby="calibration-heading" className="glass-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="calibration-heading" className="text-sm font-medium inline-flex items-center gap-2">
          <BarChart3 className="w-4 h-4" strokeWidth={1.5} />
          <span>Track alert results</span>
        </h2>
        <span className="text-xs font-mono text-[var(--color-text-secondary)]">
          {calQuery.data?.totalDecisions ?? 0} saved
        </span>
      </div>
      {calQuery.data?.disclosure && (
        <p className="text-xs text-[var(--color-text-secondary)]">{calQuery.data.disclosure}</p>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          recMutation.mutate();
        }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end text-xs"
      >
        <div className="space-y-1">
          <label htmlFor="dec-account" className="text-[var(--color-text-secondary)]">Account</label>
          <select
            id="dec-account"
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
          <label htmlFor="dec-bucket" className="text-[var(--color-text-secondary)]">Alert type</label>
          <select
            id="dec-bucket"
            value={signalBucket}
            onChange={(e) => setSignalBucket(e.target.value)}
            className="w-full min-h-[42px] px-3 glass-input"
          >
            <option value="Hardware Design-In">Parts & design</option>
            <option value="Expansion">Growth</option>
            <option value="Renewal Risk">Risk of leaving</option>
            <option value="Statutory">Legal / Tax</option>
          </select>
        </div>
        <div className="space-y-1">
          <label htmlFor="dec-outcome" className="text-[var(--color-text-secondary)]">What happened</label>
          <select
            id="dec-outcome"
            value={outcome}
            onChange={(e) => setOutcome(e.target.value as DecisionOutcome)}
            className="w-full min-h-[42px] px-3 glass-input"
          >
            <option value="brief_viewed">Opened account</option>
            <option value="signal_accepted">Used alert</option>
            <option value="meeting_booked">Booked meeting</option>
            <option value="pipeline_created">Started deal</option>
            <option value="closed_won">Won deal</option>
            <option value="closed_lost">Lost deal</option>
          </select>
        </div>
        <button
          type="submit"
          disabled={recMutation.isPending || accounts.length === 0}
          className="min-h-[42px] px-4 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] font-medium"
        >
          Save result
        </button>
      </form>

      {error && <p role="alert" className="text-xs text-[var(--color-status-danger)]">{error}</p>}

      {(calQuery.data?.buckets.length ?? 0) > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead className="border-b border-[var(--color-border-subtle)] text-[var(--color-text-secondary)]">
              <tr>
                <th scope="col" className="py-2 px-3">Alert type</th>
                <th scope="col" className="py-2 px-3">Saved</th>
                <th scope="col" className="py-2 px-3">Good rate</th>
                <th scope="col" className="py-2 px-3">Score boost</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border-subtle)]">
              {calQuery.data?.buckets.map((b) => (
                <tr key={b.signalBucket}>
                  <td className="py-2 px-3 font-medium">{b.signalBucket}</td>
                  <td className="py-2 px-3 font-mono tabular-nums">{b.totalLogged}</td>
                  <td className="py-2 px-3 font-mono tabular-nums">{Math.round(b.positiveRate * 100)}%</td>
                  <td className="py-2 px-3 font-mono tabular-nums">{b.suggestedWeight.toFixed(2)}×</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
