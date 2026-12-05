"""Optional local, read-only observability. No additional dependencies."""
import json
import math
import sqlite3
from contextlib import closing
import threading
import time
from .topology_history import TopologyHistory
from .baseline import LinkBaselines
from .diagnostics import diagnose
from .instability import AdapterFlapping
from .baseline_store import PersistentLinkBaselines
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def rate(value):
    """Return a finite positive PHY estimate or None."""
    if type(value) not in (int, float):
        return None

    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None

    if not math.isfinite(result) or result <= 0:
        return None

    return result


def snapshot(rows, node, backend, previous=None):
    local = [r['mac'] for r in rows.values() if r['locality'] == 'LOC']
    links = []
    for r in rows.values():
        if r['locality'] != 'REM' or len(local) != 1:
            continue
        tx, rx = rate(r.get('tx')), rate(r.get('rx'))
        old = (previous or {}).get(r['mac'], {})
        changes = [v / o for v, o in ((tx, rate(old.get('tx'))), (rx, rate(old.get('rx')))) if v is not None and o is not None]
        links.append(dict(reference=local[0], remote=r['mac'], tx=tx, rx=rx,
                          degraded=any(x < 0.5 for x in changes) if changes else None,
                          direction_verified=backend == 'homeplug'))
    devices = [dict(r, capabilities={k: r.get(k) is not None for k in ('chipset','firmware','role','tei','tx','rx')}) for r in rows.values()]
    return dict(node=node, backend=backend, observed_at=time.time(), devices=devices, links=links)


class Observability:
    def __init__(self, node, backend, port=0, database=None, retention_days=7, freshness=180):
        if not 1 <= retention_days <= 365 or freshness <= 0:
            raise ValueError('Invalid observability retention or freshness')
        self.node, self.backend = node, backend
        self.retention_days, self.freshness = retention_days, freshness
        self.lock = threading.Lock()
        self.data = None
        self.previous = {}
        self.flapping = AdapterFlapping(max_gap=freshness)
        self.baselines = (
            PersistentLinkBaselines(database, node, backend)
            if database else LinkBaselines()
        )
        self.database = database
        self.history = TopologyHistory(database) if database else None
        self.server = None
        if database:
            with closing(sqlite3.connect(database)) as db, db:
                db.execute('CREATE TABLE IF NOT EXISTS samples (observed REAL NOT NULL, node TEXT NOT NULL, payload TEXT NOT NULL)')
                db.execute('CREATE INDEX IF NOT EXISTS samples_time ON samples(observed)')
        if port:
            owner = self
            class Handler(BaseHTTPRequestHandler):
                def do_GET(self):
                    if self.path not in ('/metrics', '/api/v1/topology', '/api/v1/topology/history', '/api/v1/diagnostics'):
                        self.send_error(404)
                        return
                    data = owner.current()
                    if self.path == '/api/v1/topology/history':
                        if owner.history is None:
                            self.send_error(404)
                            return
                        body = json.dumps(owner.history.recent(owner.node)).encode()
                        content_type = 'application/json'
                    elif self.path == '/api/v1/diagnostics':
                        body = json.dumps(
                            data['diagnostics'],
                            allow_nan=False,
                        ).encode()
                        content_type = 'application/json'
                    elif self.path == '/metrics':
                        body = owner.metrics(data).encode()
                        content_type = 'text/plain; version=0.0.4; charset=utf-8'
                    else:
                        body = json.dumps(data).encode()
                        content_type = 'application/json'
                    self.send_response(200)
                    self.send_header('Content-Type', content_type)
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                def log_message(self, *args):
                    pass
            self.server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def observe(self, rows, inventory=None):
        previous = self.previous
        old_ref = {r['mac'] for r in previous.values()
                   if r['locality'] == 'LOC'}
        new_ref = {r['mac'] for r in rows.values()
                   if r['locality'] == 'LOC'}
        data = snapshot(rows, self.node, self.backend,
                        previous if old_ref == new_ref else None)
        active_keys = {
            (link['reference'], link['remote'], direction)
            for link in data['links']
            for direction in ('tx', 'rx')
        }
        reset = (
            self.data is None
            or data['observed_at'] < self.data['observed_at']
            or data['observed_at'] - self.data['observed_at']
            > self.freshness
        )
        self.baselines.retain(active_keys, reset=reset)

        for link in data['links']:
            link['quality'] = {
                direction: self.baselines.assess(
                    link['reference'],
                    link['remote'],
                    direction,
                    link[direction],
                )
                for direction in ('tx', 'rx')
            }

        reference = (
            next(iter(new_ref))
            if len(new_ref) == 1 else None
        )
        data["stability"] = self.flapping.observe(
            reference,
            {
                r["mac"] for r in rows.values()
                if r["locality"] == "REM"
            },
        )

        if inventory is not None:
            data['inventory'] = inventory
        with self.lock:
            self.data = data
            self.previous = {r['mac']: dict(r) for r in rows.values()}
        if isinstance(self.baselines, PersistentLinkBaselines):
            self.baselines.save()
        if self.history:
            self.history.observe(data, self.retention_days)
        if self.database:
            with closing(sqlite3.connect(self.database)) as db, db:
                db.execute('INSERT INTO samples VALUES (?, ?, ?)', (data['observed_at'], self.node, json.dumps(data)))
                db.execute('DELETE FROM samples WHERE observed < ?', (time.time() - self.retention_days * 86400,))

    def invalidate_observation(self):
        self.flapping.invalidate()
        self.baselines.retain(set(), reset=True)

        with self.lock:
            self.data = None
            self.previous = {}

    def current(self):
        with self.lock:
            data = self.data
        if (
            data is None
            or not 0 <= time.time() - data['observed_at'] <= self.freshness
        ):
            result = dict(
                node=self.node,
                backend=self.backend,
                fresh=False,
                devices=[],
                links=[],
            )
        else:
            result = dict(data, fresh=True)

        result["diagnostics"] = diagnose(result)
        return result

    def metrics(self, data):
        lines = ['# TYPE powerline_snapshot_fresh gauge', f'powerline_snapshot_fresh {int(data["fresh"])}', '# TYPE powerline_devices gauge', '# TYPE powerline_link_rate_mbps gauge', '# TYPE powerline_link_degraded gauge']
        if data['fresh']:
            lines.append(f'powerline_devices {len(data["devices"])}')
            for link in data['links']:
                labels = f'node="{self.node}",reference="{link["reference"]}",remote="{link["remote"]}"'
                for direction in ('tx', 'rx'):
                    if link[direction] is not None:
                        lines.append(f'powerline_link_rate_mbps{{{labels},direction="{direction}"}} {link[direction]}')
                if link['degraded'] is not None:
                    lines.append(f'powerline_link_degraded{{{labels}}} {int(link["degraded"])}')
        return '\n'.join(lines) + '\n'

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
