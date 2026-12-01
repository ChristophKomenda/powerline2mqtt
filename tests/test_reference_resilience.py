import unittest

from powerline2mqtt.fritzbox import parse_mesh
from test_fritzbox import fixture, A, B, C


class ReferenceResilienceTests(unittest.TestCase):

    def test_strict_default(self):
        devices, mesh = fixture()
        devices[2]["NewActive"] = "0"

        with self.assertRaises(ValueError):
            parse_mesh(devices, mesh, C)

    def test_optional_fallback(self):
        devices, mesh = fixture()
        devices[2]["NewActive"] = "0"

        rows = parse_mesh(
            devices, mesh, C, allow_failover=True
        )

        self.assertEqual(rows[A]["locality"], "LOC")
        self.assertEqual(rows[B]["tx"], 275)
        self.assertNotIn(C, rows)

    def test_preferred_reference(self):
        devices, mesh = fixture()

        rows = parse_mesh(
            devices, mesh, C, allow_failover=True
        )

        self.assertEqual(rows[C]["locality"], "LOC")

    def test_deterministic_selection(self):
        devices, mesh = fixture()
        devices[2]["NewActive"] = "0"
        mesh["nodes"].reverse()

        rows = parse_mesh(
            devices, mesh, C, allow_failover=True
        )

        self.assertEqual(rows[A]["locality"], "LOC")

    def test_no_active_reference(self):
        devices, mesh = fixture()

        for row in devices:
            row["NewActive"] = "0"

        with self.assertRaises(ValueError):
            parse_mesh(
                devices, mesh, C, allow_failover=True
            )

    def test_incomplete_mesh_rejected(self):
        devices, mesh = fixture()
        devices[2]["NewActive"] = "0"
        mesh["nodes"].pop(1)

        with self.assertRaises(ValueError):
            parse_mesh(
                devices, mesh, C, allow_failover=True
            )
