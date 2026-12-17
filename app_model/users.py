import sqlite3
import re
import bcrypt
from datetime import datetime, timezone
from io import BytesIO
from PIL import Image, ImageOps


# ---- passwords (Week 9) -----------------------------------------------------

def generate_hash(password):
    """Turn a password into a bcrypt hash (returned as text)."""
    byte_password = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(byte_password, salt)
    return hashed.decode("utf-8")


def is_valid_hash(password, hashed):
    """True if the password matches the stored hash."""

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed.encode("utf-8")
        )

    except ValueError:
        return False

def is_strong_password(password):
    """Check that the password meets security requirements."""
    return (
        len(password) >= 8
        and len(password.encode("utf-8")) <= 72
        and any(char.isupper() for char in password)
        and any(char.islower() for char in password)
        and any(char.isdigit() for char in password)
    )

# ---- SQL: create, read, update, delete -------------------------------------


def add_user(
    conn,
    username,
    password_hash,
    role="user",
    created_at=None
):
    """Insert a new user into the database."""

    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO users (
            username,
            password_hash,
            role,
            created_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (username, password_hash, role, created_at)
    )

    conn.commit()



def get_user(conn, username):
    """SELECT one user: (id, username, password_hash, role), or None."""
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, username, password_hash, role
        FROM users
        WHERE username = ?
        """,
        (username,)
    )
    return cur.fetchone()

def get_password_hash(conn, username):
    """Get a user's password hash, or None if user does not exist."""
    cur = conn.cursor()
    cur.execute(
        "SELECT password_hash FROM users WHERE username = ?",
        (username,)
    )
    row = cur.fetchone()
    return row[0] if row else None

def get_all_users(conn):
    """SELECT every user."""
    cur = conn.cursor()
    cur.execute(
    "SELECT id, username, password_hash, role FROM users"
)
    return cur.fetchall()


def update_role(conn, username, new_role):
    """UPDATE one user's role."""
    cur = conn.cursor()
    cur.execute("UPDATE users SET role = ? WHERE username = ?", (new_role, username))
    conn.commit()


def delete_user(conn, username):
    """DELETE one user. (Without the WHERE it would delete everybody!)"""
    cur = conn.cursor()
    cur.execute("DELETE FROM users WHERE username = ?", (username,))
    conn.commit()


# ---- register and log in (Week 9, now using the database) --------------------


def register_user(conn, username, password):
    """Register a new user and record their registration date."""

    username = username.strip()

    if username == "":
        return False, "Username cannot be empty."

    if len(username) > 50:
        return False, "Username cannot exceed 50 characters."

    if not is_strong_password(password):
        return False, (
            "Password must contain at least 8 characters, "
            "an uppercase letter, a lowercase letter "
            "and a number, and must not exceed 72 bytes."
        )

    created_at = datetime.now(timezone.utc).isoformat()

    try:
        add_user(
            conn,
            username,
            generate_hash(password),
            created_at=created_at
        )

    except sqlite3.IntegrityError:
        return False, "That username is already taken."

    return True, "Registration successful. You can log in now."



def login_user(conn, username, password):
    """Check a username and password. Returns (True or False, a message)."""
    username = username.strip()
    password_hash = get_password_hash(conn, username)

    if password_hash is not None and is_valid_hash(password, password_hash):
        return True, f"Welcome back, {username}!"

    return False, "Wrong username or password."


def migrate_users_file(conn, path):
    """Copy the users from the Week 9 users.txt into the database. Returns how many were added."""
    if not path.exists():
        return 0
    added = 0
    with open(path, "r") as file:
        for line in file:
            name, password_hash = line.strip().split(",", 1)
            if get_user(conn, name) is None:
                add_user(conn, name, password_hash)
                added += 1
    return added


# ---- Profile management -----------------------------------------------------

def get_user_profile(conn, user_id):
    """Retrieve account information without exposing the password hash."""

    cur = conn.cursor()

    cur.execute(
        """
        SELECT id, username, role, full_name, email,
               created_at, last_login, login_count,
               profile_picture
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    )

    row = cur.fetchone()

    if row is None:
        return None

    return {
        "id": row[0],
        "username": row[1],
        "role": row[2],
        "full_name": row[3],
        "email": row[4],
        "created_at": row[5],
        "last_login": row[6],
        "login_count": row[7],
        "profile_picture": row[8]
    }


def update_user_profile(conn, user_id, full_name, email):
    """Update a user's personal information."""

    full_name = full_name.strip()
    email = email.strip()

    if len(full_name) > 100:
        return False, "Full name cannot exceed 100 characters."

    if len(email) > 254:
        return False, "Email address is too long."

    if email and not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        return False, "Please enter a valid email address."

    try:
        cur = conn.execute(
            """
            UPDATE users
            SET full_name = ?, email = ?
            WHERE id = ?
            """,
            (full_name, email, user_id)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "User account not found."

        conn.commit()

        return True, "Profile updated successfully."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to update your profile."



def change_username(conn, user_id, new_username):
    """Change a user's username while preventing duplicates."""

    new_username = new_username.strip()

    if not new_username:
        return False, "Username cannot be empty."

    if len(new_username) > 50:
        return False, "Username cannot exceed 50 characters."

    try:
        existing_user = conn.execute(
            """
            SELECT id FROM users
            WHERE username = ? AND id != ?
            """,
            (new_username, user_id)
        ).fetchone()

        if existing_user is not None:
            return False, "That username is already taken."

        cur = conn.execute(
            """
            UPDATE users
            SET username = ?
            WHERE id = ?
            """,
            (new_username, user_id)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "User account not found."

        conn.commit()

        return True, "Username changed successfully."

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "That username is already taken."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to change your username."


def change_password(
    conn,
    user_id,
    current_password,
    new_password,
    confirm_password
):
    """Verify and securely update a user's password."""

    try:
        row = conn.execute(
            """
            SELECT password_hash
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if row is None:
            return False, "User account not found."

        if not is_valid_hash(current_password, row[0]):
            return False, "Current password is incorrect."

        if new_password != confirm_password:
            return False, "New passwords do not match."

        if not is_strong_password(new_password):
            return False, (
                "Password must contain at least 8 characters, "
                "an uppercase letter, a lowercase letter "
                "and a number, and must not exceed 72 bytes."
            )

        if is_valid_hash(new_password, row[0]):
            return False, (
                "New password must be different "
                "from your current password."
            )

        new_hash = generate_hash(new_password)

        cur = conn.execute(
            """
            UPDATE users
            SET password_hash = ?
            WHERE id = ? AND password_hash = ?
            """,
            (new_hash, user_id, row[0])
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "Account changed. Please try again."

        conn.commit()

        return True, "Password changed successfully."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to change your password."



def update_profile_picture(conn, user_id, image_bytes):
    """Validate, resize and save a user's profile picture."""

    if not image_bytes:
        return False, "Please select an image."

    if len(image_bytes) > 2 * 1024 * 1024:
        return False, "Image size cannot exceed 2 MB."

    try:
        with Image.open(BytesIO(image_bytes)) as image:

            if image.format not in ("JPEG", "PNG"):
                return False, "Only JPG and PNG images are supported."

            if image.width * image.height > 20_000_000:
                return False, "Image dimensions are too large."

            image = ImageOps.exif_transpose(image)

            image = image.convert("RGB")

            image.thumbnail((400, 400))

            output = BytesIO()

            image.save(
                output,
                format="JPEG",
                quality=85
            )

            picture = output.getvalue()

    except Exception:
        return False, "The selected file is not a valid image."

    try:
        cur = conn.execute(
            """
            UPDATE users
            SET profile_picture = ?
            WHERE id = ?
            """,
            (picture, user_id)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "User account not found."

        conn.commit()

        return True, "Profile picture updated successfully."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to save your profile picture."



def remove_profile_picture(conn, user_id):
    """Remove a user's profile picture."""

    try:
        cur = conn.execute(
            """
            UPDATE users
            SET profile_picture = NULL
            WHERE id = ?
            """,
            (user_id,)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "User account not found."

        conn.commit()

        return True, "Profile picture removed successfully."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to remove your profile picture."



def delete_user_account(
    conn,
    user_id,
    current_password,
    confirmation,
    confirmed
):
    """Permanently delete an account after security verification."""

    if confirmation != "DELETE" or not confirmed:
        return False, "Please confirm account deletion."

    try:
        row = conn.execute(
            """
            SELECT password_hash
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if row is None:
            return False, "User account not found."

        if not is_valid_hash(current_password, row[0]):
            return False, "Current password is incorrect."

        cur = conn.execute(
            """
            DELETE FROM users
            WHERE id = ? AND password_hash = ?
            """,
            (user_id, row[0])
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False, "Account changed. Please try again."

        conn.commit()

        return True, "Your account has been deleted successfully."

    except sqlite3.Error:
        conn.rollback()
        return False, "Unable to delete your account."



def record_login(conn, user_id):
    """Record a successful login and increase the login counter."""

    login_time = datetime.now(timezone.utc).isoformat()

    try:
        cur = conn.execute(
            """
            UPDATE users
            SET last_login = ?,
                login_count = login_count + 1
            WHERE id = ?
            """,
            (login_time, user_id)
        )

        if cur.rowcount == 0:
            conn.rollback()
            return False

        conn.commit()

        return True

    except sqlite3.Error:
        conn.rollback()
        return False
