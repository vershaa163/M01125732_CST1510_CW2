
import streamlit as st
from pathlib import Path
from app_model.db import connect_database
from app_model.users import get_user_profile
import base64
from html import escape


def init_session():
    """Make sure all login session values exist."""

    defaults = {
        "logged_in": False,
        "username": "",
        "role": "",
        "user_id": None
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def log_in(username, role, user_id):
    """Create an authenticated user session."""

    st.session_state["logged_in"] = True
    st.session_state["username"] = username
    st.session_state["role"] = role
    st.session_state["user_id"] = user_id

def log_out():
    """Clear the authenticated user session."""

    st.session_state["logged_in"] = False
    st.session_state["username"] = ""
    st.session_state["role"] = ""
    st.session_state["user_id"] = None
    st.session_state.pop("chat", None)

def load_sidebar_css():
    """Load the custom sidebar stylesheet."""
    css_path = Path(__file__).resolve().parent.parent / "assets" / "sidebar.css"

    with open(css_path, encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )


def show_account_card():
    """Display the personalised sidebar account card."""

    conn = connect_database()

    try:
        profile = get_user_profile(
            conn,
            st.session_state["user_id"]
        )
    finally:
        conn.close()

    if profile is None:
        return

    # Display name
    name = (
        profile["full_name"] or profile["username"]
    ).strip()

    # Generate initials
    words = name.split()

    if len(words) >= 2:
        initials = (words[0][0] + words[-1][0]).upper()
    else:
        initials = name[:2].upper()

    # Display account role
    role = profile["role"] or "user"

    display_role = (
        "Member" if role.lower() == "user"
        else role.capitalize()
    )

    # Profile picture or initials
    if profile["profile_picture"]:
        picture = base64.b64encode(
            profile["profile_picture"]
        ).decode("utf-8")

        avatar = (
            f'<img src="data:image/jpeg;base64,{picture}" '
            f'alt="Profile picture">'
        )
    else:
        avatar = escape(initials)

    # Account card
    st.markdown(
        f"""
        <div class="sidebar-account">
            <div class="sidebar-avatar">
                {avatar}
            </div>
            <div class="sidebar-user-details">
                <div class="sidebar-user-name">
                    {escape(name)}
                </div>
                <div class="sidebar-user-role">
                    {escape(display_role)}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

def show_sidebar():
    """Display the CoviScope sidebar."""

    load_sidebar_css()

    with st.sidebar:

        # Application branding
        st.markdown(
            """
            <div class="sidebar-brand">🌐 CoviScope.</div>
            <div class="sidebar-subtitle">
                Analytics & Intelligence
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        # Workspace navigation
        st.markdown(
            '<div class="sidebar-section">WORKSPACE</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "main.py",
            label="Overview",
            icon=":material/home:"
        )

        st.page_link(
            "pages/1_Data.py",
            label="Data Explorer",
            icon=":material/database:"
        )

        st.page_link(
            "pages/2_Dashboard.py",
            label="Analytics Dashboard",
            icon=":material/bar_chart:"
        )

        st.page_link(
            "pages/3_Manage.py",
            label="Data Management",
            icon=":material/settings:"
        )

        st.page_link(
            "pages/4_Ask_Ai.py",
            label="AI Assistant",
            icon=":material/auto_awesome:"
        )

        st.divider()

        # Account navigation
        st.markdown(
            '<div class="sidebar-section">ACCOUNT</div>',
            unsafe_allow_html=True
        )

        st.page_link(
            "pages/5_profile.py",
            label="My Profile",
            icon=":material/person:"
        )

        st.divider()

        # Personalised account card
        show_account_card()
        st.divider()

        # Sign out
        if st.button(
            "Sign out",
            icon=":material/logout:",
            use_container_width=True
        ):
            log_out()
            st.switch_page("main.py")

        st.markdown(
            '<div class="sidebar-footer">'
            'CoviScope © 2026'
            '</div>',
            unsafe_allow_html=True
        )


def validate_session():
    """Verify that the authenticated account still exists."""

    init_session()

    if (
        not st.session_state["logged_in"]
        or st.session_state["user_id"] is None
    ):
        log_out()
        return False

    conn = connect_database()

    try:
        profile = get_user_profile(
            conn,
            st.session_state["user_id"]
        )
    finally:
        conn.close()

    if profile is None:
        log_out()
        return False

    st.session_state["username"] = profile["username"]
    st.session_state["role"] = profile["role"]

    return True


def require_login():
    """Protect pages from unauthorised access."""

    if not validate_session():
        st.warning("Please log in first.")
        st.stop()

    show_sidebar()
