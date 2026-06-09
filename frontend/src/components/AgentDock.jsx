import { motion } from 'framer-motion';
import { Bot, ArrowRight } from 'lucide-react';
import TimelineEvent from './TimelineEvent';
import GlassCard from './GlassCard';
import { timelineEvents } from '../data/mockData';
import { getModeConfig } from '../data/modeConfig';

export default function AgentDock({
  pendingCount,
  workspace,
  defaultMission,
  currentPage,
  apiOnline,
  timeline = timelineEvents,
  onNavigate,
}) {
  const mode = workspace?.mode || 'Building';
  const config = getModeConfig(mode);
  const mission = workspace?.priority || defaultMission || config.defaultMission;

  const nextActions = [
    { label: 'Agent Chat', page: 'Agent Chat' },
    ...config.quickActions.slice(0, 2).map((a) => ({ label: a.label, page: a.page })),
  ];

  return (
    <aside className="flex h-full max-h-[calc(100vh-1.5rem)] flex-col gap-2 overflow-hidden">
      <div className="glass-sm flex items-center gap-2 p-3 shrink-0">
        <span className="relative flex h-2 w-2">
          <span className={`absolute inline-flex h-full w-full animate-ping rounded-full opacity-75 ${apiOnline ? 'bg-emerald-400' : 'bg-amber-400'}`} />
          <span className={`relative inline-flex h-2 w-2 rounded-full ${apiOnline ? 'bg-emerald-500' : 'bg-amber-500'}`} />
        </span>
        <Bot className="h-4 w-4 text-violet-400" />
        <span className="text-sm font-semibold">AI Agent</span>
        <span className={`ml-auto text-[10px] ${apiOnline ? 'text-emerald-400' : 'text-amber-400'}`}>
          {apiOnline ? 'Live' : 'Demo'}
        </span>
      </div>

      <GlassCard title="Current mission" glow delay={0.05}>
        <p className="text-xs leading-relaxed text-slate-300">{mission}</p>
        <p className="mt-2 text-[10px] text-muted">{workspace?.name} · {mode}</p>
      </GlassCard>

      <div className="glass-sm p-3 shrink-0">
        <p className="text-[10px] uppercase text-violet-300">Recommended next</p>
        <p className="mt-1 text-xs text-slate-300">{config.recommendedNext}</p>
      </div>

      <div className="glass-sm p-3 shrink-0">
        <p className="text-[10px] uppercase text-muted mb-1">On this page ({currentPage})</p>
        <ul className="text-xs text-slate-400 space-y-0.5">
          {config.dockCapabilities.slice(0, 3).map((c) => (
            <li key={c}>· {c}</li>
          ))}
        </ul>
      </div>

      <div className="grid grid-cols-2 gap-2 shrink-0">
        <div className="glass-sm p-2 text-center">
          <p className="text-[10px] uppercase text-muted">Approvals</p>
          <p className="gradient-text text-lg font-bold">{pendingCount}</p>
        </div>
        <div className="glass-sm p-2 text-center">
          <p className="text-[10px] uppercase text-muted">Drafts</p>
          <p className="text-lg font-bold text-slate-100">2</p>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto glass-sm p-3">
        <p className="mb-2 text-xs font-semibold text-slate-300">Recent activity</p>
        <div className="space-y-1">
          {timeline.slice(0, 5).map((e, i) => (
            <TimelineEvent key={e.id} {...e} index={i} />
          ))}
        </div>
      </div>

      <div className="space-y-1 shrink-0 pb-1">
        <p className="px-1 text-[10px] uppercase text-muted">Next</p>
        {nextActions.map(({ label, page }) => (
          <button
            key={label}
            type="button"
            onClick={() => onNavigate(page)}
            className="btn-ghost flex w-full items-center justify-between text-xs py-1.5"
          >
            {label}
            <ArrowRight className="h-3 w-3" />
          </button>
        ))}
      </div>
    </aside>
  );
}
