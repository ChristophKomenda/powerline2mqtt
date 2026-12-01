import unittest

from haos.run import environment


class HAOSFailoverTests(unittest.TestCase):

    def test_enabled(self):
        env = environment({
            "mqtt_host": "broker",
            "fritzbox_reference_failover": True,
        })

        self.assertEqual(
            env["FRITZBOX_REFERENCE_FAILOVER"],
            "true",
        )

    def test_disabled(self):
        env = environment({
            "mqtt_host": "broker",
            "fritzbox_reference_failover": False,
        })

        self.assertEqual(
            env["FRITZBOX_REFERENCE_FAILOVER"],
            "false",
        )

    def test_legacy_configuration(self):
        env = environment({
            "mqtt_host": "broker",
        })

        self.assertNotIn(
            "FRITZBOX_REFERENCE_FAILOVER",
            env,
        )


if __name__ == "__main__":
    unittest.main()
