import Link from "next/link";

export default function Home() {
  return (
    <div className="flex min-h-screen items-center justify-center px-6">
      <div className="max-w-lg rounded-3xl border border-[color:var(--border)] bg-[color:var(--surface)]/70 p-10 text-center shadow-xl">
        <p className="text-xs uppercase tracking-[0.3em] text-[color:var(--muted)]">
          DSPM Platform
        </p>
        <h1 className="mt-4 text-3xl font-semibold text-[color:var(--text)]">
          Guard every prompt and response
        </h1>
        <p className="mt-4 text-sm text-[color:var(--muted)]">
          Administer tenants, tokens, policies, and audit streams from a single control
          tower.
        </p>
        <Link
          href="/login"
          className="mt-8 inline-flex items-center justify-center rounded-full bg-[color:var(--primary)] px-6 py-3 text-sm font-semibold text-slate-900 shadow-lg shadow-[color:var(--primary)]/40"
        >
          Sign in
        </Link>
      </div>
    </div>
  );
}
