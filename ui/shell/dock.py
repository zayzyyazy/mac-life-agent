"""Right AI context dock."""
from __future__ import annotations

import streamlit as st

import db
from ui.components.base import approval_chip, glass_card, metric_tile
from ui.timeline.agent_timeline import render_agent_timeline


def render_agent_dock(workspace: dict | None) -> None:
    ws_id = workspace.get("id") if workspace else None
    pending = db.count_pending_approvals()

    st.markdown(
        '<div class="mla-glass-sm" style="margin-bottom:0.75rem;">'
        '<div style="display:flex;align-items:center;gap:8px;">'
        '<span class="mla-ai-dot"></span>'
        '<span style="font-weight:600;">AI Agent</span>'
        '<span style="font-size:0.75rem;color:#94a3b8;margin-left:auto;">Online</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    # AI status / mission
    mission = st.session_state.get("current_mission", "")
    if not mission and workspace:
        mission = workspace.get("current_priority") or f"Explore {workspace.get('name', 'workspace')}"
    st.markdown(
        glass_card(
            "Current mission",
            f'<span style="color:#e2e8f0;">{mission or "What are we building today?"}</span>',
        ),
        unsafe_allow_html=True,
    )

    m1, m2 = st.columns(2)
    with m1:
        st.markdown(metric_tile("Approvals", str(pending), accent=pending > 0), unsafe_allow_html=True)
    with m2:
        drafts = len(db.list_patch_drafts(workspace_id=ws_id, limit=5)) if ws_id else 0
        st.markdown(metric_tile("Drafts", str(drafts)), unsafe_allow_html=True)

    st.markdown('<div style="font-size:0.8rem;font-weight:600;margin:0.75rem 0 0.35rem;">Pending</div>', unsafe_allow_html=True)
    approvals = db.list_approvals(status="pending")[:4]
    if approvals:
        for a in approvals:
            st.markdown(
                approval_chip(a["id"], a.get("title", ""), a.get("risk_level", "Medium"), a["status"]),
                unsafe_allow_html=True,
            )
            if st.button("Review", key=f"dock_ap_{a['id']}"):
                st.session_state.focus_approval_id = a["id"]
                st.session_state.page = "Approval Center"
                st.rerun()
    else:
        st.caption("All clear ✓")

    with st.expander("Memory & context", expanded=False):
        profile = db.get_user_profile()
        goals = (workspace or {}).get("goals", "") or profile.get("goals", "")
        st.caption(goals[:300] if goals else "Set workspace goals for richer context.")

    st.markdown('<div style="margin-top:0.75rem;"></div>', unsafe_allow_html=True)
    render_agent_timeline(ws_id, limit=8, compact=True)

    st.markdown('<div style="font-size:0.8rem;font-weight:600;margin:0.75rem 0 0.35rem;">Next</div>', unsafe_allow_html=True)
    suggestions = [
        "Ask Agent Chat to plan a feature",
        "Route a coding task",
        "Dry-run a patch before approval",
    ]
    for i, s in enumerate(suggestions):
        if st.button(s, key=f"dock_next_{i}", use_container_width=True):
            st.session_state.current_mission = s
            if i == 0:
                st.session_state.page = "Agent Chat"
            elif i == 1:
                st.session_state.page = "Coding Mission Control"
            else:
                st.session_state.page = "Patch Review"
            st.rerun()
