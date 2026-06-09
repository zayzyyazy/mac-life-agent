"""Navigation helpers for Patch Review ↔ Approval Center ↔ Rollback (no file I/O)."""
from typing import Optional

import db


def resolve_draft_id_for_approval(approval_id: int, payload: Optional[dict] = None) -> Optional[int]:
    """Find patch_drafts row linked to an apply_patch approval."""
    if payload:
        draft_id = payload.get("patch_draft_id")
        if draft_id:
            return int(draft_id)
        ph_id = payload.get("patch_history_id")
        if ph_id:
            row = db.get_patch_draft_by_patch_history(ph_id)
            if row:
                return row["id"]

    row = db.get_patch_draft_by_approval(approval_id)
    return row["id"] if row else None


def load_patch_context_for_history(patch_history_id: int) -> dict:
    """Bundle draft, approval, patch_history for Rollback / Patch Review navigation."""
    ph = db.get_patch_history(patch_history_id)
    draft = db.get_patch_draft_by_patch_history(patch_history_id)
    approval = None
    if ph and ph.get("approval_id"):
        approval = db.get_approval(ph["approval_id"])
    elif draft and draft.get("approval_id"):
        approval = db.get_approval(draft["approval_id"])
    return {
        "patch_history": ph,
        "draft": draft,
        "approval": approval,
    }
