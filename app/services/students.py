"""Smart student management: validated CRUD over SQLite plus dashboard aggregates."""
import sqlite3
from collections import Counter

from ..db import get_db
from . import performance

RANGES = {
    "semester": (1, 12),
    "attendance": (0, 100),
    "avg_score": (0, 100),
    "study_hours": (0, 168),
    "on_time_submissions": (0, 100),
}
TEXT_FIELDS = ["name", "email", "program", "skills", "interests", "target_career"]
FIELDS = TEXT_FIELDS + list(RANGES)


def _clean(data, partial=False):
    """Whitelist and validate input. Only FIELDS can ever reach the SQL statements."""
    clean = {}
    for field in FIELDS:
        if field not in data:
            continue
        value = data[field]
        if field in RANGES:
            if value in (None, ""):
                continue
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{field} must be a number")
            low, high = RANGES[field]
            if not low <= value <= high:
                raise ValueError(f"{field} must be between {low} and {high}")
        else:
            value = str(value or "").strip()
        clean[field] = value

    for field in ("name", "email"):
        if (field in clean or not partial) and not clean.get(field):
            raise ValueError(f"{field} is required")
    if clean.get("email") and "@" not in clean["email"]:
        raise ValueError("email is not valid")
    return clean


def _row_to_dict(row):
    return dict(row) if row else None


def list_all():
    rows = get_db().execute("SELECT * FROM students ORDER BY name COLLATE NOCASE").fetchall()
    return [_row_to_dict(r) for r in rows]


def get(student_id):
    row = get_db().execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
    return _row_to_dict(row)


def create(data):
    clean = _clean(data)
    columns = ", ".join(clean)
    placeholders = ", ".join("?" for _ in clean)
    db = get_db()
    try:
        cur = db.execute(
            f"INSERT INTO students ({columns}) VALUES ({placeholders})",
            tuple(clean.values()),
        )
    except sqlite3.IntegrityError:
        raise ValueError("a student with this email already exists")
    db.commit()
    return get(cur.lastrowid)


def update(student_id, data):
    if get(student_id) is None:
        return None
    clean = _clean(data, partial=True)
    if not clean:
        return get(student_id)
    assignments = ", ".join(f"{column} = ?" for column in clean)
    db = get_db()
    try:
        db.execute(
            f"UPDATE students SET {assignments} WHERE id = ?",
            (*clean.values(), student_id),
        )
    except sqlite3.IntegrityError:
        raise ValueError("a student with this email already exists")
    db.commit()
    return get(student_id)


def delete(student_id):
    db = get_db()
    cur = db.execute("DELETE FROM students WHERE id = ?", (student_id,))
    db.commit()
    return cur.rowcount > 0


def dashboard():
    rows = list_all()
    total = len(rows)
    if total == 0:
        return {
            "total_students": 0,
            "avg_attendance": 0,
            "avg_score": 0,
            "high_risk_students": 0,
            "programs": {},
        }

    def average(field):
        return round(sum(r[field] for r in rows) / total, 1)

    high_risk = sum(1 for r in rows if performance.predict(r)["risk_level"] == "high")
    return {
        "total_students": total,
        "avg_attendance": average("attendance"),
        "avg_score": average("avg_score"),
        "high_risk_students": high_risk,
        "programs": dict(Counter(r["program"] or "Unspecified" for r in rows)),
    }
