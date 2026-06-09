import { INTEGRATION_ICONS } from '../data/modeConfig';
import { Code2 } from 'lucide-react';

const STATUS_STYLES = {
  connected: 'text-emerald-400',
  available: 'text-cyan-400',
  needs_setup: 'text-amber-400',
  planned: 'text-slate-500',
  missing: 'text-red-400',
};

const STATUS_LABELS = {
  connected: 'Connected',
  available: 'Available',
  needs_setup: 'Needs setup',
  planned: 'Planned',
  missing: 'Missing',
};

export default function IntegrationCard({ integration, onAction }) {
  const Icon = INTEGRATION_ICONS[integration.id] || Code2;
  const status = integration.status || 'available';

  return (
    <div className="glass-sm flex flex-col p-3">
      <div className="flex items-start gap-2">
        <div className="rounded-lg bg-white/5 p-2">
          <Icon className="h-4 w-4 text-violet-300" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold text-slate-100">{integration.name}</p>
          <p className={`text-[10px] font-medium ${STATUS_STYLES[status]}`}>
            {STATUS_LABELS[status]}
          </p>
        </div>
      </div>
      <p className="mt-2 text-xs text-muted">{integration.capability}</p>
      <p className="mt-1 text-[10px] text-slate-500">{integration.honesty}</p>
      {integration.button && (
        <button
          type="button"
          className="btn-ghost mt-3 w-full text-xs"
          onClick={() => onAction?.(integration)}
        >
          {integration.button}
        </button>
      )}
    </div>
  );
}
