"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { clearToken } from "@/lib/auth";

const navItems = [
  { href: "/app/dashboard", label: "Dashboard" },
  { href: "/app/tokens", label: "API Tokens" },
  { href: "/app/policies/sets", label: "Policy Sets" },
  { href: "/app/audit", label: "Audit Explorer" },
];

export function Layout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex min-h-screen">
      <aside className="w-64 shrink-0 border-r border-[color:var(--border)] bg-[color:var(--surface)] px-6 py-8">
        <div className="mb-10">
          <p className="text-xs uppercase tracking-[0.3em] text-[color:var(--muted)]">
            DSPM Admin
          </p>
          <h1 className="mt-2 text-xl font-semibold text-[color:var(--text)]">
            Control Tower
          </h1>
        </div>
        <nav className="space-y-2">
          {navItems.map((item) => {
            const active = pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`block rounded-xl px-4 py-3 text-sm transition ${
                  active
                    ? "bg-[color:var(--primary)]/20 text-[color:var(--primary)]"
                    : "text-[color:var(--muted)] hover:bg-white/5 hover:text-[color:var(--text)]"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <button
          type="button"
          onClick={() => {
            clearToken();
            window.location.href = "/login";
          }}
          className="mt-10 w-full rounded-xl border border-[color:var(--border)] px-4 py-2 text-xs uppercase tracking-[0.2em] text-[color:var(--muted)] hover:border-[color:var(--primary)] hover:text-[color:var(--primary)]"
        >
          Sign Out
        </button>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-[color:var(--border)] px-10 py-6">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-[color:var(--muted)]">
              Protected Workspace
            </p>
            <h2 className="text-2xl font-semibold">Data Safety Platform</h2>
          </div>
          <div className="rounded-full border border-[color:var(--border)] px-4 py-2 text-xs text-[color:var(--muted)]">
            Admin
          </div>
        </header>
        <main className="flex-1 bg-[color:var(--background)] px-10 py-10">
          {children}
        </main>
      </div>
    </div>
  );
}
