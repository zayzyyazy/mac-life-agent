"""
Mac Life Agent — local Streamlit command center.
Approval-based automation: risky actions always show a card first.
"""
import json
from pathlib import Path
from typing import Optional

import streamlit as st

import agent
import approvals
import db
from config import (
    APP_TAGLINE,
    APP_TITLE,
    OPENAI_MODEL,
    PATCH_PLAN_STATUSES,
    RISK_COLORS,
    WORKSPACE_MODES,
)
from tools import file_tools, terminal_tools
from tools import claude_tools, email_tools, social_tools, telegram_tools
from tools.email_tools import request_send_email
from tools.social_tools import request_post_social
from tools.telegram_tools import request_send_telegram
from tools.workspace_tools import validate_folder_path

# --- Init ---
db.init_db()

from ui.navigation import PAGES  # noqa: E402 — shared nav order


def inject_css():
    st.markdown(
        f"""
        <style>
        .main-header {{
            font-size: 1.75rem;
            font-weight: 700;
            margin-bottom: 0.25rem;
        }}
        .tagline {{
            color: #94a3b8;
            font-size: 0.95rem;
            margin-bottom: 1rem;
        }}
        .mode-badge {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 6px;
            background: #1e293b;
            border: 1px solid #334155;
            font-size: 0.85rem;
        }}
        .risk-low {{ color: {RISK_COLORS['Low']}; font-weight: 600; }}
        .risk-medium {{ color: {RISK_COLORS['Medium']}; font-weight: 600; }}
        .risk-high {{ color: {RISK_COLORS['High']}; font-weight: 600; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session():
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    if "active_workspace_id" not in st.session_state:
        workspaces = db.list_workspaces(active_only=True)
        st.session_state.active_workspace_id = (
            workspaces[0]["id"] if workspaces else None
        )


def get_active_workspace():
    wid = st.session_state.get("active_workspace_id")
    if wid:
        return db.get_workspace(wid)
    return None


def sidebar():
    """Legacy sidebar disabled — navigation lives in ui.shell glass sidebar."""
    pass


def risk_badge(level: str) -> str:
    cls = {
        "Low": "risk-low",
        "Medium": "risk-medium",
        "High": "risk-high",
    }.get(level, "risk-medium")
    return f'<span class="{cls}">{level}</span>'


def copy_button(label: str, text: str, key: str):
    st.code(text, language=None)
    st.download_button(
        f"Download {label}",
        data=text,
        file_name=f"{label.lower().replace(' ', '_')}.txt",
        key=key,
    )


def navigate_to_patch_plan(plan_id: int, handoff_msg: str = ""):
    st.session_state.open_patch_plan_id = plan_id
    if handoff_msg:
        st.session_state._patch_plan_handoff_msg = handoff_msg
    st.session_state.page = "Patch Plans"
    st.rerun()


def navigate_to_coding_task(task_id: int, handoff_msg: str = ""):
    st.session_state.focus_coding_task_id = task_id
    st.session_state.active_coding_task_id = task_id
    if handoff_msg:
        st.session_state._coding_handoff_msg = handoff_msg
    st.session_state.page = "Coding Mission Control"
    st.rerun()


def render_patch_plan_link_panel(
    plan_id: int,
    stats: Optional[dict],
    key_prefix: str,
    *,
    show_open_button: bool = True,
):
    """Shared UI for linked patch plan summary + navigation."""
    if not plan_id:
        return
    from services.patch_plans import get_patch_plan_stats
    if not stats:
        stats = get_patch_plan_stats(plan_id) or {}
    st.markdown("**Linked patch plan**")
    st.caption(
        f"Plan #{plan_id} · status `{stats.get('status', '—')}` · "
        f"{stats.get('items_count', 0)} item(s) · "
        f"{stats.get('drafts_count', 0)} draft(s) · "
        f"{stats.get('applied_count', 0)} applied"
    )
    if show_open_button:
        if st.button("Open Patch Plan", key=f"{key_prefix}_open_plan_{plan_id}"):
            navigate_to_patch_plan(
                plan_id,
                f"Opened from linked context — plan #{plan_id}.",
            )


def render_copy_chip(
    label: str,
    text: str,
    key: str,
    workspace_id: Optional[int] = None,
    task_id: Optional[int] = None,
    approval_id: Optional[int] = None,
    log_copy: bool = True,
):
    """One-click copy via Streamlit copy_button or download fallback."""
    if not text:
        st.caption(f"{label}: (empty)")
        return
    if hasattr(st, "copy_button"):
        if st.copy_button(f"Copy {label}", text, key=f"copy_{key}"):
            if log_copy:
                from services.coding_approval_ux import log_prompt_copied
                log_prompt_copied(
                    label,
                    workspace_id=workspace_id,
                    task_id=task_id,
                    approval_id=approval_id,
                )
            st.toast(f"Copied {label}", icon="📋")
    else:
        st.download_button(
            f"Copy {label}",
            data=text,
            file_name=f"{key}.txt",
            mime="text/plain",
            key=f"dl_{key}",
        )
    st.caption(text[:120] + ("…" if len(text) > 120 else ""))


def render_coding_approval_card(a: dict, display: dict, focus_id: Optional[int] = None):
    """Rich coding approval card with copy actions and task link."""
    is_focus = focus_id is not None and a.get("id") == focus_id
    ws_id = a.get("workspace_id")

    st.markdown("**Coding mission**")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"**Task:** {display.get('task_title', '—')}")
        st.caption(f"Tool: `{display.get('selected_tool') or '—'}` · Type: `{display.get('task_type') or '—'}`")
    with c2:
        st.markdown(
            risk_badge(display.get("risk_level", a.get("risk_level", "Medium"))),
            unsafe_allow_html=True,
        )
        st.caption(f"Approval: **{display.get('approval_status', a.get('status'))}**")
    with c3:
        if display.get("task_status"):
            st.caption(f"Coding task status: `{display['task_status']}`")

    st.markdown(f"**Repo:** `{display.get('repo_path') or '—'}`")

    if display.get("route_reason"):
        st.info(display["route_reason"])

    if display.get("launch_command"):
        st.markdown("**Launch command**")
        render_copy_chip(
            "launch command",
            display["launch_command"],
            f"launch_{a['id']}",
            workspace_id=ws_id,
            approval_id=a["id"],
            task_id=display.get("coding_task_id"),
            log_copy=True,
        )

    st.markdown("**Copy helpers**")
    h1, h2 = st.columns(2)
    with h1:
        render_copy_chip(
            "repo path",
            display.get("repo_path", ""),
            f"repo_{a['id']}",
            workspace_id=ws_id,
            approval_id=a["id"],
            task_id=display.get("coding_task_id"),
        )
    with h2:
        render_copy_chip(
            "cd command",
            display.get("cd_command", ""),
            f"cd_{a['id']}",
            workspace_id=ws_id,
            approval_id=a["id"],
            task_id=display.get("coding_task_id"),
        )

    prompt = display.get("generated_prompt", "")
    if prompt:
        st.markdown("**Generated prompt**")
        with st.expander("Prompt preview", expanded=is_focus):
            st.text_area(
                "Prompt",
                value=prompt[:12000],
                height=min(400, 80 + len(prompt) // 4),
                key=f"coding_prompt_{a['id']}",
                disabled=True,
            )
        render_copy_chip(
            "prompt",
            prompt,
            f"prompt_{a['id']}",
            workspace_id=ws_id,
            approval_id=a["id"],
            task_id=display.get("coding_task_id"),
        )

    action_type = a.get("action_type", "")
    if action_type == "create_patch_plan" or display.get("patch_plan_id"):
        plan_id = display.get("patch_plan_id")
        if a.get("status") == "executed" and plan_id:
            st.success(f"Patch plan #{plan_id} was created.")
            render_patch_plan_link_panel(
                plan_id,
                display.get("patch_plan_stats"),
                f"ap_{a['id']}",
            )
        elif a.get("status") == "pending":
            st.caption("Approving will create a patch plan (no drafts until you split).")
        elif a.get("status") == "failed":
            st.error("Patch plan was not created.")

    nav1, nav2, nav3 = st.columns(3)
    with nav1:
        tid = display.get("coding_task_id")
        if tid and not display.get("task_missing"):
            if st.button("Open coding task", key=f"open_ctask_{a['id']}"):
                navigate_to_coding_task(
                    tid,
                    f"Opened from approval #{a['id']}.",
                )
        elif tid:
            st.warning(f"Coding task #{tid} not found — it may have been removed.")
        else:
            st.caption("No coding task linked to this approval.")
    with nav2:
        pid = display.get("patch_plan_id")
        if pid and not (action_type == "create_patch_plan" and a.get("status") == "executed"):
            if st.button("Open Patch Plan", key=f"open_pplan_{a['id']}"):
                navigate_to_patch_plan(pid)
    with nav3:
        if display.get("related_approval_ids"):
            st.caption(
                "Related: " + ", ".join(f"#{x}" for x in display["related_approval_ids"][:4])
            )


def render_coding_task_detail(
    task: dict,
    workspace: dict,
    profile: dict,
    ws_id: int,
):
    """Task detail panel on Coding Mission Control."""
    from services.coding_approval_ux import (
        list_approvals_for_coding_task,
        parse_task_metadata,
    )
    from services.coding_orchestrator import (
        request_open_cursor_approval,
        request_open_terminal_approval,
        request_patch_plan_from_task,
        request_queue_claude_command,
    )
    meta = parse_task_metadata(task)
    repo_path = profile.get("repo_path") or workspace.get("folder_path", "")

    st.subheader(f"Task #{task['id']}: {task.get('title', '')}")
    st.caption(
        f"Tool: `{task.get('selected_tool')}` · Type: `{task.get('task_type')}` · "
        f"Status: `{task.get('status')}`"
    )

    if meta.get("route_reason"):
        st.markdown(f"**Route reason:** {meta['route_reason']}")

    if task.get("generated_prompt"):
        st.markdown("**Full prompt**")
        st.text_area(
            "Prompt",
            value=task["generated_prompt"],
            height=260,
            key=f"cmc_detail_prompt_{task['id']}",
        )
        render_copy_chip(
            "prompt",
            task["generated_prompt"],
            f"cmc_detail_cp_{task['id']}",
            workspace_id=ws_id,
            task_id=task["id"],
        )

    if task.get("launch_command"):
        st.markdown("**Launch command**")
        render_copy_chip(
            "launch command",
            task["launch_command"],
            f"cmc_detail_lc_{task['id']}",
            workspace_id=ws_id,
            task_id=task["id"],
        )

    if meta.get("last_execute_message"):
        st.caption(f"Last run: {meta['last_execute_message'][:300]}")

    from services.coding_approval_ux import get_patch_plan_id_from_task
    from services.patch_plans import get_patch_plan_stats

    plan_id = get_patch_plan_id_from_task(task)
    if plan_id:
        stats = get_patch_plan_stats(plan_id)
        st.divider()
        render_patch_plan_link_panel(
            plan_id,
            stats,
            f"cmc_task_{task['id']}",
        )

    related = list_approvals_for_coding_task(task["id"])
    if related:
        st.markdown("**Related approvals**")
        for ap in related[:8]:
            st.caption(
                f"#{ap['id']} · `{ap['action_type']}` · {ap['status']} · {ap.get('title', '')[:50]}"
            )
            if st.button("Open in Approval Center", key=f"cmc_ap_{task['id']}_{ap['id']}"):
                st.session_state.focus_approval_id = ap["id"]
                st.session_state.page = "Approval Center"
                st.rerun()
    else:
        st.caption("No approvals linked yet.")

    st.markdown("**Actions**")
    ac1, ac2, ac3, ac4, ac5 = st.columns(5)
    with ac1:
        if st.button("Cursor approval", key=f"cmc_d_cur_{task['id']}"):
            aid = request_open_cursor_approval(
                workspace, repo_path, task_id=task["id"],
            )
            st.success(f"Approval #{aid}")
            st.rerun()
    with ac2:
        if st.button("Terminal approval", key=f"cmc_d_term_{task['id']}"):
            aid = request_open_terminal_approval(
                workspace, repo_path, task_id=task["id"],
            )
            st.success(f"Approval #{aid}")
            st.rerun()
    with ac3:
        if st.button("Patch plan approval", key=f"cmc_d_pp_{task['id']}"):
            aid = request_patch_plan_from_task(
                workspace, task.get("user_request", ""), task_id=task["id"],
            )
            st.success(f"Approval #{aid}")
            st.rerun()
    with ac4:
        if st.button("Queue Claude command", key=f"cmc_d_claude_{task['id']}"):
            ok, msg, aid = request_queue_claude_command(
                workspace, repo_path, task_id=task["id"],
            )
            if ok:
                st.success(msg)
            else:
                st.error(msg)
            st.rerun()
    with ac5:
        if st.button("Re-route", key=f"cmc_d_reroute_{task['id']}"):
            from services.coding_orchestrator import refresh_task_route
            res = refresh_task_route(task["id"], workspace)
            if res.get("ok"):
                st.session_state.cmc_routed_preview = res["routed"]
                st.rerun()
            else:
                st.error(res.get("message"))


# --- Pages ---

def page_dashboard():
    from ui.pages.dashboard_os import render_dashboard_os

    ws = get_active_workspace()
    render_dashboard_os(ws)
    with st.expander("Workspace details", expanded=False):
        if ws:
            st.write(ws.get("description") or "No description.")
            st.write(f"**Priority:** {ws.get('current_priority') or '—'}")
            if st.button("Refresh suggestions for this workspace"):
                agent.refresh_suggestions_for_workspace(ws["id"])
                st.success("Suggestions updated.")
                st.rerun()
        else:
            st.info("Create a workspace under Workspaces.")
        for a in db.list_approvals()[:5]:
            st.caption(f"[{a['status']}] {a['title']} ({a['risk_level']})")


def page_onboarding():
    st.header("Onboarding")
    profile = db.get_user_profile()

    with st.form("onboarding"):
        name = st.text_input("Name", profile.get("name") or "")
        background = st.text_area("Background", profile.get("background") or "")
        goals = st.text_area("Goals", profile.get("goals") or "")
        current_projects = st.text_area(
            "Current projects", profile.get("current_projects") or ""
        )
        university_info = st.text_area(
            "University info", profile.get("university_info") or ""
        )
        work_info = st.text_area("Work info", profile.get("work_info") or "")
        research_interests = st.text_area(
            "Research interests", profile.get("research_interests") or ""
        )
        writing_tone = st.text_input(
            "Writing tone", profile.get("writing_tone") or "professional, clear"
        )
        preferred_social = st.text_input(
            "Preferred social platforms",
            profile.get("preferred_social_platforms") or "LinkedIn, X",
        )
        email_signature = st.text_area(
            "Email signature", profile.get("email_signature") or ""
        )
        telegram_notes = st.text_area(
            "Telegram notes", profile.get("telegram_notes") or ""
        )
        default_approval = st.selectbox(
            "Default approval style",
            ["Always ask", "Ask for high risk only", "Verbose reasons"],
            index=0,
        )
        complete = st.checkbox(
            "Mark onboarding complete",
            value=bool(profile.get("onboarding_complete")),
        )
        if st.form_submit_button("Save profile"):
            db.save_user_profile({
                "name": name,
                "background": background,
                "goals": goals,
                "current_projects": current_projects,
                "university_info": university_info,
                "work_info": work_info,
                "research_interests": research_interests,
                "writing_tone": writing_tone,
                "preferred_social_platforms": preferred_social,
                "email_signature": email_signature,
                "telegram_notes": telegram_notes,
                "default_approval_style": default_approval,
                "onboarding_complete": complete,
            })
            db.log_action("onboarding_saved", "User profile updated")
            st.success("Profile saved.")
            st.rerun()


def _pick_active_workspace_after_delete(deleted_id: int) -> None:
    remaining = db.list_workspaces()
    if not remaining:
        st.session_state.active_workspace_id = None
        return
    ids = {w["id"] for w in remaining}
    cur = st.session_state.get("active_workspace_id")
    if cur not in ids:
        active = next((w for w in remaining if w.get("is_active")), remaining[0])
        st.session_state.active_workspace_id = active["id"]


def page_workspaces():
    from services.workspace_demo import list_demo_workspaces
    from ui import feedback

    st.header("Workspaces")

    confirm_id = st.session_state.get("confirm_delete_workspace_id")
    confirm_clear = st.session_state.get("confirm_clear_demo_workspaces")

    demos = list_demo_workspaces()
    if demos:
        st.caption(f"Demo/temp workspaces detected: {len(demos)}")
        if not confirm_clear:
            if st.button("Clear demo workspaces", type="secondary"):
                st.session_state.confirm_clear_demo_workspaces = True
                feedback.info(
                    f"Click Confirm to remove {len(demos)} demo workspace(s). "
                    "Files on disk are not touched."
                )
                st.rerun()
        else:
            st.warning(
                f"Remove {len(demos)} demo workspace(s)? "
                + ", ".join(d["name"] for d in demos[:5])
                + ("…" if len(demos) > 5 else "")
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Confirm clear demo", type="primary"):
                    count, names = db.clear_demo_workspaces()
                    st.session_state.confirm_clear_demo_workspaces = False
                    _pick_active_workspace_after_delete(-1)
                    feedback.success(
                        f"Cleared {count} demo workspace(s). Files on disk were not touched."
                    )
                    st.rerun()
            with c2:
                if st.button("Cancel clear demo"):
                    st.session_state.confirm_clear_demo_workspaces = False
                    st.rerun()

    with st.expander("Create workspace", expanded=False):
        with st.form("new_workspace"):
            n = st.text_input("Name")
            mode = st.selectbox("Mode", WORKSPACE_MODES)
            folder = st.text_input("Folder path", placeholder="~/Projects/my-app")
            desc = st.text_area("Description")
            goals = st.text_area("Goals")
            priority = st.text_input("Current priority")
            if st.form_submit_button("Create"):
                if n:
                    ok, msg = validate_folder_path(folder) if folder else (True, "")
                    if folder and not ok:
                        st.error(msg)
                    else:
                        wid = db.create_workspace({
                            "name": n,
                            "mode": mode,
                            "folder_path": folder,
                            "description": desc,
                            "goals": goals,
                            "current_priority": priority,
                        })
                        db.log_action("workspace_created", f"Created {n}", workspace_id=wid)
                        st.session_state.active_workspace_id = wid
                        st.success(f"Created workspace: {n}")
                        st.rerun()
                else:
                    st.error("Name required.")

    for w in db.list_workspaces():
        with st.container(border=True):
            st.subheader(f"{w['name']} · {w['mode']}")
            st.caption(f"`{w.get('folder_path') or 'no folder'}`")
            st.write(w.get("description") or "")
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("Set active", key=f"act_{w['id']}"):
                    st.session_state.active_workspace_id = w["id"]
                    feedback.success(f"Active workspace: {w['name']}")
                    st.rerun()
            with c2:
                if st.button("Refresh suggestions", key=f"sug_{w['id']}"):
                    agent.refresh_suggestions_for_workspace(w["id"])
                    feedback.info("Suggestions refreshed.")
                    st.rerun()
            with c3:
                if confirm_id == w["id"]:
                    st.warning(
                        "Remove this workspace from Mac Life Agent? "
                        "Files on disk are **not** deleted."
                    )
                    y, n = st.columns(2)
                    with y:
                        if st.button("Confirm delete", key=f"del_yes_{w['id']}", type="primary"):
                            ok, msg = db.delete_workspace(w["id"])
                            st.session_state.confirm_delete_workspace_id = None
                            if ok:
                                _pick_active_workspace_after_delete(w["id"])
                                feedback.success(
                                    "Workspace deleted. Files on disk were not touched."
                                )
                            else:
                                feedback.error(msg)
                            st.rerun()
                    with n:
                        if st.button("Cancel", key=f"del_no_{w['id']}"):
                            st.session_state.confirm_delete_workspace_id = None
                            st.rerun()
                else:
                    if st.button("Delete workspace", key=f"del_{w['id']}"):
                        st.session_state.confirm_delete_workspace_id = w["id"]
                        feedback.info("Workspace delete confirmation required — click Confirm delete.")
                        st.rerun()


def _get_chat_history(ws) -> list:
    key = agent.chat_history_key(ws)
    if key not in st.session_state:
        st.session_state[key] = []
    return st.session_state[key]


def _clear_chat_history(ws) -> None:
    key = agent.chat_history_key(ws)
    st.session_state[key] = []
    st.session_state.pop(f"{key}_last_user", None)
    st.session_state.pop(f"{key}_last_context", None)


def _chat_context(ws, profile) -> dict:
    """Shared context for a chat turn."""
    selected = st.session_state.get("chat_selected_file", "")
    preview = ""
    if ws and selected:
        ok, preview = agent.get_selected_file_preview(ws, selected)
        if not ok:
            st.session_state["chat_file_preview_error"] = preview
            preview = ""
        else:
            st.session_state.pop("chat_file_preview_error", None)
    files = agent.gather_workspace_files_summary(ws)
    recent = db.list_action_logs(limit=10)
    git_status = agent.get_git_status_summary(ws.get("folder_path", "")) if ws else ""
    return {
        "workspace": ws,
        "profile": profile,
        "files": files,
        "recent": recent,
        "selected_file": selected,
        "file_preview": preview,
        "git_status": git_status,
    }


def _run_agent_turn(user_message: str, regenerate: bool = False) -> None:
    ws = get_active_workspace()
    profile = db.get_user_profile()
    history = _get_chat_history(ws)
    key = agent.chat_history_key(ws)

    if regenerate:
        if history and history[-1].get("role") == "assistant":
            history.pop()
        user_message = st.session_state.get(f"{key}_last_user", user_message)
        ctx_saved = st.session_state.get(f"{key}_last_context", {})
    else:
        history.append({"role": "user", "content": user_message})
        st.session_state[f"{key}_last_user"] = user_message
        ctx_saved = None

    if ctx_saved:
        ctx = ctx_saved
    else:
        ctx = _chat_context(ws, profile)
        st.session_state[f"{key}_last_context"] = ctx

    if regenerate:
        prior = history[:-1] if history and history[-1].get("role") == "user" else list(history)
    else:
        prior = history[:-1] if history and history[-1].get("role") == "user" else list(history)

    result = agent.generate_agent_response(
        user_message,
        ctx["workspace"],
        ctx["profile"],
        ctx["files"],
        ctx["recent"],
        chat_history=prior,
        selected_file=ctx["selected_file"],
        file_preview=ctx["file_preview"],
        git_status=ctx["git_status"],
    )

    history.append({
        "role": "assistant",
        "content": result.get("reply", ""),
        "suggested_actions": result.get("suggested_actions", []),
        "source": result.get("source", "fallback"),
        "model": result.get("model", "local-template"),
        "warning": result.get("warning"),
    })
    st.session_state[key] = history


def _render_suggested_action_card(action: dict, workspace_id: Optional[int], key_suffix: str):
    """Show one suggested action with approval/draft button."""
    action_type = action.get("action_type", "none")
    with st.container(border=True):
        st.markdown(f"**{action.get('title', 'Suggested action')}**")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(
                risk_badge(action.get("risk_level", "Medium")),
                unsafe_allow_html=True,
            )
        with col2:
            need = action.get("approval_needed", agent.action_requires_approval(action_type))
            st.caption(f"Approval needed: **{'yes' if need else 'no'}**")
        if action.get("why_useful"):
            st.write(f"*{action['why_useful']}*")
        if action.get("reason"):
            st.caption(action["reason"])
        st.caption(f"Type: `{action_type}` · Target: `{action.get('target') or '—'}`")
        payload = action.get("exact_payload")
        if payload and action_type not in ("ask_clarifying_question",):
            with st.expander("Payload", expanded=False):
                st.json(payload if isinstance(payload, dict) else {"value": payload})

        if action_type == "none":
            return

        need = action.get("approval_needed", agent.action_requires_approval(action_type))
        if action_type == "propose_edit":
            if st.button("Open in Patch Review", key=f"patch_review_{key_suffix}"):
                result = agent.apply_suggested_action(action, workspace_id)
                if result.get("ok") and result.get("patch_draft_id"):
                    st.session_state.open_patch_draft_id = result["patch_draft_id"]
                    st.session_state._patch_handoff_msg = (
                        "Opened from Agent Chat — review diff, then Submit for approval."
                    )
                    st.session_state.page = "Patch Review"
                    st.rerun()
                elif result.get("ok"):
                    st.success(result["message"])
                else:
                    st.error(result.get("message", "Failed"))
            return

        if action_type == "create_coding_task":
            if st.button("Open Coding Mission Control", key=f"coding_mc_{key_suffix}"):
                result = agent.apply_suggested_action(action, workspace_id)
                if result.get("ok") and result.get("coding_task_id"):
                    st.session_state.open_coding_task_id = result["coding_task_id"]
                    st.session_state._coding_handoff_msg = (
                        "Task routed from Agent Chat — review tool, prompt, and approvals."
                    )
                    st.session_state.page = "Coding Mission Control"
                    st.rerun()
                elif result.get("ok"):
                    st.success(result["message"])
                else:
                    st.error(result.get("message", "Failed"))
            return

        if action_type == "create_patch_plan":
            if st.button("Open Patch Plan", key=f"patch_plan_{key_suffix}"):
                result = agent.apply_suggested_action(action, workspace_id)
                if result.get("ok") and result.get("patch_plan_id"):
                    st.session_state.open_patch_plan_id = result["patch_plan_id"]
                    st.session_state._patch_plan_handoff_msg = (
                        "Plan created from Agent Chat — review items, then Split into patch drafts."
                    )
                    st.session_state.page = "Patch Plans"
                    st.rerun()
                elif result.get("ok"):
                    st.success(result["message"])
                else:
                    st.error(result.get("message", "Failed"))
            return

        from ui import feedback

        c_btn1, c_btn2, c_btn3 = st.columns(3)
        with c_btn1:
            if need:
                if st.button("Create approval", key=f"apply_action_{key_suffix}"):
                    result = agent.apply_suggested_action(action, workspace_id)
                    if result.get("ok"):
                        feedback.success(result["message"])
                        if result.get("approval_id"):
                            feedback.info("Open Approval Center to approve — nothing runs until you do.")
                    else:
                        feedback.error(result.get("message", "Failed"))
                    st.rerun()
            else:
                if st.button("Save as draft", key=f"apply_action_{key_suffix}"):
                    result = agent.apply_suggested_action(action, workspace_id)
                    if result.get("ok"):
                        feedback.success(result["message"])
                        if result.get("draft_id"):
                            feedback.info(f"Draft #{result['draft_id']} saved.")
                    else:
                        feedback.error(result.get("message", "Failed"))
                    st.rerun()
        with c_btn2:
            if not need and st.button("Create approval anyway", key=f"force_ap_{key_suffix}"):
                forced = {**action, "approval_needed": True}
                if action_type in agent._DRAFT_ACTION_TYPES:
                    from approvals import request_approval
                    aid = request_approval(
                        action_type="create_draft",
                        title=action.get("title", "Draft"),
                        reason=action.get("reason", ""),
                        risk_level=action.get("risk_level", "Low"),
                        target=action.get("target", ""),
                        exact_payload=action.get("exact_payload") or {},
                        workspace_id=workspace_id,
                    )
                    feedback.success(f"Approval card #{aid} created.")
                else:
                    feedback.info("Use Create approval for this action type.")
                st.rerun()
        with c_btn3:
            if st.button("Ignore", key=f"ignore_{key_suffix}"):
                feedback.info("Suggestion ignored.")
                st.rerun()


def page_agent_chat():
    from ui.chat.chat_shell import (
        render_chat_mission_bar,
        render_conversational_prompt,
    )

    ws = get_active_workspace()
    profile = db.get_user_profile()

    starter = render_conversational_prompt()
    if starter:
        st.session_state._chat_starter_prompt = starter
    render_chat_mission_bar(ws)

    if not ws:
        st.info("Select a workspace in the glass sidebar for full context.")
        return
    st.caption(f"{ws['name']} · {ws['mode']}")

    # --- Workspace snapshot ---
    ctx_probe = _chat_context(ws, profile)
    snap = agent.build_workspace_snapshot(
        ws,
        selected_file=ctx_probe["selected_file"],
        selected_preview=ctx_probe["file_preview"],
        recent_actions=ctx_probe["recent"],
    )
    with st.expander("Workspace context", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Folder:** `{snap['folder']}`")
            st.markdown(f"**Mode:** {snap['mode']} · **LLM:** {snap['llm_mode']}")
            st.markdown(f"**Model:** `{snap['model']}`")
            st.markdown(f"**Selected file:** `{snap['selected_file']}`")
            if ctx_probe["file_preview"]:
                st.caption(f"Preview loaded: {snap['selected_preview_len']} chars")
        with c2:
            st.markdown("**Git status**")
            st.code(snap["git_status"][:600] or "(n/a)", language="bash")
        err = st.session_state.get("chat_file_preview_error")
        if err:
            st.warning(f"File preview blocked: {err}")
        st.markdown("**Recent audit**")
        st.text(snap["recent_actions"][:400])

    # --- File picker + quick actions ---
    if ws and ws.get("folder_path"):
        selectable = file_tools.list_selectable_files(ws["folder_path"])
        st.selectbox(
            "Selected file (safe text only)",
            options=[""] + selectable,
            key="chat_selected_file",
            format_func=lambda x: x or "(none)",
        )
        sel = st.session_state.get("chat_selected_file", "")
        if sel:
            ok, prev = agent.get_selected_file_preview(ws, sel)
            b1, b2, b3, b4 = st.columns(4)
            quick = [
                (b1, "Summarize selected file", "Summarize this file clearly for a beginner."),
                (b2, "Find possible bugs", "Review this file for possible bugs and risky patterns."),
                (b3, "Explain simply", "Explain this file in simple terms for a beginner."),
                (b4, "Suggest edits", "Suggest small safe edits to this file (propose only, no execution)."),
            ]
            for col, label, task in quick:
                with col:
                    if st.button(label, key=f"q_{label}"):
                        if not ok:
                            st.error(prev)
                        else:
                            msg = agent.build_file_task_message(task, sel, prev)
                            _run_agent_turn(msg)
                            st.rerun()

    history = _get_chat_history(ws)
    hcol1, hcol2, hcol3 = st.columns([1, 1, 2])
    with hcol1:
        if st.button("Clear chat"):
            _clear_chat_history(ws)
            st.rerun()
    with hcol2:
        can_regen = history and history[-1].get("role") == "assistant"
        if st.button("Regenerate last reply", disabled=not can_regen):
            _run_agent_turn("", regenerate=True)
            st.rerun()

    for i, msg in enumerate(history):
        with st.chat_message(msg["role"]):
            st.markdown(msg.get("content", ""))
            if msg["role"] == "assistant":
                if msg.get("warning"):
                    st.warning(msg["warning"])
                src = msg.get("source", "fallback")
                model = msg.get("model", OPENAI_MODEL if src == "openai" else "local-template")
                st.caption(f"Source: **{src}** · Model: `{model}`")
                for j, action in enumerate(msg.get("suggested_actions") or []):
                    _render_suggested_action_card(
                        action,
                        st.session_state.get("active_workspace_id"),
                        key_suffix=f"{i}_{j}",
                    )

    prompt = st.chat_input("What are we building today?")
    starter = st.session_state.pop("_chat_starter_prompt", None)
    if starter and not prompt:
        _run_agent_turn(starter)
        st.session_state.agent_thinking = False
        st.rerun()
    if prompt:
        st.session_state.agent_thinking = True
        st.session_state.current_mission = prompt[:200]
        _run_agent_turn(prompt)
        st.session_state.agent_thinking = False
        st.rerun()


def page_suggestions():
    st.header("Suggestions")
    ws = get_active_workspace()
    if not ws:
        st.warning("Select or create a workspace.")
        return

    col1, col2 = st.columns([1, 3])
    with col1:
        if st.button("Generate mode suggestions"):
            agent.refresh_suggestions_for_workspace(ws["id"])
            st.rerun()

    items = db.list_suggestions(workspace_id=ws["id"])
    if not items:
        st.info("Click 'Generate mode suggestions' to populate cards.")
        return

    user_input = st.text_input("Optional context for this action", key="sug_input")

    for s in items:
        with st.container(border=True):
            st.markdown(f"### {s['title']}")
            st.write(s["description"])
            st.caption(f"Type: {s['suggestion_type']} · {s['status']}")
            if st.button("Run", key=f"run_sug_{s['id']}"):
                result = agent.handle_suggestion_action(
                    ws["id"],
                    s["suggestion_type"],
                    user_input=user_input,
                )
                db.update_suggestion_status(s["id"], "used")
                if result.get("kind") == "draft":
                    st.success("Draft created — see relevant Drafts page.")
                    copy_button("output", result["content"], f"copy_{s['id']}")
                elif result.get("kind") == "approval":
                    st.warning(result["message"])
                    st.text_area("Preview", result.get("content", ""), height=200)
                elif result.get("kind") == "listing":
                    st.markdown(result["content"])
                elif result.get("kind") == "error":
                    st.error(result["message"])
                else:
                    st.info(result.get("message", "Done."))


def _render_approval_execution_block(a: dict, payload: dict) -> None:
    from services.approval_descriptions import describe_approval

    desc = describe_approval(a.get("action_type", ""), payload)
    st.markdown("**What will happen**")
    st.write(desc["will"])
    st.markdown("**What will NOT happen**")
    st.write(desc["wont"])
    st.caption(f"Expected: {desc['result']}")

    if a["status"] in ("executed", "failed", "approved"):
        log = db.get_latest_action_log_for_approval(a["id"])
        summary = payload.get("execution_summary") or (log.get("message") if log else "")
        if summary:
            st.markdown("**Execution result**")
            st.code(summary[:4000], language=None)
        if payload.get("draft_id"):
            st.info(f"Draft #{payload['draft_id']} created — check Email/Social/Telegram or drafts.")
        if payload.get("patch_plan_id"):
            if st.button("Open Patch Plan", key=f"open_plan_{a['id']}"):
                navigate_to_patch_plan(int(payload["patch_plan_id"]))
        if a.get("executed_at"):
            st.caption(f"Executed at: {a['executed_at']}")


def render_approval_card(a: dict, focus_id: Optional[int] = None):
    from ui import feedback

    is_focus = focus_id is not None and a.get("id") == focus_id
    if is_focus:
        st.markdown(
            '<div class="approval-focus-marker">📍 Focused approval</div>',
            unsafe_allow_html=True,
        )
    with st.container(border=True):
        if is_focus:
            st.markdown("**← Focused approval**")
        st.markdown(f"### {a['title']}")
        st.write(a.get("reason") or "")
        try:
            payload = a.get("exact_payload")
            if isinstance(payload, str):
                payload = json.loads(payload or "{}")
        except json.JSONDecodeError:
            payload = {}

        from services.coding_approval_ux import (
            is_coding_approval,
            resolve_coding_approval_display,
        )
        action_type = a.get("action_type", "")
        if is_coding_approval(action_type) or (
            action_type == "run_terminal" and isinstance(payload, dict)
            and (payload.get("coding_task_id") or payload.get("claude_queued"))
        ):
            display = resolve_coding_approval_display(a)
            if action_type == "run_terminal":
                display["generated_prompt"] = display.get("generated_prompt") or (
                    f"Terminal command: `{payload.get('command', '')}`\n"
                    f"Working directory: `{payload.get('working_directory', '')}`"
                )
            render_coding_approval_card(a, display, focus_id=focus_id)
        elif a.get("action_type") == "apply_patch" and isinstance(payload, dict):
            st.markdown(risk_badge(a.get("risk_level", "Medium")), unsafe_allow_html=True)
            st.caption(f"**Type:** {action_type} · **Status:** {a['status']}")
            st.caption(f"Target: `{a.get('target') or '—'}`")
            from services.patch_ui import (
                inject_patch_diff_css,
                render_patch_diff,
                render_patch_stats,
            )
            inject_patch_diff_css()
            proposal = payload.get("proposal") or {}
            target = payload.get("target_file") or proposal.get("target_file", "")
            ops = proposal.get("operations", [])
            st.caption(f"**File:** `{target}` · **Operations:** {len(ops)}")
            stats = payload.get("diff_stats") or {}
            render_patch_stats(stats, len(ops))
            render_patch_diff(
                payload.get("old_content", ""),
                payload.get("new_content", ""),
                Path(target).name if target else "file",
                payload.get("diff_preview", ""),
                stats=stats,
                ui_key=f"approval_diff_{a['id']}",
            )
            if payload.get("patch_history_id"):
                st.caption(f"Patch history #{payload['patch_history_id']}")
            if payload.get("patch_draft_id"):
                st.caption(f"From patch draft #{payload['patch_draft_id']}")
            nav1, nav2 = st.columns(2)
            with nav1:
                if st.button("Open draft in Patch Review", key=f"open_draft_{a['id']}"):
                    from services.patch_nav import resolve_draft_id_for_approval
                    did = resolve_draft_id_for_approval(a["id"], payload)
                    if did:
                        st.session_state.open_patch_draft_id = did
                        st.session_state.page = "Patch Review"
                        st.rerun()
                    else:
                        st.warning(
                            "No patch draft linked to this approval. "
                            "It may have been created outside Patch Review."
                        )
            with nav2:
                if payload.get("patch_draft_id"):
                    st.caption(f"Draft #{payload['patch_draft_id']}")
        else:
            st.markdown(risk_badge(a.get("risk_level", "Medium")), unsafe_allow_html=True)
            st.caption(f"**Type:** `{action_type}` · **Status:** {a['status']}")
            st.caption(f"Target: `{a.get('target') or '—'}`")
            _render_approval_execution_block(a, payload)
            if payload:
                with st.expander("Payload", expanded=False):
                    st.json(payload)

        if a["status"] == "pending":
            c1, c2, c3, c4 = st.columns(4)
            with c1:
                if st.button("Approve once", key=f"ap_{a['id']}"):
                    ok, msg = approvals.approve_once(a["id"])
                    if ok:
                        feedback.success(msg[:500])
                    else:
                        feedback.error(msg[:500])
                    st.rerun()
            with c2:
                if st.button("Reject", key=f"rj_{a['id']}"):
                    approvals.reject_approval(a["id"])
                    feedback.info(f"Approval #{a['id']} rejected.")
                    st.rerun()
            with c3:
                if st.button("Needs edit", key=f"ne_{a['id']}"):
                    approvals.mark_needs_edit(a["id"])
                    feedback.info("Marked needs edit.")
                    st.rerun()
            with c4:
                if st.button("Delete card", key=f"del_ap_{a['id']}"):
                    st.session_state[f"confirm_del_ap_{a['id']}"] = True
                    feedback.info("Confirm delete below.")
                    st.rerun()
            if st.session_state.get(f"confirm_del_ap_{a['id']}"):
                st.warning("Delete this approval card permanently?")
                d1, d2 = st.columns(2)
                with d1:
                    if st.button("Confirm delete card", key=f"del_ap_y_{a['id']}"):
                        ok, msg = db.delete_approval(a["id"])
                        st.session_state.pop(f"confirm_del_ap_{a['id']}", None)
                        if ok:
                            feedback.success(msg)
                        else:
                            feedback.error(msg)
                        st.rerun()
                with d2:
                    if st.button("Cancel", key=f"del_ap_n_{a['id']}"):
                        st.session_state.pop(f"confirm_del_ap_{a['id']}", None)
                        st.rerun()
        elif a["status"] in ("executed", "failed"):
            _render_approval_execution_block(a, payload)


def page_approval_center():
    from ui.components.base import section_title
    from ui.patches.patch_shell import inject_patch_viewer_css

    st.markdown(
        section_title("Approval Center", "Every write, run, and launch is gated here"),
        unsafe_allow_html=True,
    )
    inject_patch_viewer_css()
    from services.patch_ui import inject_patch_diff_css
    inject_patch_diff_css()

    focus_id = st.session_state.pop("focus_approval_id", None)
    if focus_id:
        st.info(f"Focused on approval #{focus_id}.")

    tab_pending, tab_all = st.tabs(["Pending", "All"])
    with tab_pending:
        pending = db.list_approvals(status="pending")
        if focus_id:
            pending = sorted(pending, key=lambda x: (0 if x["id"] == focus_id else 1))
        for a in pending:
            render_approval_card(a, focus_id=focus_id)
        if not pending:
            st.success("No pending approvals.")
    with tab_all:
        all_a = db.list_approvals()
        if focus_id:
            all_a = sorted(all_a, key=lambda x: (0 if x["id"] == focus_id else 1))
        for a in all_a:
            render_approval_card(a, focus_id=focus_id)


def page_file_workspace():
    st.header("File Workspace")
    ws = get_active_workspace()
    if not ws:
        st.warning("No active workspace.")
        return

    folder = ws.get("folder_path", "")
    if folder:
        st.markdown(file_tools.list_workspace_files(folder))

    st.subheader("Read file (safe)")
    path = st.text_input("File path", value=folder or "")
    if st.button("Read") and path:
        ok, content = file_tools.read_text_file(path)
        if ok:
            st.text_area("Content", content, height=300)
        else:
            st.error(content)

    st.subheader("Propose create markdown (requires approval)")
    new_path = st.text_input("New .md path", value=f"{folder}/notes.md" if folder else "")
    new_content = st.text_area("Markdown content", height=150)
    if st.button("Request create file") and new_path:
        aid = approvals.request_approval(
            action_type="create_file",
            title=f"Create {Path(new_path).name}",
            reason="Creates a new markdown file.",
            risk_level="Medium",
            target=new_path,
            exact_payload={"path": new_path, "content": new_content},
            workspace_id=ws["id"],
        )
        st.success(f"Approval card #{aid} created — go to Approval Center.")


def page_terminal_queue():
    st.header("Terminal Queue")
    st.caption("Commands never auto-run. Approve in Approval Center.")

    ws = get_active_workspace()
    cmd = st.text_input("Command", placeholder="git status")
    cwd = st.text_input(
        "Working directory",
        value=ws.get("folder_path", "") if ws else str(Path.home()),
    )
    if st.button("Queue command") and cmd:
        ok, msg, aid = terminal_tools.propose_terminal_command(
            cmd, cwd, workspace_id=ws["id"] if ws else None
        )
        if ok:
            st.success(f"{msg} (approval #{aid})")
        else:
            st.error(msg)

    st.subheader("Queue history")
    for row in db.list_terminal_commands():
        with st.container(border=True):
            st.code(f"{row['command']}", language="bash")
            st.caption(f"cwd: {row['working_directory']} · {row['status']}")
            if row.get("output"):
                st.text(row["output"][:2000])


def page_claude_prompts():
    st.header("Claude Code Prompts")
    ws = get_active_workspace()
    profile = db.get_user_profile()
    task = st.text_area("Task description", height=80)
    if st.button("Generate prompt"):
        if not ws:
            st.error("Select a workspace.")
        else:
            prompt = claude_tools.generate_claude_code_prompt(
                task or "Implement next feature",
                workspace=ws,
                profile=profile,
            )
            db.save_draft("claude_code", prompt, ws["id"], title="Claude Code")
            copy_button("Claude Code prompt", prompt, "claude_gen")

    st.subheader("Saved prompts")
    for d in db.list_drafts(draft_type="claude_code"):
        with st.expander(d.get("title") or f"Draft {d['id']}"):
            copy_button("prompt", d["content"], f"claude_{d['id']}")


def page_social_drafts():
    st.header("Social Drafts")
    ws = get_active_workspace()
    profile = db.get_user_profile()
    platform = st.selectbox("Platform", ["LinkedIn", "X", "Instagram", "TikTok/Reel"])
    topic = st.text_input("Topic")
    if st.button("Generate draft") and ws:
        text = social_tools.generate_social_draft(platform, topic or "Update", ws, profile)
        db.save_draft("social", text, ws["id"], platform=platform, title=f"{platform} draft")
        copy_button("Social draft", text, "social_new")

    if st.button("Request post (approval)") and ws:
        drafts = db.list_drafts(draft_type="social", workspace_id=ws["id"])
        content = drafts[0]["content"] if drafts else topic
        aid = request_post_social(platform, content, ws["id"])
        st.warning(f"Post requires approval — card #{aid}")

    for d in db.list_drafts(draft_type="social"):
        with st.expander(f"{d.get('platform')} · {d.get('title', d['id'])}"):
            copy_button("draft", d["content"], f"soc_{d['id']}")


def page_email_drafts():
    st.header("Email Drafts")
    ws = get_active_workspace()
    profile = db.get_user_profile()
    purpose = st.text_input("Purpose", value="follow-up")
    if st.button("Generate draft") and ws:
        draft = email_tools.generate_email_draft(purpose, ws, profile)
        db.save_draft(
            "email", draft["body"], ws["id"],
            title=draft["subject"],
            metadata={"subject": draft["subject"]},
        )
        st.text_input("Subject", draft["subject"])
        copy_button("Email body", draft["body"], "email_new")

    to = st.text_input("To (for send approval)")
    if st.button("Request send approval") and ws:
        drafts = db.list_drafts(draft_type="email", workspace_id=ws["id"])
        body = drafts[0]["content"] if drafts else ""
        meta = json.loads(drafts[0].get("metadata") or "{}") if drafts else {}
        aid = request_send_email(to, meta.get("subject", "Subject"), body, ws["id"])
        st.warning(f"Send requires approval — card #{aid}")

    for d in db.list_drafts(draft_type="email"):
        with st.expander(d.get("title") or f"Email {d['id']}"):
            copy_button("email", d["content"], f"em_{d['id']}")


def page_telegram_drafts():
    st.header("Telegram Drafts")
    ws = get_active_workspace()
    profile = db.get_user_profile()
    purpose = st.text_input("Purpose", value="status update")
    if st.button("Generate draft") and ws:
        text = telegram_tools.generate_telegram_draft(purpose, ws, profile)
        db.save_draft("telegram", text, ws["id"], title="Telegram")
        copy_button("Telegram draft", text, "tg_new")

    if st.button("Request send approval") and ws:
        drafts = db.list_drafts(draft_type="telegram", workspace_id=ws["id"])
        text = drafts[0]["content"] if drafts else purpose
        aid = request_send_telegram(text, workspace_id=ws["id"])
        st.warning(f"Send requires approval — card #{aid}")

    for d in db.list_drafts(draft_type="telegram"):
        with st.expander(f"Draft {d['id']}"):
            copy_button("telegram", d["content"], f"tg_{d['id']}")


def page_settings():
    from config import OPENAI_MODEL
    from services.available_actions import AVAILABLE_ACTIONS
    from services.openai_settings import (
        get_openai_key_status,
        mask_api_key,
        test_openai_api_key,
    )
    from ui import feedback

    st.header("Settings")

    st.subheader("API Keys & Model Settings")
    status = get_openai_key_status()
    st.info(
        f"**Status:** {status['status_label']} · Source: {status['source']} · "
        f"Masked: `{status['masked_key'] or '—'}`"
    )
    if status["has_env_key"] and status["has_db_key"]:
        st.caption("UI key is used when set; otherwise OPENAI_API_KEY from environment.")

    enable_openai = st.checkbox(
        "Enable OpenAI usage",
        value=status["openai_enabled"],
        help="When off, agent uses local templates only.",
    )
    show_key = st.checkbox("Show key while typing", value=False)
    new_key = st.text_input(
        "OpenAI API key",
        type="default" if show_key else "password",
        value="",
        placeholder="sk-… (leave blank to keep current)",
    )
    preferred = st.text_input(
        "Preferred model",
        value=status.get("preferred_model") or OPENAI_MODEL,
    )
    fallback = st.text_input(
        "Fallback model (optional)",
        value=status.get("fallback_model") or "",
    )

    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if st.button("Save OpenAI key", type="primary"):
            settings = db.get_api_settings()
            data = {
                "openai_enabled": 1 if enable_openai else 0,
                "openai_preferred_model": preferred,
                "openai_fallback_model": fallback,
            }
            if new_key.strip():
                data["openai_api_key"] = new_key.strip()
            db.save_api_settings({**settings, **data})
            feedback.success("OpenAI settings saved. Key is masked in the UI.")
            st.rerun()
    with b2:
        if st.button("Test OpenAI key"):
            key = new_key.strip() or __import__("agent").get_openai_api_key()
            ok, msg = test_openai_api_key(key if new_key.strip() else None)
            if ok:
                feedback.success(msg)
            else:
                feedback.error(msg)
            st.rerun()
    with b3:
        if st.button("Delete OpenAI key"):
            st.session_state.confirm_delete_openai_key = True
            feedback.info("Click Confirm delete key to remove the saved UI key.")
            st.rerun()
    with b4:
        masked = status["masked_key"]
        if masked:
            st.caption(f"Saved: `{masked}`")

    if st.session_state.get("confirm_delete_openai_key"):
        st.warning("Delete the OpenAI key stored in Settings? (Does not unset env var.)")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Confirm delete key", type="primary"):
                db.clear_openai_api_key()
                st.session_state.confirm_delete_openai_key = False
                feedback.success("OpenAI key removed from Settings database.")
                st.rerun()
        with c2:
            if st.button("Cancel delete key"):
                st.session_state.confirm_delete_openai_key = False
                st.rerun()

    st.divider()
    st.subheader("Available actions")
    st.caption("What Mac Life Agent can create or run — approval-gated where noted.")
    for item in AVAILABLE_ACTIONS:
        with st.expander(item["name"], expanded=False):
            st.write(f"**Needs approval?** {item['approval']}")
            st.write(f"**Writes to disk?** {item['writes_disk']}")
            st.write(item["note"])

    st.subheader("Safety model")
    st.markdown("""
    - **Draft-only:** chat can save drafts without executing writes.
    - **Approval required:** terminal, patches, Cursor, file create/edit.
    - **Blocked:** sudo, rm, destructive shell, silent automation.
    """)


def _load_open_patch_plan(ws) -> Optional[dict]:
    pid = st.session_state.pop("open_patch_plan_id", None)
    if pid:
        from services.patch_plans import get_patch_plan_full
        return get_patch_plan_full(pid)
    active = st.session_state.get("active_patch_plan_id")
    if active:
        from services.patch_plans import get_patch_plan_full
        return get_patch_plan_full(active)
    return None


def page_patch_plans():
    st.header("Patch Plans")
    st.caption(
        "Plan changes across multiple files · Split into one draft per file · "
        "Each file still needs its own approval"
    )

    from services.patch_plans import (
        generate_patch_plan,
        get_patch_plan_full,
        list_patch_plans,
        save_patch_plan,
        split_plan_into_drafts,
        update_plan_status,
    )

    ws = get_active_workspace()
    if not ws:
        st.warning("Select a workspace.")
        return

    handoff = st.session_state.pop("_patch_plan_handoff_msg", None)
    if handoff:
        st.info(handoff)

    opened = _load_open_patch_plan(ws)
    if opened:
        st.session_state.active_patch_plan_id = opened["id"]

    # --- Create plan ---
    with st.expander("Create new multi-file plan", expanded=not opened):
        request = st.text_area(
            "What should change? (e.g. improve dashboard layout and update README)",
            height=80,
            key="plan_new_request",
        )
        if st.button("Generate plan (no writes)", key="plan_generate"):
            if not request.strip():
                st.error("Enter a request.")
            else:
                plan_data = generate_patch_plan(request, ws["id"])
                if plan_data.get("error"):
                    st.error(plan_data["error"])
                else:
                    st.session_state._plan_preview = plan_data
                    st.session_state._plan_preview_request = request
                    st.rerun()
        preview = st.session_state.get("_plan_preview")
        if preview:
            st.markdown(f"**{preview.get('title', 'Plan')}**")
            st.write(preview.get("summary", ""))
            st.caption(f"Source: {preview.get('source', 'unknown')}")
            for item in preview.get("items", []):
                with st.container(border=True):
                    st.markdown(f"`{item.get('target_file')}` · **{item.get('risk_level', 'Medium')}**")
                    st.write(item.get("reason", ""))
                    st.caption(item.get("change_summary", ""))
            if st.button("Save plan", key="plan_save"):
                pid = save_patch_plan(
                    preview,
                    st.session_state.get("_plan_preview_request", request),
                    ws["id"],
                )
                st.session_state.active_patch_plan_id = pid
                st.session_state.pop("_plan_preview", None)
                st.session_state.pop("_plan_preview_request", None)
                st.success(f"Saved patch plan #{pid}")
                st.rerun()

    # --- List plans ---
    st.subheader("Plans in this workspace")
    plans = list_patch_plans(ws["id"])
    if not plans:
        st.caption("No plans yet.")
    for p in plans[:12]:
        c1, c2 = st.columns([4, 1])
        with c1:
            st.markdown(f"**#{p['id']}** · {p.get('title', '')[:60]}")
            st.caption(f"Status: `{p.get('status')}` · {p.get('updated_at', '')[:19]}")
        with c2:
            if st.button("Open", key=f"open_plan_{p['id']}"):
                st.session_state.active_patch_plan_id = p["id"]
                st.rerun()

    plan_id = st.session_state.get("active_patch_plan_id")
    plan = get_patch_plan_full(plan_id) if plan_id else opened
    if not plan:
        return

    st.divider()
    st.subheader(f"Plan #{plan['id']}: {plan.get('title', '')}")
    st.write(plan.get("summary") or "")

    from services.coding_approval_ux import find_coding_task_for_plan
    linked_task = find_coding_task_for_plan(plan["id"], workspace_id=ws["id"])
    if linked_task:
        with st.container(border=True):
            st.markdown("**Source coding task**")
            st.caption(
                f"**{linked_task.get('title', '')}** · "
                f"tool `{linked_task.get('selected_tool', '')}` · "
                f"task status `{linked_task.get('status', '')}`"
            )
            if st.button("Open Coding Task", key=f"plan_to_task_{plan['id']}"):
                navigate_to_coding_task(
                    linked_task["id"],
                    f"Linked to patch plan #{plan['id']}.",
                )
    else:
        st.caption("No coding task linked to this plan.")

    st.caption(f"Status: **{plan.get('status')}** · Request: {plan.get('user_request', '')[:200]}")

    status = plan.get("status", "draft")
    if status in PATCH_PLAN_STATUSES:
        st.progress(
            max(0, PATCH_PLAN_STATUSES.index(status)) / max(len(PATCH_PLAN_STATUSES) - 1, 1)
        )

    items = plan.get("items") or []
    applied_n = sum(1 for i in items if i.get("status") == "applied")
    draft_n = sum(1 for i in items if i.get("patch_draft_id"))
    st.caption(
        f"{len(items)} file(s) · {draft_n} draft(s) · {applied_n} applied"
    )

    for item in items:
        with st.container(border=True):
            st.markdown(
                f"`{item.get('target_file')}` · "
                f"{risk_badge(item.get('risk_level', 'Medium'))}",
                unsafe_allow_html=True,
            )
            st.write(item.get("reason", ""))
            st.caption(item.get("change_summary", ""))
            st.caption(f"Item status: `{item.get('status')}`")
            did = item.get("patch_draft_id")
            if did:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Open draft", key=f"plan_draft_{item['id']}"):
                        st.session_state.open_patch_draft_id = did
                        st.session_state.page = "Patch Review"
                        st.rerun()
                with c2:
                    st.caption(f"Draft #{did}")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        if status == "draft" and items and st.button(
            "Split into patch drafts", key="plan_split"
        ):
            ok, msg, draft_ids = split_plan_into_drafts(plan["id"])
            if ok:
                st.success(msg)
                st.session_state.active_patch_plan_id = plan["id"]
                st.rerun()
            else:
                st.error(msg)
    with col_b:
        if status not in ("cancelled", "applied") and st.button(
            "Cancel plan", key="plan_cancel"
        ):
            update_plan_status(plan["id"], "cancelled")
            st.rerun()
    with col_c:
        if draft_ids := [i.get("patch_draft_id") for i in items if i.get("patch_draft_id")]:
            st.caption(f"Draft IDs: {', '.join(str(d) for d in draft_ids)}")


def _load_open_patch_draft(ws) -> Optional[dict]:
    did = st.session_state.pop("open_patch_draft_id", None)
    if did:
        return db.get_patch_draft(did)
    active = st.session_state.get("active_patch_draft_id")
    if active:
        return db.get_patch_draft(active)
    return None


def page_patch_review():
    from ui.patches.patch_shell import render_patch_review_header

    from services.patch_engine import generate_patch_proposal
    from services.patch_drafts import (
        dry_run_and_save_draft,
        proposal_from_draft,
        refresh_draft_preview,
        submit_draft_for_approval,
    )
    from services.patch_nav import load_patch_context_for_history
    from services.patch_ui import (
        inject_patch_diff_css,
        parse_stats_json,
        render_patch_diff,
        render_patch_stats,
        render_patch_status,
        render_patch_timeline,
    )

    ws = get_active_workspace()
    if not ws:
        st.warning("Select a workspace.")
        return

    folder = ws.get("folder_path", "")
    drafts = db.list_patch_drafts(workspace_id=ws["id"], limit=20)
    render_patch_review_header(len(drafts))
    inject_patch_diff_css()
    opened = _load_open_patch_draft(ws)
    if opened:
        st.session_state.active_patch_draft_id = opened["id"]
        if st.session_state.get("_patch_handoff_msg"):
            st.info(st.session_state.pop("_patch_handoff_msg"))

    # --- Recent drafts ---
    st.subheader("Recent patch drafts")
    drafts = db.list_patch_drafts(workspace_id=ws["id"], limit=20)
    if not drafts:
        st.caption("No drafts yet — generate a dry-run below.")
    for d in drafts[:8]:
        c1, c2, c3 = st.columns([3, 1, 1])
        with c1:
            render_patch_status(d.get("status", "draft"))
            st.caption(f"#{d['id']} · `{d['target_file']}` · {d.get('updated_at', '')[:19]}")
        with c2:
            if st.button("Open", key=f"open_draft_{d['id']}"):
                st.session_state.active_patch_draft_id = d["id"]
                st.rerun()
        with c3:
            if d.get("status") == "draft" and st.button("Delete", key=f"del_draft_{d['id']}"):
                db.delete_patch_draft(d["id"])
                if st.session_state.get("active_patch_draft_id") == d["id"]:
                    st.session_state.pop("active_patch_draft_id", None)
                st.rerun()

    active_id = st.session_state.get("active_patch_draft_id")
    active_draft = db.get_patch_draft(active_id) if active_id else None

    ph_focus = st.session_state.pop("active_patch_history_id", None)
    if ph_focus and not active_draft:
        ctx = load_patch_context_for_history(ph_focus)
        ph = ctx.get("patch_history")
        if ph:
            st.subheader(f"Patch history #{ph_focus}: {ph.get('target_file')}")
            if ctx.get("draft"):
                if st.button("Open linked draft"):
                    st.session_state.active_patch_draft_id = ctx["draft"]["id"]
                    st.rerun()
            else:
                st.caption("No patch draft on file — history-only view.")
            if ph.get("diff_preview"):
                with st.expander("Stored diff"):
                    st.code(ph["diff_preview"][:8000], language="diff")

    # --- New dry-run ---
    with st.expander("New dry-run patch", expanded=not active_draft):
        selectable = file_tools.list_selectable_files(folder) if folder else []
        target = st.selectbox(
            "Target file",
            [""] + selectable,
            format_func=lambda x: x or "(pick file)",
            key="patch_new_target",
        )
        request = st.text_area("What should change?", height=80, key="patch_new_request")
        if st.button("Generate dry-run (no approval yet)") and target and request:
            ctx = agent.build_agent_context(ws, db.get_user_profile())
            prop = generate_patch_proposal(request, target, ws, ctx)
            if prop.get("validation_errors"):
                st.error("; ".join(prop["validation_errors"]))
            elif not prop.get("validation_ok"):
                st.error("Validation failed")
            else:
                ok, msg, did = dry_run_and_save_draft(prop, ws["id"], folder)
                if ok:
                    st.session_state.active_patch_draft_id = did
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    # --- Active draft editor ---
    if active_draft:
        st.subheader(f"Review: {active_draft['target_file']}")

        approval_row = None
        ph_row = None
        if active_draft.get("approval_id"):
            approval_row = db.get_approval(active_draft["approval_id"])
        if active_draft.get("patch_history_id"):
            ph_row = db.get_patch_history(active_draft["patch_history_id"])

        render_patch_timeline(
            active_draft.get("status", "draft"),
            draft=active_draft,
            approval=approval_row,
            patch_history=ph_row,
        )
        render_patch_status(active_draft.get("status", "draft"))
        st.markdown(risk_badge(active_draft.get("risk_level", "Medium")), unsafe_allow_html=True)
        st.write(active_draft.get("reason") or "")

        if active_draft.get("approval_id"):
            if st.button("Open approval card", key=f"goto_ap_{active_draft['id']}"):
                st.session_state.focus_approval_id = active_draft["approval_id"]
                st.session_state.page = "Approval Center"
                st.rerun()

        stats = parse_stats_json(active_draft.get("diff_stats_json"))
        raw_ops = active_draft.get("operations_json") or "[]"
        try:
            ops = json.loads(raw_ops) if isinstance(raw_ops, str) else raw_ops
        except json.JSONDecodeError:
            ops = []
        if not isinstance(ops, list):
            ops = []
        render_patch_stats(stats, len(ops))

        render_patch_diff(
            active_draft.get("old_content_preview") or "",
            active_draft.get("new_content_preview") or "",
            active_draft["target_file"],
            active_draft.get("diff_text") or "",
            stats=stats,
            ui_key=f"draft_diff_{active_draft['id']}",
        )

        if active_draft.get("status") == "draft":
            edited = st.text_area(
                "Edit operations JSON",
                value=json.dumps(ops, indent=2),
                height=160,
                key=f"draft_ops_{active_draft['id']}",
            )
            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("Refresh preview"):
                    try:
                        prop = proposal_from_draft(active_draft)
                        prop["operations"] = json.loads(edited)
                        ok, msg = refresh_draft_preview(active_draft["id"], prop)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()
                    except json.JSONDecodeError:
                        st.error("Invalid JSON")
            with c2:
                if st.button("Submit for approval"):
                    prop = proposal_from_draft(active_draft)
                    if edited:
                        try:
                            prop["operations"] = json.loads(edited)
                            refresh_draft_preview(active_draft["id"], prop)
                        except json.JSONDecodeError:
                            st.error("Fix JSON before submit")
                            st.stop()
                    ok, msg, aid = submit_draft_for_approval(active_draft["id"])
                    if ok:
                        st.success(msg)
                        st.info("Approve in Approval Center — file is not changed until then.")
                        st.rerun()
                    else:
                        st.error(msg)
            with c3:
                if st.button("Discard draft"):
                    db.delete_patch_draft(active_draft["id"])
                    st.session_state.pop("active_patch_draft_id", None)
                    st.rerun()
        elif active_draft.get("status") == "submitted":
            st.info(f"Submitted — approval #{active_draft.get('approval_id')}.")
            if st.button("Open approval card", key=f"goto_ap_sub_{active_draft['id']}"):
                st.session_state.focus_approval_id = active_draft["approval_id"]
                st.session_state.page = "Approval Center"
                st.rerun()
        elif active_draft.get("status") in ("approved", "applied", "rolled_back"):
            st.caption(f"Patch history #{active_draft.get('patch_history_id')}")
            if active_draft.get("patch_history_id") and st.button(
                "Open in Rollback Manager", key=f"goto_rb_{active_draft['id']}"
            ):
                st.session_state.page = "Rollback Manager"
                st.rerun()

    st.subheader("Submitted / pending (patch history)")
    for ph in db.list_patch_history(workspace_id=ws["id"], status="pending"):
        with st.container(border=True):
            st.markdown(f"**{ph['target_file']}** · history #{ph['id']}")
            render_patch_status("submitted")
            if ph.get("diff_preview"):
                with st.expander("Diff", expanded=False):
                    st.code(ph["diff_preview"][:6000], language="diff")
            if ph.get("approval_id"):
                if st.button("Open approval card", key=f"ph_ap_{ph['id']}"):
                    st.session_state.focus_approval_id = ph["approval_id"]
                    st.session_state.page = "Approval Center"
                    st.rerun()


def page_rollback_manager():
    st.header("Rollback Manager")
    st.caption("Restore files from snapshots taken before patches.")

    from services.patch_nav import load_patch_context_for_history
    from services.patch_ui import inject_patch_diff_css, render_patch_timeline

    inject_patch_diff_css()
    ws = get_active_workspace()
    snapshots = db.list_rollback_snapshots(ws["id"] if ws else None, limit=40)

    if not snapshots:
        st.info("No snapshots yet. Snapshots are created before each patch apply.")
        return

    for snap in snapshots:
        with st.container(border=True):
            st.markdown(f"**{Path(snap['file_path']).name}**")
            st.markdown(f"`{snap['file_path']}`")
            ph_id = snap.get("patch_history_id")
            ph = draft = approval = None
            if ph_id:
                ctx = load_patch_context_for_history(ph_id)
                ph = ctx.get("patch_history")
                draft = ctx.get("draft")
                approval = ctx.get("approval")
                st.caption(
                    f"Snapshot #{snap['id']} · {snap.get('label')} · "
                    f"{snap.get('created_at', '')[:19]} · patch #{ph_id}"
                )
                if draft:
                    render_patch_timeline(
                        draft.get("status", "applied"),
                        draft=draft,
                        approval=approval,
                        patch_history=ph,
                    )
            else:
                st.caption(
                    f"#{snap['id']} · {snap.get('label')} · {snap.get('created_at', '')[:19]}"
                )

            nav_cols = st.columns(2)
            with nav_cols[0]:
                if ph_id and st.button("Open patch details", key=f"pd_{snap['id']}"):
                    if draft:
                        st.session_state.open_patch_draft_id = draft["id"]
                    else:
                        st.session_state.active_patch_history_id = ph_id
                    st.session_state.page = "Patch Review"
                    st.rerun()
            with nav_cols[1]:
                if draft and draft.get("approval_id"):
                    st.caption(f"Approval #{draft['approval_id']}")

            snap_path = Path(snap.get("snapshot_path", ""))
            if snap_path.exists():
                with st.expander("Preview snapshot (read-only)", expanded=False):
                    preview = snap_path.read_text(encoding="utf-8", errors="replace")
                    st.code(preview[:8000], language="python")

            if st.button("Request rollback approval", key=f"rb_{snap['id']}"):
                aid = approvals.request_approval(
                    action_type="rollback_file",
                    title=f"Rollback: {Path(snap['file_path']).name}",
                    reason=f"Restore file from snapshot #{snap['id']} ({snap.get('label')})",
                    risk_level="Medium",
                    target=snap["file_path"],
                    exact_payload={"snapshot_id": snap["id"]},
                    workspace_id=ws["id"] if ws else None,
                )
                st.success(f"Rollback approval #{aid} — approve in Approval Center.")

    st.subheader("File versions")
    versions = db.list_file_versions(ws["id"] if ws else None, limit=20)
    if versions:
        st.dataframe(
            [
                {
                    "id": v["id"],
                    "file": Path(v["file_path"]).name,
                    "label": v.get("version_label"),
                    "hash": v.get("content_hash"),
                    "at": v.get("created_at"),
                }
                for v in versions
            ],
            use_container_width=True,
        )


def page_coding_mission_control():
    from ui.mission_control.cockpit import (
        render_coding_cockpit_header,
        render_conversational_coding_prompt,
    )

    from services.coding_orchestrator import (
        create_and_route_task,
        refresh_task_route,
        request_open_cursor_approval,
        request_open_terminal_approval,
        request_patch_plan_from_task,
    )
    from services.coding_tools import detect_coding_tools, list_coding_tools
    from services.repo_profiler import get_or_profile_workspace, profile_repo

    ws = get_active_workspace()
    if not ws:
        st.warning("Select a workspace with a folder path.")
        return

    handoff = st.session_state.pop("_coding_handoff_msg", None)
    if handoff:
        st.info(handoff)

    open_tid = st.session_state.pop("open_coding_task_id", None)
    focus_tid = st.session_state.pop("focus_coding_task_id", None)
    if open_tid or focus_tid:
        st.session_state.active_coding_task_id = open_tid or focus_tid

    folder = ws.get("folder_path", "")
    if not folder:
        st.error("Set a folder path on this workspace (Workspaces page).")
        return

    # --- Repo profile ---
    st.subheader("Repo profile")
    c1, c2 = st.columns([1, 3])
    with c1:
        if st.button("Refresh stack detection"):
            profile_repo(folder, workspace_id=ws["id"])
            st.rerun()
    profile = get_or_profile_workspace(ws)
    if profile.get("error"):
        st.error(profile["error"])
        profile = {"repo_path": folder, "detected_stack": "unknown"}

    if st.button("Detect / refresh tools", key="cmc_detect_tools"):
        detect_coding_tools()
        st.rerun()
    tools = list_coding_tools()
    term_q = len([t for t in db.list_terminal_commands() if t.get("status") == "queued"])
    render_coding_cockpit_header(
        ws, profile, tools, db.count_pending_approvals(), term_q,
    )

    st.divider()
    with st.expander("New mission (conversational)", expanded=not st.session_state.get("active_coding_task_id")):
        conv = render_conversational_coding_prompt()
        if conv:
            title, user_request, task_type = conv
            pref_tool = st.session_state.get("cmc_conv_tool", "Auto")
            from services.task_router import route_coding_task
            routed = route_coding_task(
                user_request, ws, task_type=task_type,
                preferred_tool=pref_tool, title=title,
            )
            if not routed.get("error"):
                st.session_state.cmc_routed_preview = routed
                st.session_state.cmc_title = title
                st.session_state.cmc_request = user_request
                st.session_state.cmc_task_type = task_type
                st.session_state.cmc_tool_pref = pref_tool
                st.rerun()

    task_title = st.session_state.get("cmc_title", "")
    user_request = st.session_state.get("cmc_request", "")
    pref_tool = st.session_state.get("cmc_tool_pref", "Auto")
    task_type = st.session_state.get("cmc_task_type", "Feature")

    routed_preview = st.session_state.get("cmc_routed_preview")
    if st.button("Route & preview prompt", key="cmc_route"):
        if not user_request.strip():
            st.error("Enter a request.")
        else:
            from services.task_router import route_coding_task
            routed = route_coding_task(
                user_request, ws, task_type=task_type,
                preferred_tool=pref_tool, title=task_title,
            )
            if routed.get("error"):
                st.error(routed["error"])
            else:
                st.session_state.cmc_routed_preview = routed
                st.rerun()

    routed_preview = st.session_state.get("cmc_routed_preview")
    active_task_id = st.session_state.get("active_coding_task_id")

    if routed_preview:
        with st.container(border=True):
            st.markdown("### Recommended tool")
            st.markdown(
                f"**{routed_preview.get('recommended_tool_name')}** "
                f"(`{routed_preview.get('recommended_tool')}`)"
            )
            st.write(routed_preview.get("reason", ""))
            if routed_preview.get("launch_command"):
                st.caption(f"Launch command: `{routed_preview['launch_command']}`")

        with st.container(border=True):
            st.markdown("### Generated prompt")
            prompt_text = routed_preview.get("generated_prompt", "")
            st.text_area("Prompt", value=prompt_text, height=280, key="cmc_prompt_display")
            copy_button("prompt", prompt_text, "cmc_dl_prompt")

        repo_path = (routed_preview.get("repo_profile") or {}).get("repo_path", folder)

        b1, b2, b3, b4, b5 = st.columns(5)
        with b1:
            if st.button("Save task", key="cmc_save"):
                res = create_and_route_task(
                    ws, task_title or user_request[:80], user_request,
                    task_type, pref_tool,
                )
                if res.get("ok"):
                    st.session_state.active_coding_task_id = res["task_id"]
                    st.session_state.pop("cmc_routed_preview", None)
                    st.success(res["message"])
                    st.rerun()
                else:
                    st.error(res.get("message"))
        with b2:
            if st.button("Approve: Open Cursor", key="cmc_ap_cursor"):
                tid = active_task_id
                aid = request_open_cursor_approval(
                    ws, repo_path,
                    reason="Open repo in Cursor after approval.",
                    task_id=tid,
                )
                st.success(f"Approval #{aid} — open Approval Center.")
        with b3:
            if st.button("Approve: Open Terminal", key="cmc_ap_term"):
                aid = request_open_terminal_approval(ws, repo_path, task_id=active_task_id)
                st.success(f"Approval #{aid} — open Approval Center.")
        with b4:
            if st.button("Approve: Patch plan", key="cmc_ap_plan"):
                aid = request_patch_plan_from_task(ws, user_request, task_id=active_task_id)
                st.success(f"Approval #{aid} — creates plan when approved.")
        with b5:
            from services.coding_orchestrator import request_queue_claude_command
            if st.button("Queue Claude cmd", key="cmc_queue_claude"):
                ok, msg, _ = request_queue_claude_command(
                    ws, repo_path, task_id=active_task_id,
                )
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)
        if st.button("Clear preview", key="cmc_clear"):
            st.session_state.pop("cmc_routed_preview", None)
            st.rerun()

    # --- Active task detail ---
    if active_task_id:
        task = db.get_coding_task(active_task_id)
        if task:
            st.divider()
            render_coding_task_detail(task, ws, profile, ws["id"])

    # --- History ---
    st.divider()
    st.subheader("Task history")
    tasks = db.list_coding_tasks(workspace_id=ws["id"], limit=30)
    if not tasks:
        st.caption("No coding tasks logged yet.")
    for t in tasks:
        with st.container(border=True):
            st.markdown(f"**#{t['id']}** {t.get('title', '')}")
            st.caption(
                f"{t.get('task_type')} · {t.get('selected_tool')} · "
                f"{t.get('status')} · {t.get('updated_at', '')[:19]}"
            )
            st.write((t.get("user_request") or "")[:200])
            if st.button("Open", key=f"cmc_open_task_{t['id']}"):
                st.session_state.active_coding_task_id = t["id"]
                if t.get("generated_prompt"):
                    st.session_state.cmc_routed_preview = {
                        "recommended_tool": t.get("selected_tool"),
                        "recommended_tool_name": t.get("selected_tool", "").replace("_", " ").title(),
                        "reason": "Loaded from saved task",
                        "generated_prompt": t.get("generated_prompt"),
                        "launch_command": t.get("launch_command"),
                        "repo_profile": profile,
                    }
                st.rerun()


def page_audit_log():
    st.header("Audit Log")
    logs = db.list_action_logs(limit=500)
    if logs:
        st.dataframe(
            [
                {
                    "id": L["id"],
                    "time": L["created_at"],
                    "type": L["action_type"],
                    "success": bool(L["success"]),
                    "message": (L["message"] or "")[:120],
                    "workspace_id": L.get("workspace_id"),
                }
                for L in logs
            ],
            use_container_width=True,
        )
    else:
        st.info("No actions logged yet.")


PAGE_FUNCS = {
    "Dashboard": page_dashboard,
    "Onboarding": page_onboarding,
    "Workspaces": page_workspaces,
    "Agent Chat": page_agent_chat,
    "Suggestions": page_suggestions,
    "Approval Center": page_approval_center,
    "File Workspace": page_file_workspace,
    "Terminal Queue": page_terminal_queue,
    "Claude Code Prompts": page_claude_prompts,
    "Social Drafts": page_social_drafts,
    "Email Drafts": page_email_drafts,
    "Telegram Drafts": page_telegram_drafts,
    "Settings": page_settings,
    "Audit Log": page_audit_log,
    "Patch Review": page_patch_review,
    "Patch Plans": page_patch_plans,
    "Coding Mission Control": page_coding_mission_control,
    "Rollback Manager": page_rollback_manager,
}


def main():
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🖥️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    init_session()
    if st.session_state.get("page") not in PAGES:
        st.session_state.page = "Dashboard"
    page_name = st.session_state.page
    from ui.shell.layout import render_app_shell

    render_app_shell(
        page_name,
        lambda: PAGE_FUNCS[page_name](),
        get_active_workspace,
    )


if __name__ == "__main__":
    main()
