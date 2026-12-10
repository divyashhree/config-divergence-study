import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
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

const LABEL_COLORS: Record<string, string> = {
  likely_intentional: "#0f766e",
  potentially_accidental: "#d97706",
  suspicious_review_needed: "#be123c",
  ambiguous_review_needed: "#64748b",
};

const CONF_COLORS: Record<string, string> = {
  high: "#10b981",
  medium: "#f59e0b",
  low: "#ef4444",
};

export function Classification({ data }: { data: DashboardData }) {
  const prov = data.provisional_labels;

  const labelData = prov.labels.map((l) => ({
    ...l,
    displayName: l.name.replace(/_/g, " "),
    fill: LABEL_COLORS[l.name] || "#64748b",
  }));

  const confData = prov.confidence.map((c) => ({
    ...c,
    fill: CONF_COLORS[c.name] || "#64748b",
  }));

  const blockers = [
    { title: "Independent human labels", status: "Not started", detail: "Reviewer worksheets have zero labels" },
    { title: "Repository clusters", status: "Not met", detail: "1 eligible, need 8+ for confirmatory models" },
    { title: "Validated maintenance", status: "Partial", detail: "44 events auto-categorised, no human check" },
  ];

  return (
    <div>
      <PageHeader
        eyebrow="Label Provenance"
        title="Classification Studio"
        subtitle="Provisional labels, confidence assessment, and the annotation workflow status."
      />

      <Callout
        kind="critical"
        title="No human reliability estimate exists"
        body="AI-provisional labels are a screening aid and remain quarantined. No kappa, alpha, or percentage agreement is reported."
      />

      {/* KPIs */}
      <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <KpiCard label="AI Provisional" value={prov.total} note="Screening labels" accent />
        <KpiCard label="Label Types" value={prov.labels.length} note="Distinct classes" />
        <KpiCard label="Human Labels" value={0} note="Pending annotation" />
        <KpiCard label="Repositories" value={1} note="Need multiple clusters" />
      </div>

      {/* Distribution Charts */}
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        {/* Label Distribution Pie */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Label Distribution</h3>
          <div className="mt-3 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={labelData}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={90}
                  dataKey="value"
                  paddingAngle={3}
                  label={({ name, percent }) =>
                    `${name} (${((percent ?? 0) * 100).toFixed(0)}%)`
                  }
                  labelLine={true}
                >
                  {labelData.map((d, i) => (
                    <Cell key={i} fill={d.fill} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Confidence Bar */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink">Confidence Assessment</h3>
          <div className="mt-3 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={confData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12 }} stroke="#94a3b8" />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" radius={[6, 6, 0, 0]} barSize={40} name="Annotations">
                  {confData.map((d, i) => (
                    <Cell key={i} fill={d.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Category breakdown */}
      {prov.categories.length > 0 && (
        <Section title="Annotated Categories" note="Top configuration categories in provisional labels">
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={prov.categories} layout="vertical" margin={{ left: 120 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} stroke="#94a3b8" width={115} />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" fill="#6366f1" radius={[0, 4, 4, 0]} barSize={14} name="Count" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Section>
      )}

      {/* Label counts table */}
      <Section title="Label Summary">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {labelData.map((l) => (
            <div
              key={l.name}
              className="rounded-xl border border-line bg-surface p-4 shadow-sm"
            >
              <div className="flex items-center gap-2">
                <div className="h-3 w-3 rounded-full" style={{ backgroundColor: l.fill }} />
                <span className="text-sm font-medium text-ink capitalize">{l.displayName}</span>
              </div>
              <div className="mt-2 text-2xl font-bold tabular-nums text-ink">
                {l.value.toLocaleString()}
              </div>
              <div className="text-xs text-muted">
                {((l.value / prov.total) * 100).toFixed(1)}% of total
              </div>
            </div>
          ))}
        </div>
      </Section>

      {/* Blockers */}
      <Section title="What Blocks Reliability" note="Prerequisites still missing for confirmatory analysis">
        <div className="space-y-2">
          {blockers.map((b) => (
            <div
              key={b.title}
              className="flex items-center gap-3 rounded-lg border border-line bg-surface px-4 py-2.5 shadow-sm"
            >
              <span className="flex-1 text-sm font-medium text-ink">{b.title}</span>
              <Pill text={b.status} kind={b.status === "Not started" ? "bad" : b.status === "Partial" ? "warn" : "ok"} />
              <span className="text-xs text-muted">{b.detail}</span>
            </div>
          ))}
        </div>
      </Section>
    </div>
  );
}
