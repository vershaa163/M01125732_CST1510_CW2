
import pandas as pd
import sqlite3

TABLE = "records"


class DuplicateCountryError(ValueError):
    """Raised when a country already exists."""
    pass


def ensure_unique_countries(conn):
    """Enforce unique country names in the database."""
    conn.execute(
        f"""
        CREATE UNIQUE INDEX IF NOT EXISTS unique_country
        ON {TABLE} (LOWER(TRIM(country)))
        """
    )
    conn.commit()


def country_exists(conn, country, exclude_row_id=None):
    """Check whether a country already exists."""

    sql = f"""
        SELECT 1 FROM {TABLE}
        WHERE LOWER(TRIM(country)) = LOWER(TRIM(?))
    """

    params = [country]

    if exclude_row_id is not None:
        sql += " AND rowid != ?"
        params.append(exclude_row_id)

    cur = conn.execute(sql, params)

    return cur.fetchone() is not None


def load_csv(conn, csv_path):
    """Copy a CSV file into the records table."""

    df = pd.read_csv(csv_path)

    # Check for duplicate countries before replacing the table
    countries = df["country"].str.strip().str.lower()

    if countries.duplicated().any():
        raise DuplicateCountryError(
            "The CSV contains duplicate countries."
        )

    df.to_sql(
        TABLE,
        conn,
        if_exists="replace",
        index=False
    )

    # Recreate the unique index after replacing the table
    ensure_unique_countries(conn)

    return len(df)


def get_columns(conn):
    """The column names of the records table."""

    cur = conn.cursor()
    cur.execute(f"SELECT * FROM {TABLE} LIMIT 0")

    return [column[0] for column in cur.description]


def get_all_records(conn):
    """Every row, with a row_id column at the front."""

    return pd.read_sql(
        f"SELECT rowid AS row_id, * FROM {TABLE}",
        conn
    )


def count_records(conn):
    """Return the total number of records."""

    cur = conn.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {TABLE}")

    return cur.fetchone()[0]


def _check_column(conn, column):
    """Validate column names before using them in SQL."""

    if column not in get_columns(conn):
        raise ValueError(f"Unknown column: {column}")


def search_records(conn, column, text):
    """Rows where a column contains some text."""

    _check_column(conn, column)

    sql = f"""
        SELECT rowid AS row_id, *
        FROM {TABLE}
        WHERE {column} LIKE ?
    """

    return pd.read_sql(
        sql,
        conn,
        params=(f"%{text}%",)
    )


def add_record(conn, values):
    """Insert a unique country and return its row ID."""

    values = values.copy()

    for column in values:
        _check_column(conn, column)

    country = str(values.get("country", "")).strip()

    if not country:
        raise ValueError("Country cannot be empty.")

    values["country"] = country

    ensure_unique_countries(conn)

    if country_exists(conn, country):
        raise DuplicateCountryError(
            f"{country} already exists. "
            "Please use Edit Record instead."
        )

    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)

    try:
        cur = conn.cursor()

        cur.execute(
            f"INSERT INTO {TABLE} ({names}) VALUES ({marks})",
            tuple(values.values())
        )

        conn.commit()

        return cur.lastrowid

    except sqlite3.IntegrityError as error:
        conn.rollback()

        if "unique_country" in str(error):
            raise DuplicateCountryError(
                f"{country} already exists."
            ) from error

        raise

    except Exception:
        conn.rollback()
        raise


def update_record(conn, row_id, column, value):
    """Update one row and return the number of updated rows."""

    _check_column(conn, column)

    if column == "country":

        value = str(value).strip()

        if not value:
            raise ValueError("Country cannot be empty.")

        ensure_unique_countries(conn)

        if country_exists(
            conn,
            value,
            exclude_row_id=row_id
        ):
            raise DuplicateCountryError(
                f"{value} already exists. "
                "Each country must be unique."
            )

    try:
        cur = conn.cursor()

        cur.execute(
            f"UPDATE {TABLE} SET {column} = ? WHERE rowid = ?",
            (value, row_id)
        )

        conn.commit()

        return cur.rowcount

    except sqlite3.IntegrityError as error:
        conn.rollback()

        if "unique_country" in str(error):
            raise DuplicateCountryError(
                f"{value} already exists."
            ) from error

        raise

    except Exception:
        conn.rollback()
        raise


def delete_record(conn, row_id):
    """Delete one row and return the number of deleted rows."""

    try:
        cur = conn.cursor()

        cur.execute(
            f"DELETE FROM {TABLE} WHERE rowid = ?",
            (row_id,)
        )

        conn.commit()

        return cur.rowcount

    except Exception:
        conn.rollback()
        raise
