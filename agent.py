"""Agent logic: context-aware suggestions and chat responses."""
import json
import os
import re
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

import db
from config import (
    CHAT_APPROVAL_ACTION_TYPES,
    CHAT_HISTORY_MAX_MESSAGES,
    FILE_PREVIEW_MAX_CHARS,
    MAX_RECENT_ACTIONS_IN_PROMPT,
    MAX_WORKSPACE_FILES_IN_PROMPT,
    OPENAI_ENV_VAR,
    OPENAI_FILE_DRAFT_TIMEOUT_SEC,
    OPENAI_MODEL,
)
from prompts.system_prompts import (
    build_agent_context,
    build_chat_system_prompt,
    get_mode_suggestions,
)
from prompts.templates import FALLBACK_CHAT_REPLY
from tools import claude_tools, email_tools, file_tools, social_tools, telegram_tools
from tools.safety import is_command_allowed, is_command_blocked

load_dotenv()

# Safe draft actions (save to drafts table — no approval card)
_DRAFT_ACTION_TYPES = {
    "draft_email",
    "draft_telegram",
    "draft_social",
    "claude_prompt",
    "create_draft",
    "make_checklist",
    "ask_clarifying_question",
}

_VALID_ACTION_TYPES = {
    "inspect_file", "summarize_file", "propose_edit", "terminal_command",
    "create_file", "edit_file", "create_draft", "make_checklist",
    "ask_clarifying_question", "draft_email", "draft_telegram",
    "draft_social", "claude_prompt", "create_patch_plan", "create_coding_task", "none",
}


def chat_history_key(workspace: Optional[dict]) -> str:
    """Session key: history per workspace id + mode."""
    if not workspace:
        return "chat_global_none"
    return f"chat_{workspace.get('id', 0)}_{workspace.get('mode', 'Personal')}"


def action_requires_approval(action_type: str) -> bool:
    if action_type == "propose_edit":
        return True
    return action_type in CHAT_APPROVAL_ACTION_TYPES


def normalize_suggested_action(item: dict, workspace: Optional[dict]) -> Optional[dict]:
    """Normalize one LLM/heuristic action card for UI."""
    if not isinstance(item, dict):
        return None
    action_type = (item.get("action_type") or "none").strip()
    if action_type not in _VALID_ACTION_TYPES:
        action_type = "none"

    payload = item.get("exact_payload")
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            payload = {"raw": payload}
    if not isinstance(payload, dict):
        payload = {}

    folder = (workspace or {}).get("folder_path", "") or "."

    if action_type == "terminal_command":
        cmd = payload.get("command", item.get("target", ""))
        if is_command_blocked(cmd)[0] or not is_command_allowed(cmd)[0]:
            return None
        payload.setdefault("command", cmd)
        payload.setdefault("working_directory", payload.get("working_directory", folder))

    if action_type in ("inspect_file", "summarize_file", "propose_edit", "edit_file", "create_file"):
        rel = payload.get("path") or item.get("target", "")
        if rel and workspace and workspace.get("folder_path"):
            try:
                payload["path"] = file_tools.resolve_workspace_file_path(
                    workspace["folder_path"], rel
                ) if not str(rel).startswith("/") else rel
            except ValueError:
                return None

    risk = item.get("risk_level", "Medium")
    if risk not in ("Low", "Medium", "High"):
        risk = "Medium"

    approval_needed = item.get("approval_needed")
    if approval_needed is None:
        approval_needed = action_requires_approval(action_type)

    return {
        "title": item.get("title") or action_type.replace("_", " ").title(),
        "action_type": action_type,
        "risk_level": risk,
        "why_useful": item.get("why_useful") or item.get("reason") or "",
        "reason": item.get("reason") or "",
        "approval_needed": bool(approval_needed),
        "target": item.get("target") or payload.get("path", ""),
        "exact_payload": payload,
    }


def refresh_suggestions_for_workspace(workspace_id: int) -> list[dict]:
    """
    Generate mode-based suggestions and store in DB.
    Safe operation — no approval required.
    """
    workspace = db.get_workspace(workspace_id)
    if not workspace:
        return []

    profile = db.get_user_profile()
    templates = get_mode_suggestions(workspace["mode"])

    created = []
    for item in templates:
        sid = db.add_suggestion(
            workspace_id=workspace_id,
            title=item["title"],
            description=item["description"],
            suggestion_type=item.get("type", "general"),
        )
        created.append({"id": sid, **item})

    db.log_action(
        action_type="suggestions_generated",
        message=f"Generated {len(created)} suggestions for {workspace['name']}",
        workspace_id=workspace_id,
    )
    return created


def handle_suggestion_action(
    workspace_id: int,
    suggestion_type: str,
    user_input: str = "",
) -> dict:
    """
    Process a suggestion click — may create drafts (safe) or approval requests.
    Returns dict with keys: kind, content, approval_id, draft_id, message
    """
    workspace = db.get_workspace(workspace_id)
    profile = db.get_user_profile()
    if not workspace:
        return {"kind": "error", "message": "Workspace not found"}

    mode = workspace["mode"]
    folder = workspace.get("folder_path", "")

    # Building / file inspection
    if suggestion_type in ("inspect_project", "inspect_files"):
        if not folder:
            return {"kind": "message", "message": "Set a workspace folder path first."}
        listing = file_tools.list_workspace_files(folder)
        return {"kind": "listing", "content": listing}

    if suggestion_type == "claude_code_prompt":
        prompt = claude_tools.generate_claude_code_prompt(
            task=user_input or workspace.get("current_priority", "Continue project"),
            workspace=workspace,
            profile=profile,
        )
        draft_id = db.save_draft(
            draft_type="claude_code",
            content=prompt,
            workspace_id=workspace_id,
            title="Claude Code Prompt",
        )
        return {"kind": "draft", "content": prompt, "draft_id": draft_id}

    if suggestion_type in ("draft_email", "draft_email_work", "draft_email_comm"):
        draft = email_tools.generate_email_draft(
            purpose=user_input or suggestion_type,
            workspace=workspace,
            profile=profile,
        )
        draft_id = db.save_draft(
            draft_type="email",
            content=draft["body"],
            workspace_id=workspace_id,
            title=draft["subject"],
            metadata={"subject": draft["subject"], "to": draft.get("to", "")},
        )
        return {"kind": "draft", "content": draft["body"], "draft_id": draft_id}

    if suggestion_type in ("draft_telegram", "draft_telegram_comm"):
        text = telegram_tools.generate_telegram_draft(
            purpose=user_input or "Update",
            workspace=workspace,
            profile=profile,
        )
        draft_id = db.save_draft(
            draft_type="telegram",
            content=text,
            workspace_id=workspace_id,
            title="Telegram Draft",
        )
        return {"kind": "draft", "content": text, "draft_id": draft_id}

    if suggestion_type.startswith("social_") or suggestion_type in (
        "linkedin_post", "x_post", "reel_script", "content_calendar",
        "progress_to_content",
    ):
        platform = _platform_from_suggestion(suggestion_type)
        text = social_tools.generate_social_draft(
            platform=platform,
            topic=user_input or workspace.get("description", "Project update"),
            workspace=workspace,
            profile=profile,
        )
        draft_id = db.save_draft(
            draft_type="social",
            content=text,
            workspace_id=workspace_id,
            platform=platform,
            title=f"{platform} Draft",
        )
        return {"kind": "draft", "content": text, "draft_id": draft_id}

    if suggestion_type == "create_readme":
        content = _generate_markdown_doc("README", workspace, profile)
        from approvals import request_approval
        aid = request_approval(
            action_type="create_file",
            title=f"Create README in {workspace['name']}",
            reason="Creates a new README.md in the workspace folder.",
            risk_level="Medium",
            target=str(folder) + "/README.md" if folder else "README.md",
            exact_payload={
                "path": f"{folder}/README.md" if folder else "README.md",
                "content": content,
            },
            workspace_id=workspace_id,
        )
        return {
            "kind": "approval",
            "message": "README ready — approve in Approval Center to create file.",
            "content": content,
            "approval_id": aid,
        }

    if suggestion_type == "create_roadmap":
        content = _generate_markdown_doc("ROADMAP", workspace, profile)
        from approvals import request_approval
        aid = request_approval(
            action_type="create_file",
            title=f"Create ROADMAP in {workspace['name']}",
            reason="Creates ROADMAP.md in the workspace folder.",
            risk_level="Medium",
            target=f"{folder}/ROADMAP.md" if folder else "ROADMAP.md",
            exact_payload={
                "path": f"{folder}/ROADMAP.md" if folder else "ROADMAP.md",
                "content": content,
            },
            workspace_id=workspace_id,
        )
        return {
            "kind": "approval",
            "message": "Roadmap ready — approve to create file.",
            "content": content,
            "approval_id": aid,
        }

    # Default: generate a text artifact (safe draft)
    context = build_agent_context(workspace, profile)
    body = _generate_text_artifact(suggestion_type, context, user_input)
    draft_id = db.save_draft(
        draft_type="artifact",
        content=body,
        workspace_id=workspace_id,
        title=suggestion_type.replace("_", " ").title(),
    )
    return {"kind": "draft", "content": body, "draft_id": draft_id}


def get_openai_api_key() -> str:
    """
    Active OpenAI key: Settings UI (SQLite) first, then OPENAI_API_KEY env fallback.
    Respects openai_enabled toggle when set to 0. Never log the key.
    """
    settings = db.get_api_settings()
    if settings.get("openai_enabled") == 0:
        return ""
    db_key = (settings.get("openai_api_key") or "").strip()
    if db_key:
        return db_key
    return os.environ.get(OPENAI_ENV_VAR, "").strip()


def gather_workspace_files_summary(active_workspace: Optional[dict]) -> str:
    """Short read-only file list for chat context."""
    if not active_workspace or not active_workspace.get("folder_path"):
        return "(no workspace folder configured)"
    folder = active_workspace["folder_path"]
    root_path = Path(folder).expanduser()
    if not root_path.exists():
        return f"(folder not found: {folder})"

    lines = []
    count = 0
    for p in sorted(root_path.rglob("*")):
        if count >= MAX_WORKSPACE_FILES_IN_PROMPT:
            lines.append(f"... truncated at {MAX_WORKSPACE_FILES_IN_PROMPT} entries")
            break
        if p.name.startswith(".") and p.name not in (".env.example",):
            continue
        rel = p.relative_to(root_path)
        prefix = "dir" if p.is_dir() else "file"
        lines.append(f"{prefix}: {rel}")
        count += 1
    return "\n".join(lines) if lines else "(empty folder)"


def gather_recent_actions_summary(recent_actions: list[dict]) -> str:
    if not recent_actions:
        return "(no recent actions)"
    lines = []
    for a in recent_actions[:MAX_RECENT_ACTIONS_IN_PROMPT]:
        ok = "ok" if a.get("success") else "fail"
        lines.append(
            f"- [{a.get('created_at', '')}] {a.get('action_type')}: "
            f"{(a.get('message') or '')[:80]} ({ok})"
        )
    return "\n".join(lines)


def get_git_status_summary(folder_path: str) -> str:
    """Read-only git status via allowlisted command (not executed — subprocess for summary only)."""
    if not folder_path:
        return "(no folder)"
    from tools.safety import run_subprocess_safe
    ok, out = run_subprocess_safe("git status", cwd=folder_path, timeout=15)
    if ok:
        return out[:1500]
    return f"(git status unavailable: {out[:200]})"


def build_workspace_snapshot(
    workspace: Optional[dict],
    selected_file: str = "",
    selected_preview: str = "",
    recent_actions: Optional[list] = None,
) -> dict:
    """Compact context for Agent Chat sidebar panel."""
    folder = workspace.get("folder_path", "") if workspace else ""
    llm_mode = "openai" if get_openai_api_key() else "template"
    return {
        "folder": folder or "(not set)",
        "git_status": get_git_status_summary(folder) if folder else "(n/a)",
        "recent_files": gather_workspace_files_summary(workspace)[:800],
        "recent_actions": gather_recent_actions_summary(recent_actions or []),
        "selected_file": selected_file or "(none)",
        "selected_preview_len": len(selected_preview) if selected_preview else 0,
        "llm_mode": llm_mode,
        "model": OPENAI_MODEL if llm_mode == "openai" else "local-template",
        "workspace_name": workspace.get("name") if workspace else "(none)",
        "mode": workspace.get("mode") if workspace else "(none)",
    }


def get_selected_file_preview(
    workspace: Optional[dict],
    relative_path: str,
) -> tuple[bool, str]:
    if not workspace or not relative_path:
        return False, "No file selected"
    folder = workspace.get("folder_path", "")
    if not folder:
        return False, "Workspace has no folder path"
    try:
        full = file_tools.resolve_workspace_file_path(folder, relative_path)
    except ValueError as e:
        return False, str(e)
    return file_tools.read_chat_file_preview(full, workspace_folder=folder)


def build_file_task_message(task: str, relative_path: str, preview: str) -> str:
    """User message for quick file buttons."""
    return (
        f"Task: {task}\n"
        f"File: {relative_path}\n\n"
        f"File preview (read-only, do not invent beyond this):\n```\n{preview}\n```"
    )


def generate_agent_response(
    user_message: str,
    active_workspace: Optional[dict],
    user_profile: dict,
    workspace_files: str,
    recent_actions: list[dict],
    chat_history: Optional[list] = None,
    selected_file: str = "",
    file_preview: str = "",
    git_status: str = "",
) -> dict:
    """
    LLM-powered chat with structured output.
    Returns: reply, suggested_actions, source, model, warning.
    Never executes tools.
    """
    empty = {
        "reply": "Ask me something about your active workspace, drafts, or approvals.",
        "suggested_actions": [],
        "source": "fallback",
        "model": "local-template",
        "warning": None,
    }
    if not user_message.strip():
        return empty

    api_key = get_openai_api_key()
    if api_key and active_workspace:
        result = _call_openai_chat(
            user_message,
            active_workspace,
            user_profile,
            workspace_files,
            recent_actions,
            chat_history=chat_history or [],
            selected_file=selected_file,
            file_preview=file_preview,
            git_status=git_status,
        )
        if result:
            return result

    return _fallback_agent_response(
        user_message,
        active_workspace,
        user_profile,
        workspace_files,
        recent_actions,
        selected_file=selected_file,
        file_preview=file_preview,
    )


def _call_openai_chat(
    user_message: str,
    workspace: dict,
    profile: dict,
    workspace_files: str,
    recent_actions: list[dict],
    chat_history: Optional[list] = None,
    selected_file: str = "",
    file_preview: str = "",
    git_status: str = "",
) -> Optional[dict]:
    api_key = get_openai_api_key()
    if not api_key:
        return None

    try:
        from openai import OpenAI
    except ImportError:
        return {
            "reply": "OpenAI package not installed. Run: pip install openai",
            "suggested_actions": [],
            "source": "fallback",
            "warning": "Install the openai package to enable LLM chat.",
        }

    system = build_chat_system_prompt(workspace["mode"], profile, workspace)
    user_content = _build_chat_user_payload(
        user_message,
        workspace_files,
        gather_recent_actions_summary(recent_actions),
        selected_file=selected_file,
        file_preview=file_preview,
        git_status=git_status,
    )

    messages = [{"role": "system", "content": system}]
    for turn in (chat_history or [])[-CHAT_HISTORY_MAX_MESSAGES:]:
        role = turn.get("role")
        if role not in ("user", "assistant"):
            continue
        content = (turn.get("content") or "")[:6000]
        if not content.strip():
            continue
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_content})

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.4,
        )
        raw = response.choices[0].message.content or "{}"
        parsed = _parse_llm_json(raw)
        parsed["source"] = "openai"
        parsed["model"] = OPENAI_MODEL
        parsed["warning"] = None
        parsed["suggested_actions"] = _sanitize_suggested_actions(
            parsed.get("suggested_actions", []),
            workspace,
            user_message=user_message,
        )
        db.log_action(
            action_type="agent_chat_openai",
            message="Agent chat response generated",
            workspace_id=workspace.get("id"),
        )
        return parsed
    except Exception as e:
        err = str(e)
        if "api_key" in err.lower() or "authentication" in err.lower():
            err = "OpenAI authentication failed. Check your API key."
        fallback = _fallback_agent_response(
            user_message,
            workspace,
            profile,
            workspace_files,
            recent_actions,
        )
        fallback["warning"] = f"OpenAI unavailable: {err}"
        return fallback


def _build_chat_user_payload(
    user_message: str,
    workspace_files: str,
    recent_summary: str,
    selected_file: str = "",
    file_preview: str = "",
    git_status: str = "",
) -> str:
    file_section = ""
    if selected_file:
        if file_preview:
            file_section = f"""
Selected file: {selected_file}
Preview (max {FILE_PREVIEW_MAX_CHARS} chars, do not invent beyond this):
```
{file_preview}
```
"""
        else:
            file_section = f"\nSelected file: {selected_file} (preview not loaded)\n"

    git_section = f"\nGit status summary:\n{git_status}\n" if git_status else ""

    return f"""User message:
{user_message}
{file_section}
Workspace files (read-only listing):
{workspace_files}
{git_section}
Recent audit actions:
{recent_summary}
"""


def _parse_llm_json(raw: str) -> dict:
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence:
        text = fence.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {
            "reply": raw,
            "suggested_actions": [],
        }
    if "reply" not in data:
        data["reply"] = raw
    if "suggested_actions" not in data:
        data["suggested_actions"] = []
    return data


def _sanitize_suggested_actions(
    actions: list, workspace: Optional[dict], user_message: str = ""
) -> list[dict]:
    """Validate and normalize LLM proposals; drop unsafe items."""
    clean = []
    for item in actions[:4]:
        normalized = normalize_suggested_action(item, workspace)
        if normalized:
            clean.append(normalized)
    if user_message:
        clean = _enrich_coding_task_action(user_message, workspace, clean)
        clean = _enrich_patch_plan_action(user_message, workspace, clean)
    return clean


def _enrich_coding_task_action(
    user_message: str,
    workspace: Optional[dict],
    actions: list[dict],
) -> list[dict]:
    """Broad build/fix/code requests get Coding Mission Control handoff."""
    if not workspace or not workspace.get("folder_path"):
        return actions
    from services.coding_orchestrator import looks_like_coding_request
    if not looks_like_coding_request(user_message):
        return actions
    if any(a.get("action_type") == "create_coding_task" for a in actions):
        return actions
    task_action = normalize_suggested_action({
        "title": "Route coding task (Mission Control)",
        "action_type": "create_coding_task",
        "risk_level": "Low",
        "why_useful": "Pick tool, get copy-ready prompts, approval-gated launches.",
        "reason": "No direct execution — opens Coding Mission Control.",
        "approval_needed": False,
        "target": workspace.get("folder_path", ""),
        "exact_payload": {
            "user_request": user_message,
            "task_type": "Feature",
            "preferred_tool": "Auto",
        },
    }, workspace)
    if task_action:
        return [task_action] + actions[:3]
    return actions


def _enrich_patch_plan_action(
    user_message: str,
    workspace: Optional[dict],
    actions: list[dict],
) -> list[dict]:
    """Broad multi-file requests get a patch plan action instead of single-file propose_edit."""
    if not workspace or not workspace.get("folder_path"):
        return actions
    from services.patch_plans import looks_like_multi_file_request
    if not looks_like_multi_file_request(user_message):
        return actions
    filtered = [a for a in actions if a.get("action_type") != "propose_edit"]
    plan = normalize_suggested_action({
        "title": "Create multi-file patch plan",
        "action_type": "create_patch_plan",
        "risk_level": "Medium",
        "why_useful": "Plan changes per file; each file gets its own draft and approval.",
        "reason": "No batch apply — split into separate patch drafts.",
        "approval_needed": False,
        "target": workspace.get("folder_path", ""),
        "exact_payload": {"user_request": user_message},
    }, workspace)
    if plan:
        return [plan] + filtered[:3]
    return filtered


def _fallback_agent_response(
    user_message: str,
    active_workspace: Optional[dict],
    user_profile: dict,
    workspace_files: str,
    recent_actions: list[dict],
    selected_file: str = "",
    file_preview: str = "",
) -> dict:
    """Local template mode when no API key or API failure."""
    profile = user_profile or db.get_user_profile()
    suggested = _heuristic_suggested_actions(
        user_message, active_workspace, selected_file, file_preview
    )
    suggested = _enrich_coding_task_action(user_message, active_workspace, suggested)
    suggested = _enrich_patch_plan_action(user_message, active_workspace, suggested)

    if not active_workspace:
        return {
            "reply": (
                "Select a workspace in the sidebar. I can help with suggestions, "
                "drafts, Claude Code prompts, and file actions (always via Approval Center).\n\n"
                "Set **OPENAI_API_KEY** in your environment or Settings for richer answers."
            ),
            "suggested_actions": suggested,
            "source": "fallback",
            "model": "local-template",
            "warning": "No OpenAI API key — using local template mode.",
        }

    ctx = build_agent_context(active_workspace, profile)
    lower = user_message.lower()
    hint = (
        "Set OPENAI_API_KEY (env) or add a key in Settings for full LLM responses."
    )
    if "approval" in lower or "pending" in lower:
        count = db.count_pending_approvals()
        hint = f"You have {count} pending approval(s). Open Approval Center."

    bullets = "\n".join(
        f"- **{a['title']}** ({a['action_type']}, {a['risk_level']}, "
        f"approval={'yes' if a.get('approval_needed') else 'no'})"
        for a in suggested
    ) or "- Open **Suggestions** for mode-specific cards"

    file_ctx = ""
    if selected_file and file_preview:
        file_ctx = f"**Selected file:** `{selected_file}` (preview loaded, {len(file_preview)} chars)"
    elif selected_file:
        file_ctx = f"**Selected file:** `{selected_file}`"

    reply = FALLBACK_CHAT_REPLY.format(
        workspace_name=active_workspace["name"],
        mode=active_workspace["mode"],
        context_summary=ctx,
        file_context=file_ctx,
        user_message=user_message,
        hint=hint,
        suggested_bullets=bullets,
    )

    warning = None
    if not get_openai_api_key():
        warning = "No OpenAI API key — using local template mode."

    return {
        "reply": reply,
        "suggested_actions": suggested,
        "source": "fallback",
        "model": "local-template",
        "warning": warning,
    }


def _heuristic_suggested_actions(
    user_message: str,
    workspace: Optional[dict],
    selected_file: str = "",
    file_preview: str = "",
) -> list[dict]:
    """Rule-based action proposals for fallback mode."""
    if not workspace:
        return []

    lower = user_message.lower()
    folder = workspace.get("folder_path", "") or ""
    actions = []

    if selected_file and file_preview:
        if any(w in lower for w in ("summarize", "summary")):
            actions.append({
                "title": f"Summarize {selected_file}",
                "action_type": "summarize_file",
                "risk_level": "Low",
                "why_useful": "Produces a summary draft after you approve.",
                "reason": "Read file and save summary draft (approval required).",
                "approval_needed": True,
                "target": selected_file,
                "exact_payload": {"path": selected_file, "task": "summarize"},
            })
        if any(w in lower for w in ("bug", "fix", "issue")):
            actions.append({
                "title": f"Review {selected_file} for issues",
                "action_type": "inspect_file",
                "risk_level": "Low",
                "why_useful": "Saves an inspection notes draft.",
                "reason": "Analyze file for possible bugs (approval to save notes).",
                "approval_needed": True,
                "target": selected_file,
                "exact_payload": {"path": selected_file, "task": "find_bugs"},
            })

    if any(w in lower for w in ("readme", "read me")):
        actions.append({
            "title": "Create README.md",
            "action_type": "create_file",
            "risk_level": "Medium",
            "why_useful": "Documents the project for you and collaborators.",
            "reason": "Add project README in workspace folder.",
            "approval_needed": True,
            "target": f"{folder}/README.md" if folder else "README.md",
            "exact_payload": {
                "path": f"{folder}/README.md" if folder else "README.md",
                "content": _generate_markdown_doc("README", workspace, db.get_user_profile()),
            },
        })
    if any(w in lower for w in ("git status", "status", "terminal")):
        actions.append({
            "title": "Run git status",
            "action_type": "terminal_command",
            "risk_level": "High",
            "why_useful": "See what changed in git before editing.",
            "reason": "Check repository status (requires approval).",
            "approval_needed": True,
            "target": folder or ".",
            "exact_payload": {
                "command": "git status",
                "working_directory": folder or ".",
            },
        })
    if "checklist" in lower or "tasks" in lower:
        actions.append({
            "title": "Make checklist",
            "action_type": "make_checklist",
            "risk_level": "Low",
            "why_useful": "Break work into clear steps.",
            "reason": "Save a task checklist draft.",
            "approval_needed": False,
            "target": "checklist",
            "exact_payload": {
                "title": "Task checklist",
                "items": ["Step 1", "Step 2", "Step 3"],
            },
        })
    if "email" in lower:
        actions.append({
            "title": "Draft email",
            "action_type": "draft_email",
            "risk_level": "Low",
            "why_useful": "Prepare message before any send approval.",
            "reason": "Safe draft — sending still needs separate approval.",
            "approval_needed": False,
            "target": "draft",
            "exact_payload": {"subject": "Update", "body": "(edit in Email Drafts)"},
        })
    if any(w in lower for w in ("claude", "code prompt")):
        actions.append({
            "title": "Claude Code prompt",
            "action_type": "claude_prompt",
            "risk_level": "Low",
            "why_useful": "Hand off a structured task to Claude Code.",
            "reason": "Generate a Claude Code task prompt.",
            "approval_needed": False,
            "target": "claude_code",
            "exact_payload": {"task": user_message[:500]},
        })
    normalized = []
    for a in actions[:4]:
        n = normalize_suggested_action(a, workspace)
        if n:
            normalized.append(n)
    return normalized


def apply_suggested_action(
    action: dict,
    workspace_id: Optional[int],
) -> dict:
    """
    Create approval card or save draft from a suggested action.
    Does NOT execute write/run/send/post directly.
    """
    action_type = action.get("action_type", "none")
    if action_type == "none":
        return {"ok": False, "message": "No action to apply."}

    workspace = db.get_workspace(workspace_id) if workspace_id else None
    profile = db.get_user_profile()
    payload = action.get("exact_payload") or {}
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError:
            payload = {}

    if action_type in _DRAFT_ACTION_TYPES:
        return _apply_draft_action(action_type, payload, workspace, profile, workspace_id, action)

    if action_type == "propose_edit":
        return _apply_patch_proposal_from_chat(action, payload, workspace, workspace_id)

    if action_type == "create_patch_plan":
        return _apply_patch_plan_from_chat(action, payload, workspace, workspace_id)

    if action_type == "create_coding_task":
        return _apply_coding_task_from_chat(action, payload, workspace, workspace_id)

    if action_type in ("create_file", "edit_file"):
        return _apply_file_approval(action_type, action, payload, workspace_id)

    if action_type == "terminal_command":
        return _apply_terminal_approval(action, payload, workspace_id)

    if action_type in ("summarize_file", "inspect_file"):
        return _apply_file_read_approval(action_type, action, payload, workspace_id, workspace)

    return {"ok": False, "message": f"Unsupported action type: {action_type}"}


def _apply_coding_task_from_chat(
    action: dict,
    payload: dict,
    workspace: Optional[dict],
    workspace_id: Optional[int],
) -> dict:
    """Create routed coding task for Mission Control — no external launches."""
    from services.coding_orchestrator import create_and_route_task

    if not workspace or not workspace_id:
        return {"ok": False, "message": "No workspace selected."}
    user_request = payload.get("user_request") or action.get("reason") or ""
    if not user_request.strip():
        return {"ok": False, "message": "No coding request text."}
    result = create_and_route_task(
        workspace,
        title=payload.get("title") or user_request[:80],
        user_request=user_request,
        task_type=payload.get("task_type", "Feature"),
        preferred_tool=payload.get("preferred_tool", "Auto"),
    )
    if not result.get("ok"):
        return {"ok": False, "message": result.get("message", "Failed")}
    return {
        "ok": True,
        "message": result.get("message") or f"Coding task #{result['task_id']} ready.",
        "coding_task_id": result["task_id"],
        "open_coding_mission_control": True,
    }


def _apply_patch_plan_from_chat(
    action: dict,
    payload: dict,
    workspace: Optional[dict],
    workspace_id: Optional[int],
) -> dict:
    """Save multi-file patch plan — no drafts until user splits on Patch Plans page."""
    from services.patch_plans import create_plan_from_chat

    if not workspace or not workspace_id:
        return {"ok": False, "message": "No workspace selected."}
    user_request = payload.get("user_request") or action.get("reason") or ""
    if not user_request.strip():
        return {"ok": False, "message": "No request text for patch plan."}
    result = create_plan_from_chat(user_request, workspace, workspace_id)
    if not result.get("ok"):
        return {"ok": False, "message": result.get("message", "Failed")}
    return {
        "ok": True,
        "message": result["message"],
        "patch_plan_id": result.get("patch_plan_id"),
        "open_patch_plan": True,
    }


def _apply_patch_proposal_from_chat(
    action: dict,
    payload: dict,
    workspace: Optional[dict],
    workspace_id: Optional[int],
) -> dict:
    """Save patch draft for Patch Review — never direct file write or approval."""
    from services.patch_drafts import create_draft_from_chat

    if not workspace:
        return {"ok": False, "message": "No workspace selected."}

    target = payload.get("path") or action.get("target", "")
    if not target:
        return {"ok": False, "message": "No target file for patch."}

    user_request = payload.get("task") or action.get("reason") or "Apply suggested edits"
    result = create_draft_from_chat(user_request, target, workspace, workspace_id)
    if not result.get("ok"):
        return {"ok": False, "message": result.get("message", "Failed")}
    return {
        "ok": True,
        "message": result["message"],
        "patch_draft_id": result.get("patch_draft_id"),
        "open_patch_review": True,
    }


def _apply_file_read_approval(
    action_type: str,
    action: dict,
    payload: dict,
    workspace_id: Optional[int],
    workspace: Optional[dict],
) -> dict:
    from approvals import request_approval

    path = payload.get("path") or action.get("target", "")
    if workspace and workspace.get("folder_path") and path and not str(path).startswith("/"):
        try:
            path = file_tools.resolve_workspace_file_path(workspace["folder_path"], path)
        except ValueError as e:
            return {"ok": False, "message": str(e)}

    payload = {**payload, "path": path, "task": payload.get("task", action_type)}
    aid = request_approval(
        action_type=action_type,
        title=action.get("title") or f"{action_type}: {path}",
        reason=action.get("reason") or "Proposed from Agent Chat.",
        risk_level=action.get("risk_level", "Low"),
        target=path,
        exact_payload=payload,
        workspace_id=workspace_id,
    )
    return {
        "ok": True,
        "message": f"Approval card #{aid} created. Approve to generate draft from file.",
        "approval_id": aid,
    }


def execute_chat_file_approval(
    action_type: str,
    payload: dict,
    workspace_id: Optional[int],
) -> tuple[bool, str]:
    """
    Run after user approves summarize_file / inspect_file / make_checklist.
    Reads file with safe preview rules only; saves a draft (never edits the file).
    """
    path = payload.get("path", "")
    task = payload.get("task", action_type)
    ws = db.get_workspace(workspace_id) if workspace_id else None
    folder = ws.get("folder_path", "") if ws else ""
    profile = db.get_user_profile()

    if action_type == "make_checklist":
        title = payload.get("title", "Checklist")
        items = payload.get("items", [])
        body = f"# {title}\n\n" + "\n".join(f"- [ ] {i}" for i in items)
        draft_id = db.save_draft("artifact", body, workspace_id, title=title)
        return True, f"Checklist saved as draft #{draft_id}"

    if action_type not in ("summarize_file", "inspect_file"):
        return False, f"Unsupported file action: {action_type}"

    if not path:
        return False, "Missing file path"

    if folder and not Path(path).is_absolute():
        try:
            path = file_tools.resolve_workspace_file_path(folder, path)
        except ValueError as e:
            return False, str(e)

    # Blocked paths / secrets / binaries — enforced in read_chat_file_preview
    ok, content = file_tools.read_chat_file_preview(path, workspace_folder=folder)
    if not ok:
        return False, content

    filename = Path(path).name
    body, title, source_note = _build_file_analysis_draft(
        action_type, path, filename, content, task, profile
    )

    draft_id = db.save_draft(
        "artifact",
        body,
        workspace_id,
        title=title,
        metadata={"source": source_note, "path": path, "action_type": action_type},
    )
    db.log_action(
        action_type=f"{action_type}_draft",
        message=f"Draft saved: {title} ({source_note})",
        workspace_id=workspace_id,
    )
    return True, f"Saved draft #{draft_id} — {title}. ({source_note})"


def _build_file_analysis_draft(
    action_type: str,
    path: str,
    filename: str,
    content: str,
    task: str,
    profile: dict,
) -> tuple[str, str, str]:
    """
    Returns (body, draft_title, source_note).
    Tries OpenAI when key exists; otherwise local template.
    """
    ai_ok, ai_body, ai_err = _openai_file_draft(action_type, filename, content, task, profile)
    if ai_ok and ai_body:
        if action_type == "summarize_file":
            title = f"AI file summary: {filename}"
        else:
            title = f"AI file inspection: {filename}"
        return ai_body, title, "generated with OpenAI"

    if action_type == "summarize_file":
        body = _template_file_summary(path, content, task)
        title = f"File summary: {filename}"
    else:
        body = _template_file_inspection(path, content, task)
        title = f"File inspection: {filename}"

    if ai_err:
        body += f"\n\n---\n*OpenAI unavailable: {ai_err}. Showing local template.*"
        return body, title, f"local template (OpenAI: {ai_err})"
    return body, title, "local template (no API key)"


def _openai_file_draft(
    action_type: str,
    filename: str,
    content: str,
    task: str,
    profile: dict,
) -> tuple[bool, str, str]:
    """
    Call OpenAI with safe file preview only.
    Returns (success, markdown_body, error_message_for_fallback).
    Never logs API keys.
    """
    api_key = get_openai_api_key()
    if not api_key:
        return False, "", "no API key"

    try:
        from openai import OpenAI
    except ImportError:
        return False, "", "openai package not installed"

    if action_type == "summarize_file":
        instruction = (
            "Write a clear, beginner-friendly summary of the file below. "
            "Use only information from the provided content. "
            "Do not invent functions, paths, or behavior not shown. "
            "Use markdown with: Overview, Key points, Possible next steps."
        )
    else:
        instruction = (
            "Review the file below for possible bugs, risks, and improvements. "
            "Use only the provided content — do not invent code. "
            "Beginner-friendly markdown with: Quick checks (checkboxes), "
            "Findings, Suggested fixes (proposals only — no execution)."
        )

    tone = profile.get("writing_tone", "clear and helpful")
    user_name = profile.get("name", "User")

    system = (
        "You are Mac Life Agent helping a local user understand their project files. "
        "You must NOT suggest running commands or editing files automatically. "
        "Only analyze the text provided. Never repeat or guess secrets, API keys, or .env values. "
        f"Tone: {tone}. User: {user_name}."
    )
    user_msg = (
        f"Task: {task}\n"
        f"File: {filename}\n\n"
        f"{instruction}\n\n"
        f"--- FILE PREVIEW (max {FILE_PREVIEW_MAX_CHARS} chars) ---\n"
        f"{content}\n"
        f"--- END PREVIEW ---"
    )

    try:
        client = OpenAI(api_key=api_key, timeout=OPENAI_FILE_DRAFT_TIMEOUT_SEC)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
            temperature=0.3,
        )
        body = (response.choices[0].message.content or "").strip()
        if not body:
            return False, "", "empty response from OpenAI"
        return True, body, ""
    except Exception as e:
        return False, "", _friendly_openai_error(e)


def _friendly_openai_error(exc: Exception) -> str:
    """User-safe error string (no secrets)."""
    name = type(exc).__name__
    msg = str(exc).lower()
    if "timeout" in name.lower() or "timeout" in msg:
        return f"request timed out after {OPENAI_FILE_DRAFT_TIMEOUT_SEC}s"
    if "authentication" in msg or "api_key" in msg or "401" in msg:
        return "authentication failed — check your API key"
    if "rate" in msg or "429" in msg:
        return "rate limit reached — try again shortly"
    if "connection" in msg or "network" in msg:
        return "connection error — check your network"
    return f"{name}: unable to reach OpenAI"


def _template_file_summary(path: str, content: str, task: str) -> str:
    preview = content[:3000]
    return f"""# File summary — {Path(path).name}

**Task:** {task}

## Overview
(Summary based on file preview — refine in Agent Chat with OpenAI for deeper analysis.)

## Preview excerpt
```
{preview}
```

## Suggested follow-ups
1. Review edge cases
2. Add tests if code file
3. Propose small edits via Approval Center only
"""


def _template_file_inspection(path: str, content: str, task: str) -> str:
    lines = content.splitlines()
    return f"""# Inspection notes — {Path(path).name}

**Task:** {task}
**Lines:** {len(lines)}

## Quick checks
- [ ] Logic / flow readable
- [ ] Error handling present
- [ ] No obvious hardcoded secrets
- [ ] Naming consistent

## Notes
Review the file preview and mark issues manually. For AI-assisted review, use Agent Chat with OPENAI_API_KEY.

## Preview (first 2000 chars)
```
{content[:2000]}
```
"""


def _apply_file_approval(
    action_type: str,
    action: dict,
    payload: dict,
    workspace_id: Optional[int],
) -> dict:
    from approvals import request_approval

    path = payload.get("path") or action.get("target", "")
    if not path:
        return {"ok": False, "message": "Missing file path in payload."}

    approval_type = "create_file" if action_type == "create_file" else "edit_file"
    aid = request_approval(
        action_type=approval_type,
        title=action.get("title") or f"{approval_type}: {path}",
        reason=action.get("reason") or "Proposed from Agent Chat.",
        risk_level=action.get("risk_level", "Medium"),
        target=path,
        exact_payload={"path": path, "content": payload.get("content", "")},
        workspace_id=workspace_id,
    )
    return {
        "ok": True,
        "message": f"Approval card #{aid} created. Review in Approval Center.",
        "approval_id": aid,
    }


def _apply_terminal_approval(
    action: dict,
    payload: dict,
    workspace_id: Optional[int],
) -> dict:
    cmd = payload.get("command", "")
    cwd = payload.get("working_directory", ".")
    if not cmd:
        return {"ok": False, "message": "Missing command in payload."}

    ok, msg, aid = terminal_tools.propose_terminal_command(
        cmd, cwd, workspace_id=workspace_id
    )
    if not ok:
        return {"ok": False, "message": msg}
    return {
        "ok": True,
        "message": msg,
        "approval_id": aid,
    }


def _apply_draft_action(
    action_type: str,
    payload: dict,
    workspace: Optional[dict],
    profile: dict,
    workspace_id: Optional[int],
    action: Optional[dict] = None,
) -> dict:
    ws = workspace or {}

    if action_type == "create_draft":
        content = payload.get("content", "")
        title = payload.get("title") or (action.get("title") if action else "Draft")
        draft_id = db.save_draft(
            payload.get("draft_type", "artifact"),
            content,
            workspace_id,
            title=title,
        )
        return {"ok": True, "message": f"Draft saved (#{draft_id}).", "draft_id": draft_id}

    if action_type == "make_checklist":
        title = payload.get("title", "Checklist")
        items = payload.get("items", [])
        body = f"# {title}\n\n" + "\n".join(f"- [ ] {i}" for i in items)
        draft_id = db.save_draft("artifact", body, workspace_id, title=title)
        return {"ok": True, "message": f"Checklist saved (#{draft_id}).", "draft_id": draft_id}

    if action_type == "ask_clarifying_question":
        questions = payload.get("questions", [])
        body = "## Clarifying questions\n\n" + "\n".join(
            f"{i + 1}. {q}" for i, q in enumerate(questions)
        )
        draft_id = db.save_draft("artifact", body, workspace_id, title="Questions")
        return {"ok": True, "message": "Questions saved as draft.", "draft_id": draft_id}

    if action_type == "draft_email":
        draft = email_tools.generate_email_draft(
            payload.get("subject", "message"),
            ws,
            profile,
        )
        if payload.get("body"):
            draft["body"] = payload["body"]
        if payload.get("subject"):
            draft["subject"] = payload["subject"]
        draft_id = db.save_draft(
            "email", draft["body"], workspace_id,
            title=draft["subject"],
            metadata={"subject": draft["subject"], "to": payload.get("to", "")},
        )
        return {"ok": True, "message": "Email draft saved.", "draft_id": draft_id}

    if action_type == "draft_telegram":
        text = payload.get("text") or telegram_tools.generate_telegram_draft(
            "chat", ws, profile
        )
        draft_id = db.save_draft("telegram", text, workspace_id, title="Telegram")
        return {"ok": True, "message": "Telegram draft saved.", "draft_id": draft_id}

    if action_type == "draft_social":
        platform = payload.get("platform", "LinkedIn")
        content = payload.get("content") or social_tools.generate_social_draft(
            platform, payload.get("topic", "update"), ws, profile
        )
        draft_id = db.save_draft(
            "social", content, workspace_id, platform=platform, title=f"{platform} draft"
        )
        return {"ok": True, "message": "Social draft saved.", "draft_id": draft_id}

    if action_type == "claude_prompt":
        task = payload.get("task", ws.get("current_priority", "Continue work"))
        prompt = claude_tools.generate_claude_code_prompt(task, ws, profile)
        draft_id = db.save_draft("claude_code", prompt, workspace_id, title="Claude Code")
        return {"ok": True, "message": "Claude Code prompt saved.", "draft_id": draft_id}

    return {"ok": False, "message": "Unknown draft type."}


def chat_response(
    message: str,
    workspace_id: Optional[int] = None,
) -> str:
    """Backward-compatible text-only chat (uses generate_agent_response)."""
    workspace = db.get_workspace(workspace_id) if workspace_id else None
    profile = db.get_user_profile()
    files = gather_workspace_files_summary(workspace)
    logs = db.list_action_logs(limit=MAX_RECENT_ACTIONS_IN_PROMPT)
    result = generate_agent_response(message, workspace, profile, files, logs)
    return result.get("reply", "")


def _platform_from_suggestion(suggestion_type: str) -> str:
    mapping = {
        "social_linkedin": "LinkedIn",
        "linkedin_post": "LinkedIn",
        "social_x": "X",
        "x_post": "X",
        "social_instagram": "Instagram",
        "reel_script": "TikTok/Reel",
        "content_calendar": "Multi-platform",
        "progress_to_content": "LinkedIn",
    }
    return mapping.get(suggestion_type, "LinkedIn")


def _generate_markdown_doc(doc_type: str, workspace: dict, profile: dict) -> str:
    name = workspace.get("name", "Project")
    goals = workspace.get("goals", "")
    priority = workspace.get("current_priority", "")
    user = profile.get("name", "User")
    if doc_type == "README":
        return f"""# {name}

{workspace.get('description', 'Project description.')}

## Goals
{goals or '—'}

## Current priority
{priority or '—'}

## Getting started
1. Review workspace folder
2. Run approved terminal commands from Terminal Queue
3. Use Mac Life Agent suggestions for next steps

---
*Generated for {user} by Mac Life Agent*
"""
    return f"""# {name} — Roadmap

## Now
- {priority or 'Define current priority'}

## Next
- {goals or 'Add goals in workspace settings'}

## Later
- Review and iterate

---
*Generated by Mac Life Agent*
"""


def _generate_text_artifact(suggestion_type: str, context: str, user_input: str) -> str:
    title = suggestion_type.replace("_", " ").title()
    return f"""# {title}

## Context
{context}

## Your notes
{user_input or '(add details in chat or suggestion form)'}

## Output (MVP template)

Use this outline and fill in with your materials:

1. **Summary** — key points
2. **Structure** — sections or steps
3. **Next actions** — 3 concrete tasks
4. **Review** — what to verify before shipping

---
*Template generated locally — connect an LLM API in Settings for richer output.*
"""
