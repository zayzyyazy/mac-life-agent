"""Coding approval context, copy helpers, task↔approval sync, audit."""
import json
from typing import Optional

import db
from config import CODING_APPROVAL_ACTION_TYPES

CODING_APPROVAL_TYPES = frozenset(CODING_APPROVAL_ACTION_TYPES)


def is_coding_approval(action_type: str) -> bool:
    return action_type in CODING_APPROVAL_TYPES


def parse_approval_payload(approval: dict) -> dict:
    raw = approval.get("exact_payload") or "{}"
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def cd_command_for_repo(repo_path: str) -> str:
    if not repo_path:
        return ""
    return f'cd "{repo_path}"'


def build_coding_context_from_task(
    task: dict,
    workspace: Optional[dict] = None,
    route_reason: str = "",
) -> dict:
    """Snapshot for approval payload and UI cards."""
    repo = ""
    if workspace:
        repo = workspace.get("folder_path", "") or ""
    meta = parse_task_metadata(task)
    if not route_reason:
        route_reason = meta.get("route_reason", "")
    return {
        "coding_task_id": task.get("id"),
        "task_title": task.get("title", ""),
        "selected_tool": task.get("selected_tool", ""),
        "task_type": task.get("task_type", ""),
        "repo_path": repo,
        "generated_prompt": task.get("generated_prompt", ""),
        "launch_command": task.get("launch_command", ""),
        "route_reason": route_reason,
        "cd_command": cd_command_for_repo(repo),
    }


def enrich_approval_payload(
    base_payload: dict,
    task: Optional[dict],
    workspace: Optional[dict],
    route_reason: str = "",
) -> dict:
    out = dict(base_payload)
    if task:
        ctx = build_coding_context_from_task(task, workspace, route_reason=route_reason)
        out["coding_task_id"] = task.get("id")
        out["coding_context"] = ctx
        for key in (
            "task_title", "selected_tool", "task_type", "repo_path",
            "generated_prompt", "launch_command", "route_reason", "cd_command",
        ):
            if ctx.get(key) is not None:
                out.setdefault(key, ctx[key])
    return out


def resolve_coding_approval_display(approval: dict) -> dict:
    """
    Merge approval payload + live coding_task for Approval Center UI.
    """
    payload = parse_approval_payload(approval)
    ctx = payload.get("coding_context") or {}
    task_id = payload.get("coding_task_id") or ctx.get("coding_task_id")
    task = db.get_coding_task(task_id) if task_id else None

    repo = (
        payload.get("repo_path")
        or ctx.get("repo_path")
        or approval.get("target", "")
    )
    prompt = (
        (task.get("generated_prompt") if task else None)
        or ctx.get("generated_prompt")
        or payload.get("generated_prompt")
        or payload.get("prompt", "")
    )
    launch = (
        (task.get("launch_command") if task else None)
        or ctx.get("launch_command")
        or payload.get("launch_command", "")
    )
    meta = parse_task_metadata(task) if task else {}
    patch_plan_id = (
        meta.get("patch_plan_id")
        or payload.get("patch_plan_id")
        or ctx.get("patch_plan_id")
    )
    plan_stats = None
    if patch_plan_id:
        from services.patch_plans import get_patch_plan_stats
        plan_stats = get_patch_plan_stats(int(patch_plan_id))

    return {
        "coding_task_id": task_id,
        "task": task,
        "task_missing": bool(task_id) and not task,
        "task_title": (
            (task.get("title") if task else None)
            or ctx.get("task_title")
            or payload.get("task_title")
            or approval.get("title", "")
        ),
        "selected_tool": (
            (task.get("selected_tool") if task else None)
            or ctx.get("selected_tool")
            or payload.get("selected_tool", "")
        ),
        "task_type": (
            (task.get("task_type") if task else None)
            or ctx.get("task_type")
            or payload.get("task_type", "")
        ),
        "repo_path": repo,
        "generated_prompt": prompt,
        "launch_command": launch,
        "route_reason": ctx.get("route_reason") or payload.get("route_reason") or meta.get("route_reason", ""),
        "cd_command": ctx.get("cd_command") or cd_command_for_repo(repo),
        "approval_status": approval.get("status", ""),
        "risk_level": approval.get("risk_level", "Medium"),
        "task_status": task.get("status") if task else "",
        "result_summary": (task.get("result_summary") if task else "") or "",
        "related_approval_ids": meta.get("approval_ids", []),
        "patch_plan_id": int(patch_plan_id) if patch_plan_id else None,
        "patch_plan_stats": plan_stats,
    }


def parse_task_metadata(task: Optional[dict]) -> dict:
    if not task:
        return {}
    raw = task.get("result_summary") or ""
    if not raw:
        return {}
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    if raw.startswith("Route:"):
        return {"route_reason": raw[6:].strip()}
    return {"note": raw}


def get_patch_plan_id_from_task(task: Optional[dict]) -> Optional[int]:
    if not task:
        return None
    meta = parse_task_metadata(task)
    pid = meta.get("patch_plan_id")
    return int(pid) if pid is not None else None


def find_coding_task_for_plan(
    plan_id: int,
    workspace_id: Optional[int] = None,
) -> Optional[dict]:
    """Reverse lookup: coding task whose metadata references this plan."""
    for task in db.list_coding_tasks(workspace_id=workspace_id, limit=200):
        if get_patch_plan_id_from_task(task) == plan_id:
            return task
    return None


def link_patch_plan_to_coding_task(
    task_id: int,
    plan_id: int,
    approval_id: Optional[int] = None,
    workspace_id: Optional[int] = None,
) -> None:
    """Persist plan↔task link in coding_task result_summary JSON."""
    merge_task_metadata(task_id, {
        "patch_plan_id": plan_id,
        "patch_plan_linked_approval_id": approval_id,
    })
    db.update_coding_task(task_id, {"status": "patch_plan_created"})
    log_coding_audit(
        "coding_task_patch_plan_linked",
        f"Task #{task_id} linked to patch plan #{plan_id}"
        + (f" (approval #{approval_id})" if approval_id else ""),
        workspace_id=workspace_id,
        approval_id=approval_id,
    )


def merge_task_metadata(task_id: int, patch: dict) -> None:
    task = db.get_coding_task(task_id)
    if not task:
        return
    meta = parse_task_metadata(task)
    meta.update(patch)
    db.update_coding_task(task_id, {"result_summary": json.dumps(meta)})


def register_approval_on_task(task_id: int, approval_id: int) -> None:
    task = db.get_coding_task(task_id)
    if not task:
        return
    meta = parse_task_metadata(task)
    ids = list(meta.get("approval_ids") or [])
    if approval_id not in ids:
        ids.append(approval_id)
    meta["approval_ids"] = ids
    meta["last_approval_id"] = approval_id
    db.update_coding_task(task_id, {
        "result_summary": json.dumps(meta),
        "status": "awaiting_approval",
    })


def list_approvals_for_coding_task(task_id: int) -> list[dict]:
    pattern = f'%"coding_task_id": {task_id}%'
    pattern2 = f'%"coding_task_id":{task_id}%'
    with db.get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM approval_actions
            WHERE exact_payload LIKE ? OR exact_payload LIKE ?
            ORDER BY created_at DESC
            """,
            (pattern, pattern2),
        ).fetchall()
    return [dict(r) for r in rows]


def log_coding_audit(
    action_type: str,
    message: str,
    workspace_id: Optional[int] = None,
    approval_id: Optional[int] = None,
    success: bool = True,
) -> None:
    db.log_action(
        action_type=action_type,
        message=message,
        workspace_id=workspace_id,
        approval_id=approval_id,
        success=success,
    )


def log_prompt_copied(
    source: str,
    workspace_id: Optional[int] = None,
    task_id: Optional[int] = None,
    approval_id: Optional[int] = None,
) -> None:
    log_coding_audit(
        "coding_prompt_copied",
        f"Prompt copied ({source})"
        + (f" · task #{task_id}" if task_id else "")
        + (f" · approval #{approval_id}" if approval_id else ""),
        workspace_id=workspace_id,
        approval_id=approval_id,
    )


def status_for_approval_execute(action_type: str, success: bool) -> str:
    if not success:
        return "failed"
    mapping = {
        "open_app": "launched",
        "open_folder_in_cursor": "launched",
        "open_terminal_in_repo": "launched",
        "run_codex_task": "codex_prompt_saved",
        "create_patch_plan": "patch_plan_created",
        "run_terminal": "launched",
    }
    return mapping.get(action_type, "launched")


def sync_coding_task_on_approval_execute(
    approval: dict,
    success: bool,
    message: str,
) -> None:
    """Update coding_task after approval execution."""
    payload = parse_approval_payload(approval)
    task_id = payload.get("coding_task_id")
    if not task_id:
        ctx = payload.get("coding_context") or {}
        task_id = ctx.get("coding_task_id")
    if not task_id:
        return

    action_type = approval.get("action_type", "")
    new_status = status_for_approval_execute(action_type, success)
    meta = parse_task_metadata(db.get_coding_task(task_id))
    meta["last_execute_message"] = (message or "")[:500]
    meta["last_approval_id"] = approval.get("id")

    plan_id = payload.get("patch_plan_id")
    if plan_id is None and success and action_type == "create_patch_plan":
        import re
        m = re.search(r"plan #(\d+)", message or "", re.IGNORECASE)
        if m:
            plan_id = int(m.group(1))
    if plan_id is not None:
        meta["patch_plan_id"] = int(plan_id)

    db.update_coding_task(task_id, {
        "status": new_status,
        "result_summary": json.dumps(meta),
    })
    log_coding_audit(
        "coding_task_status_changed",
        f"Task #{task_id} → {new_status} (approval #{approval.get('id')} {action_type})",
        workspace_id=approval.get("workspace_id"),
        approval_id=approval.get("id"),
        success=success,
    )


def sync_coding_task_on_approval_approved(approval: dict) -> None:
    """Mark task approved when card is approved (before/during execute)."""
    payload = parse_approval_payload(approval)
    task_id = payload.get("coding_task_id") or (payload.get("coding_context") or {}).get("coding_task_id")
    if not task_id:
        return
    task = db.get_coding_task(task_id)
    if not task:
        return
    if task.get("status") in ("launched", "patch_plan_created", "codex_prompt_saved", "failed"):
        return
    db.update_coding_task(task_id, {"status": "approved"})
    log_coding_audit(
        "coding_task_status_changed",
        f"Task #{task_id} → approved (approval #{approval.get('id')})",
        workspace_id=approval.get("workspace_id"),
        approval_id=approval.get("id"),
    )
