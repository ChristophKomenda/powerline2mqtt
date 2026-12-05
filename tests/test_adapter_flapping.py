"""Adapter-specific stability regression tests."""

import unittest

from powerline2mqtt.instability import AdapterFlapping
from powerline2mqtt.observability import Observability


class AdapterFlappingTests(unittest.TestCase):

    def setUp(self):
        self.now = 1000

        self.monitor = AdapterFlapping(
            clock=lambda: self.now
        )

    def observe(self, present=True, reference="ref"):
        self.now += 10

        return self.monitor.observe(
            reference,
            {"remote"} if present else set(),
        )

    def adapter(self, result):
        return next(
            item for item in result["adapters"]
            if item["mac"] == "remote"
        )

    def interruption(self):
        self.observe(False)
        self.observe(False)
        return self.observe(True)

    def test_initial_observation(self):
        result = self.adapter(self.observe())

        self.assertEqual(result["status"], "observed")
        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_single_missing_sample(self):
        self.observe()

        result = self.adapter(self.observe(False))

        self.assertEqual(
            result["status"], "suspected_missing"
        )

    def test_confirmed_missing(self):
        self.observe()
        self.observe(False)

        result = self.adapter(self.observe(False))

        self.assertEqual(result["status"], "missing")

    def test_transient_missing_not_counted(self):
        self.observe()
        self.observe(False)

        result = self.adapter(self.observe())

        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_completed_interruption(self):
        self.observe()

        result = self.adapter(self.interruption())

        self.assertEqual(
            result["completed_interruptions"], 1
        )

        self.assertFalse(result["flapping_detected"])

    def test_flapping_threshold(self):
        self.observe()

        for _ in range(3):
            result = self.adapter(self.interruption())

        self.assertEqual(result["status"], "flapping")
        self.assertTrue(result["flapping_detected"])

    def test_reference_change(self):
        self.observe()
        self.interruption()

        result = self.adapter(
            self.observe(reference="other")
        )

        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_collector_failure(self):
        self.observe()
        self.observe(False)

        self.monitor.invalidate()

        self.assertEqual(
            self.monitor.status()["status"], "unknown"
        )

        result = self.adapter(self.observe())

        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_missing_reference(self):
        self.observe()

        result = self.monitor.observe(None, set())

        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["adapters"], [])

    def test_stale_gap(self):
        self.observe()
        self.observe(False)
        self.now += 181

        result = self.adapter(self.observe())

        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_stale_status(self):
        self.observe()
        self.now += 181

        self.assertEqual(
            self.monitor.status()["status"], "unknown"
        )

    def test_window_expiry(self):
        self.observe()

        for _ in range(3):
            self.interruption()

        for _ in range(91):
            result = self.adapter(self.observe())

        self.assertFalse(result["flapping_detected"])
        self.assertEqual(
            result["completed_interruptions"], 0
        )

    def test_bounded_adapter_memory(self):
        monitor = AdapterFlapping(
            max_adapters=5,
            clock=lambda: self.now,
        )

        monitor.observe(
            "ref", {str(i) for i in range(100)}
        )

        self.assertEqual(len(monitor.adapters), 5)

    def test_no_repeated_count_during_outage(self):
        self.observe()

        for _ in range(20):
            self.observe(False)

        result = self.adapter(self.observe())

        self.assertEqual(
            result["completed_interruptions"], 1
        )

    def test_observability_integration(self):
        observation = Observability("test", "homeplug")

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

        try:
            observation.observe(rows)
            current = observation.current()

            self.assertIn("stability", current)
            self.assertIn("quality", current["links"][0])

            observation.invalidate_observation()

            self.assertFalse(
                observation.current()["fresh"]
            )

            observation.observe(rows)

            self.assertTrue(
                observation.current()["fresh"]
            )

            result = current["stability"]["adapters"][0]

            self.assertEqual(result["status"], "observed")
        finally:
            observation.close()


if __name__ == "__main__":
    unittest.main()
