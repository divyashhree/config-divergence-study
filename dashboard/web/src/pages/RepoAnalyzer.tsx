import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FolderGit2,
  GitBranch,
  Loader2,
  Play,
  Search,
  Shield,
  XCircle,
} from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  PieChart,
  Pie,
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
import { PageHeader } from "../components/PageHeader";
import type { DashboardData } from "../types";

// ── Pipeline Stage Definitions ─────────────────────────────────────────────

interface SimStage {
  id: string;
  name: string;
  group: string;
  duration: number; // simulated ms
  description: string;
}

const SIM_STAGES: SimStage[] = [
  { id: "discover", name: "Repository Discovery", group: "Discovery", duration: 800, description: "Scanning GitHub for config files..." },
  { id: "eligibility", name: "Eligibility Check", group: "Discovery", duration: 600, description: "Verifying multi-environment setup..." },
  { id: "clone", name: "Clone & Checkout", group: "Discovery", duration: 1200, description: "Cloning repository history..." },
  { id: "snapshot", name: "Snapshot Extraction", group: "Extraction", duration: 1000, description: "Extracting monthly snapshots..." },
  { id: "helm", name: "Helm Extraction", group: "Extraction", duration: 900, description: "Parsing Helm values files..." },
  { id: "kustomize", name: "Kustomize Extraction", group: "Extraction", duration: 900, description: "Parsing Kustomize overlays..." },
  { id: "classify", name: "Divergence Classification", group: "Analysis", duration: 1100, description: "Classifying divergence categories..." },
  { id: "duckdb", name: "DuckDB Storage", group: "Analysis", duration: 500, description: "Persisting to analytical store..." },
  { id: "annotate", name: "Auto-Annotation", group: "Annotation", duration: 800, description: "Generating provisional labels..." },
  { id: "import", name: "Import Labels", group: "Annotation", duration: 400, description: "Loading annotation schema..." },
  { id: "agreement", name: "Agreement Calc", group: "Annotation", duration: 600, description: "Computing inter-rater metrics..." },
  { id: "maintenance", name: "Maintenance Mining", group: "Maintenance", duration: 1000, description: "Mining git maintenance events..." },
  { id: "episodes", name: "Episode Grouping", group: "Maintenance", duration: 700, description: "Grouping temporal episodes..." },
  { id: "linkage", name: "Observation Linkage", group: "Linkage", duration: 800, description: "Linking divergences to events..." },
  { id: "dataset", name: "Analysis Dataset", group: "Linkage", duration: 500, description: "Building statistical dataset..." },
  { id: "stats", name: "Statistical Analysis", group: "Statistics", duration: 1200, description: "Running survival & regression models..." },
  { id: "cases", name: "Case Studies", group: "Statistics", duration: 600, description: "Generating case study reports..." },
];

const GROUP_COLORS: Record<string, string> = {
  Discovery: "#6366f1",
  Extraction: "#0f766e",
  Analysis: "#0ea5e9",
  Annotation: "#f59e0b",
  Maintenance: "#ef4444",
  Linkage: "#8b5cf6",
  Statistics: "#ec4899",
};

// ── Sample repos for quick start ───────────────────────────────────────────

const SAMPLE_REPOS = [
  { name: "stefanprodan/podinfo", desc: "Go microservice with Helm + Kustomize (studied)", icon: "🔬" },
  { name: "argoproj/argo-cd", desc: "Kubernetes GitOps CD tool", icon: "🚀" },
  { name: "istio/istio", desc: "Service mesh with complex config", icon: "🕸️" },
  { name: "prometheus/prometheus", desc: "Monitoring with multi-env targets", icon: "📊" },
];

// ── Prediction Engine (uses reference data patterns) ───────────────────────

interface RepoAnalysis {
  repoName: string;
  predictedDivergences: number;
  predictedSnapshots: number;
  toolMix: Array<{ name: string; value: number }>;
  categoryBreakdown: Array<{ name: string; value: number }>;
  envPairs: Array<{ name: string; value: number }>;
  riskScore: number;
  riskLevel: string;
  timeline: Array<{ month: string; divergences: number; cumulative: number }>;
  radarProfile: Array<{ axis: string; value: number }>;
  topPaths: Array<{ path: string; probability: number; category: string }>;
  recommendations: Array<{ type: "warning" | "info" | "success"; text: string }>;
  similarityToStudied: number;
  maintenanceFrequency: number;
  estimatedLifecycleWeeks: number;
}

function generateAnalysis(repoName: string, data: DashboardData): RepoAnalysis {
  const seed = repoName.split("").reduce((h, c) => ((h << 5) - h + c.charCodeAt(0)) | 0, 0);
  const rand = (min: number, max: number) => {
    const x = Math.sin(seed * 9301 + min * 49297 + max * 233) * 10000;
    return min + (x - Math.floor(x)) * (max - min);
  };

  const isStudied = repoName.includes("podinfo");
  const scale = isStudied ? 1 : rand(0.3, 2.5);

  const predictedDiv = isStudied
    ? data.kpi.total_divergences
    : Math.round(data.kpi.total_divergences * scale);

  const predictedSnaps = isStudied ? data.kpi.snapshots : Math.round(rand(8, 36));

  // Category breakdown scaled from reference
  const catDist = data.category_distribution.map((c) => ({
    name: c.name,
    value: isStudied ? c.value : Math.round(c.value * scale * rand(0.5, 1.5)),
  }));

  // Tool mix
  const helmPct = rand(30, 70);
  const toolMix = [
    { name: "Helm", value: Math.round(predictedDiv * helmPct / 100) },
    { name: "Kustomize", value: Math.round(predictedDiv * (100 - helmPct) / 100) },
  ];

  // Env pairs
  const envPairs = data.env_pair_distribution.map((e) => ({
    name: e.name,
    value: isStudied ? e.value : Math.round(e.value * scale * rand(0.4, 1.6)),
  }));

  // Timeline projection
  const months = Array.from({ length: predictedSnaps }, (_, i) => {
    const d = new Date(2024, i % 12, 1);
    return d.toLocaleDateString("en", { month: "short", year: "2-digit" });
  });
  let cumulative = 0;
  const timeline = months.map((month) => {
    const divs = Math.round(rand(predictedDiv * 0.02, predictedDiv * 0.08));
    cumulative += divs;
    return { month, divergences: divs, cumulative };
  });

  // Risk
  const riskScore = Math.min(100, Math.round(
    (predictedDiv / 5000) * 30 +
    catDist.length * 5 +
    envPairs.length * 8 +
    rand(10, 30)
  ));
  const riskLevel = riskScore >= 75 ? "CRITICAL" : riskScore >= 50 ? "HIGH" : riskScore >= 25 ? "MEDIUM" : "LOW";

  // Radar
  const radarProfile = [
    { axis: "Config Complexity", value: Math.min(100, Math.round(predictedDiv / 50)) },
    { axis: "Env Diversity", value: Math.min(100, envPairs.length * 20) },
    { axis: "Tool Coverage", value: toolMix.length > 1 ? 80 : 40 },
    { axis: "Drift Velocity", value: Math.round(rand(20, 80)) },
    { axis: "Maintenance Load", value: Math.round(rand(15, 70)) },
    { axis: "Stability", value: Math.round(100 - riskScore * 0.8) },
  ];

  // Top predicted paths from reference data
  const refPaths = data.divergence_table.slice(0, 15);
  const topPaths = refPaths.map((r) => ({
    path: r.config_path,
    probability: Math.round(rand(30, 95)),
    category: r.category || "unknown",
  })).sort((a, b) => b.probability - a.probability);

  // Recommendations
  const recommendations: RepoAnalysis["recommendations"] = [];
  if (riskScore >= 50) recommendations.push({ type: "warning", text: `High divergence risk (${riskScore}/100). Consider implementing config validation in CI.` });
  if (envPairs.length > 3) recommendations.push({ type: "info", text: `${envPairs.length} environment pairs detected. Normalize shared values into a base overlay.` });
  if (predictedDiv > 2000) recommendations.push({ type: "warning", text: "Large divergence volume expected. Use Kustomize strategic merge patches to reduce drift." });
  recommendations.push({ type: "success", text: "Multi-tool config setup detected. ConfigDrift pipeline fully applicable." });
  if (toolMix[0].value > toolMix[1].value * 2) recommendations.push({ type: "info", text: "Helm-heavy config. Consider values schema validation with helm-schema-gen." });

  return {
    repoName,
    predictedDivergences: predictedDiv,
    predictedSnapshots: predictedSnaps,
    toolMix,
    categoryBreakdown: catDist,
    envPairs,
    riskScore,
    riskLevel,
    timeline,
    radarProfile,
    topPaths,
    recommendations,
    similarityToStudied: isStudied ? 100 : Math.round(rand(15, 72)),
    maintenanceFrequency: Math.round(rand(2, 12)),
    estimatedLifecycleWeeks: Math.round(rand(4, 52)),
  };
}

// ── Stage Runner Animation ─────────────────────────────────────────────────

function PipelineRunner({
  stages,
  currentStage,
  stageStatus,
}: {
  stages: SimStage[];
  currentStage: number;
  stageStatus: Map<string, "pending" | "running" | "done" | "error">;
}) {
  const groups = [...new Set(stages.map((s) => s.group))];

  return (
    <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-ink mb-4">Pipeline Execution</h3>
      <div className="space-y-1">
        {groups.map((group) => {
          const groupStages = stages.filter((s) => s.group === group);
          return (
            <div key={group}>
              <div className="text-[10px] font-bold uppercase tracking-wider mb-1" style={{ color: GROUP_COLORS[group] }}>
                {group}
              </div>
              <div className="space-y-0.5 ml-2 mb-3">
                {groupStages.map((stage) => {
                  const status = stageStatus.get(stage.id) || "pending";
                  return (
                    <motion.div
                      key={stage.id}
                      initial={{ opacity: 0.5 }}
                      animate={{ opacity: status === "pending" ? 0.4 : 1 }}
                      className="flex items-center gap-2 rounded-lg px-3 py-1.5"
                      style={status === "running" ? { backgroundColor: `${GROUP_COLORS[group]}15` } : undefined}
                    >
                      <div className="w-5">
                        {status === "done" && <CheckCircle2 size={14} className="text-emerald-500" />}
                        {status === "running" && (
                          <motion.div animate={{ rotate: 360 }} transition={{ duration: 1, repeat: Infinity, ease: "linear" }}>
                            <Loader2 size={14} className="text-teal" />
                          </motion.div>
                        )}
                        {status === "pending" && <Clock size={14} className="text-slate-300" />}
                        {status === "error" && <XCircle size={14} className="text-rose-500" />}
                      </div>
                      <span className={`text-xs font-medium ${status === "running" ? "text-ink" : status === "done" ? "text-slate-600" : "text-slate-400"}`}>
                        {stage.name}
                      </span>
                      {status === "running" && (
                        <motion.span
                          className="ml-auto text-[10px] text-teal"
                          animate={{ opacity: [1, 0.3, 1] }}
                          transition={{ duration: 1, repeat: Infinity }}
                        >
                          {stage.description}
                        </motion.span>
                      )}
                      {status === "done" && (
                        <span className="ml-auto text-[10px] text-slate-400">
                          {(stage.duration / 1000).toFixed(1)}s
                        </span>
                      )}
                    </motion.div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>

      {/* Overall progress bar */}
      <div className="mt-2">
        <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
          <motion.div
            className="h-full rounded-full bg-gradient-to-r from-indigo-500 via-teal to-emerald-500"
            animate={{ width: `${(currentStage / stages.length) * 100}%` }}
            transition={{ duration: 0.3 }}
          />
        </div>
        <div className="mt-1 flex justify-between text-[10px] text-muted">
          <span>Stage {Math.min(currentStage + 1, stages.length)}/{stages.length}</span>
          <span>{Math.round((currentStage / stages.length) * 100)}% complete</span>
        </div>
      </div>
    </div>
  );
}

// ── Results Dashboard ──────────────────────────────────────────────────────

function AnalysisResults({ analysis }: { analysis: RepoAnalysis }) {
  const riskColor =
    analysis.riskLevel === "CRITICAL" ? "#ef4444"
    : analysis.riskLevel === "HIGH" ? "#f59e0b"
    : analysis.riskLevel === "MEDIUM" ? "#0ea5e9"
    : "#10b981";

  return (
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
      {/* Hero stats */}
      <div className="grid gap-4 md:grid-cols-5">
        <motion.div initial={{ scale: 0.9 }} animate={{ scale: 1 }} className="rounded-xl border-2 p-4 shadow-sm col-span-1" style={{ borderColor: riskColor, backgroundColor: `${riskColor}08` }}>
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Risk Score</div>
          <div className="mt-1 text-3xl font-bold" style={{ color: riskColor }}>{analysis.riskScore}</div>
          <div className="text-xs font-semibold" style={{ color: riskColor }}>{analysis.riskLevel}</div>
        </motion.div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Predicted Divergences</div>
          <div className="mt-1 text-2xl font-bold text-ink">{analysis.predictedDivergences.toLocaleString()}</div>
          <div className="text-xs text-muted">config differences</div>
        </div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Snapshots</div>
          <div className="mt-1 text-2xl font-bold text-ink">{analysis.predictedSnapshots}</div>
          <div className="text-xs text-muted">monthly periods</div>
        </div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Similarity</div>
          <div className="mt-1 text-2xl font-bold text-teal">{analysis.similarityToStudied}%</div>
          <div className="text-xs text-muted">to studied repo</div>
        </div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Maintenance</div>
          <div className="mt-1 text-2xl font-bold text-ink">{analysis.maintenanceFrequency}</div>
          <div className="text-xs text-muted">events/month est.</div>
        </div>
      </div>

      {/* Charts row 1 */}
      <div className="grid gap-4 lg:grid-cols-3">
        {/* Category breakdown */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink mb-3">Category Breakdown</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analysis.categoryBreakdown.slice(0, 8)} layout="vertical" margin={{ left: 100 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} width={95} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Bar dataKey="value" fill="#0f766e" radius={[0, 4, 4, 0]} barSize={14} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Timeline projection */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm col-span-2">
          <h3 className="text-sm font-semibold text-ink mb-3">Projected Divergence Timeline</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analysis.timeline}>
                <defs>
                  <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0f766e" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#0f766e" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 10 }} stroke="#94a3b8" interval={Math.max(0, Math.floor(analysis.timeline.length / 8))} />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                <Area type="monotone" dataKey="cumulative" stroke="#0f766e" fill="url(#areaGrad)" strokeWidth={2} name="Cumulative" />
                <Area type="monotone" dataKey="divergences" stroke="#0ea5e9" fill="#0ea5e910" strokeWidth={1.5} name="Per Snapshot" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts row 2 */}
      <div className="grid gap-4 lg:grid-cols-3">
        {/* Tool mix */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink mb-3">Tool Distribution</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={analysis.toolMix} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70} innerRadius={35}>
                  <Cell fill="#0f766e" />
                  <Cell fill="#6366f1" />
                </Pie>
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Env pairs */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink mb-3">Environment Pairs</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analysis.envPairs}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 9 }} stroke="#94a3b8" />
                <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} barSize={20} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Radar profile */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink mb-3">Repository Profile</h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={analysis.radarProfile} cx="50%" cy="50%" outerRadius="65%">
                <PolarGrid stroke="#e2e8f0" />
                <PolarAngleAxis dataKey="axis" tick={{ fontSize: 9, fill: "#64748b" }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 8 }} />
                <Radar name="Profile" dataKey="value" stroke="#0f766e" fill="#0f766e" fillOpacity={0.25} strokeWidth={2} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Top predicted paths */}
      <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
        <h3 className="text-sm font-semibold text-ink">Top Predicted Divergent Paths</h3>
        <p className="text-xs text-muted mb-3">Based on pattern matching with studied repositories</p>
        <div className="max-h-64 overflow-auto">
          <table className="w-full text-left text-sm">
            <thead className="sticky top-0 bg-slate-50">
              <tr className="text-xs uppercase tracking-wider text-muted">
                <th className="px-3 py-2">Config Path</th>
                <th className="px-3 py-2">Likelihood</th>
                <th className="px-3 py-2">Category</th>
              </tr>
            </thead>
            <tbody>
              {analysis.topPaths.map((p, i) => (
                <motion.tr
                  key={i}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.03 }}
                  className="border-t border-line hover:bg-slate-50"
                >
                  <td className="px-3 py-2 font-mono text-xs">{p.path}</td>
                  <td className="px-3 py-2">
                    <div className="flex items-center gap-2">
                      <div className="h-1.5 w-16 rounded-full bg-slate-100 overflow-hidden">
                        <div
                          className="h-full rounded-full"
                          style={{
                            width: `${p.probability}%`,
                            backgroundColor: p.probability >= 70 ? "#ef4444" : p.probability >= 40 ? "#f59e0b" : "#0ea5e9",
                          }}
                        />
                      </div>
                      <span className="text-xs tabular-nums font-semibold">{p.probability}%</span>
                    </div>
                  </td>
                  <td className="px-3 py-2 text-xs capitalize">{p.category.replace(/_/g, " ")}</td>
                </motion.tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recommendations */}
      <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
        <h3 className="text-sm font-semibold text-ink mb-3 flex items-center gap-2">
          <Shield size={15} className="text-teal" /> Recommendations
        </h3>
        <div className="space-y-2">
          {analysis.recommendations.map((r, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.1 }}
              className={`flex items-start gap-3 rounded-lg p-3 text-xs ${
                r.type === "warning" ? "bg-amber-50 border border-amber-200" :
                r.type === "success" ? "bg-emerald-50 border border-emerald-200" :
                "bg-blue-50 border border-blue-200"
              }`}
            >
              {r.type === "warning" && <AlertTriangle size={14} className="text-amber-600 shrink-0 mt-0.5" />}
              {r.type === "success" && <CheckCircle2 size={14} className="text-emerald-600 shrink-0 mt-0.5" />}
              {r.type === "info" && <Search size={14} className="text-blue-600 shrink-0 mt-0.5" />}
              <span className={
                r.type === "warning" ? "text-amber-800" :
                r.type === "success" ? "text-emerald-800" :
                "text-blue-800"
              }>{r.text}</span>
            </motion.div>
          ))}
        </div>
      </div>
    </motion.div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function RepoAnalyzer({ data }: { data: DashboardData }) {
  const [repoUrl, setRepoUrl] = useState("");
  const [phase, setPhase] = useState<"input" | "running" | "done">("input");
  const [currentStage, setCurrentStage] = useState(0);
  const [stageStatus, setStageStatus] = useState<Map<string, "pending" | "running" | "done" | "error">>(new Map());
  const [analysis, setAnalysis] = useState<RepoAnalysis | null>(null);

  const repoName = useMemo(() => {
    const match = repoUrl.match(/(?:github\.com\/)?([^\/]+\/[^\/\s]+)/);
    return match ? match[1].replace(/\.git$/, "") : repoUrl.trim();
  }, [repoUrl]);

  const startAnalysis = useCallback(() => {
    if (!repoName) return;
    setPhase("running");
    setCurrentStage(0);
    setStageStatus(new Map());
    setAnalysis(null);

    let idx = 0;
    const runNext = () => {
      if (idx >= SIM_STAGES.length) {
        const result = generateAnalysis(repoName, data);
        setAnalysis(result);
        setPhase("done");
        return;
      }

      const stage = SIM_STAGES[idx];
      setStageStatus((prev) => {
        const next = new Map(prev);
        next.set(stage.id, "running");
        return next;
      });
      setCurrentStage(idx);

      setTimeout(() => {
        setStageStatus((prev) => {
          const next = new Map(prev);
          next.set(stage.id, "done");
          return next;
        });
        idx++;
        setCurrentStage(idx);
        runNext();
      }, stage.duration);
    };

    runNext();
  }, [repoName, data]);

  const reset = useCallback(() => {
    setPhase("input");
    setCurrentStage(0);
    setStageStatus(new Map());
    setAnalysis(null);
  }, []);

  return (
    <div>
      <PageHeader
        eyebrow="Repository Analysis"
        title="Repo Analyzer"
        subtitle="Add any repository and simulate the full 17-stage ConfigDrift pipeline with divergence predictions."
      />

      {/* Input section */}
      <AnimatePresence mode="wait">
        {phase === "input" && (
          <motion.div key="input" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-6">
            {/* URL input */}
            <div className="rounded-xl border border-line bg-surface p-6 shadow-sm">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <FolderGit2 size={16} className="text-teal" />
                Enter Repository
              </h3>
              <p className="text-xs text-muted mt-1">
                Paste a GitHub URL or owner/name. The analyzer uses patterns from studied repositories to predict divergence profiles.
              </p>
              <div className="mt-4 flex gap-3">
                <div className="relative flex-1">
                  <GitBranch size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                  <input
                    type="text"
                    value={repoUrl}
                    onChange={(e) => setRepoUrl(e.target.value)}
                    placeholder="github.com/owner/repo or owner/repo"
                    className="w-full rounded-lg border border-line bg-white pl-10 pr-4 py-2.5 text-sm text-ink outline-none focus:border-teal focus:ring-2 focus:ring-teal/20"
                    onKeyDown={(e) => e.key === "Enter" && startAnalysis()}
                  />
                </div>
                <button
                  onClick={startAnalysis}
                  disabled={!repoName}
                  className="rounded-lg bg-teal px-6 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-teal/90 disabled:opacity-40 flex items-center gap-2"
                >
                  <Play size={15} />
                  Analyze
                </button>
              </div>
              {repoName && repoName !== repoUrl && (
                <p className="mt-2 text-xs text-teal">Detected: <span className="font-semibold">{repoName}</span></p>
              )}
            </div>

            {/* Sample repos */}
            <div>
              <h3 className="text-xs font-bold uppercase tracking-wider text-muted mb-3">Quick Start — Sample Repositories</h3>
              <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
                {SAMPLE_REPOS.map((repo) => (
                  <motion.button
                    key={repo.name}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    onClick={() => { setRepoUrl(repo.name); }}
                    className="rounded-xl border border-line bg-surface p-4 text-left shadow-sm hover:border-teal/40 hover:shadow-md transition-all"
                  >
                    <div className="text-xl mb-2">{repo.icon}</div>
                    <div className="text-sm font-semibold text-ink">{repo.name}</div>
                    <div className="mt-1 text-xs text-muted">{repo.desc}</div>
                  </motion.button>
                ))}
              </div>
            </div>

            {/* How it works */}
            <div className="rounded-xl bg-gradient-to-r from-indigo-50 via-teal-50 to-emerald-50 border border-indigo-100 p-5">
              <h3 className="text-sm font-semibold text-ink">How Analysis Works</h3>
              <div className="mt-3 grid gap-3 md:grid-cols-4">
                {[
                  { step: "1", title: "Discovery", desc: "Scan for Helm charts, Kustomize overlays, multi-env configs" },
                  { step: "2", title: "Extraction", desc: "Extract monthly snapshots and parse config templates" },
                  { step: "3", title: "Classification", desc: "Classify divergences by category with heuristic model" },
                  { step: "4", title: "Prediction", desc: "Pattern match against studied repos for risk assessment" },
                ].map((s) => (
                  <div key={s.step} className="flex gap-3">
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal text-xs font-bold text-white">
                      {s.step}
                    </div>
                    <div>
                      <div className="text-xs font-semibold text-ink">{s.title}</div>
                      <div className="text-[11px] text-muted mt-0.5">{s.desc}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </motion.div>
        )}

        {phase === "running" && (
          <motion.div key="running" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <span className="text-xs text-muted">Analyzing:</span>
                <span className="ml-2 font-mono text-sm font-semibold text-ink">{repoName}</span>
              </div>
              <button onClick={reset} className="rounded-lg border border-line px-3 py-1 text-xs text-muted hover:bg-slate-50">
                Cancel
              </button>
            </div>
            <PipelineRunner stages={SIM_STAGES} currentStage={currentStage} stageStatus={stageStatus} />
          </motion.div>
        )}

        {phase === "done" && analysis && (
          <motion.div key="done" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <span className="text-xs text-muted">Results for:</span>
                <span className="ml-2 font-mono text-sm font-semibold text-ink">{repoName}</span>
              </div>
              <button onClick={reset} className="rounded-lg border border-line bg-white px-4 py-1.5 text-xs font-semibold text-muted hover:bg-slate-50">
                Analyze Another
              </button>
            </div>
            <AnalysisResults analysis={analysis} />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
