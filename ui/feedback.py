"""Persistent Streamlit feedback messages across reruns."""
from __future__ import annotations

import streamlit as st


def _push(kind: str, message: str) -> None:
    if not message:
        return
    key = "_mla_flash_messages"
    if key not in st.session_state:
        st.session_state[key] = []
    st.session_state[key].append((kind, message))


def success(message: str) -> None:
    _push("success", message)


def error(message: str) -> None:
    _push("error", message)


def info(message: str) -> None:
    _push("info", message)


def warning(message: str) -> None:
    _push("warning", message)


def render_flash_messages() -> None:
    key = "_mla_flash_messages"
    messages = st.session_state.pop(key, [])
    for kind, msg in messages:
        if kind == "success":
            st.success(msg)
        elif kind == "error":
            st.error(msg)
        elif kind == "warning":
            st.warning(msg)
        else:
            st.info(msg)
