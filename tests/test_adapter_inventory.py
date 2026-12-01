import unittest

from powerline2mqtt.fritzbox import adapter_inventory
from test_fritzbox import fixture, C


class InventoryTests(unittest.TestCase):

    def test_inactive_registered_adapter(self):
        devices, mesh = fixture()

        devices[2]["NewActive"] = "0"
        mesh["nodes"].pop()

        result = {
            row["mac"]: row
            for row in adapter_inventory(devices, mesh)
        }

        self.assertEqual(len(result), 3)
        self.assertFalse(result[C]["active"])
        self.assertFalse(result[C]["mesh_present"])

    def test_unknown_status(self):
        devices, mesh = fixture()
        devices[2].pop("NewActive")

        result = {
            row["mac"]: row
            for row in adapter_inventory(devices, mesh)
        }

        self.assertIsNone(result[C]["active"])
