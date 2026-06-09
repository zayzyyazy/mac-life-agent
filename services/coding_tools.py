"""Coding tool detection and recommendations."""
import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional

import db
from config import CODING_TOOL_TYPES


CURSOR_APP_PATHS = [
    "/Applications/Cursor.app",
    "/Applications/Cursor.app/Contents/MacOS/Cursor",
]


def detect_coding_tools() -> list[dict]:
    """
    Probe macOS/local environment and update coding_tools rows.
    Does not launch anything.
    """
    detections = {
        "cursor": _detect_cursor(),
        "claude_code": _detect_claude_cli(),
        "openai_codex": _detect_openai(),
        "terminal": {"installed_status": "available", "launch_command": ""},
        "patch_engine": {
            "installed_status": "available",
            "launch_command": "",
            "notes": "Internal — Patch Review / Patch Plans",
        },
    }

    names = {
        "cursor": "Cursor",
        "claude_code": "Claude Code",
        "openai_codex": "OpenAI / Codex",
        "terminal": "Terminal",
        "patch_engine": "Internal Patch Engine",
    }

    results = []
    for tool_type in CODING_TOOL_TYPES:
        info = detections.get(tool_type, {"installed_status": "unknown"})
        row_id = db.upsert_coding_tool_by_type(tool_type, {
            "name": names.get(tool_type, tool_type),
            "tool_type": tool_type,
            "installed_status": info.get("installed_status", "unknown"),
            "launch_command": info.get("launch_command", ""),
            "notes": info.get("notes", ""),
        })
        tool = db.get_coding_tool(row_id)
        if tool:
            results.append(tool)
    return results


def _detect_cursor() -> dict:
    for p in CURSOR_APP_PATHS:
        if Path(p).exists():
            return {
                "installed_status": "installed",
                "launch_command": f'open -a "Cursor"',
                "notes": f"Found at {p}",
            }
    if shutil.which("cursor"):
        return {
            "installed_status": "installed",
            "launch_command": "cursor",
            "notes": "cursor CLI on PATH",
        }
    return {
        "installed_status": "not_found",
        "launch_command": 'open -a "Cursor"',
        "notes": "Install Cursor.app or cursor CLI",
    }


def _detect_claude_cli() -> dict:
    path = shutil.which("claude")
    if path:
        return {
            "installed_status": "installed",
            "launch_command": path,
            "notes": "claude CLI available",
        }
    return {
        "installed_status": "not_found",
        "launch_command": "claude",
        "notes": "Install Claude Code CLI — copy prompts manually until installed",
    }


def _detect_openai() -> dict:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        try:
            from agent import get_openai_api_key
            key = get_openai_api_key()
        except Exception:
            key = ""
    if key:
        return {
            "installed_status": "configured",
            "launch_command": "",
            "notes": "API key available (Agent Chat / Codex-style prompts)",
        }
    return {
        "installed_status": "not_configured",
        "launch_command": "",
        "notes": "Set OPENAI_API_KEY in env or Settings",
    }


def list_coding_tools(refresh: bool = False) -> list[dict]:
    if refresh:
        return detect_coding_tools()
    tools = db.list_coding_tools()
    if not tools:
        return detect_coding_tools()
    return tools


def save_coding_tool(data: dict) -> int:
    return db.save_coding_tool(data)


def get_tool_recommendation(
    task_type: str,
    repo_profile: Optional[dict] = None,
) -> dict:
    """Suggest tool_type + reason from task type and stack."""
    stack = (repo_profile or {}).get("detected_stack", "").lower()
    tt = (task_type or "Feature").strip()

    if tt in ("UI", "Refactor") or "streamlit" in stack or "next" in stack:
        return {
            "tool_type": "cursor",
            "name": "Cursor",
            "reason": "UI/component/refactor work fits IDE-assisted editing in Cursor.",
        }
    if tt in ("Bug", "Test") or "pytest" in (repo_profile or {}).get("test_command", ""):
        return {
            "tool_type": "claude_code",
            "name": "Claude Code",
            "reason": "Debugging, tests, and terminal workflows suit Claude Code CLI.",
        }
    if tt in ("Review", "Docs", "Feature") and tt != "Bug":
        return {
            "tool_type": "openai_codex",
            "name": "OpenAI / Codex",
            "reason": "Planning, review, and structured output via OpenAI-style prompts.",
        }
    if tt == "Bug" and "small" in str(repo_profile):
        pass
    return {
        "tool_type": "cursor",
        "name": "Cursor",
        "reason": "Default for repo changes — switch tool if you prefer CLI or patches only.",
    }


def tool_type_from_preference(preference: str) -> str:
    """Map UI preference label to tool_type."""
    mapping = {
        "Auto": "auto",
        "Cursor": "cursor",
        "Claude Code": "claude_code",
        "OpenAI-Codex": "openai_codex",
        "OpenAI / Codex": "openai_codex",
        "Patch Engine": "patch_engine",
        "Terminal": "terminal",
    }
    return mapping.get(preference, preference.lower().replace(" ", "_").replace("/", "_"))
