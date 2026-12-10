import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeftRight, X } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  Tooltip,
  Treemap,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Callout } from "../components/Callout";
import { KpiCard } from "../components/KpiCard";
import { PageHeader } from "../components/PageHeader";
import { Section } from "../components/Section";
import type { DashboardData } from "../types";

const COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#6366f1", "#14b8a6"];

export function DivergenceLab({ data }: { data: DashboardData }) {
  const rows = data.divergence_table;
  const [toolFilter, setToolFilter] = useState("All");
  const [envFilter, setEnvFilter] = useState("All");
  const [catFilter, setCatFilter] = useState("All");
  const [diffFilter, setDiffFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [selectedIdx, setSelectedIdx] = useState<number | null>(null);

  const tools = useMemo(() => ["All", ...new Set(rows.map((r) => r.config_tool).filter(Boolean))], [rows]);
  const envPairs = useMemo(() => ["All", ...new Set(rows.map((r) => r.env_pair).filter(Boolean))], [rows]);
  const categories = useMemo(() => ["All", ...new Set(rows.map((r) => r.category).filter(Boolean))], [rows]);
  const diffTypes = useMemo(() => ["All", ...new Set(rows.map((r) => r.diff_type).filter(Boolean))], [rows]);

  const filtered = useMemo(() => {
    let f = rows;
    if (toolFilter !== "All") f = f.filter((r) => r.config_tool === toolFilter);
    if (envFilter !== "All") f = f.filter((r) => r.env_pair === envFilter);
    if (catFilter !== "All") f = f.filter((r) => r.category === catFilter);
    if (diffFilter !== "All") f = f.filter((r) => r.diff_type === diffFilter);
    if (search.trim()) {
      const q = search.toLowerCase();
      f = f.filter(
        (r) =>
          r.config_path?.toLowerCase().includes(q) ||
          r.resource_name?.toLowerCase().includes(q)
      );
    }
    return f;
  }, [rows, toolFilter, envFilter, catFilter, diffFilter, search]);

  const catCounts = useMemo(() => {
    const m: Record<string, number> = {};
    filtered.forEach((r) => {
      const c = r.research_category || r.category || "unknown";
      m[c] = (m[c] || 0) + 1;
    });
    return Object.entries(m)
      .map(([name, value]) => ({ name: name.replace(/_/g, " "), value }))
      .sort((a, b) => b.value - a.value);
  }, [filtered]);

  const treemapData = useMemo(() => {
    return catCounts.map((c, i) => ({
      name: c.name,
      size: c.value,
      fill: COLORS[i % COLORS.length],
    }));
  }, [catCounts]);

  const scatterData = useMemo(() => {
    const bySnap: Record<string, { snap: string; count: number; cats: number }> = {};
    filtered.forEach((r) => {
      const s = r.snapshot_id || "unknown";
      if (!bySnap[s]) bySnap[s] = { snap: s, count: 0, cats: 0 };
      bySnap[s].count++;
    });
    Object.values(bySnap).forEach((v) => {
      const unique = new Set(filtered.filter((r) => r.snapshot_id === v.snap).map((r) => r.category));
      v.cats = unique.size;
    });
    return Object.values(bySnap);
  }, [filtered]);

  const selected = selectedIdx !== null ? filtered[selectedIdx] : null;

  return (
    <div>
      <PageHeader
        eyebrow="Observation Browser"
        title="Divergence Lab"
        subtitle="Filter, explore, and inspect configuration differences with interactive heatmaps and treemaps."
      />

      <Callout
        kind="warning"
        title="Two comparison layers"
        body="Helm rows compare rendered values (interpretable signal). Kustomize rows compare namespaced resources — most are keying artifacts. Use the Tool filter to isolate Helm."
      />

      {/* Filters */}
      <div className="mt-4 rounded-xl border border-line bg-surface p-4 shadow-sm">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
          <FilterSelect label="Tool" value={toolFilter} options={tools} onChange={setToolFilter} />
          <FilterSelect label="Env Pair" value={envFilter} options={envPairs} onChange={setEnvFilter} />
          <FilterSelect label="Category" value={catFilter} options={categories} onChange={setCatFilter} />
          <FilterSelect label="Diff Type" value={diffFilter} options={diffTypes} onChange={setDiffFilter} />
          <div>
            <label className="text-[0.62rem] font-semibold uppercase tracking-wider text-muted">Search</label>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Config path or resource..."
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm text-ink outline-none focus:border-teal focus:ring-1 focus:ring-teal/30"
            />
          </div>
        </div>
      </div>

      {/* KPIs */}
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiCard label="Matching Rows" value={filtered.length} note="After filters" accent />
        <KpiCard label="Categories" value={new Set(filtered.map((r) => r.category)).size} note="Distinct" />
        <KpiCard label="Resources" value={new Set(filtered.map((r) => r.resource_kind)).size} note="Resource kinds" />
        <KpiCard label="Snapshots" value={new Set(filtered.map((r) => r.snapshot_id)).size} note="Months" />
      </div>

      {/* Charts Row */}
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        {/* Treemap */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Category Treemap</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <Treemap
                data={treemapData}
                dataKey="size"
                aspectRatio={4 / 3}
                stroke="#fff"
                content={<TreemapContent />}
              />
            </ResponsiveContainer>
          </div>
        </div>

        {/* Bar chart */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Research Category Counts</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={catCounts} layout="vertical" margin={{ left: 120 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} stroke="#94a3b8" width={115} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={14}>
                  {catCounts.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Scatter: snapshot volume vs categories */}
      {scatterData.length > 1 && (
        <Section title="Snapshot Volume" note="Divergences per snapshot vs category diversity">
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm h-56">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ left: 10, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="count" name="Divergences" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis dataKey="cats" name="Categories" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <ZAxis range={[40, 200]} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Scatter data={scatterData} fill="#0f766e" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </Section>
      )}

      {/* Table */}
      <Section title="Observation Table" note="Click any row to open the inspector with full value comparison">
        <div className="overflow-hidden rounded-xl border border-line shadow-sm">
          <div className="max-h-96 overflow-auto">
            <table className="w-full text-left text-sm">
              <thead className="sticky top-0 bg-slate-50 z-10">
                <tr className="text-xs uppercase tracking-wider text-muted">
                  <th className="px-3 py-2 w-8"></th>
                  <th className="px-3 py-2">Tool</th>
                  <th className="px-3 py-2">Resource</th>
                  <th className="px-3 py-2">Path</th>
                  <th className="px-3 py-2">Env Pair</th>
                  <th className="px-3 py-2">Diff</th>
                  <th className="px-3 py-2">Category</th>
                </tr>
              </thead>
              <tbody>
                {filtered.slice(0, 200).map((r, i) => (
                  <tr
                    key={i}
                    onClick={() => setSelectedIdx(i)}
                    className={`group cursor-pointer border-t border-line transition-colors ${
                      i === selectedIdx ? "bg-teal-50 ring-1 ring-inset ring-teal/40" : "hover:bg-teal-50/40"
                    }`}
                  >
                    <td className="px-3 py-2 text-center">
                      <ArrowLeftRight
                        size={13}
                        className={`transition-colors ${i === selectedIdx ? "text-teal" : "text-slate-300 group-hover:text-teal"}`}
                      />
                    </td>
                    <td className="px-3 py-2 capitalize">{r.config_tool}</td>
                    <td className="px-3 py-2 truncate max-w-[140px]">{r.resource_kind}/{r.resource_name}</td>
                    <td className="px-3 py-2 truncate max-w-[180px] font-mono text-xs">{r.config_path}</td>
                    <td className="px-3 py-2 text-xs">{r.env_pair}</td>
                    <td className="px-3 py-2 text-xs">{r.diff_type}</td>
                    <td className="px-3 py-2 text-xs capitalize">{r.research_category?.replace(/_/g, " ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between border-t border-line bg-slate-50 px-3 py-2 text-xs text-muted">
            <span>{filtered.length > 200 ? `Showing 200 of ${filtered.length.toLocaleString()} rows` : `${filtered.length} rows`}</span>
            <span className="text-teal">Click a row →</span>
          </div>
        </div>
      </Section>

      {/* Slide-in Inspector Drawer */}
      <AnimatePresence>
        {selected && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSelectedIdx(null)}
              className="fixed inset-0 z-40 bg-slate-900/30 backdrop-blur-sm"
            />
            <motion.div
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "spring", damping: 28, stiffness: 260 }}
              className="fixed right-0 top-0 z-50 h-full w-full max-w-md overflow-y-auto border-l border-line bg-white shadow-2xl"
            >
              {/* Drawer header */}
              <div className="sticky top-0 z-10 flex items-start justify-between border-b border-line bg-gradient-to-r from-teal/10 to-transparent px-5 py-4">
                <div className="min-w-0">
                  <div className="text-[0.6rem] font-bold uppercase tracking-wider text-teal">Observation Inspector</div>
                  <div className="mt-0.5 text-sm font-bold text-ink truncate">{selected.resource_kind} / {selected.resource_name}</div>
                  <div className="mt-0.5 font-mono text-xs text-muted break-all">{selected.config_path}</div>
                </div>
                <button
                  onClick={() => setSelectedIdx(null)}
                  className="ml-2 shrink-0 rounded-lg border border-line p-1.5 text-muted transition-colors hover:bg-slate-100"
                >
                  <X size={16} />
                </button>
              </div>

              <div className="p-5 space-y-5">
                {/* Value comparison */}
                <div>
                  <div className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-muted">
                    <ArrowLeftRight size={13} className="text-teal" /> Value Comparison
                  </div>
                  <div className="space-y-2">
                    <div className="rounded-lg border border-blue-200 bg-blue-50 p-3">
                      <div className="text-[10px] font-bold uppercase text-blue-600">Environment A</div>
                      <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-all font-mono text-xs text-blue-900">
                        {selected.value_env_a === "None" || !selected.value_env_a ? "— not set —" : selected.value_env_a}
                      </pre>
                    </div>
                    <div className="flex justify-center">
                      <div className="rounded-full bg-teal/10 p-1.5">
                        <ArrowLeftRight size={14} className="text-teal rotate-90" />
                      </div>
                    </div>
                    <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
                      <div className="text-[10px] font-bold uppercase text-amber-600">Environment B</div>
                      <pre className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-all font-mono text-xs text-amber-900">
                        {selected.value_env_b === "None" || !selected.value_env_b ? "— not set —" : selected.value_env_b}
                      </pre>
                    </div>
                  </div>
                </div>

                {/* Metadata grid */}
                <div>
                  <div className="mb-2 text-xs font-bold uppercase tracking-wider text-muted">Provenance</div>
                  <div className="grid grid-cols-2 gap-2">
                    <DrawerField label="Env Pair" value={selected.env_pair} />
                    <DrawerField label="Config Tool" value={selected.config_tool} />
                    <DrawerField label="Diff Type" value={selected.diff_type} />
                    <DrawerField label="Category" value={selected.category} />
                    <DrawerField label="Research Cat." value={selected.research_category} />
                    <DrawerField label="Evidence Level" value={selected.evidence_level} />
                    <DrawerField label="Snapshot" value={selected.snapshot_id} />
                    <DrawerField label="Assessment" value={selected.automated_assessment} />
                  </div>
                </div>

                {selected.evidence_notes && selected.evidence_notes !== "None" && (
                  <div className="rounded-lg bg-slate-50 p-3">
                    <div className="text-[10px] font-bold uppercase text-muted">Evidence Notes</div>
                    <p className="mt-1 text-xs text-slate-700">{selected.evidence_notes}</p>
                  </div>
                )}
                {selected.heuristic_rationale && selected.heuristic_rationale !== "None" && (
                  <div className="rounded-lg border border-indigo-100 bg-indigo-50 p-3">
                    <div className="text-[10px] font-bold uppercase text-indigo-600">Heuristic Rationale</div>
                    <p className="mt-1 text-xs text-indigo-800 italic">{selected.heuristic_rationale}</p>
                  </div>
                )}
              </div>
            </motion.div>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}

function DrawerField({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-50 p-2.5">
      <div className="text-[10px] font-semibold uppercase tracking-wider text-muted">{label}</div>
      <div className="mt-0.5 text-xs font-medium text-ink capitalize break-words">{value?.replace(/_/g, " ") || "—"}</div>
    </div>
  );
}

function FilterSelect({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  onChange: (v: string) => void;
}) {
  return (
    <div>
      <label className="text-[0.62rem] font-semibold uppercase tracking-wider text-muted">{label}</label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm text-ink outline-none focus:border-teal"
      >
        {options.map((o) => (
          <option key={o} value={o}>{o}</option>
        ))}
      </select>
    </div>
  );
}

function TreemapContent(props: any) {
  const { x, y, width, height, name, fill } = props;
  if (width < 30 || height < 20) return null;
  return (
    <g>
      <rect x={x} y={y} width={width} height={height} fill={fill} rx={4} stroke="#fff" strokeWidth={2} />
      {width > 50 && height > 25 && (
        <text
          x={x + width / 2}
          y={y + height / 2}
          textAnchor="middle"
          dominantBaseline="central"
          fill="#fff"
          fontSize={Math.min(11, width / 8)}
          fontWeight={600}
        >
          {name}
        </text>
      )}
    </g>
  );
}
