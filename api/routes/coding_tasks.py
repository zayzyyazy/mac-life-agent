from typing import Optional

from fastapi import APIRouter, HTTPException, Query

import db
from api.deps import require_workspace
from api.schemas import CodingTaskRouteRequest, CodingTaskRouteResponse
from api.serialize import coding_task_out
from services.coding_orchestrator import create_and_route_task

router = APIRouter(prefix="/coding-tasks", tags=["coding-tasks"])


@router.get("")
def list_coding_tasks(workspace_id: Optional[int] = Query(None)):
    rows = db.list_coding_tasks(workspace_id=workspace_id)
    return [coding_task_out(r) for r in rows]


@router.post("/route", response_model=CodingTaskRouteResponse)
def route_coding_task(body: CodingTaskRouteRequest):
    ws = require_workspace(body.workspace_id)
    result = create_and_route_task(
        ws,
        title=body.title or body.user_request[:80],
        user_request=body.user_request,
        task_type=body.task_type,
        preferred_tool=body.preferred_tool,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("message", "Route failed"))
    return CodingTaskRouteResponse(
        ok=True,
        message=result.get("message", ""),
        task_id=result.get("task_id"),
        routed=result.get("routed"),
    )


@router.get("/{task_id}")
def get_coding_task(task_id: int):
    row = db.get_coding_task(task_id)
    if not row:
        raise HTTPException(status_code=404, detail="Coding task not found")
    return coding_task_out(row)
