import { useCallback, useEffect, useState } from 'react';
import { Shield, Plus, RefreshCw, Loader2, CheckCircle, AlertCircle } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import EmptyState from '../components/EmptyState';
import {
  listTerminalQueue,
  queueTerminalCommand,
  requestTerminalApproval,
} from '../api/endpoints';
import { mapTerminalCommand } from '../api/mappers';
import { terminalQueue as demoQueue } from '../data/mockData';

export default function Terminal({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
  onDataChange,
  dataVersion = 0,
}) {
  const [queue, setQueue] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [command, setCommand] = useState('git status');
  const [cwd, setCwd] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setQueue(demoQueue.map((c, i) => mapTerminalCommand({
        id: c.id,
        command: c.command,
        working_directory: workspace?.folder || '~',
        status: c.status,
        output: '',
        approval_id: c.status === 'approved' ? 999 : null,
        workspace_id: workspace?.id,
        created_at: '',
      })));
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    const res = await listTerminalQueue({ workspaceId: workspace?.id });
    if (res.ok) {
      setQueue((res.data || []).map(mapTerminalCommand));
    } else {
      setError(res.error);
      setQueue([]);
    }
    setLoading(false);
  }, [apiOnline, workspace?.id, workspace?.folder]);

  useEffect(() => {
    if (workspace?.folder && !cwd) setCwd(workspace.folder);
  }, [workspace?.folder]);

  useEffect(() => {
    load();
  }, [load, dataVersion]);

  const handleQueue = async (e) => {
    e.preventDefault();
    if (!apiOnline || !workspace?.id || !command.trim()) return;
    setBusy(true);
    setMessage(null);
    const res = await queueTerminalCommand({
      workspace_id: workspace.id,
      command: command.trim(),
      working_directory: cwd || workspace.folder,
    });
    setBusy(false);
    if (res.ok) {
      setMessage({ type: 'success', text: res.data?.message || 'Queued.' });
      await load();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  const handleRequestApproval = async (cmdId) => {
    setBusy(true);
    const res = await requestTerminalApproval(cmdId);
    setBusy(false);
    if (res.ok) {
      setMessage({
        type: 'success',
        text: `${res.data?.message || 'Approval created.'}`,
      });
      await load();
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  return (
    <PageLoadState loading={loading && apiOnline} error={error} onRetry={load} isDemoMode={isDemoMode}>
      <div className="space-y-4">
        <GlassCard title="Approval-gated terminal" glow>
          <p className="text-sm text-slate-300">
            Commands are queued here only. Nothing runs until you approve in Approval Center.
          </p>
        </GlassCard>

        {apiOnline && workspace?.id && (
          <GlassCard title="Queue command">
            <form onSubmit={handleQueue} className="space-y-3">
              <input
                className="input-field font-mono text-sm"
                value={command}
                onChange={(e) => setCommand(e.target.value)}
                placeholder="git status"
              />
              <input
                className="input-field font-mono text-xs"
                value={cwd}
                onChange={(e) => setCwd(e.target.value)}
                placeholder="Working directory"
              />
              <button type="submit" className="btn-primary flex items-center gap-2 text-xs" disabled={busy}>
                {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Plus className="h-3 w-3" />}
                Queue (no run)
              </button>
            </form>
          </GlassCard>
        )}

        {message && (
          <p className={`text-sm ${message.type === 'success' ? 'text-emerald-300' : 'text-red-300'}`}>
            {message.text}
          </p>
        )}

        <div className="flex justify-between items-center">
          <p className="text-xs font-semibold text-muted uppercase tracking-wider">Queue history</p>
          {apiOnline && (
            <button type="button" className="btn-ghost text-xs flex items-center gap-1" onClick={load}>
              <RefreshCw className="h-3 w-3" />
              Refresh
            </button>
          )}
        </div>

        {queue.length === 0 ? (
          <EmptyState title="Queue empty" detail="Add a command above, then request approval." />
        ) : (
          <div className="space-y-3">
            {queue.map((cmd) => (
              <div key={cmd.id} className="glass p-4">
                <pre className="font-mono text-sm text-cyan-200/90 overflow-x-auto">{cmd.command}</pre>
                <p className="mt-2 text-[10px] text-muted">cwd: {cmd.workingDirectory}</p>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <span className="rounded-full bg-white/10 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                    {cmd.status}
                  </span>
                  {cmd.approvalId ? (
                    <span className="flex items-center gap-1 text-[10px] text-emerald-300">
                      <CheckCircle className="h-3 w-3" />
                      Approval #{cmd.approvalId}
                    </span>
                  ) : apiOnline ? (
                    <span className="flex items-center gap-1 text-[10px] text-amber-300">
                      <AlertCircle className="h-3 w-3" />
                      Needs approval
                    </span>
                  ) : null}
                </div>
                {cmd.output && (
                  <pre className="mt-2 max-h-32 overflow-auto rounded bg-black/30 p-2 text-[10px] text-slate-300">
                    {cmd.output}
                  </pre>
                )}
                <div className="mt-3 flex flex-wrap gap-2">
                  {!cmd.approvalId && apiOnline && (
                    <button
                      type="button"
                      className="btn-primary text-xs flex items-center gap-1"
                      onClick={() => handleRequestApproval(cmd.id)}
                      disabled={busy}
                    >
                      <Shield className="h-3 w-3" />
                      Request approval
                    </button>
                  )}
                  {cmd.approvalId && (
                    <button
                      type="button"
                      className="btn-ghost text-xs"
                      onClick={() => onNavigate('Approval Center')}
                    >
                      Open Approval Center
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </PageLoadState>
  );
}
