import { RefreshCw, Loader2, AlertCircle } from 'lucide-react';
import GlassCard from './GlassCard';
import DemoDataBanner from './DemoDataBanner';

export default function PageLoadState({
  loading,
  error,
  onRetry,
  isDemoMode,
  children,
  emptyMessage,
  isEmpty,
}) {
  if (loading) {
    return (
      <GlassCard>
        <div className="flex items-center justify-center gap-3 py-12 text-muted">
          <Loader2 className="h-6 w-6 animate-spin text-violet-400" />
          <span className="text-sm">Loading from backend…</span>
        </div>
      </GlassCard>
    );
  }

  if (error) {
    return (
      <GlassCard title="Could not load data" glow>
        <div className="flex items-start gap-3">
          <AlertCircle className="h-5 w-5 shrink-0 text-red-400" />
          <div>
            <p className="text-sm text-slate-300">{error}</p>
            {onRetry && (
              <button type="button" className="btn-primary mt-4 flex items-center gap-2 text-xs" onClick={onRetry}>
                <RefreshCw className="h-3 w-3" />
                Retry
              </button>
            )}
          </div>
        </div>
      </GlassCard>
    );
  }

  if (isEmpty && emptyMessage) {
    return (
      <>
        {isDemoMode && <DemoDataBanner />}
        <GlassCard>
          <p className="py-8 text-center text-sm text-muted">{emptyMessage}</p>
        </GlassCard>
      </>
    );
  }

  return (
    <>
      {isDemoMode && <DemoDataBanner />}
      {children}
    </>
  );
}
