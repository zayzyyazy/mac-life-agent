"""AI Patch Engine — propose, validate, preview, apply (approval-gated only)."""
import json
import re
from pathlib import Path
from typing import Optional

import db
from config import FILE_PREVIEW_MAX_CHARS, OPENAI_FILE_DRAFT_TIMEOUT_SEC, OPENAI_MODEL
from services import diff_engine, patch_validator, rollback_manager
from services.diff_engine import PatchApplyError
from tools import file_tools

# Reuse OpenAI key helper from agent (no circular import on load)
def _get_api_key() -> str:
    from agent import get_openai_api_key
    return get_openai_api_key()


def generate_patch_proposal(
    user_request: str,
    target_file: str,
    workspace: dict,
    workspace_context: str = "",
) -> dict:
    """
    Build structured patch proposal (LLM or template). Does NOT write files.
    """
    folder = workspace.get("folder_path", "")
    rel = target_file
    full = patch_validator.resolve_target_path(folder, rel) if folder else None

    proposal = {
        "target_file": rel,
        "reason": user_request[:500],
        "risk_level": "Medium",
        "operations": [],
        "source": "template",
    }

    if not full:
        proposal["error"] = "Cannot resolve file path"
        return proposal

    ok, content = file_tools.read_chat_file_preview(full, workspace_folder=folder)
    if not ok:
        proposal["error"] = content
        return proposal

    ai = _openai_patch_proposal(user_request, rel, content, workspace, workspace_context)
    if ai:
        proposal.update(ai)
        proposal["source"] = "openai"
    else:
        proposal["operations"] = _template_operations(user_request, content)
        proposal["reason"] = f"Template patch for: {user_request[:200]}"
        proposal["risk_level"] = "Low" if len(proposal["operations"]) == 1 else "Medium"

    valid, errors = patch_validator.validate_patch_proposal(proposal, folder)
    proposal["validation_errors"] = errors
    proposal["validation_ok"] = valid

    if valid:
        preview = build_patch_preview(proposal, folder)
        proposal["diff_preview"] = preview.get("diff_preview", "")
        proposal["diff_stats"] = preview.get("diff_stats", {})

    return proposal


def _openai_patch_proposal(
    user_request: str,
    filename: str,
    content: str,
    workspace: dict,
    workspace_context: str,
) -> Optional[dict]:
    api_key = _get_api_key()
    if not api_key:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None

    system = (
        "You propose file patches as JSON only. You NEVER execute changes. "
        "Use only the file content provided. Do not invent code not grounded in the file. "
        "Return JSON: {target_file, reason, risk_level, operations: [{type, find, replace}]}. "
        "Types: replace, append, insert_after, insert_before. "
        "For replace, 'find' must match exactly once in the file. "
        "Keep patches small and safe. No secrets, no .env edits."
    )
    user = (
        f"Request: {user_request}\n"
        f"Workspace: {workspace.get('name')} ({workspace.get('mode')})\n"
        f"Context: {workspace_context[:2000]}\n"
        f"Target file: {filename}\n\n"
        f"File content:\n```\n{content[:FILE_PREVIEW_MAX_CHARS]}\n```"
    )

    try:
        client = OpenAI(api_key=api_key, timeout=OPENAI_FILE_DRAFT_TIMEOUT_SEC)
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        raw = resp.choices[0].message.content or "{}"
        data = json.loads(raw)
        data["target_file"] = data.get("target_file", filename)
        return data
    except Exception:
        return None


def _template_operations(user_request: str, content: str) -> list:
    """Minimal template when no OpenAI."""
    lower = user_request.lower()
    if "append" in lower or "add" in lower:
        return [{"type": "append", "replace": f"\n# TODO: {user_request[:80]}\n"}]
    lines = content.splitlines()
    if lines:
        first = lines[0]
        return [{
            "type": "insert_after",
            "find": first,
            "replace": f"# Patch note: {user_request[:60]}\n",
        }]
    return [{"type": "append", "replace": f"# {user_request[:80]}\n"}]


def build_patch_preview(proposal: dict, workspace_folder: str) -> dict:
    """Compute in-memory diff preview (no disk write)."""
    target = proposal.get("target_file", "")
    full = patch_validator.resolve_target_path(workspace_folder, target)
    if not full:
        return {"error": "Invalid path"}

    ok, old = file_tools.read_chat_file_preview(full, workspace_folder=workspace_folder)
    if not ok:
        return {"error": old}

    try:
        new = diff_engine.apply_operations(old, proposal.get("operations", []))
    except PatchApplyError as e:
        return {"error": str(e)}

    filename = Path(target).name
    diff = diff_engine.unified_diff(old, new, filename)
    stats = diff_engine.diff_stats(old, new)
    return {
        "diff_preview": diff,
        "diff_stats": stats,
        "new_content": new,
        "old_content": old,
    }


def request_patch_approval(
    proposal: dict,
    workspace_id: Optional[int],
    patch_draft_id: Optional[int] = None,
) -> tuple[bool, str, Optional[int]]:
    """
    Validate → diff → approval card. Returns (ok, message, approval_id).
    """
    from approvals import request_approval

    ws = db.get_workspace(workspace_id) if workspace_id else None
    folder = ws.get("folder_path", "") if ws else ""

    valid, errors = patch_validator.validate_patch_proposal(proposal, folder)
    if not valid:
        return False, "; ".join(errors), None

    preview = build_patch_preview(proposal, folder)
    if preview.get("error"):
        return False, preview["error"], None

    target = proposal.get("target_file", "")
    stats = preview.get("diff_stats", {})
    lines = stats.get("lines_added", 0) + stats.get("lines_removed", 0)

    stats["operations_count"] = len(proposal.get("operations", []))
    payload = {
        "proposal": proposal,
        "diff_preview": preview.get("diff_preview", ""),
        "diff_stats": stats,
        "target_file": target,
        "old_content": preview.get("old_content", ""),
        "new_content": preview.get("new_content", ""),
        "patch_draft_id": patch_draft_id,
    }

    patch_id = db.create_patch_history({
        "workspace_id": workspace_id,
        "approval_id": None,
        "target_file": target,
        "proposal_json": proposal,
        "diff_preview": preview.get("diff_preview", ""),
        "status": "pending",
        "risk_level": proposal.get("risk_level", "Medium"),
    })

    aid = request_approval(
        action_type="apply_patch",
        title=f"Apply patch: {Path(target).name} (+{stats.get('lines_added', 0)}/-{stats.get('lines_removed', 0)} lines)",
        reason=proposal.get("reason", "AI-proposed file patch"),
        risk_level=proposal.get("risk_level", "Medium"),
        target=target,
        exact_payload={**payload, "patch_history_id": patch_id},
        workspace_id=workspace_id,
    )

    db.update_patch_history(patch_id, {"approval_id": aid})
    db.log_action(
        action_type="patch_proposed",
        message=f"Patch proposed for {target}",
        workspace_id=workspace_id,
        approval_id=aid,
    )
    if patch_draft_id:
        db.update_patch_draft(patch_draft_id, {
            "status": "submitted",
            "patch_history_id": patch_id,
            "approval_id": aid,
            "diff_text": preview.get("diff_preview", ""),
            "diff_stats_json": stats,
            "old_content_preview": (preview.get("old_content") or "")[:12000],
            "new_content_preview": (preview.get("new_content") or "")[:12000],
        })
    return True, f"Patch approval #{aid} created (patch history #{patch_id})", aid


def apply_approved_patch(payload: dict, workspace_id: Optional[int]) -> tuple[bool, str]:
    """
    On approval: snapshot → apply → verify → audit → file version.
    Called only from approvals.execute_approved_action.
    """
    proposal = payload.get("proposal") or {}
    patch_history_id = payload.get("patch_history_id")

    ws = db.get_workspace(workspace_id) if workspace_id else None
    folder = ws.get("folder_path", "") if ws else ""

    valid, errors = patch_validator.validate_patch_proposal(proposal, folder)
    if not valid:
        return False, "; ".join(errors)

    target = proposal.get("target_file", "")
    full = patch_validator.resolve_target_path(folder, target)
    if not full:
        return False, "Cannot resolve target file"

    path = Path(full)
    old_content = path.read_text(encoding="utf-8", errors="replace")

    try:
        new_content = diff_engine.apply_operations(old_content, proposal.get("operations", []))
    except PatchApplyError as e:
        if patch_history_id:
            db.update_patch_history(patch_history_id, {"status": "failed"})
        return False, str(e)

    # 1. Snapshot before apply (required)
    snap_id = rollback_manager.create_snapshot(
        str(path.resolve()),
        old_content,
        workspace_id,
        patch_history_id=patch_history_id,
        label="pre_patch",
    )

    # 2. Apply patch
    path.write_text(new_content, encoding="utf-8")

    # 3. Verify read-back
    verify = path.read_text(encoding="utf-8", errors="replace")
    if verify != new_content:
        path.write_text(old_content, encoding="utf-8")
        return False, "Verify failed after write — reverted to snapshot content"

    # 4. File version + patch history
    version_id = db.create_file_version({
        "workspace_id": workspace_id,
        "file_path": str(path.resolve()),
        "relative_path": target,
        "version_label": f"v_after_patch_{patch_history_id or 'x'}",
        "snapshot_id": snap_id,
        "patch_history_id": patch_history_id,
        "content_hash": _hash(verify),
    })

    if patch_history_id:
        db.update_patch_history(patch_history_id, {
            "status": "applied",
            "snapshot_id": snap_id,
        })

    draft_id = payload.get("patch_draft_id")
    if draft_id:
        db.update_patch_draft(draft_id, {"status": "applied"})
        from services.patch_plans import sync_plan_on_draft_applied
        sync_plan_on_draft_applied(draft_id)
    elif patch_history_id:
        linked = db.get_patch_draft_by_patch_history(patch_history_id)
        if linked:
            db.update_patch_draft(linked["id"], {"status": "applied"})
            from services.patch_plans import sync_plan_on_draft_applied
            sync_plan_on_draft_applied(linked["id"])

    db.log_action(
        action_type="patch_applied",
        message=f"Applied patch to {target} (snapshot #{snap_id}, version #{version_id})",
        workspace_id=workspace_id,
    )
    return True, (
        f"Patch applied to {target}. Snapshot #{snap_id} for rollback. "
        f"File version #{version_id} recorded."
    )


def update_proposal_manual(patch_history_id: int, proposal: dict) -> tuple[bool, str]:
    """User-edited patch JSON before approval."""
    row = db.get_patch_history(patch_history_id)
    if not row:
        return False, "Patch history not found"
    ws = db.get_workspace(row.get("workspace_id"))
    folder = ws.get("folder_path", "") if ws else ""

    valid, errors = patch_validator.validate_patch_proposal(proposal, folder)
    if not valid:
        return False, "; ".join(errors)

    preview = build_patch_preview(proposal, folder)
    if preview.get("error"):
        return False, preview["error"]

    db.update_patch_history(patch_history_id, {
        "proposal_json": proposal,
        "diff_preview": preview.get("diff_preview", ""),
    })

    aid = row.get("approval_id")
    if aid:
        approval = db.get_approval(aid)
        if approval and approval.get("status") == "pending":
            raw = approval.get("exact_payload") or "{}"
            payload = json.loads(raw) if isinstance(raw, str) else (raw or {})
            if not isinstance(payload, dict):
                payload = {}
            payload["proposal"] = proposal
            payload["diff_preview"] = preview.get("diff_preview", "")
            payload["diff_stats"] = preview.get("diff_stats", {})
            db.update_approval_payload(aid, payload)

    return True, "Patch updated — review diff before approving"


def _hash(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()[:16]
