from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from api.schemas import ActionResult
from api.serialize import patch_plan_out
from services import patch_plans as patch_plans_service

router = APIRouter(prefix="/patch-plans", tags=["patch-plans"])


@router.get("")
def list_plans(workspace_id: Optional[int] = Query(None)):
    plans = patch_plans_service.list_patch_plans(workspace_id)
    return [patch_plan_out(p) for p in plans]


@router.get("/{plan_id}")
def get_patch_plan(plan_id: int):
    plan = patch_plans_service.get_patch_plan_full(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Patch plan not found")
    return patch_plan_out(plan, plan.get("items", []))


@router.post("/{plan_id}/split", response_model=ActionResult)
def split_patch_plan(plan_id: int):
    ok, message, draft_ids = patch_plans_service.split_plan_into_drafts(plan_id)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    return ActionResult(
        ok=True,
        message=message,
        plan_id=plan_id,
        draft_ids=draft_ids,
    )
