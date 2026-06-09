import { useState } from 'react';
import { RefreshCw } from 'lucide-react';
import ApprovalCard from '../components/ApprovalCard';
import PageLoadState from '../components/PageLoadState';
import GlassCard from '../components/GlassCard';

export default function ApprovalCenter({
  approvals,
  onApprove,
  onReject,
  apiOnline,
  isDemoMode,
  onRefresh,
  checking,
}) {
  const [actionResults, setActionResults] = useState({});
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState(null);

  const pending = approvals.filter((a) => a.status === 'pending');
  const done = approvals.filter((a) => a.status !== 'pending');

  const handleApprove = async (id) => {
    setBusyId(id);
    setActionError(null);
    const res = await onApprove(id);
    setBusyId(null);
    if (res?.ok) {
      const linked = [];
      if (res.data?.patch_draft_id) linked.push(`Patch draft #${res.data.patch_draft_id}`);
      if (res.data?.approval_id) linked.push(`Approval #${res.data.approval_id}`);
      if (res.data?.plan_id) linked.push(`Plan #${res.data.plan_id}`);
      if (res.data?.draft_ids?.length) linked.push(`Drafts: ${res.data.draft_ids.join(', ')}`);
      setActionResults((r) => ({
        ...r,
        [id]: {
          type: 'success',
          message: [res.message || 'Approved and executed.', ...linked].filter(Boolean).join(' · '),
        },
      }));
    } else {
      setActionError(res?.message || res?.error || 'Approve failed');
    }
  };

  const handleReject = async (id) => {
    setBusyId(id);
    setActionError(null);
    const res = await onReject(id);
    setBusyId(null);
    if (res?.ok) {
      setActionResults((r) => ({
        ...r,
        [id]: { type: 'neutral', message: res.message || 'Rejected.' },
      }));
    } else {
      setActionError(res?.message || res?.error || 'Reject failed');
    }
  };

  return (
    <PageLoadState isDemoMode={isDemoMode} loading={checking && apiOnline}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-slate-400">
            Every write, launch, and patch apply is gated here. Approve runs the same logic as Streamlit.
          </p>
          {apiOnline && onRefresh && (
            <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={onRefresh}>
              <RefreshCw className="h-3 w-3" />
              Refresh
            </button>
          )}
        </div>

        {actionError && (
          <GlassCard>
            <p className="text-sm text-red-300">{actionError}</p>
          </GlassCard>
        )}

        {pending.length > 0 ? (
          <section>
            <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-amber-400">
              Pending ({pending.length})
            </h2>
            <div className="space-y-4">
              {pending.map((a, i) => (
                <ApprovalCard
                  key={a.id}
                  approval={a}
                  onApprove={handleApprove}
                  onReject={handleReject}
                  index={i}
                  busy={busyId === a.id}
                  actionResult={actionResults[a.id]}
                />
              ))}
            </div>
          </section>
        ) : (
          <GlassCard>
            <p className="py-8 text-center text-sm text-muted">No pending approvals — you&apos;re clear.</p>
          </GlassCard>
        )}

        {done.length > 0 && (
          <section>
            <h2 className="mb-3 text-xs font-semibold uppercase tracking-wider text-muted">
              Recently updated (session)
            </h2>
            <div className="space-y-4 opacity-80">
              {done.map((a, i) => (
                <ApprovalCard
                  key={a.id}
                  approval={a}
                  onApprove={handleApprove}
                  onReject={handleReject}
                  index={i}
                  actionResult={actionResults[a.id]}
                />
              ))}
            </div>
          </section>
        )}
      </div>
    </PageLoadState>
  );
}
