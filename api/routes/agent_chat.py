from fastapi import APIRouter, HTTPException

import agent
import db
from api.deps import require_workspace
from api.schemas import AgentChatRequest, AgentChatResponse

router = APIRouter(tags=["agent-chat"])


@router.post("/agent-chat", response_model=AgentChatResponse)
def agent_chat(body: AgentChatRequest):
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    ws = require_workspace(body.workspace_id)
    profile = db.get_user_profile()
    files_summary = agent.gather_workspace_files_summary(ws)
    recent = db.list_action_logs(limit=10)

    try:
        result = agent.generate_agent_response(
            body.message,
            ws,
            profile,
            files_summary,
            recent,
            chat_history=body.chat_history or [],
            selected_file=body.selected_file,
            file_preview=body.file_preview,
            git_status="",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {e}") from e

    return AgentChatResponse(
        reply=result.get("reply", ""),
        suggested_actions=result.get("suggested_actions") or [],
        source=result.get("source", "fallback"),
        model=result.get("model", "local-template"),
        warning=result.get("warning"),
    )
