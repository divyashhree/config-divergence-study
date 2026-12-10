import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  Database,
  Eye,
  GitBranch,
  Layers,
  Sparkles,
  TrendingUp,
  Zap,
} from "lucide-react";
import { useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  RadarChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Callout } from "../components/Callout";
import { KpiCard } from "../components/KpiCard";
import type { DashboardData } from "../types";

const PIE_COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#6366f1"];

// ── Workstream definitions ─────────────────────────────────────────────────

interface Workstream {
  name: string;
  status: "complete" | "partial" | "blocked";
  progress: number;
  detail: string;
  metric: string;
  metricValue: string;
  icon: React.ReactNode;
  color: string;
  bgColor: string;
  borderColor: string;
  tasks: Array<{ label: string; done: boolean }>;
}

const workstreams: Workstream[] = [
  {
    name: "Automated Pipeline",
    status: "complete",
    progress: 100,
    detail: "All 17 stages executed successfully. Run artifacts validated and stored.",
    metric: "Stages",
    metricValue: "17/17",
    icon: <Zap size={18} />,
    color: "#10b981",
    bgColor: "#ecfdf5",
    borderColor: "#a7f3d0",
    tasks: [
      { label: "Discovery & eligibility checks", done: true },
      { label: "Helm + Kustomize extraction", done: true },
      { label: "Classification & DuckDB persist", done: true },
      { label: "Maintenance mining & episodes", done: true },
      { label: "Statistical analysis & case studies", done: true },
    ],
  },
  {
    name: "Human Annotation",
    status: "blocked",
    progress: 0,
    detail: "Annotation worksheets generated but no human reviewer has started labeling yet.",
    metric: "Labels",
    metricValue: "0",
    icon: <BookOpen size={18} />,
    color: "#ef4444",
    bgColor: "#fef2f2",
    borderColor: "#fecaca",
    tasks: [
      { label: "Generate annotation worksheets", done: true },
      { label: "Reviewer 1 labeling pass", done: false },
      { label: "Reviewer 2 labeling pass", done: false },
      { label: "Adjudication of disagreements", done: false },
    ],
  },
  {
    name: "Inter-rater Reliability",
    status: "blocked",
    progress: 0,
    detail: "Requires independent human labels from at least 2 reviewers to compute agreement.",
    metric: "Kappa",
    metricValue: "N/A",
    icon: <Eye size={18} />,
    color: "#ef4444",
    bgColor: "#fef2f2",
    borderColor: "#fecaca",
    tasks: [
      { label: "Collect Reviewer 1 labels", done: false },
      { label: "Collect Reviewer 2 labels", done: false },
      { label: "Compute Cohen's Kappa", done: false },
      { label: "Report agreement metrics", done: false },
    ],
  },
  {
    name: "History Mining",
    status: "complete",
    progress: 100,
    detail: "Git history mined for maintenance events. 164 lifecycle signatures extracted.",
    metric: "Signatures",
    metricValue: "164",
    icon: <GitBranch size={18} />,
    color: "#10b981",
    bgColor: "#ecfdf5",
    borderColor: "#a7f3d0",
    tasks: [
      { label: "Mine git commit history", done: true },
      { label: "Extract maintenance events", done: true },
      { label: "Group temporal episodes", done: true },
      { label: "Link to divergence observations", done: true },
    ],
  },
  {
    name: "Maintenance Validation",
    status: "partial",
    progress: 65,
    detail: "44 maintenance events auto-categorised. Manual validation pending for edge cases.",
    metric: "Events",
    metricValue: "44",
    icon: <Layers size={18} />,
    color: "#f59e0b",
    bgColor: "#fffbeb",
    borderColor: "#fde68a",
    tasks: [
      { label: "Auto-categorise maintenance events", done: true },
      { label: "Validate corrective events", done: true },
      { label: "Validate adaptive events", done: false },
      { label: "Edge case manual review", done: false },
    ],
  },
  {
    name: "Repository Cohort",
    status: "partial",
    progress: 12,
    detail: "1 repository passes eligibility. Need 8+ for statistical power. Expansion in progress.",
    metric: "Repos",
    metricValue: "1/8",
    icon: <Database size={18} />,
    color: "#f59e0b",
    bgColor: "#fffbeb",
    borderColor: "#fde68a",
    tasks: [
      { label: "stefanprodan/podinfo ✓", done: true },
      { label: "Scan CNCF landscape repos", done: false },
      { label: "Run eligibility on candidates", done: false },
      { label: "Reach 8+ eligible repos", done: false },
    ],
  },
];

// ── Animated ring gauge ────────────────────────────────────────────────────

function OverallGauge({ completed, partial, blocked }: { completed: number; partial: number; blocked: number }) {
  const total = completed + partial + blocked;
  const pct = Math.round(((completed + partial * 0.5) / total) * 100);
  const r = 60;
  const circ = 2 * Math.PI * r;
  const completedLen = (completed / total) * circ;
  const partialLen = (partial / total) * circ;
  const blockedLen = (blocked / total) * circ;

  return (
    <div className="flex flex-col items-center">
      <svg width="160" height="160" viewBox="0 0 160 160">
        <circle cx="80" cy="80" r={r} fill="none" stroke="#f1f5f9" strokeWidth="14" />
        {/* Blocked (red) */}
        <motion.circle
          cx="80" cy="80" r={r} fill="none"
          stroke="#fca5a5" strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${blockedLen} ${circ - blockedLen}`}
          strokeDashoffset={-(completedLen + partialLen)}
          transform="rotate(-90 80 80)"
          initial={{ strokeDasharray: `0 ${circ}` }}
          animate={{ strokeDasharray: `${blockedLen} ${circ - blockedLen}` }}
          transition={{ duration: 1, delay: 0.6 }}
        />
        {/* Partial (amber) */}
        <motion.circle
          cx="80" cy="80" r={r} fill="none"
          stroke="#fbbf24" strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${partialLen} ${circ - partialLen}`}
          strokeDashoffset={-completedLen}
          transform="rotate(-90 80 80)"
          initial={{ strokeDasharray: `0 ${circ}` }}
          animate={{ strokeDasharray: `${partialLen} ${circ - partialLen}` }}
          transition={{ duration: 1, delay: 0.3 }}
        />
        {/* Complete (green) */}
        <motion.circle
          cx="80" cy="80" r={r} fill="none"
          stroke="#10b981" strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${completedLen} ${circ - completedLen}`}
          transform="rotate(-90 80 80)"
          initial={{ strokeDasharray: `0 ${circ}` }}
          animate={{ strokeDasharray: `${completedLen} ${circ - completedLen}` }}
          transition={{ duration: 1 }}
        />
        <motion.text
          x="80" y="75" textAnchor="middle" fontSize="28" fontWeight="800" fill="#0f172a"
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }}
        >
          {pct}%
        </motion.text>
        <text x="80" y="96" textAnchor="middle" fontSize="10" fill="#64748b" fontWeight="600">
          OVERALL
        </text>
      </svg>
      <div className="mt-2 flex gap-3 text-[10px] font-semibold">
        <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-500" />{completed} Done</span>
        <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full bg-amber-400" />{partial} Partial</span>
        <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-2.5 rounded-full bg-red-300" />{blocked} Blocked</span>
      </div>
    </div>
  );
}

// ── Workstream card ────────────────────────────────────────────────────────

function WorkstreamCard({ ws, index, isExpanded, onToggle }: {
  ws: Workstream;
  index: number;
  isExpanded: boolean;
  onToggle: () => void;
}) {
  const doneTasks = ws.tasks.filter((t) => t.done).length;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08 }}
      className="rounded-xl border-2 overflow-hidden transition-shadow hover:shadow-md cursor-pointer"
      style={{ borderColor: isExpanded ? ws.color : ws.borderColor, backgroundColor: isExpanded ? ws.bgColor : "#fff" }}
      onClick={onToggle}
    >
      {/* Header */}
      <div className="p-4">
        <div className="flex items-start gap-3">
          <div
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-white shadow-sm"
            style={{ backgroundColor: ws.color }}
          >
            {ws.icon}
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-bold text-ink">{ws.name}</h4>
              <div className="flex items-center gap-2">
                <span className="rounded-md px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white"
                  style={{ backgroundColor: ws.color }}>
                  {ws.status === "complete" ? "Done" : ws.status === "partial" ? "In Progress" : "Blocked"}
                </span>
              </div>
            </div>

            {/* Progress bar */}
            <div className="mt-2 flex items-center gap-3">
              <div className="flex-1 h-2 rounded-full bg-slate-100 overflow-hidden">
                <motion.div
                  className="h-full rounded-full"
                  style={{ backgroundColor: ws.color }}
                  initial={{ width: 0 }}
                  animate={{ width: `${ws.progress}%` }}
                  transition={{ duration: 1, delay: index * 0.1 }}
                />
              </div>
              <span className="text-xs font-bold tabular-nums" style={{ color: ws.color }}>
                {ws.progress}%
              </span>
            </div>

            {/* Metric + task count */}
            <div className="mt-2 flex items-center gap-4 text-xs">
              <span className="text-muted">{ws.metric}: <strong className="text-ink">{ws.metricValue}</strong></span>
              <span className="text-muted">Tasks: <strong className="text-ink">{doneTasks}/{ws.tasks.length}</strong></span>
            </div>
          </div>
        </div>
      </div>

      {/* Expandable detail */}
      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="border-t px-4 pb-4 pt-3" style={{ borderColor: ws.borderColor }}>
              <p className="text-xs text-slate-600 leading-relaxed">{ws.detail}</p>
              <div className="mt-3 space-y-1.5">
                {ws.tasks.map((task, ti) => (
                  <motion.div
                    key={ti}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: ti * 0.06 }}
                    className="flex items-center gap-2"
                  >
                    {task.done ? (
                      <CheckCircle2 size={14} className="text-emerald-500 shrink-0" />
                    ) : (
                      <div className="h-3.5 w-3.5 shrink-0 rounded-full border-2 border-slate-300" />
                    )}
                    <span className={`text-xs ${task.done ? "text-slate-500 line-through" : "text-ink font-medium"}`}>
                      {task.label}
                    </span>
                  </motion.div>
                ))}
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

// ── Live pulse dot ─────────────────────────────────────────────────────────

function PulseDot({ color }: { color: string }) {
  return (
    <span className="relative flex h-2.5 w-2.5">
      <motion.span
        className="absolute inline-flex h-full w-full rounded-full opacity-75"
        style={{ backgroundColor: color }}
        animate={{ scale: [1, 1.8, 1], opacity: [0.75, 0, 0.75] }}
        transition={{ duration: 2, repeat: Infinity }}
      />
      <span className="relative inline-flex h-2.5 w-2.5 rounded-full" style={{ backgroundColor: color }} />
    </span>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function CommandCenter({ data }: { data: DashboardData }) {
  const { kpi, timeline, category_distribution, env_pair_distribution, tool_distribution } = data;
  const [expandedWs, setExpandedWs] = useState<number | null>(null);

  const completed = workstreams.filter((w) => w.status === "complete").length;
  const partial = workstreams.filter((w) => w.status === "partial").length;
  const blocked = workstreams.filter((w) => w.status === "blocked").length;

  // Research health radar
  const healthRadar = useMemo(() => [
    { axis: "Pipeline", value: 100 },
    { axis: "Data Volume", value: Math.min(100, Math.round(kpi.total_divergences / 40)) },
    { axis: "Annotation", value: 5 },
    { axis: "Agreement", value: 0 },
    { axis: "Maintenance", value: 70 },
    { axis: "Cohort Size", value: 12 },
  ], [kpi]);

  return (
    <div>
      {/* Hero — enhanced with animated particles */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0f172a] via-[#1e293b] to-[#134e4a] p-6 text-white shadow-lg"
      >
        {/* Animated bg dots */}
        {[...Array(6)].map((_, i) => (
          <motion.div
            key={i}
            className="absolute rounded-full bg-teal/10"
            style={{
              width: 60 + i * 20,
              height: 60 + i * 20,
              left: `${10 + i * 15}%`,
              top: `${20 + (i % 3) * 25}%`,
            }}
            animate={{
              y: [0, -10, 0],
              opacity: [0.1, 0.25, 0.1],
            }}
            transition={{ duration: 3 + i, repeat: Infinity, delay: i * 0.4 }}
          />
        ))}

        <div className="relative z-10 flex items-start justify-between">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold tracking-tight">ConfigDrift Research Platform</h1>
              <PulseDot color="#10b981" />
            </div>
            <p className="mt-1 text-sm text-slate-300">
              Empirical Study of Cross-Environment Configuration Divergence in Cloud-Native Kubernetes Projects
            </p>
          </div>
          <motion.div
            animate={{ scale: [1, 1.05, 1] }}
            transition={{ duration: 3, repeat: Infinity }}
            className="rounded-lg border border-amber-500/40 bg-amber-500/20 px-3 py-1 text-xs font-bold text-amber-200"
          >
            Pilot Dataset
          </motion.div>
        </div>

        <div className="relative z-10 mt-4 flex flex-wrap gap-2">
          {[
            { label: "Run", value: data.run_id },
            { label: "Repo", value: data.repo_id },
            { label: "Snapshots", value: String(kpi.snapshots) },
            { label: "Divergences", value: kpi.total_divergences.toLocaleString() },
            { label: "Signatures", value: String(kpi.lifecycle_signatures) },
          ].map((t, i) => (
            <motion.span
              key={t.label}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 + i * 0.08 }}
              className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs text-slate-200 backdrop-blur"
            >
              <span className="text-slate-400">{t.label}:</span> {t.value}
            </motion.span>
          ))}
        </div>
      </motion.div>

      {/* KPI Grid — with animated counters */}
      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        <KpiCard label="Snapshots" value={kpi.snapshots} note="Monthly states" icon={<Clock size={16} />} delay={0} accent />
        <KpiCard label="Divergences" value={kpi.total_divergences} note="Raw observations" icon={<Activity size={16} />} delay={0.05} accent />
        <KpiCard label="Helm Values" value={kpi.helm_divergences} note="Interpretable layer" icon={<Layers size={16} />} delay={0.1} />
        <KpiCard label="Signatures" value={kpi.lifecycle_signatures} note="Tracked changes" icon={<GitBranch size={16} />} delay={0.15} />
        <KpiCard label="Maintenance" value={kpi.maintenance_events} note="Mined commits" icon={<Database size={16} />} delay={0.2} />
      </div>

      <Callout
        kind="info"
        title="What this dashboard reports"
        body="Observed configuration differences from one public Helm and Kustomize repository, persistence across 23 monthly snapshots, and auto-mined maintenance activity. It does not report causal effects, human agreement, or generalization."
      />

      {/* ═══════════════ STUDY PROGRESS — Redesigned ═══════════════ */}
      <div className="mt-8">
        <div className="flex items-center gap-3 mb-5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-teal to-emerald-500 text-white">
            <Sparkles size={16} />
          </div>
          <div>
            <h2 className="text-base font-bold text-ink">Study Progress</h2>
            <p className="text-xs text-muted">Interactive workstream tracker — click to expand details</p>
          </div>
        </div>

        <div className="grid gap-5 lg:grid-cols-[1fr_200px]">
          {/* Workstream cards — 2-column grid */}
          <div className="grid gap-3 sm:grid-cols-2">
            {workstreams.map((ws, i) => (
              <WorkstreamCard
                key={ws.name}
                ws={ws}
                index={i}
                isExpanded={expandedWs === i}
                onToggle={() => setExpandedWs(expandedWs === i ? null : i)}
              />
            ))}
          </div>

          {/* Right sidebar — gauge + radar */}
          <div className="space-y-4">
            <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
              <OverallGauge completed={completed} partial={partial} blocked={blocked} />
            </div>

            <div className="rounded-xl border border-line bg-surface p-3 shadow-sm">
              <h4 className="text-[10px] font-bold uppercase tracking-wider text-muted mb-1">Research Health</h4>
              <div className="h-40">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={healthRadar} cx="50%" cy="50%" outerRadius="65%">
                    <PolarGrid stroke="#e2e8f0" />
                    <PolarAngleAxis dataKey="axis" tick={{ fontSize: 8, fill: "#64748b" }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} />
                    <Radar dataKey="value" stroke="#0f766e" fill="#0f766e" fillOpacity={0.2} strokeWidth={2} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Quick actions */}
            <div className="rounded-xl border border-line bg-surface p-3 shadow-sm space-y-1.5">
              <h4 className="text-[10px] font-bold uppercase tracking-wider text-muted mb-2">Next Steps</h4>
              {[
                { text: "Start human annotation", urgent: true },
                { text: "Expand repository cohort", urgent: true },
                { text: "Validate maintenance events", urgent: false },
              ].map((action, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.8 + i * 0.1 }}
                  className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-xs ${
                    action.urgent ? "bg-rose-50 text-rose-700" : "bg-slate-50 text-slate-600"
                  }`}
                >
                  {action.urgent ? <AlertTriangle size={11} /> : <ArrowRight size={11} />}
                  <span className="font-medium">{action.text}</span>
                </motion.div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Timeline Chart */}
      {timeline.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
          className="mt-8 rounded-xl border border-line bg-surface p-5 shadow-sm"
        >
          <div className="flex items-center gap-2 mb-1">
            <TrendingUp size={16} className="text-teal" />
            <h3 className="text-sm font-semibold text-ink">Observation Timeline</h3>
          </div>
          <p className="text-xs text-muted">Monthly divergence volume and maintenance events across {kpi.snapshots} snapshots</p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={timeline}>
                <defs>
                  <linearGradient id="gDiv" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0f766e" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#0f766e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis yAxisId="left" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area yAxisId="left" type="monotone" dataKey="divergences" stroke="#0f766e" fill="url(#gDiv)" strokeWidth={2} name="Divergences" />
                <Bar yAxisId="right" dataKey="maintenance" fill="#0b2038" name="Maintenance Events" radius={[3, 3, 0, 0]} barSize={18} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      )}

      {/* Distribution Charts */}
      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm lg:col-span-2">
          <h3 className="text-sm font-semibold text-ink">Category Distribution</h3>
          <div className="mt-3 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={category_distribution} layout="vertical" margin={{ left: 100 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} stroke="#94a3b8" width={95} />
                <Tooltip contentStyle={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 8, fontSize: 12 }} />
                <Bar dataKey="value" fill="#0f766e" radius={[0, 4, 4, 0]} barSize={16} name="Observations" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="space-y-4">
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
            <h3 className="text-sm font-semibold text-ink">Tool Mix</h3>
            <div className="mt-2 h-28">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={tool_distribution} cx="50%" cy="50%" innerRadius={28} outerRadius={48} dataKey="value" paddingAngle={3}>
                    {tool_distribution.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
            <h3 className="text-sm font-semibold text-ink">Env Pairs</h3>
            <div className="mt-2 h-28">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={env_pair_distribution} cx="50%" cy="50%" innerRadius={28} outerRadius={48} dataKey="value" paddingAngle={2}>
                    {env_pair_distribution.map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
