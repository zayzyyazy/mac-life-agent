"""Multi-file patch planning — one draft per file, no batch apply."""
import json
import re
from typing import Optional

import db
from config import MAX_PATCH_PLAN_ITEMS, OPENAI_FILE_DRAFT_TIMEOUT_SEC, OPENAI_MODEL
from services.patch_drafts import dry_run_and_save_draft
from services.patch_engine import generate_patch_proposal
from tools import file_tools


def _get_api_key() -> str:
    from agent import get_openai_api_key
    return get_openai_api_key()


def looks_like_multi_file_request(user_request: str) -> bool:
    """Heuristic: broad request likely touching multiple files."""
    lower = user_request.lower()
    if any(p in lower for p in ("multiple files", "multi-file", "multi file", "several files")):
        return True
    hints = []
    for word in ("readme", "app.py", "dashboard", "layout", "config", "docs", "and update", " and "):
        if word in lower:
            hints.append(word)
    if lower.count(" and ") >= 1 and len(hints) >= 2:
        return True
    # two distinct file extensions mentioned
    exts = set(re.findall(r"\.\w{2,4}\b", lower))
    if len(exts) >= 2:
        return True
    return False


def generate_patch_plan(user_request: str, workspace_id: int) -> dict:
    """
    Propose multi-file plan (no writes, no drafts until split).
    Returns {title, summary, items: [{target_file, reason, risk_level, change_summary}]}
    """
    ws = db.get_workspace(workspace_id)
    if not ws:
        return {"error": "Workspace not found"}

    folder = ws.get("folder_path", "")
    selectable = file_tools.list_selectable_files(folder) if folder else []
    if not selectable:
        return {"error": "No safe files in workspace folder"}

    ai = _openai_plan(user_request, ws, selectable)
    if ai:
        plan = ai
        plan["source"] = "openai"
    else:
        plan = _template_plan(user_request, selectable, ws)
        plan["source"] = "template"

    # Validate each target against workspace + blocker
    valid_items = []
    for item in plan.get("items", [])[:MAX_PATCH_PLAN_ITEMS]:
        rel = item.get("target_file", "").strip()
        if rel not in selectable:
            # try fuzzy match by basename
            base = rel.split("/")[-1]
            match = next((s for s in selectable if s.endswith(base) or s == base), None)
            if match:
                rel = match
            else:
                continue
        from pathlib import Path
        try:
            full = file_tools.resolve_workspace_file_path(folder, rel)
            blocked, _reason = file_tools.is_chat_file_blocked(Path(full))
            if blocked:
                continue
        except ValueError:
            continue
        item["target_file"] = rel
        valid_items.append(item)

    if not valid_items:
        return {"error": "No valid plan items after safety checks"}

    plan["items"] = valid_items
    return plan


def _openai_plan(user_request: str, workspace: dict, selectable: list[str]) -> Optional[dict]:
    api_key = _get_api_key()
    if not api_key:
        return None
    try:
        from openai import OpenAI
    except ImportError:
        return None

    files_list = "\n".join(f"- {f}" for f in selectable[:80])
    system = (
        "You create multi-file patch PLANS only. You do not edit files. "
        "Return JSON: {title, summary, items: [{target_file, reason, risk_level, "
        "change_summary}]}. "
        "Use only files from the provided list. Max "
        f"{MAX_PATCH_PLAN_ITEMS} items. risk_level: Low|Medium|High."
    )
    user = f"Request: {user_request}\n\nAllowed files:\n{files_list}"

    try:
        client = OpenAI(api_key=api_key, timeout=OPENAI_FILE_DRAFT_TIMEOUT_SEC)
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        return json.loads(resp.choices[0].message.content or "{}")
    except Exception:
        return None


def _template_plan(user_request: str, selectable: list[str], workspace: dict) -> dict:
    lower = user_request.lower()
    items = []
    picks = []

    def pick(name_part: str) -> Optional[str]:
        for s in selectable:
            if name_part in s.lower():
                return s
        return None

    if "readme" in lower or "doc" in lower:
        f = pick("readme") or pick(".md")
        if f:
            picks.append((f, "Update documentation for the request.", "Low"))
    if any(w in lower for w in ("dashboard", "layout", "ui", "app")):
        f = pick("app.py") or pick("app")
        if f:
            picks.append((f, "UI / layout changes in the app.", "Medium"))
    if "config" in lower:
        f = pick("config")
        if f:
            picks.append((f, "Configuration updates.", "Medium"))

    if not picks:
        for f in selectable[:3]:
            picks.append((f, f"Changes related to: {user_request[:120]}", "Medium"))

    for target, reason, risk in picks[:MAX_PATCH_PLAN_ITEMS]:
        items.append({
            "target_file": target,
            "reason": reason,
            "risk_level": risk,
            "change_summary": reason,
        })

    title = user_request[:80] or "Multi-file patch plan"
    return {
        "title": title,
        "summary": f"Plan across {len(items)} file(s) in {workspace.get('name', 'workspace')}.",
        "items": items,
    }


def save_patch_plan(
    plan_data: dict,
    user_request: str,
    workspace_id: int,
) -> int:
    """Persist plan + items (status draft)."""
    plan_id = db.create_patch_plan({
        "workspace_id": workspace_id,
        "title": plan_data.get("title", "Patch plan")[:200],
        "user_request": user_request,
        "summary": plan_data.get("summary", ""),
        "status": "draft",
    })
    for item in plan_data.get("items", []):
        db.create_patch_plan_item({
            "plan_id": plan_id,
            "target_file": item["target_file"],
            "reason": item.get("reason", ""),
            "risk_level": item.get("risk_level", "Medium"),
            "change_summary": item.get("change_summary", item.get("reason", "")),
            "status": "pending",
        })
    db.log_action(
        action_type="patch_plan_saved",
        message=f"Plan #{plan_id} with {len(plan_data.get('items', []))} items",
        workspace_id=workspace_id,
    )
    return plan_id


def get_patch_plan_full(plan_id: int) -> Optional[dict]:
    plan = db.get_patch_plan(plan_id)
    if not plan:
        return None
    plan["items"] = db.list_patch_plan_items(plan_id)
    return plan


def get_patch_plan_stats(plan_id: int) -> Optional[dict]:
    """Summary counts for UI (no writes)."""
    plan = get_patch_plan_full(plan_id)
    if not plan:
        return None
    items = plan.get("items") or []
    return {
        "plan_id": plan_id,
        "status": plan.get("status", "draft"),
        "items_count": len(items),
        "drafts_count": sum(1 for i in items if i.get("patch_draft_id")),
        "applied_count": sum(1 for i in items if i.get("status") == "applied"),
        "title": plan.get("title", ""),
    }


def list_patch_plans(workspace_id: Optional[int] = None) -> list[dict]:
    return db.list_patch_plans(workspace_id)


def update_plan_status(plan_id: int, status: str) -> None:
    db.update_patch_plan(plan_id, {"status": status})


def recompute_plan_status(plan_id: int) -> None:
    """Set partially_applied / applied from item states."""
    items = db.list_patch_plan_items(plan_id)
    if not items:
        return
    applied = sum(1 for i in items if i.get("status") == "applied")
    drafts = sum(1 for i in items if i.get("patch_draft_id"))
    if applied == len(items):
        update_plan_status(plan_id, "applied")
    elif applied > 0:
        update_plan_status(plan_id, "partially_applied")
    elif drafts == len(items):
        update_plan_status(plan_id, "split_into_drafts")


def split_plan_into_drafts(plan_id: int) -> tuple[bool, str, list[int]]:
    """
    Create one patch_draft per plan item (dry-run). No approvals.
    Returns (ok, message, draft_ids).
    """
    plan = get_patch_plan_full(plan_id)
    if not plan:
        return False, "Plan not found", []
    if plan.get("status") == "cancelled":
        return False, "Plan is cancelled", []

    ws = db.get_workspace(plan.get("workspace_id"))
    if not ws:
        return False, "Workspace not found", []

    folder = ws.get("folder_path", "")
    profile = db.get_user_profile()
    from prompts.system_prompts import build_agent_context
    ctx = build_agent_context(ws, profile)

    draft_ids = []
    errors = []

    for item in plan.get("items", []):
        if item.get("patch_draft_id"):
            draft_ids.append(item["patch_draft_id"])
            continue

        task = (
            f"{item.get('reason', '')}\n"
            f"Intended change: {item.get('change_summary', '')}"
        )
        proposal = generate_patch_proposal(
            task, item["target_file"], ws, ctx
        )
        if proposal.get("error") or not proposal.get("validation_ok"):
            err = proposal.get("error") or "; ".join(proposal.get("validation_errors", []))
            errors.append(f"{item['target_file']}: {err}")
            db.update_patch_plan_item(item["id"], {"status": "skipped"})
            continue

        ok, msg, did = dry_run_and_save_draft(proposal, plan.get("workspace_id"), folder)
        if not ok or not did:
            errors.append(f"{item['target_file']}: {msg}")
            db.update_patch_plan_item(item["id"], {"status": "skipped"})
            continue

        db.update_patch_plan_item(item["id"], {
            "patch_draft_id": did,
            "status": "draft_created",
        })
        draft_ids.append(did)

    update_plan_status(plan_id, "split_into_drafts")
    db.log_action(
        action_type="patch_plan_split",
        message=f"Plan #{plan_id} → {len(draft_ids)} drafts",
        workspace_id=plan.get("workspace_id"),
    )

    msg = f"Created {len(draft_ids)} patch draft(s). Review each in Patch Review and submit approvals separately."
    if errors:
        msg += f" Skipped: {'; '.join(errors[:3])}"
    return True, msg, draft_ids


def create_plan_from_chat(
    user_request: str,
    workspace: dict,
    workspace_id: int,
) -> dict:
    """Agent Chat: generate and save plan only."""
    plan_data = generate_patch_plan(user_request, workspace_id)
    if plan_data.get("error"):
        return {"ok": False, "message": plan_data["error"]}
    plan_id = save_patch_plan(plan_data, user_request, workspace_id)
    return {
        "ok": True,
        "message": f"Patch plan #{plan_id} saved ({len(plan_data.get('items', []))} files).",
        "patch_plan_id": plan_id,
        "plan": plan_data,
    }


def sync_plan_on_draft_applied(draft_id: int) -> None:
    """Called after single-file patch apply — updates plan item status only."""
    item = db.get_patch_plan_item_by_draft(draft_id)
    if not item:
        return
    db.update_patch_plan_item(item["id"], {"status": "applied"})
    recompute_plan_status(item["plan_id"])
