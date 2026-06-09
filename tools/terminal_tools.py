"""Terminal command queue — never auto-runs; requires approval."""
from typing import Optional

import db
from tools.safety import (
    is_command_allowed,
    is_command_blocked,
    is_interactive_command,
    run_subprocess_safe,
)


def propose_terminal_command(
    command: str,
    working_directory: str,
    workspace_id: Optional[int] = None,
) -> tuple[bool, str, Optional[int]]:
    blocked, reason = is_command_blocked(command)
    if blocked:
        return False, reason, None

    allowed, allow_reason = is_command_allowed(command)
    if not allowed:
        return False, allow_reason, None

    from approvals import request_approval

    cmd = command.strip()
    interactive = is_interactive_command(cmd)
    payload = {
        "command": cmd,
        "working_directory": working_directory,
        "execution_mode": "open_terminal_interactive" if interactive else "subprocess",
    }
    title = f"Run: {cmd[:60]}" if not interactive else f"Open Terminal: {cmd[:40]}"

    approval_id = request_approval(
        action_type="run_terminal",
        title=title,
        reason=(
            "Opens Terminal with command ready (interactive)."
            if interactive
            else "Runs allowlisted command and captures output."
        ),
        risk_level="High",
        target=working_directory,
        exact_payload=payload,
        workspace_id=workspace_id,
    )

    db.queue_terminal_command(
        command=cmd,
        working_directory=working_directory,
        workspace_id=workspace_id,
        approval_id=approval_id,
    )

    hint = (
        "Approve to open Terminal (interactive command)."
        if interactive
        else "Command queued — approve in Approval Center to run."
    )
    return True, hint, approval_id


def execute_approved_command(approval_id: int, payload: dict) -> tuple[bool, str]:
    command = payload.get("command", "")
    cwd = payload.get("working_directory", ".")

    if payload.get("execution_mode") == "open_terminal_interactive" or is_interactive_command(
        command
    ):
        from tools.coding_launcher import execute_open_terminal_with_command

        ok, msg = execute_open_terminal_with_command(cwd, command)
        status = "executed" if ok else "failed"
        for row in db.list_terminal_commands():
            if row.get("approval_id") == approval_id:
                db.update_terminal_command(row["id"], status, output=msg)
                break
        return ok, msg

    ok, output = run_subprocess_safe(command, cwd=cwd or None)

    for row in db.list_terminal_commands():
        if row.get("approval_id") == approval_id:
            db.update_terminal_command(
                row["id"],
                "executed" if ok else "failed",
                output=output,
            )
            break

    if ok:
        return True, f"Output:\n{output}"
    return False, output
