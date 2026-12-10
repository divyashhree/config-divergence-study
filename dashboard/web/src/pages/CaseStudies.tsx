import { motion } from "framer-motion";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { KpiCard } from "../components/KpiCard";
import { PageHeader } from "../components/PageHeader";
import type { DashboardData } from "../types";

const COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#6366f1", "#14b8a6"];

export function CaseStudies({ data }: { data: DashboardData }) {
  const cases = data.case_studies;

  if (!cases.length) {
    return (
      <div>
        <PageHeader
          eyebrow="Qualitative Evidence"
          title="Case Studies"
          subtitle="Real repository examples illustrating configuration divergences."
        />
        <div className="mt-8 rounded-xl border border-line bg-surface p-8 text-center shadow-sm">
          <p className="text-muted">No case studies found for this run.</p>
        </div>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow="Qualitative Evidence"
        title="Case Studies"
        subtitle="Real repository examples showing why configuration divergences occur and their maintenance context."
      />

      {cases.map((cs, idx) => {
        const catData = Object.entries(cs.categories || {})
          .map(([name, value]) => ({ name, value }))
          .sort((a, b) => b.value - a.value);
        const envData = Object.entries(cs.env_pairs || {})
          .map(([name, value]) => ({ name, value }))
          .sort((a, b) => b.value - a.value);
        const resCatData = Object.entries(cs.research_categories || {})
          .map(([name, value]) => ({ name: name.replace(/_/g, " "), value }))
          .sort((a, b) => b.value - a.value);
        const exemplars = cs.exemplar_divergences || [];

        return (
          <motion.div
            key={idx}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.1 }}
            className="mt-6 rounded-xl border border-line bg-surface p-5 shadow-sm"
          >
            <h2 className="text-lg font-bold text-ink">{cs.repo_id}</h2>

            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              <KpiCard label="Snapshots" value={cs.n_snapshots} accent />
              <KpiCard label="Divergences" value={cs.n_divergences} />
              <KpiCard label="Maint Episodes" value={cs.maintenance_episodes || 0} />
              <KpiCard label="Corrective" value={cs.corrective_events || 0} />
            </div>

            <div className="mt-5 grid gap-4 lg:grid-cols-3">
              {/* Category bar */}
              <div className="rounded-lg border border-line p-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted">Categories</h4>
                <div className="mt-2 h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={catData} layout="vertical" margin={{ left: 80 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 10 }} stroke="#94a3b8" />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} stroke="#94a3b8" width={75} />
                      <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]} barSize={12}>
                        {catData.map((_, i) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Env pair pie */}
              <div className="rounded-lg border border-line p-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted">Environment Pairs</h4>
                <div className="mt-2 h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={envData}
                        cx="50%"
                        cy="50%"
                        innerRadius={35}
                        outerRadius={65}
                        dataKey="value"
                        paddingAngle={3}
                      >
                        {envData.map((_, i) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                      <Legend wrapperStyle={{ fontSize: 10 }} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Research categories */}
              <div className="rounded-lg border border-line p-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted">Research Categories</h4>
                <div className="mt-2 h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={resCatData} layout="vertical" margin={{ left: 100 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 10 }} stroke="#94a3b8" />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} stroke="#94a3b8" width={95} />
                      <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                      <Bar dataKey="value" fill="#8b5cf6" radius={[0, 4, 4, 0]} barSize={12} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Exemplars */}
            {exemplars.length > 0 && (
              <div className="mt-4">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted">
                  Exemplar Divergences
                </h4>
                <div className="mt-2 overflow-auto rounded-lg border border-line">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50">
                      <tr className="text-[0.6rem] uppercase tracking-wider text-muted">
                        <th className="px-3 py-2">Env Pair</th>
                        <th className="px-3 py-2">Config Path</th>
                        <th className="px-3 py-2">Category</th>
                        <th className="px-3 py-2">Evidence</th>
                      </tr>
                    </thead>
                    <tbody>
                      {exemplars.slice(0, 10).map((ex, i) => (
                        <tr key={i} className="border-t border-line">
                          <td className="px-3 py-2">{ex.env_pair}</td>
                          <td className="px-3 py-2 font-mono truncate max-w-[200px]">{ex.config_path}</td>
                          <td className="px-3 py-2 capitalize">{ex.research_category?.replace(/_/g, " ")}</td>
                          <td className="px-3 py-2">{ex.evidence_level}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </motion.div>
        );
      })}
    </div>
  );
}
