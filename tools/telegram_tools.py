"""Telegram tools — MVP drafts only; send requires approval."""
from typing import Optional

import db


def generate_telegram_draft(
    purpose: str,
    workspace: dict,
    profile: dict,
) -> str:
    """Safe: generate message draft."""
    notes = profile.get("telegram_notes", "")
    ws = workspace.get("name", "project")
    priority = workspace.get("current_priority", "")

    return f"""📌 {ws} update

{purpose.replace('_', ' ').title()}:
{priority or 'Add status here'}

[Your message]

{notes}
""".strip()


def request_send_telegram(
    text: str,
    chat_id: str = "",
    workspace_id: Optional[int] = None,
) -> int:
    from approvals import request_approval

    return request_approval(
        action_type="send_telegram",
        title="Send Telegram message",
        reason="Sending via Bot API requires approval.",
        risk_level="High",
        target=chat_id or "default chat",
        exact_payload={"text": text, "chat_id": chat_id},
        workspace_id=workspace_id,
    )


def execute_send_telegram_placeholder(payload: dict) -> tuple[bool, str]:
    text = payload.get("text", "")
    draft_id = db.save_draft(
        "telegram",
        text,
        payload.get("workspace_id"),
        title="Telegram (send not connected)",
        metadata={"status": "send_not_connected"},
    )
    return False, (
        f"Sending is not connected yet. Draft #{draft_id} saved instead. "
        f"Preview: {text[:80]}..."
    )
