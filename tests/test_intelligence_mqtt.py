"""MQTT intelligence payload and discovery regression tests."""

import json
import unittest

from powerline2mqtt.intelligence_mqtt import (
    discovery_configs,
    publish_diagnostics,
    summarize,
)


class IntelligenceMQTTTests(unittest.TestCase):

    def report(self, status="healthy", fresh=True):
        return {
            "fresh": fresh,
            "status": status,
            "recommendations": ["Check adapter placement."],
            "adapters": [{"status": status}],
        }

    def test_healthy(self):
        result = summarize(self.report())
        self.assertEqual(result["network_health"], "healthy")
        self.assertEqual(result["network_problem"], "OFF")

    def test_degraded(self):
        result = summarize(self.report("degraded"))
        self.assertEqual(result["network_problem"], "ON")
        self.assertEqual(result["affected_adapters"], 1)
        self.assertEqual(result["degraded_adapters"], 1)

    def test_flapping(self):
        result = summarize(self.report("flapping"))
        self.assertEqual(result["flapping_adapters"], 1)

    def test_combined(self):
        result = summarize(self.report("combined_instability"))
        self.assertEqual(result["affected_adapters"], 1)
        self.assertEqual(result["degraded_adapters"], 1)
        self.assertEqual(result["flapping_adapters"], 1)

    def test_missing(self):
        result = summarize(self.report("missing"))
        self.assertEqual(result["missing_adapters"], 1)

    def test_stale(self):
        result = summarize(self.report("degraded", fresh=False))
        self.assertEqual(result["network_health"], "unknown")
        self.assertIsNone(result["network_problem"])
        self.assertIsNone(result["affected_adapters"])
        self.assertEqual(result["diagnostics_fresh"], "OFF")

    def test_learning(self):
        result = summarize(self.report("learning"))
        self.assertIsNone(result["network_problem"])

    def test_unknown(self):
        result = summarize(self.report("unknown"))
        self.assertIsNone(result["network_problem"])
        self.assertIsNone(result["affected_adapters"])

    def test_discovery_count(self):
        configs = discovery_configs("test", "homeassistant", 60)
        self.assertEqual(len(configs), 8)

    def test_stable_identifiers(self):
        first = discovery_configs("test", "homeassistant", 60)
        second = discovery_configs("test", "homeassistant", 60)
        self.assertEqual(first, second)

    def test_node_isolation(self):
        first = discovery_configs("a", "homeassistant", 60)
        second = discovery_configs("b", "homeassistant", 60)
        self.assertFalse(set(first) & set(second))

    def test_expiration(self):
        configs = discovery_configs("test", "homeassistant", 60)
        for payload in configs.values():
            self.assertEqual(payload["expire_after"], 180)

    def test_strict_json(self):
        result = summarize(self.report())
        json.dumps(result, allow_nan=False)

    def test_publish(self):
        messages = []

        def pub(topic, payload, retain=True):
            messages.append((topic, payload, retain))

        class Observation:
            def current(self):
                return {"diagnostics": {
                    "fresh": True,
                    "status": "healthy",
                    "adapters": [{"status": "healthy"}],
                    "recommendations": [],
                }}

        publish_diagnostics(
            pub, Observation(), "test", "homeassistant", 60
        )

        self.assertEqual(len(messages), 9)
        self.assertTrue(all(m[2] for m in messages[:-1]))
        self.assertFalse(messages[-1][2])
        self.assertEqual(
            messages[-1][0],
            "powerline2mqtt/test/intelligence/state"
        )

    def test_disabled_discovery_cleanup(self):
        messages = []

        def pub(topic, payload, retain=True):
            messages.append((topic, payload, retain))

        publish_diagnostics(
            pub, None, "test", "homeassistant", 60,
            enabled=False,
        )

        self.assertEqual(len(messages), 8)
        self.assertTrue(all(m[1] == "" for m in messages))
        self.assertTrue(all(m[2] for m in messages))


if __name__ == "__main__":
    unittest.main()
