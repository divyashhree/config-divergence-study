import { motion } from "framer-motion";
import type { ReactNode } from "react";

interface Props {
  label: string;
  value: string | number;
  note?: string;
  icon?: ReactNode;
  accent?: boolean;
  delay?: number;
}

export function KpiCard({ label, value, note, icon, accent, delay = 0 }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay, ease: [0.16, 1, 0.3, 1] }}
      className={`lift relative overflow-hidden rounded-2xl p-4 shadow-sm ${
        accent ? "bg-teal-soft" : "bg-surface"
      }`}
    >
      {accent && <div className="absolute inset-y-0 left-0 w-1 bg-teal" />}
      <div className="flex items-start justify-between">
        <div className="text-[0.62rem] font-semibold uppercase tracking-[0.1em] text-muted">
          {label}
        </div>
        {icon && (
          <div className={`flex h-7 w-7 items-center justify-center rounded-lg ${accent ? "bg-teal/10 text-teal" : "bg-slate-100 text-slate-500"}`}>
            {icon}
          </div>
        )}
      </div>
      <div className="mt-2 text-[1.75rem] font-bold leading-none tabular-nums text-ink">
        {typeof value === "number" ? value.toLocaleString() : value}
      </div>
      {note && <div className="mt-1.5 text-xs text-muted">{note}</div>}
    </motion.div>
  );
}
