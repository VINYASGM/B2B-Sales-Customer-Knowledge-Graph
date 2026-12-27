"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AlertTriangle, ArrowRight, CheckCircle2, ShieldCheck, UploadCloud } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";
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

export default function ShadowOnboardingPage() {
  const { api, accounts, refreshAll } = useAppStore();
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [format, setFormat] = useState<"json" | "csv" | "ndjson">("json");
  const [sourceSystem, setSourceSystem] = useState("tally_prime");
  const [content, setContent] = useState(SAMPLE_JSON);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<OnboardingPreviewResult | null>(null);
  const [ingestResult, setIngestResult] = useState<CustomerIngestionSummary | null>(null);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (ext === "csv" || ext === "json" || ext === "ndjson") {
      setFormat(ext);
    }
    const text = await file.text();
    setContent(text);
    setError(null);
  };

  const handlePreview = async () => {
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
      setError(err instanceof Error ? err.message : "Preview failed");
    } finally {
      setBusy(false);
    }
  };

  const handleCommit = async () => {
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
      setError(err instanceof Error ? err.message : "Ingestion failed");
    } finally {
      setBusy(false);
    }
  };

  const targetAccountId =
    ingestResult?.createdAccountIds[0] ??
    preview?.flagshipAccountId ??
    accounts[0]?.id;

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-white">Shadow-Mode & Customer Ingestion</h1>
        <p className="mt-1 text-sm text-white/80">
          Run a zero-mutation dry-run preview with PAN/GSTIN normalization and entity matching, then commit verified records to the Knowledge Graph.
        </p>
      </div>

      <LiquidSegmentedControl
        ariaLabel="Onboarding steps"
        size="sm"
        value={String(step) as "1" | "2" | "3"}
        onChange={(v) => setStep(Number(v) as 1 | 2 | 3)}
        options={[
          { id: "1", label: "1. Input & Format" },
          { id: "2", label: "2. Dry-Run Preview" },
          { id: "3", label: "3. Graph Committed" },
        ]}
      />

      {error && (
        <div
          role="alert"
          className="glass-card p-4 border border-[var(--color-status-danger)] bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)] text-xs flex items-center gap-2"
        >
          <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
          <span>{error}</span>
        </div>
      )}

      {step === 1 && (
        <section className="glass-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-medium">Upload or Paste Customer Records</h2>
            <label className="min-h-[40px] px-4 glass-pill inline-flex items-center gap-2 text-xs font-medium cursor-pointer hover:bg-[var(--color-surface-raised)]">
              <UploadCloud className="w-4 h-4" strokeWidth={1.5} />
              <span>Upload CSV / JSON / NDJSON</span>
              <input
                type="file"
                accept=".csv,.json,.ndjson,.jsonl"
                onChange={handleFileUpload}
                className="sr-only"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label className="space-y-1">
              <span className="font-medium text-[var(--color-text-secondary)]">Format</span>
              <select
                value={format}
                onChange={(e) => setFormat(e.target.value as "json" | "csv" | "ndjson")}
                className="w-full min-h-[42px] px-3 glass-input text-sm"
              >
                <option value="json">JSON</option>
                <option value="csv">CSV</option>
                <option value="ndjson">NDJSON</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="font-medium text-[var(--color-text-secondary)]">Source System</span>
              <input
                type="text"
                value={sourceSystem}
                onChange={(e) => setSourceSystem(e.target.value)}
                className="w-full min-h-[42px] px-3 glass-input text-sm"
              />
            </label>
          </div>

          <label className="block space-y-1 text-xs">
            <span className="font-medium text-[var(--color-text-secondary)]">
              Payload (Validated against PAN/GSTIN checksums)
            </span>
            <textarea
              rows={9}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="w-full p-3 glass-input font-mono text-xs"
            />
          </label>

          <button
            type="button"
            disabled={busy || !content.trim()}
            onClick={handlePreview}
            className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90 disabled:opacity-50"
          >
            <span>{busy ? "Analyzing…" : "Run Read-Only Resolution Preview"}</span>
            <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </section>
      )}

      {step === 2 && (
        <section className="glass-card p-5 space-y-4">
          <div className="flex items-center gap-2 text-[var(--color-status-observed)] font-medium text-sm">
            <ShieldCheck className="w-5 h-5" strokeWidth={1.5} />
            <span>
              Dry-Run Preview Complete (Zero Mutations · {preview?.recordsAccepted ?? 0} accepted,{" "}
              {preview?.recordsRejected ?? 0} rejected)
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">Clusters Resolved</div>
              <div className="text-2xl kpi-number mt-0.5">{preview?.resolvedClusters ?? 0}</div>
            </div>
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">PAN / GSTIN Linked</div>
              <div className="text-2xl kpi-number mt-0.5">{preview?.panGstinLinkedPct ?? 0}%</div>
            </div>
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">Possible Matches Queued</div>
              <div className="text-2xl kpi-number mt-0.5">{preview?.contestedQueued ?? 0}</div>
            </div>
          </div>

          {preview?.errors && preview.errors.length > 0 && (
            <div className="p-3 rounded-2xl bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] text-xs space-y-1">
              <div className="font-medium">Validation Rejections:</div>
              {preview.errors.map((err, i) => (
                <div key={i} className="font-mono">
                  Line {err.lineNumber}: {err.reason}
                </div>
              ))}
            </div>
          )}

          {preview?.previews && preview.previews.length > 0 && (
            <div className="overflow-x-auto border border-[var(--color-border-subtle)] rounded-2xl">
              <table className="w-full text-left text-xs">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)]">
                  <tr>
                    <th className="px-3 py-2 font-medium">Name</th>
                    <th className="px-3 py-2 font-medium">PAN</th>
                    <th className="px-3 py-2 font-medium">GSTIN</th>
                    <th className="px-3 py-2 font-medium">ER Decision</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {preview.previews.map((p) => (
                    <tr key={p.sourceRecordId}>
                      <td className="px-3 py-2 font-medium">{p.name}</td>
                      <td className="px-3 py-2 font-mono">{p.pan ?? "—"}</td>
                      <td className="px-3 py-2 font-mono">{p.gstin ?? "—"}</td>
                      <td className="px-3 py-2 font-mono">{p.matchDecision}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              disabled={busy || (preview?.recordsAccepted ?? 0) === 0}
              onClick={handleCommit}
              className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90 disabled:opacity-50"
            >
              <span>{busy ? "Ingesting…" : "Commit to Knowledge Graph"}</span>
              <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
            </button>
            <button
              type="button"
              onClick={() => setStep(1)}
              className="min-h-[44px] px-5 glass-pill text-sm font-medium"
            >
              Edit Payload
            </button>
          </div>
        </section>
      )}

      {step === 3 && (
        <section className="glass-card p-5 space-y-4">
          <div className="flex items-center gap-2 text-[var(--color-status-observed)] font-medium text-sm">
            <CheckCircle2 className="w-5 h-5" strokeWidth={1.5} />
            <span>
              Ingestion Complete: {ingestResult?.newAccountsCreated ?? 0} created,{" "}
              {ingestResult?.accountsMerged ?? 0} merged,{" "}
              {ingestResult?.possibleMatchesQueued ?? 0} matches queued,{" "}
              {ingestResult?.conflictsFlagged ?? 0} conflicts flagged.
            </span>
          </div>
          {targetAccountId ? (
            <Link
              href={`/accounts/${targetAccountId}`}
              className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
            >
              <span>Open Account Brief</span>
              <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
            </Link>
          ) : (
            <Link
              href="/"
              className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
            >
              <span>Back to Accounts Hub</span>
              <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
            </Link>
          )}
        </section>
      )}
    </div>
  );
}
