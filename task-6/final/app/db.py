"""SQLite helpers. One connection per request, stored on flask.g."""
import sqlite3
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS expenses (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    title     TEXT    NOT NULL,
    amount    REAL    NOT NULL CHECK (amount > 0),
    category  TEXT    NOT NULL,
    date      TEXT    NOT NULL,           -- ISO format YYYY-MM-DD
    created_at TEXT   NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category);
-- Capstone: covering index so the budget query is answered from the index alone
CREATE INDEX IF NOT EXISTS idx_expenses_cat_date_amt ON expenses(category, date, amount);

CREATE TABLE IF NOT EXISTS budgets (
    category      TEXT PRIMARY KEY,
    monthly_limit REAL NOT NULL CHECK (monthly_limit > 0)
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA busy_timeout = 10000")   # wait instead of "database is locked"
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = get_db()
    conn.execute("PRAGMA journal_mode=WAL")           # concurrent readers during writes
    conn.executescript(SCHEMA)
