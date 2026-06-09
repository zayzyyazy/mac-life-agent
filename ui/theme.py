"""Design system: dark-first glass UI, workspace themes, global Streamlit overrides."""
from __future__ import annotations

from config import APP_TITLE, WORKSPACE_MODES

# Per-mode accent themes (CSS variables)
WORKSPACE_THEMES = {
    "Building": {
        "accent": "#8b5cf6",
        "accent2": "#3b82f6",
        "glow": "rgba(139, 92, 246, 0.45)",
        "gradient": "linear-gradient(135deg, #8b5cf6 0%, #3b82f6 55%, #06b6d4 100%)",
    },
    "Research": {
        "accent": "#14b8a6",
        "accent2": "#2dd4bf",
        "glow": "rgba(20, 184, 166, 0.4)",
        "gradient": "linear-gradient(135deg, #0f766e 0%, #14b8a6 50%, #5eead4 100%)",
    },
    "Uni": {
        "accent": "#f59e0b",
        "accent2": "#fbbf24",
        "glow": "rgba(245, 158, 11, 0.4)",
        "gradient": "linear-gradient(135deg, #d97706 0%, #f59e0b 50%, #fde68a 100%)",
    },
    "Social": {
        "accent": "#f472b6",
        "accent2": "#fb923c",
        "glow": "rgba(244, 114, 182, 0.45)",
        "gradient": "linear-gradient(135deg, #ec4899 0%, #f472b6 45%, #fb923c 100%)",
    },
    "Work": {
        "accent": "#10b981",
        "accent2": "#22d3ee",
        "glow": "rgba(16, 185, 129, 0.4)",
        "gradient": "linear-gradient(135deg, #059669 0%, #10b981 45%, #22d3ee 100%)",
    },
    "Communications": {
        "accent": "#6366f1",
        "accent2": "#a78bfa",
        "glow": "rgba(99, 102, 241, 0.4)",
        "gradient": "linear-gradient(135deg, #4f46e5 0%, #6366f1 50%, #c4b5fd 100%)",
    },
    "Personal": {
        "accent": "#94a3b8",
        "accent2": "#cbd5e1",
        "glow": "rgba(148, 163, 184, 0.35)",
        "gradient": "linear-gradient(135deg, #475569 0%, #94a3b8 100%)",
    },
}

DEFAULT_THEME = WORKSPACE_THEMES["Building"]

PATCH_STATUS_STYLES = {
    "draft": {"color": "#94a3b8", "icon": "◆", "label": "Draft"},
    "submitted": {"color": "#60a5fa", "icon": "◎", "label": "Submitted"},
    "approved": {"color": "#a78bfa", "icon": "✓", "label": "Approved"},
    "applied": {"color": "#34d399", "icon": "●", "label": "Applied"},
    "rolled_back": {"color": "#f87171", "icon": "↩", "label": "Rolled Back"},
}


def get_workspace_theme(mode: str) -> dict:
    return WORKSPACE_THEMES.get(mode, DEFAULT_THEME)


def inject_design_system(workspace_mode: str = "Building") -> None:
    """Inject global CSS — call once per run at app start."""
    import streamlit as st

    t = get_workspace_theme(workspace_mode)
    st.markdown(
        f"""
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
        :root {{
            --mla-bg: #07080f;
            --mla-surface: rgba(18, 20, 32, 0.72);
            --mla-surface-2: rgba(28, 32, 48, 0.65);
            --mla-border: rgba(255, 255, 255, 0.08);
            --mla-text: #f1f5f9;
            --mla-muted: #94a3b8;
            --mla-accent: {t['accent']};
            --mla-accent-2: {t['accent2']};
            --mla-glow: {t['glow']};
            --mla-gradient: {t['gradient']};
            --mla-radius: 14px;
            --mla-radius-lg: 20px;
            --mla-font: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }}

        .stApp {{
            background: var(--mla-bg) !important;
            background-image:
                radial-gradient(ellipse 80% 50% at 20% -10%, var(--mla-glow), transparent 50%),
                radial-gradient(ellipse 60% 40% at 90% 10%, rgba(59, 130, 246, 0.12), transparent 45%),
                radial-gradient(ellipse 50% 30% at 50% 100%, rgba(139, 92, 246, 0.08), transparent 50%) !important;
            font-family: var(--mla-font) !important;
            color: var(--mla-text);
        }}

        header[data-testid="stHeader"] {{ background: transparent !important; }}
        #MainMenu, footer, .stDeployButton {{ visibility: hidden; }}
        section[data-testid="stSidebar"] {{
            display: none !important;
        }}
        .block-container {{
            padding-top: 0.5rem !important;
            max-width: 100% !important;
        }}

        h1, h2, h3, h4, p, label, span {{
            font-family: var(--mla-font) !important;
        }}

        .stButton > button {{
            border-radius: 10px !important;
            border: 1px solid var(--mla-border) !important;
            background: var(--mla-surface-2) !important;
            color: var(--mla-text) !important;
            transition: all 0.2s ease !important;
            font-weight: 500 !important;
        }}
        .stButton > button:hover {{
            border-color: var(--mla-accent) !important;
            box-shadow: 0 0 20px var(--mla-glow) !important;
            transform: translateY(-1px);
        }}
        .stTextInput > div > div > input,
        .stTextArea > div > div > textarea,
        .stSelectbox > div > div {{
            background: var(--mla-surface) !important;
            border: 1px solid var(--mla-border) !important;
            border-radius: 12px !important;
            color: var(--mla-text) !important;
        }}
        div[data-testid="stExpander"] {{
            background: var(--mla-surface) !important;
            border: 1px solid var(--mla-border) !important;
            border-radius: var(--mla-radius) !important;
        }}
        .stChatMessage {{
            background: var(--mla-surface) !important;
            border: 1px solid var(--mla-border) !important;
            border-radius: var(--mla-radius-lg) !important;
        }}

        .mla-glass {{
            background: var(--mla-surface);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid var(--mla-border);
            border-radius: var(--mla-radius-lg);
            padding: 1rem 1.15rem;
            box-shadow: 0 8px 32px rgba(0,0,0,0.35);
        }}
        .mla-glass-sm {{
            background: var(--mla-surface);
            backdrop-filter: blur(12px);
            border: 1px solid var(--mla-border);
            border-radius: var(--mla-radius);
            padding: 0.75rem 1rem;
        }}
        .mla-gradient-text {{
            background: var(--mla-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-weight: 700;
        }}
        .mla-pulse {{
            animation: mla-pulse 2s ease-in-out infinite;
        }}
        @keyframes mla-pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
        }}
        @keyframes mla-shimmer {{
            0% {{ background-position: -200% 0; }}
            100% {{ background-position: 200% 0; }}
        }}
        .mla-skeleton {{
            background: linear-gradient(90deg, var(--mla-surface) 25%, var(--mla-surface-2) 50%, var(--mla-surface) 75%);
            background-size: 200% 100%;
            animation: mla-shimmer 1.5s infinite;
            border-radius: 8px;
            height: 12px;
        }}
        .mla-mode-badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            background: var(--mla-gradient);
            color: #fff;
            box-shadow: 0 0 16px var(--mla-glow);
        }}
        .mla-ai-dot {{
            width: 8px; height: 8px; border-radius: 50%;
            background: var(--mla-accent);
            box-shadow: 0 0 12px var(--mla-accent);
            animation: mla-pulse 1.2s infinite;
        }}
        .risk-low {{ color: #22c55e; font-weight: 600; }}
        .risk-medium {{ color: #eab308; font-weight: 600; }}
        .risk-high {{ color: #ef4444; font-weight: 600; }}
        .main-header {{ font-size: 1.5rem; font-weight: 700; }}
        .tagline {{ color: var(--mla-muted); font-size: 0.9rem; }}
        .mode-badge {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            background: var(--mla-surface-2);
            border: 1px solid var(--mla-border);
            font-size: 0.8rem;
        }}
        .approval-focus-marker {{
            color: var(--mla-accent);
            font-weight: 600;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def patch_status_badge(status: str) -> str:
    s = PATCH_STATUS_STYLES.get(status, PATCH_STATUS_STYLES["draft"])
    return (
        f'<span style="color:{s["color"]};font-weight:600;">'
        f'{s["icon"]} {s["label"]}</span>'
    )
