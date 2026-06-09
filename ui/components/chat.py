"""Chat message shells — ChatGPT-like presentation."""
import html


def _esc(t: str) -> str:
    return html.escape(str(t or ""))


def user_message_shell(content: str) -> str:
    return f"""
    <div style="display:flex;justify-content:flex-end;margin:0.65rem 0;">
        <div style="max-width:85%;background:linear-gradient(135deg,rgba(99,102,241,0.35),rgba(139,92,246,0.25));
            border:1px solid rgba(255,255,255,0.1);border-radius:18px 18px 4px 18px;padding:0.85rem 1rem;">
            {_esc(content)}
        </div>
    </div>
    """


def ai_message_shell(content: str, *, model: str = "", source: str = "") -> str:
    meta = ""
    if model or source:
        meta = f'<div style="font-size:0.7rem;color:#64748b;margin-top:0.5rem;">{_esc(source)} · {_esc(model)}</div>'
    return f"""
    <div style="display:flex;gap:0.65rem;margin:0.65rem 0;align-items:flex-start;">
        <div style="width:32px;height:32px;border-radius:10px;background:var(--mla-gradient);flex-shrink:0;"></div>
        <div style="flex:1;background:var(--mla-surface);border:1px solid var(--mla-border);
            border-radius:4px 18px 18px 18px;padding:0.85rem 1rem;">
            <div style="line-height:1.55;">{_esc(content)[:8000]}</div>
            {meta}
        </div>
    </div>
    """


def reasoning_card(title: str, bullets: str) -> str:
    return f"""
    <div class="mla-glass-sm" style="border-left:3px solid var(--mla-accent);margin:0.5rem 0;">
        <div style="font-weight:600;font-size:0.85rem;color:var(--mla-accent);">◆ {_esc(title)}</div>
        <div style="font-size:0.82rem;margin-top:0.4rem;color:#cbd5e1;">{bullets}</div>
    </div>
    """
