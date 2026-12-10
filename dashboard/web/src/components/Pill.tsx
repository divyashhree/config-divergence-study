const styles: Record<string, string> = {
  ok: "bg-emerald-50 text-emerald-800 border-emerald-200",
  warn: "bg-amber-50 text-amber-800 border-amber-200",
  bad: "bg-rose-50 text-rose-800 border-rose-200",
  neutral: "bg-slate-100 text-slate-600 border-slate-200",
  teal: "bg-teal-50 text-teal-800 border-teal-200",
};

interface Props {
  text: string;
  kind?: keyof typeof styles;
}

export function Pill({ text, kind = "neutral" }: Props) {
  return (
    <span
      className={`inline-block rounded-full border px-2.5 py-0.5 text-[0.68rem] font-semibold ${styles[kind] || styles.neutral}`}
    >
      {text}
    </span>
  );
}
