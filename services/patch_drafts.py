"""Patch draft persistence and dry-run workflow (no file writes until approval)."""
import json
from typing import Optional

import db
from config import PATCH_CONTENT_STORE_MAX
from services import diff_engine
from services.patch_engine import (
    build_patch_preview,
    generate_patch_proposal,
    request_patch_approval,
)


def proposal_from_draft(draft: dict) -> dict:
    ops_raw = draft.get("operations_json") or "[]"
    if isinstance(ops_raw, list):
        ops = ops_raw
    else:
        try:
            ops = json.loads(ops_raw)
        except json.JSONDecodeError:
            ops = []
    return {
        "target_file": draft.get("target_file", ""),
        "reason": draft.get("reason", ""),
        "risk_level": draft.get("risk_level", "Medium"),
        "operations": ops,
    }


def dry_run_and_save_draft(
    proposal: dict,
    workspace_id: Optional[int],
    workspace_folder: str,
) -> tuple[bool, str, Optional[int]]:
    """
    Validate + preview in memory, persist as patch_draft (status=draft).
    Does NOT create approval card.
    """
    if proposal.get("error"):
        return False, proposal["error"], None
    if not proposal.get("validation_ok"):
        return False, "; ".join(proposal.get("validation_errors", []), None)

    preview = build_patch_preview(proposal, workspace_folder)
    if preview.get("error"):
        return False, preview["error"], None

    stats = preview.get("diff_stats", {})
    stats["operations_count"] = len(proposal.get("operations", []))

    draft_id = db.create_patch_draft({
        "workspace_id": workspace_id,
        "target_file": proposal.get("target_file", ""),
        "reason": proposal.get("reason", ""),
        "risk_level": proposal.get("risk_level", "Medium"),
        "operations_json": proposal.get("operations", []),
        "diff_text": preview.get("diff_preview", ""),
        "diff_stats_json": stats,
        "old_content_preview": (preview.get("old_content") or "")[:PATCH_CONTENT_STORE_MAX],
        "new_content_preview": (preview.get("new_content") or "")[:PATCH_CONTENT_STORE_MAX],
        "status": "draft",
    })
    db.log_action(
        action_type="patch_draft_saved",
        message=f"Dry-run draft #{draft_id} for {proposal.get('target_file')}",
        workspace_id=workspace_id,
    )
    return True, f"Patch draft #{draft_id} saved (dry-run — not submitted)", draft_id


def refresh_draft_preview(draft_id: int, proposal: dict) -> tuple[bool, str]:
    """Re-validate and update draft after manual JSON edit."""
    draft = db.get_patch_draft(draft_id)
    if not draft:
        return False, "Draft not found"
    if draft.get("status") not in ("draft",):
        return False, "Only drafts in 'draft' status can be edited"

    ws = db.get_workspace(draft.get("workspace_id"))
    folder = ws.get("folder_path", "") if ws else ""

    from services.patch_validator import validate_patch_proposal
    valid, errors = validate_patch_proposal(proposal, folder)
    if not valid:
        return False, "; ".join(errors)

    preview = build_patch_preview(proposal, folder)
    if preview.get("error"):
        return False, preview["error"]

    stats = preview.get("diff_stats", {})
    stats["operations_count"] = len(proposal.get("operations", []))

    db.update_patch_draft(draft_id, {
        "target_file": proposal.get("target_file", draft["target_file"]),
        "reason": proposal.get("reason", draft.get("reason")),
        "risk_level": proposal.get("risk_level", draft.get("risk_level")),
        "operations_json": proposal.get("operations", []),
        "diff_text": preview.get("diff_preview", ""),
        "diff_stats_json": stats,
        "old_content_preview": (preview.get("old_content") or "")[:PATCH_CONTENT_STORE_MAX],
        "new_content_preview": (preview.get("new_content") or "")[:PATCH_CONTENT_STORE_MAX],
    })
    return True, "Draft updated"


def submit_draft_for_approval(draft_id: int) -> tuple[bool, str, Optional[int]]:
    """Create approval card from saved draft; status → submitted."""
    draft = db.get_patch_draft(draft_id)
    if not draft:
        return False, "Draft not found", None
    if draft.get("status") != "draft":
        return False, f"Cannot submit: status is {draft.get('status')}", None

    proposal = proposal_from_draft(draft)
    ws_id = draft.get("workspace_id")

    ok, msg, aid = request_patch_approval(
        proposal, ws_id, patch_draft_id=draft_id
    )
    if not ok:
        return False, msg, None

    # request_patch_approval updates draft via patch_engine
    return True, msg, aid


def create_draft_from_chat(
    user_request: str,
    target_file: str,
    workspace: dict,
    workspace_id: Optional[int],
) -> dict:
    """Agent Chat handoff: generate proposal + save draft only."""
    ctx = ""
    from prompts.system_prompts import build_agent_context
    profile = db.get_user_profile()
    ctx = build_agent_context(workspace, profile)

    proposal = generate_patch_proposal(user_request, target_file, workspace, ctx)
    folder = workspace.get("folder_path", "")
    ok, msg, draft_id = dry_run_and_save_draft(proposal, workspace_id, folder)
    return {
        "ok": ok,
        "message": msg,
        "patch_draft_id": draft_id,
        "proposal": proposal,
    }


def mark_draft_rolled_back(patch_history_id: Optional[int]) -> None:
    if not patch_history_id:
        return
    row = db.get_patch_draft_by_patch_history(patch_history_id)
    if row and row.get("status") == "applied":
        db.update_patch_draft(row["id"], {"status": "rolled_back"})
