import React from "react";
import type { EpistemicKind } from "@/types/domain";

export function EpistemicBadge({ kind }: { kind: EpistemicKind }) {
  const isObserved = kind === "OBSERVED_FACT";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-md border text-[13px] font-medium ${
        isObserved
          ? "bg-[var(--color-status-observed-bg)] text-[var(--color-status-observed)] border-[var(--color-status-observed)]/25"
          : "bg-[var(--color-status-inference-bg)] text-[var(--color-status-inference)] border-[var(--color-status-inference)]/25"
      }`}
    >
      {isObserved ? "Source fact" : "AI guess"}
    </span>
  );
}
