import { useState, useMemo, useEffect } from 'react';
import AppShell from './components/AppShell';
import FirstRunOnboarding from './components/FirstRunOnboarding';
import Dashboard from './pages/Dashboard';
import AgentChat from './pages/AgentChat';
import CodingMissionControl from './pages/CodingMissionControl';
import ApprovalCenter from './pages/ApprovalCenter';
import PatchReview from './pages/PatchReview';
import Workspaces from './pages/Workspaces';
import Terminal from './pages/Terminal';
import Files from './pages/Files';
import Rollback from './pages/Rollback';
import PatchPlans from './pages/PatchPlans';
import Settings from './pages/Settings';
import { useBackend } from './hooks/useBackend';
import { useLocalSettings } from './hooks/useLocalSettings';
import { useApiStatus } from './hooks/useApiStatus';

export default function App() {
  const settings = useLocalSettings();
  const backend = useBackend(settings.demoWorkspaces);
  const {
    apiOnline,
    isDemoMode,
    checking,
    workspaces: workspaceList,
    approvals,
    activeWorkspaceId,
    setActiveWorkspaceId,
    refresh,
    approve,
    reject,
    createWorkspace,
    deleteWorkspace,
  } = backend;

  const [currentPage, setCurrentPage] = useState('Dashboard');
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState('');
  const [thinking, setThinking] = useState(false);
  const [offlineDismissed, setOfflineDismissed] = useState(false);
  const [dataVersion, setDataVersion] = useState(0);

  const apiStatus = useApiStatus({ apiOnline, checking, isDemoMode });

  const bumpData = async () => {
    await refresh();
    setDataVersion((v) => v + 1);
  };

  useEffect(() => {
    if (apiOnline) setOfflineDismissed(false);
  }, [apiOnline]);

  const workspace = workspaceList.find((w) => w.id === activeWorkspaceId);
  const defaultMission = settings.defaultMission || workspace?.priority;

  const pendingCount = useMemo(
    () => approvals.filter((a) => a.status === 'pending').length,
    [approvals]
  );

  const pageProps = {
    workspace,
    apiOnline,
    isDemoMode,
    onNavigate: setCurrentPage,
    defaultMission,
    pendingCount,
    onRefresh: refresh,
    onDataChange: bumpData,
    dataVersion,
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'Dashboard':
        return (
          <Dashboard
            onNavigate={setCurrentPage}
            pendingCount={pendingCount}
            workspace={workspace}
            defaultMission={defaultMission}
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
            dataVersion={dataVersion}
          />
        );
      case 'Agent Chat':
        return (
          <AgentChat
            approvals={approvals}
            onApprove={approve}
            onReject={reject}
            workspace={workspace}
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
            defaultMission={defaultMission}
            onNavigate={setCurrentPage}
            onThinking={setThinking}
          />
        );
      case 'Coding Mission Control':
        return <CodingMissionControl {...pageProps} />;
      case 'Approval Center':
        return (
          <ApprovalCenter
            approvals={approvals}
            onApprove={async (id) => {
              const res = await approve(id);
              await bumpData();
              return res;
            }}
            onReject={async (id) => {
              const res = await reject(id);
              await bumpData();
              return res;
            }}
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
            onRefresh={bumpData}
            checking={checking}
          />
        );
      case 'Patch Review':
        return (
          <PatchReview
            {...pageProps}
            initialDraftId={null}
          />
        );
      case 'Workspaces':
        return (
          <Workspaces
            workspaces={workspaceList}
            activeWorkspaceId={activeWorkspaceId}
            onSelect={setActiveWorkspaceId}
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
            onRefresh={refresh}
            onCreateWorkspace={createWorkspace}
            onDeleteWorkspace={deleteWorkspace}
          />
        );
      case 'Terminal':
        return <Terminal {...pageProps} />;
      case 'Files':
        return <Files {...pageProps} />;
      case 'Rollback':
        return <Rollback {...pageProps} />;
      case 'Patch Plans':
        return <PatchPlans {...pageProps} />;
      case 'Settings':
        return (
          <Settings
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
            onResetOnboarding={settings.resetOnboarding}
            onClearDemo={settings.clearDemoData}
            themePref={settings.themePref}
            onThemeChange={settings.setThemePref}
          />
        );
      default:
        return (
          <Dashboard
            onNavigate={setCurrentPage}
            pendingCount={pendingCount}
            workspace={workspace}
            defaultMission={defaultMission}
            apiOnline={apiOnline}
            isDemoMode={isDemoMode}
          />
        );
    }
  };

  return (
    <>
      {!settings.onboardingComplete && (
        <FirstRunOnboarding
          apiOnline={apiOnline}
          onComplete={(data) => {
            settings.completeOnboarding(data);
            if (data.demoWorkspaces) {
              settings.setDemoWorkspaces(data.demoWorkspaces);
            }
            refresh();
          }}
          onNavigate={setCurrentPage}
        />
      )}

      <AppShell
        pageName={currentPage}
        workspace={workspace}
        workspaces={workspaceList}
        activeWorkspaceId={activeWorkspaceId}
        onWorkspaceChange={setActiveWorkspaceId}
        currentPage={currentPage}
        onNavigate={setCurrentPage}
        paletteOpen={paletteOpen}
        onPaletteOpen={() => setPaletteOpen(true)}
        onPaletteClose={() => {
          setPaletteOpen(false);
          setPaletteQuery('');
        }}
        paletteQuery={paletteQuery}
        onPaletteQueryChange={setPaletteQuery}
        pendingCount={pendingCount}
        thinking={thinking}
        apiOnline={apiOnline}
        isDemoMode={isDemoMode}
        checkingBackend={checking}
        onBackendRetry={refresh}
        footerStatus={apiStatus.footer}
        statusPill={{ variant: apiStatus.pillVariant, label: apiStatus.label }}
        defaultMission={defaultMission}
        offlineBannerDismissed={offlineDismissed || apiOnline}
        onDismissOfflineBanner={() => setOfflineDismissed(true)}
      >
        {renderPage()}
      </AppShell>
    </>
  );
}
