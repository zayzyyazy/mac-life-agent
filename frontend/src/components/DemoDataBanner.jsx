import { Sparkles } from 'lucide-react';

export default function DemoDataBanner({ className = '' }) {
  return (
    <div
      className={`mb-3 flex items-center gap-2 rounded-xl border border-amber-500/30 bg-gradient-to-r from-amber-950/50 to-orange-950/30 px-4 py-2.5 ${className}`}
      role="status"
    >
      <Sparkles className="h-4 w-4 shrink-0 text-amber-400" />
      <p className="text-sm font-medium text-amber-100">Demo data — backend offline</p>
    </div>
  );
}
