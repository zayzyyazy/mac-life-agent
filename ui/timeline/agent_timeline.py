"""Agent Timeline — live activity from audit logs."""
from __future__ import annotations

import streamlit as st

import db
from ui.components.timeline import timeline_event

# Map action_type → (icon, friendly title)
EVENT_MAP = {
    "coding_task_created": ("🧠", "Coding task routed"),
    "coding_approval_created": ("🛡️", "Approval requested"),
    "coding_task_patch_plan_linked": ("📋", "Patch plan linked"),
    "coding_task_status_changed": ("↻", "Task status updated"),
    "coding_launch_executed": ("🚀", "Launch executed"),
    "coding_claude_queued": ("⌘", "Claude command queued"),
    "coding_prompt_copied": ("📎", "Prompt copied"),
    "patch_plan_saved": ("📋", "Patch plan created"),
    "patch_plan_split": ("✂️", "Split into drafts"),
    "patch_draft_saved": ("◆", "Patch draft (dry-run)"),
    "agent_chat_openai": ("💬", "Agent responded"),
    "approval_requested": ("⏳", "Waiting for approval"),
    "apply_patch": ("✓", "Patch applied"),
    "rollback_file": ("↩", "Rollback"),
}


def _friendly_event(log: dict) -> tuple[str, str, str]:
    at = log.get("action_type", "")
    icon, title = EVENT_MAP.get(at, ("•", at.replace("_", " ").title()))
    msg = (log.get("message") or "")[:100]
    if at == "approval_requested":
        title = "Waiting for approval"
    elif "patch plan" in msg.lower():
        icon, title = "📋", "Patch plan created"
    elif "cursor" in msg.lower():
        icon, title = "◇", "Cursor workspace prepared"
    elif "claude" in msg.lower():
        icon, title = "⌘", "Claude task generated"
    elif "snapshot" in msg.lower() or "rollback" in at:
        icon, title = "↩", "Rollback snapshot saved"
    elif "repo" in msg.lower() or "profiler" in at:
        icon, title = "🔍", "Repo analyzed"
    return icon, title, msg


@st.cache_data(ttl=8, show_spinner=False)
def _cached_logs(workspace_id: int | None, limit: int) -> list[dict]:
    return db.list_action_logs(limit=limit)


def render_agent_timeline(
    workspace_id: int | None = None,
    *,
    limit: int = 12,
    compact: bool = False,
    title: str = "Agent Timeline",
) -> None:
    logs = _cached_logs(workspace_id, limit)
    if workspace_id:
        logs = [L for L in logs if L.get("workspace_id") in (workspace_id, None)][:limit]
    else:
        logs = logs[:limit]

    if not compact:
        st.markdown(
            f'<div style="font-weight:600;font-size:0.9rem;margin-bottom:0.5rem;">'
            f'<span class="mla-ai-dot" style="display:inline-block;margin-right:6px;"></span>'
            f'{title}</div>',
            unsafe_allow_html=True,
        )

    if not logs:
        st.markdown(
            '<div class="mla-skeleton" style="width:80%;margin:0.5rem 0;"></div>'
            '<div class="mla-skeleton" style="width:60%;"></div>',
            unsafe_allow_html=True,
        )
        st.caption("No activity yet — start a mission in chat.")
        return

    for log in logs:
        icon, tit, detail = _friendly_event(log)
        t = (log.get("created_at") or "")[:19]
        accent = log.get("action_type") in (
            "coding_task_patch_plan_linked",
            "approval_requested",
            "apply_patch",
        )
        st.markdown(
            timeline_event(icon, tit, detail, t, accent=accent),
            unsafe_allow_html=True,
        )
