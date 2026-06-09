"""Safety checks for terminal commands and risky operations."""
import re
import subprocess
from typing import Optional

BLOCKED_PATTERNS = [
    r"\brm\b",
    r"\bsudo\b",
    r"\bchmod\b",
    r"\bchown\b",
    r"\bdd\b",
    r"\bdiskutil\b",
    r"\blaunchctl\b",
    r"curl\s*\|\s*sh",
    r"wget\s*\|\s*sh",
    r"\.ssh",
    r"Keychains?",
    r"Cookies?",
]

# Exact or prefix allowlist for approved non-interactive execution
ALLOWED_COMMAND_PREFIXES = [
    "pwd",
    "ls",
    "ls -la",
    "ls -l",
    "git status",
    "git diff --stat",
    "git diff",
    "python3 --version",
    "node --version",
    "npm --version",
    "pip --version",
    "claude --version",
]

# Interactive — open Terminal instead of subprocess
INTERACTIVE_COMMAND_PREFIXES = [
    "claude",
]


def is_command_blocked(command: str) -> tuple[bool, str]:
    cmd = command.strip()
    if not cmd:
        return True, "Empty command"

    lower = cmd.lower()
    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, lower, re.IGNORECASE):
            return True, f"Blocked pattern matched: {pattern}"

    return False, ""


def is_interactive_command(command: str) -> bool:
    cmd = command.strip()
    if cmd == "claude":
        return True
    for prefix in INTERACTIVE_COMMAND_PREFIXES:
        if cmd == prefix:
            return True
    return False


def is_command_allowed(command: str) -> tuple[bool, str]:
    """
    Propose/queue: allow allowlisted commands OR interactive claude (opens Terminal on exec).
    """
    blocked, reason = is_command_blocked(command)
    if blocked:
        return False, reason

    cmd = command.strip()
    if is_interactive_command(cmd):
        return True, ""

    for prefix in ALLOWED_COMMAND_PREFIXES:
        if cmd == prefix or cmd.startswith(prefix + " "):
            return True, ""

    return False, (
        "Command not in allowlist. Allowed: "
        + ", ".join(ALLOWED_COMMAND_PREFIXES + ["claude (opens Terminal)"])
    )


def run_subprocess_safe(
    command: str,
    cwd: Optional[str] = None,
    timeout: int = 30,
) -> tuple[bool, str]:
    if is_interactive_command(command):
        return False, "Interactive command — use Terminal launch flow."

    allowed, reason = is_command_allowed(command)
    if not allowed:
        return False, reason

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = result.stdout or ""
        if result.stderr:
            output += "\n" + result.stderr
        if result.returncode != 0:
            return False, f"Exit {result.returncode}:\n{output}"
        return True, output.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return False, f"Command timed out after {timeout}s"
    except Exception as e:
        return False, str(e)
