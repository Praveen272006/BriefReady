"""Project baseline and version history with SQLite (local) or PostgreSQL (deployment)."""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

_DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "briefready.db"
DB_PATH = Path(os.getenv("DATABASE_PATH", str(_DEFAULT_DB)))


def _postgres_url():
    return os.getenv("DATABASE_URL", "").strip()


@contextmanager
def _connect():
    """Open the configured database and always close the connection."""
    url = _postgres_url()
    if url:
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as exc:
            raise RuntimeError("PostgreSQL support requires psycopg[binary].") from exc
        with psycopg.connect(url, row_factory=dict_row) as conn:
            yield conn
    else:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()


def _execute(conn, query, params=()):
    if _postgres_url():
        query = query.replace("?", "%s")
    return conn.execute(query, params)


def init_db():
    with _connect() as conn:
        if _postgres_url():
            _execute(conn, """CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, original_request TEXT NOT NULL,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                approval_status TEXT NOT NULL DEFAULT 'draft', current_version INTEGER NOT NULL DEFAULT 1
            )""")
            _execute(conn, """CREATE TABLE IF NOT EXISTS project_versions (
                id BIGSERIAL PRIMARY KEY, project_id TEXT NOT NULL,
                version_number INTEGER NOT NULL, brief TEXT NOT NULL, snapshot_json TEXT NOT NULL,
                change_note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
                UNIQUE(project_id, version_number)
            )""")
        else:
            _execute(conn, """CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, original_request TEXT NOT NULL,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                approval_status TEXT NOT NULL DEFAULT 'draft', current_version INTEGER NOT NULL DEFAULT 1
            )""")
            _execute(conn, """CREATE TABLE IF NOT EXISTS project_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project_id TEXT NOT NULL,
                version_number INTEGER NOT NULL, brief TEXT NOT NULL, snapshot_json TEXT NOT NULL,
                change_note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
                FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
                UNIQUE(project_id, version_number)
            )""")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _snapshot(row):
    data = dict(row)
    data["snapshot"] = json.loads(data.pop("snapshot_json"))
    return data


def create_project(title, original_request, brief, snapshot):
    project_id, now = str(uuid.uuid4()), _now()
    with _connect() as conn:
        _execute(conn, "INSERT INTO projects(id,title,original_request,created_at,updated_at) VALUES(?,?,?,?,?)",
                 (project_id, title, original_request, now, now))
        _execute(conn, "INSERT INTO project_versions(project_id,version_number,brief,snapshot_json,change_note,created_at) VALUES(?,?,?,?,?,?)",
                 (project_id, 1, brief, json.dumps(snapshot), "Initial approved baseline draft", now))
    return get_project(project_id)


def list_projects():
    with _connect() as conn:
        rows = _execute(conn, """SELECT p.*, (SELECT COUNT(*) FROM project_versions v WHERE v.project_id=p.id) AS version_count
            FROM projects p ORDER BY p.updated_at DESC""").fetchall()
    return [dict(r) for r in rows]


def get_project(project_id):
    with _connect() as conn:
        project = _execute(conn, "SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not project:
            return None
        versions = _execute(conn, "SELECT * FROM project_versions WHERE project_id=? ORDER BY version_number DESC", (project_id,)).fetchall()
    return {**dict(project), "versions": [_snapshot(v) for v in versions]}


def save_version(project_id, brief, snapshot, change_note="Updated project scope"):
    now = _now()
    with _connect() as conn:
        project = _execute(conn, "SELECT current_version FROM projects WHERE id=?", (project_id,)).fetchone()
        if not project:
            return None
        number = project["current_version"] + 1
        _execute(conn, "INSERT INTO project_versions(project_id,version_number,brief,snapshot_json,change_note,created_at) VALUES(?,?,?,?,?,?)",
                 (project_id, number, brief, json.dumps(snapshot), change_note[:300], now))
        _execute(conn, "UPDATE projects SET current_version=?, updated_at=? WHERE id=?", (number, now, project_id))
    return get_project(project_id)


def set_approval(project_id, status):
    if status not in {"draft", "pending_approval", "approved"}:
        raise ValueError("Invalid approval status")
    with _connect() as conn:
        cur = _execute(conn, "UPDATE projects SET approval_status=?, updated_at=? WHERE id=?", (status, _now(), project_id))
        if cur.rowcount == 0:
            return None
    return get_project(project_id)
