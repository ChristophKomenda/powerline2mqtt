"""Regression tests for explainable Powerline reports."""

import json
import unittest

from powerline2mqtt.diagnostics import diagnose
from powerline2mqtt.observability import Observability


class ExplainableDiagnosticsTests(unittest.TestCase):

    def snapshot(
        self,
        quality="healthy",
        stability="observed",
        flapping=False,
        fresh=True,
    ):
        return {
            "node": "test",
            "backend": "homeplug",
            "fresh": fresh,
            "observed_at": 1800000000,
            "links": [{
                "reference": "local",
                "remote": "remote",
                "tx": 60,
                "rx": 200,
                "direction_verified": True,
                "quality": {
                    "tx": {
                        "status": quality,
                        "baseline_mbps": 240,
                        "consecutive_bad_samples": 3,
                    },
                    "rx": {
                        "status": "healthy",
                        "baseline_mbps": 200,
                    },
                },
            }],
            "stability": {
                "status": "observed",
                "adapters": [{
                    "mac": "remote",
                    "status": stability,
                    "flapping_detected": flapping,
                    "completed_interruptions": (
                        3 if flapping else 0
                    ),
                }],
            },
        }

    def test_healthy(self):
        result = diagnose(self.snapshot())
        self.assertEqual(result["status"], "healthy")

    def test_learning(self):
        result = diagnose(self.snapshot(quality="learning"))
        self.assertEqual(result["status"], "learning")

    def test_degraded(self):
        result = diagnose(self.snapshot(quality="degraded"))
        self.assertEqual(result["status"], "degraded")

    def test_suspected_degradation(self):
        result = diagnose(
            self.snapshot(quality="suspected_degradation")
        )
        self.assertEqual(
            result["status"], "suspected_degradation"
        )

    def test_flapping(self):
        result = diagnose(self.snapshot(flapping=True))
        self.assertEqual(result["status"], "flapping")

    def test_combined_instability(self):
        result = diagnose(
            self.snapshot(
                quality="degraded",
                flapping=True,
            )
        )
        self.assertEqual(
            result["status"], "combined_instability"
        )

    def test_missing(self):
        snapshot = self.snapshot(stability="missing")
        snapshot["links"] = []

        result = diagnose(snapshot)
        self.assertEqual(result["status"], "missing")

    def test_suspected_missing(self):
        snapshot = self.snapshot(stability="suspected_missing")
        snapshot["links"] = []

        result = diagnose(snapshot)
        self.assertEqual(
            result["status"], "suspected_missing"
        )

    def test_stale_data(self):
        result = diagnose(
            self.snapshot(
                quality="degraded",
                flapping=True,
                fresh=False,
            )
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["adapters"], [])

    def test_unknown_reference(self):
        snapshot = self.snapshot()
        snapshot["stability"] = {
            "status": "unknown",
            "adapters": [],
        }
        self.assertEqual(
            diagnose(snapshot)["status"], "unknown"
        )

    def test_missing_measurement(self):
        result = diagnose(self.snapshot(quality="unknown"))
        self.assertEqual(result["status"], "unknown")

    def test_evidence(self):
        result = diagnose(self.snapshot(quality="degraded"))
        evidence = result["adapters"][0]["evidence"]

        tx = evidence["directions"][0]

        self.assertEqual(tx["current_mbps"], 60)
        self.assertEqual(tx["baseline_mbps"], 240)
        self.assertEqual(tx["reduction_percent"], 75.0)

    def test_recommendations(self):
        result = diagnose(self.snapshot(quality="degraded"))

        self.assertTrue(result["recommendations"])
        self.assertFalse(result["root_cause_confirmed"])

    def test_invalid_numeric_evidence(self):
        snapshot = self.snapshot()
        snapshot["links"][0]["tx"] = 10 ** 400

        result = diagnose(snapshot)
        tx = result["adapters"][0]["evidence"]["directions"][0]

        self.assertIsNone(tx["current_mbps"])
        json.dumps(result, allow_nan=False)

    def test_deterministic_output(self):
        snapshot = self.snapshot()

        self.assertEqual(
            diagnose(snapshot),
            diagnose(snapshot),
        )

    def test_empty_snapshot(self):
        snapshot = self.snapshot()
        snapshot["links"] = []
        snapshot["stability"]["adapters"] = []

        self.assertEqual(
            diagnose(snapshot)["status"], "unknown"
        )

    def test_observability_integration(self):
        local = "00:11:22:33:44:55"
        remote = "00:11:22:33:44:66"

        observation = Observability("test", "homeplug")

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
            self.assertEqual(
                observation.current()["diagnostics"]["status"],
                "unknown",
            )

            for _ in range(11):
                observation.observe(rows)

            self.assertEqual(
                observation.current()["diagnostics"]["status"],
                "healthy",
            )

            rows[remote]["tx"] = 60

            for _ in range(3):
                observation.observe(rows)

            result = observation.current()

            self.assertEqual(
                result["diagnostics"]["status"],
                "degraded",
            )

            self.assertIn("quality", result["links"][0])
            self.assertIn("stability", result)

            observation.invalidate_observation()

            result = observation.current()

            self.assertEqual(
                result["diagnostics"]["status"],
                "unknown",
            )
        finally:
            observation.close()


if __name__ == "__main__":
    unittest.main()
