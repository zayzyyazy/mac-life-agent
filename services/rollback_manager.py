"""Snapshot and rollback for patched files."""
import hashlib
from pathlib import Path
from typing import Optional

import db
from config import SNAPSHOTS_DIR


def ensure_snapshots_dir() -> Path:
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    return SNAPSHOTS_DIR


def create_snapshot(
    file_path: str,
    content: str,
    workspace_id: Optional[int],
    patch_history_id: Optional[int] = None,
    label: str = "pre_patch",
) -> int:
    """Save file content to disk + DB. Returns snapshot id."""
    ensure_snapshots_dir()
    path = Path(file_path)
    content_hash = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()[:16]
    snap_name = f"{path.name}.{content_hash}.snap"
    snap_path = SNAPSHOTS_DIR / snap_name
    snap_path.write_text(content, encoding="utf-8")

    snap_id = db.create_rollback_snapshot({
        "workspace_id": workspace_id,
        "file_path": str(path.resolve()),
        "relative_path": "",
        "snapshot_path": str(snap_path),
        "content_hash": content_hash,
        "patch_history_id": patch_history_id,
        "label": label,
    })
    return snap_id


def restore_snapshot(snapshot_id: int, workspace_id: Optional[int] = None) -> tuple[bool, str]:
    """Restore file from snapshot (used after rollback approval)."""
    snap = db.get_rollback_snapshot(snapshot_id)
    if not snap:
        return False, "Snapshot not found"

    snap_path = Path(snap["snapshot_path"])
    if not snap_path.exists():
        return False, "Snapshot file missing on disk"

    target = Path(snap["file_path"])
    if not target.parent.exists():
        return False, "Target directory missing"

    content = snap_path.read_text(encoding="utf-8", errors="replace")

    # Backup current before restore
    if target.exists():
        current = target.read_text(encoding="utf-8", errors="replace")
        create_snapshot(
            str(target),
            current,
            workspace_id or snap.get("workspace_id"),
            label="pre_rollback",
        )

    target.write_text(content, encoding="utf-8")

    db.log_action(
        action_type="rollback_restore",
        message=f"Restored {target.name} from snapshot #{snapshot_id}",
        workspace_id=workspace_id or snap.get("workspace_id"),
    )
    return True, f"Restored {target} from snapshot #{snapshot_id}"
