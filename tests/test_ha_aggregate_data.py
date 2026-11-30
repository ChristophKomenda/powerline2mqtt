import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('aggregate_data', Path(__file__).resolve().parents[1] / 'custom_components/powerline2mqtt/aggregate_data.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AggregateDataTests(unittest.TestCase):
    def test_endpoint(self):
        self.assertEqual(module.endpoint('http://127.0.0.1:9109/api/v1/aggregate'), 'http://127.0.0.1:9109/api/v1/aggregate')
        for url in ('http://192.168.1.1:9109/api/v1/aggregate', 'http://localhost:9109/api/v1/aggregate', 'http://127.0.0.1:9109/other', 'http://x@127.0.0.1:9109/api/v1/aggregate'):
            with self.assertRaises(ValueError):
                module.endpoint(url)

    def test_summary(self):
        payload = {'collectors': ['a'], 'devices': [{'mac': 'private'}], 'links': [{}], 'collector_status': {'a': {'fresh': True, 'topology_changes': 2}, 'b': {'fresh': False, 'topology_changes': 1}}}
        self.assertEqual(module.summarize(payload), {'collectors': 2, 'fresh_collectors': 1, 'unavailable_collectors': 1, 'observed_adapters': 1, 'link_observations': 1, 'topology_changes': 3})
        payload['collectors'].append('b')
        with self.assertRaises(ValueError):
            module.summarize(payload)

    def test_invalid_payloads(self):
        for payload in (None, {}, {'collectors': [], 'devices': [], 'links': [], 'collector_status': {'a': {'fresh': False, 'topology_changes': True}}}):
            with self.assertRaises(ValueError):
                module.summarize(payload)
