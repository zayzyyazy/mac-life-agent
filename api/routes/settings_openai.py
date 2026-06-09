"""OpenAI settings — same persistence as Streamlit Settings page."""
from typing import Optional

from fastapi import APIRouter

import db
from api.schemas import ActionResult, OpenAISettingsResponse, OpenAISettingsUpdate
from services.openai_settings import get_openai_key_status

router = APIRouter(prefix="/settings/openai", tags=["settings"])


@router.get("", response_model=OpenAISettingsResponse)
def get_openai_settings():
    return OpenAISettingsResponse(**get_openai_key_status())


@router.post("", response_model=OpenAISettingsResponse)
def save_openai_settings(body: OpenAISettingsUpdate):
    settings = db.get_api_settings()
    data = {
        "openai_enabled": 1 if body.openai_enabled else 0,
        "openai_preferred_model": (body.preferred_model or "").strip(),
        "openai_fallback_model": (body.fallback_model or "").strip(),
    }
    if body.api_key and body.api_key.strip():
        db.save_openai_api_key(body.api_key.strip())
    db.save_api_settings({**settings, **data})
    return OpenAISettingsResponse(**get_openai_key_status())


@router.delete("", response_model=ActionResult)
def delete_openai_settings():
    db.clear_openai_api_key()
    settings = db.get_api_settings()
    db.save_api_settings({**settings, "openai_enabled": 0})
    return ActionResult(ok=True, message="OpenAI key cleared and usage disabled.")
