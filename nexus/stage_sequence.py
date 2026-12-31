"""Private, persistent high water marks for a single Nexus host."""

import sqlite3
from contextlib import closing
from pathlib import Path

from nexus.canonical import digest


def initialize(path):
    path = Path(path)
    path.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(path)) as db:
        db.execute(
            "CREATE TABLE receipts (scope TEXT PRIMARY KEY, seq INTEGER NOT NULL, fingerprint TEXT NOT NULL)"
        )


def accept(path, receipt):
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True, timeout=0.25)) as db, db:
        db.execute("PRAGMA synchronous=FULL")
        # Identical reads are idempotent. A lower sequence or equivocation must fail.
        result = db.execute(
            """INSERT INTO receipts VALUES(?,?,?)
           ON CONFLICT(scope) DO UPDATE SET seq=excluded.seq, fingerprint=excluded.fingerprint
           WHERE excluded.seq>receipts.seq OR
           (excluded.seq=receipts.seq AND excluded.fingerprint=receipts.fingerprint)""",
            (receipt["subject"], receipt["sequence"], digest(receipt)),
        )
        if result.rowcount != 1:
            raise ValueError("Observer rollback or conflicting sequence")
