"""Tests for the companion's pure MQTT payload helpers."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("health", Path(__file__).resolve().parents[1] / "custom_components/powerline2mqtt/health.py")
health = importlib.util.module_from_spec(spec)
spec.loader.exec_module(health)


class HealthTests(unittest.TestCase):
    def test_nodes(self):
        for value in ("pi5", "haos", "Pi_5-backup"):
            self.assertTrue(health.valid_node(value))
        for value in ("", "a/b", "#", "+", None, "a b"):
            self.assertFalse(health.valid_node(value))

    def test_timestamp(self):
        self.assertIsNotNone(health.successful_poll('{"last_success":"2026-11-30T09:00:00+00:00"}'))

    def test_invalid(self):
        for value in ("broken", "[]", "{}", '{"last_success":null}', '{"last_success":"2026-11-30T09:00:00"}'):
            self.assertIsNone(health.successful_poll(value))
