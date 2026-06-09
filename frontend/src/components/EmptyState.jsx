export default function EmptyState({ icon: Icon, title, description, actions = [] }) {
  return (
    <div className="glass flex flex-col items-center justify-center p-8 text-center">
      {Icon && <Icon className="mb-3 h-10 w-10 text-muted opacity-60" />}
      <h3 className="text-lg font-semibold text-slate-100">{title}</h3>
      <p className="mt-2 max-w-md text-sm text-muted">{description}</p>
      {actions.length > 0 && (
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {actions.map((a) => (
            <button
              key={a.label}
              type="button"
              onClick={a.onClick}
              className={a.primary ? 'btn-primary' : 'btn-ghost'}
            >
              {a.label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
