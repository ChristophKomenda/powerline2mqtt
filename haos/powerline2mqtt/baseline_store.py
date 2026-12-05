"""Optional SQLite persistence for adaptive link baselines."""

from contextlib import closing
import json
import logging
import math
import sqlite3
import time

from .baseline import AdaptiveBaseline, LinkBaselines


LOGGER = logging.getLogger(__name__)

MAX_AGE = 7 * 86400
MAX_PAYLOAD = 2 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS adaptive_baselines_v1 (
    node TEXT NOT NULL,
    backend TEXT NOT NULL,
    updated REAL NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY (node, backend)
)
"""


def valid_sample(value):
    if type(value) not in (int, float):
        return False

    try:
        return math.isfinite(value) and value > 0
    except (OverflowError, ValueError):
        return False


class PersistentLinkBaselines(LinkBaselines):
    """Persist bounded learning state without restoring incidents."""

    def __init__(
        self,
        database,
        node,
        backend,
        max_links=512,
        max_age=MAX_AGE,
        clock=time.time,
    ):
        super().__init__(max_links=max_links)

        if max_age <= 0:
            raise ValueError("Invalid baseline maximum age")

        self.database = database
        self.node = node
        self.backend = backend
        self.max_age = max_age
        self.clock = clock
        self.last_seen = {}
        self.storage_failed = False

        self.load()

    def _failure(self, exc):
        if not self.storage_failed:
            LOGGER.warning(
                "Baseline persistence unavailable (%s)",
                type(exc).__name__,
            )
        self.storage_failed = True

    def _prune(self):
        now = self.clock()

        for key in list(self.states):
            stamp = self.last_seen.get(key)

            if stamp is None:
                continue

            if not 0 <= now - stamp <= self.max_age:
                self.states.pop(key, None)
                self.last_seen.pop(key, None)

        self.last_seen = {
            key: stamp
            for key, stamp in self.last_seen.items()
            if key in self.states
        }

    def load(self):
        try:
            with closing(
                sqlite3.connect(self.database, timeout=1)
            ) as db, db:

                db.execute(SCHEMA)

                row = db.execute(
                    """
                    SELECT payload
                    FROM adaptive_baselines_v1
                    WHERE node=? AND backend=?
                    AND length(payload)<=?
                    """,
                    (
                        self.node,
                        self.backend,
                        MAX_PAYLOAD,
                    ),
                ).fetchone()

            if row is None:
                return

            payload = json.loads(row[0])

            if not isinstance(payload, list):
                raise ValueError("Invalid baseline payload")

            now = self.clock()

            for record in payload[-self.max_links:]:
                if not isinstance(record, dict):
                    continue

                key = record.get("key")
                stamp = record.get("last_seen")
                samples = record.get("samples")

                if (
                    not isinstance(key, list)
                    or len(key) != 3
                    or any(
                        not isinstance(item, str)
                        or not 1 <= len(item) <= 64
                        for item in key
                    )
                    or key[2] not in ("tx", "rx")
                ):
                    continue

                if (
                    not valid_sample(stamp)
                    or not 0 <= now - stamp <= self.max_age
                ):
                    continue

                if (
                    not isinstance(samples, list)
                    or not 1 <= len(samples) <= 60
                    or not all(
                        valid_sample(value)
                        for value in samples
                    )
                ):
                    continue

                key = tuple(key)

                state = AdaptiveBaseline()
                state.samples.extend(
                    float(value) for value in samples
                )

                # Confirmation always starts from fresh observations.
                state.bad_samples = 0

                self.states[key] = state
                self.last_seen[key] = float(stamp)

            self.storage_failed = False

        except (
            sqlite3.Error,
            OSError,
            ValueError,
            TypeError,
            RecursionError,
            OverflowError,
        ) as exc:
            self._failure(exc)

    def assess(self, reference, remote, direction, value):
        self._prune()

        key = (reference, remote, direction)

        result = super().assess(
            reference,
            remote,
            direction,
            value,
        )

        if result["status"] != "unknown":
            self.last_seen[key] = self.clock()

        self.last_seen = {
            item: stamp
            for item, stamp in self.last_seen.items()
            if item in self.states
        }

        return result

    def save(self):
        self._prune()

        records = [
            {
                "key": list(key),
                "last_seen": self.last_seen[key],
                "samples": list(state.samples),
            }
            for key, state in self.states.items()
            if key in self.last_seen and state.samples
        ]

        try:
            payload = json.dumps(
                records,
                allow_nan=False,
                separators=(",", ":"),
            )

            if len(payload) > MAX_PAYLOAD:
                raise ValueError("Baseline payload too large")

            with closing(
                sqlite3.connect(self.database, timeout=1)
            ) as db, db:

                db.execute(SCHEMA)

                db.execute(
                    """
                    INSERT INTO adaptive_baselines_v1
                        (node, backend, updated, payload)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(node, backend)
                    DO UPDATE SET
                        updated=excluded.updated,
                        payload=excluded.payload
                    """,
                    (
                        self.node,
                        self.backend,
                        self.clock(),
                        payload,
                    ),
                )

            self.storage_failed = False

        except (
            sqlite3.Error,
            OSError,
            ValueError,
            TypeError,
            OverflowError,
        ) as exc:
            self._failure(exc)
