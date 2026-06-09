import { useCallback, useEffect, useState } from 'react';
import { apiDelete, apiGet, apiPost } from '../api/client';

export function useOpenAISettings(apiOnline) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [status, setStatus] = useState(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);

  const load = useCallback(async () => {
    if (!apiOnline) {
      setLoading(false);
      setStatus(null);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    const res = await apiGet('/settings/openai');
    if (!res.ok) {
      setError(res.error);
      setStatus(null);
    } else {
      setStatus(res.data);
    }
    setLoading(false);
  }, [apiOnline]);

  useEffect(() => {
    load();
  }, [load]);

  const save = useCallback(
    async ({ apiKey, openaiEnabled, preferredModel, fallbackModel }) => {
      if (!apiOnline) return { ok: false, error: 'Backend offline' };
      setSaving(true);
      setMessage(null);
      const res = await apiPost('/settings/openai', {
        api_key: apiKey || '',
        openai_enabled: openaiEnabled,
        preferred_model: preferredModel || '',
        fallback_model: fallbackModel || '',
      });
      setSaving(false);
      if (!res.ok) {
        setMessage({ type: 'error', text: res.error });
        return { ok: false, error: res.error };
      }
      setStatus(res.data);
      setMessage({ type: 'success', text: 'OpenAI settings saved.' });
      return { ok: true };
    },
    [apiOnline]
  );

  const removeKey = useCallback(async () => {
    if (!apiOnline) return { ok: false, error: 'Backend offline' };
    setSaving(true);
    setMessage(null);
    const res = await apiDelete('/settings/openai');
    setSaving(false);
    if (!res.ok) {
      setMessage({ type: 'error', text: res.error });
      return { ok: false, error: res.error };
    }
    await load();
    setMessage({ type: 'success', text: res.data?.message || 'Key removed.' });
    return { ok: true };
  }, [apiOnline, load]);

  return {
    loading,
    error,
    status,
    saving,
    message,
    setMessage,
    reload: load,
    save,
    removeKey,
  };
}
