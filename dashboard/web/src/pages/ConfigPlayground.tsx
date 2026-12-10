import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeftRight, FlaskConical, Minus, Plus, RotateCcw, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { PageHeader } from "../components/PageHeader";
import type { DashboardData } from "../types";

// ── Flat YAML-ish parser → dotted path map ─────────────────────────────────

function parseConfig(text: string): Map<string, string> {
  const map = new Map<string, string>();
  const stack: Array<{ indent: number; key: string }> = [];
  for (const raw of text.split("\n")) {
    if (!raw.trim() || raw.trim().startsWith("#")) continue;
    const m = raw.match(/^(\s*)([\w.\-/]+):\s*(.*)$/);
    if (!m) continue;
    const indent = m[1].length;
    const key = m[2];
    const value = m[3].trim();
    while (stack.length && stack[stack.length - 1].indent >= indent) stack.pop();
    const path = [...stack.map((s) => s.key), key].join(".");
    if (value !== "") {
      map.set(path, value.replace(/^["']|["']$/g, ""));
    } else {
      stack.push({ indent, key });
    }
  }
  return map;
}

// ── Heuristic classifier ────────────────────────────────────────────────────

interface Divergence {
  path: string;
  type: "changed" | "added" | "removed";
  valueA: string;
  valueB: string;
  category: string;
  severity: "low" | "medium" | "high" | "critical";
}

const CAT_COLORS: Record<string, string> = {
  Scaling: "#0ea5e9",
  Resources: "#8b5cf6",
  "Image/Version": "#0f766e",
  Networking: "#f59e0b",
  Security: "#ef4444",
  "Feature/Config": "#ec4899",
  Other: "#94a3b8",
};

const SEV_COLORS: Record<string, string> = {
  low: "#10b981",
  medium: "#f59e0b",
  high: "#f97316",
  critical: "#ef4444",
};

function classify(path: string): { category: string; severity: Divergence["severity"] } {
  const p = path.toLowerCase();
  if (/secret|password|token|credential|tls|cert|apikey|key$/.test(p)) return { category: "Security", severity: "critical" };
  if (/image|tag|version|repository|digest/.test(p)) return { category: "Image/Version", severity: "high" };
  if (/replica|hpa|autoscal|count|minreplicas|maxreplicas|scale/.test(p)) return { category: "Scaling", severity: "high" };
  if (/cpu|memory|resource|limit|request/.test(p)) return { category: "Resources", severity: "medium" };
  if (/host|ingress|url|domain|port|service|endpoint|dns/.test(p)) return { category: "Networking", severity: "medium" };
  if (/env|config|flag|enable|feature|debug|log/.test(p)) return { category: "Feature/Config", severity: "low" };
  return { category: "Other", severity: "low" };
}

function diffConfigs(a: Map<string, string>, b: Map<string, string>): Divergence[] {
  const keys = new Set([...a.keys(), ...b.keys()]);
  const out: Divergence[] = [];
  keys.forEach((path) => {
    const va = a.get(path);
    const vb = b.get(path);
    const cls = classify(path);
    if (va !== undefined && vb !== undefined && va !== vb) {
      out.push({ path, type: "changed", valueA: va, valueB: vb, ...cls });
    } else if (va !== undefined && vb === undefined) {
      out.push({ path, type: "removed", valueA: va, valueB: "—", ...cls });
    } else if (va === undefined && vb !== undefined) {
      out.push({ path, type: "added", valueA: "—", valueB: vb, ...cls });
    }
  });
  return out.sort((x, y) => {
    const order = { critical: 0, high: 1, medium: 2, low: 3 };
    return order[x.severity] - order[y.severity];
  });
}

// ── Preset scenarios ───────────────────────────────────────────────────────

const PRESETS: Record<string, { a: string; b: string }> = {
  "Dev vs Prod": {
    a: `replicaCount: 1
image:
  repository: ghcr.io/stefanprodan/podinfo
  tag: 6.5.0
resources:
  limits:
    cpu: 100m
    memory: 64Mi
ingress:
  enabled: false
  host: podinfo.dev.local
logLevel: debug
cache:
  enabled: false`,
    b: `replicaCount: 6
image:
  repository: ghcr.io/stefanprodan/podinfo
  tag: 6.5.3
resources:
  limits:
    cpu: 500m
    memory: 256Mi
ingress:
  enabled: true
  host: podinfo.example.com
logLevel: info
cache:
  enabled: true
  redis:
    host: redis.prod.svc`,
  },
  "Scale Up": {
    a: `replicaCount: 2
autoscaling:
  enabled: false
  minReplicas: 2
resources:
  requests:
    cpu: 50m`,
    b: `replicaCount: 2
autoscaling:
  enabled: true
  minReplicas: 3
  maxReplicas: 20
resources:
  requests:
    cpu: 200m`,
  },
  "Security Drift": {
    a: `database:
  password: devpassword123
tls:
  enabled: false
auth:
  tokenSecret: dev-token`,
    b: `database:
  password: prodSecretRef
tls:
  enabled: true
  cert: /etc/certs/prod.pem
auth:
  tokenSecret: prod-vault-ref`,
  },
};

// ── Diff line component ────────────────────────────────────────────────────

function DivergenceRow({ d, index }: { d: Divergence; index: number }) {
  const color = CAT_COLORS[d.category];
  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: 10 }}
      transition={{ delay: index * 0.03 }}
      className="rounded-lg border border-line bg-white p-3 shadow-sm"
    >
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs font-semibold text-ink break-all">{d.path}</span>
        <div className="flex items-center gap-1.5 shrink-0 ml-2">
          <span className="rounded-md px-1.5 py-0.5 text-[9px] font-bold uppercase text-white" style={{ backgroundColor: color }}>
            {d.category}
          </span>
          <span className="rounded-md px-1.5 py-0.5 text-[9px] font-bold uppercase text-white" style={{ backgroundColor: SEV_COLORS[d.severity] }}>
            {d.severity}
          </span>
        </div>
      </div>
      <div className="mt-2 flex items-center gap-2 text-xs">
        <span className={`flex-1 rounded px-2 py-1 font-mono ${d.type === "added" ? "bg-slate-100 text-slate-400 line-through" : "bg-blue-50 text-blue-800"}`}>
          {d.valueA}
        </span>
        <ArrowLeftRight size={12} className="shrink-0 text-muted" />
        <span className={`flex-1 rounded px-2 py-1 font-mono ${d.type === "removed" ? "bg-slate-100 text-slate-400 line-through" : "bg-amber-50 text-amber-800"}`}>
          {d.valueB}
        </span>
      </div>
      <div className="mt-1 text-[10px] text-muted">
        {d.type === "changed" ? "Value changed" : d.type === "added" ? "Added in Env B" : "Removed in Env B"}
      </div>
    </motion.div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────────

export function ConfigPlayground({ data }: { data: DashboardData }) {
  void data;
  const [textA, setTextA] = useState(PRESETS["Dev vs Prod"].a);
  const [textB, setTextB] = useState(PRESETS["Dev vs Prod"].b);
  const [activePreset, setActivePreset] = useState("Dev vs Prod");

  const divergences = useMemo(() => {
    return diffConfigs(parseConfig(textA), parseConfig(textB));
  }, [textA, textB]);

  const catDist = useMemo(() => {
    const m = new Map<string, number>();
    divergences.forEach((d) => m.set(d.category, (m.get(d.category) || 0) + 1));
    return [...m.entries()].map(([name, value]) => ({ name, value }));
  }, [divergences]);

  const critical = divergences.filter((d) => d.severity === "critical").length;
  const high = divergences.filter((d) => d.severity === "high").length;
  const riskScore = Math.min(100, critical * 25 + high * 12 + divergences.length * 2);

  const loadPreset = (name: string) => {
    setActivePreset(name);
    setTextA(PRESETS[name].a);
    setTextB(PRESETS[name].b);
  };

  return (
    <div>
      <PageHeader
        eyebrow="Interactive Method Demo"
        title="Config Playground"
        subtitle="Edit two environment configs and watch the divergence classifier work in real time — the core mechanism of the study."
      />

      {/* Presets + metrics */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-muted">Scenario:</span>
          {Object.keys(PRESETS).map((name) => (
            <button
              key={name}
              onClick={() => loadPreset(name)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                activePreset === name ? "bg-teal text-white shadow-sm" : "border border-line bg-white text-muted hover:bg-slate-50"
              }`}
            >
              {name}
            </button>
          ))}
          <button
            onClick={() => loadPreset(activePreset)}
            className="flex items-center gap-1 rounded-lg border border-line bg-white px-2.5 py-1.5 text-xs font-semibold text-muted hover:bg-slate-50"
          >
            <RotateCcw size={12} /> Reset
          </button>
        </div>
      </div>

      {/* Metrics */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 mb-5">
        <motion.div layout className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Divergences</div>
          <motion.div key={divergences.length} initial={{ scale: 1.3, color: "#0f766e" }} animate={{ scale: 1, color: "#0f172a" }} className="mt-1 text-3xl font-bold">
            {divergences.length}
          </motion.div>
        </motion.div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Critical</div>
          <div className="mt-1 text-3xl font-bold text-rose-500">{critical}</div>
        </div>
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">High</div>
          <div className="mt-1 text-3xl font-bold text-orange-500">{high}</div>
        </div>
        <div className="rounded-xl border-2 p-4 shadow-sm" style={{ borderColor: riskScore >= 50 ? "#ef4444" : "#10b981" }}>
          <div className="text-[0.6rem] font-semibold uppercase tracking-wider text-muted">Risk Score</div>
          <div className="mt-1 text-3xl font-bold" style={{ color: riskScore >= 50 ? "#ef4444" : "#10b981" }}>{riskScore}</div>
        </div>
      </div>

      {/* Editor split */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-blue-200 bg-blue-50/30 overflow-hidden shadow-sm">
          <div className="flex items-center gap-2 border-b border-blue-200 bg-blue-100/50 px-4 py-2">
            <div className="h-2.5 w-2.5 rounded-full bg-blue-500" />
            <span className="text-xs font-bold text-blue-700">ENVIRONMENT A</span>
            <span className="ml-auto text-[10px] text-blue-500">{parseConfig(textA).size} keys</span>
          </div>
          <textarea
            value={textA}
            onChange={(e) => setTextA(e.target.value)}
            spellCheck={false}
            className="h-80 w-full resize-none bg-transparent p-4 font-mono text-xs text-slate-800 outline-none"
          />
        </div>
        <div className="rounded-xl border border-amber-200 bg-amber-50/30 overflow-hidden shadow-sm">
          <div className="flex items-center gap-2 border-b border-amber-200 bg-amber-100/50 px-4 py-2">
            <div className="h-2.5 w-2.5 rounded-full bg-amber-500" />
            <span className="text-xs font-bold text-amber-700">ENVIRONMENT B</span>
            <span className="ml-auto text-[10px] text-amber-500">{parseConfig(textB).size} keys</span>
          </div>
          <textarea
            value={textB}
            onChange={(e) => setTextB(e.target.value)}
            spellCheck={false}
            className="h-80 w-full resize-none bg-transparent p-4 font-mono text-xs text-slate-800 outline-none"
          />
        </div>
      </div>

      {/* Results */}
      <div className="mt-6 grid gap-4 lg:grid-cols-[1fr_280px]">
        {/* Divergence list */}
        <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-ink mb-3">
            <FlaskConical size={15} className="text-teal" /> Detected Divergences
            <span className="ml-auto text-xs font-normal text-muted">live classified</span>
          </h3>
          <div className="space-y-2 max-h-[500px] overflow-auto pr-1">
            <AnimatePresence mode="popLayout">
              {divergences.length > 0 ? (
                divergences.map((d, i) => <DivergenceRow key={d.path} d={d} index={i} />)
              ) : (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex flex-col items-center justify-center py-16 text-center">
                  <Sparkles size={32} className="text-emerald-400 mb-2" />
                  <p className="text-sm font-semibold text-ink">Configs are identical</p>
                  <p className="text-xs text-muted">Edit either side to generate divergences</p>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>

        {/* Category breakdown */}
        <div className="space-y-4">
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
            <h3 className="text-sm font-semibold text-ink mb-2">By Category</h3>
            {catDist.length > 0 ? (
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={catDist} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={35} outerRadius={65} paddingAngle={3}>
                      {catDist.map((c, i) => (
                        <Cell key={i} fill={CAT_COLORS[c.name] || "#94a3b8"} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div className="flex h-44 items-center justify-center text-xs text-muted">No divergences</div>
            )}
            <div className="space-y-1">
              {catDist.map((c) => (
                <div key={c.name} className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: CAT_COLORS[c.name] }} />
                    {c.name}
                  </span>
                  <span className="font-semibold text-ink">{c.value}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl bg-gradient-to-br from-teal/10 to-transparent border border-teal/20 p-4">
            <h4 className="text-xs font-bold text-ink flex items-center gap-1.5">
              <Plus size={12} className="text-emerald-500" />
              {divergences.filter((d) => d.type === "added").length} added
              <Minus size={12} className="text-rose-500 ml-2" />
              {divergences.filter((d) => d.type === "removed").length} removed
            </h4>
            <p className="mt-2 text-[11px] text-slate-600 leading-relaxed">
              Each line is classified by the same heuristic rules used across the study's {("3,762")} real divergences — key-name pattern matching into category and severity.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
