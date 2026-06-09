"""Detect demo/temp workspaces for safe bulk cleanup."""
from __future__ import annotations

import re
from typing import Optional

_DEMO_NAME_RE = re.compile(r"(test|chattest|codetest|demo)", re.I)


def is_demo_workspace(workspace: dict) -> bool:
    name = workspace.get("name") or ""
    folder = (workspace.get("folder_path") or "").lower()
    if _DEMO_NAME_RE.search(name):
        return True
    if "/var/folders/" in folder or "/tmp/" in folder:
        return True
    if folder.startswith("/private/var/folders/"):
        return True
    return False


def list_demo_workspaces(all_workspaces: Optional[list] = None) -> list[dict]:
    import db
    rows = all_workspaces if all_workspaces is not None else db.list_workspaces()
    return [w for w in rows if is_demo_workspace(w)]
