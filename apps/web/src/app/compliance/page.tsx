"use client";

import React, { useMemo, useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  RefreshCw,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { ComplianceDsrPanels } from "@/components/ComplianceDsrPanels";
import type {
  ComplianceIdentifierType,
  ErasureJob,
  GrievanceTicket,
  SuppressionChannel,
} from "@/types/domain";

const SCHEDULED_LANGUAGES: Array<{ code: string; label: string }> = [
  { code: "en", label: "English (en)" },
  { code: "hi", label: "Hindi (hi)" },
  { code: "as", label: "Assamese (as)" },
  { code: "bn", label: "Bengali (bn)" },
  { code: "brx", label: "Bodo (brx)" },
  { code: "doi", label: "Dogri (doi)" },
  { code: "gu", label: "Gujarati (gu)" },
  { code: "kn", label: "Kannada (kn)" },
  { code: "ks", label: "Kashmiri (ks)" },
  { code: "kok", label: "Konkani (kok)" },
  { code: "mai", label: "Maithili (mai)" },
  { code: "ml", label: "Malayalam (ml)" },
  { code: "mni", label: "Manipuri (mni)" },
  { code: "mr", label: "Marathi (mr)" },
  { code: "ne", label: "Nepali (ne)" },
  { code: "or", label: "Odia (or)" },
  { code: "pa", label: "Punjabi (pa)" },
  { code: "sa", label: "Sanskrit (sa)" },
  { code: "sat", label: "Santali (sat)" },
  { code: "sd", label: "Sindhi (sd)" },
  { code: "ta", label: "Tamil (ta)" },
  { code: "te", label: "Telugu (te)" },
  { code: "ur", label: "Urdu (ur)" },
];

const IDENTIFIER_TYPES: Array<{ value: ComplianceIdentifierType; label: string }> = [
  { value: "email", label: "Email" },
  { value: "phone", label: "Phone" },
  { value: "ip_address", label: "IP Address" },
  { value: "device_id", label: "Device ID" },
  { value: "pan", label: "PAN" },
  { value: "external_id", label: "Work ID" },
];
const SUPPRESSION_CHANNELS: Array<{ value: SuppressionChannel; label: string }> = [
  { value: "all", label: "All ways" },
  { value: "email", label: "Email" },
  { value: "whatsapp", label: "WhatsApp" },
  { value: "phone", label: "Phone" },
  { value: "linkedin", label: "LinkedIn" },
  { value: "lead_discovery", label: "New lead search" },
];
const REQUEST_TYPE_LABELS: Record<GrievanceTicket["requestType"], string> = {
  grievance: "Complaint",
  access: "See my data",
  correction: "Fix my data",
  erasure: "Delete my data",
  withdrawal: "Stop using my data",
};
const IDENTIFIER_TYPE_LABELS: Record<ComplianceIdentifierType, string> = {
  email: "Email",
  phone: "Phone",
  ip_address: "IP Address",
  device_id: "Device ID",
  pan: "PAN",
  external_id: "Work ID",
};
const CHANNEL_LABELS: Record<SuppressionChannel, string> = {
  all: "All ways",
  email: "Email",
  whatsapp: "WhatsApp",
  phone: "Phone",
  linkedin: "LinkedIn",
  lead_discovery: "New lead search",
};
const ERASURE_STATUS_LABELS: Record<string, string> = {
  scheduled_notice: "Waiting (48 hrs)",
  executed: "Deleted",
  cancelled: "Cancelled",
};
const GRIEVANCE_STATUS_LABELS: Record<string, string> = {
  open: "Open",
  resolved: "Done",
};

function formatDate(iso: string | null | undefined): string {
  if (!iso) return "Never";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(parsed);
}

function daysUntil(iso: string): number {
  const diffMs = new Date(iso).getTime() - Date.now();
  return Math.ceil(diffMs / (1000 * 60 * 60 * 24));
}

function SkeletonRows({ count = 3 }: { count?: number }) {
  return (
    <div className="space-y-3" role="status" aria-label="Loading data">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="h-14 rounded-2xl bg-[var(--color-surface-elevated)] border border-[var(--color-border-subtle)] animate-pulse"
        />
      ))}
    </div>
  );
}

function ErrorBanner({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div
      role="alert"
      className="p-4 rounded-2xl bg-[var(--color-status-danger-bg)] border border-[var(--color-status-danger)]/40 text-sm text-[var(--color-status-danger)] flex flex-wrap items-center justify-between gap-3"
    >
      <span className="inline-flex items-center gap-2 min-w-0">
        <AlertTriangle className="w-4 h-4 shrink-0" strokeWidth={1.5} />
        <span className="truncate">{message}</span>
      </span>
      <button
        type="button"
        onClick={onRetry}
        className="min-h-[36px] px-3.5 rounded-full glass-pill text-xs font-medium text-[var(--color-text-primary)] inline-flex items-center gap-1.5"
      >
        <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.5} />
        <span>Retry</span>
      </button>
    </div>
  );
}

export default function ComplianceAdminPage() {
  const { api, principal, isDemoMode, authStatus } = useAppStore();
  const qc = useQueryClient();

  const canSteward = useMemo(() => {
    if (isDemoMode) return true;
    const roles = principal?.roles ?? [];
    return roles.includes("admin") || roles.includes("steward");
  }, [isDemoMode, principal]);

  const queryEnabled = isDemoMode || authStatus === "authenticated";
  const [overdueOnly, setOverdueOnly] = useState(false);

  // Form state: Notice
  const [noticeVersion, setNoticeVersion] = useState("v1.0");
  const [noticeLang, setNoticeLang] = useState("en");
  const [noticeText, setNoticeText] = useState("");
  const [noticeExempt, setNoticeExempt] = useState(false);
  const [noticeMsg, setNoticeMsg] = useState<string | null>(null);
  const [noticeErr, setNoticeErr] = useState<string | null>(null);

  // Form state: Grievance
  const [grvIdentifier, setGrvIdentifier] = useState("");
  const [grvIdType, setGrvIdType] = useState<ComplianceIdentifierType>("email");
  const [grvReqType, setGrvReqType] = useState<GrievanceTicket["requestType"]>("grievance");
  const [grvMsg, setGrvMsg] = useState<string | null>(null);
  const [grvErr, setGrvErr] = useState<string | null>(null);

  // Form state: Erasure + confirmation dialog
  const [eraIdentifier, setEraIdentifier] = useState("");
  const [eraIdType, setEraIdType] = useState<ComplianceIdentifierType>("email");
  const [eraMsg, setEraMsg] = useState<string | null>(null);
  const [eraErr, setEraErr] = useState<string | null>(null);
  const [execTarget, setExecTarget] = useState<ErasureJob | null>(null);
  const [execIdentifier, setExecIdentifier] = useState("");
  const [execErr, setExecErr] = useState<string | null>(null);

  // Form state: Suppression
  const [supIdentifier, setSupIdentifier] = useState("");
  const [supIdType, setSupIdType] = useState<ComplianceIdentifierType>("email");
  const [supChannel, setSupChannel] = useState<SuppressionChannel>("all");
  const [supSource, setSupSource] = useState("admin_manual");
  const [supMsg, setSupMsg] = useState<string | null>(null);
  const [supErr, setSupErr] = useState<string | null>(null);

  const connectorsQuery = useQuery({
    queryKey: ["compliance-connectors"],
    queryFn: ({ signal }) => api.listConnectors(signal),
    enabled: queryEnabled,
  });

  const noticesQuery = useQuery({
    queryKey: ["compliance-notices"],
    queryFn: ({ signal }) => api.listComplianceNotices(signal),
    enabled: queryEnabled,
  });

  const grievancesQuery = useQuery({
    queryKey: ["compliance-grievances", overdueOnly],
    queryFn: ({ signal }) => api.listGrievances(overdueOnly, signal),
    enabled: queryEnabled,
  });

  const erasuresQuery = useQuery({
    queryKey: ["compliance-erasures"],
    queryFn: ({ signal }) => api.listErasureJobs(signal),
    enabled: queryEnabled,
  });

  const suppressionsQuery = useQuery({
    queryKey: ["compliance-suppressions"],
    queryFn: ({ signal }) => api.listSuppressions(signal),
    enabled: queryEnabled,
  });

  const registerNoticeMutation = useMutation({
    mutationFn: () =>
      api.registerComplianceNotice({
        version: noticeVersion.trim(),
        languageCode: noticeLang,
        noticeText: noticeText.trim(),
        section3cIiExempt: noticeExempt,
      }),
    onSuccess: () => {
      setNoticeErr(null);
      setNoticeMsg("Notice saved.");
      setNoticeText("");
      void qc.invalidateQueries({ queryKey: ["compliance-notices"] });
    },
    onError: (err) => {
      setNoticeMsg(null);
      setNoticeErr(err instanceof Error ? err.message : "Could not save notice.");
    },
  });

  const submitGrievanceMutation = useMutation({
    mutationFn: () =>
      api.submitGrievance({
        principalIdentifier: grvIdentifier.trim(),
        identifierType: grvIdType,
        requestType: grvReqType,
      }),
    onSuccess: () => {
      setGrvErr(null);
      setGrvMsg("Request saved. Due in 90 days.");
      setGrvIdentifier("");
      void qc.invalidateQueries({ queryKey: ["compliance-grievances"] });
    },
    onError: (err) => {
      setGrvMsg(null);
      setGrvErr(err instanceof Error ? err.message : "Could not send request.");
    },
  });

  const resolveGrievanceMutation = useMutation({
    mutationFn: (id: string) => api.resolveGrievance(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["compliance-grievances"] });
    },
  });

  const scheduleErasureMutation = useMutation({
    mutationFn: () =>
      api.scheduleErasure({
        principalIdentifier: eraIdentifier.trim(),
        identifierType: eraIdType,
      }),
    onSuccess: () => {
      setEraErr(null);
      setEraMsg("Delete planned. Ready in 48 hours.");
      setEraIdentifier("");
      void qc.invalidateQueries({ queryKey: ["compliance-erasures"] });
    },
    onError: (err) => {
      setEraMsg(null);
      setEraErr(err instanceof Error ? err.message : "Could not plan delete.");
    },
  });

  const executeErasureMutation = useMutation({
    mutationFn: ({ jobId, identifier }: { jobId: string; identifier: string }) =>
      api.executeErasure(jobId, identifier.trim()),
    onSuccess: () => {
      setExecErr(null);
      setExecTarget(null);
      setExecIdentifier("");
      setEraMsg("Data deleted and contact blocked.");
      void qc.invalidateQueries({ queryKey: ["compliance-erasures"] });
      void qc.invalidateQueries({ queryKey: ["compliance-suppressions"] });
    },
    onError: (err) => {
      setExecErr(err instanceof Error ? err.message : "Could not delete data yet.");
    },
  });

  const createSuppressionMutation = useMutation({
    mutationFn: () =>
      api.createSuppression({
        identifier: supIdentifier.trim(),
        identifierType: supIdType,
        channel: supChannel,
        source: supSource.trim() || "admin_manual",
      }),
    onSuccess: () => {
      setSupErr(null);
      setSupMsg("Contact blocked.");
      setSupIdentifier("");
      void qc.invalidateQueries({ queryKey: ["compliance-suppressions"] });
    },
    onError: (err) => {
      setSupMsg(null);
      setSupErr(err instanceof Error ? err.message : "Could not block contact.");
    },
  });

  const staleConnectorCount = (connectorsQuery.data ?? []).filter((c) => c.isStale).length;
  const openGrievanceCount = (grievancesQuery.data ?? []).filter((g) => g.status === "open").length;
  const pendingErasureCount = (erasuresQuery.data ?? []).filter((e) => e.status === "scheduled_notice").length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1>Privacy & app sync</h1>
          <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
            Manage privacy notices, customer requests, data deletes, blocked contacts, and app sync health.
          </p>
        </div>
        {!canSteward && (
          <div className="px-3.5 py-2 rounded-2xl bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)] text-xs font-medium inline-flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0" strokeWidth={1.5} />
            <span>View only. Ask an admin to make changes.</span>
          </div>
        )}
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="glass-card p-4 space-y-1">
          <div className="text-[13px] text-[var(--color-text-secondary)]">Apps needing sync</div>
          <div className="text-[28px] leading-tight kpi-number">
            {connectorsQuery.isLoading ? "…" : staleConnectorCount}
          </div>
          <div className="text-xs font-mono text-[var(--color-text-muted)]">
            {connectorsQuery.data?.length ?? 0} total
          </div>
        </div>
        <div className="glass-card p-4 space-y-1">
          <div className="text-[13px] text-[var(--color-text-secondary)]">Open requests</div>
          <div className="text-[28px] leading-tight kpi-number">
            {grievancesQuery.isLoading ? "…" : openGrievanceCount}
          </div>
          <div className="text-xs font-mono text-[var(--color-text-muted)]">90-day limit</div>
        </div>
        <div className="glass-card p-4 space-y-1">
          <div className="text-[13px] text-[var(--color-text-secondary)]">Planned deletes</div>
          <div className="text-[28px] leading-tight kpi-number">
            {erasuresQuery.isLoading ? "…" : pendingErasureCount}
          </div>
          <div className="text-xs font-mono text-[var(--color-text-muted)]">48-hour wait</div>
        </div>
      </div>

      <Tabs.Root defaultValue="connectors" className="space-y-4">
        <Tabs.List
          aria-label="Privacy sections"
          className="flex flex-wrap items-center gap-x-2 gap-y-0 border-b border-[var(--color-border-frosted)] max-w-full"
        >
          {[
            { id: "connectors", label: "Apps" },
            { id: "notices", label: "Notices" },
            { id: "grievances", label: "Requests" },
            { id: "erasure", label: "Delete data" },
            { id: "suppressions", label: "Blocked" },
          ].map((tab) => (
            <Tabs.Trigger
              key={tab.id}
              value={tab.id}
              className="tg-tab-trigger"
            >
              {tab.label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        {/* CONNECTORS TAB */}
        <Tabs.Content value="connectors" className="space-y-4">
          {connectorsQuery.isLoading ? (
            <SkeletonRows count={4} />
          ) : connectorsQuery.isError ? (
            <ErrorBanner
              message={connectorsQuery.error instanceof Error ? connectorsQuery.error.message : "Could not load apps."}
              onRetry={() => void connectorsQuery.refetch()}
            />
          ) : (connectorsQuery.data ?? []).length === 0 ? (
            <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
              No apps are connected yet. Run a sync to see status here.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {(connectorsQuery.data ?? []).map((c) => (
                <article key={c.sourceSystem} className="glass-card p-4 space-y-2 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="text-sm font-medium font-mono truncate" translate="no">
                      {c.sourceSystem}
                    </h2>
                    <span
                      className={`shrink-0 inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        c.isStale
                          ? "bg-[var(--color-status-warning-bg)] text-[var(--color-status-warning)]"
                          : "bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)]"
                      }`}
                    >
                      {c.isStale ? (
                        <Clock className="w-3.5 h-3.5" strokeWidth={1.5} />
                      ) : (
                        <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                      )}
                      <span>{c.isStale ? "Out of date" : "OK"}</span>
                    </span>
                  </div>
                  <dl className="grid grid-cols-2 gap-y-1 text-xs text-[var(--color-text-secondary)]">
                    <dt>Mode</dt>
                    <dd className="text-right font-mono text-[var(--color-text-primary)]">{c.mode}</dd>
                    <dt>Warn after</dt>
                    <dd className="text-right font-mono tabular-nums">{c.staleAfterHours}h</dd>
                    <dt>Last sync</dt>
                    <dd className="text-right truncate">{formatDate(c.lastSyncedAt)}</dd>
                    <dt>Records</dt>
                    <dd className="text-right font-mono tabular-nums">{c.lastRecordCount}</dd>
                  </dl>
                  {c.lastError && (
                    <p className="text-xs text-[var(--color-status-danger)] truncate" title={c.lastError}>
                      Error: {c.lastError}
                    </p>
                  )}
                </article>
              ))}
            </div>
          )}
        </Tabs.Content>

        {/* NOTICES TAB */}
        <Tabs.Content value="notices" className="space-y-4">
          {canSteward && (
            <form
              className="glass-card p-5 space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                if (!noticeVersion.trim() || !noticeText.trim()) {
                  setNoticeErr("Add a version and notice text.");
                  return;
                }
                registerNoticeMutation.mutate();
              }}
            >
              <h2>Add privacy notice (DPDP)</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label htmlFor="notice-version" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Version
                  </label>
                  <input
                    id="notice-version"
                    type="text"
                    required
                    value={noticeVersion}
                    onChange={(e) => setNoticeVersion(e.target.value)}
                    placeholder="v2.0"
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="notice-lang" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Language (22 Indian languages)
                  </label>
                  <select
                    id="notice-lang"
                    value={noticeLang}
                    onChange={(e) => setNoticeLang(e.target.value)}
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  >
                    {SCHEDULED_LANGUAGES.map((l) => (
                      <option key={l.code} value={l.code}>
                        {l.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="space-y-1">
                <label htmlFor="notice-text" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                  Notice Text
                </label>
                <textarea
                  id="notice-text"
                  required
                  rows={3}
                  value={noticeText}
                  onChange={(e) => setNoticeText(e.target.value)}
                  className="w-full p-3.5 glass-input text-sm"
                />
              </div>
              <label className="inline-flex items-center gap-2 text-xs text-[var(--color-text-secondary)] cursor-pointer min-h-[44px]">
                <input
                  type="checkbox"
                  checked={noticeExempt}
                  onChange={(e) => setNoticeExempt(e.target.checked)}
                />
                <span>Public business info rule (Sec 3(c)(ii))</span>
              </label>
              <div aria-live="polite" className="text-xs">
                {noticeErr && <p className="text-[var(--color-status-danger)]">{noticeErr}</p>}
                {noticeMsg && <p className="text-[var(--color-status-observed)]">{noticeMsg}</p>}
              </div>
              <button
                type="submit"
                disabled={registerNoticeMutation.isPending}
                className="min-h-[40px] px-5 btn-primary text-sm"
              >
                {registerNoticeMutation.isPending ? "Saving…" : "Save notice"}
              </button>
            </form>
          )}

          {noticesQuery.isLoading ? (
            <SkeletonRows />
          ) : noticesQuery.isError ? (
            <ErrorBanner
              message={noticesQuery.error instanceof Error ? noticesQuery.error.message : "Could not load notices."}
              onRetry={() => void noticesQuery.refetch()}
            />
          ) : (noticesQuery.data ?? []).length === 0 ? (
            <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
              No privacy notices added yet. Add one above.
            </div>
          ) : (
            <div className="glass-card overflow-x-auto lg:overflow-x-visible">
              <table className="w-full text-left text-[14px]">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                  <tr>
                    <th className="p-3 font-medium">Version</th>
                    <th className="p-3 font-medium">Language</th>
                    <th className="p-3 font-medium">Public rule</th>
                    <th className="p-3 font-medium">Check code</th>
                    <th className="p-3 font-medium">Added on</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {(noticesQuery.data ?? []).map((n) => (
                    <tr key={n.noticeId}>
                      <td className="p-3 font-mono">{n.version}</td>
                      <td className="p-3 font-mono">{n.languageCode}</td>
                      <td className="p-3">{n.section3cIiExempt ? "Exempt" : "Required"}</td>
                      <td className="p-3 font-mono truncate max-w-[160px]" title={n.noticeTextSha256}>
                        {n.noticeTextSha256.slice(0, 12)}…
                      </td>
                      <td className="p-3">{formatDate(n.publishedAt)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>

        {/* GRIEVANCES TAB */}
        <Tabs.Content value="grievances" className="space-y-4">
          <form
            className="glass-card p-5 space-y-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (!grvIdentifier.trim()) {
                setGrvErr("Enter an email, phone, PAN, or ID.");
                return;
              }
              submitGrievanceMutation.mutate();
            }}
          >
            <h2>Add customer request</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="space-y-1">
                <label htmlFor="grv-id" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                  Email, phone, PAN, or ID (kept hidden)
                </label>
                <input
                  id="grv-id"
                  type="text"
                  required
                  spellCheck={false}
                  value={grvIdentifier}
                  onChange={(e) => setGrvIdentifier(e.target.value)}
                  placeholder="contact@company.in"
                  className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                />
              </div>
              <div className="space-y-1">
                <label htmlFor="grv-type" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                  Kind of info
                </label>
                <select
                  id="grv-type"
                  value={grvIdType}
                  onChange={(e) => setGrvIdType(e.target.value as ComplianceIdentifierType)}
                  className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                >
                  {IDENTIFIER_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1">
                <label htmlFor="grv-req" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                  Request type
                </label>
                <select
                  id="grv-req"
                  value={grvReqType}
                  onChange={(e) => setGrvReqType(e.target.value as GrievanceTicket["requestType"])}
                  className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                >
                  {(["grievance", "access", "correction", "erasure", "withdrawal"] as const).map((r) => (
                    <option key={r} value={r}>
                      {REQUEST_TYPE_LABELS[r]}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div aria-live="polite" className="text-xs">
              {grvErr && <p className="text-[var(--color-status-danger)]">{grvErr}</p>}
              {grvMsg && <p className="text-[var(--color-status-observed)]">{grvMsg}</p>}
            </div>
            <button
              type="submit"
              disabled={submitGrievanceMutation.isPending}
              className="min-h-[40px] px-5 btn-primary text-sm"
            >
              {submitGrievanceMutation.isPending ? "Sending…" : "Send request"}
            </button>
          </form>

          <div className="flex items-center justify-between gap-2">
            <h2>Open requests (90-day limit)</h2>
            <label className="inline-flex items-center gap-2 text-xs text-[var(--color-text-secondary)] cursor-pointer min-h-[44px]">
              <input
                type="checkbox"
                checked={overdueOnly}
                onChange={(e) => setOverdueOnly(e.target.checked)}
              />
              <span>Late only</span>
            </label>
          </div>

          {grievancesQuery.isLoading ? (
            <SkeletonRows />
          ) : grievancesQuery.isError ? (
            <ErrorBanner
              message={grievancesQuery.error instanceof Error ? grievancesQuery.error.message : "Could not load requests."}
              onRetry={() => void grievancesQuery.refetch()}
            />
          ) : (grievancesQuery.data ?? []).length === 0 ? (
            <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
              No requests match this filter.
            </div>
          ) : (
            <div className="glass-card overflow-x-auto lg:overflow-x-visible">
              <table className="w-full text-left text-[14px]">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                  <tr>
                    <th className="p-3 font-medium">Type</th>
                    <th className="p-3 font-medium">Hidden ID</th>
                    <th className="p-3 font-medium">Status</th>
                    <th className="p-3 font-medium">Days left</th>
                    <th className="p-3 font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {(grievancesQuery.data ?? []).map((g) => {
                    const remaining = daysUntil(g.dueAt);
                    return (
                      <tr key={g.grievanceId}>
                        <td className="p-3">{REQUEST_TYPE_LABELS[g.requestType] ?? g.requestType}</td>
                        <td className="p-3 font-mono">{g.principalHash.slice(0, 12)}…</td>
                        <td className="p-3">{GRIEVANCE_STATUS_LABELS[g.status] ?? g.status}</td>
                        <td
                          className={`p-3 font-mono tabular-nums ${
                            g.status === "open" && remaining <= 10
                              ? "text-[var(--color-status-danger)]"
                              : ""
                          }`}
                        >
                          {g.status === "resolved" ? "Closed" : `${remaining}d`}
                        </td>
                        <td className="p-3">
                          {canSteward && g.status !== "resolved" ? (
                            <button
                              type="button"
                              disabled={resolveGrievanceMutation.isPending}
                              onClick={() => resolveGrievanceMutation.mutate(g.grievanceId)}
                              className="min-h-[36px] px-3 glass-pill text-xs font-medium"
                            >
                              Mark done
                            </button>
                          ) : (
                            <span className="text-[var(--color-text-muted)]">—</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>

        {/* ERASURE TAB */}
        <Tabs.Content value="erasure" className="space-y-4">
          {canSteward && (
            <form
              className="glass-card p-5 space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                if (!eraIdentifier.trim()) {
                  setEraErr("Enter an email, phone, PAN, or ID.");
                  return;
                }
                scheduleErasureMutation.mutate();
              }}
            >
              <h2>Plan data delete (48-hour wait)</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label htmlFor="era-id" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Email, phone, PAN, or ID
                  </label>
                  <input
                    id="era-id"
                    type="text"
                    required
                    spellCheck={false}
                    value={eraIdentifier}
                    onChange={(e) => setEraIdentifier(e.target.value)}
                    placeholder="person@company.in"
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="era-type" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Kind of info
                  </label>
                  <select
                    id="era-type"
                    value={eraIdType}
                    onChange={(e) => setEraIdType(e.target.value as ComplianceIdentifierType)}
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  >
                    {IDENTIFIER_TYPES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div aria-live="polite" className="text-xs">
                {eraErr && <p className="text-[var(--color-status-danger)]">{eraErr}</p>}
                {eraMsg && <p className="text-[var(--color-status-observed)]">{eraMsg}</p>}
              </div>
              <button
                type="submit"
                disabled={scheduleErasureMutation.isPending}
                className="min-h-[40px] px-5 btn-primary text-sm"
              >
                {scheduleErasureMutation.isPending ? "Saving…" : "Plan delete"}
              </button>
            </form>
          )}

          {erasuresQuery.isLoading ? (
            <SkeletonRows />
          ) : erasuresQuery.isError ? (
            <ErrorBanner
              message={erasuresQuery.error instanceof Error ? erasuresQuery.error.message : "Could not load delete list."}
              onRetry={() => void erasuresQuery.refetch()}
            />
          ) : (erasuresQuery.data ?? []).length === 0 ? (
            <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
              No deletes planned.
            </div>
          ) : (
            <div className="glass-card overflow-x-auto lg:overflow-x-visible">
              <table className="w-full text-left text-[14px]">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                  <tr>
                    <th className="p-3 font-medium">Hidden ID</th>
                    <th className="p-3 font-medium">Type</th>
                    <th className="p-3 font-medium">Status</th>
                    <th className="p-3 font-medium">Ready after</th>
                    <th className="p-3 font-medium">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {(erasuresQuery.data ?? []).map((j) => {
                    const ready = new Date(j.executeAfter).getTime() <= Date.now();
                    return (
                      <tr key={j.erasureJobId}>
                        <td className="p-3 font-mono">{j.principalHash.slice(0, 12)}…</td>
                        <td className="p-3">{IDENTIFIER_TYPE_LABELS[j.identifierType] ?? j.identifierType}</td>
                        <td className="p-3">{ERASURE_STATUS_LABELS[j.status] ?? j.status}</td>
                        <td className="p-3">{formatDate(j.executeAfter)}</td>
                        <td className="p-3">
                          {canSteward && j.status === "scheduled_notice" ? (
                            <button
                              type="button"
                              onClick={() => {
                                setExecErr(null);
                                setExecIdentifier("");
                                setExecTarget(j);
                              }}
                              className="min-h-[36px] px-3 glass-pill text-xs font-medium inline-flex items-center gap-1.5 text-[var(--color-status-danger)]"
                            >
                              <Trash2 className="w-3.5 h-3.5" strokeWidth={1.5} />
                              <span>{ready ? "Delete now" : "Waiting"}</span>
                            </button>
                          ) : (
                            <span className="text-[var(--color-text-muted)]">—</span>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>

        {/* SUPPRESSIONS TAB */}
        <Tabs.Content value="suppressions" className="space-y-4">
          {canSteward && (
            <form
              className="glass-card p-5 space-y-4"
              onSubmit={(e) => {
                e.preventDefault();
                if (!supIdentifier.trim()) {
                  setSupErr("Enter an email, phone, PAN, or ID.");
                  return;
                }
                createSuppressionMutation.mutate();
              }}
            >
              <h2>Block a contact</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                <div className="space-y-1">
                  <label htmlFor="sup-id" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Email, phone, PAN, or ID
                  </label>
                  <input
                    id="sup-id"
                    type="text"
                    required
                    spellCheck={false}
                    value={supIdentifier}
                    onChange={(e) => setSupIdentifier(e.target.value)}
                    placeholder="optout@company.in"
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="sup-type" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Type
                  </label>
                  <select
                    id="sup-type"
                    value={supIdType}
                    onChange={(e) => setSupIdType(e.target.value as ComplianceIdentifierType)}
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  >
                    {IDENTIFIER_TYPES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="sup-channel" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Channel
                  </label>
                  <select
                    id="sup-channel"
                    value={supChannel}
                    onChange={(e) => setSupChannel(e.target.value as SuppressionChannel)}
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  >
                    {SUPPRESSION_CHANNELS.map((ch) => (
                      <option key={ch.value} value={ch.value}>
                        {ch.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <label htmlFor="sup-source" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                    Source
                  </label>
                  <input
                    id="sup-source"
                    type="text"
                    value={supSource}
                    onChange={(e) => setSupSource(e.target.value)}
                    className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
                  />
                </div>
              </div>
              <div aria-live="polite" className="text-xs">
                {supErr && <p className="text-[var(--color-status-danger)]">{supErr}</p>}
                {supMsg && <p className="text-[var(--color-status-observed)]">{supMsg}</p>}
              </div>
              <button
                type="submit"
                disabled={createSuppressionMutation.isPending}
                className="min-h-[40px] px-5 btn-primary text-sm"
              >
                {createSuppressionMutation.isPending ? "Blocking…" : "Block contact"}
              </button>
            </form>
          )}

          {suppressionsQuery.isLoading ? (
            <SkeletonRows />
          ) : suppressionsQuery.isError ? (
            <ErrorBanner
              message={suppressionsQuery.error instanceof Error ? suppressionsQuery.error.message : "Could not load blocked contacts."}
              onRetry={() => void suppressionsQuery.refetch()}
            />
          ) : (suppressionsQuery.data ?? []).length === 0 ? (
            <div className="glass-card p-6 text-sm text-[var(--color-text-secondary)]">
              No blocked contacts yet.
            </div>
          ) : (
            <div className="glass-card overflow-x-auto lg:overflow-x-visible">
              <table className="w-full text-left text-[14px]">
                <thead className="bg-[var(--color-surface-subtle)] border-b border-[var(--color-border-subtle)] text-[13px] text-[var(--color-text-secondary)]">
                  <tr>
                    <th className="p-3 font-medium">Hidden ID</th>
                    <th className="p-3 font-medium">Channel</th>
                    <th className="p-3 font-medium">Source</th>
                    <th className="p-3 font-medium">Blocked on</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border-subtle)]">
                  {(suppressionsQuery.data ?? []).map((s) => (
                    <tr key={s.suppressionId}>
                      <td className="p-3 font-mono">{s.identifierHash.slice(0, 12)}…</td>
                      <td className="p-3">{CHANNEL_LABELS[s.channel] ?? s.channel}</td>
                      <td className="p-3">{s.source}</td>
                      <td className="p-3">{formatDate(s.suppressedAt)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Tabs.Content>
      </Tabs.Root>

      <ComplianceDsrPanels canSteward={canSteward} />

      {/* Destructive Action Confirmation Dialog for Erasure Execution */}
      <Dialog.Root open={execTarget !== null} onOpenChange={(open) => !open && setExecTarget(null)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-[var(--color-overlay-scrim)]" />
          <Dialog.Content className="fixed z-50 top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[calc(100%-2rem)] max-w-md glass-card p-5 space-y-4">
            <div className="flex items-center justify-between gap-2 pb-2 border-b border-[var(--color-border-subtle)]">
              <Dialog.Title className="text-sm font-medium">Delete data for good?</Dialog.Title>
              <Dialog.Close asChild>
                <button
                  type="button"
                  aria-label="Close"
                  className="w-9 h-9 rounded-full glass-pill inline-flex items-center justify-center"
                >
                  <X className="w-4 h-4" strokeWidth={1.5} />
                </button>
              </Dialog.Close>
            </div>
            <Dialog.Description className="text-xs text-[var(--color-text-secondary)]">
              Type the exact email, phone, PAN, or ID again to be sure. This removes personal details from contacts and blocks future messages.
            </Dialog.Description>
            <form
              className="space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                if (!execTarget || !execIdentifier.trim()) {
                  setExecErr("Type the exact value to confirm.");
                  return;
                }
                executeErasureMutation.mutate({
                  jobId: execTarget.erasureJobId,
                  identifier: execIdentifier,
                });
              }}
            >
              <label htmlFor="confirm-erasure-id" className="block text-[14px] font-medium text-[var(--color-text-primary)]">
                Type again ({execTarget ? IDENTIFIER_TYPE_LABELS[execTarget.identifierType] ?? execTarget.identifierType : ""})
              </label>
              <input
                id="confirm-erasure-id"
                type="text"
                required
                autoFocus
                spellCheck={false}
                value={execIdentifier}
                onChange={(e) => setExecIdentifier(e.target.value)}
                className="w-full min-h-[42px] px-3.5 glass-input text-[14.5px]"
              />
              {execErr && (
                <p role="alert" className="text-xs text-[var(--color-status-danger)]">
                  {execErr}
                </p>
              )}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setExecTarget(null)}
                  className="min-h-[40px] px-4 rounded-full glass-pill text-xs font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={executeErasureMutation.isPending}
                  className="min-h-[40px] px-4 rounded-full bg-[var(--color-status-danger-bg)] border border-[var(--color-status-danger)]/50 text-[var(--color-status-danger)] text-xs font-medium"
                >
                  {executeErasureMutation.isPending ? "Deleting…" : "Yes, delete data"}
                </button>
              </div>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
