"""Apply patch operations in memory and generate unified diffs."""
import difflib
from typing import Optional


class PatchApplyError(Exception):
    pass


def apply_operations(content: str, operations: list) -> str:
    """Apply operations sequentially to content (in-memory only)."""
    result = content
    for i, op in enumerate(operations):
        op_type = op.get("type")
        if op_type == "replace":
            find = op.get("find", "")
            replace = op.get("replace", "")
            count = result.count(find)
            if count == 0:
                raise PatchApplyError(f"Operation {i + 1}: text not found for replace")
            if count > 1:
                raise PatchApplyError(
                    f"Operation {i + 1}: find text appears {count} times; must be unique"
                )
            result = result.replace(find, replace, 1)

        elif op_type == "append":
            text = op.get("replace", op.get("text", ""))
            if not result.endswith("\n") and result and not text.startswith("\n"):
                result += "\n"
            result += text

        elif op_type == "insert_after":
            anchor = op.get("find", "")
            text = op.get("replace", op.get("text", ""))
            idx = result.find(anchor)
            if idx < 0:
                raise PatchApplyError(f"Operation {i + 1}: anchor not found for insert_after")
            pos = idx + len(anchor)
            result = result[:pos] + text + result[pos:]

        elif op_type == "insert_before":
            anchor = op.get("find", "")
            text = op.get("replace", op.get("text", ""))
            idx = result.find(anchor)
            if idx < 0:
                raise PatchApplyError(f"Operation {i + 1}: anchor not found for insert_before")
            result = result[:idx] + text + result[idx:]

        else:
            raise PatchApplyError(f"Operation {i + 1}: unknown type {op_type}")

    return result


def unified_diff(old: str, new: str, filename: str = "file") -> str:
    """Generate unified diff string for preview."""
    old_lines = old.splitlines(keepends=True)
    new_lines = new.splitlines(keepends=True)
    if not old_lines and old == "":
        old_lines = [""]
    if not new_lines and new == "":
        new_lines = [""]
    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=f"a/{filename}",
        tofile=f"b/{filename}",
        lineterm="",
    )
    return "\n".join(diff) if diff else "(no changes)"


def diff_stats(old: str, new: str) -> dict:
    """Line-level stats for patch review UI."""
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    added = removed = unchanged = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            unchanged += i2 - i1
        elif tag == "delete":
            removed += i2 - i1
        elif tag == "insert":
            added += j2 - j1
        elif tag == "replace":
            removed += i2 - i1
            added += j2 - j1
    return {
        "lines_added": added,
        "lines_removed": removed,
        "lines_unchanged": unchanged,
        "chars_old": len(old),
        "chars_new": len(new),
    }
