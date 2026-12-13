from pathlib import Path
import sqlite3

DATABASE_NAME = "minecraft-seeds-db.sqlite"


def get_database_connection():
    connection = sqlite3.connect(DATABASE_NAME, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_database_connection()
    try:
        with Path(__file__).with_name("schema.sql").open(encoding="utf-8") as schema_file:
            connection.executescript(schema_file.read())

        user_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(users)")
        }
        if "joined_at" not in user_columns:
            # Existing accounts predate the join-date field.
            connection.execute("ALTER TABLE users ADD COLUMN joined_at TEXT")
            connection.commit()
    finally:
        connection.close()


def execute_query(sql, params=()):
    connection = get_database_connection()
    try:
        cursor = connection.execute(sql, params)
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def query_database(sql, params=()):
    connection = get_database_connection()
    try:
        return connection.execute(sql, params).fetchall()
    finally:
        connection.close()
