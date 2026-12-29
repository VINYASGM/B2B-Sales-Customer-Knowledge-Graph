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
          setError(err instanceof Error ? err.message : "Sign-in did not finish. Try again.");
        }
      });
    return () => {
      active = false;
    };
  }, [handleOidcCallback, router, searchParams]);

  if (error) {
    return (
      <div className="glass-card p-7 max-w-md mx-auto mt-14 space-y-3.5">
        <h1 className="text-[20px] font-semibold text-[var(--color-text-primary)]">Could not sign in</h1>
        <p role="alert" className="text-sm text-[var(--color-status-danger)]">
          {error}
        </p>
        <Link
          href="/"
          className="inline-flex items-center justify-center min-h-[40px] px-5 btn-primary text-sm"
        >
          Back to accounts
        </Link>
      </div>
    );
  }

  return (
    <div className="glass-card p-6 max-w-md mx-auto mt-12 text-sm text-[var(--color-text-secondary)]">
      Signing you in…
    </div>
  );
}

export default function AuthCallbackPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Signing you in…</div>}>
      <AuthCallbackInner />
    </Suspense>
  );
}
