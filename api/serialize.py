"""Convert SQLite rows to JSON-safe dicts."""
import json
from typing import Any, Optional


def _parse_json_field(value: Any, default: Any = None) -> Any:
    if value is None:
        return default if default is not None else None
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return default if default is not None else None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return value
    return value


def workspace_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "name": row.get("name", ""),
        "mode": row.get("mode", ""),
        "folder_path": row.get("folder_path") or "",
        "description": row.get("description") or "",
        "goals": row.get("goals") or "",
        "current_priority": row.get("current_priority") or "",
        "is_active": bool(row.get("is_active", 1)),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def approval_out(row: dict) -> dict:
    payload = _parse_json_field(row.get("exact_payload"), {}) or {}
    execution = (
        payload.get("execution_summary")
        or payload.get("execution_result")
        or payload.get("result_message")
    )
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "action_type": row.get("action_type", ""),
        "title": row.get("title", ""),
        "reason": row.get("reason") or "",
        "risk_level": row.get("risk_level", "Medium"),
        "target": row.get("target") or "",
        "status": row.get("status", "pending"),
        "exact_payload": payload,
        "execution_summary": execution,
        "created_at": row.get("created_at"),
        "executed_at": row.get("executed_at"),
    }


def draft_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "draft_type": row.get("draft_type", ""),
        "platform": row.get("platform") or "",
        "title": row.get("title") or "",
        "content": row.get("content") or "",
        "metadata": _parse_json_field(row.get("metadata"), {}),
        "created_at": row.get("created_at"),
    }


def action_log_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "approval_id": row.get("approval_id"),
        "action_type": row.get("action_type", ""),
        "message": row.get("message") or "",
        "success": bool(row.get("success", 1)),
        "created_at": row.get("created_at"),
    }


def coding_task_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "title": row.get("title", ""),
        "user_request": row.get("user_request") or "",
        "selected_tool": row.get("selected_tool") or "",
        "task_type": row.get("task_type") or "",
        "status": row.get("status", "draft"),
        "generated_prompt": row.get("generated_prompt") or "",
        "launch_command": row.get("launch_command") or "",
        "result_summary": _parse_json_field(row.get("result_summary"), {}),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def terminal_command_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "approval_id": row.get("approval_id"),
        "command": row.get("command", ""),
        "working_directory": row.get("working_directory", ""),
        "status": row.get("status", "queued"),
        "output": row.get("output") or "",
        "created_at": row.get("created_at"),
        "executed_at": row.get("executed_at"),
    }


def rollback_snapshot_out(row: dict) -> dict:
    from pathlib import Path

    fp = row.get("file_path") or ""
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "file_path": fp,
        "file_name": Path(fp).name if fp else "",
        "relative_path": row.get("relative_path") or "",
        "snapshot_path": row.get("snapshot_path") or "",
        "label": row.get("label") or "snapshot",
        "patch_history_id": row.get("patch_history_id"),
        "created_at": row.get("created_at"),
    }


def patch_draft_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "workspace_id": row.get("workspace_id"),
        "target_file": row.get("target_file", ""),
        "reason": row.get("reason") or "",
        "risk_level": row.get("risk_level", "Medium"),
        "operations": _parse_json_field(row.get("operations_json"), []),
        "diff_text": row.get("diff_text") or "",
        "diff_stats": _parse_json_field(row.get("diff_stats_json"), {}),
        "old_content_preview": row.get("old_content_preview") or "",
        "new_content_preview": row.get("new_content_preview") or "",
        "status": row.get("status", "draft"),
        "patch_history_id": row.get("patch_history_id"),
        "approval_id": row.get("approval_id"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def patch_plan_item_out(row: dict) -> dict:
    return {
        "id": row["id"],
        "plan_id": row["plan_id"],
        "target_file": row.get("target_file", ""),
        "reason": row.get("reason") or "",
        "risk_level": row.get("risk_level", "Medium"),
        "change_summary": row.get("change_summary") or "",
        "status": row.get("status", "pending"),
        "patch_draft_id": row.get("patch_draft_id"),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def patch_plan_out(plan: dict, items: Optional[list[dict]] = None) -> dict:
    out = {
        "id": plan["id"],
        "workspace_id": plan.get("workspace_id"),
        "title": plan.get("title", ""),
        "user_request": plan.get("user_request") or "",
        "summary": plan.get("summary") or "",
        "status": plan.get("status", "draft"),
        "created_at": plan.get("created_at"),
        "updated_at": plan.get("updated_at"),
    }
    if items is not None:
        out["items"] = [patch_plan_item_out(i) for i in items]
    return out
