import { motion } from "framer-motion";
import { useMemo, useState } from "react";
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { KpiCard } from "../components/KpiCard";
import { PageHeader } from "../components/PageHeader";
import { Section } from "../components/Section";
import type { DashboardData } from "../types";

const COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#6366f1", "#14b8a6"];

export function ImpactGraph({ data }: { data: DashboardData }) {
  const rows = data.divergence_table;
  const [selectedResource, setSelectedResource] = useState<string | null>(null);

  const resources = useMemo(() => {
    const m: Record<string, { kind: string; name: string; count: number; categories: Set<string>; envPairs: Set<string> }> = {};
    rows.forEach((r) => {
      const key = `${r.resource_kind}/${r.resource_name}`;
      if (!m[key]) m[key] = { kind: r.resource_kind, name: r.resource_name, count: 0, categories: new Set(), envPairs: new Set() };
      m[key].count++;
      if (r.category) m[key].categories.add(r.category);
      if (r.env_pair) m[key].envPairs.add(r.env_pair);
    });
    return Object.entries(m)
      .map(([key, v]) => ({ key, ...v, catCount: v.categories.size, envCount: v.envPairs.size }))
      .sort((a, b) => b.count - a.count);
  }, [rows]);

  const selectedRows = useMemo(() => {
    if (!selectedResource) return [];
    const [kind, name] = selectedResource.split("/");
    return rows.filter((r) => r.resource_kind === kind && r.resource_name === name);
  }, [rows, selectedResource]);

  const selectedCats = useMemo(() => {
    const m: Record<string, number> = {};
    selectedRows.forEach((r) => { m[r.category] = (m[r.category] || 0) + 1; });
    return Object.entries(m).map(([name, value]) => ({ name, value }));
  }, [selectedRows]);

  const selectedEnvs = useMemo(() => {
    const m: Record<string, number> = {};
    selectedRows.forEach((r) => { m[r.env_pair] = (m[r.env_pair] || 0) + 1; });
    return Object.entries(m).map(([name, value]) => ({ name, value }));
  }, [selectedRows]);

  // Build flow: Tool -> Category -> Env Pair (Sankey-like data via grouped bars)
  const flowData = useMemo(() => {
    const tools: Record<string, Record<string, number>> = {};
    rows.forEach((r) => {
      const tool = r.config_tool || "unknown";
      const cat = r.research_category || r.category || "unknown";
      if (!tools[tool]) tools[tool] = {};
      tools[tool][cat] = (tools[tool][cat] || 0) + 1;
    });
    return Object.entries(tools).flatMap(([tool, cats]) =>
      Object.entries(cats).map(([cat, count]) => ({
        tool,
        category: cat.replace(/_/g, " "),
        count,
      }))
    ).sort((a, b) => b.count - a.count).slice(0, 15);
  }, [rows]);

  return (
    <div>
      <PageHeader
        eyebrow="Relationship Network"
        title="Impact Graph"
        subtitle="Explore how configuration paths, resources, environments, and maintenance commits connect."
      />

      {/* Top-level stats */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiCard label="Resources" value={resources.length} note="Distinct K8s resources" accent />
        <KpiCard label="Config Paths" value={new Set(rows.map((r) => r.config_path)).size} note="Unique paths" />
        <KpiCard label="Env Pairs" value={new Set(rows.map((r) => r.env_pair)).size} note="Comparison pairs" />
        <KpiCard label="Categories" value={new Set(rows.map((r) => r.category)).size} note="Divergence types" />
      </div>

      {/* Flow chart: tool -> category */}
      <Section title="Data Flow: Tool → Category" note="How divergences flow from configuration tools to research categories">
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="grid gap-3 lg:grid-cols-2">
            {/* Tool distribution */}
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2">Tool Distribution</h4>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data.tool_distribution} cx="50%" cy="50%" innerRadius={30} outerRadius={60} dataKey="value" paddingAngle={4}>
                      {data.tool_distribution.map((_, i) => (
                        <Cell key={i} fill={COLORS[i]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Top flows */}
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2">Top Data Flows</h4>
              <div className="max-h-48 overflow-auto space-y-1">
                {flowData.map((f, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs">
                    <span className="w-20 truncate font-semibold capitalize text-ink">{f.tool}</span>
                    <div className="flex-1 h-1.5 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${(f.count / (flowData[0]?.count || 1)) * 100}%`,
                          backgroundColor: COLORS[i % COLORS.length],
                        }}
                      />
                    </div>
                    <span className="w-32 truncate text-muted">{f.category}</span>
                    <span className="tabular-nums font-semibold text-ink">{f.count}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </Section>

      {/* Resource Explorer */}
      <Section title="Resource Explorer" note="Click a resource to see its divergence breakdown">
        <div className="grid gap-4 lg:grid-cols-3">
          {/* Resource list */}
          <div className="lg:col-span-1 rounded-xl border border-line bg-surface shadow-sm">
            <div className="max-h-[500px] overflow-auto">
              {resources.slice(0, 30).map((r) => (
                <button
                  key={r.key}
                  onClick={() => setSelectedResource(selectedResource === r.key ? null : r.key)}
                  className={`w-full border-b border-line px-4 py-3 text-left transition-colors ${
                    selectedResource === r.key ? "bg-teal-50" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="text-sm font-medium text-ink truncate">{r.key}</div>
                  <div className="mt-0.5 flex gap-3 text-xs text-muted">
                    <span>{r.count} divergences</span>
                    <span>{r.catCount} categories</span>
                    <span>{r.envCount} env pairs</span>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Detail panel */}
          <div className="lg:col-span-2">
            {selectedResource ? (
              <motion.div
                key={selectedResource}
                initial={{ opacity: 0, x: 12 }}
                animate={{ opacity: 1, x: 0 }}
                className="space-y-4"
              >
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <h4 className="text-sm font-semibold text-ink">{selectedResource}</h4>
                  <p className="text-xs text-muted mt-1">{selectedRows.length} divergences across {selectedEnvs.length} env pairs</p>

                  <div className="mt-4 grid gap-4 sm:grid-cols-2">
                    <div>
                      <h5 className="text-xs font-semibold text-muted uppercase">Categories</h5>
                      <div className="mt-2 h-40">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie data={selectedCats} cx="50%" cy="50%" innerRadius={25} outerRadius={50} dataKey="value" paddingAngle={3}>
                              {selectedCats.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                            </Pie>
                            <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                            <Legend wrapperStyle={{ fontSize: 10 }} />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div>
                      <h5 className="text-xs font-semibold text-muted uppercase">Environment Pairs</h5>
                      <div className="mt-2 space-y-1.5">
                        {selectedEnvs.map((e) => (
                          <div key={e.name} className="flex items-center gap-2">
                            <div className="flex-1 h-2 rounded-full bg-slate-100 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-teal"
                                style={{ width: `${(e.value / selectedRows.length) * 100}%` }}
                              />
                            </div>
                            <span className="text-xs text-muted w-36 truncate">{e.name}</span>
                            <span className="text-xs font-semibold tabular-nums">{e.value}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Paths */}
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <h4 className="text-xs font-semibold text-muted uppercase">Config Paths</h4>
                  <div className="mt-2 max-h-48 overflow-auto space-y-1">
                    {[...new Set(selectedRows.map((r) => r.config_path))].map((p) => (
                      <div key={p} className="rounded-md bg-slate-50 px-3 py-1.5 font-mono text-xs text-ink">
                        {p}
                      </div>
                    ))}
                  </div>
                </div>
              </motion.div>
            ) : (
              <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-line bg-slate-50">
                <p className="text-sm text-muted">Select a resource to explore its divergence graph</p>
              </div>
            )}
          </div>
        </div>
      </Section>
    </div>
  );
}
