"""Three-column AI OS shell."""
from __future__ import annotations

from typing import Callable

import streamlit as st

from ui.shell.command_palette import command_bar_controls, render_command_palette
from ui.shell.dock import render_agent_dock
from ui.shell.header import render_mission_header
from ui.shell.sidebar import render_glass_sidebar
from ui.feedback import render_flash_messages
from ui.theme import inject_design_system


def render_app_shell(
    page_name: str,
    page_content: Callable[[], None],
    get_workspace: Callable,
) -> None:
    workspace = get_workspace()
    mode = (workspace or {}).get("mode", "Building")
    inject_design_system(mode)

    if "ui_theme_mode" not in st.session_state:
        st.session_state.ui_theme_mode = "dark"

    # Layout: left nav | center | right dock
    left, center, right = st.columns([0.22, 0.56, 0.22], gap="small")

    with left:
        render_glass_sidebar(workspace)

    with center:
        render_mission_header(workspace, page_name)
        render_flash_messages()
        command_bar_controls()
        render_command_palette()
        page_content()

    with right:
        render_agent_dock(workspace)
