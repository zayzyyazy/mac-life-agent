import { useCallback, useEffect, useState } from 'react';
import { GitBranch, Split, FileCheck, RefreshCw, Loader2, ExternalLink } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import { apiGet } from '../api/client';
import { splitPatchPlan } from '../api/endpoints';
import { mapPatchPlan } from '../api/mappers';
import { patchPlansList as demoPlans } from '../data/mockData';

const LIFECYCLE = ['Plan', 'Split into drafts', 'Review diffs', 'Approve', 'Apply', 'Rollback'];

export default function PatchPlans({
  workspace,
  apiOnline,
  isDemoMode,
  onNavigate,
  onDataChange,
  dataVersion = 0,
}) {
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [splitBusy, setSplitBusy] = useState(null);
  const [splitResult, setSplitResult] = useState(null);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setPlans(demoPlans);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    const q = workspace?.id ? `?workspace_id=${workspace.id}` : '';
    const res = await apiGet(`/patch-plans${q}`);
    if (res.ok && Array.isArray(res.data)) {
      setPlans(res.data.map(mapPatchPlan));
    } else {
      setError(res.error);
      setPlans([]);
    }
    setLoading(false);
  }, [apiOnline, workspace?.id]);

  useEffect(() => {
    load();
  }, [load, dataVersion]);

  const handleSplit = async (planId) => {
    if (!apiOnline) return;
    setSplitBusy(planId);
    setSplitResult(null);
    const res = await splitPatchPlan(planId);
    setSplitBusy(null);
    if (res.ok) {
      setSplitResult({
        planId,
        message: res.data?.message,
        draftIds: res.data?.draft_ids || [],
      });
      await load();
      await onDataChange?.();
    } else {
      setSplitResult({ planId, error: res.error });
    }
  };

  return (
    <PageLoadState loading={loading && apiOnline} error={error} onRetry={load} isDemoMode={isDemoMode}>
      <div className="space-y-4">
        <div className="flex justify-end">
          {apiOnline && (
            <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={load}>
              <RefreshCw className="h-3 w-3" />
              Refresh
            </button>
          )}
        </div>

        <GlassCard title="Patch plan lifecycle" glow>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {LIFECYCLE.map((step, i) => (
              <span key={step} className="flex items-center gap-1">
                <span className="rounded-full bg-violet-500/20 px-2 py-1 text-violet-200">{step}</span>
                {i < LIFECYCLE.length - 1 && <span className="text-muted">→</span>}
              </span>
            ))}
          </div>
          <p className="mt-3 text-sm text-muted">Split creates per-file drafts — each file needs its own approval to apply.</p>
        </GlassCard>

        {splitResult && (
          <GlassCard title="Split result">
            {splitResult.error ? (
              <p className="text-sm text-red-300">{splitResult.error}</p>
            ) : (
              <>
                <p className="text-sm text-emerald-300">{splitResult.message}</p>
                {splitResult.draftIds?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {splitResult.draftIds.map((id) => (
                      <button
                        key={id}
                        type="button"
                        className="btn-ghost text-xs flex items-center gap-1"
                        onClick={() => onNavigate('Patch Review')}
                      >
                        <ExternalLink className="h-3 w-3" />
                        Draft #{id}
                      </button>
                    ))}
                  </div>
                )}
              </>
            )}
          </GlassCard>
        )}

        <div className="space-y-3">
          {plans.length > 0 ? (
            plans.map((plan) => (
              <div key={plan.id} className="glass p-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="font-semibold text-slate-100">
                      Plan #{plan.id}: {plan.title}
                    </p>
                    <p className="mt-1 text-xs text-muted">{plan.summary}</p>
                  </div>
                  <span className="rounded-full bg-violet-500/20 px-2 py-0.5 text-[10px] text-violet-200">
                    {plan.status}
                  </span>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {apiOnline && (
                    <button
                      type="button"
                      className="btn-primary flex items-center gap-1 text-xs"
                      onClick={() => handleSplit(plan.id)}
                      disabled={splitBusy === plan.id}
                    >
                      {splitBusy === plan.id ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <Split className="h-3 w-3" />
                      )}
                      Split into drafts
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn-ghost flex items-center gap-1 text-xs"
                    onClick={() => onNavigate('Patch Review')}
                  >
                    <FileCheck className="h-3 w-3" />
                    Patch Review
                  </button>
                </div>
              </div>
            ))
          ) : (
            <GlassCard>
              <p className="py-6 text-center text-sm text-muted">
                {apiOnline ? 'No patch plans for this workspace.' : 'Connect backend for live plans.'}
              </p>
            </GlassCard>
          )}
        </div>

        <button type="button" className="btn-ghost text-xs" onClick={() => onNavigate('Patch Review')}>
          <GitBranch className="mr-1 inline h-3 w-3" />
          Open Patch Review
        </button>
      </div>
    </PageLoadState>
  );
}
