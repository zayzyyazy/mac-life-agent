import { useState, useEffect, useCallback } from 'react';
import { motion } from 'framer-motion';
import { Wand2, FolderGit2, Copy, Check, Shield, RefreshCw, Loader2 } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import ToolCard from '../components/ToolCard';
import PageLoadState from '../components/PageLoadState';
import { apiGet, apiPost } from '../api/client';
import { mapCodingTask } from '../api/mappers';
import { getModeConfig } from '../data/modeConfig';
import {
  codingTools,
  repoProfile,
  codingTasks as demoTasks,
  patchPlan,
} from '../data/mockData';

export default function CodingMissionControl({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
}) {
  const [mission, setMission] = useState('');
  const [title, setTitle] = useState('');
  const [taskType, setTaskType] = useState('Feature');
  const [preferredTool, setPreferredTool] = useState('Auto');
  const [routed, setRouted] = useState(null);
  const [copied, setCopied] = useState(false);
  const [routing, setRouting] = useState(false);
  const [routeError, setRouteError] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [loadingTasks, setLoadingTasks] = useState(false);

  const mode = workspace?.mode || 'Building';
  const config = getModeConfig(mode);

  const loadTasks = useCallback(async () => {
    if (!apiOnline || !workspace?.id) {
      setTasks(isDemoMode ? demoTasks : []);
      return;
    }
    setLoadingTasks(true);
    const res = await apiGet(`/coding/tasks?workspace_id=${workspace.id}`, { timeoutMs: 10000 });
    if (res.ok && Array.isArray(res.data)) {
      setTasks(res.data.map(mapCodingTask));
    }
    setLoadingTasks(false);
  }, [apiOnline, workspace?.id, isDemoMode]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks]);

  const handleRoute = async () => {
    if (!mission.trim()) return;
    setRouting(true);
    setRouteError(null);
    setRouted(null);

    if (apiOnline && workspace?.id) {
      const res = await apiPost(
        '/coding/route',
        {
          workspace_id: workspace.id,
          title: (title || mission).slice(0, 80),
          user_request: mission,
          task_type: taskType,
          preferred_tool: preferredTool,
        },
        { timeoutMs: 45000 }
      );
      setRouting(false);
      if (res.ok && res.data?.ok) {
        const r = res.data.routed || {};
        setRouted({
          tool: r.recommended_tool_name || r.recommended_tool || 'Cursor',
          reason: r.reason || res.data.message,
          prompt: r.generated_prompt || '',
          launchCommand: r.launch_command || '',
          taskId: res.data.task_id,
          live: true,
        });
        await loadTasks();
        return;
      }
      setRouteError(res.error || res.data?.detail || 'Route failed');
      return;
    }

    setRouting(false);
    setRouted({
      tool: 'Cursor',
      reason: 'UI/component work fits IDE-assisted editing (demo routing).',
      prompt: `# Cursor task\n\n## Task\n${mission}\n\n## Repo\n\`${workspace?.folder || repoProfile.repoPath}\`\n\n## Mode\n${mode}`,
      launchCommand: `open -a "Cursor" "${workspace?.folder || repoProfile.repoPath}"`,
      live: false,
    });
  };

  const copyPrompt = async () => {
    if (!routed?.prompt) return;
    try {
      await navigator.clipboard.writeText(routed.prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* ignore */
    }
  };

  return (
    <PageLoadState isDemoMode={isDemoMode}>
      <div className="space-y-4">
        <GlassCard title="New coding mission" glow>
          <p className="text-sm text-muted mb-3">
            What do you want Cursor, Claude Code, or Codex to build?
          </p>
          <input
            className="input-field mb-2 text-sm"
            placeholder="Task title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <textarea
            value={mission}
            onChange={(e) => setMission(e.target.value)}
            placeholder="What do you want Cursor/Claude/Codex to build?"
            rows={3}
            className="input-field resize-none"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <select
              className="input-field w-auto min-w-[120px]"
              value={taskType}
              onChange={(e) => setTaskType(e.target.value)}
            >
              <option>Feature</option>
              <option>Bug</option>
              <option>UI</option>
              <option>Refactor</option>
            </select>
            <select
              className="input-field w-auto min-w-[140px]"
              value={preferredTool}
              onChange={(e) => setPreferredTool(e.target.value)}
            >
              <option>Auto</option>
              <option>Cursor</option>
              <option>Claude Code</option>
              <option>Patch Engine</option>
            </select>
            <button
              type="button"
              className="btn-primary flex items-center gap-2"
              onClick={handleRoute}
              disabled={routing}
            >
              {routing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wand2 className="h-4 w-4" />}
              Route mission
            </button>
            {apiOnline && (
              <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={loadTasks}>
                <RefreshCw className="h-3 w-3" />
                Refresh tasks
              </button>
            )}
          </div>
          {routeError && <p className="mt-2 text-xs text-red-300">{routeError}</p>}
        </GlassCard>

        {routed && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-3">
            <GlassCard title={`Recommended: ${routed.tool}`}>
              <p className="text-sm text-slate-400">{routed.reason}</p>
              {routed.taskId && (
                <p className="mt-1 text-xs text-emerald-300">Task #{routed.taskId} saved</p>
              )}
              {routed.launchCommand && (
                <p className="mt-2 font-mono text-[11px] text-cyan-300 break-all">{routed.launchCommand}</p>
              )}
            </GlassCard>
            <GlassCard title="Generated prompt preview">
              <pre className="max-h-48 overflow-auto whitespace-pre-wrap font-mono text-[11px] text-slate-300">
                {routed.prompt || '(no prompt)'}
              </pre>
              <div className="mt-3 flex flex-wrap gap-2">
                <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={copyPrompt}>
                  {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                  Copy prompt
                </button>
                <button type="button" className="btn-primary text-xs" onClick={() => onNavigate('Approval Center')}>
                  <Shield className="mr-1 inline h-3 w-3" />
                  Open Approval Center
                </button>
              </div>
            </GlassCard>
          </motion.div>
        )}

        <GlassCard title="Task history">
          {loadingTasks ? (
            <p className="py-4 text-center text-sm text-muted">Loading tasks…</p>
          ) : tasks.length > 0 ? (
            <ul className="space-y-3 max-h-64 overflow-y-auto">
              {tasks.map((t) => (
                <li key={t.id} className="rounded-lg border border-edge bg-white/5 p-3">
                  <div className="flex justify-between gap-2">
                    <p className="font-medium text-slate-100">{t.title}</p>
                    <span className="text-[10px] uppercase text-violet-300">{t.status}</span>
                  </div>
                  <p className="mt-1 text-xs text-muted line-clamp-2">{t.userRequest}</p>
                  <p className="mt-1 text-[10px] text-cyan-300/90">
                    Tool: {t.selectedTool || '—'} · {t.taskType}
                  </p>
                  {t.launchCommand && (
                    <p className="mt-1 font-mono text-[10px] text-muted truncate">{t.launchCommand}</p>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="py-4 text-center text-sm text-muted">
              {apiOnline ? 'No coding tasks yet — route a mission above.' : 'Connect backend for task history.'}
            </p>
          )}
        </GlassCard>

        <GlassCard title="Repo intelligence">
          <div className="flex items-start gap-3">
            <FolderGit2 className="h-8 w-8 text-cyan-400" />
            <div className="min-w-0 flex-1 font-mono text-xs">
              <p>
                <span className="text-muted">Stack </span>
                {repoProfile.stack}
              </p>
              <p className="mt-1 truncate text-cyan-200/90">{workspace?.folder || repoProfile.repoPath}</p>
            </div>
          </div>
        </GlassCard>

        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {codingTools.map((t, i) => (
            <ToolCard key={t.id} {...t} index={i} />
          ))}
        </div>

        {isDemoMode && mode === 'Building' && (
          <GlassCard title="Patch plan preview (demo)">
            <p className="font-medium">{patchPlan.title}</p>
            <p className="mt-1 text-xs text-muted">{patchPlan.summary}</p>
            <button type="button" className="btn-ghost mt-2 text-xs" onClick={() => onNavigate('Patch Plans')}>
              Open Patch Plans
            </button>
          </GlassCard>
        )}

        <p className="text-xs text-muted">{config.recommendedNext}</p>
      </div>
    </PageLoadState>
  );
}
