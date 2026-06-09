import { motion } from 'framer-motion';
import { ArrowRight, FileText, Inbox } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import TimelineEvent from '../components/TimelineEvent';
import PageLoadState from '../components/PageLoadState';
import { useDashboard } from '../hooks/useDashboard';
import { getModeConfig } from '../data/modeConfig';
import { timelineEvents as demoTimeline } from '../data/mockData';

function formatTime(iso) {
  if (!iso) return '';
  try {
    const d = new Date(iso);
    const diff = Date.now() - d.getTime();
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return d.toLocaleDateString();
  } catch {
    return iso;
  }
}

export default function Dashboard({
  onNavigate,
  pendingCount,
  workspace: activeWorkspace,
  defaultMission,
  apiOnline,
  isDemoMode,
  dataVersion = 0,
}) {
  const dash = useDashboard(apiOnline, dataVersion);
  const ws = dash.workspace || activeWorkspace;
  const mode = ws?.mode || 'Building';
  const config = getModeConfig(mode);
  const ModeIcon = config.icon;
  const mission = ws?.priority || defaultMission || config.defaultMission;

  const metrics = dash.metrics || {};
  const workspaceCount = metrics.workspaces ?? (isDemoMode ? 3 : 0);
  const pending = metrics.pending_approvals ?? pendingCount;
  const brain =
    metrics.brain === 'openai' ? 'OpenAI' : metrics.brain === 'template' ? 'Template' : apiOnline ? 'Live' : 'Demo';

  const activity = isDemoMode && !apiOnline ? demoTimeline : dash.activity;
  const createCards =
    dash.createRunActions?.length > 0 ? dash.createRunActions : config.dashboardCards?.map((c) => ({
      id: c.title,
      title: c.title,
      emoji: '✨',
      description: c.detail,
      approval: 'Varies',
      output: c.detail,
      page: c.action,
    })) || [];

  return (
    <PageLoadState
      loading={apiOnline && dash.loading}
      error={apiOnline ? dash.error : null}
      onRetry={dash.reload}
      isDemoMode={isDemoMode}
    >
      <div className="space-y-4">
        <GlassCard title="What to do next" glow delay={0}>
          <div className="flex items-start gap-3">
            <div className={`rounded-xl bg-gradient-to-br ${config.gradient} p-3`}>
              <ModeIcon className="h-6 w-6 text-white" />
            </div>
            <div>
              <p className="text-slate-200">{mission}</p>
              <p className="mt-2 text-xs text-muted">
                {ws?.name || 'No workspace'} · {mode} mode
              </p>
              <button
                type="button"
                className="btn-primary mt-3 text-xs"
                onClick={() => onNavigate('Agent Chat')}
              >
                Start in Agent Chat
                <ArrowRight className="ml-1 inline h-3 w-3" />
              </button>
            </div>
          </div>
        </GlassCard>

        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[
            { label: 'Workspaces', value: workspaceCount, accent: false },
            { label: 'Approvals', value: pending, accent: pending > 0 },
            { label: 'Mode', value: metrics.mode || mode },
            { label: 'Brain', value: brain, accent: brain === 'OpenAI' },
          ].map((m, i) => (
            <motion.div
              key={m.label}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.1 + i * 0.05 }}
              className="glass-sm p-4 text-center"
            >
              <p className="text-[10px] uppercase tracking-wider text-muted">{m.label}</p>
              <p
                className={`mt-1 text-xl font-bold truncate ${
                  m.accent ? 'gradient-text' : 'text-slate-100'
                }`}
              >
                {m.value}
              </p>
            </motion.div>
          ))}
        </div>

        {createCards.length > 0 && (
          <GlassCard title="Start here" delay={0.1}>
            <div className="grid gap-3 sm:grid-cols-2">
              {createCards.map((card, i) => (
                <motion.button
                  key={card.id || card.title}
                  type="button"
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.12 + i * 0.04 }}
                  onClick={() => onNavigate(card.page || 'Agent Chat')}
                  className="glass-sm p-4 text-left hover:border-violet-500/30"
                >
                  <p className="text-sm font-semibold text-slate-100">
                    {card.emoji ? `${card.emoji} ` : ''}
                    {card.title}
                  </p>
                  <p className="mt-1 text-xs text-muted line-clamp-2">{card.description}</p>
                  <p className="mt-2 text-[10px] text-violet-300/80">
                    Approval: {card.approval} · {card.output}
                  </p>
                </motion.button>
              ))}
            </div>
          </GlassCard>
        )}

        <div className="grid gap-3 lg:grid-cols-2">
          <GlassCard title="Recent drafts" delay={0.15}>
            {dash.drafts?.length > 0 ? (
              <ul className="space-y-2">
                {dash.drafts.map((d) => (
                  <li
                    key={d.id}
                    className="rounded-lg border border-edge bg-white/5 px-3 py-2"
                  >
                    <div className="flex items-center gap-2">
                      <FileText className="h-3.5 w-3.5 text-cyan-400" />
                      <span className="text-xs font-medium text-slate-200">
                        {d.title || d.type}
                      </span>
                    </div>
                    <p className="mt-1 text-[11px] text-muted line-clamp-2">{d.content}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted py-4 text-center">
                {apiOnline ? 'No drafts yet — approve send actions to create them.' : 'Connect backend for drafts.'}
              </p>
            )}
          </GlassCard>

          <GlassCard title="Suggestions" delay={0.18}>
            <div className="space-y-2">
              {config.dashboardCards?.slice(0, 3).map((card) => (
                <button
                  key={card.title}
                  type="button"
                  onClick={() => onNavigate(card.action)}
                  className="flex w-full items-center gap-2 rounded-lg border border-edge bg-white/5 px-3 py-2 text-left text-xs hover:border-violet-500/30"
                >
                  <Inbox className="h-4 w-4 text-violet-400" />
                  <span className="text-slate-200">{card.title}</span>
                </button>
              ))}
            </div>
          </GlassCard>
        </div>

        <GlassCard title="Recent agent activity" delay={0.22}>
          <div className="space-y-1 max-h-56 overflow-y-auto">
            {activity?.length > 0 ? (
              activity.map((e, i) => (
                <TimelineEvent
                  key={e.id || i}
                  icon={e.icon}
                  title={e.title}
                  detail={e.detail}
                  time={formatTime(e.time) || e.time}
                  accent={e.accent}
                  index={i}
                />
              ))
            ) : (
              <p className="py-6 text-center text-sm text-muted">No activity logged yet.</p>
            )}
          </div>
        </GlassCard>
      </div>
    </PageLoadState>
  );
}
