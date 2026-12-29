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
  UserPlus,
  X,
} from "lucide-react";
import { useAppStore } from "@/components/AppStoreProvider";
import { isDevStubAuthEnabled } from "@/lib/auth/oidc";

const NAV_ITEMS = [
  { href: "/", label: "Accounts", icon: Building2 },
  { href: "/graph", label: "Knowledge Graph", icon: Network },
  { href: "/territory", label: "Regions", icon: Compass },
  { href: "/leads", label: "Find leads", icon: UserPlus },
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
    approvedDraftIds,
    dismissedSignalIds,
    dismissedMatchIds,
    dismissedFlagIds,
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
    matches.filter((m) => m.status === "pending" && !dismissedMatchIds.includes(m.id)).length +
    flags.filter((f) => f.status === "open" && !dismissedFlagIds.includes(f.id)).length;
  const actionableSignals = signals.filter(
    (s) =>
      !dismissedSignalIds.includes(s.id) &&
      s.actionable &&
      !approvedDraftIds.includes(s.id) &&
      !approvedDraftIds.includes(s.accountId)
  ).length;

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

  const activeNavLabel = useMemo(() => {
    const match = NAV_ITEMS.find((item) => isActive(item.href));
    if (pathname.startsWith("/accounts/")) return "Account Brief";
    return match?.label ?? "Workspace";
  }, [isActive, pathname]);

  return (
    <div className="min-h-[100svh] flex flex-col lg:flex-row text-[var(--color-text-primary)]">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-4 focus:py-2 focus:rounded-lg focus:bg-[var(--color-action-primary)] focus:text-[var(--color-text-on-action)] focus:font-medium"
      >
        Skip to main area
      </a>

      {/* Desktop Left Enterprise Navy Rail */}
      <aside
        className="hidden lg:flex lg:w-60 lg:flex-col lg:shrink-0 lg:sticky lg:top-0 lg:h-[100svh] border-r"
        style={{
          backgroundColor: "var(--color-surface-sidebar)",
          borderColor: "var(--color-sidebar-border)",
          color: "var(--color-sidebar-text)",
        }}
      >
        <div
          className="h-14 px-5 border-b flex items-center justify-between gap-2 shrink-0"
          style={{ borderColor: "var(--color-sidebar-border)" }}
        >
          <Link
            href="/"
            className="flex items-center gap-2.5 font-semibold text-[16px] tracking-tight min-w-0"
            style={{ color: "var(--color-sidebar-text)" }}
          >
            <span
              aria-hidden="true"
              className="w-2.5 h-2.5 rounded-[3px] shrink-0"
              style={{ backgroundColor: "var(--color-sidebar-accent)" }}
            />
            <span className="truncate">ThinkGraph</span>
          </Link>
          <span
            className="text-xs font-mono px-2 py-0.5 rounded border shrink-0"
            style={{
              backgroundColor: "var(--color-sidebar-input-bg)",
              borderColor: "var(--color-sidebar-input-border)",
              color: "var(--color-sidebar-text-muted)",
            }}
          >
            Offline
          </span>
        </div>

        <nav aria-label="Main menu" className="relative flex-1 px-3 py-2.5 space-y-0.5">
          {navPill.ready && (
            <span
              aria-hidden="true"
              className="liquid-glass-nav-pill pointer-events-none absolute left-3 right-3 top-0 rounded-lg"
              style={{
                height: `${navPill.height}px`,
                transform: `translate3d(0, ${navPill.top}px, 0)`,
              }}
            >
              <span
                className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r"
                style={{ backgroundColor: "var(--color-sidebar-accent)" }}
              />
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
                className={`relative z-10 min-h-[38px] px-3 rounded-lg flex items-center justify-between text-[14.5px] transition-colors ${
                  active ? "font-medium" : "hover:bg-white/5"
                }`}
                style={{
                  color: active ? "var(--color-sidebar-text)" : "var(--color-sidebar-text-muted)",
                }}
              >
                <span className="inline-flex items-center gap-2.5 pl-1">
                  <Icon
                    className="w-4 h-4 shrink-0"
                    strokeWidth={1.6}
                    style={active ? { color: "var(--color-sidebar-accent)" } : undefined}
                  />
                  <span>{item.label}</span>
                </span>
                {badge > 0 && (
                  <span
                    className="text-xs font-mono font-medium tabular-nums px-2 py-0.5 rounded-full"
                    style={{
                      backgroundColor: "var(--color-accent-teal)",
                      color: "#ffffff",
                    }}
                  >
                    {badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        <div
          className="p-3.5 border-t space-y-2.5 shrink-0"
          style={{ borderColor: "var(--color-sidebar-border)" }}
        >
          {principal ? (
            <div
              className="px-2.5 py-2 rounded-lg border flex items-center justify-between gap-2 text-xs"
              style={{
                backgroundColor: "var(--color-sidebar-input-bg)",
                borderColor: "var(--color-sidebar-border)",
                color: "var(--color-sidebar-text-muted)",
              }}
            >
              <span className="truncate" title={`${principal.tenantId}:${principal.userId}`}>
                {principal.userId} ({principal.tenantId})
              </span>
              <button
                type="button"
                onClick={() => void logoutAndPurge()}
                className="underline shrink-0 font-medium"
                style={{ color: "var(--color-sidebar-text)" }}
              >
                Sign out
              </button>
            </div>
          ) : null}
          <div className="px-2.5 text-xs">
            <div className="font-medium" style={{ color: "var(--color-sidebar-text)" }}>
              Rohan Deshmukh
            </div>
            <div className="mt-0.5" style={{ color: "var(--color-sidebar-text-muted)" }}>
              Sales · West &amp; South India
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Sticky Header */}
      <header className="lg:hidden sticky top-0 z-30 h-14 px-4 flex items-center justify-between gap-2 bg-[var(--color-surface-raised)] border-b border-[var(--color-border-frosted)]">
        <Link href="/" className="flex items-center gap-2 font-semibold text-sm truncate min-w-0">
          <span
            aria-hidden="true"
            className="w-2.5 h-2.5 rounded-[3px] shrink-0"
            style={{ backgroundColor: "var(--color-brand-spot)" }}
          />
          <span className="truncate">ThinkGraph</span>
        </Link>
        <div className="flex items-center gap-1.5 shrink-0">
          <Link
            href="/graph"
            aria-label="Knowledge Graph"
            className="w-9 h-9 rounded-lg btn-secondary inline-flex items-center justify-center"
          >
            <Network className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <Link
            href="/leads"
            aria-label="Find leads"
            className="w-9 h-9 rounded-lg btn-secondary inline-flex items-center justify-center"
          >
            <UserPlus className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <Link
            href="/whitespace"
            aria-label="Sales gaps"
            className="w-9 h-9 rounded-lg btn-secondary inline-flex items-center justify-center"
          >
            <LayoutGrid className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <Link
            href="/onboarding"
            aria-label="Import data"
            className="w-9 h-9 rounded-lg btn-secondary inline-flex items-center justify-center"
          >
            <UploadCloud className="w-4 h-4" strokeWidth={1.5} />
          </Link>
          <button
            type="button"
            onClick={() => setSearchOpen(true)}
            aria-label="Find accounts"
            className="w-9 h-9 rounded-lg btn-secondary inline-flex items-center justify-center"
          >
            <Search className="w-4 h-4" strokeWidth={1.5} />
          </button>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={theme === "light" ? "Use dark mode" : "Use light mode"}
            className="w-9 h-9 rounded-lg btn-primary inline-flex items-center justify-center"
          >
            {theme === "light" ? (
              <Moon className="w-4 h-4" strokeWidth={1.5} />
            ) : (
              <Sun className="w-4 h-4" strokeWidth={1.5} />
            )}
          </button>
        </div>
      </header>

      {/* Right Column: Desktop Utility Top Bar + Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="hidden lg:flex sticky top-0 z-20 h-14 px-8 items-center justify-between gap-4 bg-[var(--color-surface-raised)] border-b border-[var(--color-border-frosted)] shrink-0">
          <div className="flex items-center gap-2 text-[15px] min-w-0">
            <span className="text-[var(--color-text-secondary)]">Customer Hub</span>
            <span className="text-[var(--color-text-disabled)]" aria-hidden="true">/</span>
            <span className="font-semibold text-[var(--color-text-primary)] truncate">
              {activeNavLabel}
            </span>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="h-9 px-3.5 w-72 btn-secondary flex items-center justify-between gap-2 text-[14px] text-[var(--color-text-secondary)] font-normal"
            >
              <span className="inline-flex items-center gap-2 truncate">
                <Search className="w-4 h-4 shrink-0" strokeWidth={1.6} />
                <span className="truncate">Find name, GSTIN, domain, phone…</span>
              </span>
              <kbd className="text-xs font-mono px-1.5 py-0.5 rounded border border-[var(--color-border-frosted)] bg-[var(--color-surface-subtle)] text-[var(--color-text-muted)]">
                ⌘K
              </kbd>
            </button>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={theme === "light" ? "Use dark mode" : "Use light mode"}
              title={theme === "light" ? "Switch to dark mode" : "Switch to light mode"}
              className="w-9 h-9 btn-secondary inline-flex items-center justify-center shrink-0"
            >
              {theme === "light" ? (
                <Moon className="w-4 h-4" strokeWidth={1.5} />
              ) : (
                <Sun className="w-4 h-4" strokeWidth={1.5} />
              )}
            </button>
          </div>
        </header>

        <main
          id="main-content"
          className="flex-1 min-w-0 pb-24 lg:pb-10 px-4 py-5 sm:px-6 lg:px-8 lg:py-6 max-w-[1520px] w-full mx-auto"
        >
          {!isDemoMode && authStatus === "unauthenticated" && !pathname.startsWith("/auth/") ? (
            <div className="glass-card p-7 max-w-lg mx-auto mt-14 space-y-4">
              <h1 className="text-[22px] font-semibold text-[var(--color-text-primary)]">Sign in to Customer Hub</h1>
              <p className="text-sm text-[var(--color-text-secondary)]">
                Sign in with your work account to see your company’s customers.
              </p>
              {authError ? (
                <p role="alert" className="text-sm text-[var(--color-status-danger)]">
                  {authError}
                </p>
              ) : null}
              <div className="flex flex-wrap gap-2.5 pt-1">
                <button
                  type="button"
                  onClick={() => void login()}
                  className="min-h-[42px] px-5 btn-primary text-sm"
                >
                  Sign in with work email
                </button>
                {isDevStubAuthEnabled() ? (
                  <button
                    type="button"
                    onClick={() => void loginWithDevStub()}
                    className="min-h-[42px] px-5 btn-secondary text-sm"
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
      </div>

      {/* Mobile Bottom Tab Bar */}
      <nav
        aria-label="Phone menu"
        className="lg:hidden fixed bottom-0 inset-x-0 z-30 bg-[var(--color-surface-raised)] border-t border-[var(--color-border-frosted)] grid grid-cols-4"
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
              className={`min-h-[52px] flex flex-col items-center justify-center gap-0.5 text-xs font-medium ${
                active
                  ? "text-[var(--color-accent-teal)]"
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
          <Dialog.Overlay className="fixed inset-0 z-50 bg-[var(--color-overlay-scrim)]" />
          <Dialog.Content className="fixed z-50 top-[12%] left-1/2 -translate-x-1/2 w-[calc(100%-2rem)] max-w-lg glass-card p-5" style={{ boxShadow: "var(--shadow-popover)" }}>
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-[var(--color-border-subtle)]">
              <Dialog.Title className="text-[15px] font-semibold">
                Jump to an Account
              </Dialog.Title>
              <Dialog.Close asChild>
                <button
                  type="button"
                  aria-label="Close search"
                  className="w-8 h-8 rounded-lg btn-secondary inline-flex items-center justify-center"
                >
                  <X className="w-4 h-4" strokeWidth={1.5} />
                </button>
              </Dialog.Close>
            </div>
            <label htmlFor="global-quick-search" className="sr-only">
              Find by name, GSTIN, PAN, email domain, or phone
            </label>
            <input
              id="global-quick-search"
              type="search"
              autoFocus
              value={quickQuery}
              onChange={(e) => setQuickQuery(e.target.value)}
              placeholder="Name, GSTIN, email domain, or phone…"
              className="mt-3 w-full min-h-[42px] px-3.5 glass-input text-sm"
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
                    className="w-full text-left py-2.5 px-2.5 rounded-lg hover:bg-[var(--color-surface-subtle)] flex items-center justify-between gap-3 min-h-[44px]"
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-medium truncate">{acc.name}</div>
                      <div className="text-xs text-[var(--color-text-secondary)] font-mono truncate">
                        PAN {acc.hierarchy.pan} · {acc.region}
                      </div>
                    </div>
                    {acc.activeFire.hasFire && (
                      <span className="shrink-0 text-xs font-medium px-2 py-0.5 rounded-md bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger)]">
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
