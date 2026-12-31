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


def accept(path, receipt, *, now=None, ttl=180):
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

        if now is None:
            return None
        db.execute("""CREATE TABLE IF NOT EXISTS continuity (
            scope TEXT PRIMARY KEY, stamp INTEGER NOT NULL,
            epoch INTEGER NOT NULL, seq INTEGER NOT NULL, healthy INTEGER NOT NULL)""")
        scope, stamp, seq = receipt["subject"], receipt["observed"], receipt["sequence"]
        if not stamp <= now < stamp + ttl:
            raise ValueError("Observation outside review window")
        prior = db.execute(
            "SELECT stamp,epoch,seq,healthy FROM continuity WHERE scope=?", (scope,)
        ).fetchone()
        if prior and prior[2] == seq:
            return prior[1]
        if prior and stamp < prior[0]:
            raise ValueError("Observer time moved backwards")
        # A global heartbeat cannot renew a mission. Even a delayed delivery
        # issued before expiry starts a new window after local timeout.
        healthy = receipt["result"] == "matched"
        epoch = (
            prior[1] if prior and prior[3] and healthy and now < prior[0] + ttl else seq
        )
        db.execute(
            "INSERT OR REPLACE INTO continuity VALUES(?,?,?,?,?)",
            (scope, stamp, epoch, seq, int(healthy)),
        )
        return epoch
