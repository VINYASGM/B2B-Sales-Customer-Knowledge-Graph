"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, FileSpreadsheet, ShieldCheck } from "lucide-react";
import { LiquidSegmentedControl } from "@/components/LiquidSegmentedControl";

export default function ShadowOnboardingPage() {
  const [step, setStep] = useState<1 | 2 | 3>(1);

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-white">Shadow-Mode Instant Proof Import</h1>
        <p className="mt-1 text-sm text-white/80">
          Zero Day-1 CRM write-back. Connect read-only CSV/JSON/NDJSON exports, preview entity resolution health, and jump straight to a flagship account brief.
        </p>
      </div>

      <LiquidSegmentedControl
        ariaLabel="Onboarding steps"
        size="sm"
        value={String(step) as "1" | "2" | "3"}
        onChange={(v) => setStep(Number(v) as 1 | 2 | 3)}
        options={[
          { id: "1", label: "1. Read-Only Sources" },
          { id: "2", label: "2. Graph Health Preview" },
          { id: "3", label: "3. Flagship Brief Ready" },
        ]}
      />

      {step === 1 && (
        <section className="glass-card p-5 space-y-4">
          <h2 className="text-base font-medium">Select Read-Only Shadow Fixtures</h2>
          <div className="space-y-2 text-sm">
            {[
              "Tally Prime FY26 Tax Ledger (tally_fy26_ledger.ndjson)",
              "HubSpot / Zoho Read-Only Accounts & Deals Export",
              "Zendesk P1/P2 Support Escalations & BOM Attachments",
            ].map((item) => (
              <label
                key={item}
                className="flex items-center gap-3 p-3.5 rounded-2xl border border-[var(--color-border-subtle)] bg-[var(--color-surface-recessed)]"
              >
                <input type="checkbox" defaultChecked className="w-4 h-4" />
                <FileSpreadsheet className="w-4 h-4 text-[var(--color-action-primary)] shrink-0" strokeWidth={1.5} />
                <span>{item}</span>
              </label>
            ))}
          </div>
          <button
            type="button"
            onClick={() => setStep(2)}
            className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
          >
            <span>Run Read-Only Resolution Preview</span>
            <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </section>
      )}

      {step === 2 && (
        <section className="glass-card p-5 space-y-4">
          <div className="flex items-center gap-2 text-[var(--color-status-observed)] font-medium text-sm">
            <ShieldCheck className="w-5 h-5" strokeWidth={1.5} />
            <span>Shadow Resolution Preview Complete (Zero CRM Mutations)</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-sm">
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">Legal Entities Resolved</div>
              <div className="text-2xl kpi-number mt-0.5">3 Clusters</div>
            </div>
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">PAN / GSTIN Linked</div>
              <div className="text-2xl kpi-number mt-0.5">100%</div>
            </div>
            <div className="p-4 rounded-2xl bg-[var(--color-surface-recessed)] border border-[var(--color-border-subtle)]">
              <div className="text-xs text-[var(--color-text-secondary)]">Contested Queued</div>
              <div className="text-2xl kpi-number mt-0.5">2 Cases</div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setStep(3)}
            className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
          >
            <span>Inspect Flagship Account Brief</span>
            <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
          </button>
        </section>
      )}

      {step === 3 && (
        <section className="glass-card p-5 space-y-4">
          <div className="flex items-center gap-2 text-[var(--color-status-observed)] font-medium text-sm">
            <CheckCircle2 className="w-5 h-5" strokeWidth={1.5} />
            <span>Flagship Account Ready: Bajaj Precision Robotics Pvt. Ltd.</span>
          </div>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Includes multi-branch PAN/GSTIN rollup, Active Operational Fire circuit breaker (ZENDESK-8841), and clickable W3C PROV-O evidence.
          </p>
          <Link
            href="/accounts/bajaj-precision-robotics"
            className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90"
          >
            <span>Open Bajaj Precision Robotics Brief</span>
            <ArrowRight className="w-4 h-4" strokeWidth={1.5} />
          </Link>
        </section>
      )}
    </div>
  );
}
