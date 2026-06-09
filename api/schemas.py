"""Pydantic request/response models for the API."""
from typing import Any, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    ok: bool = True


class WorkspaceCreate(BaseModel):
    name: str
    mode: str = "Building"
    folder_path: str = ""
    description: str = ""
    goals: str = ""
    current_priority: str = ""


class WorkspaceResponse(BaseModel):
    id: int
    name: str
    mode: str
    folder_path: str
    description: str
    goals: str
    current_priority: str
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ActionResult(BaseModel):
    ok: bool
    message: str
    approval_id: Optional[int] = None
    patch_draft_id: Optional[int] = None
    task_id: Optional[int] = None
    plan_id: Optional[int] = None
    draft_ids: Optional[list[int]] = None


class CodingTaskRouteRequest(BaseModel):
    workspace_id: int
    title: str = ""
    user_request: str
    task_type: str = "Feature"
    preferred_tool: str = "Auto"


class CodingTaskRouteResponse(BaseModel):
    ok: bool
    message: str
    task_id: Optional[int] = None
    routed: Optional[dict[str, Any]] = None


class AgentChatRequest(BaseModel):
    workspace_id: int
    message: str
    chat_history: list[dict[str, Any]] = Field(default_factory=list)
    selected_file: str = ""
    file_preview: str = ""


class AgentChatResponse(BaseModel):
    reply: str
    suggested_actions: list[dict[str, Any]] = Field(default_factory=list)
    source: str = "fallback"
    model: str = "local-template"
    warning: Optional[str] = None


class ErrorResponse(BaseModel):
    detail: str


class OpenAISettingsResponse(BaseModel):
    configured: bool
    status_label: str
    source: str
    masked_key: str
    has_env_key: bool
    has_db_key: bool
    openai_enabled: bool
    preferred_model: str
    fallback_model: str


class OpenAISettingsUpdate(BaseModel):
    api_key: str = ""
    openai_enabled: bool = True
    preferred_model: str = ""
    fallback_model: str = ""


class PatchDraftCreate(BaseModel):
    workspace_id: int
    target_file: str
    user_request: str = ""
    reason: str = ""
    risk_level: str = "Medium"
    operations: list[dict[str, Any]] = Field(default_factory=list)


class TerminalQueueRequest(BaseModel):
    workspace_id: int
    command: str
    working_directory: str = ""


class FileApprovalRequest(BaseModel):
    workspace_id: int
    path: str
    content: str = ""


class FileReadResponse(BaseModel):
    path: str
    content: str
