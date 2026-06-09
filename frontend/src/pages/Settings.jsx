import { Copy, Check, Key, Trash2, Loader2 } from 'lucide-react';
import { useState, useEffect } from 'react';
import GlassCard from '../components/GlassCard';
import PageLoadState from '../components/PageLoadState';
import { API_BASE, API_HOST } from '../api/config';
import { BACKEND_START_COMMAND } from '../data/modeConfig';
import { useOpenAISettings } from '../hooks/useOpenAISettings';

const APP_VERSION = '0.1.0';

export default function Settings({
  apiOnline,
  isDemoMode,
  onResetOnboarding,
  onClearDemo,
  themePref,
  onThemeChange,
}) {
  const openai = useOpenAISettings(apiOnline);
  const [copied, setCopied] = useState(false);
  const [apiKeyInput, setApiKeyInput] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [enabled, setEnabled] = useState(true);
  const [preferred, setPreferred] = useState('gpt-4o-mini');
  const [fallback, setFallback] = useState('');

  useEffect(() => {
    if (!openai.status) return;
    setEnabled(openai.status.openai_enabled !== false);
    setPreferred(openai.status.preferred_model || 'gpt-4o-mini');
    setFallback(openai.status.fallback_model || '');
  }, [openai.status]);

  const copyCmd = async () => {
    try {
      await navigator.clipboard.writeText(BACKEND_START_COMMAND);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      /* ignore */
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    if (!apiOnline) return;
    await openai.save({
      apiKey: apiKeyInput,
      openaiEnabled: enabled,
      preferredModel: preferred,
      fallbackModel: fallback,
    });
    setApiKeyInput('');
    await openai.reload();
  };

  const handleDeleteKey = async () => {
    if (!window.confirm('Remove saved OpenAI key and disable OpenAI usage?')) return;
    await openai.removeKey();
    setApiKeyInput('');
  };

  const status = openai.status;

  return (
    <div className="space-y-4 max-w-2xl">
      <PageLoadState
        loading={apiOnline && openai.loading}
        error={apiOnline ? openai.error : null}
        onRetry={openai.reload}
        isDemoMode={isDemoMode}
      >
        <GlassCard title="Backend" glow>
          <p className="text-xs text-muted font-mono break-all">{API_HOST}</p>
          <p className="mt-1 text-[10px] text-muted">API routes: {API_BASE}</p>
          <p className="mt-2 text-sm text-slate-300">
            {apiOnline ? 'Connected to local FastAPI.' : 'Start the backend for live settings and keys.'}
          </p>
        </GlassCard>

        <GlassCard title="OpenAI" glow>
          <div className="flex items-center gap-2 mb-3">
            <Key className="h-5 w-5 text-emerald-400" />
            <p className="text-sm text-slate-300">OpenAI only — keys stored in local SQLite (never shown in full after save).</p>
          </div>

          {status && (
            <div className="mb-4 rounded-lg border border-edge bg-white/5 px-3 py-2 text-sm">
              <p>
                <span className="text-muted">Status: </span>
                {status.status_label}
              </p>
              <p className="mt-1 font-mono text-xs text-cyan-200/90">
                Masked: {status.masked_key || '—'}
              </p>
              <p className="mt-1 text-[10px] text-muted">Source: {status.source}</p>
            </div>
          )}

          <form onSubmit={handleSave} className="space-y-3">
            <label className="flex items-center gap-2 text-sm text-slate-300">
              <input
                type="checkbox"
                checked={enabled}
                onChange={(e) => setEnabled(e.target.checked)}
                disabled={!apiOnline}
              />
              Enable OpenAI usage
            </label>

            <label className="flex items-center gap-2 text-xs text-muted">
              <input type="checkbox" checked={showKey} onChange={(e) => setShowKey(e.target.checked)} />
              Show key while typing
            </label>

            <input
              className="input-field font-mono text-xs"
              type={showKey ? 'text' : 'password'}
              placeholder="sk-… (leave blank to keep current)"
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
              disabled={!apiOnline}
              autoComplete="off"
            />

            <input
              className="input-field text-sm"
              placeholder="Preferred model"
              value={preferred}
              onChange={(e) => setPreferred(e.target.value)}
              disabled={!apiOnline}
            />

            <input
              className="input-field text-sm"
              placeholder="Fallback model (optional)"
              value={fallback}
              onChange={(e) => setFallback(e.target.value)}
              disabled={!apiOnline}
            />

            {openai.message && (
              <p
                className={`text-xs ${
                  openai.message.type === 'success' ? 'text-emerald-300' : 'text-red-300'
                }`}
              >
                {openai.message.text}
              </p>
            )}

            <div className="flex flex-wrap gap-2">
              <button
                type="submit"
                className="btn-primary text-xs flex items-center gap-1"
                disabled={!apiOnline || openai.saving}
              >
                {openai.saving && <Loader2 className="h-3 w-3 animate-spin" />}
                Save OpenAI settings
              </button>
              <button
                type="button"
                className="btn-danger text-xs flex items-center gap-1"
                onClick={handleDeleteKey}
                disabled={!apiOnline || openai.saving}
              >
                <Trash2 className="h-3 w-3" />
                Delete key
              </button>
            </div>
          </form>

          {!apiOnline && (
            <p className="mt-3 text-xs text-amber-300/90">
              Start api_server to save keys here. Streamlit Settings uses the same database.
            </p>
          )}
        </GlassCard>

        <GlassCard title="Appearance">
          <select className="input-field w-auto" value={themePref} onChange={(e) => onThemeChange(e.target.value)}>
            <option value="system">System</option>
            <option value="dark">Dark</option>
          </select>
        </GlassCard>

        <GlassCard title="Backend command">
          <pre className="overflow-x-auto rounded-lg bg-black/30 p-3 font-mono text-[11px] text-slate-300 whitespace-pre-wrap">
            {BACKEND_START_COMMAND}
          </pre>
          <button type="button" className="btn-ghost mt-2 flex items-center gap-2 text-xs" onClick={copyCmd}>
            {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
            Copy command
          </button>
        </GlassCard>

        <GlassCard title="Data & onboarding">
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-ghost text-xs" onClick={onResetOnboarding}>
              Reset onboarding
            </button>
            <button type="button" className="btn-danger text-xs" onClick={onClearDemo}>
              Clear demo workspace data
            </button>
          </div>
        </GlassCard>

        <p className="text-[10px] text-muted px-1">
          Mac Life Agent desktop · v{APP_VERSION} · Tauri + React
        </p>
      </PageLoadState>
    </div>
  );
}
