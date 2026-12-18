import os
import sqlite3
import threading
import time

from . import config

DB_PATH = os.environ.get("DB_PATH", os.path.join(config.DATA_DIR, "bot.db"))
_lock = threading.RLock()
_conn = None


def _connect():
    global _conn
    if _conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "chat_id INTEGER NOT NULL,"
            "role TEXT NOT NULL,"
            "content TEXT NOT NULL,"
            "ts INTEGER NOT NULL)"
        )
        _conn.execute(
            "CREATE TABLE IF NOT EXISTS usage ("
            "chat_id INTEGER NOT NULL,"
            "day TEXT NOT NULL,"
            "count INTEGER NOT NULL DEFAULT 0,"
            "PRIMARY KEY (chat_id, day))"
        )
        _conn.execute("CREATE INDEX IF NOT EXISTS idx_msg_chat ON messages(chat_id, id)")
        _conn.commit()
    return _conn


def today():
    return time.strftime("%Y-%m-%d")


def add_message(chat_id, role, content):
    with _lock:
        c = _connect()
        c.execute(
            "INSERT INTO messages(chat_id, role, content, ts) VALUES(?,?,?,?)",
            (int(chat_id), role, str(content)[:8000], int(time.time())),
        )
        c.commit()


def history(chat_id, limit=12):
    with _lock:
        c = _connect()
        rows = c.execute(
            "SELECT role, content FROM messages WHERE chat_id=? ORDER BY id DESC LIMIT ?",
            (int(chat_id), int(limit)),
        ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def clear_history(chat_id):
    with _lock:
        c = _connect()
        c.execute("DELETE FROM messages WHERE chat_id=?", (int(chat_id),))
        c.commit()


def bump_usage(chat_id):
    with _lock:
        c = _connect()
        c.execute(
            "INSERT INTO usage(chat_id, day, count) VALUES(?,?,1) "
            "ON CONFLICT(chat_id, day) DO UPDATE SET count = count + 1",
            (int(chat_id), today()),
        )
        c.commit()
        row = c.execute(
            "SELECT count FROM usage WHERE chat_id=? AND day=?", (int(chat_id), today())
        ).fetchone()
    return int(row["count"]) if row else 1


def usage_today(chat_id):
    with _lock:
        c = _connect()
        row = c.execute(
            "SELECT count FROM usage WHERE chat_id=? AND day=?", (int(chat_id), today())
        ).fetchone()
    return int(row["count"]) if row else 0


def stats():
    with _lock:
        c = _connect()
        users = c.execute("SELECT COUNT(DISTINCT chat_id) AS n FROM usage").fetchone()["n"]
        msgs = c.execute("SELECT COUNT(*) AS n FROM messages WHERE role='user'").fetchone()["n"]
        today_msgs = c.execute(
            "SELECT COALESCE(SUM(count),0) AS n FROM usage WHERE day=?", (today(),)
        ).fetchone()["n"]
    return {"users": int(users or 0), "messages": int(msgs or 0), "today": int(today_msgs or 0)}
