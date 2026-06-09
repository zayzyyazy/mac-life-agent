from typing import Optional

from fastapi import APIRouter, HTTPException, Query

import db
from api.schemas import ActionResult
from api.serialize import approval_out
from approvals import approve_once, reject_approval

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("")
def list_approvals(
    status: Optional[str] = Query(None, description="Filter by status, e.g. pending"),
    workspace_id: Optional[int] = Query(None),
):
    rows = db.list_approvals(status=status)
    if workspace_id is not None:
        rows = [r for r in rows if r.get("workspace_id") == workspace_id]
    return [approval_out(r) for r in rows]


@router.post("/{approval_id}/approve", response_model=ActionResult)
def approve(approval_id: int):
    approval = db.get_approval(approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    ok, message = approve_once(approval_id)
    return ActionResult(ok=ok, message=message, approval_id=approval_id)


@router.post("/{approval_id}/reject", response_model=ActionResult)
def reject(approval_id: int):
    approval = db.get_approval(approval_id)
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    if approval["status"] != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot reject: status is {approval['status']}",
        )
    reject_approval(approval_id)
    return ActionResult(ok=True, message=f"Approval #{approval_id} rejected.", approval_id=approval_id)
