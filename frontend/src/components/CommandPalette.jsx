import { motion, AnimatePresence } from 'framer-motion';
import { X } from 'lucide-react';
import { NAV_SECTIONS } from '../data/mockData';

const QUICK = [
  { label: 'Start chat mission', page: 'Agent Chat' },
  { label: 'Coding cockpit', page: 'Coding Mission Control' },
  { label: 'Review patches', page: 'Patch Review' },
  { label: 'Pending approvals', page: 'Approval Center' },
];

export default function CommandPalette({ open, onClose, onNavigate, query, onQueryChange }) {
  const q = query.toLowerCase();
  const filter = (text) => !q || text.toLowerCase().includes(q);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm"
            onClick={onClose}
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: -20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: -10 }}
            transition={{ type: 'spring', stiffness: 400, damping: 30 }}
            className="fixed left-1/2 top-[15%] z-50 w-full max-w-lg -translate-x-1/2 glass p-2 shadow-glow"
          >
            <div className="flex items-center gap-2 border-b border-edge px-3 py-2">
              <span className="text-sm font-semibold gradient-text">Command Palette</span>
              <button type="button" onClick={onClose} className="ml-auto rounded-lg p-1 hover:bg-white/10">
                <X className="h-4 w-4" />
              </button>
            </div>
            <input
              autoFocus
              value={query}
              onChange={(e) => onQueryChange(e.target.value)}
              placeholder="Type to filter pages & actions…"
              className="input-field m-2 border-0 bg-transparent"
            />
            <div className="max-h-64 overflow-y-auto px-2 pb-2">
              <p className="px-2 py-1 text-[10px] uppercase tracking-wider text-muted">Quick</p>
              {QUICK.filter((x) => filter(x.label) || filter(x.page)).map((item) => (
                <button
                  key={item.page}
                  type="button"
                  onClick={() => {
                    onNavigate(item.page);
                    onClose();
                  }}
                  className="w-full rounded-lg px-3 py-2 text-left text-sm text-slate-200 hover:bg-violet-500/20"
                >
                  {item.label}
                </button>
              ))}
              {NAV_SECTIONS.map((sec) => (
                <div key={sec.label}>
                  <p className="mt-2 px-2 py-1 text-[10px] uppercase tracking-wider text-muted">
                    {sec.label}
                  </p>
                  {sec.pages.filter(filter).map((page) => (
                    <button
                      key={page}
                      type="button"
                      onClick={() => {
                        onNavigate(page);
                        onClose();
                      }}
                      className="w-full rounded-lg px-3 py-2 text-left text-sm text-slate-300 hover:bg-white/10"
                    >
                      {page}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
