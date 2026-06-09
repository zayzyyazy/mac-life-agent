import { motion } from 'framer-motion';
import { FileCode } from 'lucide-react';

const STATUS_STYLES = {
  draft: { color: 'text-slate-400', bg: 'bg-slate-500/20', label: '◆ Draft' },
  submitted: { color: 'text-blue-400', bg: 'bg-blue-500/20', label: '◎ Submitted' },
  approved: { color: 'text-violet-400', bg: 'bg-violet-500/20', label: '✓ Approved' },
  applied: { color: 'text-emerald-400', bg: 'bg-emerald-500/20', label: '● Applied' },
  rolled_back: { color: 'text-red-400', bg: 'bg-red-500/20', label: '↩ Rolled Back' },
};

export default function PatchCard({ draft, index = 0, onSelect }) {
  const s = STATUS_STYLES[draft.status] || STATUS_STYLES.draft;
  return (
    <motion.button
      type="button"
      onClick={() => onSelect?.(draft)}
      whileHover={{ scale: 1.01 }}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="glass-sm w-full p-4 text-left transition-colors hover:border-violet-500/30"
    >
      <div className="flex items-center gap-3">
        <div className="rounded-lg bg-violet-500/20 p-2">
          <FileCode className="h-4 w-4 text-violet-400" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate font-mono text-sm text-slate-100">{draft.targetFile}</p>
          <p className="mt-0.5 text-xs text-muted">{draft.reason}</p>
        </div>
        <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${s.bg} ${s.color}`}>
          {s.label}
        </span>
      </div>
      <div className="mt-3 flex gap-3 text-[11px] text-muted">
        <span className="text-emerald-400">+{draft.stats?.additions ?? 0}</span>
        <span className="text-red-400">-{draft.stats?.deletions ?? 0}</span>
        <span className={`risk-${draft.risk?.toLowerCase()}`}>{draft.risk} risk</span>
      </div>
    </motion.button>
  );
}
