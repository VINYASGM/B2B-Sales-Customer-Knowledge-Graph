import Dexie, { type Table } from "dexie";
import type { AccountRecord, FlaggedIssue } from "@/types/domain";

export const BRIEF_TTL_MS = 15 * 60 * 1000; // 15 minutes DPDP-safe TTL

export interface CachedBriefRow {
  id: string;
  tenantUserKey: string;
  account: AccountRecord;
  cachedAt: number;
  expiresAt: number;
}

export interface QueuedFlagRow {
  id: string;
  tenantUserKey: string;
  payload: Omit<FlaggedIssue, "id" | "reportedAt" | "status">;
  createdAt: number;
}

export interface QueuedFieldCaptureRow {
  id: string;
  tenantUserKey: string;
  captureId: string;
  body: string;
  location?: string;
  createdAt: number;
}

class CkgOfflineDatabase extends Dexie {
  briefs!: Table<CachedBriefRow, string>;
  queuedFlags!: Table<QueuedFlagRow, string>;
  fieldCaptures!: Table<QueuedFieldCaptureRow, string>;

  constructor() {
    super("ckg_offline_v1");
    this.version(1).stores({
      briefs: "id, tenantUserKey, expiresAt",
      queuedFlags: "id, tenantUserKey, createdAt",
    });
    this.version(2).stores({
      briefs: "id, tenantUserKey, expiresAt",
      queuedFlags: "id, tenantUserKey, createdAt",
      fieldCaptures: "id, tenantUserKey, createdAt",
    });
  }
}

let dbInstance: CkgOfflineDatabase | null = null;

function getDb(): CkgOfflineDatabase | null {
  if (typeof window === "undefined" || typeof indexedDB === "undefined") {
    return null;
  }
  if (!dbInstance) {
    dbInstance = new CkgOfflineDatabase();
  }
  return dbInstance;
}

export async function cacheAccountBrief(
  tenantUserKey: string,
  account: AccountRecord,
  ttlMs = BRIEF_TTL_MS
): Promise<void> {
  const db = getDb();
  if (!db) return;
  const now = Date.now();
  await db.briefs.put({
    id: `${tenantUserKey}:${account.id}`,
    tenantUserKey,
    account,
    cachedAt: now,
    expiresAt: now + ttlMs,
  });
}

export async function getCachedAccountBrief(
  tenantUserKey: string,
  accountId: string
): Promise<AccountRecord | null> {
  const db = getDb();
  if (!db) return null;
  const key = `${tenantUserKey}:${accountId}`;
  const row = await db.briefs.get(key);
  if (!row) return null;
  if (Date.now() > row.expiresAt) {
    await db.briefs.delete(key);
    return null;
  }
  return row.account;
}

export async function enqueueOfflineFlag(
  tenantUserKey: string,
  payload: Omit<FlaggedIssue, "id" | "reportedAt" | "status">
): Promise<void> {
  const db = getDb();
  if (!db) return;
  await db.queuedFlags.put({
    id: `qflag-${Date.now()}`,
    tenantUserKey,
    payload,
    createdAt: Date.now(),
  });
}

export async function enqueueFieldCapture(
  tenantUserKey: string,
  capture: { captureId: string; body: string; location?: string }
): Promise<void> {
  const db = getDb();
  if (!db) return;
  await db.fieldCaptures.put({
    id: `${tenantUserKey}:${capture.captureId}`,
    tenantUserKey,
    captureId: capture.captureId,
    body: capture.body,
    location: capture.location,
    createdAt: Date.now(),
  });
}

export async function listFieldCaptures(
  tenantUserKey: string
): Promise<QueuedFieldCaptureRow[]> {
  const db = getDb();
  if (!db) return [];
  return db.fieldCaptures.where("tenantUserKey").equals(tenantUserKey).toArray();
}

export async function deleteFieldCapture(id: string): Promise<void> {
  const db = getDb();
  if (!db) return;
  await db.fieldCaptures.delete(id);
}

export async function purgeTenantUserCache(tenantUserKey: string): Promise<void> {
  const db = getDb();
  if (!db) return;
  await db.transaction("rw", db.briefs, db.queuedFlags, db.fieldCaptures, async () => {
    await db.briefs.where("tenantUserKey").equals(tenantUserKey).delete();
    await db.queuedFlags.where("tenantUserKey").equals(tenantUserKey).delete();
    await db.fieldCaptures.where("tenantUserKey").equals(tenantUserKey).delete();
  });
}

/**
 * Mandatory instant purge on logout or 401/403 (SCIM offboarding safety per ADR-0010).
 */
export async function purgeAllOfflineData(): Promise<void> {
  const db = getDb();
  if (!db) return;
  await db.transaction("rw", db.briefs, db.queuedFlags, db.fieldCaptures, async () => {
    await db.briefs.clear();
    await db.queuedFlags.clear();
    await db.fieldCaptures.clear();
  });
}
