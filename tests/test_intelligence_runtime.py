"""Intelligence runtime and HAOS configuration contracts."""

import json
import runpy
import unittest
from pathlib import Path

from powerline2mqtt.intelligence_mqtt import (
    publish_diagnostics,
)
from powerline2mqtt.observability import Observability
from powerline2mqtt.runtime import DiscoveryCache


class IntelligenceRuntimeTests(unittest.TestCase):

    def setUp(self):
        self.messages = []
        self.cache = DiscoveryCache()
        self.observation = Observability("test", "homeplug")
        self.addCleanup(self.observation.close)

        self.local = "00:11:22:33:44:55"
        self.remote = "00:11:22:33:44:66"

        self.rows = {
            self.local: {
                "mac": self.local,
                "locality": "LOC",
            },
            self.remote: {
                "mac": self.remote,
                "locality": "REM",
                "tx": 240,
                "rx": 200,
            },
        }

    def pub(self, topic, payload, retain=True):
        self.messages.append(
            (topic, payload, retain)
        )

    def publish(self):
        publish_diagnostics(
            self.pub,
            self.observation,
            "test",
            "homeassistant",
            60,
            cache=self.cache,
        )

    def state(self):
        return json.loads(self.messages[-1][1])

    def train(self):
        for _ in range(11):
            self.observation.observe(self.rows)

    def test_initial_discovery(self):
        self.publish()
        self.assertEqual(len(self.messages), 9)

    def test_cached_discovery(self):
        self.publish()
        self.messages.clear()
        self.publish()

        self.assertEqual(len(self.messages), 1)
        self.assertFalse(self.messages[0][2])

    def test_reconnect_refresh(self):
        self.publish()
        self.messages.clear()
        self.cache.clear()
        self.publish()

        self.assertEqual(len(self.messages), 9)

    def test_unknown_without_observation(self):
        self.publish()

        self.assertEqual(
            self.state()["network_health"], "unknown"
        )
        self.assertIsNone(
            self.state()["network_problem"]
        )

    def test_healthy(self):
        self.train()
        self.publish()

        self.assertEqual(
            self.state()["network_health"], "healthy"
        )

    def test_degraded(self):
        self.train()
        self.rows[self.remote]["tx"] = 60

        for _ in range(3):
            self.observation.observe(self.rows)

        self.publish()

        self.assertEqual(
            self.state()["network_health"], "degraded"
        )
        self.assertEqual(
            self.state()["network_problem"], "ON"
        )

    def test_collector_failure(self):
        self.train()
        self.observation.invalidate_observation()
        self.publish()

        self.assertEqual(
            self.state()["network_health"], "unknown"
        )
        self.assertEqual(
            self.state()["diagnostics_fresh"], "OFF"
        )
        self.assertIsNone(
            self.state()["network_problem"]
        )

    def test_disabled_cleanup(self):
        publish_diagnostics(
            self.pub,
            None,
            "test",
            "homeassistant",
            60,
            enabled=False,
            cache=self.cache,
        )

        self.assertEqual(len(self.messages), 8)
        self.assertTrue(
            all(payload == "" and retain
                for _, payload, retain in self.messages)
        )

    def test_nonretained_state(self):
        self.train()
        self.publish()
        self.assertFalse(self.messages[-1][2])

    def test_reads_do_not_train(self):
        self.observation.observe(self.rows)
        self.publish()
        initial = self.state()

        for _ in range(20):
            self.publish()

        self.assertEqual(self.state(), initial)
        self.assertEqual(
            initial["network_health"], "learning"
        )


class HAOSIntelligenceTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        path = (
            Path(__file__).resolve().parents[1]
            / "haos"
            / "run.py"
        )

        cls.environment = staticmethod(
            runpy.run_path(str(path))["environment"]
        )

    def test_enabled(self):
        result = self.environment({
            "mqtt_host": "localhost",
            "powerline_intelligence": True,
        })

        self.assertEqual(
            result["POWERLINE_INTELLIGENCE"], "true"
        )

    def test_disabled(self):
        result = self.environment({
            "mqtt_host": "localhost",
            "powerline_intelligence": False,
        })

        self.assertEqual(
            result["POWERLINE_INTELLIGENCE"], "false"
        )

    def test_backward_compatible_default(self):
        result = self.environment({
            "mqtt_host": "localhost",
        })

        self.assertNotIn(
            "POWERLINE_INTELLIGENCE", result
        )


if __name__ == "__main__":
    unittest.main()
