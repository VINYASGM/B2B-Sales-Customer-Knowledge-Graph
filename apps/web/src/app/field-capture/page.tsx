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
    <div className="space-y-6 max-w-2xl">
      <div>
        <h1 className="text-[var(--color-text-primary)]">Field notes</h1>
        <p className="mt-1 text-sm text-[var(--color-text-secondary)]">
          Quick notes from visits or trade shows. We pull out emails, phones, GSTINs, and part counts. Works offline and clears when you sign out.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="glass-card p-5 space-y-4">
        <div className="space-y-1.5">
          <label htmlFor="fc-location" className="text-xs font-medium text-[var(--color-text-secondary)]">
            Place or booth (optional)
          </label>
          <input
            id="fc-location"
            type="text"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="Example: Elecrama Hall 4 or Peenya Plant 2"
            className="w-full min-h-[44px] px-3.5 glass-input text-sm"
          />
        </div>

        <div className="space-y-1.5">
          <label htmlFor="fc-body" className="text-xs font-medium text-[var(--color-text-secondary)]">
            Your note
          </label>
          <textarea
            id="fc-body"
            rows={4}
            value={noteBody}
            onChange={(e) => setNoteBody(e.target.value)}
            placeholder="Example: Met Deepa rao@oem.in +91 98450 12345. Wants 5 ORIN-NANO."
            className="w-full p-3.5 glass-input text-sm"
          />
        </div>

        {error && (
          <p role="alert" className="text-xs text-[var(--color-status-danger)]">
            {error}
          </p>
        )}
        {statusMessage && (
          <p role="status" className="text-xs text-[var(--color-status-observed)]">
            {statusMessage}
          </p>
        )}

        <div className="flex flex-wrap gap-2.5">
          <button
            type="submit"
            disabled={submitting}
            className="min-h-[44px] px-5 inline-flex items-center gap-2 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium hover:opacity-90 disabled:opacity-60"
          >
            <Send className="w-4 h-4" strokeWidth={1.5} />
            <span>{submitting ? "Saving…" : "Save note"}</span>
          </button>
          <button
            type="button"
            onClick={handleVoiceHint}
            className="min-h-[44px] px-4 inline-flex items-center gap-2 glass-pill text-sm font-medium hover:bg-[var(--color-surface-raised)]"
          >
            <Mic className="w-4 h-4" strokeWidth={1.5} />
            <span>Speak note</span>
          </button>
        </div>
      </form>

      {lastResult && (
        <section aria-labelledby="fc-parsed-heading" className="glass-card p-5 space-y-2 text-xs">
          <h2 id="fc-parsed-heading" className="text-sm font-medium">
            What we found in your note
          </h2>
          <div className="font-mono text-[var(--color-text-secondary)]">
            {lastResult.episodeId} · type: {lastResult.messageKind}
            {lastResult.activeFire ? " · URGENT ISSUE FOUND" : ""}
          </div>
          <div>GSTINs: {lastResult.gstins.length ? lastResult.gstins.join(", ") : "None"}</div>
          <div>Emails: {lastResult.emails.length ? lastResult.emails.join(", ") : "None"}</div>
          <div>Phones: {lastResult.phones.length ? lastResult.phones.join(", ") : "None"}</div>
          <div>
            Parts:{" "}
            {lastResult.bomItems.length
              ? lastResult.bomItems.map((b) => `${b.part_number}×${b.quantity}`).join(", ")
              : "None"}
          </div>
        </section>
      )}

      <section aria-labelledby="fc-queue-heading" className="glass-card p-5 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <h2 id="fc-queue-heading" className="text-sm font-medium inline-flex items-center gap-2">
            <CloudOff className="w-4 h-4" strokeWidth={1.5} />
            <span>Waiting to send ({queued.length})</span>
          </h2>
          <button
            type="button"
            disabled={syncing || queued.length === 0}
            onClick={() => void flushQueue()}
            className="min-h-[40px] px-4 glass-pill inline-flex items-center gap-1.5 text-xs font-medium disabled:opacity-50"
          >
            <RefreshCw className="w-3.5 h-3.5" strokeWidth={1.5} />
            <span>{syncing ? "Sending…" : "Send now"}</span>
          </button>
        </div>
        {queued.length === 0 ? (
          <p className="text-xs text-[var(--color-text-secondary)]">All notes are sent.</p>
        ) : (
          <ul className="divide-y divide-[var(--color-border-subtle)] text-xs">
            {queued.map((item) => (
              <li key={item.id} className="py-2.5 space-y-1">
                <div className="font-mono text-[var(--color-text-secondary)]">
                  {item.captureId} {item.location ? `· ${item.location}` : ""}
                </div>
                <p>{item.body}</p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
