"""Shared API dependencies and helpers."""
from typing import Optional

import db
from config import WORKSPACE_MODES


def require_workspace(workspace_id: int) -> dict:
    ws = db.get_workspace(workspace_id)
    if not ws:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Workspace not found")
    return ws


def set_active_workspace(workspace_id: int) -> Optional[dict]:
    """Mark one workspace active in DB (for API / clients)."""
    ws = db.get_workspace(workspace_id)
    if not ws:
        return None
    for w in db.list_workspaces():
        db.update_workspace(w["id"], {
            "name": w["name"],
            "mode": w["mode"],
            "folder_path": w.get("folder_path", ""),
            "description": w.get("description", ""),
            "goals": w.get("goals", ""),
            "current_priority": w.get("current_priority", ""),
            "is_active": w["id"] == workspace_id,
        })
    return db.get_workspace(workspace_id)


def require_workspace_folder(workspace_id: int) -> tuple[dict, str]:
    """Workspace row + resolved folder path (raises 400 if missing)."""
    ws = require_workspace(workspace_id)
    folder = (ws.get("folder_path") or "").strip()
    if not folder:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail="Workspace has no folder_path configured.",
        )
    return ws, folder


def validate_mode(mode: str) -> str:
    if mode not in WORKSPACE_MODES:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mode. Allowed: {', '.join(WORKSPACE_MODES)}",
        )
    return mode
