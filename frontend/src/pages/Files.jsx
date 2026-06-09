import { useCallback, useEffect, useState } from 'react';
import { FileText, Plus, Pencil, RefreshCw, Loader2, Shield, AlertTriangle } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import {
  listWorkspaceFiles,
  readWorkspaceFile,
  createFileApproval,
  editFileApproval,
} from '../api/endpoints';
import { mapFileEntry } from '../api/mappers';

export default function Files({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
  onDataChange,
  dataVersion = 0,
}) {
  const [entries, setEntries] = useState([]);
  const [selectedPath, setSelectedPath] = useState('');
  const [content, setContent] = useState('');
  const [loading, setLoading] = useState(true);
  const [readError, setReadError] = useState(null);
  const [listError, setListError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);
  const [newPath, setNewPath] = useState('notes.md');
  const [newContent, setNewContent] = useState('# Notes\n');

  const loadList = useCallback(async () => {
    if (!apiOnline || !workspace?.id) {
      setEntries([]);
      setListError(apiOnline ? null : null);
      setLoading(false);
      return;
    }
    setLoading(true);
    setListError(null);
    const res = await listWorkspaceFiles(workspace.id);
    if (res.ok) {
      setEntries((res.data?.entries || []).map(mapFileEntry));
    } else {
      setListError(res.error);
      setEntries([]);
    }
    setLoading(false);
  }, [apiOnline, workspace?.id]);

  useEffect(() => {
    loadList();
  }, [loadList, dataVersion]);

  const handleRead = async (path) => {
    if (!apiOnline || !workspace?.id) return;
    setSelectedPath(path);
    setReadError(null);
    setContent('');
    const res = await readWorkspaceFile(workspace.id, path);
    if (res.ok) {
      setContent(res.data?.content || '');
    } else {
      setReadError(res.error);
    }
  };

  const handleCreateApproval = async () => {
    if (!apiOnline || !workspace?.id) return;
    setBusy(true);
    setMessage(null);
    const res = await createFileApproval({
      workspace_id: workspace.id,
      path: newPath,
      content: newContent,
    });
    setBusy(false);
    if (res.ok) {
      setMessage({ type: 'success', text: res.data?.message });
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  const handleEditApproval = async () => {
    if (!apiOnline || !workspace?.id || !selectedPath) return;
    setBusy(true);
    setMessage(null);
    const res = await editFileApproval({
      workspace_id: workspace.id,
      path: selectedPath,
      content,
    });
    setBusy(false);
    if (res.ok) {
      setMessage({ type: 'success', text: res.data?.message });
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  if (!workspace?.folder && apiOnline) {
    return (
      <PageLoadState isDemoMode={false}>
        <GlassCard>
          <p className="text-sm text-amber-200">Set a folder path on this workspace to browse files.</p>
        </GlassCard>
      </PageLoadState>
    );
  }

  return (
    <PageLoadState
      loading={loading && apiOnline}
      error={listError}
      onRetry={loadList}
      isDemoMode={isDemoMode}
      emptyMessage={apiOnline ? 'No files in workspace folder.' : undefined}
      isEmpty={apiOnline && !loading && entries.length === 0}
    >
      <div className="space-y-4">
        <GlassCard title="Workspace files" glow>
          <p className="text-sm text-slate-300">
            Browse <span className="font-mono text-cyan-300/90">{workspace?.folder}</span>. Reads are safe;
            writes require approval.
          </p>
          {apiOnline && (
            <button type="button" className="btn-ghost mt-2 text-xs flex items-center gap-1" onClick={loadList}>
              <RefreshCw className="h-3 w-3" />
              Refresh list
            </button>
          )}
        </GlassCard>

        {message && (
          <p className={`text-sm ${message.type === 'success' ? 'text-emerald-300' : 'text-red-300'}`}>
            {message.text}
            <button type="button" className="ml-2 text-violet-300 underline text-xs" onClick={() => onNavigate('Approval Center')}>
              Approvals
            </button>
          </p>
        )}

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="lg:col-span-1 max-h-[50vh] overflow-y-auto">
          <GlassCard title="Files">
            {isDemoMode ? (
              <p className="text-xs text-muted py-4">Start backend to list real files.</p>
            ) : (
              <ul className="space-y-1">
                {entries.map((f) => (
                  <li key={f.path}>
                    {f.type === 'dir' ? (
                      <span className="text-xs text-muted block py-1">📁 {f.path}/</span>
                    ) : (
                      <button
                        type="button"
                        onClick={() => f.selectable && handleRead(f.path)}
                        disabled={!f.selectable}
                        className={`w-full text-left rounded px-2 py-1.5 text-xs font-mono ${
                          f.selectable
                            ? selectedPath === f.path
                              ? 'bg-violet-500/20 text-violet-100'
                              : 'hover:bg-white/5 text-slate-300'
                            : 'text-slate-600 cursor-not-allowed'
                        }`}
                      >
                        <FileText className="inline h-3 w-3 mr-1 opacity-60" />
                        {f.path}
                        {!f.selectable && (
                          <AlertTriangle className="inline h-3 w-3 ml-1 text-amber-500" title="Blocked" />
                        )}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </GlassCard>
          </div>

          <div className="lg:col-span-2 space-y-4">
            <GlassCard title={selectedPath || 'Select a file'}>
              {readError && <p className="text-sm text-red-300 mb-2">{readError}</p>}
              <textarea
                className="input-field font-mono text-xs min-h-[240px] resize-y w-full"
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="Select a file to read…"
                readOnly={!apiOnline || !selectedPath}
              />
              {apiOnline && selectedPath && (
                <button
                  type="button"
                  className="btn-primary mt-3 text-xs flex items-center gap-1"
                  onClick={handleEditApproval}
                  disabled={busy}
                >
                  {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Pencil className="h-3 w-3" />}
                  Request edit approval
                </button>
              )}
            </GlassCard>

            {apiOnline && (
              <GlassCard title="Create new file (approval)">
                <input
                  className="input-field font-mono text-xs mb-2"
                  value={newPath}
                  onChange={(e) => setNewPath(e.target.value)}
                  placeholder="relative/path.md"
                />
                <textarea
                  className="input-field font-mono text-xs min-h-[100px] resize-y w-full"
                  value={newContent}
                  onChange={(e) => setNewContent(e.target.value)}
                />
                <button
                  type="button"
                  className="btn-primary mt-2 text-xs flex items-center gap-1"
                  onClick={handleCreateApproval}
                  disabled={busy}
                >
                  {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Plus className="h-3 w-3" />}
                  Request create approval
                </button>
                <p className="mt-2 text-[10px] text-muted flex items-center gap-1">
                  <Shield className="h-3 w-3" />
                  No direct write from this page
                </p>
              </GlassCard>
            )}
          </div>
        </div>
      </div>
    </PageLoadState>
  );
}
