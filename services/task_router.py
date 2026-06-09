"""Route coding tasks to tools and generate prompts (no execution)."""
from typing import Optional

from services.coding_prompts import generate_prompt_for_tool
from services.coding_tools import get_tool_recommendation, list_coding_tools, tool_type_from_preference
from services.repo_profiler import get_or_profile_workspace


def route_coding_task(
    user_request: str,
    workspace: dict,
    task_type: str = "Feature",
    preferred_tool: str = "Auto",
    title: str = "",
) -> dict:
    """
    Input: request, workspace, optional preference.
    Output: recommended_tool, task_type, reason, generated_prompt, launch_command.
    """
    if not user_request.strip():
        return {"error": "Empty request"}

    repo_profile = get_or_profile_workspace(workspace)
    if repo_profile.get("error"):
        return {"error": repo_profile["error"]}

    tools = list_coding_tools()
    pref_type = tool_type_from_preference(preferred_tool)

    if pref_type == "auto":
        rec = get_tool_recommendation(task_type, repo_profile)
        tool_type = rec["tool_type"]
        reason = rec["reason"]
    else:
        tool_type = pref_type
        rec = get_tool_recommendation(task_type, repo_profile)
        reason = f"User selected {preferred_tool}. {rec.get('reason', '')}"

    # Keyword overrides
    lower = user_request.lower()
    if pref_type == "auto":
        if any(w in lower for w in ("patch", "dry-run", "diff", "small edit", "one file")):
            tool_type = "patch_engine"
            reason = "Patch-only / small controlled edit → Internal Patch Engine."
        elif any(w in lower for w in ("terminal", "debug", "pytest", "test fail", "shell")):
            tool_type = "claude_code"
            reason = "Terminal/debug/testing → Claude Code."
        elif any(w in lower for w in ("review", "plan", "architect", "codex")):
            tool_type = "openai_codex"
            reason = "Planning/review → OpenAI/Codex-style prompt."
        elif any(w in lower for w in ("ui", "layout", "component", "streamlit", "css")):
            tool_type = "cursor"
            reason = "UI/component work → Cursor."

    tool_row = next((t for t in tools if t.get("tool_type") == tool_type), None)
    tool_name = tool_row.get("name") if tool_row else tool_type.replace("_", " ").title()

    prompt = generate_prompt_for_tool(
        tool_type,
        user_request,
        workspace,
        repo_profile=repo_profile,
        task_type=task_type,
        title=title,
    )

    launch_command = _build_launch_command(
        tool_type, workspace, repo_profile, tool_row
    )

    return {
        "recommended_tool": tool_type,
        "recommended_tool_name": tool_name,
        "task_type": task_type,
        "reason": reason,
        "generated_prompt": prompt,
        "launch_command": launch_command,
        "repo_profile": repo_profile,
        "user_choice_required": pref_type == "auto" and tool_type == "cursor",
    }


def _build_launch_command(
    tool_type: str,
    workspace: dict,
    repo_profile: dict,
    tool_row: Optional[dict],
) -> str:
    repo = repo_profile.get("repo_path") or workspace.get("folder_path", "")
    if not repo:
        return ""

    if tool_type == "cursor":
        if tool_row and tool_row.get("launch_command"):
            base = tool_row["launch_command"].strip()
            if base.startswith("open"):
                return f'{base} "{repo}"'
            return f'cursor "{repo}"'
        return f'open -a "Cursor" "{repo}"'

    if tool_type == "claude_code":
        return f'cd "{repo}" && claude'

    if tool_type == "terminal":
        return f'cd "{repo}" && $SHELL'

    if tool_type == "patch_engine":
        return "# Use Patch Review / Patch Plans in Mac Life Agent UI"

    if tool_type == "openai_codex":
        return "# Paste generated prompt into Agent Chat or OpenAI — no auto-run"

    return ""
