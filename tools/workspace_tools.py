"""Workspace helpers."""
from pathlib import Path
from typing import Optional

import db
from tools import file_tools


def validate_folder_path(path_str: str) -> tuple[bool, str]:
    if not path_str.strip():
        return False, "Path is empty"
    p = Path(path_str).expanduser()
    if not p.exists():
        return False, f"Path does not exist: {p}"
    if not p.is_dir():
        return False, f"Not a directory: {p}"
    return True, str(p.resolve())


def get_workspace_summary(workspace_id: int) -> str:
    ws = db.get_workspace(workspace_id)
    if not ws:
        return "Workspace not found"
    lines = [
        f"**{ws['name']}** · {ws['mode']}",
        f"Folder: `{ws.get('folder_path') or 'not set'}`",
        f"Priority: {ws.get('current_priority') or '—'}",
    ]
    if ws.get("folder_path"):
        lines.append("")
        lines.append(file_tools.list_workspace_files(ws["folder_path"]))
    return "\n".join(lines)
