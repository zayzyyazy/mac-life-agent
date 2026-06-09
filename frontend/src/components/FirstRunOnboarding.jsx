import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronRight, Check } from 'lucide-react';
import { PRIMARY_USE_OPTIONS, getModeConfig } from '../data/modeConfig';
import { apiPost } from '../api/client';
import { WORKSPACE_MODES } from '../data/mockData';

const TOOLS = [
  { id: 'cursor', name: 'Cursor', status: 'connected' },
  { id: 'claude', name: 'Claude Code', status: 'connected' },
  { id: 'openai', name: 'OpenAI API', status: 'needs_setup' },
  { id: 'terminal', name: 'Terminal', status: 'available' },
  { id: 'patch', name: 'Patch Engine', status: 'connected' },
];

export default function FirstRunOnboarding({
  apiOnline,
  onComplete,
  onNavigate,
}) {
  const [step, setStep] = useState(0);
  const [primaryUse, setPrimaryUse] = useState('build');
  const [wsName, setWsName] = useState('My first workspace');
  const [wsMode, setWsMode] = useState('Building');
  const [wsFolder, setWsFolder] = useState('~/Projects/my-agent-workspace');
  const [wsGoal, setWsGoal] = useState('');

  const selectedUse = PRIMARY_USE_OPTIONS.find((p) => p.id === primaryUse);
  const modeFromUse = selectedUse?.mode || 'Building';
  const modeConfig = getModeConfig(wsMode);
  const defaultMission =
    wsGoal.trim() || modeConfig.defaultMission || 'Ship my first agent-powered project';

  const finish = async () => {
    let demoWorkspaces = null;
    const newWs = {
      id: Date.now(),
      name: wsName,
      mode: wsMode,
      folder: wsFolder,
      description: wsGoal,
      priority: defaultMission,
      isActive: true,
    };

    if (apiOnline) {
      const created = await apiPost('/workspaces', {
        name: wsName,
        mode: wsMode,
        folder_path: wsFolder,
        description: wsGoal,
        current_priority: defaultMission,
      });
      const wid = created.ok ? created.data?.id : null;
      if (wid) {
        await apiPost(`/workspaces/${wid}/set-active`, {});
      }
    } else {
      demoWorkspaces = [newWs];
    }

    onComplete({
      primaryUse,
      mission: defaultMission,
      demoWorkspaces,
    });
  };

  const steps = [
    <div key="welcome" className="space-y-4">
      <h2 className="text-2xl font-bold gradient-text">Build your local AI command center</h2>
      <p className="text-sm text-slate-300 leading-relaxed">
        Mac Life Agent plans apps, routes coding tasks, drafts posts and emails, creates patches,
        and runs everything through <strong className="text-violet-300">approval-gated</strong>{' '}
        execution — nothing writes or launches without you.
      </p>
      <ul className="space-y-2 text-sm text-muted">
        <li>· Plans multi-file changes before apply</li>
        <li>· Routes Cursor, Claude Code, Codex, Terminal</li>
        <li>· Drafts social, email, study content</li>
        <li>· Snapshots for rollback</li>
      </ul>
    </div>,
    <div key="use" className="space-y-4">
      <h2 className="text-xl font-bold text-slate-100">Choose your primary use</h2>
      <div className="grid gap-2 sm:grid-cols-2">
        {PRIMARY_USE_OPTIONS.map((opt) => {
          const Icon = opt.icon;
          const active = primaryUse === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              onClick={() => {
                setPrimaryUse(opt.id);
                setWsMode(opt.mode);
              }}
              className={`glass-sm flex items-center gap-3 p-4 text-left transition ${
                active ? 'ring-2 ring-violet-500/50' : ''
              }`}
            >
              <Icon className="h-5 w-5 text-violet-400" />
              <span className="text-sm font-medium">{opt.label}</span>
            </button>
          );
        })}
      </div>
    </div>,
    <div key="ws" className="space-y-3">
      <h2 className="text-xl font-bold text-slate-100">Add your first workspace</h2>
      {!apiOnline && (
        <p className="text-xs text-amber-300/90">
          Backend offline — workspace saved locally in demo mode until API connects.
        </p>
      )}
      <input
        className="input-field"
        value={wsName}
        onChange={(e) => setWsName(e.target.value)}
        placeholder="Workspace name"
      />
      <select
        className="input-field"
        value={wsMode}
        onChange={(e) => setWsMode(e.target.value)}
      >
        {WORKSPACE_MODES.map((m) => (
          <option key={m} value={m}>
            {m}
          </option>
        ))}
      </select>
      <input
        className="input-field font-mono text-xs"
        value={wsFolder}
        onChange={(e) => setWsFolder(e.target.value)}
        placeholder="Folder path"
      />
      <textarea
        className="input-field resize-none"
        rows={2}
        value={wsGoal}
        onChange={(e) => setWsGoal(e.target.value)}
        placeholder="Goal for this workspace (optional)"
      />
    </div>,
    <div key="tools" className="space-y-3">
      <h2 className="text-xl font-bold text-slate-100">Tool setup</h2>
      <p className="text-xs text-muted">Detected or manual — configure more in Settings later.</p>
      <ul className="space-y-2">
        {TOOLS.map((t) => (
          <li key={t.id} className="glass-sm flex justify-between px-3 py-2 text-sm">
            <span>{t.name}</span>
            <span
              className={
                t.status === 'connected'
                  ? 'text-emerald-400'
                  : t.status === 'needs_setup'
                    ? 'text-amber-400'
                    : 'text-cyan-400'
              }
            >
              {t.status === 'connected'
                ? 'Connected'
                : t.status === 'needs_setup'
                  ? 'Configure later'
                  : 'Available'}
            </span>
          </li>
        ))}
      </ul>
    </div>,
    <div key="done" className="space-y-4">
      <h2 className="text-xl font-bold gradient-text">You&apos;re ready</h2>
      <p className="text-sm text-slate-300">
        Default mission: <span className="text-violet-200">{defaultMission}</span>
      </p>
      <p className="text-xs text-muted">Mode: {wsMode} · {apiOnline ? 'API will sync workspace' : 'Demo until backend starts'}</p>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className="btn-primary"
          onClick={() => {
            finish().then(() => onNavigate('Agent Chat'));
          }}
        >
          Start in Agent Chat
        </button>
        <button
          type="button"
          className="btn-ghost"
          onClick={() => {
            finish().then(() => onNavigate('Coding Mission Control'));
          }}
        >
          Open Coding Mission Control
        </button>
      </div>
    </div>,
  ];

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/80 p-4 backdrop-blur-md">
      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        className="glass max-h-[90vh] w-full max-w-lg overflow-y-auto p-6"
      >
        <p className="mb-4 text-[10px] uppercase tracking-wider text-muted">
          Setup · Step {step + 1} of {steps.length}
        </p>
        <AnimatePresence mode="wait">
          <motion.div
            key={step}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -12 }}
          >
            {steps[step]}
          </motion.div>
        </AnimatePresence>
        <div className="mt-6 flex justify-between">
          <button
            type="button"
            className="btn-ghost text-xs"
            disabled={step === 0}
            onClick={() => setStep((s) => Math.max(0, s - 1))}
          >
            Back
          </button>
          {step < steps.length - 1 ? (
            <button
              type="button"
              className="btn-primary flex items-center gap-1"
              onClick={() => setStep((s) => s + 1)}
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </button>
          ) : (
            <button
              type="button"
              className="btn-primary flex items-center gap-1"
              onClick={() => finish().then(() => onNavigate('Agent Chat'))}
            >
              <Check className="h-4 w-4" />
              Finish
            </button>
          )}
        </div>
      </motion.div>
    </div>
  );
}
