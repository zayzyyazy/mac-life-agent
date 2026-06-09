"""Terminal command queue — never runs until approval."""
from fastapi import APIRouter, HTTPException, Query

import db
from api.deps import require_workspace
from api.schemas import ActionResult, TerminalQueueRequest
from api.serialize import terminal_command_out
from approvals import request_approval
from tools.safety import is_command_allowed, is_command_blocked

router = APIRouter(prefix="/terminal", tags=["terminal"])


@router.get("/queue")
def list_terminal_queue(
    workspace_id: int | None = Query(None),
    status: str | None = Query(None),
):
    rows = db.list_terminal_commands(status=status)
    if workspace_id is not None:
        rows = [r for r in rows if r.get("workspace_id") == workspace_id]
    return [terminal_command_out(r) for r in rows]


@router.post("/queue")
def queue_terminal_command(body: TerminalQueueRequest):
    """Queue only — does not run. Use request-approval to create approval card."""
    cmd = (body.command or "").strip()
    if not cmd:
        raise HTTPException(status_code=400, detail="command is required")

    blocked, reason = is_command_blocked(cmd)
    if blocked:
        raise HTTPException(status_code=400, detail=reason)
    allowed, allow_reason = is_command_allowed(cmd)
    if not allowed:
        raise HTTPException(status_code=400, detail=allow_reason)

    ws = require_workspace(body.workspace_id)
    cwd = (body.working_directory or ws.get("folder_path") or "").strip()
    if not cwd:
        raise HTTPException(status_code=400, detail="working_directory is required")

    cmd_id = db.queue_terminal_command(
        command=cmd,
        working_directory=cwd,
        workspace_id=body.workspace_id,
        approval_id=None,
    )
    return {
        "ok": True,
        "message": "Command queued. Request approval before it can run.",
        "command_id": cmd_id,
        "safety": {"allowed": True, "blocked": False},
    }


@router.post("/queue/{command_id}/request-approval", response_model=ActionResult)
def request_terminal_approval(command_id: int):
    row = db.get_terminal_command(command_id)
    if not row:
        raise HTTPException(status_code=404, detail="Queued command not found")

    if row.get("approval_id"):
        return ActionResult(
            ok=True,
            message=f"Approval already linked (#{row['approval_id']}).",
            approval_id=row["approval_id"],
        )

    cmd = row.get("command", "")
    blocked, reason = is_command_blocked(cmd)
    if blocked:
        raise HTTPException(status_code=400, detail=reason)
    allowed, allow_reason = is_command_allowed(cmd)
    if not allowed:
        raise HTTPException(status_code=400, detail=allow_reason)

    from tools.safety import is_interactive_command

    interactive = is_interactive_command(cmd)
    payload = {
        "command": cmd,
        "working_directory": row.get("working_directory", ""),
        "execution_mode": "open_terminal_interactive" if interactive else "subprocess",
    }
    title = f"Run: {cmd[:60]}" if not interactive else f"Open Terminal: {cmd[:40]}"

    aid = request_approval(
        action_type="run_terminal",
        title=title,
        reason=(
            "Opens Terminal with command ready (interactive)."
            if interactive
            else "Runs allowlisted command and captures output."
        ),
        risk_level="High",
        target=row.get("working_directory", ""),
        exact_payload=payload,
        workspace_id=row.get("workspace_id"),
    )
    db.set_terminal_command_approval(command_id, aid)
    return ActionResult(
        ok=True,
        message=f"Terminal approval #{aid} created — approve in Approval Center to run.",
        approval_id=aid,
    )
