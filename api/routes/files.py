"""Workspace file browse + approval proposals (no direct writes)."""
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from api.deps import require_workspace_folder
from api.schemas import ActionResult, FileApprovalRequest, FileReadResponse
from approvals import request_approval
from tools import file_tools

router = APIRouter(prefix="/files", tags=["files"])


@router.get("")
def list_files(workspace_id: int = Query(...)):
    _ws, folder = require_workspace_folder(workspace_id)
    ok, err, entries = file_tools.list_workspace_file_entries(folder)
    if not ok:
        raise HTTPException(status_code=400, detail=err)
    return {"workspace_id": workspace_id, "entries": entries}


@router.get("/read", response_model=FileReadResponse)
def read_file(
    workspace_id: int = Query(...),
    path: str = Query(..., description="Relative path inside workspace"),
):
    _ws, folder = require_workspace_folder(workspace_id)
    try:
        abs_path = file_tools.resolve_workspace_file_path(folder, path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    ok, content = file_tools.read_chat_file_preview(abs_path, workspace_folder=folder)
    if not ok:
        raise HTTPException(status_code=400, detail=content)
    return FileReadResponse(path=path, content=content)


@router.post("/create-approval", response_model=ActionResult)
def create_file_approval(body: FileApprovalRequest):
    ws, folder = require_workspace_folder(body.workspace_id)
    rel = (body.path or "").strip().lstrip("/")
    if not rel:
        raise HTTPException(status_code=400, detail="path is required")
    try:
        abs_path = file_tools.resolve_workspace_file_path(folder, rel)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    aid = request_approval(
        action_type="create_file",
        title=f"Create file: {Path(abs_path).name}",
        reason="Creates a new file on disk after you approve.",
        risk_level="Medium",
        target=abs_path,
        exact_payload={"path": abs_path, "content": body.content or ""},
        workspace_id=ws["id"],
    )
    return ActionResult(
        ok=True,
        message=f"Create-file approval #{aid} — approve in Approval Center.",
        approval_id=aid,
    )


@router.post("/edit-approval", response_model=ActionResult)
def edit_file_approval(body: FileApprovalRequest):
    ws, folder = require_workspace_folder(body.workspace_id)
    rel = (body.path or "").strip().lstrip("/")
    if not rel:
        raise HTTPException(status_code=400, detail="path is required")
    try:
        abs_path = file_tools.resolve_workspace_file_path(folder, rel)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    blocked, reason = file_tools.is_chat_file_blocked(Path(abs_path))
    if blocked:
        raise HTTPException(status_code=400, detail=reason)

    aid = request_approval(
        action_type="edit_file",
        title=f"Edit file: {Path(abs_path).name}",
        reason="Replaces file content after you approve.",
        risk_level="High",
        target=abs_path,
        exact_payload={"path": abs_path, "content": body.content or ""},
        workspace_id=ws["id"],
    )
    return ActionResult(
        ok=True,
        message=f"Edit-file approval #{aid} — approve in Approval Center.",
        approval_id=aid,
    )
