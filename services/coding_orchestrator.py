"""High-level coding task orchestration — save, route, approvals (no auto-exec)."""
from typing import Optional

import db
from approvals import request_approval
from services.coding_approval_ux import (
    enrich_approval_payload,
    log_coding_audit,
    merge_task_metadata,
    register_approval_on_task,
)
from services.task_router import route_coding_task


def _coding_approval(
    action_type: str,
    title: str,
    reason: str,
    risk_level: str,
    target: str,
    payload: dict,
    workspace: dict,
    task: Optional[dict] = None,
    route_reason: str = "",
) -> int:
    ws_id = workspace.get("id")
    enriched = enrich_approval_payload(payload, task, workspace, route_reason=route_reason)
    aid = request_approval(
        action_type=action_type,
        title=title,
        reason=reason,
        risk_level=risk_level,
        target=target,
        exact_payload=enriched,
        workspace_id=ws_id,
    )
    tid = enriched.get("coding_task_id") or (task or {}).get("id")
    if tid:
        register_approval_on_task(tid, aid)
    log_coding_audit(
        "coding_approval_created",
        f"{action_type} approval #{aid}"
        + (f" for task #{tid}" if tid else ""),
        workspace_id=ws_id,
        approval_id=aid,
    )
    return aid


def create_and_route_task(
    workspace: dict,
    title: str,
    user_request: str,
    task_type: str,
    preferred_tool: str = "Auto",
) -> dict:
    """Create DB task, route, store prompt. Does not open apps."""
    ws_id = workspace.get("id")
    routed = route_coding_task(
        user_request, workspace, task_type=task_type,
        preferred_tool=preferred_tool, title=title,
    )
    if routed.get("error"):
        return {"ok": False, "message": routed["error"]}

    task_id = db.create_coding_task({
        "workspace_id": ws_id,
        "title": title[:200] or user_request[:80],
        "user_request": user_request,
        "selected_tool": routed["recommended_tool"],
        "task_type": task_type,
        "status": "prompt_ready",
        "generated_prompt": routed["generated_prompt"],
        "launch_command": routed.get("launch_command", ""),
    })

    merge_task_metadata(task_id, {"route_reason": routed.get("reason", "")})

    log_coding_audit(
        "coding_task_created",
        f"Task #{task_id} → {routed['recommended_tool']}",
        workspace_id=ws_id,
    )

    return {
        "ok": True,
        "message": (
            f"Coding task #{task_id} — recommended: "
            f"{routed.get('recommended_tool_name', routed['recommended_tool'])}"
        ),
        "task_id": task_id,
        "routed": routed,
    }


def refresh_task_route(task_id: int, workspace: dict, preferred_tool: str = "Auto") -> dict:
    task = db.get_coding_task(task_id)
    if not task:
        return {"ok": False, "message": "Task not found"}
    routed = route_coding_task(
        task.get("user_request", ""),
        workspace,
        task_type=task.get("task_type", "Feature"),
        preferred_tool=preferred_tool or task.get("selected_tool", "Auto"),
        title=task.get("title", ""),
    )
    if routed.get("error"):
        return {"ok": False, "message": routed["error"]}
    db.update_coding_task(task_id, {
        "selected_tool": routed["recommended_tool"],
        "generated_prompt": routed["generated_prompt"],
        "launch_command": routed.get("launch_command", ""),
        "status": "prompt_ready",
    })
    merge_task_metadata(task_id, {"route_reason": routed.get("reason", "")})
    return {"ok": True, "routed": routed, "task_id": task_id}


def request_open_cursor_approval(
    workspace: dict,
    repo_path: str,
    reason: str = "",
    task_id: Optional[int] = None,
) -> int:
    task = db.get_coding_task(task_id) if task_id else None
    from services.coding_approval_ux import parse_task_metadata
    route_reason = parse_task_metadata(task).get("route_reason", "") if task else ""
    return _coding_approval(
        "open_folder_in_cursor",
        f"Open Cursor: {workspace.get('name', 'repo')}",
        reason or "Opens the workspace repo in Cursor after you approve.",
        "Medium",
        repo_path,
        {"repo_path": repo_path, "app_name": "Cursor", "coding_task_id": task_id},
        workspace,
        task=task,
        route_reason=route_reason,
    )


def request_open_terminal_approval(
    workspace: dict,
    repo_path: str,
    shell_hint: str = "",
    task_id: Optional[int] = None,
) -> int:
    task = db.get_coding_task(task_id) if task_id else None
    from services.coding_approval_ux import parse_task_metadata
    route_reason = parse_task_metadata(task).get("route_reason", "") if task else ""
    return _coding_approval(
        "open_terminal_in_repo",
        f"Open Terminal in repo: {workspace.get('name', '')}",
        "Opens Terminal.app at the repo path (macOS).",
        "Medium",
        repo_path,
        {
            "repo_path": repo_path,
            "shell_hint": shell_hint,
            "coding_task_id": task_id,
        },
        workspace,
        task=task,
        route_reason=route_reason,
    )


def request_open_app_approval(
    workspace: dict,
    app_name: str,
    repo_path: str = "",
    task_id: Optional[int] = None,
) -> int:
    task = db.get_coding_task(task_id) if task_id else None
    return _coding_approval(
        "open_app",
        f"Open {app_name}",
        f"Launch {app_name} (no typing automation).",
        "Medium",
        repo_path or app_name,
        {
            "app_name": app_name,
            "repo_path": repo_path,
            "coding_task_id": task_id,
        },
        workspace,
        task=task,
    )


def request_codex_task_approval(
    workspace: dict,
    prompt: str,
    title: str,
    task_id: Optional[int] = None,
) -> int:
    task = db.get_coding_task(task_id) if task_id else None
    return _coding_approval(
        "run_codex_task",
        title or "Run Codex-style task",
        "Records task and confirms prompt copy (MVP: no external auto-run).",
        "Low",
        workspace.get("folder_path", ""),
        {"prompt": prompt, "generated_prompt": prompt, "coding_task_id": task_id},
        workspace,
        task=task,
    )


def request_patch_plan_from_task(
    workspace: dict,
    user_request: str,
    task_id: Optional[int] = None,
) -> int:
    task = db.get_coding_task(task_id) if task_id else None
    return _coding_approval(
        "create_patch_plan",
        "Create patch plan from coding task",
        "Generates a multi-file patch plan after approval (no direct writes).",
        "Medium",
        workspace.get("folder_path", ""),
        {"user_request": user_request, "coding_task_id": task_id},
        workspace,
        task=task,
    )


def request_queue_claude_command(
    workspace: dict,
    repo_path: str,
    task_id: Optional[int] = None,
    claude_command: str = "claude",
) -> tuple[bool, str, Optional[int]]:
    """
    Queue Claude Code CLI via terminal queue — does not run until approved.
    Uses run_terminal approval + existing safety allowlist.
    """
    from tools.terminal_tools import propose_terminal_command

    task = db.get_coding_task(task_id) if task_id else None
    blocked_msg = None
    from tools.safety import is_command_allowed, is_command_blocked
    blocked, reason = is_command_blocked(claude_command)
    if blocked:
        return False, reason, None
    allowed, allow_reason = is_command_allowed(claude_command)
    if not allowed:
        return False, allow_reason, None

    ok, msg, aid = propose_terminal_command(
        claude_command.strip(),
        repo_path,
        workspace_id=workspace.get("id"),
    )
    if not ok or not aid:
        return False, msg or "Failed to queue command", None

    payload = enrich_approval_payload(
        {
            "command": claude_command,
            "working_directory": repo_path,
            "coding_task_id": task_id,
            "claude_queued": True,
        },
        task,
        workspace,
    )
    db.update_approval_payload(aid, payload)

    if task_id:
        register_approval_on_task(task_id, aid)
        merge_task_metadata(task_id, {"claude_queue_approval_id": aid})

    log_coding_audit(
        "coding_claude_queued",
        f"Claude command queued approval #{aid}: {claude_command}",
        workspace_id=workspace.get("id"),
        approval_id=aid,
    )
    return True, f"Terminal approval #{aid} queued — approve in Approval Center to run.", aid


def looks_like_coding_request(user_message: str) -> bool:
    lower = user_message.lower()
    keywords = (
        "build", "fix", "bug", "refactor", "implement", "code", "feature",
        "component", "api", "test", "debug", "cursor", "claude", "patch",
        "deploy", "ui", "layout", "function", "class", "module",
    )
    return any(k in lower for k in keywords)
