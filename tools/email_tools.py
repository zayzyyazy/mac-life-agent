"""Email tools — MVP drafts only; send requires approval."""
from typing import Optional

import db


def generate_email_draft(
    purpose: str,
    workspace: dict,
    profile: dict,
) -> dict:
    """Safe: generate email draft without sending."""
    name = profile.get("name", "")
    tone = profile.get("writing_tone", "professional and clear")
    sig = profile.get("email_signature", "")
    ws_name = workspace.get("name", "project")
    subject = f"Re: {ws_name} — {purpose.replace('_', ' ').title()}"

    body = f"""Hi,

I'm writing regarding {ws_name} ({workspace.get('mode', '')} workspace).

{purpose.replace('_', ' ').title()}:
- Priority: {workspace.get('current_priority', 'TBD')}
- Goals: {workspace.get('goals', 'See workspace notes')}

[Add your main message here.]

Best regards,
{name}

{sig}
"""
    return {
        "subject": subject,
        "to": "",
        "body": body.strip(),
        "tone": tone,
    }


def request_send_email(
    to: str,
    subject: str,
    body: str,
    workspace_id: Optional[int] = None,
) -> int:
    """Create approval for send — not executed in MVP without API."""
    from approvals import request_approval

    return request_approval(
        action_type="send_email",
        title=f"Send email: {subject[:50]}",
        reason="Sending email requires explicit approval. MVP logs intent only.",
        risk_level="High",
        target=to,
        exact_payload={"to": to, "subject": subject, "body": body},
        workspace_id=workspace_id,
    )


def execute_send_email_placeholder(payload: dict) -> tuple[bool, str]:
    """
    MVP: Gmail API / SMTP not wired.
    Future: connect api_settings and send for real.
    """
    settings = db.get_api_settings()
    if settings.get("gmail_enabled"):
        return False, "Gmail flag set but API integration not implemented in MVP."

    body = payload.get("body", "")
    draft_id = db.save_draft(
        "email",
        body or f"(empty body)\nTo: {payload.get('to')}\nSubject: {payload.get('subject')}",
        payload.get("workspace_id"),
        title=payload.get("subject", "Email"),
        metadata={"to": payload.get("to", ""), "status": "send_not_connected"},
    )
    return False, (
        f"Sending is not connected yet. Draft #{draft_id} saved instead. "
        "Configure SMTP/Gmail in a future release to send for real."
    )
