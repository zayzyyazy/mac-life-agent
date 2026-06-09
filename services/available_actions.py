"""Catalog of what the app can do — for Settings / help."""
from __future__ import annotations

AVAILABLE_ACTIONS = [
    {
        "name": "Inspect file",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "Reads safe preview; saves inspection draft.",
    },
    {
        "name": "Summarize file",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "OpenAI if key configured, else template.",
    },
    {
        "name": "Make checklist",
        "approval": "Yes (or save draft from chat)",
        "writes_disk": "No",
        "note": "Saves checklist artifact.",
    },
    {
        "name": "Create draft",
        "approval": "No (from chat button)",
        "writes_disk": "No",
        "note": "Saves to drafts table only.",
    },
    {
        "name": "Propose terminal command",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "Allowlisted commands only; claude opens Terminal.",
    },
    {
        "name": "Propose file edit draft",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "Saves edit proposal — use apply_patch to write.",
    },
    {
        "name": "Apply patch",
        "approval": "Yes",
        "writes_disk": "Yes",
        "note": "Single file; snapshot + rollback.",
    },
    {
        "name": "Open in Cursor",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "macOS open -a Cursor.",
    },
    {
        "name": "Open Terminal in repo",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "Opens Terminal with cd.",
    },
    {
        "name": "Create patch plan",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "Plan in DB; split before file changes.",
    },
    {
        "name": "Send email / Telegram / Social",
        "approval": "Yes",
        "writes_disk": "No",
        "note": "MVP: not connected — drafts only.",
    },
]
