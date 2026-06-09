import { motion } from 'framer-motion';
import { Check, X, ExternalLink, Loader2, Terminal } from 'lucide-react';
import GlassCard from './GlassCard';

export default function ApprovalCard({
  approval,
  onApprove,
  onReject,
  index = 0,
  compact = false,
  busy = false,
  actionResult,
}) {
  const pending = approval.status === 'pending';
  const riskClass = `risk-${approval.risk?.toLowerCase()}`;

  const expected =
    approval.reason ||
    (approval.launchCommand ? 'Will run launch command after approve.' : 'Review payload before approving.');

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08, type: 'spring', stiffness: 260, damping: 24 }}
      className={`glass overflow-hidden ${pending ? 'ring-1 ring-violet-500/30' : ''}`}
    >
      <div
        className={`h-1 w-full bg-gradient-to-r ${
          approval.risk === 'High'
            ? 'from-red-500 via-orange-500 to-amber-500'
            : approval.risk === 'Medium'
              ? 'from-amber-500 via-violet-500 to-indigo-500'
              : 'from-emerald-500 via-teal-500 to-cyan-500'
        }`}
      />
      <div className="p-4">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <p className="text-xs text-muted">#{approval.id}</p>
            <h3 className="text-base font-semibold text-slate-100">{approval.title}</h3>
          </div>
          <div className="flex items-center gap-2">
            <span className={`text-xs font-semibold ${riskClass}`}>{approval.risk}</span>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide ${
                approval.status === 'pending'
                  ? 'bg-amber-500/20 text-amber-300'
                  : approval.status === 'approved'
                    ? 'bg-emerald-500/20 text-emerald-300'
                    : 'bg-red-500/20 text-red-300'
              }`}
            >
              {approval.status}
            </span>
          </div>
        </div>

        <p className="mt-2 text-sm text-slate-400">{expected}</p>
        <p className="mt-1 font-mono text-[11px] text-muted">{approval.actionType}</p>
        {approval.target && (
          <p className="mt-1 text-xs text-cyan-200/80">Target: {approval.target}</p>
        )}

        {!compact && approval.launchCommand && (
          <pre className="mt-3 max-h-20 overflow-auto rounded-lg bg-black/30 p-2 font-mono text-[10px] text-cyan-200/90">
            {approval.launchCommand}
          </pre>
        )}

        {!compact && approval.diffPreview && (
          <pre className="mt-2 max-h-24 overflow-auto rounded-lg border border-edge bg-black/40 p-2 font-mono text-[10px] text-slate-300">
            {approval.diffPreview}
          </pre>
        )}

        {(approval.executionSummary || actionResult?.message) && (
          <div className="mt-3 rounded-lg border border-emerald-500/25 bg-emerald-950/30 p-3">
            <p className="text-[10px] uppercase tracking-wider text-emerald-400">Execution result</p>
            <p className="mt-1 text-sm text-emerald-100">
              {actionResult?.message || approval.executionSummary}
            </p>
          </div>
        )}

        {(approval.stdout || approval.stderr) && (
          <div className="mt-3 space-y-2">
            <p className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-muted">
              <Terminal className="h-3 w-3" />
              Terminal output
            </p>
            {approval.stdout && (
              <pre className="max-h-32 overflow-auto rounded-lg bg-black/40 p-2 font-mono text-[10px] text-slate-200">
                {approval.stdout}
              </pre>
            )}
            {approval.stderr && (
              <pre className="max-h-24 overflow-auto rounded-lg bg-red-950/40 p-2 font-mono text-[10px] text-red-200/90">
                {approval.stderr}
              </pre>
            )}
          </div>
        )}

        {approval.patchPlanId && (
          <p className="mt-2 text-xs text-violet-300">
            Linked patch plan #{approval.patchPlanId}
          </p>
        )}

        {pending && (
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              className="btn-primary flex items-center gap-2"
              onClick={() => onApprove(approval.id)}
              disabled={busy}
            >
              {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Check className="h-4 w-4" />}
              Approve once
            </button>
            <button
              type="button"
              className="btn-danger flex items-center gap-2"
              onClick={() => onReject(approval.id)}
              disabled={busy}
            >
              <X className="h-4 w-4" /> Reject
            </button>
            {approval.codingTaskId && (
              <button type="button" className="btn-ghost flex items-center gap-2 text-xs">
                <ExternalLink className="h-3 w-3" /> Task #{approval.codingTaskId}
              </button>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}
