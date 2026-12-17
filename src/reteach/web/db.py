"""Persistence for the web app: papers, jobs, results and each reader's library.

SQLite, one connection per call, WAL mode: safe across the request threads
and the worker thread without sharing a connection object. The schema holds
no PDF and no figure image, only identifiers, status and the JSON result.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS paper (
    id          TEXT PRIMARY KEY,           -- sha256 of the PDF bytes, shortened
    title       TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL,              -- queued | running | done | blocked | failed | needs_upload
    stage       TEXT NOT NULL DEFAULT '',
    done        INTEGER NOT NULL DEFAULT 0,
    total       INTEGER NOT NULL DEFAULT 0,
    note        TEXT NOT NULL DEFAULT '',
    error       TEXT NOT NULL DEFAULT '',
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS result (
    paper_id    TEXT NOT NULL,
    profile     TEXT NOT NULL,
    version     INTEGER NOT NULL,
    body        TEXT NOT NULL,
    created_at  REAL NOT NULL,
    PRIMARY KEY (paper_id, profile)
);
CREATE TABLE IF NOT EXISTS library (
    reader_id   TEXT NOT NULL,
    paper_id    TEXT NOT NULL,
    name        TEXT NOT NULL,
    profile     TEXT NOT NULL DEFAULT 'phd',
    added_at    REAL NOT NULL,
    opened_at   REAL NOT NULL,
    PRIMARY KEY (reader_id, paper_id)
);
CREATE TABLE IF NOT EXISTS upload_log (
    reader_id   TEXT NOT NULL,
    at          REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS upload_log_reader ON upload_log (reader_id, at);
"""


class WebDB:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self.connect() as db:
            db.executescript(SCHEMA)
            # A server that stopped mid-job leaves rows "running"; their PDF
            # bytes are gone, so the reader's browser must send its copy again.
            db.execute(
                "UPDATE paper SET status='needs_upload', note='the server restarted; re-sending your copy' "
                "WHERE status IN ('queued','running')"
            )

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(str(self.path), timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        try:
            yield db
            db.commit()
        finally:
            db.close()

    # --- papers ----------------------------------------------------------------

    def paper(self, paper_id: str) -> Optional[dict[str, Any]]:
        with self.connect() as db:
            row = db.execute("SELECT * FROM paper WHERE id=?", (paper_id,)).fetchone()
        return dict(row) if row else None

    def ensure_paper(self, paper_id: str, title: str = "") -> dict[str, Any]:
        now = time.time()
        with self._lock, self.connect() as db:
            db.execute(
                "INSERT OR IGNORE INTO paper (id, title, status, created_at, updated_at) VALUES (?,?,?,?,?)",
                (paper_id, title, "queued", now, now),
            )
            row = db.execute("SELECT * FROM paper WHERE id=?", (paper_id,)).fetchone()
        return dict(row)

    def set_status(self, paper_id: str, status: str, **fields: Any) -> None:
        allowed = {"title", "stage", "done", "total", "note", "error"}
        sets = ["status=?", "updated_at=?"]
        values: list[Any] = [status, time.time()]
        for key, value in fields.items():
            if key in allowed:
                sets.append(f"{key}=?")
                values.append(value)
        values.append(paper_id)
        with self._lock, self.connect() as db:
            db.execute(f"UPDATE paper SET {', '.join(sets)} WHERE id=?", values)

    def progress(self, paper_id: str, stage: str, done: int, total: int, note: str) -> None:
        with self.connect() as db:
            db.execute(
                "UPDATE paper SET stage=?, done=?, total=?, note=?, updated_at=? WHERE id=?",
                (stage, done, total, note, time.time(), paper_id),
            )

    # --- results ---------------------------------------------------------------

    def put_result(self, paper_id: str, profile: str, version: int, body: dict[str, Any]) -> None:
        with self._lock, self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO result (paper_id, profile, version, body, created_at) VALUES (?,?,?,?,?)",
                (paper_id, profile, version, json.dumps(body, ensure_ascii=False), time.time()),
            )

    def result(self, paper_id: str, profile: str, version: int) -> Optional[dict[str, Any]]:
        with self.connect() as db:
            row = db.execute(
                "SELECT body FROM result WHERE paper_id=? AND profile=? AND version=?",
                (paper_id, profile, version),
            ).fetchone()
        return json.loads(row["body"]) if row else None

    def any_result(self, paper_id: str, version: int) -> Optional[dict[str, Any]]:
        """The newest finished result for a paper, whichever profile it was taught for.

        A ``working`` snapshot (a run still in progress) is never returned: it
        is not a verified analysis and must not be re-taught.
        """
        with self.connect() as db:
            rows = db.execute(
                "SELECT body FROM result WHERE paper_id=? AND version=? ORDER BY created_at DESC",
                (paper_id, version),
            ).fetchall()
        for row in rows:
            body = json.loads(row["body"])
            if body.get("status") != "working":
                return body
        return None

    # --- library ---------------------------------------------------------------

    def add_to_library(self, reader_id: str, paper_id: str, name: str, profile: str) -> None:
        now = time.time()
        with self._lock, self.connect() as db:
            db.execute(
                "INSERT INTO library (reader_id, paper_id, name, profile, added_at, opened_at) VALUES (?,?,?,?,?,?) "
                "ON CONFLICT(reader_id, paper_id) DO UPDATE SET opened_at=excluded.opened_at, profile=excluded.profile",
                (reader_id, paper_id, name, profile, now, now),
            )

    def library(self, reader_id: str) -> list[dict[str, Any]]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT l.paper_id, l.name, l.profile, l.added_at, l.opened_at, "
                "p.title, p.status, p.stage, p.done, p.total, p.note, p.error "
                "FROM library l JOIN paper p ON p.id = l.paper_id "
                "WHERE l.reader_id=? ORDER BY l.added_at DESC",
                (reader_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def in_library(self, reader_id: str, paper_id: str) -> Optional[dict[str, Any]]:
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM library WHERE reader_id=? AND paper_id=?", (reader_id, paper_id)
            ).fetchone()
        return dict(row) if row else None

    def remove_from_library(self, reader_id: str, paper_id: str) -> None:
        with self._lock, self.connect() as db:
            db.execute("DELETE FROM library WHERE reader_id=? AND paper_id=?", (reader_id, paper_id))

    # --- abuse limits ------------------------------------------------------------

    def uploads_since(self, reader_id: str, since: float) -> int:
        with self.connect() as db:
            row = db.execute(
                "SELECT COUNT(*) AS n FROM upload_log WHERE reader_id=? AND at>=?", (reader_id, since)
            ).fetchone()
        return int(row["n"])

    def log_upload(self, reader_id: str) -> None:
        with self.connect() as db:
            db.execute("INSERT INTO upload_log (reader_id, at) VALUES (?,?)", (reader_id, time.time()))
