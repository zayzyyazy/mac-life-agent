import { useCallback, useEffect, useState } from 'react';
import { apiGet } from '../api/client';
import { mapAuditLog, mapDraft, mapWorkspace } from '../api/mappers';
import { timelineEvents as demoTimeline } from '../data/mockData';

export function useDashboard(apiOnline, reloadToken = 0) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [workspace, setWorkspace] = useState(null);
  const [createRunActions, setCreateRunActions] = useState([]);
  const [drafts, setDrafts] = useState([]);
  const [activity, setActivity] = useState([]);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setLoading(false);
      setError(null);
      setMetrics(null);
      setWorkspace(null);
      setCreateRunActions([]);
      setDrafts([]);
      setActivity(demoTimeline);
      return;
    }

    setLoading(true);
    setError(null);

    const [dashRes, draftsRes, auditRes] = await Promise.all([
      apiGet('/dashboard'),
      apiGet('/drafts'),
      apiGet('/audit-log?limit=30'),
    ]);

    if (!dashRes.ok) {
      setError(dashRes.error);
      setLoading(false);
      return;
    }

    const d = dashRes.data || {};
    setMetrics(d.metrics || {});
    setWorkspace(d.workspace ? mapWorkspace(d.workspace) : null);
    setCreateRunActions(d.create_run_actions || []);

    if (draftsRes.ok && Array.isArray(draftsRes.data)) {
      setDrafts(draftsRes.data.map(mapDraft).slice(0, 6));
    } else {
      setDrafts([]);
    }

    if (auditRes.ok && Array.isArray(auditRes.data)) {
      setActivity(auditRes.data.map(mapAuditLog).slice(0, 8));
    } else {
      setActivity([]);
    }

    setLoading(false);
  }, [apiOnline]);

  useEffect(() => {
    load();
  }, [load, reloadToken]);

  return {
    loading,
    error,
    metrics,
    workspace,
    createRunActions,
    drafts,
    activity,
    reload: load,
  };
}
