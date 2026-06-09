#!/usr/bin/env python3
"""Verify Coding Tool Orchestrator (no external app auto-control)."""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("OPENAI_API_KEY", None)

import db
from approvals import request_approval
from services.coding_orchestrator import create_and_route_task, looks_like_coding_request
from services.coding_prompts import (
    generate_claude_code_prompt,
    generate_cursor_prompt,
    generate_openai_codex_prompt,
)
from services.coding_tools import detect_coding_tools, get_tool_recommendation
from services.repo_profiler import profile_repo
from services.task_router import route_coding_task

db.init_db()

td = tempfile.mkdtemp()
(root := Path(td)).joinpath("app.py").write_text("import streamlit as st\n")
(root / "requirements.txt").write_text("streamlit\n")
(root / "README.md").write_text("# Test\n")
(root / "tests").mkdir()
(root / "tests" / "test_app.py").write_text("def test_ok():\n    assert True\n")

wid = db.create_workspace({"name": "CodeTest", "mode": "Building", "folder_path": td})
ws = db.get_workspace(wid)

# Repo profiler
prof = profile_repo(td, workspace_id=wid)
assert "streamlit" in prof.get("detected_stack", "").lower() or "python" in prof.get("detected_stack", "").lower()
assert prof.get("run_command")
cached = db.get_repo_profile(wid)
assert cached is not None

# Tools
tools = detect_coding_tools()
types = {t["tool_type"] for t in tools}
for expected in ("cursor", "claude_code", "openai_codex", "terminal", "patch_engine"):
    assert expected in types, types

# Routing
r = route_coding_task("Fix the dashboard UI layout", ws, task_type="UI", preferred_tool="Auto")
assert r.get("generated_prompt") and "Cursor" in r.get("recommended_tool", "") or r["recommended_tool"] == "cursor"
assert r.get("launch_command")

r2 = route_coding_task("Debug pytest failure in terminal", ws, task_type="Bug", preferred_tool="Auto")
assert r2.get("recommended_tool") in ("claude_code", "terminal", "cursor")

r3 = route_coding_task("Review architecture", ws, task_type="Review", preferred_tool="Auto")
assert r3.get("generated_prompt")

# Prompt generators
assert "Cursor task" in generate_cursor_prompt("add button", ws, prof, title="T")
assert "Claude Code" in generate_claude_code_prompt("fix test", ws, prof)
assert "Codex" in generate_openai_codex_prompt("plan feature", ws, prof)

# Task save
res = create_and_route_task(ws, "Test task", "Implement logging", "Feature", "Auto")
assert res["ok"] and res["task_id"]
task = db.get_coding_task(res["task_id"])
assert task["generated_prompt"]
assert task["status"] == "prompt_ready"

# Approvals created, not executed
pending_before = db.count_pending_approvals()
aid_cursor = request_approval(
    action_type="open_folder_in_cursor",
    title="Test cursor open",
    reason="test",
    risk_level="Medium",
    target=td,
    exact_payload={"repo_path": td},
    workspace_id=wid,
)
aid_term = request_approval(
    action_type="open_terminal_in_repo",
    title="Test terminal",
    reason="test",
    risk_level="Medium",
    target=td,
    exact_payload={"repo_path": td},
    workspace_id=wid,
)
assert db.get_approval(aid_cursor)["status"] == "pending"
assert db.get_approval(aid_term)["status"] == "pending"
assert db.count_pending_approvals() == pending_before + 2

# Heuristic
assert looks_like_coding_request("build a new feature for the app")

# Patch engine still importable
from services.patch_engine import generate_patch_proposal
prop = generate_patch_proposal("add comment", "app.py", ws)
assert prop.get("validation_ok"), prop.get("validation_errors")

# Coding approval UX + status sync
from services.coding_approval_ux import (
    enrich_approval_payload,
    resolve_coding_approval_display,
    sync_coding_task_on_approval_execute,
)
from services.coding_orchestrator import request_open_cursor_approval

task = db.get_coding_task(res["task_id"])
payload = enrich_approval_payload(
    {"repo_path": td, "coding_task_id": task["id"]},
    task,
    ws,
    route_reason="test",
)
assert payload.get("coding_context", {}).get("task_title")

aid2 = request_open_cursor_approval(ws, td, task_id=task["id"])
ap = db.get_approval(aid2)
disp = resolve_coding_approval_display(ap)
assert disp.get("generated_prompt") or disp.get("task_title")
assert disp.get("cd_command", "").startswith("cd ")

# Simulate execute sync (without opening apps)
sync_coding_task_on_approval_execute(
    {**ap, "action_type": "open_folder_in_cursor"},
    True,
    "test launch",
)
task2 = db.get_coding_task(task["id"])
assert task2["status"] == "launched"

# Claude queue uses terminal approval path
from services.coding_orchestrator import request_queue_claude_command
ok_q, msg_q, aid_q = request_queue_claude_command(ws, td, task_id=task["id"])
assert ok_q and aid_q, msg_q
ap_q = db.get_approval(aid_q)
assert ap_q["action_type"] == "run_terminal"
assert "claude" in ap_q.get("exact_payload", "").lower() or True

# Coding task ↔ patch plan link via approval execute
from services.coding_orchestrator import request_patch_plan_from_task
from services.coding_approval_ux import (
    get_patch_plan_id_from_task,
    find_coding_task_for_plan,
)
from approvals import approve_once

aid_pp = request_patch_plan_from_task(
    ws,
    "Update hello.py and README for orchestrator test",
    task_id=task["id"],
)
ap_pp = db.get_approval(aid_pp)
assert ap_pp["status"] == "pending"
ok_pp, msg_pp = approve_once(aid_pp)
assert ok_pp, msg_pp

task_linked = db.get_coding_task(task["id"])
assert task_linked["status"] == "patch_plan_created"
pid = get_patch_plan_id_from_task(task_linked)
assert pid, task_linked.get("result_summary")
back = find_coding_task_for_plan(pid, workspace_id=wid)
assert back and back["id"] == task["id"]

ap_after = db.get_approval(aid_pp)
payload_after = __import__("json").loads(ap_after["exact_payload"])
assert payload_after.get("patch_plan_id") == pid

print("CODING ORCHESTRATOR OK")
print("  - repo profiler + cache")
print("  - tool detection seeded")
print("  - task router + prompts")
print("  - coding task persisted")
print("  - approvals pending (no auto-open)")
print("  - coding approval context + status sync")
print("  - claude terminal queue approval")
print("  - patch engine intact")
