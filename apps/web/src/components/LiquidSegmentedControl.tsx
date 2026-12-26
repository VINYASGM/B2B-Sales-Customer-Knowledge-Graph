"use client";

import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";

export interface SegmentedOption<T extends string> {
  id: T;
  label: string;
}

interface LiquidSegmentedControlProps<T extends string> {
  options: readonly SegmentedOption<T>[];
  value: T;
  onChange: (value: T) => void;
  ariaLabel: string;
  size?: "sm" | "md";
}

export function LiquidSegmentedControl<T extends string>({
  options,
  value,
  onChange,
  ariaLabel,
  size = "md",
}: LiquidSegmentedControlProps<T>) {
  const containerRef = useRef<HTMLDivElement>(null);
  const buttonRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const [indicator, setIndicator] = useState<{ left: number; width: number; ready: boolean }>({
    left: 0,
    width: 0,
    ready: false,
  });

  const measure = useCallback(() => {
    const activeBtn = buttonRefs.current[value];
    if (!activeBtn) return;
    setIndicator({
      left: activeBtn.offsetLeft,
      width: activeBtn.offsetWidth,
      ready: true,
    });
  }, [value]);

  useLayoutEffect(() => {
    measure();
  }, [measure, options]);

  useEffect(() => {
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure]);

  const heightCls = size === "sm" ? "min-h-[34px] px-3.5 text-xs" : "min-h-[38px] px-4 text-sm";

  return (
    <div
      ref={containerRef}
      role="group"
      aria-label={ariaLabel}
      className="liquid-glass-track relative inline-flex flex-wrap items-center gap-1 p-1.5 rounded-full"
    >
      {/* Sliding Liquid Glass Pill */}
      {indicator.ready && (
        <span
          aria-hidden="true"
          className="liquid-glass-thumb pointer-events-none absolute top-1.5 bottom-1.5 left-0 rounded-full"
          style={{
            width: `${indicator.width}px`,
            transform: `translate3d(${indicator.left}px, 0, 0)`,
          }}
        />
      )}

      {options.map((opt) => {
        const active = opt.id === value;
        return (
          <button
            key={opt.id}
            ref={(el) => {
              buttonRefs.current[opt.id] = el;
            }}
            type="button"
            onClick={() => onChange(opt.id)}
            aria-pressed={active}
            className={`relative z-10 ${heightCls} rounded-full font-medium whitespace-nowrap transition-colors duration-150 ${
              active
                ? "text-[var(--color-text-on-action)]"
                : "text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)] hover:bg-white/25 dark:hover:bg-white/10"
            }`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
