import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Callout } from "../components/Callout";
import { KpiCard } from "../components/KpiCard";
import { PageHeader } from "../components/PageHeader";
import { Pill } from "../components/Pill";
import { Section } from "../components/Section";
import type { DashboardData } from "../types";

const COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6"];

export function Maintenance({ data }: { data: DashboardData }) {
  const events = data.maintenance_timeline;
  const catData = data.maintenance_categories;
  const [catFilter, setCatFilter] = useState("All");

  const categories = useMemo(
    () => ["All", ...new Set(events.map((e) => e.category).filter(Boolean))],
    [events]
  );

  const filtered = useMemo(() => {
    if (catFilter === "All") return events;
    return events.filter((e) => e.category === catFilter);
  }, [events, catFilter]);

  const monthlyData = useMemo(() => {
    const m: Record<string, number> = {};
    filtered.forEach((e) => {
      const month = e.date.slice(0, 7);
      m[month] = (m[month] || 0) + 1;
    });
    return Object.entries(m)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([month, count]) => ({ month, count }));
  }, [filtered]);

  const scatterData = useMemo(() => {
    return filtered.map((e, i) => ({
      x: i,
      date: e.date,
      files: e.files_changed,
      title: e.title,
      category: e.category,
    }));
  }, [filtered]);

  return (
    <div>
      <PageHeader
        eyebrow="Repository Activity"
        title="Maintenance & Evidence"
        subtitle="Mined commits, automatic categories, and temporal linkage to divergences."
      />

      <Callout
        kind="warning"
        title="Automatic categories are provisional"
        body="Event categories assigned from commit text and changed files. Not validated by a person."
      />

      {/* KPIs */}
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
        <KpiCard label="Events" value={events.length} note="Mined commits" accent />
        <KpiCard label="Categories" value={catData.length} note="Distinct types" />
        <KpiCard label="Linked" value={data.kpi.linked_observations} note="Divergences with events" />
        <KpiCard label="Corrective" value={catData.find((c) => c.name.toLowerCase().includes("corrective"))?.value || 0} note="Fix commits" />
        <KpiCard label="Human Validated" value={0} note="Review pending" />
      </div>

      {/* Filter */}
      <div className="mt-4 flex flex-wrap gap-2">
        {categories.map((c) => (
          <button
            key={c}
            onClick={() => setCatFilter(c)}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              catFilter === c
                ? "bg-teal text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            {c === "All" ? "All Categories" : c.replace(/_/g, " ")}
          </button>
        ))}
      </div>

      {/* Charts */}
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Category Distribution</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={catData} layout="vertical" margin={{ left: 120 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} stroke="#94a3b8" width={115} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={16}>
                  {catData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Monthly Activity</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlyData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} stroke="#94a3b8" angle={-45} textAnchor="end" height={50} />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="count" fill="#0b2038" radius={[4, 4, 0, 0]} barSize={20} name="Events" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Scatter: file changes */}
      {scatterData.length > 0 && (
        <Section title="Commit Impact" note="Files changed per maintenance event">
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm h-56">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ left: 10, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="x" name="Event #" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis dataKey="files" name="Files Changed" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <ZAxis range={[40, 160]} />
                <Tooltip
                  contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }}
                  formatter={(_: unknown, name: unknown, props: any) => {
                    if (name === "Files Changed") return [props?.payload?.files, String(name)];
                    return [props?.payload?.title?.slice(0, 60), "Title"];
                  }}
                />
                <Scatter data={scatterData} fill="#ef4444" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </Section>
      )}

      {/* Event Table */}
      <Section title="Event Table" note="All mined commits with automatic category">
        <div className="overflow-hidden rounded-xl border border-line shadow-sm">
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-sm">
              <thead className="sticky top-0 bg-slate-50">
                <tr className="text-xs uppercase tracking-wider text-muted">
                  <th className="px-3 py-2">Date</th>
                  <th className="px-3 py-2">Title</th>
                  <th className="px-3 py-2">Category</th>
                  <th className="px-3 py-2 text-right">Files</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((e, i) => (
                  <tr key={i} className="border-t border-line hover:bg-slate-50">
                    <td className="px-3 py-2 text-xs tabular-nums">{e.date}</td>
                    <td className="px-3 py-2 truncate max-w-[300px]">{e.title}</td>
                    <td className="px-3 py-2">
                      <Pill text={e.category.replace(/_/g, " ")} kind={e.category.includes("corrective") ? "warn" : "neutral"} />
                    </td>
                    <td className="px-3 py-2 text-right tabular-nums">{e.files_changed}</td>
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
