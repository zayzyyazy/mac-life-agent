"""File operations — reads are safe; writes require prior approval execution."""
from pathlib import Path
from typing import Optional

from config import FILE_PREVIEW_MAX_CHARS, MAX_SELECTABLE_FILES

TEXT_EXTENSIONS = {
    ".txt", ".md", ".markdown", ".py", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".html", ".css", ".js", ".ts",
    ".jsx", ".tsx", ".sh", ".bash", ".zsh", ".csv", ".xml",
    ".rst", ".env.example",
}

# Blocked in Agent Chat file picker / preview
BLOCKED_PATH_SEGMENTS = {
    "node_modules", "venv", ".venv", "__pycache__", ".git",
    "dist", "build", ".streamlit", "site-packages",
}
BLOCKED_FILE_NAMES = {
    ".env", ".env.local", ".env.production", "credentials.json",
    "secrets.json", "id_rsa", "id_ed25519", ".pem", ".p12",
}
BLOCKED_NAME_SUBSTRINGS = ("secret", "password", "api_key", "apikey", "token")
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip",
    ".tar", ".gz", ".bz2", ".7z", ".dmg", ".pkg", ".exe", ".dll",
    ".so", ".dylib", ".bin", ".pyc", ".woff", ".woff2", ".mp3", ".mp4",
}


def _resolve_path(path_str: str) -> Path:
    return Path(path_str).expanduser().resolve()


def list_workspace_files(folder_path: str, max_files: int = 100) -> str:
    """Safe: list files in workspace folder."""
    if not folder_path:
        return "No folder path configured."

    root = _resolve_path(folder_path)
    if not root.exists():
        return f"Folder does not exist: {root}"
    if not root.is_dir():
        return f"Not a directory: {root}"

    lines = [f"**{root}**", ""]
    count = 0
    for p in sorted(root.rglob("*")):
        if count >= max_files:
            lines.append(f"... (truncated at {max_files} files)")
            break
        if p.name.startswith(".") and p.name not in (".env.example",):
            continue
        rel = p.relative_to(root)
        if p.is_dir():
            lines.append(f"📁 {rel}/")
        else:
            lines.append(f"📄 {rel}")
        count += 1

    if count == 0:
        lines.append("(empty folder)")
    return "\n".join(lines)


def is_chat_file_blocked(path: Path) -> tuple[bool, str]:
    """Return (blocked, reason) for Agent Chat preview."""
    name_lower = path.name.lower()
    if name_lower in BLOCKED_FILE_NAMES or name_lower.endswith(".pem"):
        return True, f"Blocked file name: {path.name}"
    for part in path.parts:
        if part in BLOCKED_PATH_SEGMENTS:
            return True, f"Blocked path segment: {part}"
    for sub in BLOCKED_NAME_SUBSTRINGS:
        if sub in name_lower:
            return True, f"Blocked: filename may contain secrets ({path.name})"
    if path.suffix.lower() in BINARY_EXTENSIONS:
        return True, f"Binary or non-text file type: {path.suffix}"
    if path.suffix.lower() == ".env" or name_lower.startswith(".env"):
        return True, "Environment files are blocked"
    return False, ""


def list_workspace_file_entries(
    folder_path: str,
    max_files: int = 200,
) -> tuple[bool, str, list[dict]]:
    """
    Safe listing for Files API. Returns (ok, error_message, entries).
    Each entry: { path, name, type: 'file'|'dir', size }.
    """
    if not folder_path:
        return False, "No folder path configured.", []
    root = _resolve_path(folder_path)
    if not root.exists():
        return False, f"Folder does not exist: {root}", []
    if not root.is_dir():
        return False, f"Not a directory: {root}", []

    entries: list[dict] = []
    count = 0
    for p in sorted(root.rglob("*")):
        if count >= max_files:
            break
        if any(part in BLOCKED_PATH_SEGMENTS for part in p.parts):
            continue
        try:
            rel = str(p.relative_to(root))
        except ValueError:
            continue
        if p.is_dir():
            entries.append({"path": rel, "name": p.name, "type": "dir", "size": "—"})
            count += 1
            continue
        blocked, _ = is_chat_file_blocked(p)
        if blocked:
            continue
        try:
            size = p.stat().st_size
            size_label = f"{size:,} B" if size < 1024 * 1024 else f"{size / (1024 * 1024):.1f} MB"
        except OSError:
            size_label = "—"
        entries.append({
            "path": rel,
            "name": p.name,
            "type": "file",
            "size": size_label,
            "selectable": p.suffix.lower() in TEXT_EXTENSIONS or not p.suffix,
        })
        count += 1
    return True, "", entries


def list_selectable_files(folder_path: str) -> list[str]:
    """Relative file paths safe to pick in Agent Chat."""
    if not folder_path:
        return []
    root = _resolve_path(folder_path)
    if not root.exists() or not root.is_dir():
        return []

    results = []
    for p in sorted(root.rglob("*")):
        if len(results) >= MAX_SELECTABLE_FILES:
            break
        if not p.is_file():
            continue
        blocked, _ = is_chat_file_blocked(p)
        if blocked:
            continue
        if p.suffix.lower() not in TEXT_EXTENSIONS and p.suffix:
            continue
        try:
            rel = str(p.relative_to(root))
        except ValueError:
            continue
        results.append(rel)
    return results


def read_chat_file_preview(
    path_str: str,
    workspace_folder: str = "",
    max_chars: int = FILE_PREVIEW_MAX_CHARS,
) -> tuple[bool, str]:
    """
    Safe read for Agent Chat context.
    Returns (ok, content_or_error_message).
    """
    path = _resolve_path(path_str)
    if workspace_folder:
        root = _resolve_path(workspace_folder)
        try:
            path.relative_to(root)
        except ValueError:
            return False, "File must be inside the workspace folder."

    blocked, reason = is_chat_file_blocked(path)
    if blocked:
        return False, reason

    if not path.exists():
        return False, "File not found"
    if not path.is_file():
        return False, "Not a file"

    if path.suffix.lower() not in TEXT_EXTENSIONS and path.suffix:
        return False, f"Extension not allowed for preview: {path.suffix}"

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        if len(content) > max_chars:
            content = content[:max_chars] + "\n\n... (preview truncated)"
        return True, content
    except Exception as e:
        return False, str(e)


def resolve_workspace_file_path(workspace_folder: str, relative_path: str) -> str:
    """Build absolute path from workspace root + relative path."""
    root = _resolve_path(workspace_folder)
    full = (root / relative_path).resolve()
    try:
        full.relative_to(root)
    except ValueError:
        raise ValueError("Path escapes workspace folder")
    return str(full)


def read_text_file(path_str: str, max_chars: int = 50000) -> tuple[bool, str]:
    """Safe: read a text file if extension looks textual."""
    path = _resolve_path(path_str)
    if not path.exists():
        return False, "File not found"
    if not path.is_file():
        return False, "Not a file"
    if path.suffix.lower() not in TEXT_EXTENSIONS and path.suffix:
        return False, f"Extension {path.suffix} not in allowed text types for MVP"

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
        if len(content) > max_chars:
            content = content[:max_chars] + "\n\n... (truncated)"
        return True, content
    except Exception as e:
        return False, str(e)


def _ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def execute_create_file(payload: dict) -> tuple[bool, str]:
    path = _resolve_path(payload["path"])
    if path.suffix.lower() != ".md" and path.name != "README.md" and path.name != "ROADMAP.md":
        # MVP: markdown only for creates unless README/ROADMAP
        if path.suffix.lower() not in (".md", ".markdown", ""):
            return False, "MVP only allows creating .md files (plus README/ROADMAP)"

    if path.exists():
        return False, "File already exists — use edit/overwrite with approval"

    content = payload.get("content", "")
    _ensure_parent(path)
    path.write_text(content, encoding="utf-8")
    return True, f"Created {path}"


def execute_edit_file(payload: dict) -> tuple[bool, str]:
    """Replace entire file content (approved)."""
    return execute_overwrite_file(payload)


def execute_overwrite_file(payload: dict) -> tuple[bool, str]:
    path = _resolve_path(payload["path"])
    content = payload.get("content", "")
    _ensure_parent(path)
    path.write_text(content, encoding="utf-8")
    return True, f"Wrote {path}"


def execute_append_file(payload: dict) -> tuple[bool, str]:
    path = _resolve_path(payload["path"])
    if path.suffix.lower() not in (".md", ".markdown"):
        return False, "MVP append only allowed for markdown files"
    if not path.exists():
        return False, "File does not exist"
    addition = payload.get("content", "")
    with path.open("a", encoding="utf-8") as f:
        f.write(addition)
    return True, f"Appended to {path}"


def request_create_file(
    path: str,
    content: str,
    workspace_id: Optional[int],
    request_approval_fn,
) -> int:
    """Helper: create approval card for new file."""
    return request_approval_fn(
        action_type="create_file",
        title=f"Create file: {Path(path).name}",
        reason="Creates a new file on disk.",
        risk_level="Medium",
        target=path,
        exact_payload={"path": path, "content": content},
        workspace_id=workspace_id,
    )
