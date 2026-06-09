import { useCallback, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { RefreshCw, Trash2, Shield, Loader2 } from 'lucide-react';
import PatchCard from '../components/PatchCard';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import {
  listPatchDrafts,
  getPatchDraft,
  submitPatchDraft,
  deletePatchDraft,
} from '../api/endpoints';
import { mapPatchDraft } from '../api/mappers';
import { patchDrafts as demoDrafts } from '../data/mockData';

const STATUS_FLOW = ['draft', 'submitted', 'approved', 'applied', 'rolled_back'];
const FLOW_LABELS = ['Draft', 'Submitted', 'Approved', 'Applied', 'Rollback'];

function statusIndex(status) {
  const i = STATUS_FLOW.indexOf(status);
  return i >= 0 ? i : 0;
}

export default function PatchReview({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
  onDataChange,
  dataVersion = 0,
  initialDraftId = null,
}) {
  const [drafts, setDrafts] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setDrafts(demoDrafts);
      setSelected(demoDrafts[0] || null);
      setLoading(false);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    const res = await listPatchDrafts({
      workspaceId: workspace?.id,
    });
    if (!res.ok) {
      setError(res.error);
      setDrafts([]);
      setLoading(false);
      return;
    }
    const mapped = (res.data || []).map(mapPatchDraft);
    setDrafts(mapped);
    if (initialDraftId) {
      const hit = mapped.find((d) => d.id === initialDraftId);
      if (hit) setSelected(hit);
      else if (mapped.length) setSelected(mapped[0]);
    } else if (!selected && mapped.length) {
      setSelected(mapped[0]);
    } else if (selected) {
      const still = mapped.find((d) => d.id === selected.id);
      setSelected(still || mapped[0] || null);
    }
    setLoading(false);
  }, [apiOnline, workspace?.id, initialDraftId]);

  useEffect(() => {
    load();
  }, [load, dataVersion]);

  const openDraft = async (draft) => {
    if (!apiOnline) {
      setSelected(draft);
      return;
    }
    const res = await getPatchDraft(draft.id);
    if (res.ok) setSelected(mapPatchDraft(res.data));
    else setSelected(draft);
  };

  const handleSubmit = async () => {
    if (!selected || !apiOnline) return;
    setBusy(true);
    setMessage(null);
    const res = await submitPatchDraft(selected.id);
    setBusy(false);
    if (res.ok) {
      setMessage({
        type: 'success',
        text: `${res.data?.message || 'Submitted.'} Approval #${res.data?.approval_id}`,
      });
      await load();
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  const handleDelete = async () => {
    if (!selected || !apiOnline || selected.status !== 'draft') return;
    if (!window.confirm(`Delete draft for ${selected.targetFile}?`)) return;
    setBusy(true);
    const res = await deletePatchDraft(selected.id);
    setBusy(false);
    if (res.ok) {
      setMessage({ type: 'success', text: res.data?.message || 'Deleted.' });
      setSelected(null);
      await load();
      await onDataChange?.();
    } else {
      setMessage({ type: 'error', text: res.error });
    }
  };

  const si = selected ? statusIndex(selected.status) : 0;

  return (
    <PageLoadState loading={loading && apiOnline} error={error} onRetry={load} isDemoMode={isDemoMode}>
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-slate-400">Dry-run diffs — submit creates an approval; apply only after approve.</p>
          {apiOnline && (
            <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={load}>
              <RefreshCw className="h-3 w-3" />
              Refresh
            </button>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          {STATUS_FLOW.map((s, i) => (
            <span
              key={s}
              className={`rounded-full border px-3 py-1 text-[10px] font-semibold capitalize ${
                i <= si ? 'border-violet-500/40 bg-violet-500/15 text-violet-200' : 'border-edge text-slate-500'
              }`}
            >
              {FLOW_LABELS[i] || s}
            </span>
          ))}
        </div>

        {message && (
          <p className={`text-sm ${message.type === 'success' ? 'text-emerald-300' : 'text-red-300'}`}>
            {message.text}
          </p>
        )}

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="space-y-2 lg:col-span-1 max-h-[70vh] overflow-y-auto">
            <p className="text-xs font-semibold text-muted">Patch queue ({drafts.length})</p>
            {drafts.length === 0 ? (
              <p className="text-xs text-muted py-4">No patch drafts yet.</p>
            ) : (
              drafts.map((d, i) => (
                <PatchCard
                  key={d.id}
                  draft={d}
                  index={i}
                  onSelect={() => openDraft(d)}
                />
              ))
            )}
          </div>

          <div className="lg:col-span-2">
            {selected ? (
              <motion.div
                key={selected.id}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="glass overflow-hidden"
              >
                <div className="border-b border-edge bg-white/5 px-4 py-2 font-mono text-sm">
                  {selected.targetFile}
                </div>
                {selected.diffText && (
                  <div className="border-b border-edge p-3 max-h-40 overflow-auto">
                    <p className="text-[10px] uppercase text-muted mb-1">Unified diff</p>
                    <pre className="font-mono text-[10px] text-slate-300 whitespace-pre-wrap">{selected.diffText}</pre>
                  </div>
                )}
                <div className="grid md:grid-cols-2">
                  <div className="border-r border-edge p-3">
                    <p className="mb-2 text-[10px] uppercase text-red-400/80">Before</p>
                    <pre className="max-h-64 overflow-auto font-mono text-[11px] leading-relaxed text-slate-400">
                      {selected.oldPreview || '(empty)'}
                    </pre>
                  </div>
                  <div className="p-3">
                    <p className="mb-2 text-[10px] uppercase text-emerald-400/80">After</p>
                    <pre className="max-h-64 overflow-auto font-mono text-[11px] leading-relaxed text-slate-200">
                      {selected.newPreview}
                    </pre>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 border-t border-edge p-4">
                  {selected.status === 'draft' && apiOnline && (
                    <>
                      <button
                        type="button"
                        className="btn-primary text-xs flex items-center gap-1"
                        onClick={handleSubmit}
                        disabled={busy}
                      >
                        {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <Shield className="h-3 w-3" />}
                        Submit for approval
                      </button>
                      <button type="button" className="btn-danger text-xs flex items-center gap-1" onClick={handleDelete} disabled={busy}>
                        <Trash2 className="h-3 w-3" />
                        Delete draft
                      </button>
                    </>
                  )}
                  {selected.approvalId && (
                    <button type="button" className="btn-ghost text-xs" onClick={() => onNavigate('Approval Center')}>
                      Open approval #{selected.approvalId}
                    </button>
                  )}
                </div>
              </motion.div>
            ) : (
              <GlassCard>
                <p className="py-8 text-center text-sm text-muted">Select a draft from the queue.</p>
              </GlassCard>
            )}
          </div>
        </div>
      </div>
    </PageLoadState>
  );
}
