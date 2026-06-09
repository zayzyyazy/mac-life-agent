import { RefreshCw } from 'lucide-react';
import StatusPill from './StatusPill';

export default function BackendHealth({
  apiOnline,
  checking,
  onRetry,
}) {
  if (checking) {
    return (
      <div className="flex items-center gap-2">
        <StatusPill variant="checking" label="Connecting…" />
      </div>
    );
  }

  if (apiOnline) {
    return (
      <StatusPill variant="connected" label="Backend connected" dot />
    );
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <StatusPill variant="offline" label="Backend offline" dot />
      {onRetry && (
        <button
          type="button"
          className="btn-ghost flex items-center gap-1 px-2 py-0.5 text-[10px]"
          onClick={onRetry}
        >
          <RefreshCw className="h-3 w-3" />
          Retry
        </button>
      )}
    </div>
  );
}
