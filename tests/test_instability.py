import unittest
from unittest.mock import patch

from powerline2mqtt.instability import Instability


class InstabilityTests(unittest.TestCase):

    def test_repeated_changes(self):
        monitor = Instability()

        for value in ("a", "b", "a", "b"):
            monitor.observe(value)

        self.assertTrue(
            monitor.status()["topology_instability"]
        )

        self.assertFalse(
            monitor.status()["network_loop_confirmed"]
        )

    def test_stable_topology(self):
        monitor = Instability()

        for _ in range(10):
            monitor.observe("a")

        self.assertFalse(
            monitor.status()["topology_instability"]
        )

    def test_window_expiration(self):
        monitor = Instability()

        with patch(
            "powerline2mqtt.instability.time.monotonic",
            return_value=0,
        ):
            for value in ("a", "b", "a", "b"):
                monitor.observe(value)

        with patch(
            "powerline2mqtt.instability.time.monotonic",
            return_value=301,
        ):
            self.assertFalse(
                monitor.status()["topology_instability"]
            )
