"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { Compass, Plus, Sparkles, X } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { TerritoryChip } from "@/types/domain";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

const PRESET_QUERIES = [
  "Tamil Nadu or Maharashtra accounts with no active fire",
  "EV or Robotics accounts in South India (2-hop)",
  "Academic & GeM tender active accounts",
];

function compileNlToChips(input: string): TerritoryChip[] {
  const q = input.toLowerCase();
  const chips: TerritoryChip[] = [];
  if (q.includes("tamil nadu") || q.includes("chennai") || q.includes("hosur") || q.includes("south")) {
    chips.push({ id: "c-tn", field: "State", operator: "IN", value: "Tamil Nadu (33)" });
  }
  if (q.includes("maharashtra") || q.includes("pune")) {
    chips.push({ id: "c-mh", field: "State", operator: "IN", value: "Maharashtra (27)" });
  }
  if (q.includes("robotics") || q.includes("ev") || q.includes("hardware")) {
    chips.push({ id: "c-ind", field: "Segment", operator: "MATCH", value: "Robotics / EV" });
  }
  if (q.includes("academic") || q.includes("gem")) {
    chips.push({ id: "c-gem", field: "Statutory", operator: "HAS", value: "GeM Bid" });
  }
  if (q.includes("no active fire") || q.includes("safe")) {
    chips.push({ id: "c-fire", field: "Active Fire", operator: "=", value: "None" });
  }
  if (chips.length === 0 && input.trim()) {
    chips.push({ id: "c-kw", field: "Keyword", operator: "CONTAINS", value: input.trim() });
  }
  return chips;
}

export default function TerritoryStudioPage() {
  const { accounts } = useAppStore();
  const [nlInput, setNlInput] = useState("Tamil Nadu or Maharashtra accounts with no active fire");
  const [hops, setHops] = useState<1 | 2>(2);
  const [chips, setChips] = useState<TerritoryChip[]>(() =>
    compileNlToChips("Tamil Nadu or Maharashtra accounts with no active fire")
  );

  const handleCompile = (e: React.FormEvent) => {
    e.preventDefault();
    setChips(compileNlToChips(nlInput));
  };

  const removeChip = (id: string) => {
    setChips((prev) => prev.filter((c) => c.id !== id));
  };

  const addFilterChip = (chip: TerritoryChip) => {
    setChips((prev) => (prev.some((c) => c.id === chip.id) ? prev : [...prev, chip]));
  };

  const results = useMemo(() => {
    return accounts.filter((acc) => {
      if (chips.length === 0) return true;
      const stateChips = chips.filter((c) => c.field === "State");
      if (stateChips.length > 0) {
        const matchesAnyState = stateChips.some((c) =>
          acc.region.toLowerCase().includes(c.value.split(" (")[0].toLowerCase())
        );
        if (!matchesAnyState) return false;
      }
      if (chips.some((c) => c.field === "Active Fire" && c.value === "None")) {
        if (acc.activeFire.hasFire) return false;
      }
      if (chips.some((c) => c.field === "Statutory" && c.value === "GeM Bid")) {
        if (!acc.claims.some((cl) => cl.label.toLowerCase().includes("gem"))) return false;
      }
      if (chips.some((c) => c.field === "Segment")) {
        const ind = acc.industry.toLowerCase();
        if (!ind.includes("robotics") && !ind.includes("ev") && !ind.includes("automation")) {
          return false;
        }
      }
      const kw = chips.find((c) => c.field === "Keyword");
      if (kw) {
        const needle = kw.value.toLowerCase();
        if (
          !acc.name.toLowerCase().includes(needle) &&
          !acc.region.toLowerCase().includes(needle) &&
          !acc.industry.toLowerCase().includes(needle)
        ) {
          return false;
        }
      }
      return true;
    });
  }, [accounts, chips]);

  const totalArr = useMemo(
    () => results.reduce((sum, a) => sum + a.arrInrLakhs, 0),
    [results]
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-white">Territory Query Studio</h1>
        <p className="mt-1 text-sm text-white/80 max-w-[68ch]">
          Natural-language queries compile visibly into deterministic, editable filter chips and hop scopes—never opaque black-box counts.
        </p>
      </div>

      <form onSubmit={handleCompile} className="glass-card p-5 space-y-4">
        <label
          htmlFor="nl-territory-input"
          className="block text-xs font-medium uppercase tracking-wide text-[var(--color-text-secondary)]"
        >
          Ask in Plain English
        </label>
        <div className="flex flex-col sm:flex-row gap-2.5">
          <input
            id="nl-territory-input"
            type="text"
            value={nlInput}
            onChange={(e) => setNlInput(e.target.value)}
            placeholder="e.g., EV or robotics accounts in Tamil Nadu with no active fire"
            className="flex-1 min-h-[44px] px-4 glass-input text-sm"
          />
          <button
            type="submit"
            className="min-h-[44px] px-5 inline-flex items-center justify-center gap-1.5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium shrink-0 hover:opacity-90"
          >
            <Sparkles className="w-4 h-4" strokeWidth={1.5} />
            <span>Compile to Filters</span>
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-[var(--color-text-secondary)]">Try:</span>
          {PRESET_QUERIES.map((pq) => (
            <button
              key={pq}
              type="button"
              onClick={() => {
                setNlInput(pq);
                setChips(compileNlToChips(pq));
              }}
              className="px-3 py-1.5 glass-pill hover:bg-[var(--color-surface-raised)]"
            >
              {pq}
            </button>
          ))}
        </div>

        <div className="pt-3 border-t border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-[var(--color-text-secondary)]">
              Compiled Filters:
            </span>
            {chips.map((chip) => (
              <span
                key={chip.id}
                className="glass-pill inline-flex items-center gap-1.5 px-3 py-1 text-xs font-medium"
              >
                <span className="text-[var(--color-text-secondary)]">{chip.field}</span>
                <span className="font-mono">{chip.operator}</span>
                <span>{chip.value}</span>
                <button
                  type="button"
                  onClick={() => removeChip(chip.id)}
                  aria-label={`Remove filter ${chip.field} ${chip.value}`}
                  className="ml-0.5 p-0.5 rounded-full hover:bg-[var(--color-surface-recessed)]"
                >
                  <X className="w-3.5 h-3.5" strokeWidth={1.5} />
                </button>
              </span>
            ))}
            {!chips.some((c) => c.id === "c-fire") && (
              <button
                type="button"
                onClick={() =>
                  addFilterChip({ id: "c-fire", field: "Active Fire", operator: "=", value: "None" })
                }
                className="inline-flex items-center gap-1 px-3 py-1 rounded-full border border-dashed border-[var(--color-border-strong)] text-xs hover:bg-[var(--color-surface-raised)]"
              >
                <Plus className="w-3.5 h-3.5" strokeWidth={1.5} />
                <span>Exclude Active Fires</span>
              </button>
            )}
          </div>

          <LiquidSegmentedControl
            ariaLabel="Hierarchy hop depth"
            size="sm"
            value={String(hops) as "1" | "2"}
            onChange={(v) => setHops(Number(v) as 1 | 2)}
            options={[
              { id: "1", label: "1-Hop" },
              { id: "2", label: "2-Hop" },
            ]}
          />
        </div>
      </form>

      <div className="flex flex-wrap items-center justify-between gap-2 px-1">
        <div className="text-sm font-medium flex items-center gap-2">
          <Compass className="w-4 h-4 text-[var(--color-action-primary)]" strokeWidth={1.5} />
          <span className="tabular-nums">
            Deterministic Match: <strong>{results.length}</strong> accounts ·{" "}
            <strong>INR {totalArr.toFixed(1)}L</strong> FY26 ARR ({hops}-hop rollup)
          </span>
        </div>
      </div>

      <div className="glass-card overflow-x-auto">
        <table className="w-full text-left border-collapse text-sm">
          <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-xs">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">Account</th>
              <th scope="col" className="px-4 py-3 font-medium">Region</th>
              <th scope="col" className="px-4 py-3 font-medium">PAN / GSTIN</th>
              <th scope="col" className="px-4 py-3 font-medium">Owner</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">FY26 ARR</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--color-border-subtle)]">
            {results.map((acc) => (
              <tr key={acc.id} className="hover:bg-[var(--color-surface-recessed)]">
                <td className="px-4 py-3">
                  <Link href={`/accounts/${acc.id}`} className="font-medium hover:underline">
                    {acc.name}
                  </Link>
                </td>
                <td className="px-4 py-3 text-xs text-[var(--color-text-secondary)]">{acc.region}</td>
                <td className="px-4 py-3 font-mono text-xs">{acc.hierarchy.pan}</td>
                <td className="px-4 py-3 text-xs">{acc.owner}</td>
                <td className="px-4 py-3 font-mono tabular-nums text-xs text-right">
                  INR {acc.arrInrLakhs.toFixed(1)}L
                </td>
              </tr>
            ))}
            {results.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-sm text-[var(--color-text-secondary)]">
                  No accounts match these compiled filters. Remove a chip above to widen the territory query.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
