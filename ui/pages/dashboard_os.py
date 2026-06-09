"""AI OS Dashboard — mission hub + Create / Run."""
from __future__ import annotations

import html

import streamlit as st

import db
from services.action_catalog import CREATE_RUN_ACTIONS
from services.action_starters import start_action
from ui.components.base import glass_card, metric_tile, section_title
from ui.feedback import error, info, success
from ui.timeline.agent_timeline import render_agent_timeline


def _render_create_run(workspace: dict | None) -> None:
    st.markdown("#### Start here")
    st.caption("Each card shows what it does, whether approval is required, and what you get.")
    cols = st.columns(2)
    for i, card in enumerate(CREATE_RUN_ACTIONS):
        with cols[i % 2]:
            body = (
                f"<p>{html.escape(card['description'])}</p>"
                f"<p style='font-size:0.78rem;color:#94a3b8;'>"
                f"Approval: <b>{html.escape(card['approval'])}</b> · "
                f"Output: {html.escape(card['output'])}</p>"
            )
            st.markdown(
                glass_card(f"{card['emoji']} {card['title']}", body),
                unsafe_allow_html=True,
            )
            if st.button("Start", key=f"create_run_{card['id']}", use_container_width=True):
                result = start_action(card["action"], workspace)
                if result.get("ok"):
                    success(result.get("message", "Done."))
                    if result.get("page"):
                        st.session_state.page = result["page"]
                    if result.get("approval_id"):
                        st.session_state.focus_approval_id = result["approval_id"]
                    st.rerun()
                else:
                    error(result.get("message", "Failed."))


def render_dashboard_os(workspace: dict | None) -> None:
    st.markdown(
        section_title("Mission Control", "Your local AI operating system"),
        unsafe_allow_html=True,
    )

    pending = db.count_pending_approvals()
    ws_count = len(db.list_workspaces())
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(metric_tile("Workspaces", str(ws_count), accent=True), unsafe_allow_html=True)
    with c2:
        st.markdown(metric_tile("Approvals", str(pending), accent=pending > 0), unsafe_allow_html=True)
    with c3:
        st.markdown(metric_tile("Mode", (workspace or {}).get("mode", "—")), unsafe_allow_html=True)
    with c4:
        key_status = "On" if __import__("agent").get_openai_api_key() else "Template"
        st.markdown(metric_tile("Brain", key_status, accent=key_status == "On"), unsafe_allow_html=True)

    _render_create_run(workspace)

    st.markdown(
        glass_card(
            "What are we building today?",
            "Use <b>Agent Chat</b> for missions, <b>Coding Mission Control</b> for tools, "
            "<b>Approval Center</b> for execution.",
        ),
        unsafe_allow_html=True,
    )

    q1, q2, q3 = st.columns(3)
    with q1:
        if st.button("Start chat mission", type="primary", use_container_width=True):
            st.session_state.page = "Agent Chat"
            st.rerun()
    with q2:
        if st.button("Open coding cockpit", use_container_width=True):
            st.session_state.page = "Coding Mission Control"
            st.rerun()
    with q3:
        if st.button("Review patches", use_container_width=True):
            st.session_state.page = "Patch Review"
            st.rerun()

    col_l, col_r = st.columns([1.2, 1])
    with col_l:
        render_agent_timeline(
            workspace.get("id") if workspace else None,
            limit=15,
            title="Live agent activity",
        )
    with col_r:
        st.markdown(
            glass_card(
                "Quick paths",
                "🛡 <b>Approval Center</b> — gate all writes<br>"
                "📋 <b>Patch Plans</b> — multi-file planning<br>"
                "↩ <b>Rollback</b> — snapshots & restore",
            ),
            unsafe_allow_html=True,
        )
