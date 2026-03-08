"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

interface ApiToken {
  id: string;
  name: string;
  scopes_json: string[];
  revoked_at?: string | null;
  created_at: string;
}

interface TokenCreateResponse {
  id: string;
  name: string;
  token: string;
  scopes: string[];
  created_at: string;
}

export default function TokensPage() {
  const { toast } = useToast();
  const [tokens, setTokens] = useState<ApiToken[]>([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState("");
  const [scopes, setScopes] = useState("enforce");
  const [createdToken, setCreatedToken] = useState<TokenCreateResponse | null>(null);

  const loadTokens = async () => {
    try {
      const data = await apiFetch<ApiToken[]>("/api/v1/tokens");
      setTokens(data);
    } catch (error) {
      toast((error as Error).message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTokens();
  }, []);

  const handleCreate = async () => {
    try {
      const data = await apiFetch<TokenCreateResponse>("/api/v1/tokens", {
        method: "POST",
        body: JSON.stringify({
          name,
          scopes: scopes.split(",").map((scope) => scope.trim()).filter(Boolean),
        }),
      });
      setCreatedToken(data);
      toast("Token created", "success");
      setName("");
      setScopes("enforce");
      await loadTokens();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  const handleRevoke = async (tokenId: string) => {
    if (!window.confirm("Revoke this token?")) return;
    try {
      await apiFetch<ApiToken>(`/api/v1/tokens/${tokenId}/revoke`, {
        method: "POST",
      });
      toast("Token revoked", "success");
      await loadTokens();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Create API Token</h3>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Token name"
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          />
          <input
            value={scopes}
            onChange={(event) => setScopes(event.target.value)}
            placeholder="Scopes (comma separated)"
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          />
          <button
            type="button"
            onClick={handleCreate}
            disabled={!name}
            className="rounded-full bg-[color:var(--primary)] px-6 py-3 text-sm font-semibold text-slate-900 disabled:opacity-60"
          >
            Create token
          </button>
        </div>
      </section>

      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Active Tokens</h3>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
              <tr>
                <th className="pb-3">Name</th>
                <th className="pb-3">Scopes</th>
                <th className="pb-3">Status</th>
                <th className="pb-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[color:var(--border)]">
              {tokens.map((token) => (
                <tr key={token.id}>
                  <td className="py-3 font-medium">{token.name}</td>
                  <td className="py-3 text-[color:var(--muted)]">
                    {token.scopes_json?.join(", ") || "-"}
                  </td>
                  <td className="py-3">
                    {token.revoked_at ? (
                      <span className="text-rose-200">Revoked</span>
                    ) : (
                      <span className="text-emerald-200">Active</span>
                    )}
                  </td>
                  <td className="py-3">
                    {!token.revoked_at && (
                      <button
                        type="button"
                        onClick={() => handleRevoke(token.id)}
                        className="text-xs uppercase tracking-[0.2em] text-rose-200"
                      >
                        Revoke
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {!loading && tokens.length === 0 && (
                <tr>
                  <td className="py-6 text-center text-[color:var(--muted)]" colSpan={4}>
                    No tokens created yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {createdToken && (
        <div className="fixed inset-0 flex items-center justify-center bg-black/60 p-6">
          <div className="w-full max-w-lg rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
            <h4 className="text-lg font-semibold">Token created</h4>
            <p className="mt-2 text-sm text-[color:var(--muted)]">
              This token is shown only once. Copy it now and store it securely.
            </p>
            <div className="mt-4 rounded-xl border border-[color:var(--border)] bg-black/20 p-4 text-sm">
              {createdToken.token}
            </div>
            <button
              type="button"
              onClick={() => setCreatedToken(null)}
              className="mt-6 rounded-full bg-[color:var(--primary)] px-6 py-2 text-sm font-semibold text-slate-900"
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
