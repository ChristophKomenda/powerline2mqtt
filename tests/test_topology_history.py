import tempfile
import unittest
from pathlib import Path

from powerline2mqtt.topology_history import TopologyHistory
from powerline2mqtt.observability import snapshot
from test_observability import rows, LOCAL, REMOTE


class HistoryTests(unittest.TestCase):

    def test_rate_changes_do_not_create_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.sqlite"
            history = TopologyHistory(path)

            self.assertFalse(history.observe(
                snapshot(rows(100), "test", "fritzbox")
            ))

            self.assertFalse(history.observe(
                snapshot(rows(500), "test", "fritzbox")
            ))

            self.assertEqual(len(history.recent("test")), 1)

    def test_persistent_reference_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.sqlite"

            history = TopologyHistory(path)
            data = rows()

            history.observe(
                snapshot(data, "test", "fritzbox")
            )

            data[LOCAL]["locality"] = "REM"
            data[REMOTE]["locality"] = "LOC"

            history = TopologyHistory(path)

            self.assertTrue(history.observe(
                snapshot(data, "test", "fritzbox")
            ))

            self.assertEqual(len(history.recent("test")), 2)
