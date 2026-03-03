"""
SQLite persistence layer — resume-capable event tracking.
"""
import sqlite3
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger(__name__)


def _conn(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    return con


def initialize_database(db_path: str):
    with _conn(db_path) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id     TEXT PRIMARY KEY,
                event_url    TEXT NOT NULL,
                event_time   TEXT,
                magnitude    REAL,
                status       TEXT DEFAULT 'pending',
                has_bn06     INTEGER DEFAULT 0,
                has_bn07     INTEGER DEFAULT 0,
                has_bn08     INTEGER DEFAULT 0,
                has_bs01     INTEGER DEFAULT 0,
                has_bs02     INTEGER DEFAULT 0,
                da           INTEGER DEFAULT 0,
                dna          INTEGER DEFAULT 0,
                archive_path TEXT,
                retry_count  INTEGER DEFAULT 0,
                error_msg    TEXT,
                last_updated TEXT
            )
        """)
        con.commit()
    log.info(f"Database initialised at {db_path}")


def store_events(db_path: str, event_links: list):
    """Insert new events; skip duplicates."""
    with _conn(db_path) as con:
        for ev in event_links:
            con.execute("""
                INSERT OR IGNORE INTO events
                    (event_id, event_url, event_time, magnitude, last_updated)
                VALUES (?, ?, ?, ?, ?)
            """, (
                ev["event_id"],
                ev["event_url"],
                ev.get("event_time"),
                ev.get("magnitude"),
                datetime.utcnow().isoformat()
            ))
        con.commit()
    log.info(f"Stored/merged {len(event_links)} events into DB.")


def get_pending_events(db_path: str) -> list:
    with _conn(db_path) as con:
        rows = con.execute("""
            SELECT * FROM events
            WHERE status IN ('pending', 'failed')
              AND retry_count < 3
            ORDER BY rowid
        """).fetchall()
    return [dict(r) for r in rows]


def get_event_by_id(db_path: str, event_id: str) -> dict | None:
    with _conn(db_path) as con:
        row = con.execute(
            "SELECT * FROM events WHERE event_id = ?", (event_id,)
        ).fetchone()
    return dict(row) if row else None


def update_event_status(
    db_path: str,
    event_id: str,
    status: str,
    station_flags: dict = None,
    archive_path: str = None,
    error: str = None
):
    now = datetime.utcnow().isoformat()
    with _conn(db_path) as con:
        cur = con.execute(
            "SELECT retry_count FROM events WHERE event_id = ?", (event_id,)
        ).fetchone()
        retry = (cur["retry_count"] + 1) if (cur and status == "failed") else (cur["retry_count"] if cur else 0)

        flags = station_flags or {}
        con.execute("""
            UPDATE events SET
                status       = ?,
                has_bn06     = ?,
                has_bn07     = ?,
                has_bn08     = ?,
                has_bs01     = ?,
                has_bs02     = ?,
                da           = ?,
                dna          = ?,
                archive_path = ?,
                retry_count  = ?,
                error_msg    = ?,
                last_updated = ?
            WHERE event_id = ?
        """, (
            status,
            int(flags.get("BN06", False)),
            int(flags.get("BN07", False)),
            int(flags.get("BN08", False)),
            int(flags.get("BS01", False)),
            int(flags.get("BS02", False)),
            int(status == "done"),
            int(status == "dna"),
            archive_path,
            retry,
            error,
            now,
            event_id
        ))
        con.commit()


def get_all_events(db_path: str) -> list:
    with _conn(db_path) as con:
        rows = con.execute("SELECT * FROM events ORDER BY event_time").fetchall()
    return [dict(r) for r in rows]
