"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CloudOff, Mic, RefreshCw, Send } from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import {
  deleteFieldCapture,
  enqueueFieldCapture,
  listFieldCaptures,
  type QueuedFieldCaptureRow,
} from "@/lib/offline/db";
import type { FieldCaptureResult } from "@/types/domain";

export default function FieldCapturePage() {
  const { api, principal } = useAppStore();
  const tenantUserKey = principal ? `${principal.tenantId}:${principal.userId}` : "demo:local";

  const [noteBody, setNoteBody] = useState("");
  const [location, setLocation] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<FieldCaptureResult | null>(null);
  const [queued, setQueued] = useState<QueuedFieldCaptureRow[]>([]);

  const loadQueue = useCallback(async () => {
    const rows = await listFieldCaptures(tenantUserKey);
    setQueued(rows);
  }, [tenantUserKey]);

  const flushQueue = useCallback(async () => {
    const rows = await listFieldCaptures(tenantUserKey);
    if (rows.length === 0) return;
    setSyncing(true);
    setError(null);
    let synced = 0;
    try {
      for (const row of rows) {
        const res = await api.submitFieldCapture({
          captureId: row.captureId,
          body: row.body,
          location: row.location,
        });
        await deleteFieldCapture(row.id);
        setLastResult(res);
        synced += 1;
      }
      setStatusMessage(`Sent ${synced} saved note${synced === 1 ? "" : "s"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send yet. Your notes are still saved.");
    } finally {
      setSyncing(false);
      await loadQueue();
    }
  }, [api, loadQueue, tenantUserKey]);

  useEffect(() => {
    void loadQueue();
    const onOnline = () => {
      void flushQueue();
    };
    window.addEventListener("online", onOnline);
    return () => window.removeEventListener("online", onOnline);
  }, [flushQueue, loadQueue]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = noteBody.trim();
    if (!trimmed) {
      setError("Type a note first.");
      return;
    }
    const captureId = `fc-${Date.now()}`;
    const trimmedLoc = location.trim() || undefined;
    setSubmitting(true);
    setError(null);
    setStatusMessage(null);

    try {
      if (typeof navigator !== "undefined" && !navigator.onLine) {
        await enqueueFieldCapture(tenantUserKey, { captureId, body: trimmed, location: trimmedLoc });
        setNoteBody("");
        setStatusMessage("Saved on this device. We will send it when you are back online.");
        await loadQueue();
        return;
      }
      const res = await api.submitFieldCapture({ captureId, body: trimmed, location: trimmedLoc });
      setLastResult(res);
      setNoteBody("");
      setStatusMessage("Note saved.");
    } catch (err) {
      await enqueueFieldCapture(tenantUserKey, { captureId, body: trimmed, location: trimmedLoc });
      setNoteBody("");
      setStatusMessage(
        err instanceof Error
          ? `Could not reach the server (${err.message}). Saved on this device for later.`
          : "Saved on this device for later."
      );
      await loadQueue();
    } finally {
      setSubmitting(false);
    }
  };

  const handleVoiceHint = () => {
    const win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onerror: () => void;
        start: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onerror: () => void;
        start: () => void;
      };
    };
    const Ctor = win.SpeechRecognition ?? win.webkitSpeechRecognition;
    if (!Ctor) {
      setError("Voice typing is not available here. Type or use your phone mic instead.");
      return;
    }
    setError(null);
    const rec = new Ctor();
    rec.lang = "en-IN";
    rec.onresult = (ev) => {
      const text = ev.results?.[0]?.[0]?.transcript;
      if (text) {
        setNoteBody((prev) => (prev ? `${prev} ${text}` : text));
      }
    };
    rec.onerror = () => setError("Voice stopped. Please keep typing.");
    rec.start();
  };

  return (
    <div className="space-y-5 max-w-[1120px]">
      <header>
        <h1 className="text-[var(--color-text-primary)]">Field notes</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)] max-w-[68ch]">
          Quick notes from visits or trade shows. We pull out emails, phones, GSTINs, and part counts. Works offline and clears when you sign out.
        </p>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,0.85fr)] gap-5 items-start">
        <form onSubmit={handleSubmit} className="glass-card p-5 space-y-4">
          <h2 className="text-[16px] font-semibold pb-2 border-b border-[var(--color-border-subtle)]">
            Capture a visit note
          </h2>

          <div className="space-y-1.5">
            <label htmlFor="fc-location" className="block text-[13px] font-medium text-[var(--color-text-primary)]">
              Place or booth <span className="font-normal text-[var(--color-text-secondary)]">(optional)</span>
            </label>
            <input
              id="fc-location"
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Example: Elecrama Hall 4 or Peenya Plant 2"
              className="w-full min-h-[40px] px-3.5 glass-input text-sm"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="fc-body" className="block text-[13px] font-medium text-[var(--color-text-primary)]">
              Your note
            </label>
            <textarea
              id="fc-body"
              rows={7}
              value={noteBody}
              onChange={(e) => setNoteBody(e.target.value)}
              placeholder="Example: Met Deepa rao@oem.in +91 98450 12345. Wants 5 ORIN-NANO."
              className="w-full p-3.5 glass-input text-sm leading-relaxed"
            />
          </div>

          {error && (
            <p role="alert" className="text-[13px] text-[var(--color-status-danger)]">
              {error}
            </p>
          )}
          {statusMessage && (
            <p role="status" className="text-[13px] text-[var(--color-status-observed)]">
              {statusMessage}
            </p>
          )}

          <div className="pt-2 border-t border-[var(--color-border-subtle)] flex flex-wrap gap-2.5">
            <button
              type="submit"
              disabled={submitting}
              className="min-h-[40px] px-5 btn-primary inline-flex items-center gap-2 text-sm disabled:opacity-60"
            >
              <Send className="w-4 h-4" strokeWidth={1.6} />
              <span>{submitting ? "Saving…" : "Save note"}</span>
            </button>
            <button
              type="button"
              onClick={handleVoiceHint}
              className="min-h-[40px] px-4 btn-secondary inline-flex items-center gap-2 text-sm"
            >
              <Mic className="w-4 h-4" strokeWidth={1.6} />
              <span>Speak note</span>
            </button>
          </div>
        </form>

        <div className="space-y-4">
          {lastResult && (
            <section aria-labelledby="fc-parsed-heading" className="glass-card p-5 space-y-2.5 text-[13px]">
              <h2 id="fc-parsed-heading" className="text-[15px] font-semibold">
                What we found in your note
              </h2>
              <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                {lastResult.episodeId} · type: {lastResult.messageKind}
                {lastResult.activeFire ? " · URGENT ISSUE FOUND" : ""}
              </div>
              <dl className="divide-y divide-[var(--color-border-subtle)] pt-1">
                <div className="py-2 flex justify-between gap-3">
                  <dt className="text-[var(--color-text-secondary)]">GSTINs</dt>
                  <dd className="font-mono text-right">{lastResult.gstins.length ? lastResult.gstins.join(", ") : "None"}</dd>
                </div>
                <div className="py-2 flex justify-between gap-3">
                  <dt className="text-[var(--color-text-secondary)]">Emails</dt>
                  <dd className="font-mono text-right break-all">{lastResult.emails.length ? lastResult.emails.join(", ") : "None"}</dd>
                </div>
                <div className="py-2 flex justify-between gap-3">
                  <dt className="text-[var(--color-text-secondary)]">Phones</dt>
                  <dd className="font-mono text-right">{lastResult.phones.length ? lastResult.phones.join(", ") : "None"}</dd>
                </div>
                <div className="py-2 flex justify-between gap-3">
                  <dt className="text-[var(--color-text-secondary)]">Parts</dt>
                  <dd className="font-mono text-right">
                    {lastResult.bomItems.length
                      ? lastResult.bomItems.map((b) => `${b.part_number}×${b.quantity}`).join(", ")
                      : "None"}
                  </dd>
                </div>
              </dl>
            </section>
          )}

          <section aria-labelledby="fc-queue-heading" className="glass-card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-[var(--color-border-subtle)] flex items-center justify-between gap-2">
              <h2 id="fc-queue-heading" className="text-[15px] font-semibold inline-flex items-center gap-2">
                <CloudOff className="w-4 h-4 text-[var(--color-text-secondary)]" strokeWidth={1.6} />
                <span>Waiting to send ({queued.length})</span>
              </h2>
              <button
                type="button"
                disabled={syncing || queued.length === 0}
                onClick={() => void flushQueue()}
                className="min-h-[34px] px-3 btn-secondary inline-flex items-center gap-1.5 text-xs disabled:opacity-50"
              >
                <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.6} />
                <span>{syncing ? "Sending…" : "Send now"}</span>
              </button>
            </div>
            <div className="p-5">
              {queued.length === 0 ? (
                <p className="text-[13px] text-[var(--color-text-secondary)]">All notes are sent.</p>
              ) : (
                <ul className="divide-y divide-[var(--color-border-subtle)] text-[13px]">
                  {queued.map((item) => (
                    <li key={item.id} className="py-3 first:pt-0 last:pb-0 space-y-1">
                      <div className="text-xs font-mono text-[var(--color-text-secondary)]">
                        {item.captureId} {item.location ? `· ${item.location}` : ""}
                      </div>
                      <p>{item.body}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
