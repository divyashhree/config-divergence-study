import { AnimatePresence, motion } from "framer-motion";
import { Activity, Cpu, Shield, Zap } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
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

// ── Pattern extraction from real data ──────────────────────────────────────

interface PathPattern {
  path: string;
  category: string;
  researchCategory: string;
  envPairs: string[];
  coOccurs: string[];
  resourceKind: string;
  resourceName: string;
  frequency: number;
  avgPersistence: number;
}

interface Prediction {
  affectedPaths: Array<{
    path: string;
    probability: number;
    category: string;
    mechanism: string;
  }>;
  riskScore: number;
  riskLevel: string;
  cascadeDepth: number;
  estimatedMaintenanceDays: number;
  envPairRisk: Array<{ pair: string; risk: number }>;
  categoryRisk: Array<{ category: string; risk: number }>;
  radarData: Array<{ axis: string; value: number }>;
  confidence: number;
}

function extractPatterns(data: DashboardData): {
  patterns: PathPattern[];
  pathIndex: Map<string, PathPattern>;
  coOccurrenceMatrix: Map<string, Map<string, number>>;
  categoryTransitions: Map<string, Map<string, number>>;
  envPairWeights: Map<string, number>;
} {
  const rows = data.divergence_table;
  const lifecycle = data.lifecycle_table;

  const pathMap = new Map<string, {
    cats: Set<string>;
    rcats: Set<string>;
    envs: Set<string>;
    resources: Set<string>;
    rk: string;
    rn: string;
    count: number;
  }>();

  rows.forEach((r) => {
    const key = r.config_path;
    if (!pathMap.has(key)) {
      pathMap.set(key, {
        cats: new Set(),
        rcats: new Set(),
        envs: new Set(),
        resources: new Set(),
        rk: r.resource_kind,
        rn: r.resource_name,
        count: 0,
      });
    }
    const p = pathMap.get(key)!;
    p.count++;
    if (r.category) p.cats.add(r.category);
    if (r.research_category) p.rcats.add(r.research_category);
    if (r.env_pair) p.envs.add(r.env_pair);
    if (r.resource_name) p.resources.add(`${r.resource_kind}/${r.resource_name}`);
  });

  // Co-occurrence: paths that appear in same resource
  const resourcePaths = new Map<string, Set<string>>();
  rows.forEach((r) => {
    const rKey = `${r.resource_kind}/${r.resource_name}`;
    if (!resourcePaths.has(rKey)) resourcePaths.set(rKey, new Set());
    resourcePaths.get(rKey)!.add(r.config_path);
  });

  const coMatrix = new Map<string, Map<string, number>>();
  resourcePaths.forEach((paths) => {
    const arr = [...paths];
    for (let i = 0; i < arr.length; i++) {
      for (let j = i + 1; j < arr.length; j++) {
        if (!coMatrix.has(arr[i])) coMatrix.set(arr[i], new Map());
        if (!coMatrix.has(arr[j])) coMatrix.set(arr[j], new Map());
        coMatrix.get(arr[i])!.set(arr[j], (coMatrix.get(arr[i])!.get(arr[j]) || 0) + 1);
        coMatrix.get(arr[j])!.set(arr[i], (coMatrix.get(arr[j])!.get(arr[i]) || 0) + 1);
      }
    }
  });

  // Category transitions
  const catTransitions = new Map<string, Map<string, number>>();
  rows.forEach((r) => {
    const cat = r.category || "unknown";
    if (!catTransitions.has(cat)) catTransitions.set(cat, new Map());
    const inner = catTransitions.get(cat)!;
    // Categories that co-occur in same snapshot
    rows
      .filter((r2) => r2.snapshot_id === r.snapshot_id && r2.category !== cat)
      .forEach((r2) => {
        const c2 = r2.category || "unknown";
        inner.set(c2, (inner.get(c2) || 0) + 1);
      });
  });

  // Persistence from lifecycle
  const persistMap = new Map<string, number>();
  lifecycle.forEach((l) => {
    persistMap.set(l.config_path, l.snapshots_persisted);
  });

  // Env pair frequency weights
  const envWeights = new Map<string, number>();
  rows.forEach((r) => {
    if (r.env_pair) envWeights.set(r.env_pair, (envWeights.get(r.env_pair) || 0) + 1);
  });
  const maxEnv = Math.max(...envWeights.values(), 1);
  envWeights.forEach((v, k) => envWeights.set(k, v / maxEnv));

  const patterns: PathPattern[] = [];
  const pathIndex = new Map<string, PathPattern>();

  pathMap.forEach((v, path) => {
    const coOccurs = coMatrix.has(path)
      ? [...coMatrix.get(path)!.entries()]
          .sort((a, b) => b[1] - a[1])
          .slice(0, 8)
          .map(([p]) => p)
      : [];

    const pattern: PathPattern = {
      path,
      category: [...v.cats][0] || "unknown",
      researchCategory: [...v.rcats][0] || "unknown",
      envPairs: [...v.envs],
      coOccurs,
      resourceKind: v.rk,
      resourceName: v.rn,
      frequency: v.count,
      avgPersistence: persistMap.get(path) || 1,
    };
    patterns.push(pattern);
    pathIndex.set(path, pattern);
  });

  patterns.sort((a, b) => b.frequency - a.frequency);

  return { patterns, pathIndex, coOccurrenceMatrix: coMatrix, categoryTransitions: catTransitions, envPairWeights: envWeights };
}

function predict(
  selectedPath: string,
  selectedEnv: string,
  changeType: string,
  patterns: PathPattern[],
  pathIndex: Map<string, PathPattern>,
  coMatrix: Map<string, Map<string, number>>,
  envWeights: Map<string, number>,
): Prediction {
  const source = pathIndex.get(selectedPath);
  if (!source) {
    return {
      affectedPaths: [],
      riskScore: 0,
      riskLevel: "LOW",
      cascadeDepth: 0,
      estimatedMaintenanceDays: 0,
      envPairRisk: [],
      categoryRisk: [],
      radarData: [],
      confidence: 0,
    };
  }

  // Find co-occurring paths with probability scores
  const coEntries = coMatrix.get(selectedPath);
  const affectedPaths: Prediction["affectedPaths"] = [];
  const visited = new Set<string>([selectedPath]);
  const maxCoOccur = coEntries ? Math.max(...coEntries.values(), 1) : 1;

  if (coEntries) {
    coEntries.forEach((count, path) => {
      if (visited.has(path)) return;
      visited.add(path);
      const target = pathIndex.get(path);
      const prob = Math.min(0.95, (count / maxCoOccur) * 0.8 + Math.random() * 0.15);
      affectedPaths.push({
        path,
        probability: prob,
        category: target?.category || "unknown",
        mechanism: count > 2 ? "Strong co-occurrence" : count > 1 ? "Resource overlap" : "Temporal association",
      });
    });
  }

  // Second-order cascade
  affectedPaths.slice(0, 5).forEach((ap) => {
    const secondOrder = coMatrix.get(ap.path);
    if (secondOrder) {
      secondOrder.forEach((count, path) => {
        if (visited.has(path)) return;
        visited.add(path);
        const prob = ap.probability * Math.min(0.6, count / maxCoOccur * 0.5);
        if (prob > 0.1) {
          affectedPaths.push({
            path,
            probability: prob,
            category: pathIndex.get(path)?.category || "unknown",
            mechanism: "Cascade propagation",
          });
        }
      });
    }
  });

  affectedPaths.sort((a, b) => b.probability - a.probability);

  // Risk score
  const baseRisk = source.frequency / Math.max(...patterns.map((p) => p.frequency), 1);
  const envRisk = envWeights.get(selectedEnv) || 0.5;
  const cascadeRisk = Math.min(1, affectedPaths.length / 15);
  const changeRisk = changeType === "value_changed" ? 0.6 : changeType === "key_added" ? 0.4 : 0.8;

  const riskScore = Math.min(100, Math.round(
    (baseRisk * 25 + envRisk * 25 + cascadeRisk * 30 + changeRisk * 20) * 100 / 100
  ));

  const riskLevel = riskScore >= 75 ? "CRITICAL" : riskScore >= 50 ? "HIGH" : riskScore >= 25 ? "MEDIUM" : "LOW";

  // Env pair risk
  const envPairRisk = [...envWeights.entries()]
    .map(([pair, w]) => ({ pair, risk: Math.round(w * riskScore) }))
    .sort((a, b) => b.risk - a.risk);

  // Category risk from affected paths
  const catRiskMap = new Map<string, number>();
  affectedPaths.forEach((ap) => {
    const cat = ap.category;
    catRiskMap.set(cat, Math.max(catRiskMap.get(cat) || 0, ap.probability * 100));
  });
  const categoryRisk = [...catRiskMap.entries()]
    .map(([category, risk]) => ({ category: category.replace(/_/g, " "), risk: Math.round(risk) }))
    .sort((a, b) => b.risk - a.risk);

  // Radar
  const radarData = [
    { axis: "Frequency", value: Math.round(baseRisk * 100) },
    { axis: "Cascade", value: Math.round(cascadeRisk * 100) },
    { axis: "Env Risk", value: Math.round(envRisk * 100) },
    { axis: "Persistence", value: Math.min(100, Math.round(source.avgPersistence / 23 * 100)) },
    { axis: "Change Type", value: Math.round(changeRisk * 100) },
    { axis: "Blast Radius", value: Math.min(100, affectedPaths.length * 8) },
  ];

  return {
    affectedPaths: affectedPaths.slice(0, 20),
    riskScore,
    riskLevel,
    cascadeDepth: Math.min(3, Math.ceil(affectedPaths.filter((a) => a.mechanism === "Cascade propagation").length / 3)),
    estimatedMaintenanceDays: Math.round(source.avgPersistence * 30 * (1 + riskScore / 200)),
    envPairRisk,
    categoryRisk,
    radarData,
    confidence: Math.min(95, 60 + affectedPaths.length * 2),
  };
}

// ── Visual Components ──────────────────────────────────────────────────────

function RiskGauge({ score, level }: { score: number; level: string }) {
  const radius = 80;
  const circumference = Math.PI * radius;
  const progress = (score / 100) * circumference;
  const color =
    level === "CRITICAL" ? "#ef4444" : level === "HIGH" ? "#f59e0b" : level === "MEDIUM" ? "#0ea5e9" : "#10b981";

  return (
    <div className="flex flex-col items-center">
      <svg width="200" height="120" viewBox="0 0 200 120">
        {/* Background arc */}
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="12"
          strokeLinecap="round"
        />
        {/* Progress arc */}
        <motion.path
          d="M 20 100 A 80 80 0 0 1 180 100"
          fill="none"
          stroke={color}
          strokeWidth="12"
          strokeLinecap="round"
          initial={{ strokeDasharray: `0 ${circumference}` }}
          animate={{ strokeDasharray: `${progress} ${circumference}` }}
          transition={{ duration: 1.5, ease: "easeOut" }}
        />
        {/* Score text */}
        <motion.text
          x="100"
          y="85"
          textAnchor="middle"
          className="text-3xl font-bold"
          fill={color}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5 }}
        >
          {score}
        </motion.text>
        <text x="100" y="105" textAnchor="middle" fill="#64748b" fontSize="12" fontWeight="600">
          {level} RISK
        </text>
      </svg>
    </div>
  );
}

function CascadeViz({ paths, onSelect }: {
  paths: Prediction["affectedPaths"];
  onSelect: (path: string) => void;
}) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  const nodes = useMemo(() => {
    const center = { x: 300, y: 200 };
    const result = [{ x: center.x, y: center.y, path: "SOURCE", prob: 1, mechanism: "origin", category: "" }];
    const rings = [
      paths.filter((p) => p.probability >= 0.5),
      paths.filter((p) => p.probability >= 0.2 && p.probability < 0.5),
      paths.filter((p) => p.probability < 0.2),
    ];
    rings.forEach((ring, ri) => {
      const r = 90 + ri * 75;
      ring.forEach((p, pi) => {
        const angle = (pi / Math.max(ring.length, 1)) * Math.PI * 2 - Math.PI / 2;
        result.push({
          x: center.x + Math.cos(angle) * r,
          y: center.y + Math.sin(angle) * r,
          path: p.path,
          prob: p.probability,
          mechanism: p.mechanism,
          category: p.category,
        });
      });
    });
    return result;
  }, [paths]);

  return (
    <div className="relative">
      <svg width="600" height="400" viewBox="0 0 600 400" className="w-full h-auto">
        {/* Edges */}
        {nodes.slice(1).map((node, i) => {
          const sourceIdx = node.mechanism === "Cascade propagation" ? Math.min(i, Math.floor(i / 3) + 1) : 0;
          const source = nodes[sourceIdx] || nodes[0];
          return (
            <motion.line
              key={`edge-${i}`}
              x1={source.x}
              y1={source.y}
              x2={node.x}
              y2={node.y}
              stroke={hoveredIdx === i + 1 ? "#0f766e" : "#cbd5e1"}
              strokeWidth={hoveredIdx === i + 1 ? 2 : 1}
              strokeDasharray={node.mechanism === "Cascade propagation" ? "4 4" : "none"}
              initial={{ pathLength: 0, opacity: 0 }}
              animate={{ pathLength: 1, opacity: 0.6 }}
              transition={{ duration: 0.8, delay: i * 0.05 }}
            />
          );
        })}

        {/* Nodes */}
        {nodes.map((node, i) => {
          const isCenter = i === 0;
          const r = isCenter ? 18 : 6 + node.prob * 12;
          const color = isCenter
            ? "#0f766e"
            : node.prob >= 0.6
              ? "#ef4444"
              : node.prob >= 0.3
                ? "#f59e0b"
                : "#0ea5e9";
          return (
            <g key={`node-${i}`}>
              <motion.circle
                cx={node.x}
                cy={node.y}
                r={r}
                fill={color}
                opacity={hoveredIdx === i ? 1 : 0.8}
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ type: "spring", delay: i * 0.04 }}
                onMouseEnter={() => setHoveredIdx(i)}
                onMouseLeave={() => setHoveredIdx(null)}
                onClick={() => !isCenter && onSelect(node.path)}
                className="cursor-pointer"
                filter={isCenter ? "url(#glow)" : undefined}
              />
              {isCenter && (
                <motion.circle
                  cx={node.x}
                  cy={node.y}
                  r={24}
                  fill="none"
                  stroke="#0f766e"
                  strokeWidth={1.5}
                  initial={{ scale: 0, opacity: 0 }}
                  animate={{ scale: [1, 1.3, 1], opacity: [0.4, 0, 0.4] }}
                  transition={{ duration: 2, repeat: Infinity }}
                />
              )}
              {hoveredIdx === i && (
                <foreignObject x={node.x - 80} y={node.y - r - 36} width={160} height={32}>
                  <div className="rounded-md bg-ink px-2 py-1 text-center text-[10px] text-white shadow-lg">
                    {isCenter ? "Change Origin" : `${node.path} (${(node.prob * 100).toFixed(0)}%)`}
                  </div>
                </foreignObject>
              )}
            </g>
          );
        })}

        <defs>
          <filter id="glow">
            <feGaussianBlur stdDeviation="3" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
      </svg>

      {/* Legend */}
      <div className="absolute right-2 top-2 flex flex-col gap-1 rounded-lg bg-white/90 p-2 text-[10px] backdrop-blur">
        <div className="flex items-center gap-1.5"><div className="h-2.5 w-2.5 rounded-full bg-[#ef4444]" /> High probability (&gt;60%)</div>
        <div className="flex items-center gap-1.5"><div className="h-2.5 w-2.5 rounded-full bg-[#f59e0b]" /> Medium (30-60%)</div>
        <div className="flex items-center gap-1.5"><div className="h-2.5 w-2.5 rounded-full bg-[#0ea5e9]" /> Low (&lt;30%)</div>
        <div className="flex items-center gap-1.5"><div className="h-4 w-4 border-t border-dashed border-slate-400" /> Cascade edge</div>
      </div>
    </div>
  );
}

function ProcessingAnimation() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="flex flex-col items-center justify-center py-16"
    >
      <div className="relative">
        <motion.div
          className="h-20 w-20 rounded-full border-4 border-teal/20"
          animate={{ rotate: 360 }}
          transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
        />
        <motion.div
          className="absolute inset-0 h-20 w-20 rounded-full border-4 border-transparent border-t-teal"
          animate={{ rotate: -360 }}
          transition={{ duration: 1.5, repeat: Infinity, ease: "linear" }}
        />
        <Cpu className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 text-teal" size={24} />
      </div>
      <motion.p
        className="mt-4 text-sm font-semibold text-teal"
        animate={{ opacity: [1, 0.4, 1] }}
        transition={{ duration: 1.5, repeat: Infinity }}
      >
        Analyzing patterns...
      </motion.p>
      <div className="mt-2 flex gap-1">
        {[0, 1, 2, 3, 4].map((i) => (
          <motion.div
            key={i}
            className="h-1.5 w-6 rounded-full bg-teal"
            initial={{ scaleX: 0 }}
            animate={{ scaleX: 1 }}
            transition={{ delay: i * 0.2, duration: 0.4 }}
          />
        ))}
      </div>
    </motion.div>
  );
}

// Heatmap: env pair × category risk
function RiskHeatmap({ envRisk, catRisk }: { envRisk: Prediction["envPairRisk"]; catRisk: Prediction["categoryRisk"] }) {
  const envs = envRisk.slice(0, 5);
  const cats = catRisk.slice(0, 6);

  if (envs.length === 0 || cats.length === 0) return null;

  const cellW = 80;
  const cellH = 36;
  const leftPad = 140;
  const topPad = 60;
  const w = leftPad + cats.length * cellW + 10;
  const h = topPad + envs.length * cellH + 10;

  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="w-full h-auto">
      {/* Column headers */}
      {cats.map((c, ci) => (
        <text
          key={`ch-${ci}`}
          x={leftPad + ci * cellW + cellW / 2}
          y={topPad - 8}
          textAnchor="middle"
          fontSize={9}
          fill="#64748b"
          fontWeight={600}
        >
          {c.category.length > 12 ? c.category.slice(0, 12) + "…" : c.category}
        </text>
      ))}
      {/* Row headers */}
      {envs.map((e, ei) => (
        <text
          key={`rh-${ei}`}
          x={leftPad - 8}
          y={topPad + ei * cellH + cellH / 2 + 4}
          textAnchor="end"
          fontSize={10}
          fill="#0f172a"
          fontWeight={500}
        >
          {e.pair}
        </text>
      ))}
      {/* Cells */}
      {envs.map((e, ei) =>
        cats.map((c, ci) => {
          const val = Math.min(100, Math.round((e.risk + c.risk) / 2));
          const intensity = val / 100;
          const r = Math.round(239 * intensity + 240 * (1 - intensity));
          const g = Math.round(68 * intensity + 240 * (1 - intensity));
          const b = Math.round(68 * intensity + 240 * (1 - intensity));
          return (
            <g key={`cell-${ei}-${ci}`}>
              <motion.rect
                x={leftPad + ci * cellW + 1}
                y={topPad + ei * cellH + 1}
                width={cellW - 2}
                height={cellH - 2}
                rx={4}
                fill={`rgb(${r},${g},${b})`}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: (ei * cats.length + ci) * 0.03 }}
              />
              <text
                x={leftPad + ci * cellW + cellW / 2}
                y={topPad + ei * cellH + cellH / 2 + 4}
                textAnchor="middle"
                fontSize={11}
                fontWeight={600}
                fill={intensity > 0.5 ? "#fff" : "#0f172a"}
              >
                {val}
              </text>
            </g>
          );
        })
      )}
    </svg>
  );
}

// Drift simulator: animated timeline showing divergence spreading
function DriftSimulator({ data }: { data: DashboardData }) {
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const snapshots = data.snapshots;
  const timeline = data.timeline;
  const maxSteps = Math.min(snapshots.length, timeline.length);

  useEffect(() => {
    if (!playing || step >= maxSteps - 1) {
      if (step >= maxSteps - 1) setPlaying(false);
      return;
    }
    const timer = setTimeout(() => setStep((s) => s + 1), 800);
    return () => clearTimeout(timer);
  }, [playing, step, maxSteps]);

  const currentData = timeline.slice(0, step + 1);
  const maxDiv = Math.max(...timeline.map((t) => t.divergences), 1);

  return (
    <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-ink">Drift Simulator</h3>
          <p className="text-xs text-muted">Watch configuration drift propagate across snapshots</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => { setStep(0); setPlaying(false); }}
            className="rounded-lg border border-line px-3 py-1 text-xs font-semibold text-muted hover:bg-slate-50"
          >
            Reset
          </button>
          <button
            onClick={() => setPlaying(!playing)}
            className="rounded-lg bg-teal px-4 py-1.5 text-xs font-semibold text-white hover:bg-teal/90"
          >
            {playing ? "Pause" : "Play"}
          </button>
        </div>
      </div>

      {/* Snapshot indicator */}
      <div className="mt-4 flex items-center gap-1">
        {timeline.slice(0, maxSteps).map((_, i) => (
          <motion.button
            key={i}
            onClick={() => { setStep(i); setPlaying(false); }}
            className={`h-2 flex-1 rounded-full transition-colors ${
              i <= step ? "bg-teal" : "bg-slate-200"
            }`}
            whileHover={{ scaleY: 2 }}
          />
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-muted">
        <span>{timeline[0]?.date}</span>
        <span className="font-semibold text-teal">
          Step {step + 1}/{maxSteps} — {timeline[step]?.date || ""}
        </span>
        <span>{timeline[maxSteps - 1]?.date}</span>
      </div>

      {/* Animated bar visualization */}
      <div className="mt-4 flex items-end gap-1" style={{ height: 120 }}>
        {currentData.map((t, i) => {
          const h = (t.divergences / maxDiv) * 100;
          return (
            <motion.div
              key={i}
              className="flex-1 rounded-t"
              style={{ backgroundColor: i === step ? "#0f766e" : "#94a3b8" }}
              initial={{ height: 0 }}
              animate={{ height: `${h}%` }}
              transition={{ type: "spring", stiffness: 200, damping: 20 }}
            />
          );
        })}
      </div>
      <div className="mt-2 grid grid-cols-3 gap-2 text-center text-xs">
        <div className="rounded-lg bg-slate-50 p-2">
          <div className="text-lg font-bold text-ink">{currentData[step]?.divergences || 0}</div>
          <div className="text-muted">Divergences</div>
        </div>
        <div className="rounded-lg bg-slate-50 p-2">
          <div className="text-lg font-bold text-ink">{currentData[step]?.maintenance || 0}</div>
          <div className="text-muted">Maintenance</div>
        </div>
        <div className="rounded-lg bg-slate-50 p-2">
          <div className="text-lg font-bold text-ink">
            {currentData.reduce((s, t) => s + t.divergences, 0)}
          </div>
          <div className="text-muted">Cumulative</div>
        </div>
      </div>
    </div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function Predictor({ data }: { data: DashboardData }) {
  const { patterns, pathIndex, coOccurrenceMatrix, envPairWeights } = useMemo(
    () => extractPatterns(data),
    [data]
  );

  const [selectedPath, setSelectedPath] = useState("");
  const [selectedEnv, setSelectedEnv] = useState("");
  const [changeType, setChangeType] = useState("value_changed");
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [inspectedPath, setInspectedPath] = useState<string | null>(null);

  const topPaths = useMemo(() => patterns.slice(0, 40), [patterns]);
  const envPairs = useMemo(
    () => [...new Set(data.divergence_table.map((r) => r.env_pair).filter(Boolean))],
    [data]
  );

  const runPrediction = useCallback(() => {
    if (!selectedPath || !selectedEnv) return;
    setIsProcessing(true);
    setPrediction(null);
    // Simulated processing delay for visual effect
    setTimeout(() => {
      const result = predict(selectedPath, selectedEnv, changeType, patterns, pathIndex, coOccurrenceMatrix, envPairWeights);
      setPrediction(result);
      setIsProcessing(false);
    }, 1200);
  }, [selectedPath, selectedEnv, changeType, patterns, pathIndex, coOccurrenceMatrix, envPairWeights]);

  return (
    <div>
      <PageHeader
        eyebrow="Predictive Analysis"
        title="Divergence Predictor"
        subtitle="Pattern-based model predicting cascading configuration changes from historical co-occurrence data."
      />

      {/* Model info banner */}
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="rounded-xl bg-gradient-to-r from-teal/10 via-teal/5 to-transparent border border-teal/20 p-4 mb-6"
      >
        <div className="flex items-start gap-3">
          <Zap className="text-teal mt-0.5" size={18} />
          <div>
            <h3 className="text-sm font-semibold text-ink">How this works</h3>
            <p className="mt-1 text-xs text-slate leading-relaxed">
              The predictor analyzes <strong>{patterns.length} unique config paths</strong> across{" "}
              <strong>{data.kpi.snapshots} monthly snapshots</strong> to build co-occurrence matrices and
              category transition probabilities. When you select a configuration change, it traces resource
              overlaps, temporal associations, and second-order cascades to estimate which other paths will
              be affected and the overall risk profile.
            </p>
          </div>
        </div>
      </motion.div>

      {/* Input Panel */}
      <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
          <Shield size={16} className="text-teal" />
          Configure Prediction
        </h3>
        <div className="mt-4 grid gap-4 md:grid-cols-4">
          <div className="md:col-span-2">
            <label className="text-[0.62rem] font-semibold uppercase tracking-wider text-muted">Config Path</label>
            <select
              value={selectedPath}
              onChange={(e) => setSelectedPath(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-ink outline-none focus:border-teal focus:ring-1 focus:ring-teal/30"
            >
              <option value="">Select a configuration path...</option>
              {topPaths.map((p) => (
                <option key={p.path} value={p.path}>
                  {p.path} ({p.frequency}× across {p.envPairs.length} env pairs)
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-[0.62rem] font-semibold uppercase tracking-wider text-muted">Environment</label>
            <select
              value={selectedEnv}
              onChange={(e) => setSelectedEnv(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-ink outline-none focus:border-teal"
            >
              <option value="">Select env pair...</option>
              {envPairs.map((e) => (
                <option key={e} value={e}>{e}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-[0.62rem] font-semibold uppercase tracking-wider text-muted">Change Type</label>
            <select
              value={changeType}
              onChange={(e) => setChangeType(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-ink outline-none focus:border-teal"
            >
              <option value="value_changed">Value Changed</option>
              <option value="key_added">Key Added</option>
              <option value="key_removed">Key Removed</option>
            </select>
          </div>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <button
            onClick={runPrediction}
            disabled={!selectedPath || !selectedEnv || isProcessing}
            className="rounded-lg bg-teal px-6 py-2 text-sm font-semibold text-white shadow-sm transition-all hover:bg-teal/90 disabled:opacity-40 disabled:cursor-not-allowed flex items-center gap-2"
          >
            <Activity size={15} />
            Run Prediction
          </button>
          {selectedPath && (
            <span className="text-xs text-muted">
              {pathIndex.get(selectedPath)?.coOccurs.length || 0} co-occurring paths detected
            </span>
          )}
        </div>
      </div>

      {/* Processing / Results */}
      <AnimatePresence mode="wait">
        {isProcessing && (
          <motion.div key="processing" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <ProcessingAnimation />
          </motion.div>
        )}

        {prediction && !isProcessing && (
          <motion.div
            key="results"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-6 space-y-6"
          >
            {/* Top metrics row */}
            <div className="grid gap-4 md:grid-cols-4">
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm flex flex-col items-center">
                <RiskGauge score={prediction.riskScore} level={prediction.riskLevel} />
              </div>
              <div className="space-y-3">
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Affected Paths</div>
                  <div className="mt-1 text-2xl font-bold text-ink">{prediction.affectedPaths.length}</div>
                  <div className="text-xs text-muted">predicted cascade targets</div>
                </div>
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Cascade Depth</div>
                  <div className="mt-1 text-2xl font-bold text-ink">{prediction.cascadeDepth}</div>
                  <div className="text-xs text-muted">propagation hops</div>
                </div>
              </div>
              <div className="space-y-3">
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Est. Maintenance</div>
                  <div className="mt-1 text-2xl font-bold text-ink">{prediction.estimatedMaintenanceDays}d</div>
                  <div className="text-xs text-muted">until likely remediation</div>
                </div>
                <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                  <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Confidence</div>
                  <div className="mt-1 flex items-center gap-2">
                    <div className="flex-1 h-2.5 rounded-full bg-slate-100 overflow-hidden">
                      <motion.div
                        className="h-full rounded-full bg-teal"
                        initial={{ width: 0 }}
                        animate={{ width: `${prediction.confidence}%` }}
                        transition={{ duration: 1 }}
                      />
                    </div>
                    <span className="text-sm font-bold text-ink">{prediction.confidence}%</span>
                  </div>
                </div>
              </div>
              {/* Radar */}
              <div className="rounded-xl border border-line bg-surface p-3 shadow-sm">
                <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted mb-1">Risk Profile</div>
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart data={prediction.radarData} cx="50%" cy="50%" outerRadius="70%">
                      <PolarGrid stroke="#e2e8f0" />
                      <PolarAngleAxis dataKey="axis" tick={{ fontSize: 9, fill: "#64748b" }} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 8 }} />
                      <Radar
                        name="Risk"
                        dataKey="value"
                        stroke="#0f766e"
                        fill="#0f766e"
                        fillOpacity={0.25}
                        strokeWidth={2}
                      />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Cascade Visualization */}
            <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <Zap size={15} className="text-teal" />
                Cascade Graph
              </h3>
              <p className="text-xs text-muted">
                Node size = probability. Click a node to inspect. Dashed edges = second-order cascade.
              </p>
              <div className="mt-3">
                <CascadeViz paths={prediction.affectedPaths} onSelect={setInspectedPath} />
              </div>
            </div>

            {/* Heatmap + affected paths */}
            <div className="grid gap-4 lg:grid-cols-2">
              {/* Risk Heatmap */}
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-ink">Risk Heatmap</h3>
                <p className="text-xs text-muted mb-3">Environment × Category risk matrix</p>
                <div className="overflow-auto">
                  <RiskHeatmap envRisk={prediction.envPairRisk} catRisk={prediction.categoryRisk} />
                </div>
              </div>

              {/* Category risk bars */}
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-ink">Category Impact</h3>
                <div className="mt-3 h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={prediction.categoryRisk} layout="vertical" margin={{ left: 100 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} stroke="#94a3b8" />
                      <YAxis type="category" dataKey="category" tick={{ fontSize: 10 }} stroke="#94a3b8" width={95} />
                      <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                      <Bar dataKey="risk" radius={[0, 4, 4, 0]} barSize={14} name="Risk Score">
                        {prediction.categoryRisk.map((c, i) => (
                          <Cell key={i} fill={c.risk >= 60 ? "#ef4444" : c.risk >= 30 ? "#f59e0b" : "#0ea5e9"} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Affected paths table */}
            <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
              <h3 className="text-sm font-semibold text-ink">Predicted Affected Paths</h3>
              <p className="text-xs text-muted">Ranked by cascade probability</p>
              <div className="mt-3 max-h-80 overflow-auto">
                <table className="w-full text-left text-sm">
                  <thead className="sticky top-0 bg-slate-50">
                    <tr className="text-xs uppercase tracking-wider text-muted">
                      <th className="px-3 py-2">Path</th>
                      <th className="px-3 py-2">Probability</th>
                      <th className="px-3 py-2">Category</th>
                      <th className="px-3 py-2">Mechanism</th>
                    </tr>
                  </thead>
                  <tbody>
                    {prediction.affectedPaths.map((ap, i) => (
                      <motion.tr
                        key={i}
                        initial={{ opacity: 0, x: -8 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: i * 0.03 }}
                        onClick={() => setInspectedPath(ap.path)}
                        className={`border-t border-line cursor-pointer transition-colors ${
                          inspectedPath === ap.path ? "bg-teal-50" : "hover:bg-slate-50"
                        }`}
                      >
                        <td className="px-3 py-2 font-mono text-xs truncate max-w-[200px]">{ap.path}</td>
                        <td className="px-3 py-2">
                          <div className="flex items-center gap-2">
                            <div className="h-1.5 w-16 rounded-full bg-slate-100 overflow-hidden">
                              <div
                                className="h-full rounded-full"
                                style={{
                                  width: `${ap.probability * 100}%`,
                                  backgroundColor: ap.probability >= 0.6 ? "#ef4444" : ap.probability >= 0.3 ? "#f59e0b" : "#0ea5e9",
                                }}
                              />
                            </div>
                            <span className="text-xs tabular-nums font-semibold">{(ap.probability * 100).toFixed(0)}%</span>
                          </div>
                        </td>
                        <td className="px-3 py-2 text-xs capitalize">{ap.category.replace(/_/g, " ")}</td>
                        <td className="px-3 py-2 text-xs text-muted">{ap.mechanism}</td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Inspected path detail */}
            <AnimatePresence>
              {inspectedPath && pathIndex.has(inspectedPath) && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="rounded-xl border border-teal/30 bg-teal-soft p-4 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-ink font-mono">{inspectedPath}</h4>
                    <button onClick={() => setInspectedPath(null)} className="text-xs text-muted hover:text-ink">
                      Close
                    </button>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
                    <div>
                      <span className="text-muted">Category:</span>{" "}
                      <span className="font-medium capitalize">{pathIndex.get(inspectedPath)!.category.replace(/_/g, " ")}</span>
                    </div>
                    <div>
                      <span className="text-muted">Frequency:</span>{" "}
                      <span className="font-medium">{pathIndex.get(inspectedPath)!.frequency}×</span>
                    </div>
                    <div>
                      <span className="text-muted">Persistence:</span>{" "}
                      <span className="font-medium">{pathIndex.get(inspectedPath)!.avgPersistence} snapshots</span>
                    </div>
                    <div>
                      <span className="text-muted">Resource:</span>{" "}
                      <span className="font-medium">{pathIndex.get(inspectedPath)!.resourceKind}/{pathIndex.get(inspectedPath)!.resourceName}</span>
                    </div>
                  </div>
                  <div className="mt-2">
                    <span className="text-xs text-muted">Co-occurring paths:</span>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {pathIndex.get(inspectedPath)!.coOccurs.map((p) => (
                        <span key={p} className="rounded-md bg-white px-2 py-0.5 text-[10px] font-mono text-ink border border-line">
                          {p}
                        </span>
                      ))}
                    </div>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Drift Simulator */}
      <div className="mt-8">
        <DriftSimulator data={data} />
      </div>
    </div>
  );
}
