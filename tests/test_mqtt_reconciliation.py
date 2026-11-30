import unittest

from powerline2mqtt.discovery import (
    adapter_configs,
    reconcile_adapter,
)
from powerline2mqtt.runtime import DiscoveryCache


class ReconciliationTests(unittest.TestCase):

    def setUp(self):
        self.cache = DiscoveryCache()
        self.calls = []
        self.send = lambda t, p: self.calls.append((t, p))

        self.row = dict(
            mac='34:E8:94:00:00:01',
            locality='LOC',
            role='CCO',
            tei=1,
            chipset='QCA7420',
            firmware='old',
            tx=None,
            rx=None,
        )

        self.root = (
            'homeassistant/sensor/'
            'powerline2mqtt_pi5_34e894000001'
        )

    def reconcile(self, row):
        reconcile_adapter(
            row, 'pi5', 'homeassistant',
            60, self.cache, self.send,
        )

    def test_backend_change_after_restart(self):
        self.reconcile(self.row)

        self.cache.clear()
        self.calls.clear()

        new = dict(
            self.row,
            role=None,
            tei=None,
            chipset=None,
            firmware='1.3.1.0',
        )

        self.reconcile(new)
        sent = dict(self.calls)

        for field in (
            'role', 'tei', 'chipset',
            'tx', 'rx', 'hardware_backend',
        ):
            self.assertEqual(
                sent[f'{self.root}/{field}/config'],
                '',
            )

        configs = dict(
            adapter_configs(
                new, 'pi5', 'homeassistant', 60
            )
        )

        mac = configs[f'{self.root}/mac/config']

        self.assertEqual(
            mac['unique_id'],
            'powerline2mqtt_pi5_34e894000001_mac',
        )

        self.assertEqual(
            mac['device']['model'],
            'Powerline adapter',
        )

        self.assertEqual(
            mac['device']['sw_version'],
            '1.3.1.0',
        )

        self.assertEqual(len(configs), 4)

        self.calls.clear()
        self.reconcile(new)
        self.assertEqual(self.calls, [])

        # Switching back restores supported entities.
        self.reconcile(self.row)

        self.assertTrue(
            dict(self.calls)[f'{self.root}/chipset/config']
        )

    def test_zero_rate_and_locality_change(self):
        remote = dict(
            self.row,
            locality='REM',
            tx=0,
            rx=10,
        )

        self.reconcile(remote)

        self.assertTrue(
            dict(self.calls)[f'{self.root}/tx/config']
        )

        self.calls.clear()
        self.reconcile(self.row)

        self.assertEqual(
            dict(self.calls)[f'{self.root}/tx/config'],
            '',
        )

    def test_failed_removal_retries(self):
        def fail(topic, payload):
            raise RuntimeError('disconnected')

        with self.assertRaises(RuntimeError):
            self.cache.remove('topic', fail)

        self.assertNotIn('topic', self.cache.sent)

        self.cache.remove('topic', self.send)
        self.assertEqual(self.calls, [('topic', '')])

    def test_missing_firmware(self):
        row = dict(self.row, firmware=None)

        configs = dict(
            adapter_configs(
                row, 'pi5', 'homeassistant', 60
            )
        )

        self.assertEqual(
            configs[f'{self.root}/mac/config']
            ['device']['sw_version'],
            'Unknown',
        )

        self.assertNotIn(
            f'{self.root}/firmware/config',
            configs,
        )


if __name__ == '__main__':
    unittest.main()
