"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

interface AuditEvent {
  id: string;
  direction: string;
  decision: string;
  detections_json: Array<{ type: string; evidence?: string }>;
  matched_rules_json: Array<{ name: string; action: string }>;
  created_at: string;
  session_id?: string | null;
  route?: string | null;
  latency_ms?: number | null;
}

export default function AuditExplorerPage() {
  const { toast } = useToast();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [selected, setSelected] = useState<AuditEvent | null>(null);
  const [decision, setDecision] = useState("");
  const [typeFilter, setTypeFilter] = useState("");

  const loadEvents = async () => {
    try {
      const params = new URLSearchParams();
      if (decision) params.append("decision", decision);
      if (typeFilter) params.append("type", typeFilter);
      const data = await apiFetch<AuditEvent[]>(`/api/v1/audit/events?${params}`);
      setEvents(data);
      setSelected(data[0] ?? null);
    } catch (error) {
      toast((error as Error).message, "error");
    }
  };

  useEffect(() => {
    loadEvents();
  }, [decision, typeFilter]);

  return (
    <div className="grid gap-8 lg:grid-cols-[2fr_1fr]">
      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-lg font-semibold">Audit explorer</h3>
            <p className="text-sm text-[color:var(--muted)]">
              Filter and inspect enforcement activity.
            </p>
          </div>
          <div className="flex gap-3">
            <select
              value={decision}
              onChange={(event) => setDecision(event.target.value)}
              className="rounded-xl border border-[color:var(--border)] bg-transparent px-3 py-2 text-sm"
            >
              <option value="">All decisions</option>
              <option value="ALLOW">ALLOW</option>
              <option value="REDACT">REDACT</option>
              <option value="BLOCK">BLOCK</option>
            </select>
            <select
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              className="rounded-xl border border-[color:var(--border)] bg-transparent px-3 py-2 text-sm"
            >
              <option value="">All types</option>
              <option value="EMAIL">EMAIL</option>
              <option value="PHONE">PHONE</option>
              <option value="CREDIT_CARD">CREDIT_CARD</option>
              <option value="SECRET">SECRET</option>
            </select>
          </div>
        </div>
        <div className="mt-6 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
              <tr>
                <th className="pb-3">Decision</th>
                <th className="pb-3">Direction</th>
                <th className="pb-3">Detections</th>
                <th className="pb-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[color:var(--border)]">
              {events.map((event) => (
                <tr
                  key={event.id}
                  className="cursor-pointer hover:bg-white/5"
                  onClick={() => setSelected(event)}
                >
                  <td className="py-3 font-medium">{event.decision}</td>
                  <td className="py-3 capitalize">{event.direction}</td>
                  <td className="py-3 text-[color:var(--muted)]">
                    {event.detections_json?.map((det) => det.type).join(", ") || "-"}
                  </td>
                  <td className="py-3 text-[color:var(--muted)]">
                    {new Date(event.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
              {events.length === 0 && (
                <tr>
                  <td className="py-6 text-center text-[color:var(--muted)]" colSpan={4}>
                    No events match your filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <h3 className="text-lg font-semibold">Event detail</h3>
        {!selected ? (
          <p className="mt-4 text-sm text-[color:var(--muted)]">Select an event to inspect.</p>
        ) : (
          <div className="mt-4 space-y-4 text-sm">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
                Decision
              </p>
              <p className="mt-1 text-base font-semibold">{selected.decision}</p>
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
                Matched rules
              </p>
              <ul className="mt-2 space-y-2">
                {selected.matched_rules_json?.length ? (
                  selected.matched_rules_json.map((rule, index) => (
                    <li key={`${rule.name}-${index}`} className="rounded-xl bg-white/5 px-3 py-2">
                      {rule.name} → {rule.action}
                    </li>
                  ))
                ) : (
                  <li className="text-[color:var(--muted)]">None</li>
                )}
              </ul>
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
                Detections
              </p>
              <ul className="mt-2 space-y-2">
                {selected.detections_json?.length ? (
                  selected.detections_json.map((det, index) => (
                    <li key={`${det.type}-${index}`} className="rounded-xl bg-white/5 px-3 py-2">
                      {det.type} {det.evidence ? `(${det.evidence})` : ""}
                    </li>
                  ))
                ) : (
                  <li className="text-[color:var(--muted)]">None</li>
                )}
              </ul>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
                  Route
                </p>
                <p className="mt-1">{selected.route ?? "-"}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
                  Latency
                </p>
                <p className="mt-1">{selected.latency_ms ?? "-"} ms</p>
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
