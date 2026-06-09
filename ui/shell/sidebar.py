"""Glass left navigation."""
from __future__ import annotations

import streamlit as st

import db
from ui.navigation import NAV_SECTIONS, go_to_page
from ui.theme import get_workspace_theme


def render_glass_sidebar(workspace: dict | None) -> None:
    mode = (workspace or {}).get("mode", "Building")
    theme = get_workspace_theme(mode)

    st.markdown(
        f"""
        <div class="mla-glass" style="margin-bottom:1rem;padding:1rem;">
            <div class="mla-gradient-text" style="font-size:1.1rem;">Mac Life Agent</div>
            <div style="font-size:0.72rem;color:#94a3b8;margin-top:0.25rem;">AI Operating System</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    workspaces = db.list_workspaces()
    if workspaces:
        options = {f"{w['name']}": w["id"] for w in workspaces}
        labels = list(options.keys())
        current = st.session_state.get("active_workspace_id")
        default_idx = 0
        for i, (_, wid) in enumerate(options.items()):
            if wid == current:
                default_idx = i
                break
        choice = st.selectbox(
            "Workspace",
            labels,
            index=default_idx,
            key="shell_workspace_pick",
            label_visibility="collapsed",
        )
        st.session_state.active_workspace_id = options[choice]
        ws = db.get_workspace(st.session_state.active_workspace_id)
        if ws:
            st.markdown(
                f'<div class="mla-mode-badge" style="margin:0.5rem 0;">{ws["mode"]}</div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("Create a workspace")

    pending = db.count_pending_approvals()
    if pending:
        st.markdown(
            f'<div class="mla-glass-sm" style="border-color:{theme["accent"]};margin-bottom:0.5rem;">'
            f'<span class="mla-pulse">⏳</span> {pending} pending</div>',
            unsafe_allow_html=True,
        )

    current_page = st.session_state.get("page", "Dashboard")
    for section, pages in NAV_SECTIONS.items():
        with st.expander(section, expanded=section in ("Mission", "Patches")):
            for page in pages:
                active = page == current_page
                label = f"▸ {page}" if active else page
                if st.button(
                    label,
                    key=f"nav_{section}_{page}",
                    use_container_width=True,
                    type="primary" if active else "secondary",
                ):
                    go_to_page(page)
                    st.rerun()

    profile = db.get_user_profile()
    if not profile.get("onboarding_complete"):
        if st.button("Complete onboarding →", use_container_width=True):
            go_to_page("Onboarding")
            st.rerun()
