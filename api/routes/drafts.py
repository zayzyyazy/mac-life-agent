"""Content drafts (email, social, etc.) — read-only list for React."""
from typing import Optional

from fastapi import APIRouter, Query

import db
from api.serialize import draft_out

router = APIRouter(prefix="/drafts", tags=["drafts"])


@router.get("")
def list_drafts(
    draft_type: Optional[str] = Query(None),
    workspace_id: Optional[int] = Query(None),
):
    rows = db.list_drafts(draft_type=draft_type, workspace_id=workspace_id)
    return [draft_out(r) for r in rows]
