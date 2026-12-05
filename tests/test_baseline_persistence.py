"""Regression coverage for persistent adaptive baselines."""

from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest

from powerline2mqtt.baseline_store import (
    PersistentLinkBaselines,
    MAX_AGE,
)
from powerline2mqtt.observability import Observability


class PersistenceTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

        self.database = (
            Path(self.tmp.name) / "baseline.sqlite"
        )
        self.now = 1800000000

    def store(self, node="test", backend="homeplug", **kwargs):
        return PersistentLinkBaselines(
            self.database,
            node,
            backend,
            clock=lambda: self.now,
            **kwargs,
        )

    def train(self, store):
        for _ in range(10):
            store.assess("ref", "remote", "tx", 240)

        store.save()

    def test_restart_retains_learning(self):
        self.train(self.store())

        restored = self.store()
        result = restored.assess(
            "ref", "remote", "tx", 240
        )

        self.assertEqual(result["status"], "healthy")
        self.assertEqual(result["baseline_mbps"], 240)

    def test_restart_resets_confirmation(self):
        store = self.store()
        self.train(store)

        store.assess("ref", "remote", "tx", 60)
        store.assess("ref", "remote", "tx", 60)
        store.save()

        restored = self.store()

        result = restored.assess(
            "ref", "remote", "tx", 60
        )

        self.assertEqual(
            result["status"], "suspected_degradation"
        )

        self.assertEqual(
            result["consecutive_bad_samples"], 1
        )

    def test_node_isolation(self):
        self.train(self.store(node="first"))

        result = self.store(node="second").assess(
            "ref", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_backend_isolation(self):
        self.train(self.store(backend="homeplug"))

        result = self.store(backend="fritzbox").assess(
            "ref", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_reference_isolation(self):
        self.train(self.store())

        result = self.store().assess(
            "different-reference", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_direction_isolation(self):
        self.train(self.store())

        result = self.store().assess(
            "ref", "remote", "rx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_expired_baseline(self):
        self.train(self.store())
        self.now += MAX_AGE + 1

        result = self.store().assess(
            "ref", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_expiry_without_restart(self):
        store = self.store()
        self.train(store)
        self.now += MAX_AGE + 1

        result = store.assess(
            "ref", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_future_timestamp_rejected(self):
        self.train(self.store())
        self.now -= 3600

        self.assertEqual(len(self.store().states), 0)

    def test_bounded_persistent_state(self):
        store = self.store(max_links=5)

        for index in range(30):
            store.assess(
                "ref", str(index), "tx", 240
            )

        store.save()

        restored = self.store(max_links=5)

        self.assertEqual(len(restored.states), 5)

    def test_corrupt_payload(self):
        self.train(self.store())

        with closing(
            sqlite3.connect(self.database)
        ) as db, db:
            db.execute(
                """
                UPDATE adaptive_baselines_v1
                SET payload='invalid json'
                """
            )

        with self.assertLogs(
            "powerline2mqtt.baseline_store",
            level="WARNING",
        ):
            restored = self.store()

        result = restored.assess(
            "ref", "remote", "tx", 240
        )

        self.assertEqual(result["status"], "learning")

        restored.save()
        self.assertFalse(restored.storage_failed)

    def test_storage_failure_is_nonfatal(self):
        unavailable = (
            Path(self.tmp.name) / "missing" / "db.sqlite"
        )

        with self.assertLogs(
            "powerline2mqtt.baseline_store",
            level="WARNING",
        ):
            store = PersistentLinkBaselines(
                unavailable, "test", "homeplug"
            )

        result = store.assess(
            "ref", "remote", "tx", 240
        )
        store.save()

        self.assertEqual(result["status"], "learning")
        self.assertTrue(store.storage_failed)

    def test_invalid_sample_does_not_refresh_age(self):
        store = self.store()
        self.train(store)

        self.now += MAX_AGE - 1
        store.assess("ref", "remote", "tx", None)
        store.save()

        self.now += 2

        self.assertEqual(len(self.store().states), 0)

    def test_observability_restart(self):
        local = "00:11:22:33:44:55"
        remote = "00:11:22:33:44:66"

        rows = {
            local: {
                "mac": local,
                "locality": "LOC",
            },
            remote: {
                "mac": remote,
                "locality": "REM",
                "tx": 240,
                "rx": 200,
            },
        }

        first = Observability(
            "test", "homeplug",
            database=self.database,
        )

        try:
            for _ in range(10):
                first.observe(rows)
        finally:
            first.close()

        second = Observability(
            "test", "homeplug",
            database=self.database,
        )

        try:
            second.observe(rows)

            quality = second.current()["links"][0]["quality"]

            self.assertEqual(
                quality["tx"]["status"], "healthy"
            )
            self.assertEqual(
                quality["tx"]["baseline_mbps"], 240
            )
        finally:
            second.close()


if __name__ == "__main__":
    unittest.main()
