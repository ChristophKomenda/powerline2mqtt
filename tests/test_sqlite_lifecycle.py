"""Regression tests for deterministic SQLite connection cleanup."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from powerline2mqtt.observability import Observability
from test_observability import rows


class SQLiteLifecycleTests(unittest.TestCase):

    def test_connections_are_closed(self):
        connections = []
        original_connect = sqlite3.connect

        def tracked_connect(*args, **kwargs):
            connection = original_connect(*args, **kwargs)
            connections.append(connection)
            return connection

        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "history.sqlite"

            with patch.object(
                sqlite3,
                "connect",
                side_effect=tracked_connect,
            ):
                observation = Observability(
                    "test",
                    "homeplug",
                    database=database,
                )

                try:
                    observation.observe(rows())
                    observation.observe(rows(200))
                    observation.history.recent("test")
                finally:
                    observation.close()

                self.assertGreater(len(connections), 0)

                for connection in connections:
                    with self.assertRaises(
                        sqlite3.ProgrammingError
                    ):
                        connection.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
