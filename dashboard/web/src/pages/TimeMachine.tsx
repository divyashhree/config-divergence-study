import { AnimatePresence, motion } from "framer-motion";
import { Pause, Play, Rewind, SkipBack, SkipForward, TrendingDown, TrendingUp } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { PageHeader } from "../components/PageHeader";
import type { DashboardData } from "../types";

interface SnapFrame {
  id: string;
  label: string;
  date: string;
  paths: Set<string>;
  divergences: number;
  categories: Map<string, number>;
  maintenance: number;
}

const CAT_COLORS = ["#0f766e", "#0ea5e9", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#6366f1", "#14b8a6"];

export function TimeMachine({ data }: { data: DashboardData }) {
  // Build ordered snapshot frames
  const frames = useMemo<SnapFrame[]>(() => {
    const rows = data.divergence_table;
    const bySnap = new Map<string, typeof rows>();
    rows.forEach((r) => {
      const id = r.snapshot_id || "unknown";
      if (!bySnap.has(id)) bySnap.set(id, []);
      bySnap.get(id)!.push(r);
    });

    // Prefer order from data.snapshots; fall back to sorted distinct ids
    let orderedIds: Array<{ id: string; label: string; date: string }>;
    const snapById = new Map(data.snapshots.map((s) => [s.id, s]));
    const snapshotsHaveData = data.snapshots.some((s) => bySnap.has(s.id));
    if (snapshotsHaveData) {
      orderedIds = data.snapshots
        .filter((s) => bySnap.has(s.id))
        .map((s) => ({ id: s.id, label: s.month || s.date, date: s.date }));
    } else {
      orderedIds = [...bySnap.keys()].sort().map((id, i) => ({
        id,
        label: snapById.get(id)?.month || `Snapshot ${i + 1}`,
        date: snapById.get(id)?.date || id,
      }));
    }

    return orderedIds.map((o, i) => {
      const rs = bySnap.get(o.id) || [];
      const categories = new Map<string, number>();
      rs.forEach((r) => {
        const c = (r.research_category || r.category || "unknown").replace(/_/g, " ");
        categories.set(c, (categories.get(c) || 0) + 1);
      });
      return {
        id: o.id,
        label: o.label,
        date: o.date,
        paths: new Set(rs.map((r) => r.config_path)),
        divergences: rs.length,
        categories,
        maintenance: data.timeline[i]?.maintenance ?? 0,
      };
    });
  }, [data]);

  // Top paths for the universe grid
  const topPaths = useMemo(() => {
    const freq = new Map<string, number>();
    frames.forEach((f) => f.paths.forEach((p) => freq.set(p, (freq.get(p) || 0) + 1)));
    return [...freq.entries()].sort((a, b) => b[1] - a[1]).slice(0, 72).map(([p]) => p);
  }, [frames]);

  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    if (idx >= frames.length - 1) { setPlaying(false); return; }
    const t = setTimeout(() => setIdx((i) => Math.min(frames.length - 1, i + 1)), 1100);
    return () => clearTimeout(t);
  }, [playing, idx, frames.length]);

  if (frames.length === 0) {
    return (
      <div>
        <PageHeader eyebrow="Longitudinal View" title="Snapshot Time-Machine" subtitle="Scrub through monthly snapshots." />
        <div className="rounded-xl border border-line bg-surface p-8 text-center text-sm text-muted">
          No per-snapshot divergence data available.
        </div>
      </div>
    );
  }

  const cur = frames[idx];
  const prev = idx > 0 ? frames[idx - 1] : null;

  // Births / deaths vs previous
  const births = prev ? [...cur.paths].filter((p) => !prev.paths.has(p)) : [...cur.paths];
  const deaths = prev ? [...prev.paths].filter((p) => !cur.paths.has(p)) : [];

  const cumulative = frames.slice(0, idx + 1).reduce((s, f) => s + f.divergences, 0);
  const maxDiv = Math.max(...frames.map((f) => f.divergences), 1);

  const catArr = [...cur.categories.entries()].sort((a, b) => b[1] - a[1]);
  const maxCat = Math.max(...catArr.map((c) => c[1]), 1);

  return (
    <div>
      <PageHeader
        eyebrow="Longitudinal View"
        title="Snapshot Time-Machine"
        subtitle="Scrub across monthly snapshots and watch configuration paths appear, persist, and vanish over time."
      />

      {/* Current frame hero */}
      <motion.div
        key={cur.id}
        initial={{ opacity: 0.6 }}
        animate={{ opacity: 1 }}
        className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0f172a] via-[#1e293b] to-[#134e4a] p-6 text-white shadow-lg"
      >
        <div className="relative z-10 flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-widest text-teal-300">Snapshot {idx + 1} / {frames.length}</div>
            <div className="mt-1 text-3xl font-bold">{cur.label}</div>
            <div className="text-sm text-slate-400">{cur.date}</div>
          </div>
          <div className="flex gap-6">
            <Stat label="Divergences" value={cur.divergences} tone="#5eead4" />
            <Stat label="Unique Paths" value={cur.paths.size} tone="#93c5fd" />
            <Stat label="Maintenance" value={cur.maintenance} tone="#fbbf24" />
            <Stat label="Cumulative" value={cumulative} tone="#f9a8d4" />
          </div>
        </div>

        {/* Births / deaths badges */}
        <div className="relative z-10 mt-4 flex gap-3">
          <motion.div key={`b${idx}`} initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex items-center gap-1.5 rounded-full bg-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-300">
            <TrendingUp size={13} /> {births.length} new paths
          </motion.div>
          <motion.div key={`d${idx}`} initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="flex items-center gap-1.5 rounded-full bg-rose-500/20 px-3 py-1 text-xs font-semibold text-rose-300">
            <TrendingDown size={13} /> {deaths.length} resolved
          </motion.div>
        </div>
      </motion.div>

      {/* Scrubber controls */}
      <div className="mt-5 rounded-xl border border-line bg-surface p-4 shadow-sm">
        <div className="flex items-center gap-3">
          <button onClick={() => { setIdx(0); setPlaying(false); }} className="rounded-lg border border-line p-2 text-muted hover:bg-slate-50"><Rewind size={15} /></button>
          <button onClick={() => { setIdx(Math.max(0, idx - 1)); setPlaying(false); }} className="rounded-lg border border-line p-2 text-muted hover:bg-slate-50"><SkipBack size={15} /></button>
          <button onClick={() => setPlaying(!playing)} className="rounded-lg bg-teal px-5 py-2 text-white shadow-sm hover:bg-teal/90">
            {playing ? <Pause size={15} /> : <Play size={15} />}
          </button>
          <button onClick={() => { setIdx(Math.min(frames.length - 1, idx + 1)); setPlaying(false); }} className="rounded-lg border border-line p-2 text-muted hover:bg-slate-50"><SkipForward size={15} /></button>

          {/* Slider */}
          <input
            type="range"
            min={0}
            max={frames.length - 1}
            value={idx}
            onChange={(e) => { setIdx(Number(e.target.value)); setPlaying(false); }}
            className="flex-1 accent-teal"
          />
          <span className="text-xs font-semibold text-muted tabular-nums w-16 text-right">{cur.label}</span>
        </div>

        {/* Mini timeline sparkbars */}
        <div className="mt-3 flex items-end gap-0.5" style={{ height: 44 }}>
          {frames.map((f, i) => (
            <button
              key={f.id}
              onClick={() => { setIdx(i); setPlaying(false); }}
              className="flex-1 rounded-t transition-all"
              style={{
                height: `${Math.max(6, (f.divergences / maxDiv) * 100)}%`,
                backgroundColor: i === idx ? "#0f766e" : i < idx ? "#5eead4" : "#e2e8f0",
              }}
              title={`${f.label}: ${f.divergences}`}
            />
          ))}
        </div>
      </div>

      {/* Path universe + categories */}
      <div className="mt-5 grid gap-4 lg:grid-cols-[1fr_300px]">
        {/* Universe grid */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink">Config Path Universe</h3>
            <div className="flex gap-3 text-[10px] text-muted">
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-teal" /> present</span>
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-emerald-400 ring-2 ring-emerald-200" /> new</span>
              <span className="flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-slate-200" /> absent</span>
            </div>
          </div>
          <div className="grid grid-cols-12 gap-1.5">
            {topPaths.map((p) => {
              const present = cur.paths.has(p);
              const isNew = present && prev && !prev.paths.has(p);
              const died = !present && prev && prev.paths.has(p);
              return (
                <motion.div
                  key={p}
                  title={p}
                  animate={{
                    backgroundColor: present ? (isNew ? "#34d399" : "#0f766e") : died ? "#fca5a5" : "#e2e8f0",
                    scale: isNew ? [1, 1.3, 1] : died ? [1, 0.8, 1] : 1,
                  }}
                  transition={{ duration: 0.5 }}
                  className="aspect-square rounded-sm"
                  style={{ boxShadow: isNew ? "0 0 0 2px #a7f3d0" : undefined }}
                />
              );
            })}
          </div>
          <p className="mt-3 text-[11px] text-muted">
            Top {topPaths.length} paths by lifetime frequency. Each cell lights up in the months its divergence is observed — a visual lifespan map.
          </p>
        </div>

        {/* Category morph */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-ink mb-3">Categories this snapshot</h3>
          <div className="space-y-2">
            <AnimatePresence mode="popLayout">
              {catArr.map(([name, val], i) => (
                <motion.div key={name} layout initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
                  <div className="flex items-center justify-between text-xs mb-0.5">
                    <span className="capitalize text-ink truncate">{name}</span>
                    <span className="font-semibold text-muted tabular-nums">{val}</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                    <motion.div
                      className="h-full rounded-full"
                      style={{ backgroundColor: CAT_COLORS[i % CAT_COLORS.length] }}
                      animate={{ width: `${(val / maxCat) * 100}%` }}
                      transition={{ type: "spring", stiffness: 200, damping: 25 }}
                    />
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
            {catArr.length === 0 && <div className="text-xs text-muted py-6 text-center">No divergences this snapshot</div>}
          </div>
        </div>
      </div>

      {/* Births / deaths detail */}
      {(births.length > 0 || deaths.length > 0) && (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 shadow-sm">
            <h4 className="flex items-center gap-2 text-sm font-semibold text-emerald-700 mb-2">
              <TrendingUp size={15} /> Newly appeared ({births.length})
            </h4>
            <div className="flex flex-wrap gap-1.5 max-h-28 overflow-auto">
              {births.slice(0, 40).map((p) => (
                <span key={p} className="rounded-md bg-white px-2 py-0.5 text-[10px] font-mono text-emerald-800 border border-emerald-200">{p}</span>
              ))}
              {births.length === 0 && <span className="text-xs text-muted">None</span>}
            </div>
          </div>
          <div className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 shadow-sm">
            <h4 className="flex items-center gap-2 text-sm font-semibold text-rose-700 mb-2">
              <TrendingDown size={15} /> Resolved / vanished ({deaths.length})
            </h4>
            <div className="flex flex-wrap gap-1.5 max-h-28 overflow-auto">
              {deaths.slice(0, 40).map((p) => (
                <span key={p} className="rounded-md bg-white px-2 py-0.5 text-[10px] font-mono text-rose-800 border border-rose-200 line-through">{p}</span>
              ))}
              {deaths.length === 0 && <span className="text-xs text-muted">None</span>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, tone }: { label: string; value: number; tone: string }) {
  return (
    <div>
      <motion.div
        key={value}
        initial={{ scale: 1.2, opacity: 0.6 }}
        animate={{ scale: 1, opacity: 1 }}
        className="text-2xl font-bold tabular-nums"
        style={{ color: tone }}
      >
        {value.toLocaleString()}
      </motion.div>
      <div className="text-[10px] uppercase tracking-wider text-slate-400">{label}</div>
    </div>
  );
}
