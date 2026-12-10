import { motion } from "framer-motion";
import type { ReactNode } from "react";

interface Props {
  title: string;
  note?: string;
  children: ReactNode;
}

export function Section({ title, note, children }: Props) {
  return (
    <motion.section
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="mt-8"
    >
      <h3 className="text-base font-semibold text-ink">{title}</h3>
      {note && <p className="mt-0.5 text-sm text-muted">{note}</p>}
      <div className="mt-3">{children}</div>
    </motion.section>
  );
}
