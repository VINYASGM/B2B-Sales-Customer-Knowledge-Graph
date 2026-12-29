"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, CheckCircle2, Search, ShieldCheck, Trash2 } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import type { ComplianceIdentifierType, DsrLookupResult, SourceHealthStatus } from "@/types/domain";

const DSR_TYPES: Array<{ value: ComplianceIdentifierType; label: string }> = [
  { value: "email", label: "Email" },
  { value: "phone", label: "Phone" },
  { value: "ip_address", label: "IP Address" },
  { value: "device_id", label: "Device ID" },
  { value: "pan", label: "PAN" },
  { value: "external_id", label: "Work / Anon ID" },
];

const MANAGED_SOURCES = [
  "tally_prime",
  "dgft_import_manifest",
  "gem_public_tenders",
  "probe42",
  "gstn",
  "company_careers_page",
];

export function ComplianceDsrPanels({ canSteward }: { canSteward: boolean }) {
  const { api } = useAppStore();
  const qc = useQueryClient();

  const [lookupId, setLookupId] = useState("");
  const [lookupType, setLookupType] = useState<ComplianceIdentifierType>("email");
  const [lookupResult, setLookupResult] = useState<DsrLookupResult | null>(null);
  const [lookupErr, setLookupErr] = useState<string | null>(null);
  const [devImmediate, setDevImmediate] = useState(false);
  const [eraseMsg, setEraseMsg] = useState<string | null>(null);
  const [eraseErr, setEraseErr] = useState<string | null>(null);

  const healthQuery = useQuery({
    queryKey: ["source-health"],
    queryFn: ({ signal }) => api.getSourceHealth(signal),
  });

  const lookupMut = useMutation({
    mutationFn: () =>
      api.lookupPersonalData({ identifier: lookupId.trim(), identifierType: lookupType }),
    onSuccess: (res) => {
      setLookupResult(res);
      setLookupErr(null);
      setEraseMsg(null);
    },
    onError: (err) => {
      setLookupErr(err instanceof Error ? err.message : "Lookup failed.");
    },
  });

  const eraseNowMut = useMutation({
    mutationFn: async () => {
      const noticeSentAt = devImmediate
        ? new Date(Date.now() - 50 * 3600 * 1000).toISOString()
        : undefined;
      const job = await api.scheduleErasure({
        principalIdentifier: lookupId.trim(),
        identifierType: lookupType,
        noticeSentAt,
      });
      if (!devImmediate) {
        return { job, executed: false };
      }
      const done = await api.executeErasure(job.erasureJobId, lookupId.trim());
      return { job: done, executed: true };
    },
    onSuccess: async ({ executed }) => {
      setEraseErr(null);
      setEraseMsg(
        executed
          ? "Erased personal data & wrote SHA-256 tombstone. Business GSTIN orders retained."
          : "Scheduled erasure with strict 48-hour pre-erasure waiting hold."
      );
      await qc.invalidateQueries({ queryKey: ["compliance", "erasure"] });
      const refreshed = await api.lookupPersonalData({
        identifier: lookupId.trim(),
        identifierType: lookupType,
      });
      setLookupResult(refreshed);
    },
    onError: (err) => {
      setEraseErr(err instanceof Error ? err.message : "Erasure step failed.");
    },
  });

  const sourceHealthMut = useMutation({
    mutationFn: ({ source, status }: { source: string; status: SourceHealthStatus }) =>
      api.setSourceHealth(source, { status }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["source-health"] });
      await qc.invalidateQueries({ queryKey: ["account-brief"] });
    },
  });

  const healthBySource = new Map(
    (healthQuery.data ?? []).map((e) => [e.sourceSystem, e])
  );

  return (
    <div className="space-y-4">
      <section aria-labelledby="dsr-lookup-heading" className="glass-card p-5 space-y-4">
        <div>
          <h2 id="dsr-lookup-heading" className="text-[16px] font-semibold flex items-center gap-2">
            <Search className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Find &amp; Delete Person&apos;s Data (DPDP DSR)</span>
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1">
            Search contacts, devices, and web sessions by email, phone, IP address, or device ID. Business GSTIN invoices and order totals remain strictly separated and intact.
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!lookupId.trim()) return;
            lookupMut.mutate();
          }}
          className="grid grid-cols-1 sm:grid-cols-[minmax(0,1fr)_180px_auto] gap-2.5"
        >
          <input
            type="text"
            value={lookupId}
            onChange={(e) => setLookupId(e.target.value)}
            placeholder="e.g. s.kulkarni@bajajrobotics.in or 198.51.100.10"
            className="min-h-[40px] px-3.5 glass-input text-sm"
            aria-label="Personal identifier to look up"
          />
          <select
            value={lookupType}
            onChange={(e) => setLookupType(e.target.value as ComplianceIdentifierType)}
            className="min-h-[40px] px-3 glass-input text-sm"
            aria-label="Identifier type"
          >
            {DSR_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={!canSteward || lookupMut.isPending || !lookupId.trim()}
            className="min-h-[40px] px-4 btn-primary text-sm disabled:opacity-50"
          >
            {lookupMut.isPending ? "Searching…" : "Find data"}
          </button>
        </form>

        {lookupErr && (
          <p role="alert" className="text-xs text-[var(--color-status-danger)]">
            {lookupErr}
          </p>
        )}

        {lookupResult && (
          <div className="space-y-3 pt-2 border-t border-[var(--color-border-subtle)] text-xs">
            <div className="flex flex-wrap gap-2">
              <span className="px-2.5 py-1 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] font-mono">
                Personal hits: {lookupResult.totalPersonalHits}
              </span>
              <span className="px-2.5 py-1 rounded bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] font-mono inline-flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5" strokeWidth={1.6} />
                Business records kept intact: {lookupResult.businessRecordsRetained} (INR{" "}
                {(lookupResult.retainedOrderValueInr / 100000).toFixed(2)}L)
              </span>
              {lookupResult.tombstoned && (
                <span className="px-2.5 py-1 rounded bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] font-mono">
                  TOMBSTONED — re-ingestion blocked
                </span>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
                <div className="font-medium mb-1">Stakeholders ({lookupResult.stakeholders.length})</div>
                {lookupResult.stakeholders.length === 0 ? (
                  <span className="text-[var(--color-text-secondary)]">None</span>
                ) : (
                  lookupResult.stakeholders.map((s) => (
                    <div key={`${s.accountId}-${s.stakeholderId}`} className="font-mono text-[11.5px]">
                      {s.name} {s.erased ? "[ERASED]" : ""}
                    </div>
                  ))
                )}
              </div>
              <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
                <div className="font-medium mb-1">Devices ({lookupResult.devices.length})</div>
                {lookupResult.devices.length === 0 ? (
                  <span className="text-[var(--color-text-secondary)]">None</span>
                ) : (
                  lookupResult.devices.map((d) => (
                    <div key={d.deviceRecordId} className="font-mono text-[11.5px]">
                      {d.deviceId} {d.erased ? "[ERASED]" : ""}
                    </div>
                  ))
                )}
              </div>
              <div className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
                <div className="font-medium mb-1">Web sessions ({lookupResult.webSessions.length})</div>
                {lookupResult.webSessions.length === 0 ? (
                  <span className="text-[var(--color-text-secondary)]">None</span>
                ) : (
                  lookupResult.webSessions.map((ws) => (
                    <div key={ws.sessionId} className="font-mono text-[11.5px]">
                      {ws.sessionId} {ws.erased ? "[ERASED]" : ""}
                    </div>
                  ))
                )}
              </div>
            </div>

            {canSteward && (
              <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                <label className="inline-flex items-center gap-2 text-xs text-[var(--color-text-secondary)]">
                  <input
                    type="checkbox"
                    checked={devImmediate}
                    onChange={(e) => setDevImmediate(e.target.checked)}
                  />
                  <span>Dev proof mode: backdate 48h notice to execute immediately (blocked in staging/prod)</span>
                </label>
                <button
                  type="button"
                  disabled={eraseNowMut.isPending}
                  onClick={() => eraseNowMut.mutate()}
                  className="min-h-[38px] px-4 btn-secondary inline-flex items-center gap-1.5 text-xs text-[var(--color-status-danger)]"
                >
                  <Trash2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                  <span>{devImmediate ? "Erase now (dev proof)" : "Schedule erasure (48h hold)"}</span>
                </button>
              </div>
            )}

            {eraseMsg && (
              <p className="text-xs text-[var(--color-status-observed)] inline-flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.6} />
                <span>{eraseMsg}</span>
              </p>
            )}
            {eraseErr && (
              <p role="alert" className="text-xs text-[var(--color-status-danger)]">
                {eraseErr}
              </p>
            )}
          </div>
        )}
      </section>

      <section aria-labelledby="source-health-heading" className="glass-card p-5 space-y-3">
        <div>
          <h2 id="source-health-heading" className="text-[16px] font-semibold flex items-center gap-2">
            <Activity className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Source Health Simulator</span>
          </h2>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1">
            Mark a source degraded or unreachable to verify Account Briefs stay online with lowered confidence instead of crashing.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {MANAGED_SOURCES.map((src) => {
            const current = healthBySource.get(src)?.status ?? "healthy";
            return (
              <div
                key={src}
                className="p-3 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)] flex items-center justify-between gap-2 text-xs"
              >
                <span className="font-mono truncate">{src}</span>
                <select
                  aria-label={`Health status for ${src}`}
                  disabled={!canSteward || sourceHealthMut.isPending}
                  value={current}
                  onChange={(e) =>
                    sourceHealthMut.mutate({
                      source: src,
                      status: e.target.value as SourceHealthStatus,
                    })
                  }
                  className="min-h-[32px] px-2 glass-input text-xs"
                >
                  <option value="healthy">healthy</option>
                  <option value="degraded">degraded</option>
                  <option value="unreachable">unreachable</option>
                </select>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
