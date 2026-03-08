"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

interface PolicySet {
  id: string;
  name: string;
  is_active: boolean;
  version: number;
  created_at: string;
}

export default function PolicySetsPage() {
  const { toast } = useToast();
  const [sets, setSets] = useState<PolicySet[]>([]);
  const [name, setName] = useState("");
  const [cloneActive, setCloneActive] = useState(true);

  const loadSets = async () => {
    try {
      const data = await apiFetch<PolicySet[]>("/api/v1/policies/sets");
      setSets(data);
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  useEffect(() => {
    loadSets();
  }, []);

  const handleCreate = async () => {
    try {
      await apiFetch<PolicySet>("/api/v1/policies/sets", {
        method: "POST",
        body: JSON.stringify({ name, clone_active: cloneActive }),
      });
      toast("Policy set created", "success");
      setName("");
      await loadSets();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  const handleActivate = async (setId: string) => {
    try {
      await apiFetch<PolicySet>(`/api/v1/policies/sets/${setId}/activate`, {
        method: "POST",
      });
      toast("Policy set activated", "success");
      await loadSets();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Create policy set</h3>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Set name"
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          />
          <label className="flex items-center gap-2 text-sm text-[color:var(--muted)]">
            <input
              type="checkbox"
              checked={cloneActive}
              onChange={(event) => setCloneActive(event.target.checked)}
            />
            Clone active rules
          </label>
          <button
            type="button"
            disabled={!name}
            onClick={handleCreate}
            className="rounded-full bg-[color:var(--primary)] px-6 py-3 text-sm font-semibold text-slate-900 disabled:opacity-60"
          >
            Create set
          </button>
        </div>
      </section>

      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Policy sets</h3>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
              <tr>
                <th className="pb-3">Name</th>
                <th className="pb-3">Version</th>
                <th className="pb-3">Status</th>
                <th className="pb-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[color:var(--border)]">
              {sets.map((set) => (
                <tr key={set.id}>
                  <td className="py-3 font-medium">
                    <Link href={`/app/policies/sets/${set.id}`} className="hover:text-[color:var(--primary)]">
                      {set.name}
                    </Link>
                  </td>
                  <td className="py-3 text-[color:var(--muted)]">v{set.version}</td>
                  <td className="py-3">
                    {set.is_active ? (
                      <span className="text-emerald-200">Active</span>
                    ) : (
                      <span className="text-[color:var(--muted)]">Inactive</span>
                    )}
                  </td>
                  <td className="py-3">
                    {!set.is_active && (
                      <button
                        type="button"
                        onClick={() => handleActivate(set.id)}
                        className="text-xs uppercase tracking-[0.2em] text-[color:var(--primary)]"
                      >
                        Activate
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {sets.length === 0 && (
                <tr>
                  <td className="py-6 text-center text-[color:var(--muted)]" colSpan={4}>
                    No policy sets created yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
