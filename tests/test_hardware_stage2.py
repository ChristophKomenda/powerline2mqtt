import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from powerline2mqtt.hardware import describe, load_vendors
from powerline2mqtt.backends import create_backend
from powerline2mqtt.aggregate import merge_snapshots
from powerline2mqtt.discovery import adapter_configs


class HardwareTests(unittest.TestCase):
    def test_vendor_and_unknown(self):
        self.assertEqual(describe({'mac':'34:E8:94:00:00:01'}, 'homeplug')['oui_vendor'], 'TP-Link')
        self.assertIsNone(describe({'mac':'02:11:22:00:00:01'}, 'homeplug', {'02:11:22':'Test'})['oui_vendor'])
        self.assertFalse(describe({'mac':'34:E8:94:00:00:01'}, 'homeplug')['capabilities']['chipset'])

    def test_custom_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'vendors.json'
            p.write_text(json.dumps({'00:11:22':'Example'}))
            self.assertEqual(load_vendors(p)['00:11:22'], 'Example')
            p.write_text('{"invalid":"bad"}')
            with self.assertRaises(ValueError):
                load_vendors(p)

    def test_backend(self):
        with self.assertRaises(ValueError):
            create_backend('unknown', {})
        with patch('powerline2mqtt.backends.subprocess.run') as run, patch('powerline2mqtt.backends.parse_topology') as parse:
            run.return_value.stdout = 'fixture'
            create_backend('homeplug', {'PLC_INTERFACE':'eth9'}).poll()
            self.assertEqual(run.call_args.args[0], ['plcstat','-i','eth9','-t'])
            parse.assert_called_once_with('fixture')
        with patch('powerline2mqtt.backends.FritzBoxClient') as client:
            backend = create_backend('fritzbox', dict(FRITZBOX_URL='http://router', FRITZBOX_USERNAME='test', FRITZBOX_PASSWORD='test', FRITZBOX_REFERENCE_MAC='00:11:22:00:00:01'))
            backend.poll()
            client.return_value.poll.assert_called_once_with('00:11:22:00:00:01')

    def test_identity_preservation(self):
        row = dict(mac='34:E8:94:00:00:01', locality='REM', role=None, tei=None, chipset=None, firmware=None, tx=20, rx=10)
        old = dict(adapter_configs(row,'test','homeassistant',60))
        new = dict(adapter_configs(dict(row,hardware=describe(row,'homeplug')),'test','homeassistant',60))
        self.assertEqual({k:new[k] for k in old},old)
        self.assertEqual(len(new),len(old)+3)

    def test_aggregate(self):
        mac = '00:11:22:00:00:01'
        def snap(node, stamp):
            return dict(node=node, observed_at=stamp, fresh=True, devices=[dict(mac=mac)],links=[])
        result = merge_snapshots([snap('a',90),snap('a',95),snap('b',99),snap('old',1)], max_age=20, now=100)
        self.assertEqual(result['collectors'], ['a','b'])
        self.assertEqual(len(result['devices']),1)
        self.assertEqual(len(result['devices'][0]['observations']),2)
