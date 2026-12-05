import tempfile
import unittest
from pathlib import Path
import sqlite3
from contextlib import closing
from powerline2mqtt.observability import Observability, snapshot

LOCAL = '00:11:22:33:44:55'
REMOTE = '00:11:22:33:44:66'
def rows(tx=100, rx=80):
    return {LOCAL: dict(mac=LOCAL, locality='LOC'), REMOTE: dict(mac=REMOTE, locality='REM', tx=tx, rx=rx)}

class TestObservability(unittest.TestCase):
    def test_direction_and_capabilities(self):
        result = snapshot(rows(), 'test', 'fritzbox')
        self.assertFalse(result['links'][0]['direction_verified'])
        self.assertFalse(result['devices'][0]['capabilities']['chipset'])
        self.assertEqual(result['links'][0]['tx'], 100)
    def test_unknown_not_outage(self):
        result = snapshot(rows(0, None), 'test', 'homeplug', rows())
        self.assertIsNone(result['links'][0]['degraded'])
    def test_degradation(self):
        self.assertTrue(snapshot(rows(30), 'test', 'homeplug', rows())['links'][0]['degraded'])
    def test_storage_and_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'history.sqlite'
            o = Observability('test', 'homeplug', database=path)
            self.assertFalse(o.current()['fresh'])
            o.observe(rows())
            self.assertIn('powerline_link_rate_mbps', o.metrics(o.current()))
            with closing(sqlite3.connect(path)) as db, db:
                self.assertEqual(db.execute('SELECT count(*) FROM samples').fetchone()[0], 1)
            o.close()
