"""SQLite persistence for the Disaster Rescue Coordination System."""

from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional

from dotenv import load_dotenv

from structures import RescueRequest, RescueTeam


load_dotenv()
_configured_path = os.getenv("RESCUE_DB_PATH")
DB_PATH = Path(_configured_path).expanduser() if _configured_path else Path(__file__).with_name("rescue_data.db")
if not DB_PATH.is_absolute():
    DB_PATH = Path(__file__).resolve().parent / DB_PATH


def get_connection() -> sqlite3.Connection:
    """Open a connection to the project-local SQLite database."""
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _connection():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    """Create the database tables if they do not already exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connection() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS rescue_requests (
                req_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                location TEXT NOT NULL,
                disaster_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                assigned_team TEXT,
                dispatched_at TEXT,
                completed_at TEXT,
                response_time_min REAL,
                resources_used TEXT,
                history_seq INTEGER
            );
            CREATE TABLE IF NOT EXISTS rescue_teams (
                team_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                team_type TEXT NOT NULL,
                status TEXT DEFAULT 'Available',
                assigned_request TEXT
            );
            CREATE TABLE IF NOT EXISTS resources (
                name TEXT PRIMARY KEY,
                total INTEGER NOT NULL,
                available INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS metadata (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)


def has_existing_data() -> bool:
    with _connection() as connection:
        row = connection.execute("SELECT EXISTS(SELECT 1 FROM rescue_requests)").fetchone()
        return bool(row[0])


def save_request(request: RescueRequest):
    """Insert a request or update its persisted state."""
    resources_used = ",".join(request.resources_used or [])
    with _connection() as connection:
        connection.execute("""
            INSERT INTO rescue_requests (
                req_id, name, location, disaster_type, severity, details, created_at,
                status, assigned_team, dispatched_at, completed_at, response_time_min,
                resources_used, history_seq
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(req_id) DO UPDATE SET
                name=excluded.name,
                location=excluded.location,
                disaster_type=excluded.disaster_type,
                severity=excluded.severity,
                details=excluded.details,
                created_at=excluded.created_at,
                status=excluded.status,
                assigned_team=excluded.assigned_team,
                dispatched_at=excluded.dispatched_at,
                completed_at=excluded.completed_at,
                response_time_min=excluded.response_time_min,
                resources_used=excluded.resources_used,
                history_seq=excluded.history_seq
        """, (
            request.req_id, request.name, request.location, request.disaster_type,
            request.severity, request.details, request.created_at, request.status,
            request.assigned_team, request.dispatched_at, request.completed_at,
            request.response_time_min, resources_used, request.history_seq,
        ))


def load_requests() -> List[RescueRequest]:
    """Load all requests, including their latest persisted status."""
    with _connection() as connection:
        rows = connection.execute(
            "SELECT * FROM rescue_requests ORDER BY created_at, req_id"
        ).fetchall()

    return [RescueRequest(
        req_id=row["req_id"],
        name=row["name"],
        location=row["location"],
        disaster_type=row["disaster_type"],
        severity=row["severity"],
        details=row["details"] or "",
        created_at=row["created_at"],
        status=row["status"] or "Pending",
        assigned_team=row["assigned_team"],
        dispatched_at=row["dispatched_at"],
        completed_at=row["completed_at"],
        response_time_min=row["response_time_min"],
        resources_used=[
            resource.strip()
            for resource in (row["resources_used"] or "").split(",")
            if resource.strip()
        ],
        history_seq=row["history_seq"],
    ) for row in rows]


def save_team(team: RescueTeam):
    """Insert a team or update its persisted status and assignment."""
    with _connection() as connection:
        connection.execute("""
            INSERT INTO rescue_teams (team_id, name, team_type, status, assigned_request)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(team_id) DO UPDATE SET
                name=excluded.name,
                team_type=excluded.team_type,
                status=excluded.status,
                assigned_request=excluded.assigned_request
        """, (team.team_id, team.name, team.team_type, team.status, team.assigned_request))


def load_teams() -> List[RescueTeam]:
    with _connection() as connection:
        rows = connection.execute("SELECT * FROM rescue_teams ORDER BY rowid").fetchall()
    return [RescueTeam(
        team_id=row["team_id"],
        name=row["name"],
        team_type=row["team_type"],
        status=row["status"] or "Available",
        assigned_request=row["assigned_request"],
    ) for row in rows]


def save_resource(name: str, total: int, available: int):
    """Insert a resource pool or update its persisted counts."""
    with _connection() as connection:
        connection.execute("""
            INSERT INTO resources (name, total, available)
            VALUES (?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                total=excluded.total,
                available=excluded.available
        """, (name, total, available))


def load_resources() -> Optional[Dict[str, Dict[str, int]]]:
    with _connection() as connection:
        rows = connection.execute("SELECT * FROM resources ORDER BY rowid").fetchall()
    if not rows:
        return None
    return {
        row["name"]: {"total": row["total"], "available": row["available"]}
        for row in rows
    }


def next_history_seq() -> int:
    """Return the next history sequence after all currently saved requests."""
    with _connection() as connection:
        row = connection.execute(
            "SELECT MAX(history_seq) FROM rescue_requests"
        ).fetchone()
        return (row[0] or 0) + 1


def reset_all():
    """Delete saved requests, teams, resources, and metadata."""
    with _connection() as connection:
        connection.execute("DELETE FROM rescue_requests")
        connection.execute("DELETE FROM rescue_teams")
        connection.execute("DELETE FROM resources")
        connection.execute("DELETE FROM metadata")

