"""SQLite access helpers. The database file is created automatically on first run."""
import os
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT NOT NULL,
    email               TEXT UNIQUE NOT NULL,
    program             TEXT DEFAULT '',
    semester            INTEGER DEFAULT 1,
    attendance          REAL DEFAULT 0,
    avg_score           REAL DEFAULT 0,
    study_hours         REAL DEFAULT 0,
    on_time_submissions REAL DEFAULT 0,
    skills              TEXT DEFAULT '',
    interests           TEXT DEFAULT '',
    target_career       TEXT DEFAULT '',
    created_at          TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def _connect(path):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    if "db" not in g:
        g.db = _connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app):
    conn = _connect(app.config["DATABASE_PATH"])
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
