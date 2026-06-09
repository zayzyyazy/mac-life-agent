import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Check, Plus, Trash2, RefreshCw, AlertTriangle } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import { WORKSPACE_MODES } from '../data/mockData';
import { MODE_THEMES } from '../data/mockData';

export default function Workspaces({
  workspaces = [],
  activeWorkspaceId,
  onSelect,
  apiOnline,
  isDemoMode,
  onRefresh,
  onCreateWorkspace,
  onDeleteWorkspace,
}) {
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState('');
  const [mode, setMode] = useState('Building');
  const [folder, setFolder] = useState('~/Projects/my-workspace');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('');
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState(null);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleteStep, setDeleteStep] = useState(0);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    setCreateError(null);
    const res = await onCreateWorkspace?.({
      name: name.trim(),
      mode,
      folder_path: folder,
      description,
      current_priority: priority,
    });
    setCreating(false);
    if (res?.ok) {
      setShowCreate(false);
      setName('');
      setDescription('');
      setPriority('');
    } else {
      setCreateError(res?.error || 'Could not create workspace');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    if (deleteStep < 1) {
      setDeleteStep(1);
      return;
    }
    setDeleting(true);
    setDeleteError(null);
    const res = await onDeleteWorkspace?.(deleteTarget.id);
    setDeleting(false);
    if (res?.ok) {
      setDeleteTarget(null);
      setDeleteStep(0);
    } else {
      setDeleteError(res?.error || 'Delete failed');
    }
  };

  return (
    <PageLoadState isDemoMode={isDemoMode}>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-slate-400">
            Colorful workspace modes tune the AI OS accent.
          </p>
          <div className="flex gap-2">
            {apiOnline && (
              <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={onRefresh}>
                <RefreshCw className="h-3 w-3" />
                Refresh
              </button>
            )}
            <button
              type="button"
              className="btn-primary flex items-center gap-1 text-xs"
              onClick={() => setShowCreate((v) => !v)}
              disabled={!apiOnline}
              title={!apiOnline ? 'Start backend to create workspaces' : ''}
            >
              <Plus className="h-3 w-3" />
              New workspace
            </button>
          </div>
        </div>

        <AnimatePresence>
          {showCreate && (
            <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0 }}>
              <GlassCard title="Create workspace" glow>
                <form onSubmit={handleCreate} className="space-y-3">
                  <input
                    className="input-field"
                    placeholder="Workspace name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                  />
                  <select className="input-field" value={mode} onChange={(e) => setMode(e.target.value)}>
                    {WORKSPACE_MODES.map((m) => (
                      <option key={m} value={m}>
                        {m}
                      </option>
                    ))}
                  </select>
                  <input
                    className="input-field font-mono text-xs"
                    placeholder="Folder path"
                    value={folder}
                    onChange={(e) => setFolder(e.target.value)}
                  />
                  <textarea
                    className="input-field resize-none text-sm"
                    rows={2}
                    placeholder="Description"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                  />
                  <input
                    className="input-field text-sm"
                    placeholder="Current priority / mission"
                    value={priority}
                    onChange={(e) => setPriority(e.target.value)}
                  />
                  {createError && <p className="text-xs text-red-300">{createError}</p>}
                  <div className="flex gap-2">
                    <button type="submit" className="btn-primary text-xs" disabled={creating}>
                      {creating ? 'Creating…' : 'Create'}
                    </button>
                    <button type="button" className="btn-ghost text-xs" onClick={() => setShowCreate(false)}>
                      Cancel
                    </button>
                  </div>
                </form>
              </GlassCard>
            </motion.div>
          )}
        </AnimatePresence>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {workspaces.map((w, i) => {
            const theme = MODE_THEMES[w.mode] || MODE_THEMES.Building;
            const active = w.id === activeWorkspaceId;
            return (
              <motion.div
                key={w.id}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06 }}
                className={`relative overflow-hidden rounded-2xl border p-5 text-left transition-shadow ${
                  active
                    ? 'border-violet-500/50 shadow-glow'
                    : 'border-edge bg-surface hover:border-white/15'
                }`}
              >
                <div className={`absolute inset-0 opacity-20 bg-gradient-to-br ${theme.gradient}`} />
                <div className="relative">
                  <div className="flex items-start justify-between gap-2">
                    <button type="button" className="flex-1 text-left" onClick={() => onSelect(w.id)}>
                      {active && (
                        <span className="mb-2 inline-flex h-6 w-6 items-center justify-center rounded-full bg-violet-500">
                          <Check className="h-3 w-3 text-white" />
                        </span>
                      )}
                      <span
                        className={`inline-block rounded-full bg-gradient-to-r px-2 py-0.5 text-[10px] font-bold text-white ${theme.gradient}`}
                      >
                        {w.mode}
                      </span>
                      <h3 className="mt-2 text-lg font-bold text-slate-100">{w.name}</h3>
                      <p className="mt-2 text-xs text-slate-400 line-clamp-2">{w.description}</p>
                      <p className="mt-3 font-mono text-[10px] text-muted truncate">{w.folder}</p>
                      <p className="mt-2 text-xs text-violet-300/80">Priority: {w.priority || '—'}</p>
                    </button>
                    {apiOnline && (
                      <button
                        type="button"
                        className="btn-ghost p-1.5 text-red-300/80 hover:text-red-300"
                        onClick={() => {
                          setDeleteTarget(w);
                          setDeleteStep(0);
                          setDeleteError(null);
                        }}
                        aria-label="Delete workspace"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>

        <AnimatePresence>
          {deleteTarget && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
            >
              <GlassCard title={deleteStep === 0 ? 'Delete workspace?' : 'Confirm delete'} glow>
                <div className="flex items-start gap-2">
                  <AlertTriangle className="h-5 w-5 text-amber-400 shrink-0" />
                  <div>
                    <p className="text-sm text-slate-200">
                      Remove <strong>{deleteTarget.name}</strong> from the agent database?
                    </p>
                    <p className="mt-2 text-xs text-emerald-300/90">
                      Files are not deleted from disk — only DB records (approvals, tasks, drafts) are removed.
                    </p>
                    {deleteStep === 1 && (
                      <p className="mt-2 text-xs text-amber-200">
                        This cannot be undone. Click Delete again to confirm.
                      </p>
                    )}
                    {deleteError && <p className="mt-2 text-xs text-red-300">{deleteError}</p>}
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="btn-danger text-xs"
                    onClick={handleDelete}
                    disabled={deleting}
                  >
                    {deleting ? 'Deleting…' : deleteStep === 0 ? 'Delete…' : 'Delete permanently'}
                  </button>
                  <button
                    type="button"
                    className="btn-ghost text-xs"
                    onClick={() => {
                      setDeleteTarget(null);
                      setDeleteStep(0);
                    }}
                  >
                    Cancel
                  </button>
                </div>
              </GlassCard>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </PageLoadState>
  );
}
