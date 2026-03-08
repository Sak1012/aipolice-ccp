"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

interface PolicyRule {
  id: string;
  name: string;
  direction: string;
  match_types_json: string[];
  action: string;
  severity: string;
  config_json?: Record<string, unknown> | null;
}

interface RuleForm {
  name: string;
  direction: string;
  match_types: string;
  action: string;
  severity: string;
}

export default function PolicyRulesPage() {
  const params = useParams();
  const { toast } = useToast();
  const policySetId = params.id as string;
  const [rules, setRules] = useState<PolicyRule[]>([]);
  const [form, setForm] = useState<RuleForm>({
    name: "",
    direction: "input",
    match_types: "EMAIL",
    action: "REDACT",
    severity: "medium",
  });
  const [editingId, setEditingId] = useState<string | null>(null);

  const loadRules = async () => {
    try {
      const data = await apiFetch<PolicyRule[]>(
        `/api/v1/policies/sets/${policySetId}/rules`
      );
      setRules(data);
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  useEffect(() => {
    if (policySetId) {
      loadRules();
    }
  }, [policySetId]);

  const handleSubmit = async () => {
    const payload = {
      name: form.name,
      direction: form.direction,
      match_types: form.match_types.split(",").map((type) => type.trim()).filter(Boolean),
      action: form.action,
      severity: form.severity,
    };
    try {
      if (editingId) {
        await apiFetch(`/api/v1/policies/rules/${editingId}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        toast("Rule updated", "success");
      } else {
        await apiFetch("/api/v1/policies/rules", {
          method: "POST",
          body: JSON.stringify({ ...payload, policy_set_id: policySetId }),
        });
        toast("Rule created", "success");
      }
      setEditingId(null);
      setForm({
        name: "",
        direction: "input",
        match_types: "EMAIL",
        action: "REDACT",
        severity: "medium",
      });
      await loadRules();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  const handleEdit = (rule: PolicyRule) => {
    setEditingId(rule.id);
    setForm({
      name: rule.name,
      direction: rule.direction,
      match_types: rule.match_types_json.join(", "),
      action: rule.action,
      severity: rule.severity,
    });
  };

  const handleDelete = async (ruleId: string) => {
    if (!window.confirm("Delete this rule?")) return;
    try {
      await apiFetch(`/api/v1/policies/rules/${ruleId}`, {
        method: "DELETE",
      });
      toast("Rule deleted", "success");
      await loadRules();
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">
          {editingId ? "Edit rule" : "Create rule"}
        </h3>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <input
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            placeholder="Rule name"
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          />
          <input
            value={form.match_types}
            onChange={(event) => setForm({ ...form, match_types: event.target.value })}
            placeholder="Match types (EMAIL, PHONE, SECRET)"
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          />
          <select
            value={form.direction}
            onChange={(event) => setForm({ ...form, direction: event.target.value })}
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          >
            <option value="input">Input</option>
            <option value="output">Output</option>
            <option value="both">Both</option>
          </select>
          <select
            value={form.action}
            onChange={(event) => setForm({ ...form, action: event.target.value })}
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          >
            <option value="ALLOW">Allow</option>
            <option value="REDACT">Redact</option>
            <option value="BLOCK">Block</option>
          </select>
          <select
            value={form.severity}
            onChange={(event) => setForm({ ...form, severity: event.target.value })}
            className="rounded-xl border border-[color:var(--border)] bg-transparent px-4 py-3 text-sm"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
          </select>
          <button
            type="button"
            onClick={handleSubmit}
            disabled={!form.name}
            className="rounded-full bg-[color:var(--primary)] px-6 py-3 text-sm font-semibold text-slate-900 disabled:opacity-60"
          >
            {editingId ? "Update rule" : "Create rule"}
          </button>
        </div>
      </section>

      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Rules</h3>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
              <tr>
                <th className="pb-3">Name</th>
                <th className="pb-3">Direction</th>
                <th className="pb-3">Match Types</th>
                <th className="pb-3">Action</th>
                <th className="pb-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[color:var(--border)]">
              {rules.map((rule) => (
                <tr key={rule.id}>
                  <td className="py-3 font-medium">{rule.name}</td>
                  <td className="py-3 capitalize">{rule.direction}</td>
                  <td className="py-3 text-[color:var(--muted)]">
                    {rule.match_types_json.join(", ")}
                  </td>
                  <td className="py-3">
                    <span className="rounded-full bg-white/10 px-3 py-1 text-xs">
                      {rule.action}
                    </span>
                  </td>
                  <td className="py-3 space-x-4">
                    <button
                      type="button"
                      onClick={() => handleEdit(rule)}
                      className="text-xs uppercase tracking-[0.2em] text-[color:var(--primary)]"
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(rule.id)}
                      className="text-xs uppercase tracking-[0.2em] text-rose-200"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
              {rules.length === 0 && (
                <tr>
                  <td className="py-6 text-center text-[color:var(--muted)]" colSpan={5}>
                    No rules in this set yet.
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
