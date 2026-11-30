import time
import unittest
from unittest.mock import patch
from powerline2mqtt.live import Aggregator, endpoint, validate


def sample(node, mac='00:11:22:33:44:55'):
    return dict(node=node, backend='homeplug', fresh=True, observed_at=time.time()-1, devices=[dict(mac=mac)], links=[])


class LiveTests(unittest.TestCase):
    def test_endpoint(self):
        self.assertEqual(endpoint('a=http://127.0.0.1:9108/api/v1/topology')[0], 'a')
        for url in ('a=http://192.168.1.1:9108/api/v1/topology', 'a=http://127.0.0.1:9108/other', 'a=http://user@127.0.0.1:9108/api/v1/topology'):
            with self.assertRaises(ValueError):
                endpoint(url)

    def test_validation(self):
        with self.assertRaises(ValueError):
            validate(sample('b'), 'a')
        with self.assertRaises(ValueError):
            validate(sample('a', 'bad'), 'a')

    @patch('powerline2mqtt.live.fetch')
    def test_merge_and_failure(self, fetch):
        agg = Aggregator({'a':'local', 'b':'tunnel'})
        fetch.side_effect = lambda node, *_: sample(node)
        agg.poll()
        self.assertEqual(len(agg.current()['devices']), 1)
        self.assertEqual(len(agg.current()['devices'][0]['observations']), 2)
        def next_sample(node, *_):
            if node == 'b':
                raise OSError('offline')
            return sample(node, '00:11:22:33:44:66')
        fetch.side_effect = next_sample
        agg.poll()
        result = agg.current()
        self.assertEqual(result['collectors'], ['a'])
        self.assertEqual(result['collector_status']['a']['topology_changes'], 1)
        self.assertFalse(result['collector_status']['b']['fresh'])
        self.assertIn('powerline_aggregate_collector_fresh{node="b"} 0', agg.metrics())
