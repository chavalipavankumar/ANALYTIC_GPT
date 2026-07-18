# backend/database.py
import sqlite3
import os
from datetime import datetime, timezone

# Store the DB file next to this script
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chat_history.db")


def get_conn():
    """Get a SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables on startup if they don't exist."""
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                question  TEXT NOT NULL,
                answer    TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)
        conn.commit()
    print("Database initialised.")


def save_message(question: str, answer: str):
    """Persist a Q&A pair to the database."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO chat_history (question, answer, timestamp) VALUES (?, ?, ?)",
            (question, answer, ts),
        )
        conn.commit()


def get_history(limit: int = 20) -> list[dict]:
    """Return the most recent `limit` Q&A pairs, newest first."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, question, answer, timestamp FROM chat_history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def clear_history():
    """Delete all chat history rows."""
    with get_conn() as conn:
        conn.execute("DELETE FROM chat_history")
        conn.commit()
