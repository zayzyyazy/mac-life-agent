"""App navigation — pages, routing, quick actions."""
from __future__ import annotations

PAGES = [
    "Dashboard",
    "Agent Chat",
    "Coding Mission Control",
    "Patch Review",
    "Patch Plans",
    "Approval Center",
    "Rollback Manager",
    "Workspaces",
    "File Workspace",
    "Terminal Queue",
    "Suggestions",
    "Claude Code Prompts",
    "Social Drafts",
    "Email Drafts",
    "Telegram Drafts",
    "Onboarding",
    "Settings",
    "Audit Log",
]

NAV_SECTIONS = {
    "Mission": ["Dashboard", "Agent Chat", "Coding Mission Control"],
    "Patches": ["Patch Review", "Patch Plans", "Rollback Manager"],
    "Control": ["Approval Center", "Terminal Queue", "File Workspace"],
    "Workspace": ["Workspaces", "Suggestions", "Settings"],
    "Drafts": ["Claude Code Prompts", "Social Drafts", "Email Drafts", "Telegram Drafts"],
    "System": ["Onboarding", "Audit Log"],
}

QUICK_ACTIONS = [
    ("New chat mission", "Agent Chat"),
    ("Coding cockpit", "Coding Mission Control"),
    ("Review patches", "Patch Review"),
    ("Pending approvals", "Approval Center"),
]


def go_to_page(page: str) -> None:
    import streamlit as st
    st.session_state.page = page
