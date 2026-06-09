"""Coding Mission Control — engineering cockpit chrome."""
from __future__ import annotations

import streamlit as st

from ui.components.base import glass_card, metric_tile, section_title, tool_card


def render_coding_cockpit_header(
    workspace: dict,
    profile: dict,
    tools: list[dict],
    pending_approvals: int,
    terminal_queued: int,
) -> None:
    st.markdown(
        section_title(
            "Coding Mission Control",
            "AI engineering cockpit — route tools, queue commands, patch safely",
        ),
        unsafe_allow_html=True,
    )

    stack = profile.get("detected_stack", "—") if profile else "—"
    repo = profile.get("repo_path", workspace.get("folder_path", "")) if profile else ""

    st.markdown(
        glass_card(
            "Repo intelligence",
            f'<div style="display:grid;gap:0.35rem;">'
            f'<div><b>Stack</b> {stack}</div>'
            f'<div style="font-size:0.8rem;word-break:break-all;"><b>Path</b> {repo}</div>'
            f'<div><b>Run</b> <code>{profile.get("run_command") or "—"}</code></div>'
            f'</div>',
        ),
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(metric_tile("Tools", str(len(tools)), accent=True), unsafe_allow_html=True)
    with m2:
        st.markdown(metric_tile("Approvals", str(pending_approvals)), unsafe_allow_html=True)
    with m3:
        st.markdown(metric_tile("Terminal", str(terminal_queued)), unsafe_allow_html=True)
    with m4:
        tasks = len(__import__("db").list_coding_tasks(workspace_id=workspace.get("id"), limit=20))
        st.markdown(metric_tile("Tasks", str(tasks)), unsafe_allow_html=True)

    with st.expander("Active tools & health", expanded=True):
        for t in tools:
            st.markdown(
                tool_card(
                    t.get("name", ""),
                    t.get("tool_type", ""),
                    t.get("installed_status", "unknown"),
                    t.get("notes", ""),
                ),
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="mla-glass-sm" style="margin:0.75rem 0;">'
        '<span style="font-weight:600;">Patch progress</span>'
        '<div style="height:6px;background:rgba(255,255,255,0.08);border-radius:99px;margin-top:0.5rem;overflow:hidden;">'
        '<div style="width:35%;height:100%;background:var(--mla-gradient);border-radius:99px;"></div>'
        '</div>'
        '<div style="font-size:0.75rem;color:#94a3b8;margin-top:0.35rem;">'
        'Draft → Review → Approve → Apply · one file at a time</div></div>',
        unsafe_allow_html=True,
    )


def render_conversational_coding_prompt() -> tuple[str, str, str] | None:
    """Conversational task intake. Returns (title, request, task_type) or None."""
    st.markdown("**What are we building or fixing?**")
    request = st.text_area(
        "Mission",
        height=100,
        key="cmc_conv_request",
        placeholder="e.g. Fix the dashboard layout and add tests for auth…",
        label_visibility="collapsed",
    )
    c1, c2 = st.columns(2)
    with c1:
        task_type = st.selectbox(
            "Type",
            ["Feature", "Bug", "UI", "Refactor", "Test", "Review", "Docs"],
            key="cmc_conv_type",
            label_visibility="visible",
        )
    with c2:
        pref = st.selectbox(
            "Tool",
            ["Auto", "Cursor", "Claude Code", "OpenAI-Codex", "Patch Engine"],
            key="cmc_conv_tool",
        )
    title = st.text_input("Title (optional)", key="cmc_conv_title", placeholder="Short label")
    if st.button("✨ Expand & route with AI", type="primary", key="cmc_conv_go"):
        if request.strip():
            return title or request[:60], request, task_type
        st.error("Describe your mission first.")
    return None
