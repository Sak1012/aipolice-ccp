"use client";

import { useEffect, useMemo, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useToast } from "@/components/ToastProvider";

interface AuditEvent {
  id: string;
  decision: string;
  direction: string;
  created_at: string;
  detections_json: Array<{ type: string }>;
}

export default function DashboardPage() {
  const { toast } = useToast();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchEvents = async () => {
      try {
        const data = await apiFetch<AuditEvent[]>("/api/v1/audit/events");
        setEvents(data.slice(0, 20));
      } catch (error) {
        toast((error as Error).message, "error");
      } finally {
        setLoading(false);
      }
    };
    fetchEvents();
  }, [toast]);

  const stats = useMemo(() => {
    const counts = { ALLOW: 0, REDACT: 0, BLOCK: 0 };
    events.forEach((event) => {
      if (event.decision in counts) counts[event.decision as keyof typeof counts] += 1;
    });
    return counts;
  }, [events]);

  return (
    <div className="space-y-8">
      <section className="grid gap-4 md:grid-cols-3">
        {([
          { label: "Allows", value: stats.ALLOW, color: "text-emerald-200" },
          { label: "Redactions", value: stats.REDACT, color: "text-amber-200" },
          { label: "Blocks", value: stats.BLOCK, color: "text-rose-200" },
        ] as const).map((stat) => (
          <div
            key={stat.label}
            className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6"
          >
            <p className="text-xs uppercase tracking-[0.3em] text-[color:var(--muted)]">
              {stat.label}
            </p>
            <p className={`mt-4 text-3xl font-semibold ${stat.color}`}>{stat.value}</p>
          </div>
        ))}
      </section>

      <section className="rounded-2xl border border-[color:var(--border)] bg-[color:var(--surface)] p-6">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.3em] text-[color:var(--muted)]">
              Recent Audit Events
            </p>
            <h3 className="mt-2 text-lg font-semibold">Realtime enforcement feed</h3>
          </div>
          <span className="rounded-full border border-[color:var(--border)] px-3 py-1 text-xs text-[color:var(--muted)]">
            {loading ? "Loading" : `${events.length} events`}
          </span>
        </div>
        <div className="mt-6 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-left text-xs uppercase tracking-[0.2em] text-[color:var(--muted)]">
              <tr>
                <th className="pb-3">Decision</th>
                <th className="pb-3">Direction</th>
                <th className="pb-3">Detection Types</th>
                <th className="pb-3">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[color:var(--border)]">
              {events.map((event) => (
                <tr key={event.id} className="text-[color:var(--text)]">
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
              {!loading && events.length === 0 && (
                <tr>
                  <td className="py-6 text-center text-[color:var(--muted)]" colSpan={4}>
                    No audit events yet.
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
