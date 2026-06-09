"""Side-by-side and unified diff rendering for Streamlit."""
import html
import difflib
from typing import List, Tuple

from config import SIDE_BY_SIDE_ROW_CAP


def _escape(text: str) -> str:
    return html.escape(text).replace("\t", "    ")


def count_diff_rows(old: str, new: str, max_rows: int = SIDE_BY_SIDE_ROW_CAP) -> tuple[int, bool]:
    """Return (row_count, truncated)."""
    rows = _pair_lines(old, new, max_rows=max_rows + 1)
    truncated = len(rows) > max_rows or (rows and rows[-1][0] == "…")
    if truncated and rows and rows[-1][0] == "…":
        return max_rows, True
    return len(rows), False


def _pair_lines(old: str, new: str, max_rows: int = SIDE_BY_SIDE_ROW_CAP) -> List[Tuple[str, str, str]]:
    """
    Build aligned rows: (left_text, right_text, kind).
    kind: same | removed | added | changed
    """
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    rows: List[Tuple[str, str, str]] = []
    sm = difflib.SequenceMatcher(None, old_lines, new_lines)

    def _cap():
        if len(rows) >= max_rows:
            rows.append(("…", "…", "same"))
            return True
        return False

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i1, i2):
                if _cap():
                    return rows
                rows.append((old_lines[k], old_lines[k], "same"))
        elif tag == "delete":
            for k in range(i1, i2):
                if _cap():
                    return rows
                rows.append((old_lines[k], "", "removed"))
        elif tag == "insert":
            for k in range(j1, j2):
                if _cap():
                    return rows
                rows.append(("", new_lines[k], "added"))
        elif tag == "replace":
            left = old_lines[i1:i2]
            right = new_lines[j1:j2]
            n = max(len(left), len(right))
            for k in range(n):
                if _cap():
                    return rows
                l = left[k] if k < len(left) else ""
                r = right[k] if k < len(right) else ""
                kind = "changed" if l != r else "same"
                if not l and r:
                    kind = "added"
                elif l and not r:
                    kind = "removed"
                rows.append((l, r, kind))
    return rows


def side_by_side_html(
    old: str, new: str, filename: str = "file"
) -> tuple[str, bool]:
    """Cursor-style side-by-side diff. Returns (html, truncated)."""
    rows = _pair_lines(old, new)
    truncated = bool(rows) and rows[-1][0] == "…"
    left_cells = []
    right_cells = []
    for left, right, kind in rows:
        if kind == "same":
            cls_l = cls_r = "diff-same"
        elif kind == "removed":
            cls_l, cls_r = "diff-removed", "diff-empty"
        elif kind == "added":
            cls_l, cls_r = "diff-empty", "diff-added"
        else:
            cls_l = "diff-removed" if left else "diff-empty"
            cls_r = "diff-added" if right else "diff-empty"
        left_cells.append(f'<div class="diff-line {cls_l}"><pre>{_escape(left) or " "}</pre></div>')
        right_cells.append(f'<div class="diff-line {cls_r}"><pre>{_escape(right) or " "}</pre></div>')

    html_out = f"""
    <div class="patch-diff-header">Side-by-side · <code>{_escape(filename)}</code></div>
    <div class="patch-diff-grid">
      <div class="patch-diff-col">
        <div class="patch-diff-col-title">Before</div>
        {''.join(left_cells)}
      </div>
      <div class="patch-diff-col">
        <div class="patch-diff-col-title">After</div>
        {''.join(right_cells)}
      </div>
    </div>
    """
    return html_out, truncated


def patch_timeline_css() -> str:
    return """
    .patch-timeline { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0; align-items: center; }
    .patch-tl-step {
      padding: 6px 12px; border-radius: 6px; font-size: 0.85rem;
      border: 1px solid #334155; color: #64748b;
    }
    .patch-tl-step.active {
      border-color: #60a5fa; background: #1e3a5f; color: #e2e8f0; font-weight: 600;
    }
    .patch-tl-step.done { color: #94a3b8; border-color: #475569; }
    .patch-tl-arrow { color: #475569; }
    .approval-focus {
      border: 2px solid #60a5fa !important;
      box-shadow: 0 0 12px rgba(96, 165, 250, 0.35);
    }
    """


def diff_viewer_css() -> str:
    return """
    <style>
    .patch-diff-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, monospace;
      font-size: 12px;
      max-height: 480px;
      overflow: auto;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 8px;
      background: #0f172a;
    }
    .patch-diff-col-title {
      font-weight: 600;
      color: #94a3b8;
      margin-bottom: 6px;
      position: sticky;
      top: 0;
      background: #0f172a;
      padding: 4px 0;
    }
    .patch-diff-line pre {
      margin: 0;
      padding: 2px 6px;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .diff-same pre { color: #cbd5e1; }
    .diff-removed pre { background: rgba(239, 68, 68, 0.25); color: #fecaca; }
    .diff-added pre { background: rgba(34, 197, 94, 0.25); color: #bbf7d0; }
    .diff-empty pre { background: #1e293b; min-height: 1.2em; }
    .diff-changed pre { background: rgba(234, 179, 8, 0.15); }
    .patch-diff-header { color: #94a3b8; margin-bottom: 8px; font-size: 0.9rem; }
    .patch-status-draft { color: #94a3b8; font-weight: 600; }
    .patch-status-submitted { color: #60a5fa; font-weight: 600; }
    .patch-status-approved { color: #a78bfa; font-weight: 600; }
    .patch-status-applied { color: #4ade80; font-weight: 600; }
    .patch-status-rolled_back { color: #f97316; font-weight: 600; }
    """ + patch_timeline_css() + """
    </style>
    """


def status_badge_html(status: str) -> str:
    label = status.replace("_", " ").title()
    cls = f"patch-status-{status}"
    return f'<span class="{cls}">● {label}</span>'
