"""Start dashboard 'Create / Run' flows — approval-gated where needed."""
from __future__ import annotations

from typing import Optional

import db
from approvals import request_approval


def start_action(action_id: str, workspace: Optional[dict]) -> dict:
    if not workspace:
        return {"ok": False, "message": "Select or create a workspace first."}
    ws_id = workspace["id"]
    folder = workspace.get("folder_path") or ""

    if action_id in ("build_app", "improve_repo", "coding_mission"):
        return {"ok": True, "message": "Open Coding Mission Control.", "page": "Coding Mission Control"}

    if action_id == "patch_review":
        return {"ok": True, "message": "Open Patch Review.", "page": "Patch Review"}

    if action_id == "patch_plans":
        return {"ok": True, "message": "Open Patch Plans.", "page": "Patch Plans"}

    if action_id == "agent_chat":
        return {"ok": True, "message": "Open Agent Chat.", "page": "Agent Chat"}

    if action_id == "social":
        return {"ok": True, "page": "Social Drafts", "message": "Social drafts page."}

    if action_id == "email":
        return {"ok": True, "page": "Email Drafts", "message": "Email drafts page."}

    if action_id == "telegram":
        return {"ok": True, "page": "Telegram Drafts", "message": "Telegram drafts page."}

    if action_id == "terminal_git_status" and folder:
        from tools.terminal_tools import propose_terminal_command
        ok, msg, aid = propose_terminal_command("git status", folder, workspace_id=ws_id)
        return {
            "ok": ok,
            "message": msg,
            "approval_id": aid,
            "page": "Approval Center" if ok else None,
        }

    if action_id == "approval_open_cursor" and folder:
        aid = request_approval(
            action_type="open_folder_in_cursor",
            title=f"Open Cursor: {workspace['name']}",
            reason="Opens workspace folder in Cursor after you approve.",
            risk_level="Medium",
            target=folder,
            exact_payload={"repo_path": folder},
            workspace_id=ws_id,
        )
        return {
            "ok": True,
            "message": f"Approval card #{aid} created.",
            "approval_id": aid,
            "page": "Approval Center",
        }

    if action_id == "profile_repo" and folder:
        from services.repo_profiler import profile_repo
        profile_repo(folder, workspace_id=ws_id)
        return {
            "ok": True,
            "message": "Repo profile updated.",
            "page": "Coding Mission Control",
        }

    return {"ok": False, "message": f"Unknown action: {action_id}"}
