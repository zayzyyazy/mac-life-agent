"""Approval card creation and execution after user approval."""
import json
from pathlib import Path
from typing import Any, Optional

import db
from tools import file_tools, terminal_tools
from tools.email_tools import execute_send_email_placeholder
from tools.social_tools import execute_post_social_placeholder
from tools.telegram_tools import execute_send_telegram_placeholder


def request_approval(
    action_type: str,
    title: str,
    reason: str,
    risk_level: str = "Medium",
    target: str = "",
    exact_payload: Any = None,
    workspace_id: Optional[int] = None,
) -> int:
    """
    Create a pending approval card. Does NOT execute the action.
    Returns approval id.
    """
    approval_id = db.create_approval({
        "workspace_id": workspace_id,
        "action_type": action_type,
        "title": title,
        "reason": reason,
        "risk_level": risk_level,
        "target": target,
        "exact_payload": exact_payload or {},
    })
    db.log_action(
        action_type="approval_requested",
        message=f"Approval requested: {title}",
        workspace_id=workspace_id,
        approval_id=approval_id,
    )
    return approval_id


def _parse_payload(approval: dict) -> dict:
    raw = approval.get("exact_payload") or "{}"
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def approve_once(approval_id: int) -> tuple[bool, str]:
    """Mark approved and execute the action once."""
    approval = db.get_approval(approval_id)
    if not approval:
        return False, "Approval not found"
    if approval["status"] != "pending":
        return False, f"Cannot approve: status is {approval['status']}"

    db.update_approval_status(approval_id, "approved")
    _sync_patch_draft_on_approve(approval)
    _sync_coding_task_on_approve(approval)
    success, message = execute_approved_action(approval_id)
    return success, message


def _sync_coding_task_on_approve(approval: dict) -> None:
    from services.coding_approval_ux import is_coding_approval, sync_coding_task_on_approval_approved
    action_type = approval.get("action_type", "")
    if is_coding_approval(action_type) or action_type == "run_terminal":
        sync_coding_task_on_approval_approved(approval)


def _sync_coding_task_after_execute(approval: dict, ok: bool, msg: str) -> None:
    from services.coding_approval_ux import (
        is_coding_approval,
        parse_approval_payload,
        sync_coding_task_on_approval_execute,
    )
    action_type = approval.get("action_type", "")
    if is_coding_approval(action_type):
        sync_coding_task_on_approval_execute(approval, ok, msg)
        return
    if action_type == "run_terminal":
        payload = parse_approval_payload(approval)
        if payload.get("coding_task_id") or payload.get("claude_queued"):
            sync_coding_task_on_approval_execute(approval, ok, msg)


def _sync_patch_draft_on_approve(approval: dict) -> None:
    """Mark linked patch draft as approved (before apply runs)."""
    if approval.get("action_type") != "apply_patch":
        return
    payload = _parse_payload(approval)
    draft_id = payload.get("patch_draft_id")
    if draft_id:
        db.update_patch_draft(draft_id, {"status": "approved"})


def reject_approval(approval_id: int) -> None:
    db.update_approval_status(approval_id, "rejected")
    approval = db.get_approval(approval_id)
    db.log_action(
        action_type="approval_rejected",
        message=f"Rejected: {approval['title'] if approval else approval_id}",
        workspace_id=approval.get("workspace_id") if approval else None,
        approval_id=approval_id,
    )


def mark_needs_edit(approval_id: int) -> None:
    db.update_approval_status(approval_id, "needs_edit")
    approval = db.get_approval(approval_id)
    db.log_action(
        action_type="approval_needs_edit",
        message=f"Needs edit: {approval['title'] if approval else approval_id}",
        workspace_id=approval.get("workspace_id") if approval else None,
        approval_id=approval_id,
    )


def execute_approved_action(approval_id: int) -> tuple[bool, str]:
    """Run the action for an already-approved card."""
    approval = db.get_approval(approval_id)
    if not approval:
        return False, "Approval not found"

    payload = _parse_payload(approval)
    action_type = approval["action_type"]
    workspace_id = approval.get("workspace_id")

    try:
        if action_type == "create_file":
            ok, msg = file_tools.execute_create_file(payload)
        elif action_type == "edit_file":
            ok, msg = file_tools.execute_edit_file(payload)
        elif action_type == "overwrite_file":
            ok, msg = file_tools.execute_overwrite_file(payload)
        elif action_type == "append_file":
            ok, msg = file_tools.execute_append_file(payload)
        elif action_type == "run_terminal":
            ok, msg = terminal_tools.execute_approved_command(approval_id, payload)
        elif action_type == "send_email":
            ok, msg = execute_send_email_placeholder(payload)
        elif action_type == "send_telegram":
            ok, msg = execute_send_telegram_placeholder(payload)
        elif action_type == "post_social":
            ok, msg = execute_post_social_placeholder(payload)
        elif action_type == "install_package":
            ok, msg = _execute_install_placeholder(payload)
        elif action_type in ("summarize_file", "inspect_file", "make_checklist"):
            from agent import execute_chat_file_approval
            ok, msg = execute_chat_file_approval(action_type, payload, workspace_id)
        elif action_type == "create_draft":
            ok, msg = _execute_create_draft(payload, workspace_id)
        elif action_type == "propose_edit":
            ok, msg = _execute_propose_edit_draft(payload, workspace_id)
        elif action_type == "apply_patch":
            from services.patch_engine import apply_approved_patch
            ok, msg = apply_approved_patch(payload, workspace_id)
        elif action_type == "rollback_file":
            from services.rollback_manager import restore_snapshot
            from services.patch_drafts import mark_draft_rolled_back
            snap_id = payload.get("snapshot_id")
            snap = db.get_rollback_snapshot(snap_id) if snap_id else None
            ok, msg = restore_snapshot(snap_id, workspace_id) if snap_id else (False, "Missing snapshot_id")
            if ok and snap:
                mark_draft_rolled_back(snap.get("patch_history_id"))
        elif action_type == "open_app":
            from tools.coding_launcher import execute_open_app
            ok, msg = execute_open_app(payload)
        elif action_type == "open_folder_in_cursor":
            from tools.coding_launcher import execute_open_folder_in_cursor
            ok, msg = execute_open_folder_in_cursor(payload)
        elif action_type == "open_terminal_in_repo":
            from tools.coding_launcher import execute_open_terminal_in_repo
            ok, msg = execute_open_terminal_in_repo(payload)
        elif action_type == "run_codex_task":
            from tools.coding_launcher import execute_run_codex_task
            ok, msg = execute_run_codex_task(payload)
        elif action_type == "create_patch_plan":
            from tools.coding_launcher import execute_create_patch_plan_approval
            ok, msg, plan_id = execute_create_patch_plan_approval(payload, workspace_id)
            if ok and plan_id:
                payload = {**payload, "patch_plan_id": plan_id}
                db.update_approval_payload(approval_id, payload)
                task_id = payload.get("coding_task_id") or (
                    (payload.get("coding_context") or {}).get("coding_task_id")
                )
                if task_id:
                    from services.coding_approval_ux import link_patch_plan_to_coding_task
                    link_patch_plan_to_coding_task(
                        int(task_id),
                        int(plan_id),
                        approval_id=approval_id,
                        workspace_id=workspace_id,
                    )
        else:
            ok, msg = False, f"Unknown action type: {action_type}"

        status = "executed" if ok else "failed"
        db.update_approval_status(approval_id, status, executed=True)
        _store_execution_result(approval_id, payload, ok, msg)
        _sync_coding_task_after_execute(approval, ok, msg)
        db.log_action(
            action_type=action_type,
            message=msg,
            success=ok,
            workspace_id=workspace_id,
            approval_id=approval_id,
        )
        if ok and action_type in (
            "open_app", "open_folder_in_cursor", "open_terminal_in_repo",
        ):
            from services.coding_approval_ux import log_coding_audit
            log_coding_audit(
                "coding_launch_executed",
                msg[:300],
                workspace_id=workspace_id,
                approval_id=approval_id,
            )
        return ok, msg
    except Exception as e:
        db.update_approval_status(approval_id, "failed", executed=True)
        db.log_action(
            action_type=action_type,
            message=str(e),
            success=False,
            workspace_id=workspace_id,
            approval_id=approval_id,
        )
        return False, str(e)


def _execute_install_placeholder(payload: dict) -> tuple[bool, str]:
    """MVP: package install requires approval but is logged only (no real install)."""
    package = payload.get("package", "unknown")
    return False, (
        f"Install blocked in MVP. Would install: {package}. "
        "Enable in a future version with explicit pip/npm allowlist."
    )


def _store_execution_result(
    approval_id: int,
    payload: dict,
    ok: bool,
    msg: str,
) -> None:
    """Persist execution summary on approval payload for UI."""
    enriched = {
        **payload,
        "execution_ok": ok,
        "execution_summary": (msg or "")[:8000],
        "execution_at": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
    }
    db.update_approval_payload(approval_id, enriched)


def _execute_create_draft(payload: dict, workspace_id: Optional[int]) -> tuple[bool, str]:
    content = payload.get("content", "")
    if not content:
        return False, "Missing draft content in payload."
    title = payload.get("title", "Draft")
    draft_id = db.save_draft(
        payload.get("draft_type", "artifact"),
        content,
        workspace_id,
        title=title,
        metadata=payload.get("metadata"),
    )
    payload["draft_id"] = draft_id
    return True, f"Draft #{draft_id} saved ({title})."


def _execute_propose_edit_draft(payload: dict, workspace_id: Optional[int]) -> tuple[bool, str]:
    path = payload.get("path", payload.get("target_file", ""))
    content = payload.get("content", "")
    if not path:
        return False, "Missing file path for edit proposal."
    body = (
        f"# Edit proposal: {path}\n\n"
        f"## Suggested content\n\n```\n{content}\n```\n\n"
        "---\n*No file was modified. Submit via Patch Review / apply_patch to write.*"
    )
    draft_id = db.save_draft(
        "artifact",
        body,
        workspace_id,
        title=f"Edit proposal: {Path(path).name}",
        metadata={"path": path, "kind": "edit_proposal"},
    )
    return True, f"Edit proposal saved as draft #{draft_id} (file not changed)."
