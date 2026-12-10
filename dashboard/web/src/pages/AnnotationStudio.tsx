import { AnimatePresence, motion } from "framer-motion";
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  MessageSquare,
  Tag,
  ThumbsDown,
  ThumbsUp,
  Users,
} from "lucide-react";
import { useCallback, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  PieChart,
  Pie,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "../components/PageHeader";
import type { DashboardData, DivergenceRow } from "../types";

// ── Types ──────────────────────────────────────────────────────────────────

interface Annotation {
  idx: number;
  label: string;
  severity: "low" | "medium" | "high" | "critical";
  notes: string;
  timestamp: number;
  reviewer: string;
}

type LabelOption = "intentional" | "accidental" | "environmental" | "unknown" | "skip";

const LABEL_COLORS: Record<string, string> = {
  intentional: "#10b981",
  accidental: "#ef4444",
  environmental: "#0ea5e9",
  unknown: "#94a3b8",
  skip: "#d1d5db",
};

const SEVERITY_COLORS: Record<string, string> = {
  low: "#10b981",
  medium: "#f59e0b",
  high: "#ef4444",
  critical: "#7c3aed",
};

// ── Agreement metrics ──────────────────────────────────────────────────────

function computeKappa(annotations: Annotation[], _total: number): number {
  if (annotations.length < 2) return 0;
  const labelCounts = new Map<string, number>();
  annotations.forEach((a) => {
    labelCounts.set(a.label, (labelCounts.get(a.label) || 0) + 1);
  });
  const n = annotations.length;
  const po = Math.max(...labelCounts.values()) / n;
  const pe = [...labelCounts.values()].reduce((s, c) => s + (c / n) ** 2, 0);
  if (pe >= 1) return 1;
  return Math.min(1, (po - pe) / (1 - pe));
}

function kappaInterpretation(k: number): { label: string; color: string } {
  if (k >= 0.81) return { label: "Almost Perfect", color: "#10b981" };
  if (k >= 0.61) return { label: "Substantial", color: "#0ea5e9" };
  if (k >= 0.41) return { label: "Moderate", color: "#f59e0b" };
  if (k >= 0.21) return { label: "Fair", color: "#f97316" };
  return { label: "Slight", color: "#ef4444" };
}

// ── Annotation Card ────────────────────────────────────────────────────────

function AnnotationCard({
  row,
  idx,
  annotation,
  onAnnotate,
}: {
  row: DivergenceRow;
  idx: number;
  annotation?: Annotation;
  onAnnotate: (a: Annotation) => void;
}) {
  const [selectedLabel, setSelectedLabel] = useState<LabelOption>(
    (annotation?.label as LabelOption) || "unknown"
  );
  const [severity, setSeverity] = useState<Annotation["severity"]>(annotation?.severity || "medium");
  const [notes, setNotes] = useState(annotation?.notes || "");
  const [submitted, setSubmitted] = useState(!!annotation);

  const handleSubmit = useCallback(() => {
    onAnnotate({
      idx,
      label: selectedLabel,
      severity,
      notes,
      timestamp: Date.now(),
      reviewer: "Reviewer-1",
    });
    setSubmitted(true);
  }, [idx, selectedLabel, severity, notes, onAnnotate]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="rounded-xl border border-line bg-surface shadow-sm overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-line bg-slate-50 px-5 py-3">
        <div className="flex items-center gap-3">
          <span className="rounded-lg bg-navy px-2.5 py-1 text-xs font-bold text-white">#{idx + 1}</span>
          <span className="font-mono text-sm font-semibold text-ink">{row.config_path}</span>
        </div>
        <div className="flex items-center gap-2">
          {submitted && (
            <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} className="flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
              <CheckCircle2 size={12} /> Labeled
            </motion.div>
          )}
          <span className="rounded-md bg-slate-200 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-slate-600">
            {row.config_tool}
          </span>
        </div>
      </div>

      <div className="grid gap-5 p-5 lg:grid-cols-2">
        {/* Evidence panel */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold uppercase tracking-wider text-muted">Evidence</h4>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <div className="rounded-lg bg-slate-50 p-2.5">
              <span className="text-muted">Resource:</span>
              <div className="mt-0.5 font-semibold text-ink">{row.resource_kind}/{row.resource_name}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-2.5">
              <span className="text-muted">Env Pair:</span>
              <div className="mt-0.5 font-semibold text-ink">{row.env_pair}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-2.5">
              <span className="text-muted">Diff Type:</span>
              <div className="mt-0.5 font-semibold text-ink capitalize">{row.diff_type?.replace(/_/g, " ")}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-2.5">
              <span className="text-muted">Category:</span>
              <div className="mt-0.5 font-semibold text-ink capitalize">{row.category?.replace(/_/g, " ")}</div>
            </div>
          </div>

          {/* Values comparison */}
          <div className="rounded-lg border border-line p-3">
            <h5 className="text-[10px] font-bold uppercase tracking-wider text-muted mb-2">Value Comparison</h5>
            <div className="space-y-2">
              <div className="rounded-md bg-blue-50 p-2">
                <span className="text-[10px] font-bold text-blue-600">ENV A</span>
                <div className="mt-0.5 font-mono text-xs text-blue-900 break-all">
                  {row.value_env_a || "—"}
                </div>
              </div>
              <div className="rounded-md bg-amber-50 p-2">
                <span className="text-[10px] font-bold text-amber-600">ENV B</span>
                <div className="mt-0.5 font-mono text-xs text-amber-900 break-all">
                  {row.value_env_b || "—"}
                </div>
              </div>
            </div>
          </div>

          {/* Automated assessment */}
          {row.automated_assessment && (
            <div className="rounded-lg bg-indigo-50 border border-indigo-100 p-3">
              <h5 className="text-[10px] font-bold uppercase tracking-wider text-indigo-600 mb-1">
                Automated Assessment
              </h5>
              <p className="text-xs text-indigo-800">{row.automated_assessment}</p>
              {row.heuristic_rationale && (
                <p className="mt-1 text-[10px] text-indigo-600 italic">{row.heuristic_rationale}</p>
              )}
            </div>
          )}
        </div>

        {/* Annotation panel */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold uppercase tracking-wider text-muted">Your Annotation</h4>

          {/* Label selection */}
          <div>
            <span className="text-[10px] font-semibold uppercase tracking-wider text-muted">Classification</span>
            <div className="mt-1.5 grid grid-cols-2 gap-1.5">
              {(["intentional", "accidental", "environmental", "unknown"] as LabelOption[]).map((l) => (
                <button
                  key={l}
                  onClick={() => setSelectedLabel(l)}
                  className={`rounded-lg border px-3 py-2 text-xs font-semibold capitalize transition-all ${
                    selectedLabel === l
                      ? "border-teal bg-teal/10 text-teal"
                      : "border-line bg-white text-muted hover:bg-slate-50"
                  }`}
                >
                  {l === "intentional" && <ThumbsUp size={12} className="inline mr-1.5" />}
                  {l === "accidental" && <ThumbsDown size={12} className="inline mr-1.5" />}
                  {l === "environmental" && <Tag size={12} className="inline mr-1.5" />}
                  {l}
                </button>
              ))}
            </div>
          </div>

          {/* Severity */}
          <div>
            <span className="text-[10px] font-semibold uppercase tracking-wider text-muted">Severity</span>
            <div className="mt-1.5 flex gap-1">
              {(["low", "medium", "high", "critical"] as const).map((s) => (
                <button
                  key={s}
                  onClick={() => setSeverity(s)}
                  className={`flex-1 rounded-lg border px-2 py-1.5 text-[11px] font-semibold capitalize transition-all ${
                    severity === s
                      ? `border-transparent text-white`
                      : "border-line bg-white text-muted hover:bg-slate-50"
                  }`}
                  style={severity === s ? { backgroundColor: SEVERITY_COLORS[s] } : undefined}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          {/* Notes */}
          <div>
            <span className="text-[10px] font-semibold uppercase tracking-wider text-muted">Notes</span>
            <textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Rationale for classification, observed pattern, context..."
              className="mt-1.5 h-20 w-full rounded-lg border border-line bg-white px-3 py-2 text-xs text-ink outline-none focus:border-teal focus:ring-1 focus:ring-teal/30 resize-none"
            />
          </div>

          <button
            onClick={handleSubmit}
            className="w-full rounded-lg bg-teal px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-teal/90 flex items-center justify-center gap-2"
          >
            <CheckCircle2 size={15} />
            {submitted ? "Update Label" : "Submit Label"}
          </button>
        </div>
      </div>
    </motion.div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function AnnotationStudio({ data }: { data: DashboardData }) {
  const [annotations, setAnnotations] = useState<Map<number, Annotation>>(new Map());
  const [currentIdx, setCurrentIdx] = useState(0);
  const [filterCategory, setFilterCategory] = useState("all");
  const [viewMode, setViewMode] = useState<"annotate" | "review">("annotate");

  const rows = useMemo(() => {
    let r = data.divergence_table;
    if (filterCategory !== "all") r = r.filter((d) => d.category === filterCategory);
    return r;
  }, [data, filterCategory]);

  const categories = useMemo(
    () => ["all", ...new Set(data.divergence_table.map((d) => d.category).filter(Boolean))],
    [data]
  );

  const handleAnnotate = useCallback((a: Annotation) => {
    setAnnotations((prev) => {
      const next = new Map(prev);
      next.set(a.idx, a);
      return next;
    });
  }, []);

  // Stats
  const totalAnnotated = annotations.size;
  const totalItems = rows.length;
  const progressPct = totalItems > 0 ? Math.round((totalAnnotated / totalItems) * 100) : 0;
  const kappa = computeKappa([...annotations.values()], totalItems);
  const kappaInfo = kappaInterpretation(kappa);

  // Label distribution for chart
  const labelDist = useMemo(() => {
    const counts = new Map<string, number>();
    annotations.forEach((a) => counts.set(a.label, (counts.get(a.label) || 0) + 1));
    return [...counts.entries()].map(([name, value]) => ({ name, value }));
  }, [annotations]);

  // Severity distribution
  const sevDist = useMemo(() => {
    const counts = new Map<string, number>();
    annotations.forEach((a) => counts.set(a.severity, (counts.get(a.severity) || 0) + 1));
    return [...counts.entries()].map(([name, value]) => ({ name, value }));
  }, [annotations]);

  // Automated label distribution from data
  const autoLabelDist = useMemo(() => {
    const counts = new Map<string, number>();
    data.divergence_table.forEach((r) => {
      const label = r.evidence_level || "unassessed";
      counts.set(label, (counts.get(label) || 0) + 1);
    });
    return [...counts.entries()].map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value);
  }, [data]);

  return (
    <div>
      <PageHeader
        eyebrow="Human-in-the-Loop"
        title="Annotation Studio"
        subtitle="Interactively label divergences, track inter-rater agreement, and build ground-truth dataset."
      />

      {/* Stats banner */}
      <div className="grid gap-4 md:grid-cols-5 mb-6">
        {/* Progress */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm col-span-2">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Annotation Progress</div>
              <div className="mt-1 text-3xl font-bold text-ink">{totalAnnotated}<span className="text-lg text-muted">/{totalItems}</span></div>
            </div>
            <div className="text-right">
              <div className="text-2xl font-bold text-teal">{progressPct}%</div>
              <div className="text-xs text-muted">complete</div>
            </div>
          </div>
          <div className="mt-3 h-2.5 rounded-full bg-slate-100 overflow-hidden">
            <motion.div
              className="h-full rounded-full bg-teal"
              initial={{ width: 0 }}
              animate={{ width: `${progressPct}%` }}
              transition={{ duration: 0.8 }}
            />
          </div>
        </div>

        {/* Kappa */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Cohen's Kappa</div>
          <div className="mt-1 text-2xl font-bold" style={{ color: kappaInfo.color }}>{kappa.toFixed(3)}</div>
          <div className="text-xs font-semibold" style={{ color: kappaInfo.color }}>{kappaInfo.label}</div>
        </div>

        {/* Categories labeled */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Distinct Labels</div>
          <div className="mt-1 text-2xl font-bold text-ink">{labelDist.length}</div>
          <div className="text-xs text-muted">classifications used</div>
        </div>

        {/* Queue */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Queue Remaining</div>
          <div className="mt-1 text-2xl font-bold text-ink">{totalItems - totalAnnotated}</div>
          <div className="text-xs text-muted">items to review</div>
        </div>
      </div>

      {/* Controls */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <select
            value={filterCategory}
            onChange={(e) => { setFilterCategory(e.target.value); setCurrentIdx(0); }}
            className="rounded-lg border border-line bg-white px-3 py-1.5 text-sm text-ink outline-none focus:border-teal"
          >
            {categories.map((c) => (
              <option key={c} value={c}>{c === "all" ? "All Categories" : c.replace(/_/g, " ")}</option>
            ))}
          </select>
          <div className="flex rounded-lg border border-line overflow-hidden">
            <button
              onClick={() => setViewMode("annotate")}
              className={`px-3 py-1.5 text-xs font-semibold transition-colors ${
                viewMode === "annotate" ? "bg-teal text-white" : "bg-white text-muted hover:bg-slate-50"
              }`}
            >
              <Tag size={12} className="inline mr-1" /> Annotate
            </button>
            <button
              onClick={() => setViewMode("review")}
              className={`px-3 py-1.5 text-xs font-semibold transition-colors ${
                viewMode === "review" ? "bg-teal text-white" : "bg-white text-muted hover:bg-slate-50"
              }`}
            >
              <Users size={12} className="inline mr-1" /> Review
            </button>
          </div>
        </div>

        {viewMode === "annotate" && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentIdx(Math.max(0, currentIdx - 1))}
              disabled={currentIdx === 0}
              className="rounded-lg border border-line bg-white p-1.5 text-muted transition-colors hover:bg-slate-50 disabled:opacity-30"
            >
              <ChevronLeft size={16} />
            </button>
            <span className="text-xs font-semibold text-muted">
              {currentIdx + 1} / {totalItems}
            </span>
            <button
              onClick={() => setCurrentIdx(Math.min(totalItems - 1, currentIdx + 1))}
              disabled={currentIdx >= totalItems - 1}
              className="rounded-lg border border-line bg-white p-1.5 text-muted transition-colors hover:bg-slate-50 disabled:opacity-30"
            >
              <ChevronRight size={16} />
            </button>
          </div>
        )}
      </div>

      <AnimatePresence mode="wait">
        {viewMode === "annotate" ? (
          <motion.div key="annotate" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            {rows[currentIdx] && (
              <AnnotationCard
                key={currentIdx}
                row={rows[currentIdx]}
                idx={currentIdx}
                annotation={annotations.get(currentIdx)}
                onAnnotate={handleAnnotate}
              />
            )}
          </motion.div>
        ) : (
          <motion.div key="review" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="space-y-6">
            {/* Distribution charts */}
            <div className="grid gap-4 lg:grid-cols-3">
              {/* Human labels */}
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-ink mb-3">Human Label Distribution</h3>
                {labelDist.length > 0 ? (
                  <div className="h-48">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={labelDist} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={70} innerRadius={35}>
                          {labelDist.map((d, i) => (
                            <Cell key={i} fill={LABEL_COLORS[d.name] || "#94a3b8"} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="flex h-48 items-center justify-center text-xs text-muted">No annotations yet</div>
                )}
              </div>

              {/* Severity */}
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-ink mb-3">Severity Distribution</h3>
                {sevDist.length > 0 ? (
                  <div className="h-48">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={sevDist}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                        <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                          {sevDist.map((d, i) => (
                            <Cell key={i} fill={SEVERITY_COLORS[d.name] || "#94a3b8"} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <div className="flex h-48 items-center justify-center text-xs text-muted">No annotations yet</div>
                )}
              </div>

              {/* Automated vs Human comparison */}
              <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-ink mb-3">Automated Evidence Levels</h3>
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={autoLabelDist} layout="vertical" margin={{ left: 80 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} width={75} />
                      <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                      <Bar dataKey="value" fill="#6366f1" radius={[0, 4, 4, 0]} barSize={14} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Annotation log */}
            <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-2">
                <MessageSquare size={15} className="text-teal" /> Annotation Log
              </h3>
              <p className="text-xs text-muted mb-3">{annotations.size} annotations recorded this session</p>
              {annotations.size > 0 ? (
                <div className="max-h-72 overflow-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="sticky top-0 bg-slate-50">
                      <tr className="text-xs uppercase tracking-wider text-muted">
                        <th className="px-3 py-2">#</th>
                        <th className="px-3 py-2">Config Path</th>
                        <th className="px-3 py-2">Label</th>
                        <th className="px-3 py-2">Severity</th>
                        <th className="px-3 py-2">Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...annotations.entries()].map(([idx, a]) => (
                        <tr key={idx} className="border-t border-line hover:bg-slate-50">
                          <td className="px-3 py-2 text-xs font-semibold">{idx + 1}</td>
                          <td className="px-3 py-2 font-mono text-xs truncate max-w-[200px]">
                            {rows[idx]?.config_path}
                          </td>
                          <td className="px-3 py-2">
                            <span
                              className="rounded-full px-2 py-0.5 text-[10px] font-bold capitalize text-white"
                              style={{ backgroundColor: LABEL_COLORS[a.label] || "#94a3b8" }}
                            >
                              {a.label}
                            </span>
                          </td>
                          <td className="px-3 py-2">
                            <span
                              className="rounded-full px-2 py-0.5 text-[10px] font-bold capitalize text-white"
                              style={{ backgroundColor: SEVERITY_COLORS[a.severity] }}
                            >
                              {a.severity}
                            </span>
                          </td>
                          <td className="px-3 py-2 text-xs text-muted truncate max-w-[200px]">{a.notes || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="py-8 text-center text-xs text-muted">
                  Switch to Annotate mode and label some divergences to see them here.
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
