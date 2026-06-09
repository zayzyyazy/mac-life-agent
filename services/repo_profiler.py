"""Read-only repo/stack detection for workspace folders."""
import json
from pathlib import Path
from typing import Optional

import db


def profile_repo(repo_path: str, workspace_id: Optional[int] = None) -> dict:
    """
    Detect stack, package manager, run/test hints, important files.
    Does not execute install or run commands.
    """
    root = Path(repo_path).expanduser().resolve()
    if not root.is_dir():
        return {"error": f"Not a directory: {repo_path}"}

    markers = {
        "package.json": "node",
        "requirements.txt": "python",
        "pyproject.toml": "python",
        "Pipfile": "python",
        "setup.py": "python",
        "app.py": "streamlit",
        "streamlit": "streamlit",
        "index.html": "web",
        "Cargo.toml": "rust",
        "go.mod": "go",
    }

    stacks: list[str] = []
    main_files: list[str] = []
    package_manager = ""
    test_command = ""
    run_command = ""
    notes: list[str] = []

    for name, stack in markers.items():
        p = root / name
        if p.exists():
            rel = name if name != "streamlit" else str(p.relative_to(root)) if p.is_dir() else name
            if stack not in stacks:
                stacks.append(stack)
            if name not in ("streamlit",) and rel not in main_files:
                main_files.append(name if "/" not in name else rel)

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        stacks.append("node")
        package_manager = "npm"
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
            scripts = data.get("scripts") or {}
            if "dev" in scripts:
                run_command = "npm run dev"
            elif "start" in scripts:
                run_command = "npm start"
            else:
                run_command = "npm start"
            if "test" in scripts:
                test_command = "npm test"
            deps = data.get("dependencies") or {}
            dev = data.get("devDependencies") or {}
            if "next" in deps or "next" in dev:
                stacks.append("nextjs")
                notes.append("Next.js detected in package.json")
            if "vite" in deps or "vite" in dev:
                stacks.append("vite")
        except (json.JSONDecodeError, OSError):
            notes.append("package.json present but unreadable")

    req = root / "requirements.txt"
    pyproj = root / "pyproject.toml"
    if req.is_file() or pyproj.is_file():
        if "python" not in stacks:
            stacks.append("python")
        package_manager = package_manager or ("pip" if req.is_file() else "poetry/uv")
        if (root / "app.py").is_file():
            content = ""
            try:
                content = (root / "app.py").read_text(encoding="utf-8", errors="replace")[:4000]
            except OSError:
                pass
            if "streamlit" in content.lower():
                if "streamlit" not in stacks:
                    stacks.append("streamlit")
                run_command = run_command or "streamlit run app.py"
        if not run_command:
            run_command = "python app.py"
        test_command = test_command or "pytest"
        if (root / "tests").is_dir() or (root / "test").is_dir():
            notes.append("tests/ directory found")

    if (root / "README.md").is_file() and "README.md" not in main_files:
        main_files.insert(0, "README.md")

    tests_dir = root / "tests"
    if tests_dir.is_dir():
        for f in sorted(tests_dir.glob("test_*.py"))[:5]:
            rel = str(f.relative_to(root))
            if rel not in main_files:
                main_files.append(rel)

    html_files = list(root.glob("*.html"))[:3]
    if html_files and "web" not in stacks:
        stacks.append("web")
    for hf in html_files:
        rel = hf.name
        if rel not in main_files:
            main_files.append(rel)

    if not stacks:
        stacks = ["unknown"]
    detected_stack = ", ".join(dict.fromkeys(stacks))

    profile = {
        "repo_path": str(root),
        "detected_stack": detected_stack,
        "package_manager": package_manager,
        "main_files": main_files[:30],
        "main_files_json": main_files[:30],
        "test_command": test_command,
        "run_command": run_command,
        "notes": "; ".join(notes) if notes else "",
    }

    if workspace_id:
        db.upsert_repo_profile({
            "workspace_id": workspace_id,
            "repo_path": profile["repo_path"],
            "detected_stack": detected_stack,
            "package_manager": package_manager,
            "main_files_json": main_files[:30],
            "test_command": test_command,
            "run_command": run_command,
            "notes": profile["notes"],
        })

    return profile


def get_or_profile_workspace(workspace: dict) -> dict:
    """Load cached repo profile or re-detect from workspace folder."""
    ws_id = workspace.get("id")
    folder = workspace.get("folder_path", "")
    if not folder:
        return {"error": "Workspace has no folder_path"}

    if ws_id:
        cached = db.get_repo_profile(ws_id)
        if cached:
            mf = cached.get("main_files_json") or "[]"
            try:
                files = json.loads(mf) if isinstance(mf, str) else mf
            except json.JSONDecodeError:
                files = []
            return {
                **cached,
                "main_files": files,
                "from_cache": True,
            }

    return profile_repo(folder, workspace_id=ws_id)
