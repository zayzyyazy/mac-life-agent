import { motion } from 'framer-motion';
import { ChevronDown, Zap } from 'lucide-react';
import { NAV_SECTIONS, MODE_THEMES } from '../data/mockData';
import { getModeConfig } from '../data/modeConfig';

export default function Sidebar({
  workspaces,
  activeWorkspaceId,
  onWorkspaceChange,
  currentPage,
  onNavigate,
  footerStatus,
}) {
  const active = workspaces.find((w) => w.id === activeWorkspaceId) || workspaces[0];
  const theme = MODE_THEMES[active?.mode] || MODE_THEMES.Building;
  const modeConfig = getModeConfig(active?.mode);
  const ModeIcon = modeConfig.icon;

  return (
    <aside className="flex h-full flex-col glass p-3">
      <div className="mb-4 px-1" data-tauri-drag-region>
        <div className="flex items-center gap-2">
          <div className={`h-8 w-8 rounded-lg bg-gradient-to-br ${theme.gradient}`} />
          <div>
            <p className="text-sm font-bold gradient-text">Mac Life Agent</p>
            <p className="text-[10px] text-muted">Desktop · Local agent</p>
          </div>
        </div>
      </div>

      <label className="mb-2 px-1 text-[10px] uppercase tracking-wider text-muted">
        Workspace
      </label>
      <div className="relative mb-4">
        <select
          value={activeWorkspaceId}
          onChange={(e) => onWorkspaceChange(Number(e.target.value))}
          className="input-field appearance-none pr-8 text-sm"
        >
          {workspaces.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
        <ChevronDown className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
      </div>

      {active && (
        <motion.span
          layoutId="mode-badge"
          className={`mb-4 inline-flex w-fit items-center gap-1 rounded-full bg-gradient-to-r px-3 py-1 text-xs font-semibold text-white ${theme.gradient}`}
        >
          {ModeIcon ? <ModeIcon className="h-3 w-3" /> : <Zap className="h-3 w-3" />}
          {active.mode}
        </motion.span>
      )}

      <nav className="flex-1 space-y-3 overflow-y-auto">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label}>
            <p className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-wider text-muted">
              {section.label}
            </p>
            <ul className="space-y-0.5">
              {section.pages.map((page) => {
                const isActive = page === currentPage;
                return (
                  <li key={page}>
                    <button
                      type="button"
                      onClick={() => onNavigate(page)}
                      className={`w-full rounded-xl px-3 py-2 text-left text-sm transition-all ${
                        isActive
                          ? `bg-gradient-to-r ${theme.gradient} bg-opacity-30 font-medium text-white shadow-glow-sm`
                          : 'text-slate-400 hover:bg-white/5 hover:text-slate-200'
                      }`}
                      style={isActive ? { background: 'linear-gradient(90deg, rgba(124,58,237,0.35), rgba(79,70,229,0.25))' } : undefined}
                    >
                      {isActive ? '▸ ' : ''}
                      {page}
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <p className="mt-2 px-2 text-[10px] text-muted leading-snug">{footerStatus}</p>
    </aside>
  );
}
