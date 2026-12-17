def create_user_table(conn):
    """Create the users table if it is not there yet."""
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role          TEXT DEFAULT 'user'
        )
    """)
    conn.commit()
    migrate_user_profile(conn)



def migrate_user_profile(conn):
    """Add profile columns without deleting existing user data."""

    existing_columns = {
        column[1]
        for column in conn.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    }

    new_columns = {
        "full_name": "TEXT DEFAULT ''",
        "email": "TEXT DEFAULT ''",
        "created_at": "TEXT",
        "last_login": "TEXT",
        "login_count": "INTEGER NOT NULL DEFAULT 0",
        "profile_picture": "BLOB"
    }

    try:
        conn.execute("BEGIN")

        for column, definition in new_columns.items():

            if column not in existing_columns:

                conn.execute(
                    f"ALTER TABLE users "
                    f"ADD COLUMN {column} {definition}"
                )

        conn.commit()

    except Exception:
        conn.rollback()
        raise
