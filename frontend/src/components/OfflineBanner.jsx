import { useState } from 'react';
import { WifiOff, RefreshCw, Copy, Check } from 'lucide-react';
import { BACKEND_START_COMMAND } from '../data/modeConfig';

export default function OfflineBanner({
  apiOnline,
  checking,
  onRetry,
  dismissed,
  onDismiss,
}) {
  const [copied, setCopied] = useState(false);

  if (checking || apiOnline || dismissed) return null;

  const copyCommand = async () => {
    try {
      await navigator.clipboard.writeText(BACKEND_START_COMMAND);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* ignore */
    }
  };

  return (
    <div
      className="mb-3 rounded-xl border border-amber-500/35 bg-amber-950/40 p-4"
      role="alert"
    >
      <div className="flex items-start gap-3">
        <WifiOff className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
        <div className="min-w-0 flex-1">
          <p className="font-semibold text-amber-100">Demo data — backend offline</p>
          <p className="mt-1 text-sm text-amber-100/80">
            Start the Python agent backend to use real workspaces, approvals, settings, patches, and
            coding tasks.
          </p>
          <pre className="mt-3 overflow-x-auto rounded-lg border border-amber-500/20 bg-black/30 p-3 font-mono text-[11px] text-amber-50/90 whitespace-pre-wrap">
            {BACKEND_START_COMMAND}
          </pre>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {onRetry && (
          <button type="button" className="btn-primary text-xs" onClick={onRetry}>
            <RefreshCw className="mr-1 inline h-3 w-3" />
            Retry connection
          </button>
        )}
        <button type="button" className="btn-ghost text-xs" onClick={onDismiss}>
          Continue in demo mode
        </button>
        <button type="button" className="btn-ghost flex items-center gap-1 text-xs" onClick={copyCommand}>
          {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
          Copy backend command
        </button>
      </div>
    </div>
  );
}
