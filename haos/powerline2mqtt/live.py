"""Read-only live aggregation of explicitly configured local or tunneled endpoints."""
import argparse
import ipaddress
import json
import logging
import math
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .aggregate import merge_snapshots
from .recovery import Recovery
from .instability import Instability
from .hardware import MAC

LOG = logging.getLogger(__name__)
NODE = re.compile(r'[A-Za-z0-9_-]{1,64}')
LIMIT = 2 * 1024 * 1024


def error_code(exc):
    known = {
        'Wrong collector identity or stale snapshot':
            'identity_or_stale_snapshot',
        'Invalid timestamp': 'invalid_timestamp',
        'Missing backend': 'missing_backend',
        'Invalid snapshot rows': 'invalid_snapshot_rows',
        'Invalid device MAC': 'invalid_device_mac',
        'Invalid link MAC': 'invalid_link_mac',
        'Snapshot too large': 'snapshot_too_large',
        'Expired or future snapshot': 'expired_or_future_snapshot',
    }
    if isinstance(exc, json.JSONDecodeError):
        return 'invalid_json'
    if isinstance(exc, TimeoutError):
        return 'timeout'
    if isinstance(exc, OSError):
        return 'transport_error'
    if isinstance(exc, ValueError):
        return known.get(str(exc), 'validation_error')
    return 'unexpected_snapshot_error'


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def endpoint(value):
    node, sep, url = value.partition('=')
    p = urllib.parse.urlsplit(url)
    if not sep or not NODE.fullmatch(node) or p.scheme != 'http' or p.hostname is None or p.username or p.password or p.query or p.fragment or p.path != '/api/v1/topology':
        raise ValueError('Expected NODE=http://127.0.0.1:PORT/api/v1/topology')
    if not ipaddress.ip_address(p.hostname).is_loopback or not p.port:
        raise ValueError('Only explicit loopback endpoints are allowed; use SSH tunnels for remote collectors')
    return node, url


def validate(data, node):
    if not isinstance(data, dict) or data.get('node') != node or data.get('fresh') is not True:
        raise ValueError('Wrong collector identity or stale snapshot')
    stamp = data.get('observed_at')
    if type(stamp) not in (int, float) or not math.isfinite(stamp):
        raise ValueError('Invalid timestamp')
    if not isinstance(data.get('backend'), str):
        raise ValueError('Missing backend')
    for key in ('devices', 'links'):
        rows = data.get(key)
        if not isinstance(rows, list) or len(rows) > 4096 or any(not isinstance(row, dict) for row in rows):
            raise ValueError('Invalid snapshot rows')
    for row in data['devices']:
        if not MAC.fullmatch(str(row.get('mac', ''))):
            raise ValueError('Invalid device MAC')
    for link in data['links']:
        if not all(MAC.fullmatch(str(link.get(k, ''))) for k in ('reference', 'remote')):
            raise ValueError('Invalid link MAC')
    return data


def fetch(node, url, timeout):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(url, timeout=timeout) as response:
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('Snapshot too large')
    return validate(json.loads(raw), node)


def topology_signature(snapshot):
    return (frozenset(row['mac'].upper() for row in snapshot['devices']),
            frozenset((row['reference'].upper(), row['remote'].upper()) for row in snapshot['links']))


class Aggregator:
    def __init__(self, sources, max_age=180, timeout=3):
        if not sources or len(sources) > 32 or not 0 < timeout <= 30 or not 0 < max_age <= 86400:
            raise ValueError('Invalid aggregation settings')
        self.sources, self.max_age, self.timeout = dict(sources), max_age, timeout
        self.lock = threading.Lock()
        self.samples, self.status, self.signatures, self.changes = {}, {}, {}, {}
        self.errors = {}
        self.recovery = {node: Recovery() for node in self.sources}
        self.instability = {node: Instability() for node in self.sources}

    def poll(self):
        def read(item):
            node, url = item
            try:
                sample = fetch(node, url, self.timeout)
                if not 0 <= time.time() - sample['observed_at'] <= self.max_age:
                    raise ValueError('Expired or future snapshot')
                return node, sample, None
            except (OSError, ValueError, TypeError, RecursionError) as exc:
                code = error_code(exc)
                LOG.warning('Collector %s unavailable: %s', node, code)
                return node, None, code
        with ThreadPoolExecutor(max_workers=min(8, len(self.sources))) as pool:
            results = list(pool.map(read, self.sources.items()))
        with self.lock:
            for node, sample, error in results:
                self.errors[node] = error
                self.status[node] = sample is not None
                if sample is None:
                    self.recovery[node].record(False)
                    self.samples.pop(node, None)
                    continue
                previous = self.samples.get(node)
                if previous and sample['observed_at'] < previous['observed_at']:
                    self.errors[node] = 'out_of_order_snapshot'
                    self.recovery[node].record(False)
                    self.status[node] = False
                    self.samples.pop(node, None)
                    continue
                self.recovery[node].record(True)
                signature = topology_signature(sample)
                physical_signature = (
                    signature[0],
                    frozenset(tuple(sorted(link)) for link in signature[1])
                )
                self.instability[node].observe(physical_signature)
                if node in self.signatures and signature != self.signatures[node]:
                    self.changes[node] = self.changes.get(node, 0) + 1
                self.signatures[node] = signature
                self.samples[node] = sample

    def current(self):
        with self.lock:
            data = merge_snapshots(list(self.samples.values()), self.max_age)
            active = set(data['collectors'])
            data['collector_status'] = {node: {'fresh': node in active and self.status.get(node, False), 'topology_changes': self.changes.get(node, 0), 'error_code': self.errors.get(node), 'recovery': self.recovery[node].status(), 'instability': self.instability[node].status()} for node in sorted(self.sources)}
            return data

    def metrics(self):
        data = self.current()
        lines = ['# TYPE powerline_aggregate_collector_fresh gauge', '# TYPE powerline_aggregate_topology_changes_total counter', '# TYPE powerline_aggregate_observed_macs gauge', f'powerline_aggregate_observed_macs {len(data["devices"])}']
        for node, status in data['collector_status'].items():
            lines.extend([f'powerline_aggregate_collector_fresh{{node="{node}"}} {int(status["fresh"])}', f'powerline_aggregate_topology_changes_total{{node="{node}"}} {status["topology_changes"]}'])
        return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', required=True, type=endpoint)
    parser.add_argument('--port', type=int, default=9109)
    parser.add_argument('--interval', type=float, default=30)
    parser.add_argument('--max-age', type=float, default=180)
    args = parser.parse_args()
    sources = dict(args.source)
    if len(sources) != len(args.source) or not 1 <= args.port <= 65535 or not 5 <= args.interval <= 3600:
        parser.error('Duplicate node or invalid port/interval')
    owner = Aggregator(sources, args.max_age)
    stop = threading.Event()
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/metrics':
                body, kind = owner.metrics().encode(), 'text/plain; version=0.0.4'
            elif self.path == '/api/v1/aggregate':
                body, kind = json.dumps(owner.current(), allow_nan=False).encode(), 'application/json'
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass
    def worker():
        while not stop.is_set():
            owner.poll()
            stop.wait(args.interval)
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()


if __name__ == '__main__':
    main()
