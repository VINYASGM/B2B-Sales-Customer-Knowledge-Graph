"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Compass, Download, Plus, Sparkles, X } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { TerritoryChip, TerritoryStructuredFilters } from "@/types/domain";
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
  const [pinFilter, setPinFilter] = useState("");
  const [cityFilter, setCityFilter] = useState("");
  const [districtFilter, setDistrictFilter] = useState("");
  const [industryFilter, setIndustryFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  const structuredFilters: TerritoryStructuredFilters = {
    pinCode: pinFilter.trim() || null,
    city: cityFilter.trim() || null,
    district: districtFilter.trim() || null,
    industry: industryFilter.trim() || null,
    productCategory: categoryFilter.trim() || null,
  };

  const territoryQuery = useQuery({
    queryKey: ["territory", activeQuery, customChips, hops, pinFilter, cityFilter, districtFilter, industryFilter, categoryFilter],
    queryFn: ({ signal }) =>
      api.queryTerritory(
        { query: activeQuery, chips: customChips, filters: structuredFilters, hops },
        signal
      ),
  });

  const chips = customChips ?? territoryQuery.data?.chips ?? [];
  const results = territoryQuery.data?.results ?? [];
  const rankedRows = territoryQuery.data?.rankedRows ?? [];
  const totalArr = territoryQuery.data?.totalArrInrLakhs ?? 0;

  const exportSegmentCsv = () => {
    const header = [
      "account_id",
      "account_name",
      "pin_code",
      "district",
      "city",
      "industry",
      "order_value_inr",
      "last_order_date",
      "rank_score",
      "primary_contact",
      "active_fire",
    ];
    const rows = rankedRows.map((r) => [
      r.accountId,
      `"${r.accountName.replaceAll('"', '""')}"`,
      r.primaryPin ?? "",
      `"${(r.district ?? "").replaceAll('"', '""')}"`,
      `"${(r.city ?? "").replaceAll('"', '""')}"`,
      `"${r.industry.replaceAll('"', '""')}"`,
      String(r.orderValueInr),
      r.lastOrderDate ?? "",
      String(r.rankScore),
      `"${(r.primaryContactName ?? "").replaceAll('"', '""')}"`,
      String(r.activeFire),
    ]);
    const csv = [header.join(","), ...rows.map((r) => r.join(","))].join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "territory-segment.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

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

        <div className="pt-3 border-t border-[var(--color-border-subtle)] grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 text-xs">
          <input
            type="text"
            value={pinFilter}
            onChange={(e) => setPinFilter(e.target.value)}
            placeholder="PIN (e.g. 560058)"
            aria-label="Filter by PIN code"
            className="min-h-[38px] px-3 glass-input font-mono text-xs"
          />
          <input
            type="text"
            value={cityFilter}
            onChange={(e) => setCityFilter(e.target.value)}
            placeholder="City (e.g. Pune)"
            aria-label="Filter by city"
            className="min-h-[38px] px-3 glass-input text-xs"
          />
          <input
            type="text"
            value={districtFilter}
            onChange={(e) => setDistrictFilter(e.target.value)}
            placeholder="District"
            aria-label="Filter by district"
            className="min-h-[38px] px-3 glass-input text-xs"
          />
          <input
            type="text"
            value={industryFilter}
            onChange={(e) => setIndustryFilter(e.target.value)}
            placeholder="Industry"
            aria-label="Filter by industry"
            className="min-h-[38px] px-3 glass-input text-xs"
          />
          <input
            type="text"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            placeholder="Product category"
            aria-label="Filter by product category"
            className="min-h-[38px] px-3 glass-input text-xs"
          />
        </div>
      </form>

      <section aria-label="Matching accounts" className="glass-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[17px] font-semibold flex items-center gap-2">
            <Compass className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Ranked accounts (Value + Recency)</span>
          </h2>
          <div className="flex flex-wrap items-center gap-3">
            <div className="text-[14px] text-[var(--color-text-secondary)] tabular-nums">
              <strong className="text-[var(--color-text-primary)]">{results.length}</strong> accounts ·{" "}
              <strong className="font-mono text-[var(--color-text-primary)]">INR {totalArr.toFixed(1)}L</strong> yearly sales
            </div>
            {rankedRows.length > 0 && (
              <button
                type="button"
                onClick={exportSegmentCsv}
                className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-xs"
              >
                <Download className="w-3.5 h-3.5" strokeWidth={1.6} />
                <span>Export CSV</span>
              </button>
            )}
          </div>
        </div>
        <div className="overflow-x-auto md:overflow-x-visible">
          <table className="w-full text-left border-collapse text-[14px]">
            <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
              <tr>
                <th scope="col" className="px-5 py-3 font-medium">Account &amp; Contact</th>
                <th scope="col" className="px-4 py-3 font-medium">PIN / District</th>
                <th scope="col" className="px-4 py-3 font-medium">Last Order</th>
                <th scope="col" className="px-4 py-3 font-medium text-right">Rank Score</th>
                <th scope="col" className="px-5 py-3 font-medium text-right">Order Value</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border-subtle)]">
              {(rankedRows.length > 0 ? rankedRows : results.map((acc) => ({
                accountId: acc.id,
                accountName: acc.name,
                primaryPin: acc.addresses?.[0]?.pinCode ?? null,
                district: acc.addresses?.[0]?.district ?? null,
                city: acc.region,
                region: acc.region,
                industry: acc.industry,
                orderValueInr: (acc.orders ?? []).reduce((s, o) => s + o.totalValueInr, 0),
                arrInrLakhs: acc.arrInrLakhs,
                lastOrderDate: null,
                daysSinceLastOrder: null,
                activeFire: acc.activeFire.hasFire,
                topCategory: null,
                nextNeedSummary: null,
                primaryContactName: acc.owner,
                primaryContactRole: null,
                rankScore: 0,
              }))).map((row) => (
                <tr key={row.accountId} className="hover:bg-[var(--color-surface-recessed)]">
                  <td className="px-5 py-3.5">
                    <Link href={`/accounts/${row.accountId}`} className="font-semibold text-[14.5px] text-[var(--color-text-primary)] hover:text-[var(--color-accent-teal)] hover:underline">
                      {row.accountName}
                    </Link>
                    <div className="text-xs text-[var(--color-text-secondary)]">
                      {row.primaryContactName ?? "Unassigned"}
                      {row.topCategory ? ` · ${row.topCategory}` : ""}
                      {row.activeFire ? " · Urgent issue" : ""}
                    </div>
                  </td>
                  <td className="px-4 py-3.5 text-xs font-mono text-[var(--color-text-secondary)]">
                    {row.primaryPin ? `PIN ${row.primaryPin}` : "—"} · {row.district ?? row.region}
                  </td>
                  <td className="px-4 py-3.5 text-xs font-mono text-[var(--color-text-secondary)]">
                    {row.lastOrderDate ?? "—"}
                  </td>
                  <td className="px-4 py-3.5 font-mono tabular-nums text-xs text-right">
                    {row.rankScore > 0 ? row.rankScore.toFixed(2) : "—"}
                  </td>
                  <td className="px-5 py-3.5 font-mono tabular-nums text-[13.5px] text-right font-semibold">
                    {row.orderValueInr > 0
                      ? `INR ${(row.orderValueInr / 100000).toFixed(2)}L`
                      : `INR ${row.arrInrLakhs.toFixed(1)}L`}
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
