"""Social media tools — drafts only; posting requires approval."""
from typing import Optional

import db


PLATFORMS = ["LinkedIn", "X", "Instagram", "TikTok/Reel"]


def generate_social_draft(
    platform: str,
    topic: str,
    workspace: dict,
    profile: dict,
) -> str:
    """Safe: generate platform-specific draft."""
    tone = profile.get("writing_tone", "authentic, concise")
    ws = workspace.get("name", "project")
    mode = workspace.get("mode", "")

    if platform == "LinkedIn":
        return f"""🚀 {topic}

Working on **{ws}** ({mode}).

Key progress:
• [Win 1]
• [Win 2]
• Next: {workspace.get('current_priority', 'TBD')}

What would you do differently?

#{ws.replace(' ', '')} #buildinpublic

—
Tone: {tone}
"""

    if platform == "X":
        return f"""{topic}

{ws} update → [one-liner]

Thread 🧵
1/ [hook]
2/ [detail]
3/ CTA

#{ws.replace(' ', '')}
"""

    if platform == "Instagram":
        return f"""Caption — {ws}

{topic}

✨ Slide 1: Hook
✨ Slide 2: Problem
✨ Slide 3: Solution / progress
✨ Slide 4: CTA

Hashtags: #{ws.replace(' ', '')} #creator
"""

    # TikTok/Reel
    return f"""[REEL SCRIPT] {ws} — {topic}

HOOK (0-3s): "Stop scrolling if you care about {topic.lower()}"

BODY (3-45s):
- Show: [visual]
- Say: progress on {ws}
- Payoff: {workspace.get('current_priority', 'next step')}

CTA: Follow for part 2

On-screen text: {topic[:40]}
"""

    return f"Draft for {platform}: {topic}\n\nProject: {ws}\n"


def request_post_social(
    platform: str,
    content: str,
    workspace_id: Optional[int] = None,
) -> int:
    from approvals import request_approval

    return request_approval(
        action_type="post_social",
        title=f"Post to {platform}",
        reason="Publishing to social media requires explicit approval.",
        risk_level="High",
        target=platform,
        exact_payload={"platform": platform, "content": content},
        workspace_id=workspace_id,
    )


def execute_post_social_placeholder(payload: dict) -> tuple[bool, str]:
    import db as db_mod
    content = payload.get("content", "")
    platform = payload.get("platform", "social")
    draft_id = db_mod.save_draft(
        "social",
        content,
        payload.get("workspace_id"),
        platform=platform,
        title=f"{platform} post (not connected)",
        metadata={"status": "post_not_connected"},
    )
    return False, (
        f"Posting is not connected yet. Draft #{draft_id} saved for {platform}."
    )
