"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  ShieldCheck,
  UploadCloud,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { OnboardingExtensionsPanel } from "@/components/OnboardingExtensionsPanel";
import type { CustomerIngestionSummary, OnboardingPreviewResult } from "@/types/domain";

const SAMPLE_JSON = JSON.stringify(
  [
    {
      name: "Bharat Forge Robotics Pvt. Ltd.",
      pan: "AAACB4123D",
      gstin: "27AAACB4123D1ZB",
      industry: "Industrial Robotics",
      city: "Pune",
      owner: "Rohan Deshmukh",
      arr_inr_lakhs: 34.0,
      email: "procurement@bharatforgerobotics.in",
      contact_name: "Deepak Kulkarni",
      contact_role: "VP Sourcing",
      payment_terms: "Net 45",
    },
  ],
  null,
  2
);

function triggerBrowserDownload(filename: string, body: string, mime: string) {
  const blob = new Blob([body], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export default function ShadowOnboardingPage() {
  const { api, accounts, refreshAll } = useAppStore();
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [format, setFormat] = useState<"json" | "csv" | "ndjson">("json");
  const [sourceSystem, setSourceSystem] = useState("tally_prime");
  const [content, setContent] = useState("");
  const [isSampleLoaded, setIsSampleLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<OnboardingPreviewResult | null>(null);
  const [ingestResult, setIngestResult] = useState<CustomerIngestionSummary | null>(null);

  const updateContent = (next: string, sampleFlag = false) => {
    setContent(next);
    setIsSampleLoaded(sampleFlag);
    setPreview(null);
    setIngestResult(null);
    setError(null);
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (ext === "csv" || ext === "json" || ext === "ndjson") {
      setFormat(ext);
    }
    const text = await file.text();
    updateContent(text, false);
  };

  const handleDownloadSample = async (kind: "bundle-json" | "flat-csv") => {
    setError(null);
    try {
      const body = await api.downloadOnboardingSample(kind);
      if (kind === "bundle-json") {
        triggerBrowserDownload("showcase_bundle.json", body, "application/json");
      } else {
        triggerBrowserDownload("showcase_import.csv", body, "text/csv");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not download sample file.");
    }
  };

  const handlePreview = async () => {
    if (!content.trim()) {
      setError("Add or upload customer records before you run a test.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await api.previewOnboarding({
        sources: [sourceSystem],
        content,
        format,
        sourceSystem,
      });
      setPreview(res);
      setStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Test run failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleCommit = async () => {
    if (!content.trim()) {
      setError("The box is empty. Add customer records before you save.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await api.ingestOnboarding({
        content,
        format,
        sourceSystem,
      });
      setIngestResult(res);
      await refreshAll();
      setStep(3);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save records.");
    } finally {
      setBusy(false);
    }
  };

  const targetAccountId =
    ingestResult?.createdAccountIds[0] ??
    ingestResult?.mergedAccountIds?.[0] ??
    ingestResult?.previews[0]?.matchedAccountId ??
    accounts[0]?.id;

  const breakdownChips: Array<{ label: string; value: number }> = [
    { label: "Hierarchy nodes", value: preview?.hierarchyNodesCount ?? 0 },
    { label: "People", value: preview?.contactsCount ?? 0 },
    { label: "Invoices", value: preview?.invoicesCount ?? 0 },
    { label: "Contracts", value: preview?.contractsCount ?? 0 },
    { label: "Deals", value: preview?.dealsCount ?? 0 },
    { label: "Tickets", value: preview?.ticketsCount ?? 0 },
    { label: "BOM parts", value: preview?.bomItemsCount ?? 0 },
    { label: "Tenders", value: preview?.tendersCount ?? 0 },
    { label: "Emails / Calls", value: preview?.communicationsCount ?? 0 },
    { label: "Links", value: preview?.edgesCount ?? 0 },
    { label: "Unique proof records", value: preview?.provenanceCount ?? 0 },
    { label: "Conflicts", value: preview?.conflictsFlagged ?? 0 },
  ].filter((chip) => chip.value > 0);

  return (
    <div className="space-y-5 max-w-[1180px]">
      <header className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-[var(--color-text-primary)]">Import customer data</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            Upload a multi-entity <code className="font-mono text-[13px]">ckg.bundle.v1</code> JSON bundle or a flat CSV. Run a safe test first — nothing is saved until you click Save.
          </p>
        </div>
      </header>

      {/* Enterprise 3-Step Workflow Stepper */}
      <nav aria-label="Import steps" className="glass-card p-2">
        <ol className="grid grid-cols-3 gap-2">
          {([
            { id: 1, title: "Add data", desc: "Upload or paste records" },
            { id: 2, title: "Check preview", desc: "Verify matches & errors" },
            { id: 3, title: "Saved", desc: "Added to accounts" },
          ] as const).map((item) => {
            const active = step === item.id;
            const completed = step > item.id;
            const disabled = (item.id === 2 && !preview) || (item.id === 3 && !ingestResult);
            return (
              <li key={item.id}>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => {
                    if (disabled) return;
                    setStep(item.id);
                  }}
                  aria-current={active ? "step" : undefined}
                  className={`w-full text-left px-3.5 py-2.5 rounded-lg border transition-colors flex items-center gap-3 ${
                    active
                      ? "bg-[var(--color-surface-subtle)] border-[var(--color-accent-teal)]"
                      : completed
                        ? "bg-[var(--color-status-observed-bg)]/50 border-[var(--color-border-frosted)] hover:border-[var(--color-border-strong)]"
                        : "bg-transparent border-transparent disabled:opacity-50"
                  }`}
                >
                  <span
                    className={`w-7 h-7 rounded-full text-xs font-semibold inline-flex items-center justify-center shrink-0 tabular-nums ${
                      active
                        ? "bg-[var(--color-accent-teal)] text-white"
                        : completed
                          ? "bg-[var(--color-status-observed)] text-white"
                          : "bg-[var(--color-surface-elevated)] text-[var(--color-text-secondary)] border border-[var(--color-border-input)]"
                    }`}
                  >
                    {item.id}
                  </span>
                  <div className="min-w-0 hidden sm:block">
                    <div className="text-[13.5px] font-medium text-[var(--color-text-primary)] truncate">
                      {item.title}
                    </div>
                    <div className="text-xs text-[var(--color-text-secondary)] truncate">
                      {item.desc}
                    </div>
                  </div>
                </button>
              </li>
            );
          })}
        </ol>
      </nav>

      {error && (
        <div
          role="alert"
          className="glass-card p-4 border border-[var(--color-status-danger)]/50 bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] text-[13.5px] flex items-center gap-2"
        >
          <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.6} />
          <span>{error}</span>
        </div>
      )}

      {step === 1 && (
        <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_320px] gap-5 items-start">
          <section className="glass-card p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-[var(--color-border-subtle)]">
              <div className="flex items-center gap-2.5">
                <h2 className="text-[16px] font-semibold">Upload or paste records</h2>
                <span className="px-2 py-0.5 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs font-mono">
                  {!content.trim()
                    ? "Empty"
                    : isSampleLoaded
                      ? "Example data"
                      : "Your data"}
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setFormat("json");
                    updateContent(SAMPLE_JSON, true);
                  }}
                  className="min-h-[36px] px-3 btn-secondary text-[13px]"
                >
                  Try example
                </button>
                {content.trim() && (
                  <button
                    type="button"
                    onClick={() => updateContent("", false)}
                    className="min-h-[36px] px-3 btn-secondary text-[13px]"
                  >
                    Clear
                  </button>
                )}
                <label className="min-h-[36px] px-3.5 btn-secondary inline-flex items-center gap-1.5 text-[13px] cursor-pointer">
                  <UploadCloud className="w-4 h-4" strokeWidth={1.5} />
                  <span>Upload file</span>
                  <input
                    type="file"
                    accept=".csv,.json,.ndjson,.jsonl"
                    onChange={handleFileUpload}
                    className="sr-only"
                  />
                </label>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-[14px]">
              <label className="space-y-1.5">
                <span className="font-medium text-[var(--color-text-primary)]">File type</span>
                <select
                  value={format}
                  onChange={(e) => {
                    setFormat(e.target.value as "json" | "csv" | "ndjson");
                    setPreview(null);
                  }}
                  className="w-full min-h-[40px] px-3 glass-input text-sm"
                >
                  <option value="json">JSON (Bundle or Flat Array)</option>
                  <option value="csv">CSV</option>
                  <option value="ndjson">NDJSON</option>
                </select>
              </label>
              <label className="space-y-1.5">
                <span className="font-medium text-[var(--color-text-primary)]">From app</span>
                <input
                  type="text"
                  value={sourceSystem}
                  onChange={(e) => {
                    setSourceSystem(e.target.value);
                    setPreview(null);
                  }}
                  className="w-full min-h-[40px] px-3 glass-input text-sm"
                />
              </label>
            </div>

            <label className="block space-y-1.5 text-[14px]">
              <span className="font-medium text-[var(--color-text-primary)]">
                Your records <span className="font-normal text-[var(--color-text-secondary)]">(we check PAN, GSTIN, CIN, and date ranges)</span>
              </span>
              <textarea
                rows={12}
                value={content}
                placeholder="Paste ckg.bundle.v1 JSON, flat JSON, CSV, or NDJSON here…"
                onChange={(e) => updateContent(e.target.value, false)}
                className="w-full p-3.5 glass-input font-mono text-[14px] leading-relaxed"
              />
            </label>

            <div className="pt-2 border-t border-[var(--color-border-subtle)] flex items-center justify-between gap-3">
              <span className="text-xs text-[var(--color-text-secondary)]">
                Dry-run check first — zero database writes.
              </span>
              <button
                type="button"
                disabled={busy || !content.trim()}
                onClick={handlePreview}
                className="min-h-[42px] px-5 btn-primary inline-flex items-center gap-2 text-sm disabled:opacity-50"
              >
                <span>{busy ? "Checking…" : "Run safe test"}</span>
                <ArrowRight className="w-4 h-4" strokeWidth={1.6} />
              </button>
            </div>
          </section>

          <aside className="glass-card p-5 space-y-4">
            <div className="space-y-1">
              <h2 className="text-[15px] font-semibold">Sample templates</h2>
              <p className="text-[13px] text-[var(--color-text-secondary)]">
                Download a ready-to-edit bundle or spreadsheet to test matching and hierarchy extraction.
              </p>
            </div>
            <div className="space-y-2">
              <button
                type="button"
                onClick={() => void handleDownloadSample("bundle-json")}
                className="w-full min-h-[40px] px-3.5 btn-secondary inline-flex items-center justify-between gap-2 text-[13px]"
              >
                <span className="truncate">Rich bundle (.json)</span>
                <Download className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              </button>
              <button
                type="button"
                onClick={() => void handleDownloadSample("flat-csv")}
                className="w-full min-h-[40px] px-3.5 btn-secondary inline-flex items-center justify-between gap-2 text-[13px]"
              >
                <span className="truncate">Sample CSV (.csv)</span>
                <Download className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              </button>
            </div>
            <div className="pt-3 border-t border-[var(--color-border-subtle)] space-y-1.5 text-[13px] text-[var(--color-text-secondary)]">
              <div className="font-medium text-[var(--color-text-primary)]">What gets checked</div>
              <ul className="space-y-1 list-disc pl-4">
                <li>PAN, GSTIN, and CIN format validation</li>
                <li>Duplicate and possible-match detection</li>
                <li>Entity hierarchy and provenance links</li>
              </ul>
            </div>
          </aside>
        </div>
      )}

      {step === 2 && (
        <section className="glass-card p-5 space-y-5">
          <div className="p-3.5 rounded-lg bg-[var(--color-status-observed-bg)] border border-[var(--color-status-observed)]/25 flex items-center gap-2.5 text-[var(--color-status-observed)] font-medium text-sm">
            <ShieldCheck className="w-5 h-5 shrink-0" strokeWidth={1.6} />
            <span>
              Test run done. Nothing was saved yet. ({preview?.recordsAccepted ?? 0} OK,{" "}
              {preview?.recordsRejected ?? 0} skipped)
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="p-4 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-[13px] text-[var(--color-text-secondary)]">Companies matched</div>
              <div className="text-[28px] leading-tight kpi-number mt-1">{preview?.resolvedClusters ?? 0}</div>
            </div>
            <div className="p-4 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-[13px] text-[var(--color-text-secondary)]">PAN / GSTIN linked</div>
              <div className="text-[28px] leading-tight kpi-number mt-1">{preview?.panGstinLinkedPct ?? 0}%</div>
            </div>
            <div className="p-4 rounded-lg bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-[13px] text-[var(--color-text-secondary)]">Possible duplicates</div>
              <div className="text-[28px] leading-tight kpi-number mt-1">{preview?.contestedQueued ?? 0}</div>
            </div>
          </div>

          {breakdownChips.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {breakdownChips.map((chip) => (
                <span
                  key={chip.label}
                  className="px-2.5 py-1 rounded-md bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)] text-xs font-mono tabular-nums"
                >
                  {chip.label}: <strong>{chip.value}</strong>
                </span>
              ))}
            </div>
          )}

          {preview?.errors && preview.errors.length > 0 && (
            <div className="p-3.5 rounded-lg bg-[var(--color-status-warning-bg)] border border-[var(--color-status-warning)]/30 text-[var(--color-status-warning)] text-[13px] space-y-1">
              <div className="font-semibold">Rows skipped:</div>
              {preview.errors.map((err, i) => (
                <div key={i} className="font-mono text-xs">
                  Line {err.lineNumber}: {err.reason}
                </div>
              ))}
            </div>
          )}

          {preview?.previews && preview.previews.length > 0 && (
            <div className="overflow-x-auto lg:overflow-x-visible border border-[var(--color-border-subtle)] rounded-lg">
              <table className="w-full text-left text-[14.5px]">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                  <tr>
                    <th className="px-4 py-3 font-medium">Name</th>
                    <th className="px-4 py-3 font-medium">PAN</th>
                    <th className="px-4 py-3 font-medium">GSTIN</th>
                    <th className="px-4 py-3 font-medium">Match result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {preview.previews.map((p) => (
                    <tr key={p.sourceRecordId} className="hover:bg-[var(--color-surface-recessed)]">
                      <td className="px-4 py-3 font-medium">{p.name}</td>
                      <td className="px-4 py-3 font-mono text-xs">{p.pan ?? "—"}</td>
                      <td className="px-4 py-3 font-mono text-xs">{p.gstin ?? "—"}</td>
                      <td className="px-4 py-3 font-mono text-xs">{p.matchDecision}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="pt-3 border-t border-[var(--color-border-subtle)] flex flex-wrap items-center justify-between gap-3">
            <button
              type="button"
              onClick={() => setStep(1)}
              className="min-h-[42px] px-5 btn-secondary text-sm"
            >
              Edit data
            </button>
            <button
              type="button"
              disabled={busy || (preview?.recordsAccepted ?? 0) === 0}
              onClick={handleCommit}
              className="min-h-[42px] px-5 btn-primary inline-flex items-center gap-2 text-sm disabled:opacity-50"
            >
              <span>{busy ? "Saving…" : "Save to accounts"}</span>
              <ArrowRight className="w-4 h-4" strokeWidth={1.6} />
            </button>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="glass-card p-6 space-y-4">
          <div className="flex items-center gap-2.5 text-[var(--color-status-observed)] font-medium text-[15px]">
            <CheckCircle2 className="w-5 h-5 shrink-0" strokeWidth={1.6} />
            <span>
              Saved: {ingestResult?.newAccountsCreated ?? 0} new,{" "}
              {ingestResult?.accountsMerged ?? 0} combined,{" "}
              {ingestResult?.provenanceCount ?? 0} unique proof records,{" "}
              {ingestResult?.conflictsFlagged ?? 0} conflicts.
            </span>
          </div>
          {targetAccountId ? (
            <Link
              href={`/accounts/${targetAccountId}`}
              className="min-h-[42px] px-5 btn-primary inline-flex items-center gap-2 text-sm"
            >
              <span>Open account</span>
              <ArrowRight className="w-4 h-4" strokeWidth={1.6} />
            </Link>
          ) : null}
        </section>
      )}

      <OnboardingExtensionsPanel />
    </div>
  );
}
