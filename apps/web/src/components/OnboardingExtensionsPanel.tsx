"use client";

import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Download, Plus, Zap } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";

function downloadBlob(filename: string, text: string, mime: string) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function OnboardingExtensionsPanel() {
  const { api, accounts, refreshAll } = useAppStore();
  const qc = useQueryClient();

  const [typeKey, setTypeKey] = useState("distributor_contract");
  const [displayName, setDisplayName] = useState("Distributor Contract");
  const [fieldsCsv, setFieldsCsv] = useState("region:string,annualTargetInr:number,active:boolean");
  const [typeMsg, setTypeMsg] = useState<string | null>(null);
  const [typeErr, setTypeErr] = useState<string | null>(null);

  const [evAccountId, setEvAccountId] = useState(accounts[0]?.id ?? "bajaj-precision-robotics");
  const [evSku, setEvSku] = useState("SRV-48V-2KW");
  const [evQty, setEvQty] = useState("5");
  const [evDate, setEvDate] = useState("2026-12-28");
  const [evMsg, setEvMsg] = useState<string | null>(null);
  const [evErr, setEvErr] = useState<string | null>(null);

  const typesQuery = useQuery({
    queryKey: ["entity-types"],
    queryFn: ({ signal }) => api.listEntityTypes(signal),
  });

  const registerTypeMut = useMutation({
    mutationFn: () => {
      const fieldsSchema: Record<string, "string" | "number" | "boolean" | "date" | "string_list"> = {};
      for (const pair of fieldsCsv.split(",")) {
        const [rawK, rawV] = pair.split(":").map((s) => s.trim());
        if (!rawK) continue;
        const allowed = ["string", "number", "boolean", "date", "string_list"] as const;
        const fType = allowed.includes(rawV as (typeof allowed)[number])
          ? (rawV as (typeof allowed)[number])
          : "string";
        fieldsSchema[rawK] = fType;
      }
      return api.registerEntityType({
        typeKey: typeKey.trim(),
        displayName: displayName.trim(),
        description: `Custom business entity ${displayName.trim()}`,
        fieldsSchema,
        classification: "business",
      });
    },
    onSuccess: async (saved) => {
      setTypeErr(null);
      setTypeMsg(`Registered custom type '${saved.typeKey}' without any DB migration.`);
      await qc.invalidateQueries({ queryKey: ["entity-types"] });
    },
    onError: (err) => setTypeErr(err instanceof Error ? err.message : "Could not register type."),
  });

  const pushOrderMut = useMutation({
    mutationFn: () => {
      const target = accounts.find((a) => a.id === evAccountId);
      const gstin = target?.hierarchy.gstin ?? "27AABCB4821K1Z4";
      const addr = target?.addresses?.[0] ?? {
        street: "Plot 10, Bhosari MIDC",
        city: "Pune",
        district: "Pune",
        state: "Maharashtra",
        stateCode: "27",
        pinCode: "411026",
        addressKind: "shipping",
      };
      const qty = Math.max(1, Number(evQty) || 1);
      const unitPrice = 24500;
      return api.ingestEvent([
        {
          eventKind: "order",
          accountId: evAccountId,
          payload: {
            orderId: `ORD-LIVE-${Date.now().toString().slice(-4)}`,
            orderDate: evDate,
            invoiceGstin: gstin,
            billingAddress: addr,
            shippingAddress: addr,
            lineItems: [
              {
                sku: evSku.trim(),
                productName: "Incremental Servo Drive Order",
                productCategory: "Servo Drives",
                hsnCode: "8501",
                quantity: qty,
                unitPriceInr: unitPrice,
                lineValueInr: qty * unitPrice,
              },
            ],
            totalValueInr: qty * unitPrice,
          },
        },
      ]);
    },
    onSuccess: async (res) => {
      setEvErr(null);
      const row = res.ingested[0];
      setEvMsg(
        `Appended order live (validFrom=${String(row?.validFrom ?? evDate)}, ingestedAt=${String(row?.ingestedAt ?? "now")}).`
      );
      await refreshAll();
      await qc.invalidateQueries({ queryKey: ["account-brief", evAccountId] });
    },
    onError: (err) => setEvErr(err instanceof Error ? err.message : "Event append failed."),
  });

  const handleDownloadSynthetic = async () => {
    try {
      const body = await api.downloadSyntheticBundle();
      downloadBlob("synthetic_b2b_bundle.json", body, "application/json");
    } catch (err) {
      setTypeErr(err instanceof Error ? err.message : "Download failed.");
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <section className="glass-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-[15.5px] font-semibold flex items-center gap-2">
            <Plus className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
            <span>Add custom data type</span>
          </h2>
          <button
            type="button"
            onClick={() => void handleDownloadSynthetic()}
            className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-xs"
          >
            <Download className="w-3.5 h-3.5" strokeWidth={1.6} />
            <span>Synthetic dataset JSON</span>
          </button>
        </div>
        <p className="text-xs text-[var(--color-text-secondary)]">
          Extend the graph with new business types (e.g. certifications, contracts, trade shows) without schema migrations.
        </p>
        <div className="space-y-2.5 text-xs">
          <input
            type="text"
            value={typeKey}
            onChange={(e) => setTypeKey(e.target.value)}
            placeholder="type_key (snake_case)"
            className="w-full min-h-[38px] px-3 glass-input font-mono text-xs"
          />
          <input
            type="text"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            placeholder="Display name"
            className="w-full min-h-[38px] px-3 glass-input text-xs"
          />
          <input
            type="text"
            value={fieldsCsv}
            onChange={(e) => setFieldsCsv(e.target.value)}
            placeholder="field:string,count:number,active:boolean"
            className="w-full min-h-[38px] px-3 glass-input font-mono text-xs"
          />
          <button
            type="button"
            disabled={registerTypeMut.isPending}
            onClick={() => registerTypeMut.mutate()}
            className="min-h-[38px] px-4 btn-primary text-xs"
          >
            {registerTypeMut.isPending ? "Registering…" : "Register type"}
          </button>
          {typeMsg && (
            <p className="text-[var(--color-status-observed)] inline-flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>{typeMsg}</span>
            </p>
          )}
          {typeErr && <p className="text-[var(--color-status-danger)]">{typeErr}</p>}
          {(typesQuery.data ?? []).length > 0 && (
            <div className="pt-2 border-t border-[var(--color-border-subtle)] flex flex-wrap gap-1.5">
              {(typesQuery.data ?? []).map((t) => (
                <span key={t.typeKey} className="font-mono px-2 py-0.5 rounded bg-[var(--color-surface-subtle)] border border-[var(--color-border-frosted)]">
                  {t.typeKey}
                </span>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="glass-card p-5 space-y-3">
        <h2 className="text-[15.5px] font-semibold flex items-center gap-2">
          <Zap className="w-4 h-4 text-[var(--color-accent-teal)]" strokeWidth={1.6} />
          <span>Push single order event</span>
        </h2>
        <p className="text-xs text-[var(--color-text-secondary)]">
          Append one new order without rebuilding the graph. Tracks event date (<span className="font-mono">validFrom</span>) separately from ingestion time (<span className="font-mono">ingestedAt</span>).
        </p>
        <div className="space-y-2.5 text-xs">
          <select
            value={evAccountId}
            onChange={(e) => setEvAccountId(e.target.value)}
            className="w-full min-h-[38px] px-3 glass-input text-xs"
          >
            {accounts.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <div className="grid grid-cols-3 gap-2">
            <input
              type="text"
              value={evSku}
              onChange={(e) => setEvSku(e.target.value)}
              placeholder="SKU"
              className="min-h-[38px] px-3 glass-input font-mono text-xs"
            />
            <input
              type="number"
              min={1}
              value={evQty}
              onChange={(e) => setEvQty(e.target.value)}
              placeholder="Qty"
              className="min-h-[38px] px-3 glass-input font-mono text-xs"
            />
            <input
              type="date"
              value={evDate}
              onChange={(e) => setEvDate(e.target.value)}
              className="min-h-[38px] px-3 glass-input font-mono text-xs"
            />
          </div>
          <button
            type="button"
            disabled={pushOrderMut.isPending}
            onClick={() => pushOrderMut.mutate()}
            className="min-h-[38px] px-4 btn-primary text-xs"
          >
            {pushOrderMut.isPending ? "Appending…" : "Append event"}
          </button>
          {evMsg && (
            <p className="text-[var(--color-status-observed)] inline-flex items-center gap-1">
              <CheckCircle2 className="w-3.5 h-3.5" strokeWidth={1.6} />
              <span>{evMsg}</span>
            </p>
          )}
          {evErr && <p className="text-[var(--color-status-danger)]">{evErr}</p>}
        </div>
      </section>
    </div>
  );
}
