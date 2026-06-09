"""Human-readable approval card copy: what happens / what does not."""
from __future__ import annotations

from typing import Optional


def describe_approval(action_type: str, payload: Optional[dict] = None) -> dict:
    payload = payload or {}
    descriptions = {
        "apply_patch": {
            "will": "Apply the approved diff to the target file on disk.",
            "wont": "Will not change any other files in this step.",
            "result": "File updated, rollback snapshot saved, patch history recorded.",
        },
        "rollback_file": {
            "will": "Restore the file from the saved rollback snapshot.",
            "wont": "Will not delete the snapshot after restore.",
            "result": "File content reverted to snapshot version.",
        },
        "open_folder_in_cursor": {
            "will": "Open the workspace folder in Cursor (macOS).",
            "wont": "Will not edit files or run commands automatically.",
            "result": "Cursor opens, or you get a copy-ready command if launch fails.",
        },
        "open_terminal_in_repo": {
            "will": "Open Terminal at the repo folder (macOS).",
            "wont": "Will not run shell commands for you.",
            "result": "Terminal window with cd to repo, or copy-ready cd command.",
        },
        "run_terminal": {
            "will": "Run the approved allowlisted command and capture output.",
            "wont": "Will not run blocked or interactive TTY commands in the background.",
            "result": "stdout/stderr saved to Terminal Queue and audit log.",
        },
        "create_patch_plan": {
            "will": "Generate and save a multi-file patch plan in the database.",
            "wont": "Will not modify files until you split drafts and approve each file.",
            "result": "Patch plan created — open Patch Plans to review and split.",
        },
        "run_codex_task": {
            "will": "Save the Codex/OpenAI prompt as a draft artifact (MVP).",
            "wont": "Will not auto-call external APIs unless you add run_openai_task later.",
            "result": "Draft saved with prompt text — copy from Coding Mission Control.",
        },
        "summarize_file": {
            "will": "Read a safe preview of the file and save a summary draft.",
            "wont": "Will not edit the source file.",
            "result": "New artifact draft with summary (OpenAI if key configured).",
        },
        "inspect_file": {
            "will": "Read a safe preview and save an inspection/issues draft.",
            "wont": "Will not edit the source file.",
            "result": "New artifact draft with findings.",
        },
        "make_checklist": {
            "will": "Save a checklist as a draft artifact.",
            "wont": "Will not create files on disk.",
            "result": "Checklist draft saved.",
        },
        "create_draft": {
            "will": "Save the proposed content as a draft.",
            "wont": "Will not send email, post social, or write files.",
            "result": "Draft saved in the app database.",
        },
        "propose_edit": {
            "will": "Save an edit proposal draft with suggested content (no file write).",
            "wont": "Will not modify the target file until a separate patch approval.",
            "result": "Edit proposal draft — review in drafts, then Patch Review if needed.",
        },
        "create_file": {
            "will": "Create a new file with the approved content.",
            "wont": "Will not overwrite unrelated files.",
            "result": "File created at the target path.",
        },
        "edit_file": {
            "will": "Apply the approved edit to the target file.",
            "wont": "Will not touch other paths.",
            "result": "File updated.",
        },
        "send_email": {
            "will": "Attempt send only if SMTP/Gmail is connected.",
            "wont": "Not connected in MVP — draft-only.",
            "result": "Blocked in MVP; use Email Drafts instead.",
        },
        "send_telegram": {
            "will": "Attempt Telegram send if bot is configured.",
            "wont": "Not connected in MVP.",
            "result": "Blocked in MVP; use Telegram Drafts.",
        },
        "post_social": {
            "will": "Attempt social post if API connected.",
            "wont": "Not connected in MVP.",
            "result": "Blocked in MVP; use Social Drafts.",
        },
    }
    base = descriptions.get(
        action_type,
        {
            "will": "Execute the approved action using local safety rules.",
            "wont": "Will not bypass approval or run hidden automation.",
            "result": "See execution result below after you approve.",
        },
    )
    if action_type == "run_terminal" and payload.get("execution_mode") == "open_terminal_interactive":
        base = {
            "will": "Open Terminal in the repo with the command ready to paste/run.",
            "wont": "Will not run interactive claude in a hidden subprocess.",
            "result": "Terminal opened with cd + command guidance.",
        }
    return base
