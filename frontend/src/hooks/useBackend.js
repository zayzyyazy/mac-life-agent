import { useCallback, useEffect, useState, useMemo } from 'react';
import { apiGet, apiPost, apiDelete, checkApiHealth } from '../api/client';
import { mapApproval, mapWorkspace } from '../api/mappers';
import {
  workspaces as demoWorkspaces,
  initialApprovals as demoApprovals,
} from '../data/mockData';

export function useBackend(localDemoWorkspaces = null) {
  const [apiOnline, setApiOnline] = useState(false);
  const [checking, setChecking] = useState(true);
  const [apiWorkspaces, setApiWorkspaces] = useState(null);
  const [approvals, setApprovals] = useState(demoApprovals);
  const [activeWorkspaceId, setActiveWorkspaceId] = useState(1);
  const [backendError, setBackendError] = useState(null);

  const mergedDemoWorkspaces = useMemo(() => {
    if (localDemoWorkspaces?.length) return localDemoWorkspaces;
    return demoWorkspaces;
  }, [localDemoWorkspaces]);

  const workspaces =
    apiOnline && apiWorkspaces?.length ? apiWorkspaces : mergedDemoWorkspaces;

  const refresh = useCallback(async () => {
    setChecking(true);
    setBackendError(null);
    const online = await checkApiHealth();
    setApiOnline(online);

    if (!online) {
      setApiWorkspaces(null);
      setApprovals(demoApprovals);
      const active = mergedDemoWorkspaces.find((w) => w.isActive) ?? mergedDemoWorkspaces[0];
      if (active) setActiveWorkspaceId(active.id);
      setChecking(false);
      return;
    }

    const [wsRes, approvalRes] = await Promise.all([
      apiGet('/workspaces'),
      apiGet('/approvals?status=pending'),
    ]);

    if (!wsRes.ok) {
      setBackendError(wsRes.error);
      setChecking(false);
      return;
    }

    if (Array.isArray(wsRes.data) && wsRes.data.length > 0) {
      const mapped = wsRes.data.map(mapWorkspace);
      setApiWorkspaces(mapped);
      const active = mapped.find((w) => w.isActive) ?? mapped[0];
      setActiveWorkspaceId(active.id);
    } else {
      setApiWorkspaces([]);
    }

    if (approvalRes.ok && Array.isArray(approvalRes.data)) {
      setApprovals(approvalRes.data.map(mapApproval));
    }

    setChecking(false);
  }, [mergedDemoWorkspaces]);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 30000);
    return () => clearInterval(id);
  }, [refresh]);

  useEffect(() => {
    if (!apiOnline) {
      const active = mergedDemoWorkspaces.find((w) => w.isActive) ?? mergedDemoWorkspaces[0];
      if (active) setActiveWorkspaceId(active.id);
    }
  }, [mergedDemoWorkspaces, apiOnline]);

  const createWorkspace = useCallback(
    async (payload) => {
      if (!apiOnline) return { ok: false, error: 'Backend offline', demo: true };
      const res = await apiPost('/workspaces', payload);
      if (!res.ok) return { ok: false, error: res.error };
      await refresh();
      return { ok: true, data: mapWorkspace(res.data) };
    },
    [apiOnline, refresh]
  );

  const deleteWorkspace = useCallback(
    async (workspaceId) => {
      if (!apiOnline) return { ok: false, error: 'Backend offline', demo: true };
      const res = await apiDelete(`/workspaces/${workspaceId}`);
      if (!res.ok) return { ok: false, error: res.error };
      await refresh();
      return { ok: true, message: res.data?.message || 'Workspace deleted.' };
    },
    [apiOnline, refresh]
  );

  const approve = useCallback(
    async (approvalId) => {
      if (!apiOnline) {
        setApprovals((list) =>
          list.map((a) => (a.id === approvalId ? { ...a, status: 'approved' } : a))
        );
        return { ok: true, message: 'Approved (demo)', demo: true };
      }
      const res = await apiPost(`/approvals/${approvalId}/approve`, {}, { timeoutMs: 120000 });
      await refresh();
      return {
        ok: res.ok,
        message: res.data?.message || res.error || 'Unknown result',
        data: res.data,
      };
    },
    [apiOnline, refresh]
  );

  const reject = useCallback(
    async (approvalId) => {
      if (!apiOnline) {
        setApprovals((list) =>
          list.map((a) => (a.id === approvalId ? { ...a, status: 'rejected' } : a))
        );
        return { ok: true, message: 'Rejected (demo)', demo: true };
      }
      const res = await apiPost(`/approvals/${approvalId}/reject`, {});
      await refresh();
      return {
        ok: res.ok,
        message: res.data?.message || res.error || 'Rejected',
        data: res.data,
      };
    },
    [apiOnline, refresh]
  );

  const setActiveWorkspace = useCallback(
    async (workspaceId) => {
      setActiveWorkspaceId(workspaceId);
      if (apiOnline) {
        await apiPost(`/workspaces/${workspaceId}/set-active`, {});
        await refresh();
      }
    },
    [apiOnline, refresh]
  );

  return {
    apiOnline,
    isDemoMode: !apiOnline,
    checking,
    backendError,
    workspaces,
    approvals,
    activeWorkspaceId,
    setActiveWorkspaceId: setActiveWorkspace,
    refresh,
    createWorkspace,
    deleteWorkspace,
    approve,
    reject,
  };
}
