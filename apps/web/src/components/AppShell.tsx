"use client";

import React, { useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import * as Dialog from "@radix-ui/react-dialog";
import {
  Activity,
  Building2,
  Compass,
  LayoutGrid,
  Mic,
  Moon,
  Network,
  Scale,
  Search,
  ShieldCheck,
  Sun,
  UploadCloud,
  X,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { isDevStubAuthEnabled } from "@/lib/auth/oidc";

const NAV_ITEMS = [
  { href: "/", label: "Accounts", icon: Building2 },
  { href: "/graph", label: "Knowledge Graph", icon: Network },
  { href: "/territory", label: "Regions", icon: Compass },
  { href: "/whitespace", label: "Sales gaps", icon: LayoutGrid },
  { href: "/signals", label: "Alerts", icon: Activity },
  { href: "/stewardship", label: "Fix data", icon: ShieldCheck },
  { href: "/onboarding", label: "Import", icon: UploadCloud },
  { href: "/field-capture", label: "Notes", icon: Mic },
  { href: "/compliance", label: "Privacy", icon: Scale },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    accounts,
    signals,
    matches,
    flags,
    theme,
    toggleTheme,
    searchOpen,
    setSearchOpen,
    authStatus,
    principal,
    authError,
    isDemoMode,
    login,
    loginWithDevStub,
    logoutAndPurge,
  } = useAppStore();
  const [quickQuery, setQuickQuery] = useState("");

  const pendingStewardship =
    matches.filter((m) => m.status === "pending").length +
    flags.filter((f) => f.status === "open").length;
  const actionableSignals = signals.filter((s) => s.actionable).length;

  const filteredAccounts = useMemo(() => {
    const q = quickQuery.trim().toLowerCase();
    if (!q) return accounts;
    return accounts.filter(
      (a) =>
        a.name.toLowerCase().includes(q) ||
        a.hierarchy.pan.toLowerCase().includes(q) ||
        a.hierarchy.gstin.toLowerCase().includes(q) ||
        a.region.toLowerCase().includes(q)
    );
  }, [accounts, quickQuery]);

  const isActive = useCallback(
    (href: string) =>
      href === "/"
        ? pathname === "/" || pathname.startsWith("/accounts")
        : pathname.startsWith(href),
    [pathname]
  );

  const navItemRefs = useRef<Record<string, HTMLAnchorElement | null>>({});
  const [navPill, setNavPill] = useState<{ top: number; height: number; ready: boolean }>({
    top: 0,
    height: 0,
    ready: false,
  });

  useLayoutEffect(() => {
    const activeItem = NAV_ITEMS.find((item) => isActive(item.href));
    const el = activeItem ? navItemRefs.current[activeItem.href] : null;
    if (!el) return;
    setNavPill({ top: el.offsetTop, height: el.offsetHeight, ready: true });
  }, [isActive]);

  return (
    <div className="min-h-[100svh] flex flex-col lg:flex-row text-[var(--color-text-primary)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-full focus:bg-[var(--color-action-primary)] focus:text-[var(--color-text-on-action)] focus:font-medium"
      >
        Skip to main area
      </a>

      {/* Desktop Left Frosted Glass Rail */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:shrink-0 lg:m-4 lg:mr-0 glass-card bg-[var(--color-surface-sidebar)] overflow-hidden">
        <div className="p-5 border-b border-[var(--color-border-subtle)]">
          <div className="flex items-center justify-between gap-2">
            <Link href="/" className="flex items-center gap-2.5 font-medium text-sm tracking-tight min-w-0">
              <span
                aria-hidden="true"
                className="w-2.5 h-2.5 rounded-full shrink-0"
                style={{ backgroundColor: "var(--color-brand-spot)" }}
              />
              <span className="truncate">Customer Hub</span>
            </Link>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Use dark mode" : "Use light mode"}
              className="w-9 h-9 rounded-full inline-flex items-center justify-center bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] hover:opacity-90 shrink-0"
            >
              {theme === "light" ? (
                <Moon className="w-4 h-4" strokeWidth={1.5} />
              ) : (
                <Sun className="w-4 h-4" strokeWidth={1.5} />
              )}
            </button>
          </div>
          <p className="mt-1.5 text-xs text-[var(--color-text-secondary)]">
            Safe mode · Works offline
          </p>
          {principal ? (
            <div className="mt-2 pt-2 border-t border-[var(--color-border-subtle)] flex items-center justify-between gap-2 text-xs text-[var(--color-text-secondary)]">
              <span className="truncate" title={`${principal.tenantId}:${principal.userId}`}>
                {principal.userId} ({principal.tenantId})
              </span>
              <button
                type="button"
                onClick={() => void logoutAndPurge()}
                className="underline hover:text-[var(--color-text-primary)] shrink-0"
              >
                Sign out
              </button>
            </div>
          ) : null}
        </div>

        <div className="p-4">
          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            className="w-full min-h-[42px] px-3.5 flex items-center justify-between gap-2 glass-input text-xs text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]"
          >
            <span className="inline-flex items-center gap-2 truncate">
              <Search className="w-4 h-4 shrink-0" strokeWidth={1.5} />
              <span className="truncate">Find account or PAN…</span>
            </span>
            <kbd className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-[var(--color-surface-raised)] border border-[var(--color-border-subtle)]">
              ⌘K
            </kbd>
          </button>
        </div>

        <nav aria-label="Main menu" className="relative flex-1 px-3 py-1 space-y-1">
          {navPill.ready && (
            <span
              aria-hidden="true"
              className="liquid-glass-nav-pill pointer-events-none absolute left-3 right-3 top-0 rounded-full"
              style={{
                height: `${navPill.height}px`,
                transform: `translate3d(0, ${navPill.top}px, 0)`,
              }}
            >
              <span className="absolute left-2.5 top-1/2 -translate-y-1/2 w-1 h-4 rounded-full bg-[var(--color-action-primary)]" />
            </span>
          )}
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = isActive(item.href);
            const badge =
              item.href === "/stewardship"
                ? pendingStewardship
                : item.href === "/signals"
                ? actionableSignals
                : 0;

            return (
              <Link
                key={item.href}
                ref={(el) => {
                  navItemRefs.current[item.href] = el;
                }}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`relative z-10 min-h-[44px] px-4 rounded-full flex items-center justify-between text-sm transition-colors ${
                  active
                    ? "font-medium text-[var(--color-text-primary)]"
                    : "text-[var(--color-text-secondary)] hover:bg-[var(--color-surface-interactive)] hover:text-[var(--color-text-primary)]"
                }`}
              >
                <span className="inline-flex items-center gap-2.5 pl-2">
                  <Icon className="w-4 h-4 shrink-0" strokeWidth={1.5} />
                  <span>{item.label}</span>
                </span>
                {badge > 0 && (
                  <span className="text-[11px] font-mono tabular-nums px-2 py-0.5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)]">
                    {badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 m-3 rounded-2xl bg-[var(--color-surface-subtle)] border border-[var(--color-border-subtle)] text-xs">
          <div className="font-medium text-[var(--color-text-primary)]">Rohan Deshmukh</div>
          <div className="text-[var(--color-text-secondary)] mt-0.5">
            Sales · West & South India
          </div>
        </div>
      </aside>

      {/* Mobile Sticky Frosted Header */}
      <header className="lg:hidden sticky top-0 z-30 h-14 px-4 flex items-center justify-between gap-2 glass-panel border-b border-[var(--color-border-frosted)]">
        <Link href="/" className="flex items-center gap-2 font-medium text-sm truncate min-w-0">
          <span
            aria-hidden="true"
            className="w-2.5 h-2.5 rounded-full shrink-0"
            style={{ backgroundColor: "var(--color-brand-spot)" }}
          />
          <span className="truncate">Knowledge Graph</span>
        </Link>
        <div className="flex items-center gap-2 shrink-0">
          <Link
            href="/graph"
            aria-label="Knowledge Graph"
            className="w-10 h-10 rounded-full glass-pill inline-flex items-center justify-center"
          >
            <Network className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <Link
            href="/whitespace"
            aria-label="Sales gaps"
            className="w-10 h-10 rounded-full glass-pill inline-flex items-center justify-center"
          >
            <LayoutGrid className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <Link
            href="/onboarding"
            aria-label="Import data"
            className="w-10 h-10 rounded-full glass-pill inline-flex items-center justify-center"
          >
            <UploadCloud className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            aria-label="Find accounts"
            className="w-10 h-10 rounded-full glass-pill inline-flex items-center justify-center"
          >
            <Search className="w-4 h-4" strokeWidth={1.5} />
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "light" ? "Use dark mode" : "Use light mode"}
            className="w-10 h-10 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] inline-flex items-center justify-center"
          >
            {theme === "light" ? (
              <Moon className="w-4 h-4" strokeWidth={1.5} />
            ) : (
              <Sun className="w-4 h-4" strokeWidth={1.5} />
            )}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main
        id="main-content"
        className="flex-1 min-w-0 pb-24 lg:pb-10 px-4 py-5 sm:px-6 lg:px-8 max-w-[1360px] w-full mx-auto"
      >
        {!isDemoMode && authStatus === "unauthenticated" && !pathname.startsWith("/auth/") ? (
          <div className="glass-card p-6 max-w-lg mx-auto mt-12 space-y-4">
            <h1 className="text-lg font-medium text-[var(--color-text-primary)]">Sign in to Customer Hub</h1>
            <p className="text-xs text-[var(--color-text-secondary)]">
              Sign in with your work account to see your company’s customers.
            </p>
            {authError ? (
              <p role="alert" className="text-xs text-[var(--color-status-danger)]">
                {authError}
              </p>
            ) : null}
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => void login()}
                className="min-h-[44px] px-5 rounded-full bg-[var(--color-action-primary)] text-[var(--color-text-on-action)] text-sm font-medium"
              >
                Sign in with work email
              </button>
              {isDevStubAuthEnabled() ? (
                <button
                  type="button"
                  onClick={() => void loginWithDevStub()}
                  className="min-h-[44px] px-5 rounded-full border border-[var(--color-border-subtle)] text-[var(--color-text-primary)] text-sm font-medium hover:bg-[var(--color-surface-elevated)]"
                >
                  Test sign-in (local)
                </button>
              ) : null}
            </div>
          </div>
        ) : (
          children
        )}
      </main>

      {/* Mobile Bottom Frosted Tab Bar */}
      <nav
        aria-label="Phone menu"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 glass-panel border-t border-[var(--color-border-frosted)] grid grid-cols-4"
        style={{ paddingBottom: "max(0.25rem, env(safe-area-inset-bottom))" }}
      >
        {NAV_ITEMS.slice(0, 4).map((item) => {
          const Icon = item.icon;
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={`min-h-[52px] flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium ${
                active
                  ? "text-[var(--color-action-primary)]"
                  : "text-[var(--color-text-secondary)]"
              }`}
            >
              <Icon className="w-5 h-5" strokeWidth={1.5} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Global Quick Search Dialog */}
      <Dialog.Root open={searchOpen} onOpenChange={setSearchOpen}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-50 bg-[#0B0A16]/70 backdrop-blur-sm" />
          <Dialog.Content className="fixed z-50 top-[12%] left-1/2 -translate-x-1/2 w-[calc(100%-2rem)] max-w-lg glass-card p-5">
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-[var(--color-border-subtle)]">
              <Dialog.Title className="text-sm font-medium">
                Jump to an Account
              </Dialog.Title>
              <Dialog.Close asChild>
                <button
                  type="button"
                  aria-label="Close search"
                  className="w-9 h-9 rounded-full glass-pill inline-flex items-center justify-center hover:bg-[var(--color-surface-raised)]"
                >
                  <X className="w-4 h-4" strokeWidth={1.5} />
                </button>
              </Dialog.Close>
            </div>
            <label htmlFor="global-quick-search" className="sr-only">
              Find by name, PAN, GSTIN, or city
            </label>
            <input
              id="global-quick-search"
              type="search"
              autoFocus
              value={quickQuery}
              onChange={(e) => setQuickQuery(e.target.value)}
              placeholder="Type a name, PAN, GSTIN, or city…"
              className="mt-3 w-full min-h-[44px] px-3.5 glass-input text-sm"
            />
            <ul className="mt-3 max-h-64 overflow-y-auto divide-y divide-[var(--color-border-subtle)]">
              {filteredAccounts.map((acc) => (
                <li key={acc.id}>
                  <button
                    type="button"
                    onClick={() => {
                      setSearchOpen(false);
                      setQuickQuery("");
                      router.push(`/accounts/${acc.id}`);
                    }}
                    className="w-full text-left py-2.5 px-2.5 rounded-xl hover:bg-[var(--color-surface-subtle)] flex items-center justify-between gap-3 min-h-[44px]"
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-medium truncate">{acc.name}</div>
                      <div className="text-xs text-[var(--color-text-secondary)] font-mono truncate">
                        PAN {acc.hierarchy.pan} · {acc.region}
                      </div>
                    </div>
                    {acc.activeFire.hasFire && (
                      <span className="shrink-0 text-xs font-medium px-2.5 py-0.5 rounded-full bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]">
                        Urgent issue
                      </span>
                    )}
                  </button>
                </li>
              ))}
              {filteredAccounts.length === 0 && (
                <li className="py-6 text-center text-sm text-[var(--color-text-secondary)]">
                  No matching accounts.
                </li>
              )}
            </ul>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </div>
  );
}
