"use client";

import React, { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { SlidersHorizontal } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { TerritorySimulationResponse } from "@/types/domain";

export function TerritorySimulatorPanel() {
  const { api, accounts } = useAppStore();
  const [accountId, setAccountId] = useState(accounts[0]?.id ?? "");
  const [newOwner, setNewOwner] = useState("Ananya");
  const [ceiling, setCeiling] = useState(2);
  const [quota, setQuota] = useState(50);
  const [result, setResult] = useState<TerritorySimulationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const simMutation = useMutation({
    mutationFn: () =>
      api.simulateTerritory({
        reassignments: accountId && newOwner.trim() ? { [accountId]: newOwner.trim() } : {},
        repAccountCeiling: Math.max(1, ceiling),
        repQuotaInrLakhs: quota > 0 ? quota : null,
      }),
    onSuccess: (data) => {
      setResult(data);
      setError(null);
    },
    onError: (err) => setError(err instanceof Error ? err.message : "Test did not work."),
  });

  return (
    <section aria-labelledby="sim-heading" className="glass-card overflow-hidden">
      <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex items-center justify-between gap-2">
        <h2 id="sim-heading" className="text-[15px] font-semibold inline-flex items-center gap-2">
          <SlidersHorizontal className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
          <span>Test region changes</span>
        </h2>
        <span className="px-2.5 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs text-[var(--color-text-secondary)]">
          Safe test · Nothing saved
        </span>
      </div>

      <div className="p-5 space-y-4">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            simMutation.mutate();
          }}
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5 items-end text-[14px]"
        >
          <div className="space-y-1">
            <label htmlFor="sim-account" className="block font-medium text-[var(--color-text-secondary)]">Move account</label>
            <select
              id="sim-account"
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
            <label htmlFor="sim-owner" className="block font-medium text-[var(--color-text-secondary)]">To person</label>
            <input id="sim-owner" value={newOwner} onChange={(e) => setNewOwner(e.target.value)} className="w-full min-h-[40px] px-3 glass-input text-sm" />
          </div>
          <div className="space-y-1">
            <label htmlFor="sim-ceiling" className="block font-medium text-[var(--color-text-secondary)]">Max accounts each</label>
            <input
              id="sim-ceiling"
              type="number"
              min={1}
              value={ceiling}
              onChange={(e) => setCeiling(Number(e.target.value))}
              className="w-full min-h-[40px] px-3 glass-input text-sm font-mono"
            />
          </div>
          <div className="space-y-1">
            <label htmlFor="sim-quota" className="block font-medium text-[var(--color-text-secondary)]">Sales goal (INR L)</label>
            <input
              id="sim-quota"
              type="number"
              min={0}
              value={quota}
              onChange={(e) => setQuota(Number(e.target.value))}
              className="w-full min-h-[40px] px-3 glass-input text-sm font-mono"
            />
          </div>
          <button
            type="submit"
            disabled={simMutation.isPending}
            className="min-h-[40px] px-4 btn-primary text-sm"
          >
            {simMutation.isPending ? "Testing…" : "Run test"}
          </button>
        </form>

        {error && <p role="alert" className="text-[13px] text-[var(--color-status-danger)]">{error}</p>}

        {result && (
          <div className="overflow-x-auto lg:overflow-x-visible border border-[var(--color-border-subtle)] rounded-lg">
            <table className="w-full text-left border-collapse text-[14.5px]">
              <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-xs text-[var(--color-text-secondary)]">
                <tr>
                  <th scope="col" className="py-2.5 px-4 font-medium">Person</th>
                  <th scope="col" className="py-2.5 px-4 font-medium text-right">Accounts</th>
                  <th scope="col" className="py-2.5 px-4 font-medium text-right">Sales (INR L)</th>
                  <th scope="col" className="py-2.5 px-4 font-medium text-right">Avg gap score</th>
                  <th scope="col" className="py-2.5 px-4 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border-subtle)]">
                {result.simulated.map((row) => (
                  <tr key={row.owner} className="hover:bg-[var(--color-surface-recessed)]">
                    <td className="py-2.5 px-4 font-medium">{row.owner}</td>
                    <td className="py-2.5 px-4 font-mono tabular-nums text-right">{row.accountCount}</td>
                    <td className="py-2.5 px-4 font-mono tabular-nums text-right">{row.arrInrLakhs.toFixed(1)}</td>
                    <td className="py-2.5 px-4 font-mono tabular-nums text-right">{Math.round(row.avgWhitespaceScore * 100)}%</td>
                    <td className="py-2.5 px-4">
                      {row.overloaded
                        ? "Too many accounts"
                        : row.meetsQuota
                        ? "Good balance"
                        : `Under goal (${row.quotaAttainmentPct ?? 0}%)`}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
