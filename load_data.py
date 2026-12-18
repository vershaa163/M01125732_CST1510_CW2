from pathlib import Path

from app_model.db import connect_database, DB_PATH
from app_model.records import count_records, load_csv
from app_model.schema import create_user_table

DATA_FOLDER = Path(__file__).parent / "DATA"


def initialize_database(db_path=DB_PATH):
    """Initialise missing database tables without replacing existing data."""

    conn = connect_database(db_path)

    try:
        # Create or migrate the users table
        create_user_table(conn)

        # Check whether the records table already exists
        existing_table = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table' AND name = ?
            """,
            ("records",)
        ).fetchone()

        # Import the CSV only if the records table is missing
        if existing_table is None:

            csv_file = DATA_FOLDER / "raw.csv"

            if not csv_file.exists():
                raise FileNotFoundError(
                    "DATA/raw.csv could not be found."
                )

            load_csv(conn, csv_file)

        return count_records(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    total = initialize_database()
    print(f"Database ready. Total records: {total}")