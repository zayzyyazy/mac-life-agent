"""Rollback snapshots — restore only via approval."""
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

import db
from api.deps import require_workspace
from api.schemas import ActionResult
from api.serialize import rollback_snapshot_out
from approvals import request_approval
router = APIRouter(prefix="/rollback", tags=["rollback"])


@router.get("/snapshots")
def list_snapshots(
    workspace_id: int | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
):
    rows = db.list_rollback_snapshots(workspace_id=workspace_id, limit=limit)
    return [rollback_snapshot_out(r) for r in rows]


@router.get("/snapshots/{snapshot_id}")
def get_snapshot(snapshot_id: int, preview_chars: int = Query(8000, ge=0, le=50000)):
    snap = db.get_rollback_snapshot(snapshot_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    out = rollback_snapshot_out(snap)
    snap_path = Path(snap.get("snapshot_path", ""))
    if preview_chars > 0 and snap_path.exists() and snap_path.is_file():
        try:
            text = snap_path.read_text(encoding="utf-8", errors="replace")
            out["preview"] = text[:preview_chars]
        except OSError:
            out["preview"] = ""
    else:
        out["preview"] = ""
    draft = None
    ph_id = snap.get("patch_history_id")
    if ph_id:
        draft = db.get_patch_draft_by_patch_history(ph_id)
        if draft:
            out["patch_draft_id"] = draft.get("id")
    return out


@router.post("/snapshots/{snapshot_id}/request", response_model=ActionResult)
def request_rollback(snapshot_id: int, workspace_id: int | None = Query(None)):
    snap = db.get_rollback_snapshot(snapshot_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    ws_id = workspace_id or snap.get("workspace_id")
    if ws_id:
        require_workspace(ws_id)

    aid = request_approval(
        action_type="rollback_file",
        title=f"Rollback: {Path(snap['file_path']).name}",
        reason=f"Restore file from snapshot #{snapshot_id} ({snap.get('label')})",
        risk_level="Medium",
        target=snap["file_path"],
        exact_payload={"snapshot_id": snapshot_id},
        workspace_id=ws_id,
    )
    return ActionResult(
        ok=True,
        message=f"Rollback approval #{aid} — approve in Approval Center to restore.",
        approval_id=aid,
    )
