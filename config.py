"""App configuration and constants."""
from pathlib import Path

# Project root (folder containing app.py)
ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "agent.db"

WORKSPACE_MODES = [
    "Building",
    "Uni",
    "Work",
    "Research",
    "Social",
    "Communications",
    "Personal",
]

RISK_LEVELS = ["Low", "Medium", "High"]
APPROVAL_STATUSES = ["pending", "approved", "rejected", "needs_edit", "executed", "failed"]

# Actions that never run without an approval card
APPROVAL_ACTION_TYPES = [
    "create_file",
    "edit_file",
    "overwrite_file",
    "append_file",
    "apply_patch",
    "rollback_file",
    "run_terminal",
    "send_email",
    "send_telegram",
    "post_social",
    "install_package",
    "open_app",
    "open_folder_in_cursor",
    "open_terminal_in_repo",
    "run_codex_task",
    "create_patch_plan",
]

# UI risk colors (Streamlit uses these in custom HTML / markdown)
RISK_COLORS = {
    "Low": "#22c55e",
    "Medium": "#eab308",
    "High": "#ef4444",
}

APP_TITLE = "Mac Life Agent"
APP_TAGLINE = "Local-first command center · Approval-based automation"

# OpenAI Agent Chat
OPENAI_ENV_VAR = "OPENAI_API_KEY"
OPENAI_MODEL = "gpt-4o-mini"
MAX_WORKSPACE_FILES_IN_PROMPT = 40
MAX_RECENT_ACTIONS_IN_PROMPT = 10
CHAT_HISTORY_MAX_MESSAGES = 8
FILE_PREVIEW_MAX_CHARS = 12000
MAX_SELECTABLE_FILES = 200
OPENAI_FILE_DRAFT_TIMEOUT_SEC = 45

# LLM proposed action types (chat only proposes; never executes)
CHAT_ACTION_TYPES = [
    "inspect_file",
    "summarize_file",
    "propose_edit",
    "terminal_command",
    "create_file",
    "edit_file",
    "create_draft",
    "make_checklist",
    "ask_clarifying_question",
    "draft_email",
    "draft_telegram",
    "draft_social",
    "claude_prompt",
    "create_patch_plan",
    "create_coding_task",
    "none",
]

# Chat actions that need Approval Center (not auto-run from chat button alone)
CHAT_APPROVAL_ACTION_TYPES = {
    "terminal_command",
    "propose_edit",
    "create_file",
    "edit_file",
    "summarize_file",
    "inspect_file",
    "apply_patch",
}

# AI Patch Engine
SNAPSHOTS_DIR = DATA_DIR / "snapshots"
MAX_PATCH_OPERATIONS = 10
MAX_PATCH_FIND_LEN = 8000
MAX_PATCH_REPLACE_LEN = 8000
MAX_PATCH_TOTAL_DELTA = 50000
PATCH_ALLOWED_OPS = {"replace", "append", "insert_after", "insert_before"}

# Patch draft lifecycle (UX labels)
PATCH_DRAFT_STATUSES = [
    "draft",
    "submitted",
    "approved",
    "applied",
    "rolled_back",
]
PATCH_CONTENT_STORE_MAX = 12000
SIDE_BY_SIDE_ROW_CAP = 400
# Prefer unified diff when file/pair rows exceed this (default toggle)
LARGE_DIFF_LINE_THRESHOLD = 150

# Multi-file patch plans (execution remains one file per approval)
PATCH_PLAN_STATUSES = [
    "draft",
    "split_into_drafts",
    "partially_applied",
    "applied",
    "cancelled",
]
PATCH_PLAN_ITEM_STATUSES = ["pending", "draft_created", "applied", "skipped"]
MAX_PATCH_PLAN_ITEMS = 8

# Coding Tool Orchestrator
CODING_TOOL_TYPES = [
    "cursor",
    "claude_code",
    "openai_codex",
    "terminal",
    "patch_engine",
]
CODING_TASK_TYPES = [
    "Feature",
    "Bug",
    "UI",
    "Refactor",
    "Test",
    "Review",
    "Docs",
]
CODING_TASK_STATUSES = [
    "draft",
    "routed",
    "prompt_ready",
    "awaiting_approval",
    "approved",
    "launched",
    "failed",
    "patch_plan_created",
    "codex_prompt_saved",
    "completed",
    "cancelled",
]
CODING_APPROVAL_ACTION_TYPES = [
    "open_app",
    "open_folder_in_cursor",
    "open_terminal_in_repo",
    "run_codex_task",
    "create_patch_plan",
]
