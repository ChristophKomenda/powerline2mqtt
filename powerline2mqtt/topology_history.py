"""Persistent topology transitions without rate-based false changes."""

import json
import sqlite3
from contextlib import closing


def signature(snapshot):
    devices = sorted({
        row["mac"]
        for row in snapshot["devices"]
    })

    links = sorted({
        tuple(sorted((row["reference"], row["remote"])))
        for row in snapshot["links"]
    })

    references = sorted({
        row["mac"]
        for row in snapshot["devices"]
        if row.get("locality") == "LOC"
    })

    return json.dumps({
        "devices": devices,
        "links": links,
        "references": references,
    }, sort_keys=True)


class TopologyHistory:

    def __init__(self, path):
        self.path = path

        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS topology_events (
                    observed REAL NOT NULL,
                    node TEXT NOT NULL,
                    signature TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS topology_events_node_time
                ON topology_events(node, observed)
            """)

            db.execute("""
                CREATE TABLE IF NOT EXISTS topology_state (
                    node TEXT PRIMARY KEY,
                    signature TEXT NOT NULL
                )
            """)

    def observe(self, snapshot, retention_days=7):
        current = signature(snapshot)
        node = snapshot["node"]
        stamp = snapshot["observed_at"]

        with closing(sqlite3.connect(self.path)) as db, db:
            previous = db.execute(
                "SELECT signature FROM topology_state WHERE node=?",
                (node,),
            ).fetchone()

            changed = previous is not None and previous[0] != current

            if previous is None or changed:
                db.execute(
                    "INSERT INTO topology_events VALUES (?, ?, ?)",
                    (stamp, node, current),
                )

                db.execute("""
                    INSERT INTO topology_state VALUES (?, ?)
                    ON CONFLICT(node) DO UPDATE SET
                    signature=excluded.signature
                """, (node, current))

            db.execute(
                "DELETE FROM topology_events WHERE observed < ?",
                (stamp - retention_days * 86400,),
            )

        return changed

    def recent(self, node, limit=100):
        if not 1 <= limit <= 1000:
            raise ValueError("Invalid history limit")

        with closing(sqlite3.connect(self.path)) as db, db:
            rows = db.execute("""
                SELECT observed, signature
                FROM topology_events
                WHERE node=?
                ORDER BY observed DESC
                LIMIT ?
            """, (node, limit)).fetchall()

        return [
            {"observed_at": stamp, "topology": json.loads(value)}
            for stamp, value in rows
        ]
