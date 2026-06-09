"""SQLite database layer for Mac Life Agent."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from config import DATA_DIR, DB_PATH


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables if they do not exist."""
    ensure_data_dir()
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT,
                background TEXT,
                goals TEXT,
                current_projects TEXT,
                university_info TEXT,
                work_info TEXT,
                research_interests TEXT,
                writing_tone TEXT,
                preferred_social_platforms TEXT,
                email_signature TEXT,
                telegram_notes TEXT,
                default_approval_style TEXT,
                onboarding_complete INTEGER DEFAULT 0,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS workspaces (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                mode TEXT NOT NULL,
                folder_path TEXT,
                description TEXT,
                goals TEXT,
                current_priority TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS workspace_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER NOT NULL,
                relative_path TEXT NOT NULL,
                file_type TEXT,
                last_read_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS memory_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                category TEXT,
                content TEXT,
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                suggestion_type TEXT,
                status TEXT DEFAULT 'new',
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS approval_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                action_type TEXT NOT NULL,
                title TEXT NOT NULL,
                reason TEXT,
                risk_level TEXT DEFAULT 'Medium',
                target TEXT,
                exact_payload TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                executed_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS action_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                approval_id INTEGER,
                action_type TEXT,
                message TEXT,
                success INTEGER DEFAULT 1,
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
                FOREIGN KEY (approval_id) REFERENCES approval_actions(id)
            );

            CREATE TABLE IF NOT EXISTS drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                draft_type TEXT NOT NULL,
                platform TEXT,
                title TEXT,
                content TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS api_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                openai_api_key TEXT,
                anthropic_api_key TEXT,
                gmail_enabled INTEGER DEFAULT 0,
                telegram_bot_token TEXT,
                telegram_chat_id TEXT,
                smtp_host TEXT,
                smtp_port TEXT,
                smtp_user TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS terminal_commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                approval_id INTEGER,
                command TEXT NOT NULL,
                working_directory TEXT,
                status TEXT DEFAULT 'queued',
                output TEXT,
                created_at TEXT,
                executed_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
                FOREIGN KEY (approval_id) REFERENCES approval_actions(id)
            );

            CREATE TABLE IF NOT EXISTS patch_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                approval_id INTEGER,
                target_file TEXT NOT NULL,
                proposal_json TEXT,
                diff_preview TEXT,
                risk_level TEXT DEFAULT 'Medium',
                status TEXT DEFAULT 'pending',
                snapshot_id INTEGER,
                created_at TEXT,
                applied_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS rollback_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                file_path TEXT NOT NULL,
                relative_path TEXT,
                snapshot_path TEXT NOT NULL,
                content_hash TEXT,
                patch_history_id INTEGER,
                label TEXT,
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
                FOREIGN KEY (patch_history_id) REFERENCES patch_history(id)
            );

            CREATE TABLE IF NOT EXISTS file_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                file_path TEXT NOT NULL,
                relative_path TEXT,
                version_label TEXT,
                content_hash TEXT,
                snapshot_id INTEGER,
                patch_history_id INTEGER,
                created_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id),
                FOREIGN KEY (snapshot_id) REFERENCES rollback_snapshots(id),
                FOREIGN KEY (patch_history_id) REFERENCES patch_history(id)
            );

            CREATE TABLE IF NOT EXISTS patch_drafts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                target_file TEXT NOT NULL,
                reason TEXT,
                risk_level TEXT DEFAULT 'Medium',
                operations_json TEXT,
                diff_text TEXT,
                diff_stats_json TEXT,
                old_content_preview TEXT,
                new_content_preview TEXT,
                status TEXT DEFAULT 'draft',
                patch_history_id INTEGER,
                approval_id INTEGER,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS patch_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                title TEXT NOT NULL,
                user_request TEXT,
                summary TEXT,
                status TEXT DEFAULT 'draft',
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS patch_plan_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                target_file TEXT NOT NULL,
                reason TEXT,
                risk_level TEXT DEFAULT 'Medium',
                change_summary TEXT,
                status TEXT DEFAULT 'pending',
                patch_draft_id INTEGER,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (plan_id) REFERENCES patch_plans(id)
            );

            CREATE TABLE IF NOT EXISTS coding_tools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                tool_type TEXT NOT NULL,
                installed_status TEXT DEFAULT 'unknown',
                launch_command TEXT,
                notes TEXT,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS coding_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER,
                title TEXT NOT NULL,
                user_request TEXT,
                selected_tool TEXT,
                task_type TEXT,
                status TEXT DEFAULT 'draft',
                generated_prompt TEXT,
                launch_command TEXT,
                result_summary TEXT,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );

            CREATE TABLE IF NOT EXISTS repo_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workspace_id INTEGER UNIQUE,
                repo_path TEXT NOT NULL,
                detected_stack TEXT,
                package_manager TEXT,
                main_files_json TEXT,
                test_command TEXT,
                run_command TEXT,
                notes TEXT,
                created_at TEXT,
                updated_at TEXT,
                FOREIGN KEY (workspace_id) REFERENCES workspaces(id)
            );
            """
        )
        _seed_coding_tools(conn)
        _migrate_api_settings_columns(conn)
        # Seed empty profile row
        row = conn.execute("SELECT id FROM user_profile WHERE id = 1").fetchone()
        if not row:
            conn.execute(
                "INSERT INTO user_profile (id, onboarding_complete, updated_at) VALUES (1, 0, ?)",
                (_utc_now(),),
            )
        api = conn.execute("SELECT id FROM api_settings WHERE id = 1").fetchone()
        if not api:
            conn.execute(
                "INSERT INTO api_settings (id, updated_at) VALUES (1, ?)",
                (_utc_now(),),
            )


def _migrate_api_settings_columns(conn: sqlite3.Connection) -> None:
    """Add optional settings columns on existing DBs."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(api_settings)").fetchall()}
    additions = [
        ("openai_enabled", "INTEGER DEFAULT 1"),
        ("openai_preferred_model", "TEXT"),
        ("openai_fallback_model", "TEXT"),
    ]
    for name, typedef in additions:
        if name not in cols:
            conn.execute(f"ALTER TABLE api_settings ADD COLUMN {name} {typedef}")


def clear_demo_workspaces() -> tuple[int, list[str]]:
    """Delete demo/temp workspaces only. Returns (count, names)."""
    demos = []
    from services.workspace_demo import is_demo_workspace

    for w in list_workspaces():
        if is_demo_workspace(w):
            demos.append(w)
    names = []
    for w in demos:
        ok, msg = delete_workspace(w["id"])
        if ok:
            names.append(w["name"])
    return len(names), names


def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[dict]:
    if row is None:
        return None
    return dict(row)


def _seed_coding_tools(conn: sqlite3.Connection) -> None:
    """Seed default coding tool profiles if table is empty."""
    count = conn.execute("SELECT COUNT(*) FROM coding_tools").fetchone()[0]
    if count > 0:
        return
    now = _utc_now()
    defaults = [
        ("Cursor", "cursor", "unknown", 'open -a "Cursor"', "IDE — UI/refactor workflows"),
        ("Claude Code", "claude_code", "unknown", "claude", "CLI agent — terminal/debug flows"),
        ("OpenAI / Codex", "openai_codex", "unknown", "", "Planning, review, structured output"),
        ("Terminal", "terminal", "available", "", "Shell in repo (approval-gated)"),
        ("Internal Patch Engine", "patch_engine", "available", "", "Dry-run patches & plans"),
    ]
    for name, tool_type, status, launch, notes in defaults:
        conn.execute(
            """
            INSERT INTO coding_tools
            (name, tool_type, installed_status, launch_command, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, tool_type, status, launch, notes, now, now),
        )


# --- User profile ---

def get_user_profile() -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()
    return _row_to_dict(row) or {}


def save_user_profile(data: dict) -> None:
    now = _utc_now()
    fields = [
        "name", "background", "goals", "current_projects",
        "university_info", "work_info", "research_interests",
        "writing_tone", "preferred_social_platforms", "email_signature",
        "telegram_notes", "default_approval_style",
    ]
    values = [data.get(f, "") for f in fields]
    values.append(1 if data.get("onboarding_complete") else 0)
    values.append(now)
    placeholders = ", ".join(f"{f} = ?" for f in fields)
    with get_connection() as conn:
        conn.execute(
            f"""
            UPDATE user_profile SET
                {placeholders},
                onboarding_complete = ?,
                updated_at = ?
            WHERE id = 1
            """,
            (*values,),
        )


# --- Workspaces ---

def list_workspaces(active_only: bool = False) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM workspaces"
        if active_only:
            q += " WHERE is_active = 1"
        q += " ORDER BY name"
        rows = conn.execute(q).fetchall()
    return [dict(r) for r in rows]


def get_workspace(workspace_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM workspaces WHERE id = ?", (workspace_id,)
        ).fetchone()
    return _row_to_dict(row)


def create_workspace(data: dict) -> int:
    now = _utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO workspaces
            (name, mode, folder_path, description, goals, current_priority,
             is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["name"],
                data["mode"],
                data.get("folder_path", ""),
                data.get("description", ""),
                data.get("goals", ""),
                data.get("current_priority", ""),
                1 if data.get("is_active", True) else 0,
                now,
                now,
            ),
        )
        return cur.lastrowid


def update_workspace(workspace_id: int, data: dict) -> None:
    now = _utc_now()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE workspaces SET
                name = ?, mode = ?, folder_path = ?, description = ?,
                goals = ?, current_priority = ?, is_active = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                data["name"],
                data["mode"],
                data.get("folder_path", ""),
                data.get("description", ""),
                data.get("goals", ""),
                data.get("current_priority", ""),
                1 if data.get("is_active", True) else 0,
                now,
                workspace_id,
            ),
        )


def delete_workspace(workspace_id: int) -> tuple[bool, str]:
    """Remove workspace and scoped rows. Does not delete files on disk."""
    ws = get_workspace(workspace_id)
    if not ws:
        return False, "Workspace not found"

    with get_connection() as conn:
        plan_ids = [
            r[0]
            for r in conn.execute(
                "SELECT id FROM patch_plans WHERE workspace_id = ?",
                (workspace_id,),
            ).fetchall()
        ]
        for pid in plan_ids:
            conn.execute("DELETE FROM patch_plan_items WHERE plan_id = ?", (pid,))
        conn.execute("DELETE FROM patch_plans WHERE workspace_id = ?", (workspace_id,))

        for table in (
            "patch_drafts",
            "patch_history",
            "rollback_snapshots",
            "file_versions",
            "coding_tasks",
            "repo_profiles",
            "terminal_commands",
            "drafts",
            "approval_actions",
            "action_logs",
            "suggestions",
            "memory_items",
            "workspace_files",
        ):
            conn.execute(
                f"DELETE FROM {table} WHERE workspace_id = ?",
                (workspace_id,),
            )
        conn.execute("DELETE FROM workspaces WHERE id = ?", (workspace_id,))

    return True, f"Workspace '{ws['name']}' and related data removed."


def delete_approval(approval_id: int) -> tuple[bool, str]:
    approval = get_approval(approval_id)
    if not approval:
        return False, "Approval not found"
    with get_connection() as conn:
        conn.execute("DELETE FROM action_logs WHERE approval_id = ?", (approval_id,))
        conn.execute(
            "UPDATE terminal_commands SET approval_id = NULL WHERE approval_id = ?",
            (approval_id,),
        )
        conn.execute("DELETE FROM approval_actions WHERE id = ?", (approval_id,))
    return True, f"Approval #{approval_id} deleted."


def get_draft(draft_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    return _row_to_dict(row)


def delete_draft(draft_id: int) -> tuple[bool, str]:
    draft = get_draft(draft_id)
    if not draft:
        return False, "Draft not found"
    with get_connection() as conn:
        conn.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))
    return True, f"Draft #{draft_id} deleted."


def get_latest_action_log_for_approval(approval_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM action_logs
            WHERE approval_id = ?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (approval_id,),
        ).fetchone()
    return _row_to_dict(row)


def save_openai_api_key(key: str) -> None:
    settings = get_api_settings()
    settings["openai_api_key"] = key.strip()
    save_api_settings(settings)


def clear_openai_api_key() -> None:
    save_openai_api_key("")


# --- Suggestions ---

def list_suggestions(workspace_id: Optional[int] = None, status: Optional[str] = None) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM suggestions WHERE 1=1"
        params: list[Any] = []
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        if status:
            q += " AND status = ?"
            params.append(status)
        q += " ORDER BY created_at DESC"
        rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


def add_suggestion(workspace_id: int, title: str, description: str, suggestion_type: str) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO suggestions
            (workspace_id, title, description, suggestion_type, status, created_at)
            VALUES (?, ?, ?, ?, 'new', ?)
            """,
            (workspace_id, title, description, suggestion_type, _utc_now()),
        )
        return cur.lastrowid


def update_suggestion_status(suggestion_id: int, status: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE suggestions SET status = ? WHERE id = ?",
            (status, suggestion_id),
        )


# --- Approvals ---

def create_approval(data: dict) -> int:
    payload = data.get("exact_payload")
    if isinstance(payload, dict):
        payload = json.dumps(payload)
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO approval_actions
            (workspace_id, action_type, title, reason, risk_level,
             target, exact_payload, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                data.get("workspace_id"),
                data["action_type"],
                data["title"],
                data.get("reason", ""),
                data.get("risk_level", "Medium"),
                data.get("target", ""),
                payload,
                _utc_now(),
            ),
        )
        return cur.lastrowid


def get_approval(approval_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM approval_actions WHERE id = ?", (approval_id,)
        ).fetchone()
    return _row_to_dict(row)


def list_approvals(
    status: Optional[str] = None,
    workspace_id: Optional[int] = None,
) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM approval_actions WHERE 1=1"
        params: list[Any] = []
        if status:
            q += " AND status = ?"
            params.append(status)
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        q += " ORDER BY created_at DESC"
        rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


def count_pending_approvals() -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) as c FROM approval_actions WHERE status = 'pending'"
        ).fetchone()
    return row["c"] if row else 0


def update_approval_status(approval_id: int, status: str, executed: bool = False) -> None:
    now = _utc_now() if executed else None
    with get_connection() as conn:
        if executed:
            conn.execute(
                """
                UPDATE approval_actions
                SET status = ?, executed_at = ?
                WHERE id = ?
                """,
                (status, now, approval_id),
            )
        else:
            conn.execute(
                "UPDATE approval_actions SET status = ? WHERE id = ?",
                (status, approval_id),
            )


# --- Action logs ---

def log_action(
    action_type: str,
    message: str,
    success: bool = True,
    workspace_id: Optional[int] = None,
    approval_id: Optional[int] = None,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO action_logs
            (workspace_id, approval_id, action_type, message, success, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                workspace_id,
                approval_id,
                action_type,
                message,
                1 if success else 0,
                _utc_now(),
            ),
        )
        return cur.lastrowid


def list_action_logs(limit: int = 200) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM action_logs
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


# --- Drafts ---

def save_draft(
    draft_type: str,
    content: str,
    workspace_id: Optional[int] = None,
    platform: str = "",
    title: str = "",
    metadata: Optional[dict] = None,
) -> int:
    meta = json.dumps(metadata or {})
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO drafts
            (workspace_id, draft_type, platform, title, content, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                workspace_id,
                draft_type,
                platform,
                title,
                content,
                meta,
                _utc_now(),
            ),
        )
        return cur.lastrowid


def list_drafts(draft_type: Optional[str] = None, workspace_id: Optional[int] = None) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM drafts WHERE 1=1"
        params: list[Any] = []
        if draft_type:
            q += " AND draft_type = ?"
            params.append(draft_type)
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        q += " ORDER BY created_at DESC"
        rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


# --- API settings ---

def get_api_settings() -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM api_settings WHERE id = 1").fetchone()
    return _row_to_dict(row) or {}


def save_api_settings(data: dict) -> None:
    current = get_api_settings()
    merged = {**current, **data}
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE api_settings SET
                openai_api_key = ?,
                anthropic_api_key = ?,
                gmail_enabled = ?,
                telegram_bot_token = ?,
                telegram_chat_id = ?,
                smtp_host = ?,
                smtp_port = ?,
                smtp_user = ?,
                openai_enabled = ?,
                openai_preferred_model = ?,
                openai_fallback_model = ?,
                updated_at = ?
            WHERE id = 1
            """,
            (
                merged.get("openai_api_key", ""),
                merged.get("anthropic_api_key", ""),
                1 if merged.get("gmail_enabled") else 0,
                merged.get("telegram_bot_token", ""),
                merged.get("telegram_chat_id", ""),
                merged.get("smtp_host", ""),
                merged.get("smtp_port", ""),
                merged.get("smtp_user", ""),
                1 if merged.get("openai_enabled", 1) else 0,
                merged.get("openai_preferred_model", ""),
                merged.get("openai_fallback_model", ""),
                _utc_now(),
            ),
        )


# --- Terminal commands ---

def queue_terminal_command(
    command: str,
    working_directory: str,
    workspace_id: Optional[int] = None,
    approval_id: Optional[int] = None,
) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO terminal_commands
            (workspace_id, approval_id, command, working_directory,
             status, created_at)
            VALUES (?, ?, ?, ?, 'queued', ?)
            """,
            (
                workspace_id,
                approval_id,
                command,
                working_directory,
                _utc_now(),
            ),
        )
        return cur.lastrowid


def list_terminal_commands(status: Optional[str] = None) -> list[dict]:
    with get_connection() as conn:
        if status:
            rows = conn.execute(
                "SELECT * FROM terminal_commands WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM terminal_commands ORDER BY created_at DESC"
            ).fetchall()
    return [dict(r) for r in rows]


def set_terminal_command_approval(cmd_id: int, approval_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE terminal_commands SET approval_id = ? WHERE id = ?",
            (approval_id, cmd_id),
        )


def update_terminal_command(cmd_id: int, status: str, output: str = "") -> None:
    now = _utc_now()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE terminal_commands
            SET status = ?, output = ?, executed_at = ?
            WHERE id = ?
            """,
            (status, output, now if status in ("executed", "failed") else None, cmd_id),
        )


def get_terminal_command(cmd_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM terminal_commands WHERE id = ?", (cmd_id,)
        ).fetchone()
    return _row_to_dict(row)


def update_approval_payload(approval_id: int, payload: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE approval_actions SET exact_payload = ? WHERE id = ?",
            (json.dumps(payload), approval_id),
        )


# --- Patch history ---

def create_patch_history(data: dict) -> int:
    proposal = data.get("proposal_json")
    if isinstance(proposal, dict):
        proposal = json.dumps(proposal)
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO patch_history
            (workspace_id, approval_id, target_file, proposal_json,
             diff_preview, risk_level, status, snapshot_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data.get("approval_id"),
                data["target_file"],
                proposal,
                data.get("diff_preview", ""),
                data.get("risk_level", "Medium"),
                data.get("status", "pending"),
                data.get("snapshot_id"),
                _utc_now(),
            ),
        )
        return cur.lastrowid


def get_patch_history(patch_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM patch_history WHERE id = ?", (patch_id,)
        ).fetchone()
    out = _row_to_dict(row)
    if out and out.get("proposal_json"):
        try:
            out["proposal_json"] = json.loads(out["proposal_json"])
        except json.JSONDecodeError:
            pass
    return out


def list_patch_history(
    workspace_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM patch_history WHERE 1=1"
        params: list[Any] = []
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        if status:
            q += " AND status = ?"
            params.append(status)
        q += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(q, params).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        if d.get("proposal_json"):
            try:
                d["proposal_json"] = json.loads(d["proposal_json"])
            except json.JSONDecodeError:
                pass
        result.append(d)
    return result


def update_patch_history(patch_id: int, data: dict) -> None:
    fields = []
    values = []
    for key in (
        "approval_id", "proposal_json", "diff_preview", "status",
        "snapshot_id", "risk_level",
    ):
        if key in data:
            val = data[key]
            if key == "proposal_json" and isinstance(val, dict):
                val = json.dumps(val)
            fields.append(f"{key} = ?")
            values.append(val)
    if "status" in data and data["status"] == "applied":
        fields.append("applied_at = ?")
        values.append(_utc_now())
    if not fields:
        return
    values.append(patch_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE patch_history SET {', '.join(fields)} WHERE id = ?",
            values,
        )


# --- Rollback snapshots ---

def create_rollback_snapshot(data: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO rollback_snapshots
            (workspace_id, file_path, relative_path, snapshot_path,
             content_hash, patch_history_id, label, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data["file_path"],
                data.get("relative_path", ""),
                data["snapshot_path"],
                data.get("content_hash", ""),
                data.get("patch_history_id"),
                data.get("label", "snapshot"),
                _utc_now(),
            ),
        )
        return cur.lastrowid


def get_rollback_snapshot(snapshot_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM rollback_snapshots WHERE id = ?", (snapshot_id,)
        ).fetchone()
    return _row_to_dict(row)


def list_rollback_snapshots(
    workspace_id: Optional[int] = None,
    limit: int = 50,
) -> list[dict]:
    with get_connection() as conn:
        if workspace_id is not None:
            rows = conn.execute(
                """
                SELECT * FROM rollback_snapshots
                WHERE workspace_id = ?
                ORDER BY created_at DESC LIMIT ?
                """,
                (workspace_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM rollback_snapshots ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(r) for r in rows]


# --- File versions ---

def create_file_version(data: dict) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO file_versions
            (workspace_id, file_path, relative_path, version_label,
             content_hash, snapshot_id, patch_history_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data["file_path"],
                data.get("relative_path", ""),
                data.get("version_label", ""),
                data.get("content_hash", ""),
                data.get("snapshot_id"),
                data.get("patch_history_id"),
                _utc_now(),
            ),
        )
        return cur.lastrowid


def list_file_versions(
    workspace_id: Optional[int] = None,
    file_path: Optional[str] = None,
    limit: int = 30,
) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM file_versions WHERE 1=1"
        params: list[Any] = []
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        if file_path:
            q += " AND file_path = ?"
            params.append(file_path)
        q += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


# --- Patch drafts (dry-run / review before approval) ---

def create_patch_draft(data: dict) -> int:
    ops = data.get("operations_json")
    if isinstance(ops, (list, dict)):
        ops = json.dumps(ops)
    stats = data.get("diff_stats_json")
    if isinstance(stats, dict):
        stats = json.dumps(stats)
    now = _utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO patch_drafts
            (workspace_id, target_file, reason, risk_level, operations_json,
             diff_text, diff_stats_json, old_content_preview, new_content_preview,
             status, patch_history_id, approval_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data["target_file"],
                data.get("reason", ""),
                data.get("risk_level", "Medium"),
                ops,
                data.get("diff_text", ""),
                stats,
                data.get("old_content_preview", ""),
                data.get("new_content_preview", ""),
                data.get("status", "draft"),
                data.get("patch_history_id"),
                data.get("approval_id"),
                now,
                now,
            ),
        )
        return cur.lastrowid


def get_patch_draft(draft_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM patch_drafts WHERE id = ?", (draft_id,)
        ).fetchone()
    return _row_to_dict(row)


def list_patch_drafts(
    workspace_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    with get_connection() as conn:
        q = "SELECT * FROM patch_drafts WHERE 1=1"
        params: list[Any] = []
        if workspace_id is not None:
            q += " AND workspace_id = ?"
            params.append(workspace_id)
        if status:
            q += " AND status = ?"
            params.append(status)
        q += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        rows = conn.execute(q, params).fetchall()
    return [dict(r) for r in rows]


def update_patch_draft(draft_id: int, data: dict) -> None:
    fields = []
    values = []
    for key in (
        "target_file", "reason", "risk_level", "operations_json", "diff_text",
        "diff_stats_json", "old_content_preview", "new_content_preview",
        "status", "patch_history_id", "approval_id",
    ):
        if key in data:
            val = data[key]
            if key == "operations_json" and isinstance(val, (list, dict)):
                val = json.dumps(val)
            if key == "diff_stats_json" and isinstance(val, dict):
                val = json.dumps(val)
            fields.append(f"{key} = ?")
            values.append(val)
    if not fields:
        return
    fields.append("updated_at = ?")
    values.append(_utc_now())
    values.append(draft_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE patch_drafts SET {', '.join(fields)} WHERE id = ?",
            values,
        )


def delete_patch_draft(draft_id: int) -> None:
    """Delete draft row only — never touches source files or snapshots."""
    with get_connection() as conn:
        conn.execute("DELETE FROM patch_drafts WHERE id = ?", (draft_id,))


def get_patch_draft_by_patch_history(patch_history_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM patch_drafts WHERE patch_history_id = ? ORDER BY id DESC LIMIT 1",
            (patch_history_id,),
        ).fetchone()
    return _row_to_dict(row)


def get_patch_draft_by_approval(approval_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM patch_drafts WHERE approval_id = ? ORDER BY id DESC LIMIT 1",
            (approval_id,),
        ).fetchone()
    return _row_to_dict(row)


# --- Patch plans (multi-file planning) ---

def create_patch_plan(data: dict) -> int:
    now = _utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO patch_plans
            (workspace_id, title, user_request, summary, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data["title"],
                data.get("user_request", ""),
                data.get("summary", ""),
                data.get("status", "draft"),
                now,
                now,
            ),
        )
        return cur.lastrowid


def get_patch_plan(plan_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM patch_plans WHERE id = ?", (plan_id,)).fetchone()
    return _row_to_dict(row)


def list_patch_plans(workspace_id: Optional[int] = None, limit: int = 50) -> list[dict]:
    with get_connection() as conn:
        if workspace_id is not None:
            rows = conn.execute(
                """
                SELECT * FROM patch_plans WHERE workspace_id = ?
                ORDER BY updated_at DESC LIMIT ?
                """,
                (workspace_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM patch_plans ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(r) for r in rows]


def update_patch_plan(plan_id: int, data: dict) -> None:
    fields = []
    values = []
    for key in ("title", "summary", "status", "user_request"):
        if key in data:
            fields.append(f"{key} = ?")
            values.append(data[key])
    if not fields:
        return
    fields.append("updated_at = ?")
    values.append(_utc_now())
    values.append(plan_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE patch_plans SET {', '.join(fields)} WHERE id = ?",
            values,
        )


def create_patch_plan_item(data: dict) -> int:
    now = _utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO patch_plan_items
            (plan_id, target_file, reason, risk_level, change_summary,
             status, patch_draft_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["plan_id"],
                data["target_file"],
                data.get("reason", ""),
                data.get("risk_level", "Medium"),
                data.get("change_summary", ""),
                data.get("status", "pending"),
                data.get("patch_draft_id"),
                now,
                now,
            ),
        )
        return cur.lastrowid


def list_patch_plan_items(plan_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM patch_plan_items WHERE plan_id = ? ORDER BY id",
            (plan_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def update_patch_plan_item(item_id: int, data: dict) -> None:
    fields = []
    values = []
    for key in (
        "target_file", "reason", "risk_level", "change_summary",
        "status", "patch_draft_id",
    ):
        if key in data:
            fields.append(f"{key} = ?")
            values.append(data[key])
    if not fields:
        return
    fields.append("updated_at = ?")
    values.append(_utc_now())
    values.append(item_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE patch_plan_items SET {', '.join(fields)} WHERE id = ?",
            values,
        )


def get_patch_plan_item_by_draft(draft_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM patch_plan_items WHERE patch_draft_id = ? LIMIT 1",
            (draft_id,),
        ).fetchone()
    return _row_to_dict(row)


# --- Coding tools ---

def list_coding_tools() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM coding_tools ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]


def get_coding_tool(tool_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM coding_tools WHERE id = ?", (tool_id,)
        ).fetchone()
    return _row_to_dict(row)


def get_coding_tool_by_type(tool_type: str) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM coding_tools WHERE tool_type = ? LIMIT 1",
            (tool_type,),
        ).fetchone()
    return _row_to_dict(row)


def save_coding_tool(data: dict) -> int:
    now = _utc_now()
    tool_id = data.get("id")
    if tool_id:
        fields = []
        values = []
        for key in (
            "name", "tool_type", "installed_status", "launch_command", "notes",
        ):
            if key in data:
                fields.append(f"{key} = ?")
                values.append(data[key])
        fields.append("updated_at = ?")
        values.append(now)
        values.append(tool_id)
        with get_connection() as conn:
            conn.execute(
                f"UPDATE coding_tools SET {', '.join(fields)} WHERE id = ?",
                values,
            )
        return tool_id
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO coding_tools
            (name, tool_type, installed_status, launch_command, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["name"],
                data["tool_type"],
                data.get("installed_status", "unknown"),
                data.get("launch_command", ""),
                data.get("notes", ""),
                now,
                now,
            ),
        )
        return cur.lastrowid


def upsert_coding_tool_by_type(tool_type: str, data: dict) -> int:
    existing = get_coding_tool_by_type(tool_type)
    if existing:
        save_coding_tool({**data, "id": existing["id"]})
        return existing["id"]
    return save_coding_tool({**data, "tool_type": tool_type})


# --- Coding tasks ---

def create_coding_task(data: dict) -> int:
    now = _utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO coding_tasks
            (workspace_id, title, user_request, selected_tool, task_type, status,
             generated_prompt, launch_command, result_summary, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data.get("workspace_id"),
                data["title"],
                data.get("user_request", ""),
                data.get("selected_tool", "auto"),
                data.get("task_type", "Feature"),
                data.get("status", "draft"),
                data.get("generated_prompt", ""),
                data.get("launch_command", ""),
                data.get("result_summary", ""),
                now,
                now,
            ),
        )
        return cur.lastrowid


def get_coding_task(task_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM coding_tasks WHERE id = ?", (task_id,)
        ).fetchone()
    return _row_to_dict(row)


def list_coding_tasks(
    workspace_id: Optional[int] = None,
    limit: int = 50,
) -> list[dict]:
    with get_connection() as conn:
        if workspace_id is not None:
            rows = conn.execute(
                """
                SELECT * FROM coding_tasks WHERE workspace_id = ?
                ORDER BY updated_at DESC LIMIT ?
                """,
                (workspace_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM coding_tasks ORDER BY updated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [dict(r) for r in rows]


def update_coding_task(task_id: int, data: dict) -> None:
    fields = []
    values = []
    for key in (
        "title", "user_request", "selected_tool", "task_type", "status",
        "generated_prompt", "launch_command", "result_summary",
    ):
        if key in data:
            fields.append(f"{key} = ?")
            values.append(data[key])
    if not fields:
        return
    fields.append("updated_at = ?")
    values.append(_utc_now())
    values.append(task_id)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE coding_tasks SET {', '.join(fields)} WHERE id = ?",
            values,
        )


# --- Repo profiles ---

def get_repo_profile(workspace_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM repo_profiles WHERE workspace_id = ?",
            (workspace_id,),
        ).fetchone()
    return _row_to_dict(row)


def upsert_repo_profile(data: dict) -> int:
    now = _utc_now()
    ws_id = data["workspace_id"]
    existing = get_repo_profile(ws_id)
    main_files = data.get("main_files_json")
    if isinstance(main_files, list):
        main_files = json.dumps(main_files)
    if existing:
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE repo_profiles SET
                repo_path = ?, detected_stack = ?, package_manager = ?,
                main_files_json = ?, test_command = ?, run_command = ?,
                notes = ?, updated_at = ?
                WHERE workspace_id = ?
                """,
                (
                    data.get("repo_path", existing["repo_path"]),
                    data.get("detected_stack", existing.get("detected_stack")),
                    data.get("package_manager", existing.get("package_manager")),
                    main_files if main_files is not None else existing.get("main_files_json"),
                    data.get("test_command", existing.get("test_command")),
                    data.get("run_command", existing.get("run_command")),
                    data.get("notes", existing.get("notes")),
                    now,
                    ws_id,
                ),
            )
        return existing["id"]
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO repo_profiles
            (workspace_id, repo_path, detected_stack, package_manager,
             main_files_json, test_command, run_command, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ws_id,
                data["repo_path"],
                data.get("detected_stack", ""),
                data.get("package_manager", ""),
                main_files or "[]",
                data.get("test_command", ""),
                data.get("run_command", ""),
                data.get("notes", ""),
                now,
                now,
            ),
        )
        return cur.lastrowid
