
import streamlit as st

from datetime import datetime, timezone, timedelta
from html import escape
from pathlib import Path
import base64
from app_model.db import connect_database
from app_model.session import require_login, log_out
from app_model.users import (
    get_user_profile,
    update_user_profile,
    change_username,
    update_profile_picture,
    remove_profile_picture,
    change_password,
    delete_user_account
)

st.set_page_config(
    page_title="My Profile | CoviScope",
    page_icon="👤",
    layout="wide"
)

require_login()

def load_profile_css():
    """Load the custom profile page stylesheet."""

    css_path = (
        Path(__file__).resolve().parent.parent
        / "Assets"
        / "profile.css"
    )

    with open(css_path, encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )


load_profile_css()


def get_initials(full_name, username):
    """Generate personalised avatar initials."""

    name = (full_name or "").strip() or username
    words = name.split()

    if len(words) >= 2:
        return (words[0][0] + words[-1][0]).upper()

    return name[:2].upper()


def format_date(value, include_time=False):
    """Convert UTC timestamps to Mauritius local time."""

    if not value:
        return "Not recorded"

    try:
        local_timezone = timezone(timedelta(hours=4))

        date = datetime.fromisoformat(value)
        date = date.astimezone(local_timezone)

        if include_time:
            return date.strftime("%d %b %Y, %I:%M %p")

        return date.strftime("%d %b %Y")

    except (ValueError, TypeError):
        return "Not available"

# Retrieve the authenticated user's profile
user_id = st.session_state["user_id"]

conn = connect_database()

try:
    profile = get_user_profile(conn, user_id)
finally:
    conn.close()

if profile is None:
    st.error("User profile not found.")
    st.stop()

# Page heading
st.title("👤 My Profile")

st.caption(
    "Manage your personal information "
    "and account security."
)

# Personalised profile banner

display_name = escape(
    profile["full_name"] or profile["username"]
)

safe_username = escape(profile["username"])
safe_role = escape(profile["role"].capitalize())

initials = escape(
    get_initials(
        profile["full_name"],
        profile["username"]
    )
)

if profile["profile_picture"]:
    encoded_picture = base64.b64encode(
        profile["profile_picture"]
    ).decode("utf-8")

    avatar_content = (
        f'<img src="data:image/jpeg;base64,'
        f'{encoded_picture}" alt="Profile picture">'
    )
else:
    avatar_content = initials

st.markdown(
    f"""
    <div class="profile-banner">
        <div class="profile-avatar">
            {avatar_content}
        </div>
        <div>
            <div class="profile-label">
                YOUR PERSONAL ACCOUNT
            </div>
            <div class="profile-name">
                {display_name}
            </div>
            <div class="profile-username">
                @{safe_username}
            </div>
            <div class="profile-role">
                {safe_role} account
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.divider()


# -----------------------------
# Profile navigation
# -----------------------------

profile_section = st.segmented_control(
    "Profile navigation",
    options=[
        "Overview",
        "Personal",
        "Security",
        "Account"
    ],
    default="Overview",
    selection_mode="single",
    key="profile_section",
    label_visibility="collapsed"
) or "Overview"

st.divider()


# =============================
# OVERVIEW SECTION
# =============================

if profile_section == "Overview":

    # Account information

    st.subheader("Account information")

    st.write("Username:", profile["username"])
    st.write("Role:", profile["role"].capitalize())
    st.write("Full name:", profile["full_name"] or "Not provided")
    st.write("Email:", profile["email"] or "Not provided")

    st.divider()

    # Account activity

    st.subheader("Account activity")

    col1, col2, col3 = st.columns(3)

    with col1:
        with st.container(border=True):
            st.caption("📅 Member since")
            st.subheader(format_date(profile["created_at"]))

    with col2:
        with st.container(border=True):
            st.caption("🕒 Last login")
            st.subheader(format_date(profile["last_login"]))

            if profile["last_login"]:
                st.caption(
                    format_date(profile["last_login"], True)
                )

    with col3:
        with st.container(border=True):
            st.caption("📊 Recorded logins")
            st.subheader(str(profile["login_count"]))


# =============================
# PERSONAL SECTION
# =============================

elif profile_section == "Personal":

    # Personal information

    st.subheader("Personal information")

    st.caption(
        "Update your personal details "
        "to personalise your account."
    )

    if "profile_message" in st.session_state:
        st.success(st.session_state.pop("profile_message"))

    with st.container(border=True):

        with st.form("personal_information_form"):

            full_name = st.text_input(
                "Full name",
                value=profile["full_name"] or "",
                placeholder="Enter your full name",
                max_chars=100
            )

            email = st.text_input(
                "Email address",
                value=profile["email"] or "",
                placeholder="Enter your email address",
                max_chars=254
            )

            st.caption("Both fields are optional.")

            save_details = st.form_submit_button(
                "💾 Save changes",
                use_container_width=True
            )

        if save_details:

            conn = connect_database()

            try:
                ok, message = update_user_profile(
                    conn,
                    user_id,
                    full_name,
                    email
                )
            finally:
                conn.close()

            if ok:
                st.session_state["profile_message"] = message
                st.rerun()

            else:
                st.error(message)

    # -----------------------------
    # Profile picture management
    # -----------------------------

    st.divider()

    st.subheader("Profile picture")

    st.caption(
        "Upload a photograph to personalise "
        "your CoviScope account."
    )

    if "picture_message" in st.session_state:
        st.success(st.session_state.pop("picture_message"))

    with st.container(border=True):

        if profile["profile_picture"]:
            st.image(
                profile["profile_picture"],
                width=150,
                caption="Current profile picture"
            )
        else:
            st.info(
                "You are currently using your initials avatar."
            )

        with st.form(
            "profile_picture_form",
            clear_on_submit=True
        ):

            uploaded_picture = st.file_uploader(
                "Choose a profile picture",
                type=["jpg", "jpeg", "png"]
            )

            st.caption(
                "Supported formats: JPG, JPEG and PNG. "
                "Maximum file size: 2 MB."
            )

            save_picture = st.form_submit_button(
                "📷 Save profile picture",
                use_container_width=True
            )

        if save_picture:

            if uploaded_picture is None:
                st.warning("Please select an image first.")

            else:
                conn = connect_database()

                try:
                    ok, message = update_profile_picture(
                        conn,
                        user_id,
                        uploaded_picture.getvalue()
                    )
                finally:
                    conn.close()

                if ok:
                    st.session_state["picture_message"] = message
                    st.rerun()

                else:
                    st.error(message)

        if st.button(
            "🗑️ Remove profile picture",
            key="remove_profile_picture_button",
            disabled=not bool(profile["profile_picture"]),
            use_container_width=True
        ):

            conn = connect_database()

            try:
                ok, message = remove_profile_picture(
                    conn,
                    user_id
                )
            finally:
                conn.close()

            if ok:
                st.session_state["picture_message"] = message
                st.rerun()

            else:
                st.error(message)


# =============================
# SECURITY SECTION
# =============================

elif profile_section == "Security":

    # Change password

    st.subheader("Change password")

    st.caption(
        "Keep your CoviScope account secure "
        "by updating your password."
    )

    if "password_message" in st.session_state:
        st.success(st.session_state.pop("password_message"))

    with st.container(border=True):

        with st.form(
            "change_password_form",
            clear_on_submit=True
        ):

            current_password = st.text_input(
                "Current password",
                type="password",
                placeholder="Enter your current password"
            )

            new_password = st.text_input(
                "New password",
                type="password",
                placeholder="Enter your new password"
            )

            confirm_password = st.text_input(
                "Confirm new password",
                type="password",
                placeholder="Re-enter your new password"
            )

            st.markdown(
                "**Password requirements:**\n\n"
                "- At least 8 characters\n"
                "- At least one uppercase letter\n"
                "- At least one lowercase letter\n"
                "- At least one number"
            )

            st.caption(
                "Special characters are not required."
            )

            save_password = st.form_submit_button(
                "🔒 Update password",
                use_container_width=True
            )

        if save_password:

            if not all([
                current_password,
                new_password,
                confirm_password
            ]):
                st.warning(
                    "Please complete all password fields."
                )

            else:
                conn = connect_database()

                try:
                    ok, message = change_password(
                        conn,
                        user_id,
                        current_password,
                        new_password,
                        confirm_password
                    )
                finally:
                    conn.close()

                if ok:
                    st.session_state["password_message"] = message
                    st.rerun()

                else:
                    st.error(message)


# =============================
# ACCOUNT SECTION
# =============================

elif profile_section == "Account":

    # Change username

    st.subheader("Change username")

    st.caption(
        "Choose a new username for your CoviScope account."
    )

    if "username_message" in st.session_state:
        st.success(st.session_state.pop("username_message"))

    with st.container(border=True):

        st.text_input(
            "Current username",
            value=profile["username"],
            disabled=True
        )

        with st.form(
            "change_username_form",
            clear_on_submit=True
        ):

            new_username = st.text_input(
                "New username",
                placeholder="Enter your new username",
                max_chars=50
            )

            st.caption(
                "You will need to use your new username "
                "the next time you log in."
            )

            save_username = st.form_submit_button(
                "Update username",
                use_container_width=True
            )

        if save_username:

            conn = connect_database()

            try:
                ok, message = change_username(
                    conn,
                    user_id,
                    new_username
                )
            finally:
                conn.close()

            if ok:
                st.session_state["username"] = new_username.strip()
                st.session_state["username_message"] = message
                st.rerun()

            else:
                st.error(message)

    # -----------------------------
    # Secure account deletion
    # -----------------------------

    st.divider()

    st.subheader("⚠️ Account deletion")

    with st.container(border=True, key="danger_zone"):

        st.markdown("### Delete account permanently")

        st.warning(
            "Deleting your account will permanently remove "
            "your account and personal information from "
            "the active database. This action cannot be "
            "undone through the application."
        )

        with st.form(
            "delete_account_form",
            clear_on_submit=True
        ):

            deletion_password = st.text_input(
                "Current password",
                type="password",
                placeholder="Enter your current password",
                key="deletion_password"
            )

            confirmation = st.text_input(
                "Type DELETE to confirm",
                placeholder="DELETE"
            )

            confirmed = st.checkbox(
                "I understand that this action cannot be undone."
            )

            delete_account = st.form_submit_button(
                "🗑️ Permanently delete account",
                use_container_width=True
            )

        if delete_account:

            conn = connect_database()

            try:
                ok, message = delete_user_account(
                    conn,
                    user_id,
                    deletion_password,
                    confirmation,
                    confirmed
                )
            finally:
                conn.close()

            if ok:
                log_out()

                st.session_state["account_deleted_message"] = message

                st.switch_page("main.py")

            else:
                st.error(message)
