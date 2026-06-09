"""Action audit log — read-only."""
from fastapi import APIRouter, Query

import db
from api.serialize import action_log_out

router = APIRouter(prefix="/audit-log", tags=["audit-log"])


@router.get("")
def list_audit_log(limit: int = Query(200, ge=1, le=500)):
    return [action_log_out(r) for r in db.list_action_logs(limit=limit)]
