"""OpenAI API key status, storage, and test — never log full keys."""
import os
from typing import Optional

import db
from agent import get_openai_api_key
from config import OPENAI_ENV_VAR, OPENAI_MODEL


def mask_api_key(key: str) -> str:
    k = (key or "").strip()
    if not k:
        return ""
    if len(k) <= 8:
        return "••••••••"
    if k.startswith("sk-"):
        return f"sk-…{k[-4:]}"
    return f"{k[:3]}…{k[-4:]}"


def get_openai_key_status() -> dict:
    settings = db.get_api_settings()
    env_key = os.environ.get(OPENAI_ENV_VAR, "").strip()
    db_key = (settings.get("openai_api_key") or "").strip()
    enabled = settings.get("openai_enabled", 1) != 0
    active = get_openai_api_key() if enabled else ""

    if db_key:
        source = "database"
        masked = mask_api_key(db_key)
    elif env_key:
        source = "environment"
        masked = mask_api_key(env_key)
    else:
        source = "none"
        masked = ""

    if not enabled:
        status_label = "Disabled in Settings"
    elif active:
        status_label = "Key saved" if db_key else "Using environment key"
    else:
        status_label = "Not configured"

    return {
        "configured": bool(active),
        "status_label": status_label,
        "source": source,
        "masked_key": masked,
        "has_env_key": bool(env_key),
        "has_db_key": bool(db_key),
        "openai_enabled": enabled,
        "preferred_model": settings.get("openai_preferred_model") or OPENAI_MODEL,
        "fallback_model": settings.get("openai_fallback_model") or "",
    }


def test_openai_api_key(api_key: Optional[str] = None) -> tuple[bool, str]:
    key = (api_key or "").strip()
    if not key:
        key = get_openai_api_key()
    if not key:
        return False, "Missing key — save one in Settings or set OPENAI_API_KEY."

    settings = db.get_api_settings()
    if settings.get("openai_enabled") == 0:
        return False, "OpenAI usage is disabled in Settings."

    try:
        from openai import OpenAI
    except ImportError:
        return False, "openai package not installed."

    try:
        client = OpenAI(api_key=key, timeout=20.0)
        client.models.list()
        return True, "OpenAI key works."
    except Exception as e:
        err = str(e)
        if "401" in err or "invalid" in err.lower() or "authentication" in err.lower():
            return False, "Invalid key — check the value and try again."
        return False, f"API error: {err[:200]}"
