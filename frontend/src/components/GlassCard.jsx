import { motion } from 'framer-motion';

export default function GlassCard({
  title,
  children,
  footer,
  className = '',
  delay = 0,
  glow = false,
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay }}
      className={`glass p-4 ${glow ? 'shadow-glow' : ''} ${className}`}
    >
      {title && (
        <h3 className="mb-2 text-sm font-semibold text-slate-100">{title}</h3>
      )}
      <div className="text-sm leading-relaxed text-slate-300">{children}</div>
      {footer && (
        <div className="mt-3 border-t border-edge pt-3 text-xs text-muted">
          {footer}
        </div>
      )}
    </motion.div>
  );
}
