import { useCallback, useEffect, useState } from 'react';
import { History, Shield, RefreshCw, Loader2, FileCode } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import {
  listRollbackSnapshots,
  getRollbackSnapshot,
  requestRollback,
} from '../api/endpoints';
import { mapRollbackSnapshot } from '../api/mappers';

export default function Rollback({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
  onDataChange,
  dataVersion = 0,
}) {
  const [snapshots, setSnapshots] = useState([]);
  const [selected, setSelected] = useState(null);
  const [preview, setPreview] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setSnapshots([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    const res = await listRollbackSnapshots(workspace?.id);
    if (res.ok) {
      setSnapshots((res.data || []).map(mapRollbackSnapshot));
    } else {
      setError(res.error);
      setSnapshots([]);
    }
    setLoading(false);
  }, [apiOnline, workspace?.id]);

  useEffect(() => {
    load();
  }, [load, dataVersion]);

  const openSnapshot = async (snap) => {
    setSelected(snap);
    if (!apiOnline) return;
    const res = await getRollbackSnapshot(snap.id);
    if (res.ok) {
      setPreview(res.data?.preview || '');
      setSelected(mapRollbackSnapshot(res.data));
    }
  };

  const handleRequestRollback = async (snapId) => {
    if (!apiOnline) return;
    setBusy(true);
    setMessage(null);
    const res = await requestRollback(snapId, workspace?.id);
    setBusy(false);
    if (res.ok) {
      setMessage({ type: 'success', text: res.data?.message });
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  return (
    <PageLoadState
      loading={loading && apiOnline}
      error={error}
      onRetry={load}
      isDemoMode={isDemoMode}
      emptyMessage={apiOnline ? 'No snapshots yet — created before patch apply.' : undefined}
      isEmpty={apiOnline && !loading && snapshots.length === 0}
    >
      <div className="space-y-4">
        <GlassCard title="Rollback & snapshots" glow>
          <p className="text-sm text-slate-300">
            Restore files from snapshots taken before patches. Rollback creates an approval — it does not
            restore until you approve.
          </p>
          {apiOnline && (
            <button type="button" className="btn-ghost mt-2 text-xs flex items-center gap-1" onClick={load}>
              <RefreshCw className="h-3 w-3" />
              Refresh
            </button>
          )}
        </GlassCard>

        {message && (
          <p className={`text-sm ${message.type === 'success' ? 'text-emerald-300' : 'text-red-300'}`}>
            {message.text}
            <button type="button" className="ml-2 text-violet-300 underline text-xs" onClick={() => onNavigate('Approval Center')}>
              Approval Center
            </button>
          </p>
        )}

        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-3 max-h-[60vh] overflow-y-auto">
            {snapshots.map((s) => (
              <button
                key={s.id}
                type="button"
                onClick={() => openSnapshot(s)}
                className={`glass w-full p-4 text-left hover:border-violet-500/30 ${
                  selected?.id === s.id ? 'ring-1 ring-violet-500/40' : ''
                }`}
              >
                <div className="flex items-start gap-2">
                  <History className="h-5 w-5 text-violet-400 shrink-0" />
                  <div className="min-w-0">
                    <p className="font-semibold text-slate-100 truncate">{s.fileName}</p>
                    <p className="font-mono text-[10px] text-muted truncate">{s.filePath}</p>
                    <p className="mt-1 text-[10px] text-violet-300/80">
                      #{s.id} · {s.label} · {s.createdAt?.slice(0, 19) || ''}
                    </p>
                  </div>
                </div>
              </button>
            ))}
          </div>

          <div>
            {selected ? (
              <GlassCard title={`Snapshot #${selected.id}`}>
                <p className="font-mono text-xs text-cyan-200/90 break-all">{selected.filePath}</p>
                {selected.patchDraftId && (
                  <button
                    type="button"
                    className="btn-ghost mt-2 text-xs flex items-center gap-1"
                    onClick={() => onNavigate('Patch Review')}
                  >
                    <FileCode className="h-3 w-3" />
                    Related draft #{selected.patchDraftId}
                  </button>
                )}
                <pre className="mt-3 max-h-80 overflow-auto rounded-lg bg-black/40 p-3 font-mono text-[10px] text-slate-300 whitespace-pre-wrap">
                  {preview || '(loading preview…)'}
                </pre>
                <button
                  type="button"
                  className="btn-primary mt-4 text-xs flex items-center gap-1"
                  onClick={() => handleRequestRollback(selected.id)}
                  disabled={busy}
                >
                  {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Shield className="h-3 w-3" />}
                  Request rollback approval
                </button>
              </GlassCard>
            ) : (
              <GlassCard>
                <p className="py-12 text-center text-sm text-muted">Select a snapshot to preview.</p>
              </GlassCard>
            )}
          </div>
        </div>
      </div>
    </PageLoadState>
  );
}
