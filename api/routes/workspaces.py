from fastapi import APIRouter, HTTPException

import db
from api.deps import set_active_workspace, validate_mode
from api.schemas import ActionResult, WorkspaceCreate, WorkspaceResponse
from api.serialize import workspace_out

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces():
    return [workspace_out(w) for w in db.list_workspaces()]


@router.post("", response_model=WorkspaceResponse, status_code=201)
def create_workspace(body: WorkspaceCreate):
    validate_mode(body.mode)
    wid = db.create_workspace({
        "name": body.name,
        "mode": body.mode,
        "folder_path": body.folder_path,
        "description": body.description,
        "goals": body.goals,
        "current_priority": body.current_priority,
        "is_active": True,
    })
    row = db.get_workspace(wid)
    if not row:
        raise HTTPException(status_code=500, detail="Failed to create workspace")
    return workspace_out(row)


@router.delete("/{workspace_id}", response_model=ActionResult)
def delete_workspace(workspace_id: int):
    ok, message = db.delete_workspace(workspace_id)
    if not ok:
        raise HTTPException(status_code=404, detail=message)
    return ActionResult(ok=True, message=message)


@router.post("/{workspace_id}/set-active", response_model=WorkspaceResponse)
def set_workspace_active(workspace_id: int):
    row = set_active_workspace(workspace_id)
    if not row:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace_out(row)
