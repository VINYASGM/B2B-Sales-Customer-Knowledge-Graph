"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Compass, Plus, Sparkles, X } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { TerritoryChip } from "@/types/domain";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
import { TerritorySimulatorPanel } from "@/components/TerritorySimulatorPanel";

const PRESET_QUERIES = [
  "Tamil Nadu or Maharashtra accounts with no urgent issue",
  "EV or robotics accounts in South India",
  "Colleges and GeM tender accounts",
];

export default function TerritoryStudioPage() {
  const { api } = useAppStore();
  const [nlInput, setNlInput] = useState("Tamil Nadu or Maharashtra accounts with no urgent issue");
  const [activeQuery, setActiveQuery] = useState("Tamil Nadu or Maharashtra accounts with no urgent issue");
  const [hops, setHops] = useState<1 | 2>(2);
  const [customChips, setCustomChips] = useState<TerritoryChip[] | undefined>(undefined);

  const territoryQuery = useQuery({
    queryKey: ["territory", activeQuery, customChips, hops],
    queryFn: ({ signal }) =>
      api.queryTerritory(
        { query: activeQuery, chips: customChips, hops },
        signal
      ),
  });

  const chips = customChips ?? territoryQuery.data?.chips ?? [];
  const results = territoryQuery.data?.results ?? [];
  const totalArr = territoryQuery.data?.totalArrInrLakhs ?? 0;

  const handleCompile = (e: React.FormEvent) => {
    e.preventDefault();
    setCustomChips(undefined);
    setActiveQuery(nlInput);
  };

  const removeChip = (id: string) => {
    setCustomChips(chips.filter((c) => c.id !== id));
  };

  const addFilterChip = (chip: TerritoryChip) => {
    if (!chips.some((c) => c.id === chip.id)) {
      setCustomChips([...chips, chip]);
    }
  };

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-[var(--color-text-primary)]">Find accounts by region</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
          Type what you want to find. We turn it into simple filters you can change or remove.
        </p>
      </header>

      <form onSubmit={handleCompile} className="glass-card p-5 space-y-4">
        <div className="space-y-1.5">
          <label
            htmlFor="nl-territory-input"
            className="block text-[14.5px] font-medium text-[var(--color-text-primary)]"
          >
            Ask in simple words
          </label>
          <div className="flex flex-col sm:flex-row gap-2.5">
            <input
              id="nl-territory-input"
              type="text"
              value={nlInput}
              onChange={(e) => setNlInput(e.target.value)}
              placeholder="Example: EV accounts in Tamil Nadu with no urgent issue"
              className="flex-1 min-h-[44px] px-4 glass-input text-[15px]"
            />
            <button
              type="submit"
              className="min-h-[44px] px-5 btn-primary inline-flex items-center justify-center gap-1.5 text-[14.5px] shrink-0"
            >
              <Sparkles className="w-4 h-4" strokeWidth={1.6} />
              <span>Make filters</span>
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-[13.5px]">
          <span className="text-[var(--color-text-secondary)] font-medium">Try:</span>
          {PRESET_QUERIES.map((pq) => (
            <button
              key={pq}
              type="button"
              onClick={() => {
                setNlInput(pq);
                setCustomChips(undefined);
                setActiveQuery(pq);
              }}
              className="px-3 py-1.5 rounded-md btn-secondary text-[13.5px] font-normal"
            >
              {pq}
            </button>
          ))}
        </div>

        <div className="pt-3 border-t border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[13.5px] font-medium text-[var(--color-text-secondary)]">
              Filters:
            </span>
            {chips.map((chip) => (
              <span
                key={chip.id}
                className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-[13.5px] font-medium"
              >
                <span className="text-[var(--color-text-secondary)]">
                  {chip.field === "Active Fire" ? "Urgent issue" : chip.field}
                </span>
                <span className="font-mono">{chip.operator}</span>
                <span>{chip.value}</span>
                <button
                  type="button"
                  onClick={() => removeChip(chip.id)}
                  aria-label={`Remove filter ${chip.field} ${chip.value}`}
                  className="ml-0.5 p-0.5 rounded hover:bg-[var(--color-surface-interactive)]"
                >
                  <X className="w-3.5 h-3.5" strokeWidth={1.6} />
                </button>
              </span>
            ))}
            {!chips.some((c) => c.id === "c-fire") && (
              <button
                type="button"
                onClick={() =>
                  addFilterChip({ id: "c-fire", field: "Active Fire", operator: "=", value: "None" })
                }
                className="inline-flex items-center gap-1 px-3 py-1 rounded-md border border-dashed border-[var(--color-border-strong)] text-[13.5px] hover:bg-[var(--color-surface-subtle)]"
              >
                <Plus className="w-4 h-4" strokeWidth={1.6} />
                <span>Hide urgent issues</span>
              </button>
            )}
          </div>

          <LiquidSegmentedControl
            ariaLabel="Link depth"
            size="sm"
            value={String(hops) as "1" | "2"}
            onChange={(v) => setHops(Number(v) as 1 | 2)}
            options={[
              { id: "1", label: "Direct links" },
              { id: "2", label: "Include nearby" },
            ]}
          />
        </div>
      </form>

      <section aria-label="Matching accounts" className="glass-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[17px] font-semibold flex items-center gap-2">
            <Compass className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Matching accounts</span>
          </h2>
          <div className="text-[14px] text-[var(--color-text-secondary)] tabular-nums">
            <strong className="text-[var(--color-text-primary)]">{results.length}</strong> accounts ·{" "}
            <strong className="font-mono text-[var(--color-text-primary)]">INR {totalArr.toFixed(1)}L</strong> yearly sales
          </div>
        </div>
        <div className="overflow-x-auto md:overflow-x-visible">
          <table className="w-full text-left border-collapse text-[14.5px]">
            <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
              <tr>
                <th scope="col" className="px-5 py-3 font-medium">Account</th>
                <th scope="col" className="px-4 py-3 font-medium">Region</th>
                <th scope="col" className="px-4 py-3 font-medium">PAN</th>
                <th scope="col" className="px-4 py-3 font-medium">Owner</th>
                <th scope="col" className="px-5 py-3 font-medium text-right">Yearly sales</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border-subtle)]">
              {results.map((acc) => (
                <tr key={acc.id} className="hover:bg-[var(--color-surface-recessed)]">
                  <td className="px-5 py-3.5">
                    <Link href={`/accounts/${acc.id}`} className="font-semibold text-[15px] text-[var(--color-text-primary)] hover:text-[var(--color-accent-teal)] hover:underline">
                      {acc.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3.5 text-[14px] text-[var(--color-text-secondary)]">{acc.region}</td>
                  <td className="px-4 py-3.5 font-mono text-[13.5px]">{acc.hierarchy.pan}</td>
                  <td className="px-4 py-3.5 text-[14px]">{acc.owner}</td>
                  <td className="px-5 py-3.5 font-mono tabular-nums text-[14px] text-right font-semibold">
                    INR {acc.arrInrLakhs.toFixed(1)}L
                  </td>
                </tr>
              ))}
              {results.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-[15px] text-[var(--color-text-secondary)]">
                    No accounts match these filters. Remove a filter above to see more.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <TerritorySimulatorPanel />
    </div>
  );
}
