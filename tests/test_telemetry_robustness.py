"""Regression coverage for invalid telemetry."""

import unittest

from powerline2mqtt.observability import rate
from powerline2mqtt.observability import snapshot


class TelemetryRobustnessTests(unittest.TestCase):

    def test_valid_rates(self):
        for value in (1, 100, 1200, 42.5):
            with self.subTest(value=value):
                self.assertEqual(rate(value), float(value))

    def test_invalid_rates(self):
        values = (
            None,
            True,
            False,
            0,
            -1,
            "100",
            [],
            {},
            float("nan"),
            float("inf"),
            float("-inf"),
            10 ** 400,
            -(10 ** 400),
        )

        for value in values:
            with self.subTest(value=type(value).__name__):
                self.assertIsNone(rate(value))

    def test_invalid_snapshot_rates(self):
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
                "tx": 10 ** 400,
                "rx": float("inf"),
            },
        }

        data = snapshot(rows, "test", "homeplug")
        link = data["links"][0]

        self.assertIsNone(link["tx"])
        self.assertIsNone(link["rx"])
        self.assertIsNone(link["degraded"])

    def test_invalid_previous_measurement(self):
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
                "tx": 100,
                "rx": 200,
            },
        }

        previous = {
            remote: {
                "tx": 10 ** 400,
                "rx": float("nan"),
            },
        }

        data = snapshot(
            rows, "test", "homeplug", previous
        )

        self.assertIsNone(
            data["links"][0]["degraded"]
        )


if __name__ == "__main__":
    unittest.main()
