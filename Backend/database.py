"""Local SQLite database. Do not commit the generated database file."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "ewaste.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    with get_db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        )""")
