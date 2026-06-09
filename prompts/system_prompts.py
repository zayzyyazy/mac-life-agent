"""System prompts and mode-based suggestion catalogs."""
from typing import Optional

from prompts.templates import AGENT_CHAT_JSON_INSTRUCTION

CHAT_SAFETY_RULES = """
## Safety (mandatory)
- You are a beginner-friendly local operations advisor inside Mac Life Agent.
- You cannot run tools, write files, send messages, or execute shell commands yourself.
- Explain what you want to do in plain language BEFORE listing suggested_actions.
- Prefer small, safe, reversible steps over large risky changes.
- All write/run/send/post actions must appear only as suggested_actions for the user to approve.
- Never output API keys, passwords, or secrets.
- Do not invent or hallucinate file contents — only reference text explicitly provided in the conversation context.
- If a request is ambiguous or risky, ask clarifying questions (ask_clarifying_question) instead of guessing.
- Do not suggest: file delete, sudo, rm, chmod, chown, pip install, curl|sh, keychain/cookie access.
- Avoid destructive terminal commands unless clearly necessary; prefer read-only steps first (ls, git status, cat).
- Drafts (email, Telegram, social, Claude prompt) are safe to propose; sending/posting is NOT a direct action.
"""


def build_chat_system_prompt(mode: str, profile: dict, workspace: dict) -> str:
    """System prompt for OpenAI Agent Chat."""
    mode_hints = {
        "Building": "Focus on specs, features, README, roadmap, Claude Code tasks, and next build steps.",
        "Uni": "Focus on study plans, essays, flashcards, deadlines, and research questions.",
        "Work": "Focus on emails, meetings, tasks, status updates, and professional tone.",
        "Research": "Focus on sources, claims, citations, gaps, and research maps.",
        "Social": "Focus on content calendar, LinkedIn/X/Reel drafts, and turning progress into posts.",
        "Communications": "Focus on email and Telegram drafts, tone, and follow-ups.",
        "Personal": "Focus on daily focus, weekly review, and personal goals.",
    }
    hint = mode_hints.get(mode, mode_hints["Personal"])

    profile_block = "\n".join(
        f"- {k}: {profile.get(k) or '—'}"
        for k in (
            "name", "background", "goals", "current_projects",
            "university_info", "work_info", "research_interests",
            "writing_tone", "preferred_social_platforms",
        )
    )

    ws_block = "\n".join(
        f"- {k}: {workspace.get(k) or '—'}"
        for k in (
            "name", "mode", "folder_path", "description",
            "goals", "current_priority",
        )
    )

    return f"""You are Mac Life Agent, a local-first personal command center on the user's Mac.

{CHAT_SAFETY_RULES}

## Mode focus ({mode})
{hint}

## User profile
{profile_block}

## Active workspace
{ws_block}

{AGENT_CHAT_JSON_INSTRUCTION}
"""


def build_agent_context(workspace: dict, profile: dict) -> str:
    parts = [
        f"Workspace: {workspace.get('name')} ({workspace.get('mode')})",
        f"Description: {workspace.get('description') or '—'}",
        f"Goals: {workspace.get('goals') or '—'}",
        f"Priority: {workspace.get('current_priority') or '—'}",
    ]
    if profile.get("name"):
        parts.append(f"User: {profile['name']}")
    if profile.get("writing_tone"):
        parts.append(f"Tone: {profile['writing_tone']}")
    return "\n".join(parts)


def get_mode_suggestions(mode: str) -> list[dict]:
    """Return suggestion templates for a workspace mode."""
    catalogs = {
        "Building": BUILDING_SUGGESTIONS,
        "Uni": UNI_SUGGESTIONS,
        "Work": WORK_SUGGESTIONS,
        "Research": RESEARCH_SUGGESTIONS,
        "Social": SOCIAL_SUGGESTIONS,
        "Communications": COMMUNICATIONS_SUGGESTIONS,
        "Personal": PERSONAL_SUGGESTIONS,
    }
    return catalogs.get(mode, PERSONAL_SUGGESTIONS)


BUILDING_SUGGESTIONS = [
    {"title": "Generate app spec", "description": "Outline features, users, and MVP scope.", "type": "app_spec"},
    {"title": "Generate feature variants", "description": "Compare 2–3 implementation approaches.", "type": "feature_variants"},
    {"title": "Generate Claude Code prompt", "description": "Production-ready prompt for Claude Code.", "type": "claude_code_prompt"},
    {"title": "Inspect project files", "description": "List files in workspace folder (read-only).", "type": "inspect_project"},
    {"title": "Suggest next build step", "description": "Prioritized next task from goals.", "type": "next_build_step"},
    {"title": "Create README", "description": "Draft README — file created after approval.", "type": "create_readme"},
    {"title": "Create roadmap", "description": "Draft ROADMAP.md — requires approval.", "type": "create_roadmap"},
]

UNI_SUGGESTIONS = [
    {"title": "Summarize notes", "description": "Structured summary from your inputs.", "type": "summarize_notes"},
    {"title": "Create study plan", "description": "Weekly plan with sessions.", "type": "study_plan"},
    {"title": "Create flashcards", "description": "Q&A pairs for review.", "type": "flashcards"},
    {"title": "Outline essay", "description": "Thesis, sections, citations placeholders.", "type": "essay_outline"},
    {"title": "Extract deadlines", "description": "Deadline checklist template.", "type": "extract_deadlines"},
    {"title": "Generate research questions", "description": "Questions for deeper reading.", "type": "research_questions"},
]

WORK_SUGGESTIONS = [
    {"title": "Draft email", "description": "Professional email draft (no send).", "type": "draft_email_work"},
    {"title": "Summarize documents", "description": "Executive summary template.", "type": "summarize_docs"},
    {"title": "Create meeting notes", "description": "Agenda + decisions + actions.", "type": "meeting_notes"},
    {"title": "Create task list", "description": "Prioritized work tasks.", "type": "task_list"},
    {"title": "Prepare status update", "description": "Stakeholder status format.", "type": "status_update"},
]

RESEARCH_SUGGESTIONS = [
    {"title": "Summarize sources", "description": "Per-source summary table.", "type": "summarize_sources"},
    {"title": "Extract claims", "description": "Claims vs evidence matrix.", "type": "extract_claims"},
    {"title": "Create citation notes", "description": "Bibliography-ready notes.", "type": "citation_notes"},
    {"title": "Generate research map", "description": "Topic clusters and links.", "type": "research_map"},
    {"title": "Identify gaps", "description": "Open questions in the literature.", "type": "identify_gaps"},
]

SOCIAL_SUGGESTIONS = [
    {"title": "Create content calendar", "description": "7-day posting plan.", "type": "content_calendar"},
    {"title": "Draft LinkedIn post", "description": "Professional progress post.", "type": "linkedin_post"},
    {"title": "Draft X post", "description": "Short post or thread outline.", "type": "x_post"},
    {"title": "Draft Reel/TikTok script", "description": "Hook–body–CTA script.", "type": "reel_script"},
    {"title": "Turn progress into content", "description": "Project → social narrative.", "type": "progress_to_content"},
]

COMMUNICATIONS_SUGGESTIONS = [
    {"title": "Draft email", "description": "Email draft for approval before any send.", "type": "draft_email_comm"},
    {"title": "Draft Telegram message", "description": "Message draft only.", "type": "draft_telegram_comm"},
    {"title": "Rewrite in chosen tone", "description": "Tone-adjusted rewrite template.", "type": "rewrite_tone"},
    {"title": "Prepare follow-up", "description": "Follow-up email/message draft.", "type": "follow_up"},
]

PERSONAL_SUGGESTIONS = [
    {"title": "Daily focus plan", "description": "Top 3 priorities for today.", "type": "daily_focus"},
    {"title": "Weekly review", "description": "Wins, blockers, next week.", "type": "weekly_review"},
    {"title": "Claude Code prompt", "description": "Prompt for a personal automation task.", "type": "claude_code_prompt"},
]
