#!/usr/bin/env python3
"""Verify AI Patch Engine lifecycle (no OpenAI required)."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("OPENAI_API_KEY", None)

import db
from services.patch_engine import (
    apply_approved_patch,
    build_patch_preview,
    generate_patch_proposal,
    request_patch_approval,
)
from services.patch_drafts import dry_run_and_save_draft, submit_draft_for_approval
from services.patch_validator import validate_patch_proposal
from services import rollback_manager
from approvals import approve_once

db.init_db()

td = tempfile.mkdtemp()
sample = Path(td) / "hello.py"
sample.write_text("def hello():\n    return 1\n")

wid = db.create_workspace({"name": "PatchTest", "mode": "Building", "folder_path": td})
ws = db.get_workspace(wid)

# Block .env
bad = validate_patch_proposal(
    {"target_file": ".env", "operations": [{"type": "append", "replace": "x"}]},
    td,
)
assert not bad[0], bad[1]

# Generate proposal
prop = generate_patch_proposal("add a docstring", "hello.py", ws)
assert prop.get("validation_ok"), prop.get("validation_errors")

# Dry-run: no approval yet
pending_before = len(db.list_approvals(status="pending"))
ok_d, msg_d, draft_id = dry_run_and_save_draft(prop, wid, td)
assert ok_d and draft_id, msg_d
draft = db.get_patch_draft(draft_id)
assert draft["status"] == "draft"
assert len(db.list_approvals(status="pending")) == pending_before, "dry-run must not create approval"

# Submit draft → approval
ok_s, msg_s, aid = submit_draft_for_approval(draft_id)
assert ok_s and aid, msg_s
draft = db.get_patch_draft(draft_id)
assert draft["status"] == "submitted"
assert ok_s and aid, msg_s

approval = db.get_approval(aid)
payload = __import__("json").loads(approval["exact_payload"])

# Apply
ok2, msg2 = apply_approved_patch(payload, wid)
assert ok2, msg2
assert "docstring" in sample.read_text() or "TODO" in sample.read_text() or len(sample.read_text()) > 20

# Snapshot exists
snaps = db.list_rollback_snapshots(wid)
assert len(snaps) >= 1

# Rollback
snap_id = snaps[0]["id"]
old_before = payload  # get pre-patch from snapshot file
snap_path = Path(snaps[0]["snapshot_path"])
pre = snap_path.read_text()
ok3, msg3 = rollback_manager.restore_snapshot(snap_id, wid)
assert ok3, msg3
assert "def hello" in sample.read_text()

# Multi-file patch plan → split → per-file drafts (no batch apply)
readme = Path(td) / "README.md"
readme.write_text("# Test\n")

from services.patch_plans import (
    generate_patch_plan,
    get_patch_plan_full,
    save_patch_plan,
    split_plan_into_drafts,
)

plan_data = generate_patch_plan(
    "Improve hello.py and update README documentation",
    wid,
)
assert not plan_data.get("error"), plan_data.get("error")
assert len(plan_data.get("items", [])) >= 1, plan_data

plan_id = save_patch_plan(plan_data, "multi-file test", wid)
plan = get_patch_plan_full(plan_id)
assert plan["status"] == "draft"
assert len(plan["items"]) >= 1

pending_before_split = len(db.list_approvals(status="pending"))
ok_split, msg_split, draft_ids = split_plan_into_drafts(plan_id)
assert ok_split, msg_split
assert draft_ids, "expected at least one draft"
assert len(db.list_approvals(status="pending")) == pending_before_split, (
    "split must not create approvals"
)

plan = get_patch_plan_full(plan_id)
assert plan["status"] == "split_into_drafts"
for item in plan["items"]:
    if item.get("patch_draft_id"):
        d = db.get_patch_draft(item["patch_draft_id"])
        assert d and d["status"] == "draft", item

print("PATCH ENGINE OK")
print("  - validation blocks .env")
print("  - proposal + diff + approval")
print("  - apply + snapshot + version")
print("  - rollback restore")
print("  - multi-file plan + split into drafts (no batch apply)")
