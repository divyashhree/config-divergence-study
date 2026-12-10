import { motion } from "framer-motion";
import { CheckCircle2, ChevronLeft, ChevronRight, Circle, Play, RotateCw, SkipForward, XCircle, Zap } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { PageHeader } from "../components/PageHeader";
import type { DashboardData, PipelineStage } from "../types";

const groupColors: Record<string, string> = {
  Discovery: "#6366f1",
  Extraction: "#0f766e",
  Analysis: "#0ea5e9",
  Annotation: "#f59e0b",
  Maintenance: "#ef4444",
  Linkage: "#8b5cf6",
  Statistics: "#ec4899",
};

const groupBlurb: Record<string, string> = {
  Discovery: "Find eligible repos and clone their history.",
  Extraction: "Render Helm + Kustomize configs into comparable snapshots.",
  Analysis: "Classify divergences and persist to the analytical store.",
  Annotation: "Generate labels and measure reviewer agreement.",
  Maintenance: "Mine git history for maintenance events and episodes.",
  Linkage: "Link divergences to maintenance and build the dataset.",
  Statistics: "Run survival + regression models and case studies.",
};

function isDone(status: string) {
  return ["ok", "done", "completed", "success"].includes(status.toLowerCase());
}
function isSkip(status: string) {
  return ["skipped", "skip", "not_run"].includes(status.toLowerCase());
}

function statusIcon(status: string) {
  if (isDone(status)) return <CheckCircle2 size={18} className="text-emerald-500" />;
  if (isSkip(status)) return <SkipForward size={18} className="text-amber-500" />;
  if (status.toLowerCase() === "pending") return <Circle size={18} className="text-slate-300" />;
  return <XCircle size={18} className="text-rose-500" />;
}
function statusLabel(status: string) {
  if (isDone(status)) return "Complete";
  if (isSkip(status)) return "Skipped";
  if (status.toLowerCase() === "pending") return "Pending";
  return status;
}

// ── Serpentine layout helpers ──────────────────────────────────────────────

const COLS = 5;
const CELL_W = 230;
const CELL_H = 150;
const MARGIN = 70;

function nodePos(i: number) {
  const row = Math.floor(i / COLS);
  const col = row % 2 === 0 ? i % COLS : COLS - 1 - (i % COLS);
  return {
    x: MARGIN + col * CELL_W,
    y: MARGIN + row * CELL_H,
  };
}

function buildFlowPath(n: number): string {
  if (n === 0) return "";
  let d = "";
  for (let i = 0; i < n; i++) {
    const p = nodePos(i);
    if (i === 0) {
      d += `M ${p.x} ${p.y}`;
    } else {
      const prev = nodePos(i - 1);
      // Smooth S-curve between consecutive nodes
      const mx = (prev.x + p.x) / 2;
      const my = (prev.y + p.y) / 2;
      d += ` Q ${prev.x} ${my}, ${mx} ${my} T ${p.x} ${p.y}`;
    }
  }
  return d;
}

// ── Animated Flow Reactor ──────────────────────────────────────────────────

function FlowReactor({ stages }: { stages: PipelineStage[] }) {
  const [running, setRunning] = useState(false);
  const [litCount, setLitCount] = useState(0);
  const [hovered, setHovered] = useState<number | null>(null);
  const timers = useRef<number[]>([]);

  const rows = Math.ceil(stages.length / COLS);
  const svgW = MARGIN * 2 + (COLS - 1) * CELL_W;
  const svgH = MARGIN * 2 + (rows - 1) * CELL_H;
  const flowPath = useMemo(() => buildFlowPath(stages.length), [stages.length]);

  const runSim = useCallback(() => {
    timers.current.forEach((t) => clearTimeout(t));
    timers.current = [];
    setRunning(true);
    setLitCount(0);
    stages.forEach((_, i) => {
      const t = window.setTimeout(() => {
        setLitCount(i + 1);
        if (i === stages.length - 1) setRunning(false);
      }, (i + 1) * 420);
      timers.current.push(t);
    });
  }, [stages]);

  useEffect(() => () => timers.current.forEach((t) => clearTimeout(t)), []);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-line bg-gradient-to-br from-[#0b1120] via-[#0f172a] to-[#042f2e] p-5 shadow-lg">
      {/* Header */}
      <div className="relative z-10 flex items-center justify-between">
        <div>
          <h3 className="flex items-center gap-2 text-sm font-bold text-white">
            <Zap size={16} className="text-teal-300" /> Pipeline Reactor
          </h3>
          <p className="text-xs text-slate-400">Live data flow through all {stages.length} stages — press Run to watch a packet travel</p>
        </div>
        <button
          onClick={runSim}
          disabled={running}
          className="flex items-center gap-2 rounded-lg bg-teal px-4 py-2 text-xs font-semibold text-white shadow-lg transition-all hover:bg-teal/80 disabled:opacity-50"
        >
          {running ? <RotateCw size={14} className="animate-spin" /> : <Play size={14} />}
          {running ? "Running…" : "Run Simulation"}
        </button>
      </div>

      {/* SVG flow */}
      <div className="relative z-10 mt-4 overflow-x-auto">
        <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`} className="mx-auto" style={{ minWidth: svgW }}>
          <defs>
            <linearGradient id="flowGrad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#6366f1" />
              <stop offset="50%" stopColor="#0f766e" />
              <stop offset="100%" stopColor="#ec4899" />
            </linearGradient>
            <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="4" result="b" />
              <feMerge>
                <feMergeNode in="b" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Base track */}
          <path d={flowPath} fill="none" stroke="#1e293b" strokeWidth={10} strokeLinecap="round" />
          {/* Gradient track */}
          <motion.path
            id="pipeFlowPath"
            d={flowPath}
            fill="none"
            stroke="url(#flowGrad)"
            strokeWidth={3}
            strokeLinecap="round"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 0.9 }}
            transition={{ duration: 2.5, ease: "easeInOut" }}
          />

          {/* Continuously flowing particles via SMIL */}
          {[0, 1, 2, 3, 4].map((k) => (
            <circle key={k} r={3.5} fill="#5eead4" opacity={0.9}>
              <animateMotion dur="6s" begin={`${k * 1.2}s`} repeatCount="indefinite" rotate="auto">
                <mpath href="#pipeFlowPath" />
              </animateMotion>
            </circle>
          ))}

          {/* Run packet — bright traveling pulse while simulating */}
          {running && (
            <circle r={8} fill="#fbbf24" filter="url(#nodeGlow)">
              <animateMotion dur={`${stages.length * 0.42}s`} repeatCount="1" rotate="auto">
                <mpath href="#pipeFlowPath" />
              </animateMotion>
            </circle>
          )}

          {/* Nodes */}
          {stages.map((stage, i) => {
            const p = nodePos(i);
            const color = groupColors[stage.group] || "#64748b";
            const done = isDone(stage.status);
            const lit = i < litCount;
            const nodeColor = running || litCount > 0 ? (lit ? "#10b981" : "#334155") : color;
            return (
              <g
                key={stage.id}
                transform={`translate(${p.x}, ${p.y})`}
                className="cursor-pointer"
                onMouseEnter={() => setHovered(i)}
                onMouseLeave={() => setHovered(null)}
              >
                {/* Pulse ring */}
                <motion.circle
                  r={22}
                  fill="none"
                  stroke={nodeColor}
                  strokeWidth={1.5}
                  initial={{ scale: 0.8, opacity: 0 }}
                  animate={ lit || (!running && litCount === 0)
                    ? { scale: [1, 1.5, 1], opacity: [0.5, 0, 0.5] }
                    : { opacity: 0 }}
                  transition={{ duration: 2.5, repeat: Infinity, delay: i * 0.1 }}
                />
                {/* Main node */}
                <motion.circle
                  r={18}
                  fill={nodeColor}
                  filter="url(#nodeGlow)"
                  initial={{ scale: 0 }}
                  animate={{ scale: hovered === i ? 1.25 : 1 }}
                  transition={{ type: "spring", stiffness: 300, delay: i * 0.03 }}
                />
                {/* Stage number / check */}
                {lit ? (
                  <g transform="translate(-7,-7)">
                    <motion.path
                      d="M1 7 L5 11 L13 2"
                      fill="none"
                      stroke="#fff"
                      strokeWidth={2.5}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      initial={{ pathLength: 0 }}
                      animate={{ pathLength: 1 }}
                      transition={{ duration: 0.3 }}
                    />
                  </g>
                ) : (
                  <text textAnchor="middle" dy="4" fontSize="12" fontWeight="700" fill="#fff">
                    {stage.id}
                  </text>
                )}

                {/* Label */}
                <text textAnchor="middle" y={38} fontSize="9.5" fontWeight="600" fill="#cbd5e1">
                  {stage.label.length > 22 ? stage.label.slice(0, 20) + "…" : stage.label}
                </text>

                {/* Hover tooltip */}
                {hovered === i && (
                  <foreignObject x={-85} y={-78} width={170} height={54}>
                    <div className="rounded-lg bg-white px-2.5 py-1.5 text-center shadow-xl">
                      <div className="text-[11px] font-bold text-ink leading-tight">{stage.label}</div>
                      <div className="text-[9px] text-muted">{stage.group} · {statusLabel(stage.status)}</div>
                    </div>
                  </foreignObject>
                )}
                {done && !running && litCount === 0 && (
                  <circle cx={13} cy={-13} r={5} fill="#10b981" stroke="#0b1120" strokeWidth={1.5} />
                )}
              </g>
            );
          })}
        </svg>
      </div>

      {/* Floating ambient particles */}
      {[...Array(8)].map((_, i) => (
        <motion.div
          key={i}
          className="absolute rounded-full bg-teal-400/20"
          style={{ width: 4 + (i % 3) * 3, height: 4 + (i % 3) * 3, left: `${8 + i * 11}%`, top: `${15 + (i % 4) * 20}%` }}
          animate={{ y: [0, -14, 0], opacity: [0.2, 0.6, 0.2] }}
          transition={{ duration: 3 + i * 0.5, repeat: Infinity, delay: i * 0.3 }}
        />
      ))}
    </div>
  );
}

// ── Rotating 3D Group Carousel ─────────────────────────────────────────────

function GroupCarousel({ stages }: { stages: PipelineStage[] }) {
  const groups = useMemo(() => [...new Set(stages.map((s) => s.group))], [stages]);
  const [active, setActive] = useState(0);
  const [auto, setAuto] = useState(true);

  useEffect(() => {
    if (!auto) return;
    const t = setInterval(() => setActive((a) => (a + 1) % groups.length), 3000);
    return () => clearInterval(t);
  }, [auto, groups.length]);

  const n = groups.length;
  const angleStep = 360 / n;

  return (
    <div className="rounded-2xl border border-line bg-surface p-5 shadow-sm">
      <div className="flex items-center justify-between mb-2">
        <div>
          <h3 className="text-sm font-bold text-ink">Phase Carousel</h3>
          <p className="text-xs text-muted">Seven phases of the pipeline — auto-rotating 3D ring</p>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => { setActive((a) => (a - 1 + n) % n); setAuto(false); }} className="rounded-lg border border-line p-1.5 text-muted hover:bg-slate-50">
            <ChevronLeft size={14} />
          </button>
          <button onClick={() => setAuto((a) => !a)} className={`rounded-lg px-2.5 py-1.5 text-[10px] font-semibold ${auto ? "bg-teal text-white" : "border border-line text-muted"}`}>
            {auto ? "Auto" : "Paused"}
          </button>
          <button onClick={() => { setActive((a) => (a + 1) % n); setAuto(false); }} className="rounded-lg border border-line p-1.5 text-muted hover:bg-slate-50">
            <ChevronRight size={14} />
          </button>
        </div>
      </div>

      {/* 3D stage */}
      <div className="relative h-72 flex items-center justify-center" style={{ perspective: "1200px" }}>
        <div
          className="relative h-full w-full"
          style={{ transformStyle: "preserve-3d", transform: `translateZ(-320px) rotateY(${-active * angleStep}deg)`, transition: "transform 0.9s cubic-bezier(0.4,0,0.2,1)" }}
        >
          {groups.map((group, i) => {
            const color = groupColors[group] || "#64748b";
            const groupStages = stages.filter((s) => s.group === group);
            const doneN = groupStages.filter((s) => isDone(s.status)).length;
            const isActive = i === active;
            return (
              <div
                key={group}
                className="absolute left-1/2 top-1/2 h-60 w-72"
                style={{
                  transform: `translate(-50%,-50%) rotateY(${i * angleStep}deg) translateZ(320px)`,
                  transformStyle: "preserve-3d",
                }}
              >
                <div
                  className="h-full w-full rounded-2xl border-2 p-4 shadow-xl transition-all"
                  style={{
                    borderColor: color,
                    background: isActive
                      ? `linear-gradient(160deg, ${color}18, #fff)`
                      : "#fff",
                    opacity: isActive ? 1 : 0.4,
                    boxShadow: isActive ? `0 20px 50px -12px ${color}55` : undefined,
                  }}
                >
                  <div className="flex items-center gap-2">
                    <span className="flex h-8 w-8 items-center justify-center rounded-lg text-white text-xs font-bold" style={{ backgroundColor: color }}>
                      {i + 1}
                    </span>
                    <h4 className="text-base font-bold text-ink">{group}</h4>
                  </div>
                  <p className="mt-2 text-xs text-slate-600 leading-relaxed h-10">{groupBlurb[group]}</p>
                  <div className="mt-2 flex items-center justify-between text-xs">
                    <span className="text-muted">{groupStages.length} stages</span>
                    <span className="font-semibold" style={{ color }}>{doneN}/{groupStages.length} done</span>
                  </div>
                  <div className="mt-3 space-y-1">
                    {groupStages.map((s) => (
                      <div key={s.id} className="flex items-center gap-2 text-[11px]">
                        {statusIcon(s.status)}
                        <span className="text-ink truncate">{s.label}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Dots */}
      <div className="mt-2 flex justify-center gap-1.5">
        {groups.map((g, i) => (
          <button
            key={g}
            onClick={() => { setActive(i); setAuto(false); }}
            className="h-2 rounded-full transition-all"
            style={{ width: i === active ? 24 : 8, backgroundColor: i === active ? groupColors[g] : "#cbd5e1" }}
          />
        ))}
      </div>
    </div>
  );
}

// ── 3D Tilt Stage Card ─────────────────────────────────────────────────────

function TiltCard({ stage, color, index }: { stage: PipelineStage; color: string; index: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [tilt, setTilt] = useState({ rx: 0, ry: 0 });

  const onMove = (e: React.MouseEvent) => {
    const el = ref.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5;
    const py = (e.clientY - r.top) / r.height - 0.5;
    setTilt({ rx: -py * 14, ry: px * 14 });
  };
  const done = isDone(stage.status);

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.04 }}
      onMouseMove={onMove}
      onMouseLeave={() => setTilt({ rx: 0, ry: 0 })}
      className="relative w-52 rounded-xl border border-line bg-surface p-3.5 shadow-sm"
      style={{
        transform: `perspective(600px) rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg)`,
        transition: "transform 0.15s ease-out",
        transformStyle: "preserve-3d",
      }}
    >
      <div className="flex items-start gap-3" style={{ transform: "translateZ(20px)" }}>
        <div className="mt-0.5">{statusIcon(stage.status)}</div>
        <div className="min-w-0 flex-1">
          <div className="text-xs font-semibold text-ink leading-tight">{stage.label}</div>
          <div className="mt-0.5 text-[0.65rem] text-muted">Stage {stage.id} · {statusLabel(stage.status)}</div>
          <div className="mt-1.5 h-1 rounded-full" style={{ backgroundColor: done ? color : "#e2e8f0", opacity: 0.7 }} />
        </div>
      </div>
      <div
        className="pointer-events-none absolute inset-0 rounded-xl opacity-0 transition-opacity"
        style={{ background: `radial-gradient(circle at 50% 0%, ${color}12, transparent 70%)`, opacity: tilt.ry !== 0 ? 1 : 0 }}
      />
    </motion.div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function Pipeline({ data }: { data: DashboardData }) {
  const stages = useMemo(() => [...data.pipeline_stages].sort((a, b) => a.id - b.id), [data]);
  const groups = useMemo(() => [...new Set(stages.map((s) => s.group))], [stages]);

  const completed = stages.filter((s) => isDone(s.status)).length;
  const skipped = stages.filter((s) => isSkip(s.status)).length;
  const pct = Math.round((completed / stages.length) * 100);

  const [selectedGroup, setSelectedGroup] = useState<string | null>(null);

  return (
    <div>
      <PageHeader
        eyebrow="17-Stage Research Pipeline"
        title="Pipeline Explorer"
        subtitle="Visual flow of the ConfigDrift pipeline — discovery through statistical analysis and case studies."
      />

      {/* Progress bar */}
      <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <span className="text-2xl font-bold text-ink">{pct}%</span>
            <span className="ml-2 text-sm text-muted">pipeline complete</span>
          </div>
          <div className="flex gap-4 text-sm">
            <span className="text-emerald-600 font-medium">{completed} done</span>
            <span className="text-amber-600 font-medium">{skipped} skipped</span>
            <span className="text-slate-400">{stages.length - completed - skipped} pending</span>
          </div>
        </div>
        <div className="mt-3 h-3 overflow-hidden rounded-full bg-slate-100">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${pct}%` }}
            transition={{ duration: 1, ease: "easeOut" }}
            className="h-full rounded-full bg-gradient-to-r from-teal to-emerald-400"
          />
        </div>
      </div>

      {/* Flow Reactor */}
      <div className="mt-6">
        <FlowReactor stages={stages} />
      </div>

      {/* Rotating carousel */}
      <div className="mt-6">
        <GroupCarousel stages={stages} />
      </div>

      {/* Stage grid by group — 3D tilt cards */}
      <div className="mt-8 space-y-6">
        {groups.map((group) => {
          const groupStages = stages.filter((s) => s.group === group);
          const color = groupColors[group] || "#64748b";
          const open = selectedGroup === null || selectedGroup === group;
          return (
            <motion.div key={group} animate={{ opacity: open ? 1 : 0.35 }}>
              <button
                onClick={() => setSelectedGroup(selectedGroup === group ? null : group)}
                className="flex items-center gap-2 mb-3"
              >
                <div className="h-3 w-3 rounded-full" style={{ backgroundColor: color }} />
                <h3 className="text-sm font-semibold uppercase tracking-wider text-muted">{group}</h3>
                <span className="text-[10px] text-slate-400">({groupStages.length})</span>
              </button>
              <div className="flex flex-wrap gap-3">
                {groupStages.map((stage, i) => (
                  <TiltCard key={stage.id} stage={stage} color={color} index={i} />
                ))}
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
}
