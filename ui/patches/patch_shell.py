"""Patch Review — Cursor/GitHub-style diff chrome."""
from __future__ import annotations

import streamlit as st

from ui.components.base import section_title
from ui.theme import PATCH_STATUS_STYLES, patch_status_badge


def inject_patch_viewer_css() -> None:
    st.markdown(
        """
        <style>
        .mla-diff-frame {
            background: rgba(10, 12, 20, 0.9);
            border: 1px solid var(--mla-border);
            border-radius: var(--mla-radius-lg);
            overflow: hidden;
            margin: 0.75rem 0;
        }
        .mla-diff-header {
            padding: 0.6rem 1rem;
            background: var(--mla-surface-2);
            border-bottom: 1px solid var(--mla-border);
            font-size: 0.82rem;
            font-weight: 600;
        }
        .mla-file-tree {
            font-family: ui-monospace, monospace;
            font-size: 0.78rem;
            color: #94a3b8;
            padding: 0.5rem 1rem;
            border-right: 1px solid var(--mla-border);
            min-width: 140px;
        }
        .mla-patch-state-row {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            margin: 0.5rem 0 1rem;
        }
        .mla-patch-pill {
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 600;
            border: 1px solid var(--mla-border);
            background: var(--mla-surface);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    # Also call legacy patch diff css if present
    try:
        from services.patch_ui import inject_patch_diff_css
        inject_patch_diff_css()
    except Exception:
        pass


def render_patch_review_header(draft_count: int = 0) -> None:
    inject_patch_viewer_css()
    st.markdown(
        section_title("Patch Review", "Cursor-style dry-run → diff → approve → apply"),
        unsafe_allow_html=True,
    )
    pills = "".join(
        f'<span class="mla-patch-pill" style="border-color:{s["color"]};color:{s["color"]};">'
        f'{s["icon"]} {s["label"]}</span>'
        for s in PATCH_STATUS_STYLES.values()
    )
    st.markdown(f'<div class="mla-patch-state-row">{pills}</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="mla-diff-frame"><div class="mla-diff-header">'
        f'📁 {draft_count} draft(s) in queue · split view below</div></div>',
        unsafe_allow_html=True,
    )


def render_file_tree_placeholder(files: list[str]) -> None:
    if not files:
        return
    tree = "<br>".join(f"📄 {f}" for f in files[:12])
    st.markdown(
        f'<div class="mla-glass-sm"><div class="mla-file-tree">{tree}</div></div>',
        unsafe_allow_html=True,
    )
