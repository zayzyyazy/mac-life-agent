import { useEffect } from 'react';
import MissionHeader from './MissionHeader';
import TopBar from './TopBar';
import Sidebar from './Sidebar';
import AgentDock from './AgentDock';
import CommandPalette from './CommandPalette';
import OfflineBanner from './OfflineBanner';

export default function AppShell({
  children,
  pageName,
  workspace,
  workspaces,
  activeWorkspaceId,
  onWorkspaceChange,
  currentPage,
  onNavigate,
  paletteOpen,
  onPaletteOpen,
  onPaletteClose,
  paletteQuery,
  onPaletteQueryChange,
  pendingCount,
  thinking,
  apiOnline = false,
  isDemoMode = true,
  checkingBackend = false,
  onBackendRetry,
  footerStatus,
  statusPill,
  defaultMission,
  offlineBannerDismissed,
  onDismissOfflineBanner,
}) {
  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        onPaletteOpen();
      }
      if (e.key === 'Escape' && paletteOpen) {
        onPaletteClose();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [paletteOpen, onPaletteOpen, onPaletteClose]);

  return (
    <div className="flex h-screen min-h-0 gap-2 p-2 sm:gap-3 sm:p-3">
      <div className="hidden w-[200px] shrink-0 sm:block lg:w-[220px]">
        <Sidebar
          workspaces={workspaces}
          activeWorkspaceId={activeWorkspaceId}
          onWorkspaceChange={onWorkspaceChange}
          currentPage={currentPage}
          onNavigate={onNavigate}
          footerStatus={footerStatus}
        />
      </div>

      <main className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <MissionHeader pageName={pageName} workspace={workspace} thinking={thinking} />
        <TopBar
          onOpenPalette={onPaletteOpen}
          pendingCount={pendingCount}
          onNavigate={onNavigate}
          apiOnline={apiOnline}
          checkingBackend={checkingBackend}
          onBackendRetry={onBackendRetry}
        />
        <OfflineBanner
          apiOnline={apiOnline}
          checking={checkingBackend}
          onRetry={onBackendRetry}
          dismissed={offlineBannerDismissed}
          onDismiss={onDismissOfflineBanner}
        />
        <div className="min-h-0 flex-1 overflow-y-auto overflow-x-hidden pr-0.5 pb-2">
          {children}
        </div>
      </main>

      <div className="hidden w-[240px] shrink-0 md:block lg:w-[260px]">
        <AgentDock
          pendingCount={pendingCount}
          workspace={workspace}
          defaultMission={defaultMission}
          currentPage={currentPage}
          apiOnline={apiOnline}
          onNavigate={onNavigate}
        />
      </div>

      <CommandPalette
        open={paletteOpen}
        onClose={onPaletteClose}
        onNavigate={onNavigate}
        query={paletteQuery}
        onQueryChange={onPaletteQueryChange}
      />
    </div>
  );
}
