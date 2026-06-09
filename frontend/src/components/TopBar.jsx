import { Search, MessageSquare, Shield, Command } from 'lucide-react';
import BackendHealth from './BackendHealth';

export default function TopBar({
  onOpenPalette,
  pendingCount,
  onNavigate,
  apiOnline,
  checkingBackend,
  onBackendRetry,
}) {
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2">
      <button type="button" className="btn-ghost flex items-center gap-2 text-xs" onClick={onOpenPalette}>
        <Command className="h-4 w-4" />
        <span className="hidden sm:inline">⌘K</span>
      </button>
      <BackendHealth apiOnline={apiOnline} checking={checkingBackend} onRetry={onBackendRetry} />
      <div className="relative min-w-[140px] flex-1 max-w-md">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
        <input
          type="text"
          placeholder="Search missions, files…"
          className="input-field pl-10 text-sm"
        />
      </div>
      <button
        type="button"
        className="btn-ghost flex items-center gap-2 text-xs"
        onClick={() => onNavigate?.('Agent Chat')}
      >
        <MessageSquare className="h-4 w-4" />
        Chat
      </button>
      <button
        type="button"
        className="btn-ghost relative flex items-center gap-2 text-xs"
        onClick={() => onNavigate?.('Approval Center')}
      >
        <Shield className="h-4 w-4" />
        Approvals
        {pendingCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-violet-500 text-[10px] font-bold">
            {pendingCount}
          </span>
        )}
      </button>
    </div>
  );
}
