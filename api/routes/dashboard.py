"""Dashboard summary for React — mirrors Streamlit mission control metrics."""
from fastapi import APIRouter

import db
from agent import get_openai_api_key
from api.serialize import workspace_out
from services.action_catalog import CREATE_RUN_ACTIONS

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _active_workspace() -> dict | None:
    active = db.list_workspaces(active_only=True)
    if active:
        return active[0]
    all_ws = db.list_workspaces()
    return all_ws[0] if all_ws else None


@router.get("")
def get_dashboard():
    workspace = _active_workspace()
    brain = "openai" if get_openai_api_key() else "template"
    return {
        "workspace": workspace_out(workspace) if workspace else None,
        "metrics": {
            "workspaces": len(db.list_workspaces()),
            "pending_approvals": db.count_pending_approvals(),
            "mode": (workspace or {}).get("mode", ""),
            "brain": brain,
        },
        "create_run_actions": CREATE_RUN_ACTIONS,
    }
