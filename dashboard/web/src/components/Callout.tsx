import { AlertTriangle, Info, XCircle } from "lucide-react";

interface Props {
  kind: "info" | "warning" | "critical";
  title: string;
  body: string;
}

const styles = {
  info: "bg-teal-soft/70 text-teal",
  warning: "bg-amber-50/70 text-amber",
  critical: "bg-rose-50/70 text-rose",
};

const icons = {
  info: <Info size={15} />,
  warning: <AlertTriangle size={15} />,
  critical: <XCircle size={15} />,
};

export function Callout({ kind, title, body }: Props) {
  return (
    <div className="mt-6 flex gap-3 rounded-2xl bg-surface p-4 shadow-sm">
      <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${styles[kind]}`}>
        {icons[kind]}
      </div>
      <div>
        <span className="text-sm font-semibold text-ink">{title}</span>
        <p className="mt-0.5 text-[0.84rem] leading-relaxed text-slate">{body}</p>
      </div>
    </div>
  );
}
