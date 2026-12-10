import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Callout } from "../components/Callout";
import { KpiCard } from "../components/KpiCard";
import { PageHeader } from "../components/PageHeader";
import { Pill } from "../components/Pill";
import { Section } from "../components/Section";
import type { DashboardData } from "../types";

export function Lifecycle({ data }: { data: DashboardData }) {
  const lc = data.lifecycle_table;
  const [layerFilter, setLayerFilter] = useState<string>("all");

  const filtered = useMemo(() => {
    if (layerFilter === "all") return lc;
    return lc.filter((r) => r.comparison_layer === layerFilter);
  }, [lc, layerFilter]);

  const helmCount = lc.filter((r) => r.comparison_layer === "helm_values").length;
  const kustCount = lc.filter((r) => r.comparison_layer === "kustomize_rendered").length;
  const resolved = filtered.filter((r) => r.event_observed === 1).length;
  const censored = filtered.filter((r) => r.event_observed === 0).length;
  const medianPersist = useMemo(() => {
    const vals = filtered.map((r) => r.snapshots_persisted).sort((a, b) => a - b);
    return vals.length ? vals[Math.floor(vals.length / 2)] : 0;
  }, [filtered]);
  const maxPersist = Math.max(...filtered.map((r) => r.snapshots_persisted), 0);
  const medianDays = useMemo(() => {
    const vals = filtered.map((r) => r.duration_days).sort((a, b) => a - b);
    return vals.length ? vals[Math.floor(vals.length / 2)] : 0;
  }, [filtered]);

  const persistenceData = data.lifecycle_persistence;

  const envPairCounts = useMemo(() => {
    const m: Record<string, number> = {};
    filtered.forEach((r) => { m[r.env_pair] = (m[r.env_pair] || 0) + 1; });
    return Object.entries(m).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
  }, [filtered]);

  const durationBuckets = useMemo(() => {
    const buckets = [
      { name: "0-100d", min: 0, max: 100, count: 0 },
      { name: "100-300d", min: 100, max: 300, count: 0 },
      { name: "300-500d", min: 300, max: 500, count: 0 },
      { name: "500-700d", min: 500, max: 700, count: 0 },
      { name: "700d+", min: 700, max: Infinity, count: 0 },
    ];
    filtered.forEach((r) => {
      const b = buckets.find((bk) => r.duration_days >= bk.min && r.duration_days < bk.max);
      if (b) b.count++;
    });
    return buckets.map((b) => ({ name: b.name, value: b.count }));
  }, [filtered]);

  return (
    <div>
      <PageHeader
        eyebrow="Longitudinal View"
        title="Divergence Lifecycle"
        subtitle="Track how long configuration signatures persist and whether any resolve."
      />

      <Callout
        kind="warning"
        title="Layer composition and censoring"
        body={`${helmCount} Helm value signatures, ${kustCount} Kustomize resource-layer signatures. Most Kustomize entries reflect namespace keying. No signature resolved in the window.`}
      />

      {/* Filter */}
      <div className="mt-4 flex gap-2">
        {["all", "helm_values", "kustomize_rendered"].map((v) => (
          <button
            key={v}
            onClick={() => setLayerFilter(v)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              layerFilter === v
                ? "bg-teal text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            {v === "all" ? "All Layers" : v === "helm_values" ? "Helm Values" : "Kustomize"}
          </button>
        ))}
      </div>

      {/* KPIs */}
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        <KpiCard label="Signatures" value={filtered.length} accent />
        <KpiCard label="Helm" value={helmCount} />
        <KpiCard label="Kustomize" value={kustCount} />
        <KpiCard label="Resolved" value={resolved} />
        <KpiCard label="Censored" value={censored} />
        <KpiCard label="Persistence" value={`${medianPersist}/${maxPersist}`} note="Median/Max snapshots" />
        <KpiCard label="Duration" value={`${medianDays}d`} note="Median observation" />
      </div>

      {/* Charts */}
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Persistence Distribution</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={persistenceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="snapshots" tick={{ fontSize: 11 }} stroke="#94a3b8" label={{ value: "Snapshots Present", position: "bottom", fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="signatures" fill="#0f766e" radius={[4, 4, 0, 0]} barSize={20} name="Signatures" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Duration Buckets</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={durationBuckets}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" fill="#0ea5e9" radius={[4, 4, 0, 0]} barSize={28} name="Signatures" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="mt-4 rounded-xl border border-line bg-surface p-4 shadow-sm">
        <h3 className="text-sm font-semibold text-ink">Environment Pair Distribution</h3>
        <div className="mt-3 h-48">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={envPairCounts} layout="vertical" margin={{ left: 140 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} stroke="#94a3b8" width={135} />
              <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
              <Bar dataKey="value" fill="#0b2038" radius={[0, 4, 4, 0]} barSize={16} name="Signatures" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Table */}
      <Section title="Signature Table" note="Sorted by persistence — longest-lived first">
        <div className="overflow-hidden rounded-xl border border-line shadow-sm">
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-sm">
              <thead className="sticky top-0 bg-slate-50">
                <tr className="text-xs uppercase tracking-wider text-muted">
                  <th className="px-3 py-2">Layer</th>
                  <th className="px-3 py-2">Env Pair</th>
                  <th className="px-3 py-2">Config Path</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2 text-right">Snapshots</th>
                  <th className="px-3 py-2 text-right">Days</th>
                  <th className="px-3 py-2">Status</th>
                </tr>
              </thead>
              <tbody>
                {[...filtered]
                  .sort((a, b) => b.snapshots_persisted - a.snapshots_persisted)
                  .slice(0, 150)
                  .map((r, i) => (
                    <tr key={i} className="border-t border-line hover:bg-slate-50">
                      <td className="px-3 py-2 text-xs">{r.comparison_layer === "helm_values" ? "Helm" : "Kustomize"}</td>
                      <td className="px-3 py-2 text-xs">{r.env_pair}</td>
                      <td className="px-3 py-2 truncate max-w-[200px] font-mono text-xs">{r.config_path}</td>
                      <td className="px-3 py-2 text-xs capitalize">{r.research_category?.replace(/_/g, " ")}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{r.snapshots_persisted}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{r.duration_days}</td>
                      <td className="px-3 py-2">
                        <Pill text={r.event_observed === 1 ? "Resolved" : "Censored"} kind={r.event_observed === 1 ? "ok" : "neutral"} />
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      </Section>
    </div>
  );
}
