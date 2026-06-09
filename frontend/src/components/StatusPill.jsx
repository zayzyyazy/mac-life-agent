const VARIANTS = {
  connected: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
  demo: 'border-amber-500/40 bg-amber-500/15 text-amber-200',
  offline: 'border-red-500/40 bg-red-500/15 text-red-300',
  neutral: 'border-slate-500/40 bg-slate-500/15 text-slate-300',
  checking: 'border-slate-500/40 bg-slate-500/15 text-slate-400',
};

export default function StatusPill({ variant = 'neutral', label, dot = true }) {
  const cls = VARIANTS[variant] || VARIANTS.neutral;
  const dotColor =
    variant === 'connected'
      ? 'bg-emerald-400'
      : variant === 'demo'
        ? 'bg-amber-400'
        : variant === 'offline'
          ? 'bg-red-400'
          : 'bg-slate-400';

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${cls}`}
    >
      {dot && <span className={`h-1.5 w-1.5 rounded-full ${dotColor}`} />}
      {label}
    </span>
  );
}
