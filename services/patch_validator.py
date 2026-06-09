"""Validate patch proposals before approval or apply."""
from pathlib import Path
from typing import Optional

from config import (
    MAX_PATCH_FIND_LEN,
    MAX_PATCH_OPERATIONS,
    MAX_PATCH_REPLACE_LEN,
    MAX_PATCH_TOTAL_DELTA,
    PATCH_ALLOWED_OPS,
)
from tools import file_tools


def validate_patch_proposal(
    proposal: dict,
    workspace_folder: str,
) -> tuple[bool, list[str]]:
    """
    Returns (is_valid, error_messages).
    """
    errors: list[str] = []

    target = (proposal.get("target_file") or "").strip()
    if not target:
        errors.append("Missing target_file")
        return False, errors

    if not workspace_folder:
        errors.append("Workspace folder not configured")
        return False, errors

    try:
        full_path = file_tools.resolve_workspace_file_path(workspace_folder, target)
    except ValueError as e:
        errors.append(str(e))
        return False, errors

    path = Path(full_path)
    if not path.exists():
        errors.append(f"File does not exist: {target}")
        return False, errors
    if not path.is_file():
        errors.append("Target is not a file")
        return False, errors

    blocked, reason = file_tools.is_chat_file_blocked(path)
    if blocked:
        errors.append(f"Protected file blocked: {reason}")

    if path.suffix.lower() not in file_tools.TEXT_EXTENSIONS and path.suffix:
        errors.append(f"Not a supported text file type: {path.suffix}")

    operations = proposal.get("operations") or []
    if not operations:
        errors.append("No operations defined")
    if len(operations) > MAX_PATCH_OPERATIONS:
        errors.append(f"Too many operations (max {MAX_PATCH_OPERATIONS})")

    total_delta = 0
    for i, op in enumerate(operations):
        op_type = op.get("type")
        if op_type not in PATCH_ALLOWED_OPS:
            errors.append(f"Operation {i + 1}: unsupported type '{op_type}'")
            continue

        if op_type == "replace":
            find = op.get("find", "")
            replace = op.get("replace", "")
            if not find:
                errors.append(f"Operation {i + 1}: replace requires non-empty 'find'")
            if len(find) > MAX_PATCH_FIND_LEN:
                errors.append(f"Operation {i + 1}: find string too long")
            if len(replace) > MAX_PATCH_REPLACE_LEN:
                errors.append(f"Operation {i + 1}: replace string too long")
            total_delta += abs(len(replace) - len(find))
            if _dangerous_replace(find, replace):
                errors.append(f"Operation {i + 1}: blocked replace pattern (mass delete/overwrite)")

        elif op_type == "append":
            text = op.get("replace", op.get("text", ""))
            if not text:
                errors.append(f"Operation {i + 1}: append requires content")
            total_delta += len(text)

        elif op_type in ("insert_after", "insert_before"):
            anchor = op.get("find", "")
            text = op.get("replace", op.get("text", ""))
            if not anchor:
                errors.append(f"Operation {i + 1}: {op_type} requires 'find' anchor")
            if not text:
                errors.append(f"Operation {i + 1}: {op_type} requires content to insert")
            total_delta += len(text)

    if total_delta > MAX_PATCH_TOTAL_DELTA:
        errors.append(f"Patch too large (max delta ~{MAX_PATCH_TOTAL_DELTA} chars)")

    risk = proposal.get("risk_level", "Medium")
    if risk not in ("Low", "Medium", "High"):
        errors.append("Invalid risk_level")

    return len(errors) == 0, errors


def _dangerous_replace(find: str, replace: str) -> bool:
    """Block near-full-file deletion or emptying."""
    if len(find) < 20:
        return False
    if replace == "" and len(find) > 500:
        return True
    if len(replace) < 5 and len(find) > 2000:
        return True
    return False


def resolve_target_path(workspace_folder: str, target_file: str) -> Optional[str]:
    try:
        return file_tools.resolve_workspace_file_path(workspace_folder, target_file)
    except ValueError:
        return None
