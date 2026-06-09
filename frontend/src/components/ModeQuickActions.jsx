import { motion } from 'framer-motion';
import { getModeConfig } from '../data/modeConfig';

export default function ModeQuickActions({ mode, onNavigate }) {
  const config = getModeConfig(mode);
  const actions = config.quickActions || [];

  return (
    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
      {actions.map((a, i) => {
        const Icon = a.icon;
        return (
          <motion.button
            key={a.label}
            type="button"
            whileHover={{ scale: 1.02, y: -2 }}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            onClick={() => onNavigate(a.page)}
            className={`glass-sm flex items-center gap-2 bg-gradient-to-br ${config.gradient} p-3 text-left text-sm font-medium text-white`}
          >
            {Icon && <Icon className="h-4 w-4 shrink-0 opacity-90" />}
            {a.label}
          </motion.button>
        );
      })}
    </div>
  );
}
