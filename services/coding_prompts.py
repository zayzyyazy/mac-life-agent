"""Generate copy-ready prompts for Cursor, Claude Code, OpenAI/Codex, Patch Engine."""
from typing import Optional

from services.repo_profiler import get_or_profile_workspace


def generate_prompt_for_tool(
    tool_type: str,
    user_request: str,
    workspace: dict,
    repo_profile: Optional[dict] = None,
    task_type: str = "Feature",
    title: str = "",
) -> str:
    """Dispatch to tool-specific prompt builder."""
    profile = repo_profile or get_or_profile_workspace(workspace)
    if profile.get("error"):
        profile = {"repo_path": workspace.get("folder_path", ""), "main_files": []}

    builders = {
        "cursor": generate_cursor_prompt,
        "claude_code": generate_claude_code_prompt,
        "openai_codex": generate_openai_codex_prompt,
        "openai": generate_openai_codex_prompt,
        "patch_engine": generate_patch_engine_prompt,
        "terminal": generate_claude_code_prompt,
    }
    fn = builders.get(tool_type, generate_cursor_prompt)
    return fn(
        user_request=user_request,
        workspace=workspace,
        repo_profile=profile,
        task_type=task_type,
        title=title,
    )


def generate_cursor_prompt(
    user_request: str,
    workspace: dict,
    repo_profile: dict,
    task_type: str = "Feature",
    title: str = "",
) -> str:
    repo = repo_profile.get("repo_path") or workspace.get("folder_path", "")
    files = repo_profile.get("main_files") or []
    if isinstance(files, str):
        files = []
    files_txt = "\n".join(f"- `{f}`" for f in files[:15]) or "- (scan repo)"

    return f"""# Cursor task — {title or task_type}

## Repo context
- **Workspace:** {workspace.get('name', '')} ({workspace.get('mode', '')})
- **Path:** `{repo}`
- **Stack:** {repo_profile.get('detected_stack', 'unknown')}
- **Package manager:** {repo_profile.get('package_manager') or 'n/a'}
- **Run (hint):** `{repo_profile.get('run_command') or 'see README'}`
- **Test (hint):** `{repo_profile.get('test_command') or 'see README'}`

## Files likely involved
{files_txt}

## Task
{user_request}

## UX expectations
- Match existing project style and naming
- Smallest correct change; no drive-by refactors
- Beginner-readable where applicable

## Constraints
- Do not bypass Mac Life Agent approval flows for writes/sends/runs
- No secrets in commits; respect .env blocks
- Local-first; no Docker unless already in project

## Verification
1. Run: `{repo_profile.get('run_command') or 'streamlit run app.py / npm run dev'}`
2. Run tests if applicable: `{repo_profile.get('test_command') or 'pytest / npm test'}`
3. Confirm UI/behavior matches the task

## Stop condition
Stop when the task is complete, tests/manual checks pass, and you list files changed.
"""


def generate_claude_code_prompt(
    user_request: str,
    workspace: dict,
    repo_profile: dict,
    task_type: str = "Feature",
    title: str = "",
) -> str:
    repo = repo_profile.get("repo_path") or workspace.get("folder_path", "")
    files = repo_profile.get("main_files") or []
    files_txt = "\n".join(f"- {f}" for f in files[:12]) or "- app.py, README.md"

    return f"""# Claude Code task — {title or task_type}

## Current repo
`{repo}`
Stack: {repo_profile.get('detected_stack', '')}

## Exact deliverables
{user_request}

## Files to inspect first
{files_txt}

## Commands to run (after cd to repo)
```bash
cd "{repo}"
{repo_profile.get('run_command') or '# streamlit run app.py or npm run dev'}
{repo_profile.get('test_command') or '# pytest or npm test'}
```

## Safety constraints
- Never auto-run destructive commands (rm -rf, force push, curl|sh)
- Ask before installing new packages
- All Mac Life Agent file writes remain approval-gated

## Stop condition
Deliverables done, commands run, verification noted, files changed listed.
"""


def generate_openai_codex_prompt(
    user_request: str,
    workspace: dict,
    repo_profile: dict,
    task_type: str = "Feature",
    title: str = "",
) -> str:
    repo = repo_profile.get("repo_path") or workspace.get("folder_path", "")
    files = repo_profile.get("main_files") or []

    return f"""# OpenAI / Codex-style task — {title or task_type}

## Structured task
**Request:** {user_request}
**Repo:** `{repo}`
**Stack:** {repo_profile.get('detected_stack', '')}
**Task type:** {task_type}

## Expected output format
Respond with JSON or markdown sections:
1. **Plan** — steps and risks
2. **Files** — paths to touch (from: {', '.join(files[:8]) or 'TBD'})
3. **Patches** — unified diff snippets OR operation list (no direct apply)
4. **Tests** — commands and cases
5. **Review checklist** — what human should verify

## Patch / review instructions
- Propose patches only; do not assume write access
- For small single-file edits, suggest Internal Patch Engine dry-run
- For multi-file, suggest Patch Plan then split into drafts

## Constraints
Read-only analysis unless user approves execution elsewhere.
"""


def generate_patch_engine_prompt(
    user_request: str,
    workspace: dict,
    repo_profile: dict,
    task_type: str = "Feature",
    title: str = "",
) -> str:
    repo = repo_profile.get("repo_path") or workspace.get("folder_path", "")
    files = repo_profile.get("main_files") or []

    return f"""# Internal Patch Engine — {title or task_type}

## Instruction
Use Mac Life Agent **Patch Review** or **Patch Plans** — no direct file writes.

## Request
{user_request}

## Repo
`{repo}` · {repo_profile.get('detected_stack', '')}

## Suggested flow
1. If multiple files: **Patch Plans** → generate plan → Split into patch drafts
2. If one file: **Patch Review** → dry-run → review diff → submit approval → apply
3. Each file needs its own approval; no batch apply

## Likely targets
{chr(10).join(f'- `{f}`' for f in files[:10]) or '- pick from workspace file list'}

## Stop condition
Drafts created and validated; user reviews diffs in UI before any apply.
"""
