from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query

import db
from api.deps import require_workspace
from api.schemas import ActionResult, PatchDraftCreate
from api.serialize import patch_draft_out
from services.patch_drafts import create_draft_from_chat, dry_run_and_save_draft
from services.patch_drafts import submit_draft_for_approval
from services.patch_engine import generate_patch_proposal

router = APIRouter(prefix="/patch-drafts", tags=["patch-drafts"])


@router.get("")
def list_patch_drafts(
    workspace_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
):
    rows = db.list_patch_drafts(workspace_id=workspace_id, status=status)
    return [patch_draft_out(r) for r in rows]


@router.post("", status_code=201)
def create_patch_draft(body: PatchDraftCreate):
    ws = require_workspace(body.workspace_id)
    folder = (ws.get("folder_path") or "").strip()
    if not folder:
        raise HTTPException(status_code=400, detail="Workspace folder_path is required")

    target = (body.target_file or "").strip()
    if not target:
        raise HTTPException(status_code=400, detail="target_file is required")

    if body.operations:
        proposal: dict[str, Any] = {
            "target_file": target,
            "reason": body.reason or "API patch draft",
            "risk_level": body.risk_level or "Medium",
            "operations": body.operations,
            "validation_ok": True,
            "validation_errors": [],
        }
        ok, msg, draft_id = dry_run_and_save_draft(proposal, body.workspace_id, folder)
    elif body.user_request:
        result = create_draft_from_chat(
            body.user_request,
            target,
            ws,
            body.workspace_id,
        )
        ok = result.get("ok", False)
        msg = result.get("message", "")
        draft_id = result.get("patch_draft_id")
    else:
        proposal = generate_patch_proposal(
            body.reason or "Patch from API",
            target,
            ws,
            "",
        )
        ok, msg, draft_id = dry_run_and_save_draft(proposal, body.workspace_id, folder)

    if not ok or not draft_id:
        raise HTTPException(status_code=400, detail=msg or "Failed to create draft")
    row = db.get_patch_draft(draft_id)
    return patch_draft_out(row)


@router.get("/{draft_id}")
def get_patch_draft(draft_id: int):
    row = db.get_patch_draft(draft_id)
    if not row:
        raise HTTPException(status_code=404, detail="Patch draft not found")
    return patch_draft_out(row)


@router.delete("/{draft_id}", response_model=ActionResult)
def delete_patch_draft(draft_id: int):
    row = db.get_patch_draft(draft_id)
    if not row:
        raise HTTPException(status_code=404, detail="Patch draft not found")
    if row.get("status") not in ("draft",):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete draft with status {row.get('status')}",
        )
    db.delete_patch_draft(draft_id)
    return ActionResult(ok=True, message=f"Patch draft #{draft_id} deleted.", patch_draft_id=draft_id)


@router.post("/{draft_id}/submit", response_model=ActionResult)
def submit_patch_draft(draft_id: int):
    ok, message, approval_id = submit_draft_for_approval(draft_id)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    return ActionResult(
        ok=True,
        message=message,
        approval_id=approval_id,
        patch_draft_id=draft_id,
    )
