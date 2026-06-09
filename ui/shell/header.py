"""Sticky mission header."""
from __future__ import annotations

import streamlit as st

from config import APP_TAGLINE
from ui.theme import get_workspace_theme


def render_mission_header(workspace: dict | None, page_name: str) -> None:
    mode = (workspace or {}).get("mode", "Building")
    theme = get_workspace_theme(mode)
    ws_name = (workspace or {}).get("name", "No workspace")

    thinking = st.session_state.get("agent_thinking", False)
    status = "Thinking…" if thinking else "Ready"
    pulse = 'class="mla-pulse"' if thinking else ""

    st.markdown(
        f"""
        <div class="mla-glass" style="margin-bottom:1rem;padding:0.85rem 1.2rem;
            border-image: linear-gradient(90deg, {theme['accent']}, transparent) 1;
            display:flex;flex-wrap:wrap;align-items:center;gap:1rem;">
            <div style="flex:1;min-width:200px;">
                <div style="font-size:0.7rem;text-transform:uppercase;letter-spacing:0.08em;color:#64748b;">
                    {APP_TAGLINE}
                </div>
                <div style="font-size:1.25rem;font-weight:700;margin-top:0.15rem;">
                    <span class="mla-gradient-text">{page_name}</span>
                </div>
                <div style="font-size:0.82rem;color:#94a3b8;margin-top:0.2rem;">
                    {ws_name} · <span {pulse}>{status}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
