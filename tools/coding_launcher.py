"""Approval-gated launch helpers for coding tools (MVP: open/copy, no automation)."""
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional


def execute_open_app(payload: dict) -> tuple[bool, str]:
    """Open an application by name (macOS)."""
    app_name = payload.get("app_name", "Cursor")
    repo = payload.get("repo_path", "")
    if platform.system() != "Darwin":
        return False, f"open_app is macOS-only. Copy: open -a \"{app_name}\" \"{repo}\""

    cmd = ["open", "-a", app_name]
    if repo:
        cmd.append(str(repo))
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=15)
        copy_cmd = " ".join(f'"{c}"' if " " in c else c for c in cmd)
        return True, f"Launched {app_name}. Command: {copy_cmd}"
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        copy_cmd = f'open -a "{app_name}"' + (f' "{repo}"' if repo else "")
        return False, f"Could not open app ({e}). Copy-ready: {copy_cmd}"


def execute_open_folder_in_cursor(payload: dict) -> tuple[bool, str]:
    """Open repo folder in Cursor (macOS open or cursor CLI)."""
    repo = payload.get("repo_path", "")
    if not repo:
        return False, "Missing repo_path in payload"

    repo_path = Path(repo).expanduser().resolve()
    copy_cmds = [
        f'open -a "Cursor" "{repo_path}"',
        f'cursor "{repo_path}"',
    ]

    if shutil.which("cursor"):
        try:
            subprocess.run(
                ["cursor", str(repo_path)],
                check=True,
                capture_output=True,
                text=True,
                timeout=15,
            )
            return True, f"Ran: cursor \"{repo_path}\""
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass

    if platform.system() == "Darwin":
        try:
            subprocess.run(
                ["open", "-a", "Cursor", str(repo_path)],
                check=True,
                capture_output=True,
                text=True,
                timeout=15,
            )
            return True, copy_cmds[0]
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
            return False, f"Open failed ({e}). Copy:\n" + "\n".join(copy_cmds)

    return False, "Copy one of:\n" + "\n".join(copy_cmds)


def execute_open_terminal_with_command(repo: str, command: str) -> tuple[bool, str]:
    """Open Terminal at repo and prepare an interactive command (e.g. claude)."""
    repo_path = Path(repo or ".").expanduser().resolve()
    cd_cmd = f'cd "{repo_path}"'
    run_line = command.strip() or "claude"
    script_cmd = f'{cd_cmd} && {run_line}'
    copy_block = f"{cd_cmd}\n{run_line}"

    if platform.system() == "Darwin":
        escaped = script_cmd.replace("\\", "\\\\").replace('"', '\\"')
        script = f'tell application "Terminal" to do script "{escaped}"'
        try:
            subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
                text=True,
                timeout=15,
            )
            return True, (
                f"Terminal opened with:\n{copy_block}\n"
                "(Interactive — run completes in Terminal, not in Mac Life Agent.)"
            )
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
            return False, f"Terminal open failed ({e}). Copy:\n{copy_block}"

    return False, f"Copy:\n{copy_block}"


def execute_open_terminal_in_repo(payload: dict) -> tuple[bool, str]:
    """Open Terminal at repo (macOS) or return copy-ready cd command."""
    repo = payload.get("repo_path", "")
    if not repo:
        return False, "Missing repo_path"

    repo_path = Path(repo).expanduser().resolve()
    cd_cmd = f'cd "{repo_path}"'
    copy_block = f"{cd_cmd}\n# Then run your command (e.g. claude, pytest, streamlit run app.py)"

    if platform.system() == "Darwin":
        script = f'tell application "Terminal" to do script "{cd_cmd}"'
        try:
            subprocess.run(
                ["osascript", "-e", script],
                check=True,
                capture_output=True,
                text=True,
                timeout=15,
            )
            return True, f"Terminal opened. {copy_block}"
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
            return False, f"Terminal open failed ({e}). Copy:\n{copy_block}"

    return False, f"Copy:\n{copy_block}"


def execute_run_codex_task(payload: dict) -> tuple[bool, str]:
    """MVP: save prompt as draft — no silent external API call."""
    import db as db_mod

    prompt = payload.get("prompt", payload.get("generated_prompt", ""))
    if not prompt:
        return False, "Missing prompt in payload."
    ws_id = payload.get("workspace_id")
    draft_id = db_mod.save_draft(
        "artifact",
        prompt,
        ws_id,
        title="Codex / OpenAI prompt",
        metadata={"status": "codex_prompt_saved", "source": "run_codex_task"},
    )
    preview = prompt[:200] + ("…" if len(prompt) > 200 else "")
    return True, (
        f"Codex prompt saved as draft #{draft_id} (not auto-sent). "
        f"Preview: {preview}"
    )


def execute_create_patch_plan_approval(
    payload: dict,
    workspace_id: Optional[int],
) -> tuple[bool, str, Optional[int]]:
    """Create patch plan from approved payload. Returns (ok, message, plan_id)."""
    from services.patch_plans import generate_patch_plan, save_patch_plan

    user_request = payload.get("user_request", "")
    if not user_request:
        return False, "Missing user_request", None

    ws = __import__("db").get_workspace(workspace_id) if workspace_id else None
    if not ws:
        return False, "Workspace not found", None

    plan_data = generate_patch_plan(user_request, workspace_id)
    if plan_data.get("error"):
        return False, plan_data["error"], None

    plan_id = save_patch_plan(plan_data, user_request, workspace_id)
    return (
        True,
        f"Patch plan #{plan_id} created — open Patch Plans to split into drafts.",
        plan_id,
    )
