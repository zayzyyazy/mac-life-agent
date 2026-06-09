"""Claude Code prompt generation."""
from prompts.templates import CLAUDE_CODE_TEMPLATE


def generate_claude_code_prompt(
    task: str,
    workspace: dict,
    profile: dict,
) -> str:
    """Safe: generate a high-quality Claude Code prompt (text only)."""
    folder = workspace.get("folder_path", "(set workspace folder)")
    mode = workspace.get("mode", "Building")
    goals = workspace.get("goals", "")
    priority = workspace.get("current_priority", "")
    name = profile.get("name", "User")
    background = profile.get("background", "")

    constraints = [
        "Local-first Mac Life Agent project conventions",
        "Minimize scope — smallest correct change",
        "No hidden automation; approval for writes/sends/runs",
        "Beginner-readable Python",
        "No Docker / microservices",
    ]

    deliverables = [
        f"Complete: {task}",
        "List files changed",
        "How to verify locally",
        "Stop when tests/manual checks pass",
    ]

    files_hint = _suggest_files_for_mode(mode)
    commands = _suggest_commands_for_mode(mode)
    verification = [
        "Run streamlit app if UI touched",
        "Confirm no approval bypass for risky actions",
        "Check audit log entry created for actions",
    ]

    return CLAUDE_CODE_TEMPLATE.format(
        task=task,
        workspace_name=workspace.get("name", "Workspace"),
        mode=mode,
        folder=folder,
        goals=goals,
        priority=priority,
        user_name=name,
        background=background,
        constraints="\n".join(f"- {c}" for c in constraints),
        deliverables="\n".join(f"- {d}" for d in deliverables),
        files_to_edit="\n".join(f"- {f}" for f in files_hint),
        commands_to_run="\n".join(f"- `{c}`" for c in commands),
        verification_steps="\n".join(f"- {v}" for v in verification),
        stop_condition=f"Stop when '{task}' is done and user can verify without errors.",
    )


def _suggest_files_for_mode(mode: str) -> list[str]:
    base = ["app.py", "agent.py", "db.py"]
    by_mode = {
        "Building": ["tools/file_tools.py", "tools/claude_tools.py"],
        "Uni": ["prompts/templates.py", "drafts in app"],
        "Work": ["tools/email_tools.py"],
        "Research": ["prompts/system_prompts.py"],
        "Social": ["tools/social_tools.py"],
        "Communications": ["tools/email_tools.py", "tools/telegram_tools.py"],
    }
    return base + by_mode.get(mode, [])


def _suggest_commands_for_mode(mode: str) -> list[str]:
    return [
        "cd mac-life-agent && source .venv/bin/activate",
        "streamlit run app.py",
        "python3 -c \"import db; db.init_db()\"",
    ]
