"""Agent timeline event cards."""
import html


def _esc(t: str) -> str:
    return html.escape(str(t or ""))


def timeline_event(
    icon: str,
    title: str,
    detail: str,
    time_str: str,
    *,
    accent: bool = False,
) -> str:
    border = "var(--mla-accent)" if accent else "rgba(255,255,255,0.15)"
    return f"""
    <div style="display:flex;gap:0.75rem;margin-bottom:0.65rem;position:relative;padding-left:0.25rem;">
        <div style="width:28px;height:28px;border-radius:8px;background:var(--mla-surface-2);
            border:1px solid var(--mla-border);display:flex;align-items:center;justify-content:center;
            font-size:0.85rem;flex-shrink:0;">{_esc(icon)}</div>
        <div style="flex:1;border-left:2px solid {border};padding-left:0.75rem;padding-bottom:0.35rem;">
            <div style="font-weight:600;font-size:0.82rem;">{_esc(title)}</div>
            <div style="font-size:0.78rem;color:#94a3b8;margin-top:0.15rem;">{_esc(detail)[:120]}</div>
            <div style="font-size:0.7rem;color:#64748b;margin-top:0.2rem;">{_esc(time_str)}</div>
        </div>
    </div>
    """
