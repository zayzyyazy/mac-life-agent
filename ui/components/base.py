"""Core HTML components — glass cards, chips, tiles."""
from __future__ import annotations

import html
from typing import Optional


def _esc(text: str) -> str:
    return html.escape(str(text or ""))


def glass_card(title: str, body_html: str, *, footer: str = "") -> str:
    foot = f'<div style="margin-top:0.75rem;opacity:0.7;font-size:0.8rem;">{footer}</div>' if footer else ""
    return f"""
    <div class="mla-glass" style="margin-bottom:0.85rem;">
        <div style="font-weight:600;font-size:0.95rem;margin-bottom:0.5rem;">{_esc(title)}</div>
        <div style="font-size:0.88rem;line-height:1.5;color:#cbd5e1;">{body_html}</div>
        {foot}
    </div>
    """


def glass_panel(inner_html: str, *, extra_class: str = "") -> str:
    return f'<div class="mla-glass {extra_class}">{inner_html}</div>'


def section_title(text: str, subtitle: str = "") -> str:
    sub = f'<div style="color:#94a3b8;font-size:0.85rem;margin-top:0.25rem;">{_esc(subtitle)}</div>' if subtitle else ""
    return f'<div style="margin:0.5rem 0 1rem;"><span class="mla-gradient-text" style="font-size:1.35rem;">{_esc(text)}</span>{sub}</div>'


def metric_tile(label: str, value: str, *, accent: bool = False) -> str:
    val_style = "background:var(--mla-gradient);-webkit-background-clip:text;-webkit-text-fill-color:transparent;" if accent else "color:#f1f5f9;"
    return f"""
    <div class="mla-glass-sm" style="text-align:center;min-height:72px;">
        <div style="font-size:0.72rem;text-transform:uppercase;letter-spacing:0.06em;color:#94a3b8;">{_esc(label)}</div>
        <div style="font-size:1.35rem;font-weight:700;margin-top:0.35rem;{val_style}">{_esc(value)}</div>
    </div>
    """


def tool_card(name: str, tool_type: str, status: str, notes: str = "") -> str:
    ok = status in ("installed", "available", "configured")
    dot = "#34d399" if ok else "#fbbf24"
    return f"""
    <div class="mla-glass-sm" style="margin-bottom:0.5rem;border-left:3px solid {dot};">
        <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-weight:600;">{_esc(name)}</span>
            <span style="font-size:0.7rem;color:#94a3b8;">{_esc(tool_type)}</span>
        </div>
        <div style="font-size:0.78rem;color:#94a3b8;margin-top:0.25rem;">{_esc(status)}</div>
        {f'<div style="font-size:0.75rem;margin-top:0.35rem;">{_esc(notes[:80])}</div>' if notes else ''}
    </div>
    """


def workspace_card(name: str, mode: str, folder: str) -> str:
    return glass_card(
        name,
        f'<span class="mla-mode-badge">{_esc(mode)}</span><br><span style="font-size:0.8rem;">{_esc(folder)}</span>',
    )


def approval_chip(approval_id: int, title: str, risk: str, status: str) -> str:
    colors = {"Low": "#22c55e", "Medium": "#eab308", "High": "#ef4444"}
    c = colors.get(risk, "#eab308")
    return f"""
    <div class="mla-glass-sm" style="margin-bottom:0.4rem;border-left:3px solid {c};">
        <span style="font-weight:600;">#{approval_id}</span>
        <span style="margin-left:0.5rem;">{_esc(title[:40])}</span>
        <div style="font-size:0.75rem;color:#94a3b8;">{_esc(status)} · {_esc(risk)}</div>
    </div>
    """
