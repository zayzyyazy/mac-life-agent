import { motion } from 'framer-motion';
import { getModeConfig } from '../data/modeConfig';

export default function MissionHeader({ pageName, workspace, thinking = false }) {
  const mode = workspace?.mode || 'Building';
  const config = getModeConfig(mode);
  const Icon = config.icon;

  return (
    <motion.header
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass mb-3 flex flex-wrap items-center gap-4 px-5 py-3"
      data-tauri-drag-region
    >
      <div className={`flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br ${config.gradient} shadow-glow-sm`}>
        <Icon className="h-5 w-5 text-white" />
      </div>
      <div className="min-w-0 flex-1">
        <p className="text-[10px] uppercase tracking-[0.12em] text-muted">
          Mac Life Agent · {mode} mode
        </p>
        <h1 className={`text-xl font-bold bg-gradient-to-r ${config.gradient} bg-clip-text text-transparent`}>
          {pageName}
        </h1>
        <p className="mt-0.5 text-sm text-slate-400">
          {workspace?.name || 'No workspace'} ·{' '}
          <span className={`rounded-full bg-gradient-to-r ${config.gradient} px-2 py-0.5 text-xs text-white`}>
            {mode}
          </span>
          {thinking && (
            <span className="ml-2 inline-flex items-center gap-1 text-violet-300">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-violet-400" />
              Thinking…
            </span>
          )}
        </p>
      </div>
    </motion.header>
  );
}
