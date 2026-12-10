import { motion } from "framer-motion";

interface Props {
  eyebrow: string;
  title: string;
  subtitle: string;
}

export function PageHeader({ eyebrow, title, subtitle }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="mb-7 pb-5 border-b border-line"
    >
      <div className="flex items-center gap-2 text-[0.7rem] font-bold uppercase tracking-[0.14em] text-teal">
        <span className="h-3 w-[3px] rounded-full bg-teal" />
        {eyebrow}
      </div>
      <h1 className="mt-2 text-3xl font-bold tracking-tight text-ink">
        {title}
      </h1>
      <p className="mt-1.5 max-w-3xl text-[0.9rem] leading-relaxed text-slate">{subtitle}</p>
    </motion.div>
  );
}
