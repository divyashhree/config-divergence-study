import {
  Area,
  AreaChart,
  CartesianGrid,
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

export function Statistics({ data }: { data: DashboardData }) {
  const { hypotheses, km_curve, survival, base_model } = data;
  const coefs = (base_model as any)?.coefficients || {};
  const predictor = (base_model as any)?.predictor || "";
  const predCoef = coefs[predictor] || {};

  return (
    <div>
      <PageHeader
        eyebrow="Empirical Inference"
        title="Statistical Results"
        subtitle="Formal hypotheses H1-H5, GLM count regressions, and Kaplan-Meier survival analysis."
      />

      <Callout
        kind="warning"
        title="Exploratory single-cluster results"
        body="Primary cohort is stefanprodan/podinfo (K=1). Observational associations do not establish causation. Human-dependent hypotheses remain not estimable."
      />

      {/* Hypothesis Table */}
      <Section title="Hypothesis Status (H1-H5)">
        <div className="overflow-hidden rounded-xl border border-line shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50">
              <tr className="text-xs uppercase tracking-wider text-muted">
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Hypothesis</th>
                <th className="px-4 py-3">RQ</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Reason</th>
              </tr>
            </thead>
            <tbody>
              {hypotheses.map((h) => (
                <tr key={h.id} className="border-t border-line">
                  <td className="px-4 py-3 font-mono font-semibold text-teal">{h.id}</td>
                  <td className="px-4 py-3 text-sm text-ink max-w-[320px]">{h.statement}</td>
                  <td className="px-4 py-3 text-xs">{h.rq}</td>
                  <td className="px-4 py-3">
                    <Pill
                      text={h.status.replace(/_/g, " ")}
                      kind={h.status === "not_estimable" ? "bad" : h.status === "estimated" ? "ok" : "warn"}
                    />
                  </td>
                  <td className="px-4 py-3 text-xs text-muted max-w-[260px]">{h.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      {/* Base Model */}
      {base_model && (base_model as any).status === "estimated" && (
        <Section title="Exploratory GLM: Negative Binomial" note="Raw divergence density predicting maintenance event count">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KpiCard label="Model" value={(base_model as any).model_type?.toUpperCase() || "NegBin"} note="Count regression" />
            <KpiCard label="N" value={(base_model as any).n_observations || 0} note="Panel observations" />
            <KpiCard label="IRR" value={predCoef.irr?.toFixed(3) || "—"} note={`p = ${predCoef.p_value?.toFixed(4) || "—"}`} />
            <KpiCard label="AIC" value={(base_model as any).aic?.toFixed(1) || "—"} note="Model fit" />
          </div>

          <div className="mt-4 rounded-xl border border-line bg-surface p-4 shadow-sm">
            <h4 className="text-sm font-semibold text-ink">Model Coefficients</h4>
            <div className="mt-3 overflow-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50">
                  <tr className="text-xs uppercase tracking-wider text-muted">
                    <th className="px-3 py-2">Term</th>
                    <th className="px-3 py-2 text-right">Coefficient</th>
                    <th className="px-3 py-2 text-right">Std Error</th>
                    <th className="px-3 py-2 text-right">IRR</th>
                    <th className="px-3 py-2 text-right">95% CI</th>
                    <th className="px-3 py-2 text-right">p-value</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(coefs).map(([term, c]: [string, any]) => (
                    <tr key={term} className="border-t border-line">
                      <td className="px-3 py-2 font-mono text-xs">{term}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{c.coefficient?.toFixed(4)}</td>
                      <td className="px-3 py-2 text-right tabular-nums">{c.std_error?.toFixed(4)}</td>
                      <td className="px-3 py-2 text-right tabular-nums font-semibold">{c.irr?.toFixed(4)}</td>
                      <td className="px-3 py-2 text-right tabular-nums text-xs">
                        [{c.irr_ci_lower?.toFixed(3)}, {c.irr_ci_upper?.toFixed(3)}]
                      </td>
                      <td className="px-3 py-2 text-right tabular-nums">
                        <span className={c.p_value < 0.05 ? "font-semibold text-teal" : ""}>
                          {c.p_value?.toFixed(4)}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-muted">
              {(base_model as any).interpretation}
            </p>
          </div>
        </Section>
      )}

      {/* Survival Analysis */}
      <Section title="Kaplan-Meier Survival Analysis" note="Time to divergence resolution">
        <div className="grid gap-3 sm:grid-cols-3 mb-4">
          <KpiCard label="Tracked Lifecycles" value={survival.n_items} accent />
          <KpiCard label="Resolved" value={survival.n_resolved} />
          <KpiCard label="Right-Censored" value={survival.n_censored} />
        </div>

        {km_curve.length > 0 && (
          <div className="rounded-xl border border-line bg-surface p-4 shadow-sm">
            <h4 className="text-sm font-semibold text-ink">Survival Curve S(t)</h4>
            <div className="mt-3 h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={km_curve}>
                  <defs>
                    <linearGradient id="gSurv" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0f766e" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#0f766e" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis
                    dataKey="days"
                    tick={{ fontSize: 11 }}
                    stroke="#94a3b8"
                    label={{ value: "Days Observed", position: "bottom", fontSize: 11 }}
                  />
                  <YAxis
                    domain={[0, 1.08]}
                    tick={{ fontSize: 11 }}
                    stroke="#94a3b8"
                    label={{ value: "S(t)", angle: -90, position: "insideLeft", fontSize: 11 }}
                  />
                  <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8, border: "1px solid #e2e8f0" }} />
                  <Area
                    type="stepAfter"
                    dataKey="survival_prob"
                    stroke="#0f766e"
                    fill="url(#gSurv)"
                    strokeWidth={2.5}
                    name="Survival Probability"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            {survival.scientific_note && (
              <p className="mt-3 text-xs text-muted">{survival.scientific_note}</p>
            )}
          </div>
        )}
      </Section>
    </div>
  );
}
