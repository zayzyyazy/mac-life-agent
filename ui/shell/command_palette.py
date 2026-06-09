"""Command palette — global search & jump."""
from __future__ import annotations

import streamlit as st

from ui.navigation import PAGES, QUICK_ACTIONS, go_to_page


def render_command_palette() -> None:
    open_pal = st.session_state.get("command_palette_open", False)
    if not open_pal:
        return

    container = st.expander("⌘ Command Palette", expanded=True)
    with container:
        q = st.text_input("Search pages & actions", key="cmd_palette_q", placeholder="Type to filter…")
        ql = (q or "").lower()
        st.caption("Quick actions")
        for label, page in QUICK_ACTIONS:
            if ql and ql not in label.lower() and ql not in page.lower():
                continue
            if st.button(label, key=f"cmd_qa_{page}_{label}", use_container_width=True):
                go_to_page(page)
                st.session_state.command_palette_open = False
                st.rerun()
        st.divider()
        st.caption("Pages")
        for page in PAGES:
            if ql and ql not in page.lower():
                continue
            if st.button(page, key=f"cmd_pg_{page}", use_container_width=True):
                go_to_page(page)
                st.session_state.command_palette_open = False
                st.rerun()


def command_bar_controls() -> None:
    """Top bar buttons for palette + search hint."""
    c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
    with c1:
        if st.button("⌘ Command", key="open_cmd_palette", use_container_width=True):
            st.session_state.command_palette_open = not st.session_state.get(
                "command_palette_open", False
            )
            st.rerun()
    with c2:
        st.text_input(
            "Search",
            key="global_search",
            placeholder="Search missions, files, approvals…",
            label_visibility="collapsed",
        )
    with c3:
        if st.button("💬 Chat", key="qa_chat", use_container_width=True):
            go_to_page("Agent Chat")
            st.rerun()
    with c4:
        if st.button("🛡 Approvals", key="qa_appr", use_container_width=True):
            go_to_page("Approval Center")
            st.rerun()
