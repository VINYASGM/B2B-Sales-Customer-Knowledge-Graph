"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAppStore } from "@/components/AppStoreProvider";

function AuthCallbackInner() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const { handleOidcCallback } = useAppStore();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    handleOidcCallback({
      code: searchParams.get("code"),
      state: searchParams.get("state"),
      error: searchParams.get("error"),
      errorDescription: searchParams.get("error_description"),
    })
      .then(() => {
        if (active) router.replace("/");
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Authentication callback failed.");
        }
      });
    return () => {
      active = false;
    };
  }, [handleOidcCallback, router, searchParams]);

  if (error) {
    return (
      <div className="glass-card p-6 max-w-md mx-auto mt-12 space-y-3">
        <h1 className="text-lg font-medium text-white">Sign-In Failed</h1>
        <p role="alert" className="text-xs text-[var(--color-status-danger)]">
          {error}
        </p>
        <Link
          href="/"
          className="inline-flex items-center justify-center min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
        >
          Return to Account Hub
        </Link>
      </div>
    );
  }

  return (
    <div className="glass-card p-6 max-w-md mx-auto mt-12 text-sm text-[var(--color-text-secondary)]">
      Completing OIDC sign-in…
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Completing sign-in…</div>}>
      <AuthCallbackInner />
    </Suspense>
  );
}
