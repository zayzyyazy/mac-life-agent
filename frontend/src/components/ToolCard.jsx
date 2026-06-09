import { motion } from 'framer-motion';
import { CheckCircle2, AlertCircle } from 'lucide-react';

const ok = new Set(['installed', 'available', 'configured']);

export default function ToolCard({ name, type, status, notes, index = 0 }) {
  const healthy = ok.has(status);
  return (
    <motion.div
      whileHover={{ scale: 1.02, y: -2 }}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06 }}
      className={`glass-sm p-3 border-l-2 ${healthy ? 'border-l-emerald-500' : 'border-l-amber-500'}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-sm font-semibold text-slate-100">{name}</p>
          <p className="text-[10px] uppercase tracking-wider text-muted">{type}</p>
        </div>
        {healthy ? (
          <CheckCircle2 className="h-4 w-4 text-emerald-400" />
        ) : (
          <AlertCircle className="h-4 w-4 text-amber-400" />
        )}
      </div>
      <p className="mt-2 text-xs text-slate-400">{status}</p>
      {notes && <p className="mt-1 text-[11px] text-muted">{notes}</p>}
    </motion.div>
  );
}
