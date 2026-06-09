"""Streamlit UI helpers for patch review."""
import json
from typing import Optional

import streamlit as st

from config import LARGE_DIFF_LINE_THRESHOLD, PATCH_DRAFT_STATUSES, SIDE_BY_SIDE_ROW_CAP
from services.diff_viewer import (
    count_diff_rows,
    diff_viewer_css,
    side_by_side_html,
    status_badge_html,
)


def inject_patch_diff_css():
    st.markdown(diff_viewer_css(), unsafe_allow_html=True)


def render_patch_status(status: str):
    st.markdown(status_badge_html(status), unsafe_allow_html=True)


def default_diff_mode(old: str, new: str, stats: Optional[dict] = None) -> str:
    """Side-by-side for small diffs; unified for large."""
    line_count = max(len((old or "").splitlines()), len((new or "").splitlines()))
    _, truncated = count_diff_rows(old or "", new or "")
    changed = 0
    if stats:
        changed = stats.get("lines_added", 0) + stats.get("lines_removed", 0)
    if truncated or line_count > LARGE_DIFF_LINE_THRESHOLD or changed > LARGE_DIFF_LINE_THRESHOLD:
        return "Unified"
    return "Side-by-side"


def render_patch_diff_with_toggle(
    old_content: str,
    new_content: str,
    filename: str,
    unified_diff: str = "",
    stats: Optional[dict] = None,
    ui_key: str = "patch_diff",
):
    """Side-by-side vs unified toggle with truncation warning."""
    suggested = default_diff_mode(old_content, new_content, stats)
    if f"{ui_key}_mode" not in st.session_state:
        st.session_state[f"{ui_key}_mode"] = suggested

    mode = st.radio(
        "Diff view",
        ["Side-by-side", "Unified"],
        horizontal=True,
        key=f"{ui_key}_mode",
        index=0 if st.session_state[f"{ui_key}_mode"] == "Side-by-side" else 1,
    )

    if mode == "Side-by-side":
        html, truncated = side_by_side_html(
            old_content or "", new_content or "", filename
        )
        st.markdown(html, unsafe_allow_html=True)
        if truncated:
            st.warning(
                f"Large diff preview truncated (cap: {SIDE_BY_SIDE_ROW_CAP} rows). "
                "Use **Unified** for full context."
            )
    else:
        if unified_diff:
            st.code(unified_diff[:12000], language="diff")
        else:
            st.caption("No unified diff available.")


def render_patch_diff(
    old_content: str,
    new_content: str,
    filename: str,
    unified_diff: str = "",
    stats: Optional[dict] = None,
    ui_key: str = "patch_diff",
):
    """Wrapper using toggle (replaces old side-by-side + expander)."""
    render_patch_diff_with_toggle(
        old_content, new_content, filename, unified_diff, stats, ui_key
    )


def render_patch_stats(stats: dict, operations_count: Optional[int] = None):
    if not stats:
        return
    ops = operations_count if operations_count is not None else stats.get("operations_count", "—")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Added lines", stats.get("lines_added", 0))
    c2.metric("Removed lines", stats.get("lines_removed", 0))
    c3.metric("Unchanged", stats.get("lines_unchanged", 0))
    c4.metric("Operations", ops)


def parse_stats_json(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


def _fmt_time(ts: Optional[str]) -> str:
    if not ts:
        return ""
    return ts[:19].replace("T", " ")


def render_patch_timeline(
    current_status: str,
    draft: Optional[dict] = None,
    approval: Optional[dict] = None,
    patch_history: Optional[dict] = None,
):
    """
    Visual timeline: Draft → Submitted → Approved → Applied → Rolled back.
    """
    status_order = PATCH_DRAFT_STATUSES
    try:
        current_idx = status_order.index(current_status)
    except ValueError:
        current_idx = 0

    timestamps = {
        "draft": _fmt_time((draft or {}).get("created_at")),
        "submitted": "",
        "approved": "",
        "applied": "",
        "rolled_back": "",
    }
    if approval:
        timestamps["submitted"] = _fmt_time(approval.get("created_at"))
        if approval.get("status") in ("approved", "executed") or current_status in (
            "approved", "applied", "rolled_back"
        ):
            timestamps["approved"] = _fmt_time(
                approval.get("executed_at") or approval.get("created_at")
            )
    if draft:
        timestamps["submitted"] = timestamps["submitted"] or _fmt_time(draft.get("updated_at"))
    if patch_history:
        timestamps["applied"] = _fmt_time(patch_history.get("applied_at"))
    if current_status == "rolled_back" and draft:
        timestamps["rolled_back"] = _fmt_time(draft.get("updated_at"))

    parts = []
    for i, step in enumerate(status_order):
        if i > 0:
            parts.append('<span class="patch-tl-arrow">→</span>')
        if i < current_idx:
            cls = "patch-tl-step done"
        elif i == current_idx:
            cls = "patch-tl-step active"
        else:
            cls = "patch-tl-step"
        label = step.replace("_", " ").title()
        ts = timestamps.get(step, "")
        sub = f'<br><small>{ts}</small>' if ts else ""
        parts.append(f'<span class="{cls}">{label}{sub}</span>')

    st.markdown(
        '<div class="patch-timeline">' + "".join(parts) + "</div>",
        unsafe_allow_html=True,
    )
