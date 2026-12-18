
import streamlit as st

from pathlib import Path
import base64
from html import escape
from datetime import datetime, timezone, timedelta
from load_data import initialize_database
from app_model.db import connect_database
from app_model.schema import create_user_table
from app_model.session import init_session, log_in, log_out, show_sidebar,  validate_session
from app_model.users import get_user, login_user, register_user, record_login

st.set_page_config(
    page_title="CoviScope",
    page_icon="🌐",
    layout="wide"
)

# ==============================
# DATABASE INITIALISATION
# ==============================

@st.cache_resource
def setup_database():
    return initialize_database()


try:
    setup_database()

except Exception:
    st.error(
        "Unable to initialise the CoviScope database. "
        "Please contact the application administrator."
    )
    st.stop()

init_session()

def load_login_css():
    """Load the custom login page design."""
    css_path = Path(__file__).parent / "Assets" / "login.css"

    with open(css_path, encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )

def load_home_css():
    """Load the custom home page design."""
    css_path = Path(__file__).parent / "Assets" / "home.css"

    with open(css_path, encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )


conn = connect_database()
create_user_table(conn)

if st.session_state["logged_in"]:
    validate_session()

if not st.session_state["logged_in"]:
    load_login_css()
else:
    load_home_css()

# -----------------------------
# Application header
# -----------------------------

if st.session_state["logged_in"]:

    today = datetime.now(
        timezone(timedelta(hours=4))
    ).strftime("%d %b %Y")

    st.markdown(
        f"""
        <div class="overview-header">
            <div>
                <div class="overview-label">
                    YOUR WORKSPACE
                </div>
                <div class="overview-title">
                    Overview
                </div>
            </div>
            <div class="overview-date">
                📅 {today}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

else:

    st.markdown(
        """
        <div class="brand-name">CoviScope.</div>
        <div class="brand-subtitle">
            Global COVID-19 Analytics & Intelligence
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

# -----------------------------
# Logged-in home page
# -----------------------------

if st.session_state["logged_in"]:
    show_sidebar()

    safe_username = escape(st.session_state["username"])

    globe_path = Path(__file__).parent / "Assets" / "globe.svg"

    globe_encoded = base64.b64encode(
        globe_path.read_bytes()
    ).decode("utf-8")

    # Personalised welcome banner
    st.html(
        f"""
        <div class="welcome-banner">

            <div class="welcome-content">

                <div class="welcome-label">
                    GLOBAL COVID-19 ANALYTICS
                </div>

                <div class="welcome-title">
                    Welcome back, {safe_username}! 👋
                </div>

                <div class="welcome-description">
                    Explore global COVID-19 statistics,
                    discover meaningful insights and interact
                    with your data through artificial intelligence.
                </div>

                <div class="welcome-status">
                    ✓ Successfully authenticated
                </div>

            </div>

            <div class="welcome-illustration">
                <img
                    src="data:image/svg+xml;base64,{globe_encoded}"
                    alt="Global health illustration"
                >
            </div>

        </div>
        """
    )

        # -----------------------------
    # Global Health Snapshot
    # -----------------------------

    total_records, total_cases, total_deaths = conn.execute(
        """
        SELECT
            COUNT(*),
            COALESCE(SUM(cases), 0),
            COALESCE(SUM(deaths), 0)
        FROM records
        """
    ).fetchone()

    def format_stat(value):
        """Format large statistics for display."""
        if abs(value) >= 1_000_000_000:
            return f"{value / 1_000_000_000:.2f}B"

        if abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.2f}M"

        if abs(value) >= 1_000:
            return f"{value / 1_000:.2f}K"

        return f"{value:,}"

    st.subheader("Global Health Snapshot")

    st.html(
        f"""
        <div class="snapshot-grid">

            <div class="snapshot-card">
                <div class="snapshot-icon">🌍</div>
                <div class="snapshot-label">
                    Country records
                </div>
                <div class="snapshot-value">
                    {total_records:,}
                </div>
                <div class="snapshot-description">
                    Records in your dataset
                </div>
            </div>

            <div class="snapshot-card">
                <div class="snapshot-icon">📈</div>
                <div class="snapshot-label">
                    Reported cases
                </div>
                <div class="snapshot-value">
                    {format_stat(total_cases)}
                </div>
                <div class="snapshot-description">
                    {total_cases:,} recorded cases
                </div>
            </div>

            <div class="snapshot-card">
                <div class="snapshot-icon">❤️</div>
                <div class="snapshot-label">
                    Reported deaths
                </div>
                <div class="snapshot-value">
                    {format_stat(total_deaths)}
                </div>
                <div class="snapshot-description">
                    {total_deaths:,} recorded deaths
                </div>
            </div>

        </div>
        """
    )

    st.caption("Statistics calculated from the stored dataset.")

    # -----------------------------
    # Workspace navigation
    # -----------------------------

    st.subheader("Explore your workspace")

    st.caption(
        "Access your tools and discover meaningful insights."
    )

    workspace_icons = {
        "database": """
            <ellipse cx="12" cy="5" rx="8" ry="3"/>
            <path d="M4 5v14a8 3 0 0 0 16 0V5"/>
            <path d="M4 12a8 3 0 0 0 16 0"/>
        """,

        "bar_chart": """
            <path d="M3 3v18h18"/>
            <path d="M8 16v-3"/>
            <path d="M13 16V8"/>
            <path d="M18 16V4"/>
        """,

        "settings": """
            <circle cx="12" cy="12" r="3"/>
            <path d="M12 2v4M12 18v4
                     M2 12h4M18 12h4
                     M5 5l3 3M16 16l3 3
                     M5 19l3-3M16 8l3-3"/>
            <circle cx="12" cy="12" r="7"/>
        """,

        "auto_awesome": """
            <path d="M12 2l2.5 7.5L22 12
                     l-7.5 2.5L12 22
                     l-2.5-7.5L2 12
                     l7.5-2.5Z"/>
            <path d="M20 2v4M18 4h4"/>
        """
    }

    icon_colors = {
        "data": "#C084FC",
        "dashboard": "#A5B4FC",
        "manage": "#F0ABFC",
        "ai": "#D8B4FE"
    }

    def encode_workspace_icon(icon, color):
        svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
             viewBox="0 0 24 24"
             fill="none"
             stroke="{color}"
             stroke-width="1.7"
             stroke-linecap="round"
             stroke-linejoin="round">
            {workspace_icons[icon]}
        </svg>
        """

        return base64.b64encode(
            svg.encode("utf-8")
        ).decode("utf-8")

    workspace_items = [
        {
            "title": "Data Explorer",
            "icon": "database",
            "description": (
                "Browse, search and filter "
                "global COVID-19 records."
            ),
            "page": "pages/1_Data.py",
            "style": "data"
        },
        {
            "title": "Analytics Dashboard",
            "icon": "bar_chart",
            "description": (
                "Visualise global statistics and "
                "compare data across continents."
            ),
            "page": "pages/2_Dashboard.py",
            "style": "dashboard"
        },
        {
            "title": "Data Management",
            "icon": "settings",
            "description": (
                "Add, update and manage records "
                "within your dataset."
            ),
            "page": "pages/3_Manage.py",
            "style": "manage"
        },
        {
            "title": "AI Assistant",
            "icon": "auto_awesome",
            "description": (
                "Discover meaningful insights through "
                "intelligent conversations."
            ),
            "page": "pages/4_Ask_Ai.py",
            "style": "ai"
        }
    ]

    for start in range(0, len(workspace_items), 2):

        columns = st.columns(2)

        for column, item in zip(
            columns,
            workspace_items[start:start + 2]
        ):

            with column:

                icon_encoded = encode_workspace_icon(
                    item["icon"],
                    icon_colors[item["style"]]
                )

                with st.container(
                    border=True,
                    key=f"workspace_{item['style']}"
                ):

                    st.html(
                        f"""
                        <div class="workspace-card-header">
                            <div class="workspace-icon
                                        {item['style']}-icon">
                                <img
                                    src="data:image/svg+xml;base64,{icon_encoded}"
                                    alt=""
                                >
                            </div>

                            <div class="workspace-arrow">
                                ↗
                            </div>
                        </div>

                        <div class="workspace-card-title">
                            {item['title']}
                        </div>

                        <div class="workspace-card-description">
                            {item['description']}
                        </div>
                        """
                    )

                    st.divider()

                    st.page_link(
                        item["page"],
                        label="Open workspace",
                        icon=":material/arrow_forward:",
                        use_container_width=True
                    )

    # -----------------------------
    # Personal account shortcut
    # -----------------------------

    st.subheader("Your account")

    profile_svg = """
    <svg xmlns="http://www.w3.org/2000/svg"
         viewBox="0 0 24 24"
         fill="none"
         stroke="#D8B4FE"
         stroke-width="1.7"
         stroke-linecap="round"
         stroke-linejoin="round">
        <circle cx="12" cy="8" r="4"/>
        <path d="M4 22v-2a8 8 0 0 1 16 0v2"/>
    </svg>
    """

    profile_icon = base64.b64encode(
        profile_svg.encode("utf-8")
    ).decode("utf-8")

    with st.container(
        border=True,
        key="home_account"
    ):

        st.html(
            f"""
            <div class="account-shortcut">

                <div class="account-shortcut-icon">
                    <img
                        src="data:image/svg+xml;base64,{profile_icon}"
                        alt=""
                    >
                </div>

                <div class="account-shortcut-content">

                    <div class="account-shortcut-title">
                        Manage your profile
                    </div>

                    <div class="account-shortcut-description">
                        Personalise your account, update your
                        information and manage your security settings.
                    </div>

                </div>

            </div>
            """
        )

        st.divider()

        st.page_link(
            "pages/5_profile.py",
            label="Account settings",
            icon=":material/settings:",
            use_container_width=True
        )

    # Footer
    st.divider()

    st.html(
        """
        <div class="home-footer">
            CoviScope © 2026 ·
            Global COVID-19 Analytics & Intelligence
        </div>
        """
    )

# -----------------------------
# Login and registration
# -----------------------------

else:

    if "account_deleted_message" in st.session_state:
        st.success(
            st.session_state.pop("account_deleted_message")
        )

    st.markdown(
        '<div class="login-heading">Welcome back</div>',
        unsafe_allow_html=True
   )

    login_tab, register_tab = st.tabs(
        ["🔐 Log in", "✨ Register"]
    )


    with login_tab:

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button(
                "Log in",
                use_container_width=True
            )

        if submitted:
            ok, message = login_user(conn, username, password)

            if ok:
                user = get_user(conn, username.strip())

                if user is None:
                    st.error("User account not found.")

                elif record_login(conn, user[0]):
                    log_in(user[1], user[3], user[0])
                    conn.close()
                    st.rerun()

                else:
                    st.error(
                        "Unable to record login activity. Please try again."
                    )

            else:
                st.error(message)


    with register_tab:

        st.write("Create an account to get started.")

        with st.form("register_form"):
            new_name = st.text_input("Choose a username")
            new_password = st.text_input(
                "Choose a password (8+ characters)",
                type="password"
            )
            confirm = st.text_input(
                "Confirm password",
                type="password"
            )
            registered = st.form_submit_button(
                "Create account",
                use_container_width=True
            )

        if registered:
            if new_password != confirm:
                st.error("The two passwords do not match.")
            else:
                ok, message = register_user(
                    conn,
                    new_name,
                    new_password
                )

                if ok:
                    st.success(message)
                else:
                    st.error(message)

conn.close()
