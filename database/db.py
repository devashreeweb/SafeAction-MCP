"""SQLite persistence and atomic state transitions."""
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("SAFEACTION_DB_PATH", PROJECT_ROOT / "data" / "safeaction.db"))


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    with _connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS requests (
            id TEXT PRIMARY KEY,
            tool_name TEXT NOT NULL,
            arguments_json TEXT NOT NULL,
            risk TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            result_json TEXT,
            error TEXT
        );
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            request_id TEXT NOT NULL,
            event TEXT NOT NULL,
            details_json TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(request_id) REFERENCES requests(id)
        );
        CREATE INDEX IF NOT EXISTS idx_requests_status ON requests(status);
        CREATE INDEX IF NOT EXISTS idx_audit_request ON audit_log(request_id);
        """)


def _audit(conn, request_id, event, details=None):
    conn.execute(
        "INSERT INTO audit_log(request_id,event,details_json,created_at) VALUES(?,?,?,?)",
        (request_id, event, json.dumps(details or {}), _now()),
    )


def create_request(tool_name, arguments, risk):
    init_db()
    request_id = str(uuid.uuid4())
    now = _now()
    with _connect() as conn:
        conn.execute(
            """INSERT INTO requests
            (id,tool_name,arguments_json,risk,status,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?)""",
            (request_id, tool_name, json.dumps(arguments), risk, "pending", now, now),
        )
        _audit(conn, request_id, "REQUESTED", {"tool_name": tool_name, "risk": risk})
    return request_id


def _decode(row):
    if row is None:
        return None
    item = dict(row)
    item["arguments"] = json.loads(item.pop("arguments_json"))
    item["result"] = json.loads(item.pop("result_json")) if item.get("result_json") else None
    item.pop("result_json", None)
    return item


def get_request(request_id):
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
    return _decode(row)


def list_requests(limit=50):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM requests ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_decode(row) for row in rows]


def list_audit_events(limit=100):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def claim_for_execution(request_id):
    """Atomically move pending -> executing; only one approver can win."""
    init_db()
    with _connect() as conn:
        cursor = conn.execute(
            """UPDATE requests SET status='executing', updated_at=?
            WHERE id=? AND status='pending'""",
            (_now(), request_id),
        )
        if cursor.rowcount != 1:
            return None
        row = conn.execute("SELECT * FROM requests WHERE id=?", (request_id,)).fetchone()
        _audit(conn, request_id, "APPROVED", {"decision": "approve"})
        _audit(conn, request_id, "EXECUTION_STARTED")
        return _decode(row)


def finish_execution(request_id, status, result=None, error=None):
    if status not in {"executed", "failed"}:
        raise ValueError("Invalid terminal execution status")
    init_db()
    with _connect() as conn:
        conn.execute(
            """UPDATE requests SET status=?, updated_at=?, result_json=?, error=?
            WHERE id=? AND status='executing'""",
            (status, _now(), json.dumps(result) if result is not None else None, error, request_id),
        )
        _audit(conn, request_id, status.upper(), {"result": result, "error": error})


def reject_request(request_id):
    init_db()
    with _connect() as conn:
        cursor = conn.execute(
            """UPDATE requests SET status='rejected', updated_at=?
            WHERE id=? AND status='pending'""",
            (_now(), request_id),
        )
        if cursor.rowcount == 1:
            _audit(conn, request_id, "REJECTED", {"decision": "reject"})
            return True
    return False
