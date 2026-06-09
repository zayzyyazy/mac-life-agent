"""Agent Chat — AI-first conversational shell."""
from __future__ import annotations

import streamlit as st

from ui.components.base import glass_card, section_title
from ui.components.chat import reasoning_card


SUGGESTED_PROMPTS = [
    "What are we building today?",
    "Review my repo and suggest next steps",
    "Plan a multi-file patch for this workspace",
    "Route a bug fix through Claude Code",
    "Summarize pending approvals",
]


def render_conversational_prompt() -> str | None:
    """Returns expanded user message if user picked a starter."""
    st.markdown(
        section_title("Agent Chat", "Your AI command center — propose, never auto-execute"),
        unsafe_allow_html=True,
    )
    st.markdown(
        glass_card(
            "Start a mission",
            "Tell me what you want to build, fix, or explore. I'll expand the task, "
            "recommend tools, and create approval-gated actions.",
        ),
        unsafe_allow_html=True,
    )
    cols = st.columns(len(SUGGESTED_PROMPTS[:3]))
    for i, prompt in enumerate(SUGGESTED_PROMPTS[:3]):
        with cols[i]:
            if st.button(prompt[:28] + "…" if len(prompt) > 28 else prompt, key=f"sug_{i}", use_container_width=True):
                st.session_state.current_mission = prompt
                return prompt
    row2 = st.columns(2)
    for i, prompt in enumerate(SUGGESTED_PROMPTS[3:5]):
        with row2[i]:
            if st.button(prompt, key=f"sug_b_{i}", use_container_width=True):
                st.session_state.current_mission = prompt
                return prompt
    return None


def render_chat_mission_bar(workspace: dict | None) -> None:
    if not workspace:
        return
    st.markdown(
        reasoning_card(
            "Active tools",
            "Patch Engine · Coding Orchestrator · Approvals · Rollback · OpenAI Chat",
        ),
        unsafe_allow_html=True,
    )


def wrap_action_card(action: dict, key_suffix: str) -> None:
    """Inline action chip styling before legacy card render."""
    at = action.get("action_type", "")
    st.markdown(
        f'<div class="mla-glass-sm" style="margin:0.5rem 0;border-left:3px solid var(--mla-accent);">'
        f'<strong>{action.get("title", "Action")}</strong> '
        f'<span style="font-size:0.75rem;color:#94a3b8;">· {at}</span></div>',
        unsafe_allow_html=True,
    )
