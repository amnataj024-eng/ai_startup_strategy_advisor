"""SQLite persistence for saved startup projects."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from . import config
from .models import AdvisorState

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    industry TEXT,
    mode TEXT,
    overall_score REAL,
    recommendation TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    state_json TEXT NOT NULL
);
"""


@contextmanager
def _connect(db_path=None):
    path = Path(db_path or config.DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path=None) -> None:
    with _connect(db_path):
        pass


def save_project(state: AdvisorState, db_path=None, project_id=None) -> int:
    """Insert a new project, or update when project_id is given and exists. Returns the id."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inv = state.investor
    values = (state.startup.name, state.idea.industry if state.idea else "", state.mode,
              inv.overall_score if inv else None, inv.recommendation if inv else "",
              now, state.model_dump_json())
    with _connect(db_path) as conn:
        if project_id is not None:
            cur = conn.execute(
                "UPDATE projects SET name=?, industry=?, mode=?, overall_score=?, recommendation=?, updated_at=?, state_json=? WHERE id=?",
                values + (project_id,))
            if cur.rowcount:
                return int(project_id)
        cur = conn.execute(
            "INSERT INTO projects (name, industry, mode, overall_score, recommendation, created_at, updated_at, state_json) "
            "VALUES (?,?,?,?,?,?,?,?)", values[:6] + (now,) + values[6:])
        return int(cur.lastrowid)


def list_projects(db_path=None) -> list[dict]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT id, name, industry, mode, overall_score, recommendation, created_at, updated_at "
                            "FROM projects ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def load_project(project_id: int, db_path=None):
    with _connect(db_path) as conn:
        row = conn.execute("SELECT state_json FROM projects WHERE id=?", (project_id,)).fetchone()
    return AdvisorState.model_validate_json(row["state_json"]) if row else None


def delete_project(project_id: int, db_path=None) -> bool:
    with _connect(db_path) as conn:
        return conn.execute("DELETE FROM projects WHERE id=?", (project_id,)).rowcount > 0
