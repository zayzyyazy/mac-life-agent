import { motion } from 'framer-motion';

export default function TimelineEvent({ icon, title, detail, time, accent = false, index = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: 8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.05 }}
      className="flex gap-3"
    >
      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-edge bg-white/5 text-sm">
        {icon}
      </div>
      <div
        className={`flex-1 border-l-2 pb-2 pl-3 ${accent ? 'border-violet-500' : 'border-white/10'}`}
      >
        <p className="text-xs font-semibold text-slate-200">{title}</p>
        <p className="mt-0.5 text-[11px] text-muted line-clamp-2">{detail}</p>
        <p className="mt-1 text-[10px] text-slate-500">{time}</p>
      </div>
    </motion.div>
  );
}
